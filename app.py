from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import os
import json
from datetime import datetime
import webview
from backend.db import execute_query, init_db
from backend.likelihood_module import predict_likelihood, train_models, enrich_data
from backend.search_module import search_suggestions
from backend.deepface_module import find_best_match, is_already_registered
from backend.hotspot_module import generate_hotspot_map
from backend.geocode import geocode_address
from backend.pdf_module import generate_criminal_report

app = Flask(__name__, static_folder='frontend')
CORS(app)

WORLD_STATE = 0 # 0=Peaceful, 1=Chaotic

# Ensure directories exist
os.makedirs("backend/images_data", exist_ok=True)
os.makedirs("backend/models", exist_ok=True)
os.makedirs("backend/csv_data", exist_ok=True)
os.makedirs("exports", exist_ok=True)

# ---------------------------------------------------------
# UI ROUTES
# ---------------------------------------------------------
@app.route('/')
def index():
    return send_from_directory('frontend', 'index.html')

@app.route('/backend/images_data/<path:filename>')
def serve_image(filename):
    return send_from_directory('backend/images_data', filename)

@app.route('/<path:path>')
def static_proxy(path):
    return send_from_directory('frontend', path)

# ---------------------------------------------------------
# GLOBAL STATE
# ---------------------------------------------------------
@app.route('/api/world-state', methods=['POST'])
def update_world_state():
    global WORLD_STATE
    data = request.json
    WORLD_STATE = data.get('state', 0)
    return jsonify({"success": True, "state": WORLD_STATE})

# ---------------------------------------------------------
# DASHBOARD MODULE
# ---------------------------------------------------------
@app.route('/api/stats')
def get_stats():
    criminals_count = execute_query("SELECT COUNT(DISTINCT CNIC) as count FROM CRIMINAL", fetch=True)[0]['count']
    crimes_count = execute_query("SELECT COUNT(*) as count FROM CRIME_RECORD", fetch=True)[0]['count']
    active_cases = execute_query("SELECT COUNT(*) as count FROM CRIME_RECORD WHERE Case_Status IN ('Open', 'Under Investigation')", fetch=True)[0]['count']
    
    # Calculate hotspots
    from backend.hotspot_module import generate_hotspot_map
    import pandas as pd
    hotspots_count = 0
    crimes = execute_query("SELECT Latitude, Longitude, Crime_Type, Crime_Date FROM CRIME_RECORD WHERE Latitude IS NOT NULL", fetch=True)
    if crimes and len(crimes) >= 7:
        df = pd.DataFrame(crimes)
        _, hs = generate_hotspot_map(df)
        hotspots_count = len(hs)
    
    race_dist = execute_query("SELECT Race as label, COUNT(*) as value FROM CRIMINAL GROUP BY Race", fetch=True)
    gender_dist = execute_query("SELECT Gender as label, COUNT(*) as value FROM CRIMINAL GROUP BY Gender", fetch=True)
    mental_dist = execute_query("SELECT Mental_State as label, COUNT(*) as value FROM CRIME_RECORD GROUP BY Mental_State", fetch=True)
    
    # Age Distribution
    age_dist = {"<18": 0, "18-25": 0, "26-35": 0, "36-50": 0, "50+": 0}
    criminals = execute_query("SELECT Date_Of_Birth FROM CRIMINAL", fetch=True) or []
    for c in criminals:
        dob = c['Date_Of_Birth']
        if isinstance(dob, str): dob = datetime.strptime(dob, "%Y-%m-%d").date()
        age = (datetime.now().date() - dob).days // 365
        if age < 18: age_dist["<18"] += 1
        elif age <= 25: age_dist["18-25"] += 1
        elif age <= 35: age_dist["26-35"] += 1
        elif age <= 50: age_dist["36-50"] += 1
        else: age_dist["50+"] += 1
        
    return jsonify({
        "total_criminals": criminals_count,
        "total_crimes": crimes_count,
        "active_cases": active_cases,
        "total_hotspots": hotspots_count,
        "race_dist": race_dist,
        "gender_dist": gender_dist,
        "mental_dist": mental_dist,
        "age_dist": [{"label": k, "value": v} for k, v in age_dist.items()]
    })

# ---------------------------------------------------------
# FACE SEARCH MODULE
# ---------------------------------------------------------
@app.route('/api/face-search', methods=['POST'])
def face_search():
    if 'image' not in request.files: return jsonify({"error": "No image uploaded"}), 400
    img = request.files['image']
    temp_path = "temp_search.jpg"
    img.save(temp_path)
    
    cnic = find_best_match(temp_path)
    os.remove(temp_path)
    
    if cnic:
        return jsonify({"cnic": cnic})
    return jsonify({"error": "Criminal Not Registered"}), 404

