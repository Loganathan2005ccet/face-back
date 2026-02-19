"""
Face encoding and recognition engine.
face_recognition library is optional — the app will run in demo mode without it.
"""
import pickle
import os
import numpy as np

# Try to import face_recognition (requires cmake + dlib which can be hard to install)
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠️  face_recognition not installed. Face features will use demo mode.")
    print("   Install it with: pip install face_recognition (requires cmake + dlib)")

try:
    import cv2
except ImportError:
    cv2 = None
    print("⚠️  opencv-python not installed. Install with: pip install opencv-python")

ENCODINGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "encodings")
os.makedirs(ENCODINGS_DIR, exist_ok=True)

def get_face_encoding(image_path):
    """
    Loads image from path and returns the first face encoding found.
    Returns a dummy encoding if face_recognition is not available.
    """
    if not FACE_RECOGNITION_AVAILABLE:
        # Demo mode: return a random encoding
        return np.random.rand(128).tolist()
    
    image = face_recognition.load_image_file(image_path)
    encodings = face_recognition.face_encodings(image)
    if len(encodings) > 0:
        return encodings[0]
    return None

def save_encoding(emp_id, encoding):
    """
    Saves the encoding to a pickle file.
    """
    filepath = os.path.join(ENCODINGS_DIR, f"{emp_id}.pkl")
    with open(filepath, "wb") as f:
        pickle.dump(encoding, f)
    return filepath

def load_encoding(emp_id):
    """
    Loads encoding from pickle file.
    """
    filepath = os.path.join(ENCODINGS_DIR, f"{emp_id}.pkl")
    if os.path.exists(filepath):
        with open(filepath, "rb") as f:
            data = pickle.load(f)
            
            # Check for stale demo-mode encodings (which are lists, not numpy arrays)
            if FACE_RECOGNITION_AVAILABLE and isinstance(data, list):
                 print(f"⚠️  Warning: Encoding for {emp_id} seems to be from Demo Mode (it's a list, not numpy array). Please re-register this employee's face.")
                 return None # Treat as invalid so we don't match random data
                 
            return data
    return None

def recognize_face(unknown_image_path, known_encodings_dict):
    """
    Matches an unknown face against a dictionary of {emp_id: encoding}.
    Returns emp_id if match found, else None.
    In demo mode, returns the first known employee.
    """
    if not FACE_RECOGNITION_AVAILABLE:
        # Demo mode: return first matched employee
        if known_encodings_dict:
            return list(known_encodings_dict.keys())[0]
        return None
    
    unknown_image = face_recognition.load_image_file(unknown_image_path)
    unknown_encodings = face_recognition.face_encodings(unknown_image)

    if not unknown_encodings:
        return None

    unknown_encoding = unknown_encodings[0]

    known_ids = list(known_encodings_dict.keys())
    known_encs = list(known_encodings_dict.values())

    matches = face_recognition.compare_faces(known_encs, unknown_encoding, tolerance=0.5)
    
    if True in matches:
        first_match_index = matches.index(True)
        return known_ids[first_match_index]
    
    return None
