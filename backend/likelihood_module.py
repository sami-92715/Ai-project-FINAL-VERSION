import pandas as pd
import numpy as np
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from lifelines import CoxPHFitter
import shap
from sklearn.preprocessing import LabelEncoder

MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")
CSV_DIR = os.path.join(os.path.dirname(__file__), "csv_data")

def enrich_data():
    input_path = os.path.join(CSV_DIR, "train.csv")
    output_path = os.path.join(CSV_DIR, "train_enriched.csv")
    
    if not os.path.exists(input_path):
        print("Warning: train.csv not found. Models will need it to train.")
        return
        
    df = pd.read_csv(input_path)
    
    # 1. world_state - FIX: Remove data leakage. 
    # Use a random distribution for training to simulate different environments 
    # without using the 'Two_Year_Recidivist' label as a source.
    np.random.seed(42)
    df['world_state'] = np.random.choice([0, 1], size=len(df))
    
    # 2. mental_state_score
    def get_mental_score(score):
        if score >= 8: return 0.8
        if score >= 5: return 0.5
        return 0.3
    
    df['mental_state_score'] = df['Violence_Decile_Score'].apply(get_mental_score)
    
    # 3. age and priors (Map to expected feature names)
    df['Age'] = df['age_at_screening']
    df['Number_Of_Prior_Offenses'] = df['priors_count']
    df['Is_Recidivist'] = df['Two_Year_Recidivist']
    
    df.to_csv(output_path, index=False)
    print("Enrichment complete.")

def train_models():
    enriched_path = os.path.join(CSV_DIR, "train_enriched.csv")
    if not os.path.exists(enriched_path):
        enrich_data()
        
    if not os.path.exists(enriched_path): return
        
    df = pd.read_csv(enriched_path)
    
    le = LabelEncoder()
    df['race_encoded'] = le.fit_transform(df['Race'])
    
    features = [
        'Is_Male', 'Age', 'race_encoded', 'Number_Of_Juvenile_Felonies',
        'Number_Of_Juvenile_Misdemeanors', 'Number_Of_Other_Juvenile_Offenses',
        'Number_Of_Prior_Offenses', 'Days_Before_Screening_Arrest',
        'Days_In_Custody', 'world_state', 'mental_state_score'
    ]
    
    X = df[features].astype(float)
    y = df['Two_Year_Recidivist']
    
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(
            n_estimators=150, max_depth=5, max_features='log2', 
            min_samples_leaf=4, class_weight='balanced', random_state=42
        ))
    ])
    pipeline.fit(X, y)
    
    # Save the pipeline instead of just the classifier
    joblib.dump(pipeline, os.path.join(MODELS_DIR, "xgb_model.pkl"))
    
    # CoxPH
    cph_cols = list(dict.fromkeys(features + ['Is_Recidivist']))
    df_cph = df[cph_cols].copy()
    df_cph['duration'] = df_cph['Days_In_Custody'].clip(lower=1)
    df_cph = df_cph.drop(columns=['Days_In_Custody'])
    
    cph = CoxPHFitter(penalizer=0.1)
    cph.fit(df_cph, duration_col='duration', event_col='Is_Recidivist')
    
    joblib.dump(cph, os.path.join(MODELS_DIR, "cph_model.pkl"))
    joblib.dump(le, os.path.join(MODELS_DIR, "race_encoder.pkl"))

def get_models():
    xgb_path = os.path.join(MODELS_DIR, "xgb_model.pkl")
    cph_path = os.path.join(MODELS_DIR, "cph_model.pkl")
    le_path = os.path.join(MODELS_DIR, "race_encoder.pkl")
    
    if not (os.path.exists(xgb_path) and os.path.exists(cph_path)):
        train_models()
        
    return joblib.load(xgb_path), joblib.load(cph_path), joblib.load(le_path)

def _derive_decile(severity_score):
    if severity_score >= 0.9: return 9
    if severity_score >= 0.6: return 6
    return 3

def _derive_violence_decile(mental_state):
    high = ["Psychotic", "Aggressive", "Paranoid", "Unstable"]
    medium = ["Depressed", "Anxious", "Dissociative"]
    if mental_state in high: return 9
    if mental_state in medium: return 6
    return 3

def _mental_state_score(mental_state):
    high = ["Psychotic", "Aggressive", "Paranoid", "Unstable"]
    medium = ["Depressed", "Anxious", "Dissociative"]
    if mental_state in high: return 0.8
    if mental_state in medium: return 0.5
    return 0.3

def predict_likelihood(criminal, latest_crime, world_state):
    try:
        clf, cph, le = get_models()
    except:
        return {"probability": 0, "danger_level": "Low", "predicted_days": 0, "shap": []}
    
    try: race_enc = le.transform([criminal['Race']])[0]
    except: race_enc = 0
        
    features_dict = {
        "Is_Male": 1 if criminal["Gender"] == "Male" else 0,
        "Age": criminal.get("age_at_latest_crime", 30),
        "race_encoded": race_enc,
        "Number_Of_Juvenile_Felonies": 0,
        "Number_Of_Juvenile_Misdemeanors": 0,
        "Number_Of_Other_Juvenile_Offenses": 0,
        "Number_Of_Prior_Offenses": latest_crime.get("Prior_Crimes_Count", 0) * 1.2,
        "Days_Before_Screening_Arrest": 0,
        "Days_In_Custody": criminal.get("days_in_custody", 30),
        "world_state": world_state,
        "mental_state_score": _mental_state_score(latest_crime.get("Mental_State", "Calm"))
    }
    
    feat_values = list(features_dict.values())
    
    # Pipeline contains scaler + classifier
    prob = clf.predict_proba([feat_values])[0][1]
    danger_level = "High" if prob >= 0.7 else "Medium" if prob >= 0.3 else "Low"
    
    # CoxPH Time
    surv = cph.predict_survival_function(pd.DataFrame([features_dict]))
    median_time = surv[surv < 0.5].idxmax()
    predicted_days = int(median_time.iloc[0]) if not pd.isna(median_time).any() else 365

    # SHAP
    # Use the classifier inside the pipeline for SHAP
    explainer = shap.TreeExplainer(clf.named_steps['classifier'])
    # SHAP values need scaled data
    scaled_feat = clf.named_steps['scaler'].transform([feat_values])
    shap_values = explainer.shap_values(scaled_feat)
    
    feature_names = list(features_dict.keys())
    
    # Handle SHAP return types (List of arrays, 3D array, or 2D array)
    if isinstance(shap_values, list):
        vals = shap_values[1][0]
    elif len(getattr(shap_values, 'shape', [])) == 3:
        vals = shap_values[0, :, 1]
    else:
        vals = shap_values[0]
        
    shap_data = [{"feature": feature_names[i], "value": float(v)} for i, v in enumerate(vals)]
    shap_data = sorted(shap_data, key=lambda x: abs(x['value']), reverse=True)[:3]

    return {
        "probability": round(float(prob) * 100, 1),
        "danger_level": danger_level,
        "predicted_days": predicted_days,
        "shap": shap_data
    }