# ---------------------------------------------------------
# PROFILE & TEXT SEARCH MODULE
# ---------------------------------------------------------
def _get_period_since_last_crime(cnic):
    crimes = execute_query("SELECT Crime_Date FROM CRIME_RECORD WHERE CNIC = %s ORDER BY Crime_Date DESC LIMIT 1", (cnic,), fetch=True)
    if not crimes: return "N/A"
    
    last_date = crimes[0]['Crime_Date']
    if isinstance(last_date, str): last_date = datetime.strptime(last_date, "%Y-%m-%d").date()
    diff = datetime.now().date() - last_date
    
    years = diff.days // 365
    months = (diff.days % 365) // 30
    days = (diff.days % 365) % 30
    return f"{years}yr {months}mo {days}d"

@app.route('/api/criminal/<cnic>')
def get_criminal_profile(cnic):
    criminal = execute_query("SELECT * FROM CRIMINAL WHERE CNIC = %s", (cnic,), fetch=True)
    if not criminal: return jsonify({"error": "Not found"}), 404
    criminal = criminal[0]
    
    crimes = execute_query("SELECT * FROM CRIME_RECORD WHERE CNIC = %s ORDER BY Crime_Date DESC", (cnic,), fetch=True) or []
    
    # Predict Likelihood using the latest crime
    likelihood = None
    if crimes:
        criminal['age_at_latest_crime'] = (datetime.strptime(str(crimes[0]['Crime_Date']), "%Y-%m-%d").date() - datetime.strptime(str(criminal['Date_Of_Birth']), "%Y-%m-%d").date()).days // 365 if isinstance(crimes[0]['Crime_Date'], str) else (crimes[0]['Crime_Date'] - criminal['Date_Of_Birth']).days // 365
        likelihood = predict_likelihood(criminal, crimes[0], WORLD_STATE)
    else:
        likelihood = {"probability": 0, "danger_level": "Low", "predicted_days": 365, "shap": []}

    return jsonify({
        "profile": criminal,
        "crimes": crimes,
        "period_since_last": _get_period_since_last_crime(cnic),
        "likelihood": likelihood
    })

@app.route('/api/search/suggestions')
def get_search_suggestions():
    query = request.args.get('query', '')
    type = request.args.get('type', 'name')
    if type == 'name':
        names = [r['Name'] for r in execute_query("SELECT Name FROM CRIMINAL", fetch=True) or []]
        return jsonify(search_suggestions(query, names))
    else:
        crimes = [r['Crime_Type'] for r in execute_query("SELECT DISTINCT Crime_Type FROM CRIME_RECORD", fetch=True) or []]
        return jsonify(search_suggestions(query, crimes))

@app.route('/api/search/crime_records')
def search_crime_records():
    query = request.args.get('query', '').lower()
    type_ = request.args.get('type', 'name')
    
    if type_ == 'name':
        results = execute_query("SELECT CNIC, Name FROM CRIMINAL", fetch=True) or []
        filtered = [r for r in results if query in r['Name'].lower()]
        return jsonify(filtered)
        
    q = "SELECT C.*, CR.Name FROM CRIME_RECORD C JOIN CRIMINAL CR ON C.CNIC = CR.CNIC"
    results = execute_query(q, fetch=True) or []
    
    filtered = [r for r in results if type_ == 'crime' and query in r['Crime_Type'].lower()]
    filtered = sorted(filtered, key=lambda x: x['Crime_Date'], reverse=True)
    return jsonify(filtered)

# ---------------------------------------------------------
# RECORD MANAGEMENT (CRUD)
# ---------------------------------------------------------
@app.route('/api/register', methods=['POST'])
def register_criminal():
    data = request.form
    img = request.files.get('image')
    cnic = data['cnic']
    
    if execute_query("SELECT CNIC FROM CRIMINAL WHERE CNIC=%s", (cnic,), fetch=True):
        return jsonify({"error": "CNIC already exists in Database."}), 400
        
    temp_path = f"temp_{cnic}.jpg"
    img.save(temp_path)
    
    matched_cnic = find_best_match(temp_path)
    if matched_cnic:
        os.remove(temp_path)
        return jsonify({"error": "duplicate", "cnic": matched_cnic}), 409
        
    img_final_path = f"backend/images_data/{cnic}.jpg"
    os.rename(temp_path, img_final_path)
    
    execute_query(
        "INSERT INTO CRIMINAL (CNIC, Name, Gender, Date_Of_Birth, Race, Image_Path) VALUES (%s, %s, %s, %s, %s, %s)",
        (cnic, data['name'], data['gender'], data['dob'], data['race'], img_final_path)
    )
    return jsonify({"success": True})

