CREATE DATABASE IF NOT EXISTS themis;
USE themis;

CREATE TABLE IF NOT EXISTS CRIMINAL (
    CNIC VARCHAR(20) PRIMARY KEY,
    Criminal_ID INT AUTO_INCREMENT UNIQUE,
    Name VARCHAR(100) NOT NULL,
    Gender ENUM('Male', 'Female', 'Other') NOT NULL,
    Date_Of_Birth DATE NOT NULL,
    Race VARCHAR(50) NOT NULL,
    Registration_Date DATE DEFAULT (CURDATE()),
    Image_Path VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS CRIME_RECORD (
    Record_ID INT AUTO_INCREMENT PRIMARY KEY,
    CNIC VARCHAR(20) NOT NULL,
    Crime_Type VARCHAR(100) NOT NULL,
    Crime_Date DATE NOT NULL,
    Crime_Location VARCHAR(255),
    Latitude DECIMAL(10, 7),
    Longitude DECIMAL(10, 7),
    Mental_State ENUM(
        'Calm', 'Aggressive', 'Unstable', 'Psychotic',
        'Paranoid', 'Depressed', 'Anxious', 'Manipulative',
        'Remorseful', 'Dissociative'
    ) NOT NULL,
    Case_Status ENUM('Open', 'Under Investigation', 'Convicted', 'Resolved', 'Closed', 'Acquitted') NOT NULL DEFAULT 'Open',
    Severity_Score DECIMAL(3,2),
    Prior_Crimes_Count INT,
    Notes TEXT,
    FOREIGN KEY (CNIC) REFERENCES CRIMINAL(CNIC) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS COMPAS_TRAINING_DATA (
    Compas_ID INT AUTO_INCREMENT PRIMARY KEY,
    Is_Male BOOLEAN,
    Age INT,
    Race VARCHAR(50),
    Number_Of_Juvenile_Felonies INT,
    Decile_Score INT,
    Number_Of_Juvenile_Misdemeanors INT,
    Number_Of_Other_Juvenile_Offenses INT,
    Number_Of_Prior_Offenses INT,
    Days_Before_Screening_Arrest INT,
    Is_Recidivist BOOLEAN,
    Days_In_Custody INT,
    Is_Violent_Recidivist BOOLEAN,
    Violence_Decile_Score INT,
    Two_Year_Recidivist INT,
    World_State TINYINT DEFAULT 0,
    Mental_State_Score DECIMAL(3,2)
);
