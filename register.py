# register.py
import cv2
from face_detection import detect_faces


def registerCriminal(img, path, img_num):
    """
    Saves two training images (normal + flipped) of a detected face.
    
    Parameters:
        img:       Original BGR image frame from webcam
        path:      Folder path where face samples should be saved
        img_num:   Progressive sample number (1, 2, 3...)
    
    Returns:
        None on success
        img_num (int) if face not detected
    """

    # Final training image size
    (im_width, im_height) = (112, 92)

    # Image file number → Odd number sequence (1, 3, 5, ...)
    file_num = 2 * img_num - 1

    # Convert BGR → Grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Detect faces
    faces = detect_faces(gray)

    if len(faces) == 0:
        print(f"[INFO] Image {img_num}: No face detected.")
        return img_num  # Tell the main program to retry

    # Use the largest detected face (best quality)
    faces = sorted(faces, key=lambda f: f[3], reverse=True)
    (x, y, w, h) = faces[0]

    # Crop the face area
    face = gray[y:y + h, x:x + w]

    # Resize to training size
    face = cv2.resize(face, (im_width, im_height))

    # --------------------------------
    # Save ORIGINAL face sample
    # --------------------------------
    first_file = f"{path}/{file_num}.png"
    cv2.imwrite(first_file, face)
    print(f"[SAVED] Sample {img_num}.1 → {first_file}")

    # --------------------------------
    # Save FLIPPED face sample
    # --------------------------------
    file_num += 1
    flipped_face = cv2.flip(face, 1)

    second_file = f"{path}/{file_num}.png"
    cv2.imwrite(second_file, flipped_face)
    print(f"[SAVED] Sample {img_num}.2 → {second_file}")

    return None  # success