def _recalculate_priors(cnic):
    crimes = execute_query("SELECT Record_ID, Crime_Date FROM CRIME_RECORD WHERE CNIC = %s ORDER BY Crime_Date ASC", (cnic,), fetch=True) or []
    for i, crime in enumerate(crimes):
        execute_query("UPDATE CRIME_RECORD SET Prior_Crimes_Count = %s WHERE Record_ID = %s", (i, crime['Record_ID']))

def _calculate_severity(crime_type):
    ctype = crime_type.lower()
    high = ["murder", "homicide", "terror", "rape", "kidnap"]
    med = ["assault", "robbery", "armed", "fraud", "arson"]
    if any(x in ctype for x in high): return 0.9
    if any(x in ctype for x in med): return 0.6
    return 0.4

@app.route('/api/crime/add', methods=['POST'])
def add_crime():
    data = request.json
    lat = data.get('lat')
    lng = data.get('lng')
    
    if not lat or not lng:
        lat, lng = geocode_address(data['location'])
    
    severity = _calculate_severity(data['type'])
    
    execute_query(
        "INSERT INTO CRIME_RECORD (CNIC, Crime_Type, Crime_Date, Crime_Location, Latitude, Longitude, Mental_State, Case_Status, Severity_Score, Prior_Crimes_Count, Notes) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (data['cnic'], data['type'], data['date'], data['location'], lat, lng, data['mental_state'], data['status'], severity, 0, data.get('notes', ''))
    )
    _recalculate_priors(data['cnic'])
    return jsonify({"success": True})

@app.route('/api/map-picker-html')
def get_map_picker_html():
    import folium
    m = folium.Map(location=[31.5204, 74.3587], zoom_start=12, tiles="cartodbdark_matter")
    
    # Add Search UI inside the map
    search_html = """
    <div style="position: absolute; top: 10px; left: 50px; z-index: 1000; display: flex; gap: 5px; width: calc(100% - 60px);">
        <input type="text" id="inner-search" placeholder="Enter area name (e.g., London, UK)..." style="flex: 1; padding: 10px; border-radius: 4px; border: 1px solid #00FFD1; background: rgba(0,0,0,0.8); color: white; font-family: sans-serif;">
        <button onclick="innerSearch()" id="inner-btn" style="padding: 10px 20px; background: #00FFD1; color: black; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; font-family: sans-serif;">FLY</button>
    </div>
    """
    m.get_root().html.add_child(folium.Element(search_html))
    
    script = """
    <script>
    var marker;
    function findMap() {
        for (var key in window) {
            if (key.startsWith('map_') && window[key] instanceof L.Map) return window[key];
        }
        return null;
    }
    function innerSearch() {
        var q = document.getElementById('inner-search').value;
        if (!q) return;
        
        var btn = document.getElementById('inner-btn');
        btn.innerText = '...';
        
        fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + encodeURIComponent(q))
            .then(r => r.json())
            .then(data => {
                btn.innerText = 'FLY';
                if(data && data.length > 0) {
                    var mapObj = findMap();
                    if (mapObj) {
                        mapObj.setView([data[0].lat, data[0].lon], 14);
                        // Drop a visual pulse
                        L.circle([data[0].lat, data[0].lon], {radius: 400, color: '#00FFD1', fillOpacity: 0.3}).addTo(mapObj);
                    }
                } else {
                    alert('Area not found on global map.');
                }
            })
            .catch(e => {
                btn.innerText = 'FLY';
                alert('Search error: ' + e.message);
            });
    }
    function onMapClick(e) {
        var mapObj = findMap();
        if (!mapObj) return;
        if (marker) { marker.setLatLng(e.latlng); } 
        else { marker = L.marker(e.latlng).addTo(mapObj); }
        window.parent.postMessage({ type: 'locationSelected', lat: e.latlng.lat, lng: e.latlng.lng }, '*');
    }
    var initInterval = setInterval(function() {
        var mapObj = findMap();
        if (mapObj) {
            mapObj.on('click', onMapClick);
            clearInterval(initInterval);
        }
    }, 500);
    </script>
    """
    m.get_root().header.add_child(folium.Element(script))
    return m.get_root().render()

