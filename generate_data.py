import pandas as pd
import numpy as np
import os

def generate_synthetic_data(filepath):
    np.random.seed(42)
    n_samples = 1000
    
    data = {
        'Is_Male': np.random.choice([True, False], n_samples),
        'Age': np.random.randint(18, 70, n_samples),
        'Race': np.random.choice(['African-American', 'Caucasian', 'Hispanic', 'Asian', 'Native American'], n_samples),
        'Number_Of_Juvenile_Felonies': np.random.randint(0, 5, n_samples),
        'Decile_Score': np.random.randint(1, 11, n_samples),
        'Number_Of_Juvenile_Misdemeanors': np.random.randint(0, 5, n_samples),
        'Number_Of_Other_Juvenile_Offenses': np.random.randint(0, 5, n_samples),
        'Number_Of_Prior_Offenses': np.random.randint(0, 20, n_samples),
        'Days_Before_Screening_Arrest': np.random.randint(-100, 100, n_samples),
        'Is_Recidivist': np.random.choice([True, False], n_samples),
        'Days_In_Custody': np.random.randint(1, 500, n_samples),
        'Is_Violent_Recidivist': np.random.choice([True, False], n_samples),
        'Violence_Decile_Score': np.random.randint(1, 11, n_samples),
        'Two_Year_Recidivist': np.random.choice([0, 1], n_samples),
    }
    
    df = pd.DataFrame(data)
    df.to_csv(filepath, index=False)
    print(f"Synthetic data generated at {filepath}")

if __name__ == "__main__":
    csv_path = "backend/csv_data/train.csv"
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    generate_synthetic_data(csv_path)
