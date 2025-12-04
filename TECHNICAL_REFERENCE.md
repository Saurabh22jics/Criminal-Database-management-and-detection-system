# Technical Reference: Face Detection & Recognition System

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py                                 │
│                    (Entry Point)                                │
└─────────────────────────────────────────────────────────────────┘
                              │
                ┌─────────────┴─────────────┐
                │                           │
        ┌───────▼────────┐         ┌───────▼────────┐
        │   home.py      │         │   home2.py     │
        │ (Criminal Det) │         │ (Missing People)
        └────────────────┘         └────────────────┘
             │     │                    │     │
             └──┬──┴─────────┬──────────┘     │
                │            │               │
        ┌───────▼──┐  ┌───────▼──┐  ┌────────▼────────┐
        │facerec.py│  │facerec2.py  │face_detection.py│
        │(Training)│  │(Training)   │(Detection)      │
        └──────────┘  └────────────┘ └─────────────────┘
             │             │                  │
        ┌────▼─────────────▼──────────────────▼────┐
        │         register.py / register2.py       │
        │      (Face Sample Extraction)            │
        └──────────────────┬───────────────────────┘
                           │
        ┌──────────────────▼───────────────────┐
        │      handler.py / handler2.py        │
        │      (Database Operations)           │
        └──────────────────┬───────────────────┘
                           │
        ┌──────────────────▼───────────────────┐
        │         criminaldb (MySQL)           │
        │    - criminaldata table              │
        │    - missingdata table               │
        └──────────────────────────────────────┘
```

## Key Components

### 1. face_detection.py
**Purpose**: Detect faces using Haar Cascade classifier

**Main Function**:
```python
def detect_faces(gray_frame):
    """
    Detects faces in grayscale image using Haar Cascade
    Input: gray_frame (H×W numpy array, grayscale)
    Output: List of (x, y, w, h) tuples for each detected face
    
    Process:
    1. Validate input frame (not None, valid shape)
    2. Resize to 50% size for faster detection
    3. Run detectMultiScale (scaleFactor=1.1, minNeighbors=5, minSize=(20,20))
    4. Scale coordinates back to original image size
    5. Return list of scaled coordinates
    """
```

**Key Parameters**:
- `scaleFactor=1.1`: Image pyramid reduction (1.1 = 10% smaller each level)
- `minNeighbors=5`: How many neighbors each candidate must have (higher = stricter)
- `minSize=(20, 20)`: Minimum face size in pixels

**Returns**: List of (x, y, w, h) or empty list if no faces

### 2. facerec.py / facerec2.py
**Purpose**: Train LBPH model and recognize faces

**Key Functions**:

#### train_model()
```python
def train_model():
    """
    Trains LBPH (Local Binary Patterns Histograms) model
    
    With Caching:
    1. Count image files in face_samples/
    2. If file count unchanged, return cached model (fast)
    3. Else, load images, train model, cache it
    
    Process:
    - Load grayscale images from face_samples/[name]/[images]
    - Assign numeric labels (0, 1, 2, ...) to each person
    - Create mapping: label → name
    - Train LBPH model with images and labels
    
    Returns: (model, names_dict)
    """
```

#### recognize_face()
```python
def recognize_face(model, frame, gray_frame, face_coords, names):
    """
    Recognizes faces in frame using trained model
    
    Input:
    - model: Trained LBPH recognizer
    - frame: Original color frame (for drawing)
    - gray_frame: Grayscale version of frame
    - face_coords: List of (x, y, w, h) from detect_faces()
    - names: Dict mapping label → person_name
    
    Process for each face:
    1. Extract ROI: face_i = gray_frame[y:y+h, x:x+w]
    2. Resize to (112, 92) - LBPH expects this size
    3. Predict: label, confidence = model.predict(resized_face)
    4. If confidence < 60: Match found! (green box)
    5. If confidence >= 60: No match (blue box)
    
    Returns: (frame_with_boxes, recognized_list)
    """
