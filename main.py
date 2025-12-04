# --------------------------- main.py (FIXED BUTTON VISIBILITY) ---------------------------

import tkinter as tk
from tkinter import Label, Button
import webbrowser
from tkvideo import tkvideo
import PIL.Image
import PIL.ImageTk

# Import modules
from facerec import *
from register import *
from face_detection import *
from handler import *
from home import *
from home2 import *
from login import *

# --------------------------- Main Window ---------------------------
window = tk.Tk()
window.title("Face-recognition challenge")
window.geometry("1300x900")
window.configure(bg="#051729")

# --------------------------- Background ---------------------------
bg_img = PIL.Image.open("Images/bg.png").resize((1300, 900))
bg_photo = PIL.ImageTk.PhotoImage(bg_img)

bg_label = tk.Label(window, image=bg_photo)
bg_label.place(x=0, y=0, relwidth=1, relheight=1)

# --------------------------- Title ---------------------------
title = tk.Label(
    window,
    text="Welcome to the Face Recognition System a Final year Project of JIET Universe 👋",
    fg="white",
    bg="#051729",
    font=("Helvetica", 25, "bold")
)
title.place(relx=0.5, y=40, anchor="center")

# --------------------------- Video ---------------------------
video_label = Label(window, bg="#051729")
video_label.place(relx=0.5, y=220, anchor="center")

player = tkvideo("Images/Face-recognition.mp4", video_label, loop=1, size=(420, 200))
player.play()

# --------------------------- Styled Button Function ---------------------------
def make_button(text, command, y):
    return Button(
        window,
        text=text,
        command=command,
        fg="white",
        bg="#0A84FF",
        activebackground="#005BBB",
        activeforeground="white",
        bd=0,
        width=25,
        height=2,
        font=("Verdana", 18, "bold"),
        cursor="hand2"
    ).place(relx=0.5, y=y, anchor="center")

# --------------------------- Buttons ---------------------------
make_button("Login / Sign-Up", mainfunction, 430)
make_button("Criminal Detection 🕵️‍♀️", home, 510)
make_button("Find Missing People 🔍", home2, 590)

# --------------------------- Social Media ---------------------------
def open_url(url): webbrowser.open_new_tab(url)

def social_icon(path, y, url):
    img = PIL.Image.open(path).resize((50, 50))
    icon = PIL.ImageTk.PhotoImage(img)
    btn = Button(window, image=icon, bg="#051729", bd=0,
                 command=lambda: open_url(url))
    btn.image = icon
    btn.place(x=30, y=y)

social_icon("Images/linkedin.jpg", 200, "https://www.linkedin.com/in/saurabh-kumar-70215a250/")
social_icon("Images/insta.jpg", 300, "https://www.instagram.com/m_ansi_0904/")
social_icon("Images/github.jpg", 400, "https://github.com/Saurabh22jics")
social_icon("Images/twitter.jpg", 500, "https://twitter.com/MansiMi22804871")

# --------------------------- Developer Info ---------------------------
dev1 = tk.Label(window, text="Developed By :", fg="white", bg="#051729",
                font=("Verdana", 20, "bold"))
dev1.place(relx=0.5, y=700, anchor="center")

dev2 = tk.Label(window, text="Saurabh ,Rishi and Pushpendra (Final year Students JIET Universe)",
                fg="white", bg="#051729", font=("Verdana", 20, "bold"))
dev2.place(relx=0.5, y=750, anchor="center")

# --------------------------- Mainloop ---------------------------
window.mainloop()
