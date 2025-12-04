import cv2
from tkinter import messagebox

def web():
    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        messagebox.showerror("Error", "Cannot access webcam")
        return

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        cv2.imshow("Webcam - Press Q to quit", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()
