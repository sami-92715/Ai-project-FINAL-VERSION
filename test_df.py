from deepface import DeepFace
import os

print("Testing deepface...")
db_path = os.path.join("backend", "images_data")
img_path = os.path.join(db_path, "36302-9822010-3.jpg")

try:
    results = DeepFace.find(
        img_path=img_path,
        db_path=db_path,
        model_name="VGG-Face",
        distance_metric="cosine",
        enforce_detection=False,
        detector_backend="opencv",
        silent=True
    )
    
    print("Results:", results)
    if len(results) > 0 and not results[0].empty:
        df = results[0]
        print("Columns:", df.columns.tolist())
        best_match = df.iloc[0]
        print("Best match distance metric:")
        for col in df.columns:
            print(f"  {col}: {best_match[col]}")
            
except Exception as e:
    print(f"Error: {e}")
