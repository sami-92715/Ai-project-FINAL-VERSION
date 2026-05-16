import sys
import os
sys.path.append(os.path.abspath("backend"))

from db import execute_query

target_cnic = '36302-9822010-3'

print("Deleting dummy crime records...")
execute_query("DELETE FROM CRIME_RECORD WHERE CNIC != %s", (target_cnic,))

print("Deleting dummy criminals...")
execute_query("DELETE FROM CRIMINAL WHERE CNIC != %s", (target_cnic,))

print("Verifying...")
criminals = execute_query("SELECT CNIC, Name FROM CRIMINAL", fetch=True)
print("Remaining Criminals:", criminals)

crimes = execute_query("SELECT Record_ID, CNIC, Crime_Type FROM CRIME_RECORD", fetch=True)
print("Remaining Crimes:", len(crimes))
