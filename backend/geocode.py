import requests
import os

# Get API Key from environment or variable
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

def geocode_address(address):
    """
    Returns (lat, lng) for a given address string.
    Prioritizes ArcGIS (most accurate for residential blocks) with Nominatim as fallback.
    """
    if not address: return 31.5204, 74.3587
    
    # Pre-process: Remove "House no", "Flat no", etc. which confuse standard APIs
    clean_address = address
    for noise in ["House no", "House #", "Plot no", "Plot #", "Flat no"]:
        if noise in clean_address:
            clean_address = clean_address.split(noise)[0].strip()

    search_queries = [address, clean_address]
    if "Lahore" not in address:
        search_queries.append(f"{clean_address}, Lahore, Pakistan")

    for q in search_queries:
        # 1. Try ArcGIS (Superior for Pakistani blocks)
        try:
            url = f"https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?f=json&singleLine={q}&maxLocations=1"
            res = requests.get(url, timeout=5).json()
            if res.get("candidates"):
                loc = res["candidates"][0]["location"]
                score = res["candidates"][0].get("score", 0)
                if score > 50: # Only accept if reasonably confident
                    return float(loc["y"]), float(loc["x"])
        except: pass

        # 2. Try Nominatim (OSM)
        try:
            url = f"https://nominatim.openstreetmap.org/search?q={q}&format=json&limit=1"
            headers = {'User-Agent': 'Themis-Intelligence-System'}
            res = requests.get(url, headers=headers, timeout=5).json()
            if res: return float(res[0]["lat"]), float(res[0]["lon"])
        except: pass

    # 3. Last Resort: Google (if key provided)
    if GOOGLE_MAPS_API_KEY:
        try:
            url = f"https://maps.googleapis.com/maps/api/geocode/json?address={address}&key={GOOGLE_MAPS_API_KEY}"
            res = requests.get(url, timeout=5).json()
            if res["status"] == "OK":
                loc = res["results"][0]["geometry"]["location"]
                return loc["lat"], loc["lng"]
        except: pass
        
    return 31.5204, 74.3587 # Default to city center if completely lost
