# How to Test Live Camera Detection

## Current Setup
The app currently supports **video file** selection for testing. To test with a live webcam, follow these steps:

## Option 1: Test with Video File (Current Implementation)

### Steps:
1. **Run the app**:
   ```powershell
   python main.py
   ```

2. **Navigate to Criminal Detection Module**:
   - Main window shows 4 buttons
   - Click "Criminal Detection Module"

3. **Go to Video Observation**:
   - New window opens
   - Click "3. Video Observation" button

4. **Select a video file**:
   - File dialog appears
   - Choose an MP4 or MKV video file with faces
   - Video plays in window

5. **Watch for detection**:
   - Green rectangle around face = **DETECTED CRIMINAL**
   - Red box appears with criminal info
   - **Double beep** sounds (1000Hz × 2)
   - Shows: ID, Phone, Address, Crimes, Arrest Date

## Option 2: Use Live Webcam (Requires Code Change)

If you want to use live webcam instead of video file:

### Modify home.py (Optional Enhancement)

Find the `selectvideo()` function around line 407:

```python
# CURRENT (video file selection)
def selectvideo():
    filetype = [("Videos", "*.mp4 *.mkv")]
    path = filedialog.askopenfilename(title="Choose a video", filetypes=filetype)
    if path:
        getPage4(path)
```

**Change to** (for live webcam):
```python
def selectvideo():
    # Use 0 for default webcam, 1 for second camera, etc.
    getPage4(0)  # 0 = built-in webcam
```

Or add a dialog:
```python
def selectvideo():
    choice = messagebox.askyesno("Video Source", 
                                 "Use webcam? (Yes=Webcam, No=Video File)")
    if choice:
        getPage4(0)  # Webcam
    else:
        filetype = [("Videos", "*.mp4 *.mkv")]
        path = filedialog.askopenfilename(title="Choose a video", filetypes=filetype)
        if path:
            getPage4(path)  # Video file
```

## What Each Part Shows

### Video Feed (Left Side)
- Live video playback
- **Green rectangle** around detected criminal face
- **Blue rectangle** around unrecognized/poor match face

### Criminal Info (Right Side)
When criminal detected:
```
┌─────────────────────────────┐
│  ⚠ CRIMINAL NAME            │ ← Name in yellow
│  Match: 87.5%               │ ← Confidence %
│                             │
│  ID: CR-001                 │ ← Database fields
│  Phone: 9876543210          │
│  Address: Mumbai, India     │
│  Crimes: Robbery, Theft     │
│  Arrest Date: 2023-06-15    │
└─────────────────────────────┘
```

## Sound Alert Details

- **Type**: Windows system beep (winsound.Beep)
- **Frequency**: 1000 Hz (standard alert tone)
- **Duration**: 500ms per beep
- **Pattern**: Double beep (2 × 500ms with 100ms gap)
- **Trigger**: Once per criminal per session (no spam)
- **Works on**: Windows only (winsound is Windows-specific)

## Testing Tips

1. **For accurate detection**:
   - Good lighting (well-lit face)
   - Clear, frontal face view (not angles)
   - Face at least 50×50 pixels

2. **If no detection**:
   - Check if criminal face is in `face_samples/` directory
   - Verify database has criminal record
   - Try adjusting confidence threshold (currently 60)

3. **Database verification**:
   - Open phpMyAdmin: `localhost/phpmyadmin`
   - Check `criminaldb` → `criminaldata` table
   - Ensure criminal name matches training folder name

## Troubleshooting

### No beep sound
- Windows Defender might be blocking audio
- Or winsound library issue
- Check terminal for "Beep error:" message

### Criminal info not showing
- Database not running (check MySQL is active)
- Criminal name in video doesn't match database name
- Check spelling and case sensitivity

### No face detection at all
- Confidence threshold still not right (verify facerec.py line 124 has `< 60`)
- No faces in training data (check face_samples folder)
- Face too small or at angle in video

## Performance Metrics

- **Model training**: 2-5 seconds (first run), <100ms (cached)
- **Face detection**: ~20ms per frame
- **Face recognition**: ~50ms per face
- **Database lookup**: ~50-100ms per criminal
- **Total latency**: ~150ms per frame

## Video File Recommendations

For testing with video files:
- **Resolution**: 640×480 or higher
- **Format**: MP4 or MKV
- **Duration**: 5-30 seconds sufficient
- **Lighting**: Good (well-lit environment)
- **Faces**: Clear, frontal view preferred

## Sample Test Scenario

1. Record a 10-second video of yourself
2. Add yourself to `face_samples/yourname/` folder (5-10 photos)
3. Run app
4. Click Video Observation
5. Select your video
6. You should appear as "Yourname" in the criminal list with beep!

---

**Next Steps**:
1. Test with current video file selection
2. If working, consider adding webcam option
3. Fine-tune confidence threshold if needed (40 for sensitive, 70 for strict)
4. Deploy to security system

