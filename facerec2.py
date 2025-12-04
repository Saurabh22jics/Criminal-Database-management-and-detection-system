# facerec2.py
import cv2
import numpy as np
import os

# Haar Cascade file
haar_cascade = cv2.CascadeClassifier('face_cascade.xml')

# Global model cache: stores (model, names, last_file_count) to avoid retraining
_model_cache = {'model': None, 'names': None, 'file_count': None}


# -------------------------------
# FACE DETECTION FUNCTION
# -------------------------------
def detect_faces(gray_frame):
    faces = haar_cascade.detectMultiScale(gray_frame, scaleFactor=1.3, minNeighbors=5)
    return faces


# -------------------------------
# TRAINING FUNCTION
# -------------------------------
def train_model():
    global _model_cache
    
    model = cv2.face.LBPHFaceRecognizer_create()
    model.setThreshold(100.0)  # Confidence distance threshold

    dataset_path = 'face_samples2'
    
    # Count image files to detect if training data changed
    current_file_count = 0
    if os.path.exists(dataset_path):
        for root, dirs, files in os.walk(dataset_path):
            for filename in files:
                if os.path.splitext(filename)[1].lower() in ['.png', '.jpg', '.jpeg', '.pgm']:
                    current_file_count += 1
    
    # Return cached model if file count hasn't changed
    if (_model_cache['model'] is not None and 
        _model_cache['file_count'] == current_file_count):
        return (_model_cache['model'], _model_cache['names'])
    
    images, labels, names = [], [], {}
    person_id = 0
    (img_width, img_height) = (112, 92)  # Standard size for LBPH

    for root, dirs, files in os.walk(dataset_path):
        for dirname in dirs:
            names[person_id] = dirname
            folder_path = os.path.join(dataset_path, dirname)

            for filename in os.listdir(folder_path):
                ext = os.path.splitext(filename)[1].lower()
                if ext not in ['.png', '.jpg', '.jpeg', '.pgm']:
                    print(f"Skipping {filename}, wrong file type")
                    continue

                img_path = os.path.join(folder_path, filename)
                img_gray = cv2.imread(img_path, 0)

                if img_gray is not None:
                    # IMPORTANT: Resize to standard size (112×92) to match recognition size
                    img_resized = cv2.resize(img_gray, (img_width, img_height))
                    images.append(img_resized)
                    labels.append(person_id)

            person_id += 1

    if len(images) == 0:
        print("ERROR: No training images found!")
        return None, None

    images = np.array(images)
    labels = np.array(labels)

    model.train(images, labels)
    
    # Cache the trained model
    _model_cache['model'] = model
    _model_cache['names'] = names
    _model_cache['file_count'] = current_file_count

    return model, names


# -------------------------------
# RECOGNITION FUNCTION
# -------------------------------
def recognize_face(model, frame, gray_frame, face_coords, names):
    (img_width, img_height) = (112, 92)
    recognized = []
    for (x, y, w, h) in face_coords:
        try:
            face_gray = gray_frame[y:y + h, x:x + w]
            face_resized = cv2.resize(face_gray, (img_width, img_height))
            prediction, confidence = model.predict(face_resized)
        except Exception:
            # skip this face if any error occurs
            continue

        if confidence < 100:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            name = names.get(prediction, "Unknown")
            cv2.putText(frame, name, (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        else:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)
            name = "Unknown"
            cv2.putText(frame, name, (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

        recognized.append((name, confidence))

    return frame, recognized
