import sys
import os
sys.path.append(os.path.abspath("backend"))

from db import execute_query
from geocode import geocode_address

print("Repairing crime record coordinates...")
records = execute_query("SELECT Record_ID, Crime_Location FROM CRIME_RECORD", fetch=True) or []

for r in records:
    loc = r['Crime_Location']
    print(f"Geocoding: {loc}")
    lat, lng = geocode_address(loc)
    if lat and lng:
        print(f" -> Found: {lat}, {lng}")
        execute_query("UPDATE CRIME_RECORD SET Latitude = %s, Longitude = %s WHERE Record_ID = %s", (lat, lng, r['Record_ID']))
    else:
        print(" -> Failed to geocode.")

print("Repair Complete.")
