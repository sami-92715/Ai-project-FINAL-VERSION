import requests

address = "LDA J block House no 1152j Lahore, Pakistan"
url = f"https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?f=json&singleLine={address}&outFields=Addr_type"
res = requests.get(url).json()

if res.get("candidates"):
    best = res["candidates"][0]
    print(f"ArcGIS Match: {best['address']}")
    print(f"Coords: {best['location']['y']}, {best['location']['x']}")
else:
    print("ArcGIS No match")
