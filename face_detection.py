# importing required modules
import numpy as np
import cv2
import imutils  # functions to make basic image processing functions like resizing

# Load Haar cascade for face detection
haar_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')


# Detect faces from a single image (grayscale)
def detect_faces(gray_frame):
    size = 2
    # Validate input
    if gray_frame is None:
        return []
    if not hasattr(gray_frame, 'shape') or len(gray_frame.shape) < 2:
        return []
    h, w = gray_frame.shape[:2]
    if h <= 0 or w <= 0:
        return []

    # Resize to speed up detection but ensure resized dims are valid
    new_w = max(1, int(w / size))
    new_h = max(1, int(h / size))
    try:
        mini_frame = cv2.resize(gray_frame, (new_w, new_h))
    except Exception:
        return []

    # Detect faces on the smaller image, protect against OpenCV errors
    try:
        faces = haar_cascade.detectMultiScale(mini_frame, scaleFactor=1.1, minNeighbors=5, minSize=(20, 20))
    except cv2.error:
        return []

    # Scale detected coordinates back to original image size
    scaled_faces = []
    for (x, y, w_f, h_f) in faces:
        scaled_faces.append((int(x * size), int(y * size), int(w_f * size), int(h_f * size)))

    return scaled_faces


# Detect faces from video or webcam
def detect(path=0):  # default 0 = webcam
    facedetect = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    cam = cv2.VideoCapture(path)

    if not cam.isOpened():
        print("Error: Cannot open video or webcam")
        return

    try:
        while True:
            ret, frame = cam.read()
            if not ret:
                print("Failed to grab frame")
                break

            # Resize frame for faster processing
            frame = imutils.resize(frame, width=450)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Detect faces
            faces = facedetect.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )

            # Draw rectangles around faces
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Display the video
            cv2.imshow('Face Detection', frame)

            # Exit on pressing 'q'
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        # Release resources
        cam.release()
        cv2.destroyAllWindows()


# Example usage:
if __name__ == "__main__":
    detect(0)  # 0 = webcam, or replace with video file path
