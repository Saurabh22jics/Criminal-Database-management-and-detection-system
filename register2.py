# register2.py
import cv2
from facerec2 import detect_faces


# Register a person's face samples
def registerPerson(img, path, img_num):
    (im_width, im_height) = (112, 92)
    file_num = 2 * img_num - 1

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(gray)

    if len(faces) > 0:
        # Take the largest detected face
        faces = sorted(faces, key=lambda x: x[3], reverse=True)
        (x, y, w, h) = faces[0]

        face = gray[y:y + h, x:x + w]
        face = cv2.resize(face, (im_width, im_height))

        print(f"Saving training sample {img_num}.1")
        cv2.imwrite(f"{path}/{file_num}.png", face)
        file_num += 1

        print(f"Saving training sample {img_num}.2")
        flipped = cv2.flip(face, 1)
        cv2.imwrite(f"{path}/{file_num}.png", flipped)

    else:
        print(f"img {img_num}: Face is not present")
        return img_num  # error

    return None  # success