```

#### get_criminal_data()
```python
def get_criminal_data(criminal_name):
    """
    Fetches criminal record from database
    
    Query:
    SELECT * FROM criminaldata WHERE Name = ?
    
    Returns dict with fields:
    - Criminal_ID, Address, Phone, Name
    - Fathers_Name, Gender, DOB
    - Crimes, Arrest_Date, Arrest_Place
    """
```

### 3. home.py / home2.py
**Purpose**: GUI for video processing and display

**Key Functions**:

#### getPage4(path)
```python
def getPage4(path):
    """
    Video observation page (page 4 of 5)
    
    Creates:
    - Video playback area (left frame)
    - Criminal detection display (right frame)
    - Background thread for video loop
    """
```

#### videoLoop()
```python
def videoLoop():
    """
    Background thread that processes video frames
    
    Loop process:
    1. Read frame from video/webcam
    2. Convert BGR → grayscale
    3. Detect faces with detect_faces()
    4. Recognize faces with recognize_face()
    5. Schedule UI update on main thread
    
    Thread-safe:
    - All Tk updates scheduled via root.after()
    - Main thread executes UI updates
    """
```

#### update_ui(frame_to_show, recognized_list)
```python
def update_ui(frame_to_show, recognized_list):
    """
    Updates GUI with detected criminals
    
    For each recognized criminal:
    1. Fetch criminal data from database
    2. Display in red highlight box with:
       - Name (yellow text, warning icon)
       - Match confidence %
       - ID, Phone, Address, Crimes, Arrest Date
    3. Play double beep alert (once per criminal)
    """
```

## Data Flow: Real-Time Detection

```
Video Frame Input
       │
       ▼
   cv2.flip()  ← Mirror horizontally
       │
       ▼
cv2.cvtColor()  ← BGR → Grayscale
       │
       ▼
detect_faces()  ← Find face regions
  (gray_frame)
       │
       ├─ Resize to 50% for speed
       │
       ├─ detectMultiScale (Haar Cascade)
       │
       ├─ Scale coords back to original size
       │
       ▼
recognize_face()  ← Identify criminals
  (model, faces)
       │
       ├─ For each face:
       │  ├─ Extract ROI
       │  ├─ Resize to (112×92)
       │  ├─ Predict with LBPH
       │  └─ Check confidence < 60
       │
       ▼
[Criminal Name, Confidence]
       │
       ▼
get_criminal_data()  ← Query database
  (criminal_name)
       │
       ├─ SELECT * FROM criminaldata
       │  WHERE Name = ?
       │
       ▼
[Criminal Record Dict]
       │
       ▼
root.after()  ← Schedule on main thread
  (update_ui)
       │
       ├─ Draw frame on left side
       │
       ├─ Display criminal info on right side
       │  ├─ Name in red box
       │  ├─ Match confidence
       │  └─ All database fields
       │
       └─ Play beep alert
```

## Confidence Threshold Logic

**LBPH Confidence Score Interpretation**:

```python
if confidence < 60:
    # GOOD MATCH - Mark as criminal
    cv2.rectangle(frame, (x,y), (x+w, y+h), (0, 255, 0), 2)  # Green
    recognized.append((name, confidence))
else:
    # POOR MATCH - Unknown person
    cv2.rectangle(frame, (x,y), (x+w, y+h), (255, 0, 0), 2)  # Blue
