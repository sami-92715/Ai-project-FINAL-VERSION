import folium
from sklearn.cluster import KMeans
import pandas as pd
from collections import Counter

def generate_hotspot_map(df):
    """
    df contains: Latitude, Longitude, Crime_Type, Crime_Date
    Returns: map_html string, list of hotspots
    Hotspot definition: A cluster is called a hotspot if it has >= 7 crimes
    """
    if df.empty or len(df) == 0:
        return "", []
        
    # Work on a clean subset only — avoids KMeans length mismatch
    df = df.dropna(subset=["Latitude", "Longitude"]).copy()
    df["Latitude"] = df["Latitude"].astype(float)
    df["Longitude"] = df["Longitude"].astype(float)
    coords = df[["Latitude", "Longitude"]].values
    
    # Calculate map center
    if len(coords) > 0:
        center_lat = df['Latitude'].mean()
        center_lng = df['Longitude'].mean()
        zoom = 12 if len(coords) < 7 else 11
    else:
        center_lat, center_lng, zoom = 0, 0, 2

    m = folium.Map(location=[center_lat, center_lng], zoom_start=zoom, tiles="cartodbdark_matter")

    # Add JS bridge for panning/zooming from parent window
    script = """
    <script>
    function findMap() {
        for (var key in window) {
            if (key.startsWith('map_') && window[key] && window[key].setView) return window[key];
        }
        return null;
    }
    window.addEventListener('message', function(event) {
        if (event.data.type === 'panTo') {
            var mapObj = findMap();
            if (mapObj) {
                mapObj.setView([event.data.lat, event.data.lng], event.data.zoom || 15);
                // Drop a temporary ping to highlight the searched location
                L.circle([event.data.lat, event.data.lng], {radius: 300, color: '#00FFD1', fillOpacity: 0.3}).addTo(mapObj);
            }
        }
    });
    </script>
    """
    m.get_root().header.add_child(folium.Element(script))

    if len(coords) < 7 and len(coords) > 0:
        # Just plot the points we have
        for _, row in df.iterrows():
            folium.CircleMarker(
                location=[row['Latitude'], row['Longitude']],
                radius=5, color="#00FFD1", fill=True, fillColor="#00FFD1", fillOpacity=0.7,
                tooltip=f"{row['Crime_Type']} ({row['Crime_Date']})"
            ).add_to(m)
        return m.get_root().render(), []

    if len(coords) == 0:
        return m.get_root().render(), []
    
    # Plot individual crimes (small teal dots)
    for _, row in df.iterrows():
        folium.CircleMarker(
            location=[row['Latitude'], row['Longitude']],
            radius=3,
            color="#00FFD1",
            fill=True,
            fillColor="#00FFD1",
            fillOpacity=0.5,
            tooltip=f"{row['Crime_Type']} ({row['Crime_Date']})"
        ).add_to(m)
    # Analyze Clusters
    # Use sqrt-based clustering to avoid too few clusters (which causes outliers to skew centroids)
    n_clusters = max(2, int(len(coords) ** 0.5))
    n_clusters = min(n_clusters, len(coords))  # can't have more clusters than points
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df['Cluster'] = kmeans.fit_predict(coords)
    
    hotspots = []
    for cluster_id in range(n_clusters):
        cluster_data = df[df['Cluster'] == cluster_id]
        if len(cluster_data) >= 7:
            centroid = kmeans.cluster_centers_[cluster_id]
            
            # Most frequent crime
            counts = Counter(cluster_data['Crime_Type'])
            top_crime = counts.most_common(1)[0][0]
            
            hotspots.append({
                "id": int(cluster_id),
                "count": int(len(cluster_data)),
                "primary_type": str(top_crime),
                "centroid": [float(centroid[0]), float(centroid[1])]
            })
            
            # Calculate dynamic radius based on spread (max distance from centroid)
            # Default to 25 if data is tight, but expand for scattered crimes
            dists = []
            for _, r in cluster_data.iterrows():
                # Cast to float to avoid Decimal vs Float TypeError
                r_lat = float(r['Latitude'])
                r_lng = float(r['Longitude'])
                d = ((r_lat - centroid[0])**2 + (r_lng - centroid[1])**2)**0.5
                dists.append(d)
            
            # Convert coordinate distance to a reasonable visual radius (approximate)
            dynamic_radius = max(25, min(60, sum(dists)/len(dists) * 5000))
            
            # Draw pulsing red circle
            folium.CircleMarker(
                location=[centroid[0], centroid[1]],
                radius=dynamic_radius,
                color="#FF3B5C",
                weight=3,
                fill=True,
                fillColor="#FF3B5C",
                fillOpacity=0.3,
                tooltip=f"<b>Hotspot #{cluster_id}</b><br>{len(cluster_data)} incidents<br>Primary: {top_crime}"
            ).add_to(m)
            
    return m.get_root().render(), hotspots