@app.route('/api/crime/<int:record_id>', methods=['GET', 'DELETE'])
def handle_crime_record(record_id):
    if request.method == 'GET':
        crime = execute_query("SELECT * FROM CRIME_RECORD WHERE Record_ID = %s", (record_id,), fetch=True)
        if not crime: return jsonify({"error": "not found"}), 404
        profile = execute_query("SELECT * FROM CRIMINAL WHERE CNIC = %s", (crime[0]['CNIC'],), fetch=True)[0]
        return jsonify({"crime": crime[0], "profile": profile})
        
    elif request.method == 'DELETE':
        crime = execute_query("SELECT CNIC FROM CRIME_RECORD WHERE Record_ID = %s", (record_id,), fetch=True)
        if not crime: return jsonify({"error": "not found"}), 404
        cnic = crime[0]['CNIC']
        execute_query("DELETE FROM CRIME_RECORD WHERE Record_ID = %s", (record_id,))
        _recalculate_priors(cnic)
        return jsonify({"success": True})

@app.route('/api/criminal/<cnic>', methods=['DELETE'])
def delete_criminal(cnic):
    # Cascades will handle crimes, we just delete the image
    img_path = f"backend/images_data/{cnic}.jpg"
    if os.path.exists(img_path): os.remove(img_path)
    execute_query("DELETE FROM CRIMINAL WHERE CNIC = %s", (cnic,))
    return jsonify({"success": True})

# ---------------------------------------------------------
# HOTSPOTS & EXPORTS
# ---------------------------------------------------------
@app.route('/api/search/locations')
def search_locations():
    query = request.args.get('q', '').lower()
    q = "SELECT DISTINCT Crime_Location, Latitude, Longitude FROM CRIME_RECORD WHERE Latitude IS NOT NULL"
    locs = execute_query(q, fetch=True) or []
    
    if not query: 
        return jsonify([])
        
    from backend.search_module import search_suggestions
    
    # Extract just the location names for the hybrid search engine
    corpus = [l['Crime_Location'] for l in locs if l['Crime_Location']]
    suggestions = search_suggestions(query, corpus)
    
    matches = []
    # Re-map the suggestions back to their coordinates
    for s in suggestions:
        loc_data = next((l for l in locs if l['Crime_Location'] == s['value']), None)
        if loc_data:
            matches.append({
                "name": loc_data['Crime_Location'],
                "lat": float(loc_data['Latitude']),
                "lng": float(loc_data['Longitude']),
                "confidence": s['confidence']
            })
            
    return jsonify(matches[:5])

@app.route('/api/hotspots')
def get_hotspots():
    import pandas as pd
    crimes = execute_query("SELECT Crime_Type, Crime_Date, Latitude, Longitude FROM CRIME_RECORD WHERE Latitude IS NOT NULL", fetch=True) or []
    if not crimes:
        return jsonify({"map_html": "<h2 style='color:white;text-align:center;padding:50px;'>No Crime Data Found</h2>", "hotspots": []})
    
    df = pd.DataFrame(crimes)
    map_html, hotspots = generate_hotspot_map(df)
    return jsonify({"map_html": map_html, "hotspots": hotspots})

@app.route('/api/export/pdf')
def export_pdf():
    id_ = request.args.get('id')
    type_ = request.args.get('type') # 'full' (CNIC) or 'crime' (Record_ID)
    
    if type_ == 'full':
        cnic = id_
        profile = execute_query("SELECT * FROM CRIMINAL WHERE CNIC = %s", (cnic,), fetch=True)[0]
        crimes = execute_query("SELECT * FROM CRIME_RECORD WHERE CNIC = %s ORDER BY Crime_Date DESC", (cnic,), fetch=True) or []
    else:
        crime = execute_query("SELECT * FROM CRIME_RECORD WHERE Record_ID = %s", (id_,), fetch=True)[0]
        profile = execute_query("SELECT * FROM CRIMINAL WHERE CNIC = %s", (crime['CNIC'],), fetch=True)[0]
        crimes = [crime]
        cnic = profile['CNIC']
        
    likelihood = None
    if crimes:
        # Just use the first one for likelihood
        profile['age_at_latest_crime'] = 30 # placeholder for logic
        likelihood = predict_likelihood(profile, crimes[0], WORLD_STATE)
    else:
        likelihood = {"probability": 0, "danger_level": "Low", "predicted_days": 365, "shap": []}

    filename = f"report_{cnic}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    path = os.path.join("exports", filename)
    generate_criminal_report(profile, crimes, likelihood, path)
    return send_file(path, as_attachment=True)

# ---------------------------------------------------------
# INITIALIZATION
# ---------------------------------------------------------
def initialize_system():
    init_db()
    
    if not os.path.exists("backend/csv_data/train_enriched.csv"):
        print("Enriching COMPAS data...")
        enrich_data()
        
    if not os.path.exists("backend/models/xgb_model.pkl"):
        print("Training models...")
        train_models()

if __name__ == '__main__':
    initialize_system()
    webview.create_window('THEMIS - AI Criminal Intelligence Platform', app, width=1400, height=900, background_color='#050811')
    webview.start(debug=True)