```

**Why 60?**
- LBPH scores 0-100, lower = better match
- 0-40: Excellent (>99% match)
- 40-60: Good (85-95% match) ← **THRESHOLD**
- 60-80: Moderate (50-70% match)
- 80+: Poor (<50% match)

## Database Schema

### criminaldata Table
```sql
CREATE TABLE criminaldata (
    Criminal-ID VARCHAR(50),
    Address VARCHAR(255),
    Phone VARCHAR(20),
    Name VARCHAR(100),
    Father's Name VARCHAR(100),
    Gender VARCHAR(10),
    DOB(yyyy-mm-dd) DATE,
    Crimes Done VARCHAR(255),
    Date of Arrest(yyyy-mm-dd) DATE,
    Place of Arrest VARCHAR(100)
);
```

**How get_criminal_data() maps columns**:
```python
result[0] → Criminal_ID
result[1] → Address
result[2] → Phone
result[3] → Name
result[4] → Fathers_Name
result[5] → Gender
result[6] → DOB
result[7] → Crimes
result[8] → Arrest_Date
result[9] → Arrest_Place
```

## Model Caching Strategy

**Why Cache?**
- Training LBPH model takes 2-5 seconds
- Model doesn't change unless training images change
- Cache detection: Count files in face_samples/

**Cache Logic**:
```python
_model_cache = {'model': None, 'names': None, 'file_count': None}

def train_model():
    current_file_count = count_images_in_face_samples()
    
    # Return cached model if files haven't changed
    if (cached_file_count == current_file_count):
        return (cached_model, cached_names)  # <100ms
    
    # Train new model
    model = train_lbph()  # 2-5 seconds
    
    # Cache it
    _model_cache['model'] = model
    _model_cache['file_count'] = current_file_count
    
    return (model, names)
```

**Performance**:
- First detection: ~2-5 seconds (train model)
- Subsequent detections: ~20-100ms (use cache)
- When training images added: Automatically detects, retrains

## Thread Safety

**Problem**: Video processing in background thread, but Tk widgets can only be updated on main thread

**Solution**: root.after() pattern
```python
# In background thread (videoLoop)
fcopy = frame_proc.copy()
recognized = recognized_list
root.after(0, lambda f=fcopy, r=recognized: update_ui(f, r))
  ↓
# Scheduled on main thread
update_ui(frame, recognized)  # Safe to update Tk widgets
```

## File Structure

```
Face-recognition_JIET_Project/
├── main.py                  # Entry point
├── home.py                  # Criminal Detection UI
├── home2.py                 # Missing People UI
├── facerec.py              # Criminal recognition model
├── facerec2.py             # Missing people recognition model
├── face_detection.py        # Haar Cascade detection
├── register.py             # Criminal registration
├── register2.py            # Missing person registration
├── handler.py              # Criminal database ops
├── handler2.py             # Missing people database ops
├── login.py                # Authentication
├── haarcascade_frontalface_default.xml  # Face detector
├── face_cascade.xml        # Alternative face detector
├── face_samples/           # Criminal training images
│   ├── person1/
│   ├── person2/
│   └── ...
├── face_samples2/          # Missing people training images
├── Images/                 # UI images
├── profile_pics/           # Registered criminal photos
└── Testing/                # Test samples
```

## Performance Optimization Tips

1. **Face Detection**:
   - Larger minSize (30) = faster but misses small faces
   - Smaller scaleFactor (1.05) = more accurate but slower
   - Lower minNeighbors (3) = more detections, more false positives

2. **Model Training**:
   - Fewer training images = faster training
   - Grayscale resizing (112×92) is standard for LBPH

3. **Caching**:
   - Don't delete/add training images during app runtime
   - Cache validates file count, not modification time
   - Retrains only when file count changes

4. **Database**:
   - Index 'Name' column for faster lookup
   - Query returns only needed rows (LIMIT 1)

## Debugging Checklist

- [ ] Face detector returns non-empty list from detect_faces()
- [ ] Confidence threshold is < 60 (not < 95)
- [ ] Training images exist in face_samples/[name]/
- [ ] MySQL database is running and accessible
- [ ] Criminal name in video matches training folder name (case-sensitive on Linux)
- [ ] get_criminal_data() returns valid dict
- [ ] winsound available (Windows only)
- [ ] Video file is accessible and not corrupted
- [ ] Lighting is adequate for face detection

