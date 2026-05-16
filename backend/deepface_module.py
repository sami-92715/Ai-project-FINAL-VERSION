from deepface import DeepFace
import os
import cv2

IMAGES_DIR = os.path.join(os.path.dirname(__file__), "images_data")

def find_best_match(img_path):
    """
    Finds the best match in images_data/ using DeepFace.
    Filename should be CNIC.jpg
    """
    if not os.path.exists(IMAGES_DIR):
        os.makedirs(IMAGES_DIR)
        return None

    try:
        # DeepFace.find returns a list of dataframes
        results = DeepFace.find(
            img_path=img_path,
            db_path=IMAGES_DIR,
            model_name="VGG-Face",
            distance_metric="cosine",
            enforce_detection=False,
            detector_backend="opencv",
            silent=True
        )
        
        if len(results) > 0 and not results[0].empty:
            # results[0] is the dataframe for the first image
            best_match = results[0].iloc[0]
            # distance < 0.4 threshold
            if best_match['distance'] < 0.4:
                identity = best_match['identity']
                # identity is the path. Extract CNIC from filename
                filename = os.path.basename(identity)
                cnic = os.path.splitext(filename)[0]
                return cnic
                
    except Exception as e:
        print(f"DeepFace Match Error: {e}")
        
    return None

def is_already_registered(img_path):
    return find_best_match(img_path) is not None
