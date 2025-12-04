# import required modules
# The OS module in Python provides functions for interacting with the operating system. 
import cv2, numpy, os
import pymysql

#using face_cascade.xml file for recognition
haar_cascade = cv2.CascadeClassifier('face_cascade.xml')

# Global model cache: stores (model, names, last_file_count) to avoid retraining
_model_cache = {'model': None, 'names': None, 'file_count': None}

def train_model():
    global _model_cache
    
#     Pre-built face recognition models
#     OpenCV supports local binary patterns histograms (or shortly LBPH), eigenface and fisherface methods. We can run them all within opencv.
    model = cv2.face.LBPHFaceRecognizer_create()
    # Set LBPH parameters for better recognition
    # radius: region size (1=3x3, 2=5x5)
    # neighbors: number of sample points on circle
    # grid_x/grid_y: local patterns for each block
    # threshold: distance threshold for recognition
    model.setThreshold(100.0)  # Confidence distance threshold
    fn_dir = 'face_samples'
    
    # Count image files to detect if training data changed
    current_file_count = 0
    for (subdirs, dirs, files) in os.walk(fn_dir):
        for filename in files:
            if os.path.splitext(filename)[1].lower() in ['.png', '.jpg', '.jpeg', '.pgm']:
                current_file_count += 1
    
    print(f"[DEBUG] Found {current_file_count} training images in {fn_dir}")
    
    # Return cached model if file count hasn't changed
    if (_model_cache['model'] is not None and 
        _model_cache['file_count'] == current_file_count):
        print(f"[DEBUG] Using cached model (file_count: {current_file_count})")
        return (_model_cache['model'], _model_cache['names'])

    (images, labels, names, id) = ([], [], {}, 0)
    (img_width, img_height) = (112, 92)  # Standard size for LBPH
    
    #  it yields a 3-tuple (dirpath, dirnames, filenames).
    for (subdirs, dirs, files) in os.walk(fn_dir):
        # Loop through each folder named 
        for subdir in dirs:
            subjectpath = os.path.join(fn_dir, subdir) # face-sample/1st name
            # map current id to subject name
            names[id] = subdir
            # Loop through each photo in the folder
            # os. listdir() method in python is used to get the list of all files and directories in the specified directory.
            for filename in os.listdir(subjectpath):
                
                f_name, f_extension = os.path.splitext(filename)
                # Skip non-image formates
                if(f_extension.lower() not in ['.png','.jpg','.jpeg','.pgm']):
                    print("Skipping "+filename+", wrong file type")
                    continue
                path = subjectpath + '/' + filename # face-sample/1st name/1.png
                label = id # 0 1 2 3  
                # Add to training data
               # reads the image from the path using the cv2.imread() function and appends it to the images list. This list will contain the pixel matrices of the images used for training the facial recognition model
                # Read image as grayscale (single-channel) - required by LBPH
                img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    # IMPORTANT: Resize to standard size (112×92) to match recognition size
                    img_resized = cv2.resize(img, (img_width, img_height))
                    images.append(img_resized)
                    labels.append(label)
            id += 1

    # Keep `images` as a list of single-channel (2D) arrays. Convert labels
    # to a 1-D integer numpy array expected by OpenCV.
    labels = numpy.array(labels, dtype=numpy.int32)
    # OpenCV trains a model from the list of grayscale images and labels
    if len(images) == 0:
        raise ValueError("No training images found in 'face_samples' directory")
    
    print(f"[DEBUG] Training model with {len(images)} images and {len(set(labels))} subjects")
    model.train(images, labels)
    print(f"[DEBUG] Model training complete. Names: {names}")
    
    # Cache the trained model
    _model_cache['model'] = model
    _model_cache['names'] = names
    _model_cache['file_count'] = current_file_count

    return (model, names)

