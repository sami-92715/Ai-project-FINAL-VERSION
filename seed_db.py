from backend.db import execute_query, init_db
from datetime import date, timedelta
import random

def seed_data():
    init_db()
    
    # Check if data already exists
    if execute_query("SELECT COUNT(*) as count FROM CRIMINAL", fetch=True)[0]['count'] > 0:
        print("Database already contains data.")
        return

    sample_criminals = [
        ("PK1234567890123", "John 'The Ghost' Doe", "Male", "1985-05-20", "Caucasian"),
        ("PK9876543210987", "Sarah 'Blaze' Miller", "Female", "1992-11-12", "African-American"),
        ("PK5555555555555", "Victor 'Cipher' Vance", "Male", "1978-02-28", "Hispanic")
    ]
    
    crime_types = ["Murder", "Armed Robbery", "Fraud", "Assault", "Drug Trafficking", "Cyber Terrorism"]
    mental_states = ["Calm", "Aggressive", "Unstable", "Psychotic", "Paranoid"]
    case_statuses = ["Open", "Under Investigation", "Convicted", "Resolved"]
    locations = ["123 Main St, Karachi", "45 Industrial Area, Lahore", "Sector F-7, Islamabad"]

    for cnic, name, gender, dob, race in sample_criminals:
        execute_query(
            "INSERT INTO CRIMINAL (CNIC, Name, Gender, Date_Of_Birth, Race) VALUES (%s, %s, %s, %s, %s)",
            (cnic, name, gender, dob, race)
        )
        
        # Add 2-3 crimes for each
        for i in range(random.randint(2, 4)):
            cdate = date.today() - timedelta(days=random.randint(30, 1000))
            execute_query(
                "INSERT INTO CRIME_RECORD (CNIC, Crime_Type, Crime_Date, Crime_Location, Latitude, Longitude, Mental_State, Case_Status, Severity_Score) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (cnic, random.choice(crime_types), cdate, random.choice(locations), 24.8607 + random.random()*0.1, 67.0011 + random.random()*0.1, random.choice(mental_states), random.choice(case_statuses), random.choice([0.4, 0.6, 0.9]))
            )
            
    print("Database seeded with sample data.")

if __name__ == "__main__":
    seed_data()