# Function to fetch criminal data from database
def get_criminal_data(criminal_name):
    """Fetch criminal record details from database by name"""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        # Use case-insensitive match to tolerate capitalization differences
        query = "SELECT * FROM criminaldata WHERE LOWER(`Name`) = %s LIMIT 1"
        cursor.execute(query, (criminal_name.lower(),))
        result = cursor.fetchone()
        db.close()
        if result:
            # Return as dict for easier access
            return {
                'Criminal_ID': result[0],
                'Address': result[1],
                'Phone': result[2],
                'Name': result[3],
                'Fathers_Name': result[4],
                'Gender': result[5],
                'DOB': result[6],
                'Crimes': result[7],
                'Arrest_Date': result[8],
                'Arrest_Place': result[9]
            }
    except Exception as e:
        print(f"Error fetching criminal data: {e}")
    return None


def get_all_criminals():
    """Return a list of all criminal names (sorted)."""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute("SELECT `Name` FROM criminaldata ORDER BY `Name` ASC")
        rows = cursor.fetchall()
        db.close()
        return [r[0] for r in rows]
    except Exception as e:
        print(f"Error fetching all criminals: {e}", flush=True)
        return []


def update_criminal_record(original_name, updates: dict):
    """Update criminal record identified by original_name (case-insensitive).

    `updates` is a dict with friendly keys matching get_criminal_data() keys
    e.g. {'Address': 'new', 'Phone': '1234', 'Crimes': 'theft'}
    Returns True on success, False otherwise.
    """
    if not updates:
        return False

    # Map friendly keys to actual DB column names
    col_map = {
        'Criminal_ID': '`Criminal-ID`',
        'Address': '`Address`',
        'Phone': '`Phone`',
        'Name': '`Name`',
        'Fathers_Name': "`Father's Name`",
        'Gender': '`Gender`',
        'DOB': '`DOB(yyyy-mm-dd)`',
        'Crimes': '`Crimes Done`',
        'Arrest_Date': '`Date of Arrest`',
        'Arrest_Place': '`Place of Arrest`'
    }

    set_clauses = []
    params = []
    for k, v in updates.items():
        col = col_map.get(k)
        if not col:
            continue
        set_clauses.append(f"{col} = %s")
        params.append(v)

    if not set_clauses:
        return False

    params.append(original_name.lower())
    sql = f"UPDATE criminaldata SET {', '.join(set_clauses)} WHERE LOWER(`Name`) = %s"
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute(sql, tuple(params))
        db.commit()
        db.close()
        return True
    except Exception as e:
        print(f"Error updating criminal record for {original_name}: {e}", flush=True)
        return False


def delete_criminal_record(name):
    """Delete a criminal record by name (case-insensitive). Returns True on success."""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute("DELETE FROM criminaldata WHERE LOWER(`Name`) = %s", (name.lower(),))
        db.commit()
        db.close()
        return True
    except Exception as e:
        print(f"Error deleting criminal record {name}: {e}", flush=True)
        return False


def get_missing_data(name):
    """Fetch missing person record by name (case-insensitive)."""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        query = "SELECT * FROM missingdata WHERE LOWER(`Name`) = %s LIMIT 1"
        cursor.execute(query, (name.lower(),))
        result = cursor.fetchone()
        db.close()
        if result:
            return {
                'Report_ID': result[0],
                'Name': result[1],
                'Fathers_Name': result[2],
                'Address': result[3],
                'Phone': result[4],
                'Gender': result[5],
                'DOB': result[6],
                'Identification': result[7],
                'Date_of_Missing': result[8],
                'Place_of_Missing': result[9]
            }
    except Exception as e:
        print(f"Error fetching missing data for {name}: {e}", flush=True)
    return None


def get_all_missing():
    """Return a list of all missing people names (sorted)."""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute("SELECT `Name` FROM missingdata ORDER BY `Name` ASC")
        rows = cursor.fetchall()
        db.close()
        return [r[0] for r in rows]
    except Exception as e:
        print(f"Error fetching all missing people: {e}", flush=True)
        return []


def update_missing_record(original_name, updates: dict):
    """Update missing person record identified by original_name (case-insensitive).

    `updates` keys should include friendly names like 'Report_ID','Name','Fathers_Name','Address', etc.
    Returns True on success.
    """
    if not updates:
        return False

    col_map = {
        'Report_ID': '`Report-ID`',
        'Name': '`Name`',
        'Fathers_Name': "`Father's Name`",
        'Address': '`Address`',
        'Phone': '`Phone`',
        'Gender': '`Gender`',
        'DOB': '`DOB`',
        'Identification': '`Identification`',
        'Date_of_Missing': '`Date of Missing`',
        'Place_of_Missing': '`Place of Missing`'
    }

    set_clauses = []
    params = []
    for k, v in updates.items():
        col = col_map.get(k)
        if not col:
            continue
        set_clauses.append(f"{col} = %s")
        params.append(v)

    if not set_clauses:
        return False

    params.append(original_name.lower())
    sql = f"UPDATE missingdata SET {', '.join(set_clauses)} WHERE LOWER(`Name`) = %s"
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute(sql, tuple(params))
        db.commit()
        db.close()
        return True
    except Exception as e:
        print(f"Error updating missing record for {original_name}: {e}", flush=True)
        return False


def delete_missing_record(name):
    """Delete a missing person record by name (case-insensitive). Returns True on success."""
    try:
        db = pymysql.connect(host="localhost", user="root", password="", database="criminaldb")
        cursor = db.cursor()
        cursor.execute("DELETE FROM missingdata WHERE LOWER(`Name`) = %s", (name.lower(),))
        db.commit()
        db.close()
        return True
    except Exception as e:
        print(f"Error deleting missing record {name}: {e}", flush=True)
        return False

# function for recognition 
def recognize_face(model, frame, gray_frame, face_coords, names):
    (img_width, img_height) = (112, 92)
    recognized = []

    for (x, y, w, h) in face_coords:
        # Safely extract face ROI and clamp coordinates inside the frame
        h_frame, w_frame = gray_frame.shape[:2]
        x1 = max(0, int(x))
        y1 = max(0, int(y))
        x2 = min(w_frame, int(x + w))
        y2 = min(h_frame, int(y + h))

        if x2 <= x1 or y2 <= y1:
            # invalid ROI
            print(f"[DEBUG] Skipping invalid ROI: {(x,y,w,h)} -> clamped {(x1,y1,x2,y2)}", flush=True)
            continue

        face_i = gray_frame[y1:y2, x1:x2]
        if face_i is None or face_i.size == 0:
            print(f"[DEBUG] Empty ROI after clamping: {(x1,y1,x2,y2)}", flush=True)
            continue

        try:
            face_resize = cv2.resize(face_i, (img_width, img_height))
        except Exception as e:
            print(f"[DEBUG] Resize error for ROI {(x1,y1,x2,y2)}: {e}", flush=True)
            continue

        # Ensure correct dtype
        if face_resize.dtype != 'uint8':
            try:
                face_resize = face_resize.astype('uint8')
            except Exception:
                pass

        # Try to recognize the face
        try:
            prediction, confidence = model.predict(face_resize)
        except Exception as e:
            print(f"[DEBUG] Prediction error on face at ({x1},{y1}): {type(e).__name__}: {e}", flush=True)
            continue

        # Validate prediction and confidence
        try:
            # Confidence must be finite and reasonably bounded
            import math
            if not (isinstance(prediction, int) or (hasattr(prediction, 'item') and isinstance(prediction.item(), (int,)))):
                print(f"[DEBUG] Invalid prediction type: {type(prediction)}", flush=True)
                continue
            if not math.isfinite(confidence) or confidence <= 0 or confidence > 1e6:
                # ignore spurious/overflow values (e.g. huge floats)
                print(f"[DEBUG] Ignoring spurious confidence value: {confidence}", flush=True)
                continue
        except Exception:
            # if validation fails, skip
            continue

        # Map label to name safely
        name = names.get(int(prediction), None) if isinstance(names, dict) else (names[int(prediction)] if names and int(prediction) < len(names) else None)
        if name is None:
            name = str(prediction)

        # Decision threshold: lower confidence = better match. Accept if below configured threshold
        THRESH = 100.0
        if confidence < THRESH:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            recognized.append((str(name).capitalize(), confidence))
            print(f"[DEBUG] RECOGNIZED: {name} (confidence: {confidence:.2f})", flush=True)
        else:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            print(f"[DEBUG] NOT_MATCHED (confidence: {confidence:.2f}): {name}", flush=True)

    return (frame, recognized)

train_model()
