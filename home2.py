# home2.py — fully updated version

import faulthandler
import tracemalloc
import time
import csv
import shutil
import ntpath
import os
import threading

import numpy as np
import cv2
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkvideo import tkvideo
from PIL import Image, ImageTk

# Hold references to PhotoImage objects to avoid PIL destructor warnings
image_refs = []

# Project modules
from webcam import web
from facerec2 import *   # train_model, detect_faces, recognize_face, detect
from register2 import *  # registerPerson, insertData
from handler2 import *   # optional handler functions

# ===================== Global variables =====================
active_page = 0
thread_event = None
left_frame = None
right_frame = None
heading = None
webcam = None
img_label = None
img_read = None
img_list = []
slide_caption = None
slide_control_panel = None
current_slide = -1

# ===================== Main Function =====================
def home2():
    global active_page, thread_event, left_frame, right_frame, heading
    global img_label, img_read, img_list, slide_caption, slide_control_panel, current_slide

    # ---------------- Helper Functions ----------------
    def on_configure(event, canvas, win):
        canvas.configure(scrollregion=canvas.bbox('all'))
        canvas.itemconfig(win, width=event.width)

    def show_image(frame, img_size):
        global img_label
        if frame is None:
            return
        try:
            # Check if img_label exists and is valid before attempting to update
            if img_label is not None and not img_label.winfo_exists():
                # Widget was destroyed, reset img_label
                img_label = None
        except Exception:
            img_label = None

        try:
            img = cv2.resize(frame, (img_size, img_size))
        except Exception:
            h, w = frame.shape[:2]
            img = cv2.resize(frame, (min(img_size, w), min(img_size, h)))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(img)
        img = ImageTk.PhotoImage(img)
        image_refs.append(img)
        try:
            if img_label is None:
                img_label = tk.Label(left_frame, image=img, bg="#051729")
                img_label.image = img
                img_label.pack(padx=20)
            else:
                # Final safety check before configure
                if img_label.winfo_exists():
                    img_label.configure(image=img)
                    img_label.image = img
        except Exception:
            # If widget operations fail, silently ignore (widget was destroyed)
            pass

    def go_back():
        global active_page, thread_event, webcam
        if active_page == 4 and thread_event and not thread_event.is_set():
            thread_event.set()
            if webcam:
                try:
                    webcam.release()
                except:
                    pass
        # destroy all widgets in current page
        for widget in pages[active_page].winfo_children():
            widget.destroy()
        pages[0].lift()
        active_page = 0

    def basic_page_setup(page_no):
        global left_frame, right_frame, heading
        # Back button
        try:
            back_img = ImageTk.PhotoImage(file="back.png")
            image_refs.append(back_img)
            back_button = tk.Button(pages[page_no], image=back_img, bg="#051729", bd=0,
                                    highlightthickness=2, activebackground="#051729",
                                    highlightbackground="white", command=go_back)
            back_button.image = back_img
            back_button.place(x=10, y=10)
        except:
            back_button = tk.Button(pages[page_no], text="Back", command=go_back)
            back_button.place(x=10, y=10)

        heading = tk.Label(pages[page_no], fg="white", bg="#051729", font="Helvetica 20 bold", pady=10)
        heading.pack()

        content = tk.Frame(pages[page_no], bg="#051729", pady=20)
        content.pack(expand=True, fill="both")

        left_frame = tk.Frame(content, bg="#051729")
        left_frame.grid(row=0, column=0, sticky="nsew")

        right_frame = tk.LabelFrame(content, text="Detected Person", fg="white", bg="#051729",
                                    font="Helvetica 20 bold", bd=4, labelanchor="n")
        right_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        content.grid_columnconfigure(0, weight=1, uniform="group1")
        content.grid_columnconfigure(1, weight=1, uniform="group1")
        content.grid_rowconfigure(0, weight=1)

    # ---------------- Image Selection & Slides ----------------
    def select_multi_image(opt_menu, menu_var):
        global img_list, current_slide, slide_caption, slide_control_panel
        filetype = [("Images", "*.jpg *.jpeg *.png")]
        paths = filedialog.askopenfilenames(title="Choose at least 5 images", filetypes=filetype)
        if len(paths) < 5:
            messagebox.showerror("Error", "Choose at least 5 images.")
            return
        img_list = [cv2.imread(p) for p in paths]
        current_slide = 0

        # reset option menu
        menu_var.set("")
        opt_menu['menu'].delete(0, 'end')
        for i in range(len(img_list)):
            opt_menu['menu'].add_command(label=f"Image {i+1}", command=tk._setit(menu_var, f"Image {i+1}"))
        menu_var.set("Image 1")

        img_size = max(100, left_frame.winfo_height() - 200)
        show_image(img_list[current_slide], img_size)

        # Slide controls
        if slide_control_panel:
            slide_control_panel.destroy()
        slide_control_panel = tk.Frame(left_frame, bg="#051729", pady=20)
        slide_control_panel.pack()

        prev_btn = tk.Button(slide_control_panel, text="Prev", command=lambda: update_slide("prev"))
        prev_btn.grid(row=0, column=0, padx=60)
        slide_caption = tk.Label(slide_control_panel, text=f"Image 1 of {len(img_list)}", fg="white", bg="#051729", font="Helvetica 13 bold")
        slide_caption.grid(row=0, column=1)
        next_btn = tk.Button(slide_control_panel, text="Next", command=lambda: update_slide("next"))
        next_btn.grid(row=0, column=2, padx=60)

    def update_slide(direction):
        global current_slide, img_list
        if len(img_list) < 1:
            return
        if direction == "prev":
            current_slide = (current_slide - 1) % len(img_list)
        else:
            current_slide = (current_slide + 1) % len(img_list)
        img_size = max(100, left_frame.winfo_height() - 200)
        show_image(img_list[current_slide], img_size)
        if slide_caption:
            slide_caption.config(text=f"Image {current_slide + 1} of {len(img_list)}")

    # ---------------- Registration ----------------
    def register(entries, required, menu_var):
        global img_list
        if len(img_list) == 0:
            messagebox.showerror("Error", "Select images first.")
            return
        data = {}
        for i, entry in enumerate(entries):
            val = entry[1].get()
            if required[i] and not val:
                messagebox.showerror("Field Error", f"Required field missing:\n\n{entry[0]}")
                return
            data[entry[0]] = val.lower()

        path = os.path.join("face_samples", "known_person")
        os.makedirs(path, exist_ok=True)
        no_face = []
        for i, img in enumerate(img_list):
            id_ = registerPerson(img, path, i + 1)
            if id_ is not None:
                no_face.append(id_)

        if no_face:
            no_face_str = ", ".join(f"Image {i}" for i in no_face)
            messagebox.showerror("Registration Error", f"Following images don't contain a clear face:\n{no_face_str}")
            shutil.rmtree(path, ignore_errors=True)
            return

        # Insert into DB and get the inserted row id (handler2.insertData returns lastrowid)
        try:
            rowId = insertData(data)
        except Exception as e:
            # If DB insert fails, clean up and show error
            shutil.rmtree(path, ignore_errors=True)
            messagebox.showerror("DB Error", f"Failed to insert record: {e}")
            return

        # Move saved face samples to folder named by person
        shutil.move(path, os.path.join("face_samples", data["Name"]))
        # Save profile image chosen by the user (OptionMenu value: "Image X")
        try:
            profile_img_num = int(menu_var.get().split(' ')[1]) - 1
        except Exception:
            profile_img_num = 0
        os.makedirs("profile_pics", exist_ok=True)
        try:
            cv2.imwrite(f"profile_pics/missing_p {rowId}.png", img_list[profile_img_num])
        except Exception:
            pass

        messagebox.showinfo("Success", "Person Registered Successfully.")
        go_back()

    # ---------------- Image Recognition ----------------
    def select_image():
        global img_read, img_label
        for wid in right_frame.winfo_children():
            wid.destroy()
        path = filedialog.askopenfilename(title="Choose an image", filetypes=[("Images", "*.jpg *.jpeg *.png")])
        if path:
            img_read = cv2.imread(path)
            show_image(img_read, max(100, left_frame.winfo_height() - 40))

    def start_recognition():
        global img_read
        if img_read is None:
            messagebox.showerror("Error", "No image selected!")
            return
        for wid in right_frame.winfo_children():
            wid.destroy()
        gray = cv2.cvtColor(img_read, cv2.COLOR_BGR2GRAY)
        faces = detect_faces(gray)
        # `detectMultiScale` may return an array or an empty tuple; check length explicitly
        if faces is None or (hasattr(faces, '__len__') and len(faces) == 0):
            messagebox.showerror("Error", "No face detected in image.")
            return
        model, names = train_model()
        res = recognize_face(model, img_read.copy(), gray, faces, names)
        if isinstance(res, tuple) and len(res) == 2:
            frame, recognized = res
        else:
            frame = res
            recognized = []
        show_image(frame, max(100, left_frame.winfo_height() - 40))
        if recognized:
            for crim in recognized:
                tk.Label(right_frame, text=crim[0], bg="black", fg="white", font="Helvetica 13 bold", pady=20).pack(fill="x", padx=20, pady=10)
        else:
            messagebox.showinfo("Info", "No missing person recognized.")

    # ---------------- Page Handlers (Register, Image, Video) ----------------
    def getPage1():
        """Register People page."""
        global active_page, img_label, slide_control_panel
        active_page = 1
        img_label = None
        pages[1].lift()
        basic_page_setup(1)
        heading.configure(text="Register Person", fg="white", bg="#051729")
        right_frame.configure(text="Enter Details")

        # Left controls
        btn_grid = tk.Frame(left_frame, bg="#051729")
        btn_grid.pack()

        # OptionMenu for profile image selection (populated after selecting images)
        menu_var = tk.StringVar()
        menu_var.set("")
        opt_menu = tk.OptionMenu(right_frame, menu_var, "")
        opt_menu.pack(pady=10)

        tk.Button(btn_grid, text="Select Images", command=lambda: select_multi_image(opt_menu, menu_var), font="Helvetica 12 bold").grid(row=0, column=0, padx=10, pady=10)

        # Scrollable form on right
        canvas = tk.Canvas(right_frame, bg="#051729", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(right_frame, command=canvas.yview, width=16)
        scrollbar.pack(side="left", fill="y")
        scroll_frame = tk.Frame(canvas, bg="#051729")
        win = canvas.create_window((0, 0), window=scroll_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind('<Configure>', lambda e: on_configure(e, canvas, win))

        input_fields = [
            "Report-ID", "Name", "Father's Name", "Address", "Phone", "Gender",
            "DOB(yyyy-mm-dd)", "Identification", "Date of Missing(yyyy-mm-dd)", "Place of Missing",
            "Profile Image"
        ]
        required = [True, True, False, False, True, False, False, False, False, False, True]
        entries = []
        for field in input_fields:
            row = tk.Frame(scroll_frame, bg="#051729")
            row.pack(side="top", fill="x", pady=12)
            label = tk.Label(row, text=field + (" *" if required[input_fields.index(field)] else ""), bg="#051729", fg="white")
            label.pack(side="left")
            ent = tk.Entry(row)
            ent.pack(side="right", fill="x", expand=True, padx=10)
            entries.append((field, ent))

        tk.Button(scroll_frame, text="Register", command=lambda: register(entries, required, menu_var), font="Helvetica 12 bold", bg="#000000", fg="white").pack(pady=20)

    def getPage2():
        """Image observation page."""
        global active_page, img_label
        active_page = 2
        img_label = None
        pages[2].lift()
        basic_page_setup(2)
        heading.configure(text="Detect Person from Image", fg="white", bg="#051729")
        right_frame.configure(text="Detected Person")

        btn_grid = tk.Frame(left_frame, bg="#051729")
        btn_grid.pack()
        tk.Button(btn_grid, text="Select Image", command=select_image, font="Helvetica 12 bold").grid(row=0, column=0, padx=10, pady=10)
        tk.Button(btn_grid, text="Recognize", command=start_recognition, font="Helvetica 12 bold").grid(row=0, column=1, padx=10, pady=10)

    def selectvideo1():
        """Select a video file and start video observation."""
        filetype = [("Videos", "*.mp4 *.mkv *.avi")]
        path = filedialog.askopenfilename(title="Choose a video", filetypes=filetype)
        if not path:
            return

        # Prepare video page
        global active_page, thread_event, webcam
        active_page = 3
        pages[3].lift()
        basic_page_setup(3)
        heading.configure(text="Video Observation", fg="white", bg="#051729")
        right_frame.configure(text="Detected Persons")

        model, names = train_model()
        if model is None:
            messagebox.showerror("Error", "No training images found for recognition.")
            return

        thread_event = threading.Event()
        webcam = None

        def update_ui(frame_to_show, recognized_list):
            # Check if we're still on the video page and widgets still exist
            try:
                if active_page != 3 or not right_frame.winfo_exists() or not left_frame.winfo_exists():
                    return
            except Exception:
                return
            try:
                for wid in right_frame.winfo_children():
                    try:
                        wid.destroy()
                    except Exception:
                        pass
            except Exception:
                return
            try:
                show_image(frame_to_show, max(100, left_frame.winfo_height() - 40))
            except Exception:
                pass
            try:
                for name, conf in recognized_list:
                    if right_frame.winfo_exists():
                        tk.Label(right_frame, text=f"{name} ({int(conf)})", bg="black", fg="white", font="Helvetica 13 bold", pady=10).pack(fill="x", padx=20, pady=6)
            except Exception:
                pass

        def videoLoop():
            global webcam
            try:
                cam = cv2.VideoCapture(path)
                webcam = cam
                while not thread_event.is_set():
                    ret, frame = cam.read()
                    if not ret:
                        break
                    frame = cv2.flip(frame, 1)
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    faces = detect_faces(gray)
                    recognized = []
                    for (x, y, w, h) in faces:
                        try:
                            face_gray = gray[y:y + h, x:x + w]
                            face_resized = cv2.resize(face_gray, (112, 92))
                            pred, conf = model.predict(face_resized)
                        except Exception:
                            continue
                        if conf < 95:
                            name = names.get(pred, "Unknown")
                        else:
                            name = "Unknown"
                        recognized.append((name, conf))
                        # annotate frame
                        color = (0, 255, 0) if name != "Unknown" else (255, 0, 0)
                        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                        cv2.putText(frame, name, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

                    try:
                        fcopy = frame.copy()
                        root.after(0, lambda f=fcopy, r=recognized: update_ui(f, r))
                    except Exception:
                        pass
            finally:
                try:
                    cam.release()
                except Exception:
                    pass

        threading.Thread(target=videoLoop, daemon=True).start()

    # ---------------- Pages ----------------
    pages = []
    root = tk.Toplevel()
    root.geometry("1100x1300")
    root.title("Finding Missing People Project")
    for i in range(5):
        frame = tk.Frame(root, bg="#051729")
        frame.place(x=0, y=0, relwidth=1, relheight=1)
        pages.append(frame)

    # Home Page
    tk.Label(pages[0], text="Face Recognition System for Finding Missing People", fg="white",
             font="Helvetica 25 bold", bg="#051729", pady=10).pack(pady=20)
    try:
        logo = tk.PhotoImage(file="logo.png")
        image_refs.append(logo)
        tk.Label(pages[0], image=logo, bg="#051729").pack(pady=30)
    except:
        tk.Label(pages[0], text="[Logo]", fg="white", bg="#051729", font="Helvetica 18 bold").pack(pady=30)

    btn_frame = tk.Frame(pages[0], bg="#051729", pady=30)
    btn_frame.pack()
    tk.Button(btn_frame, text="1. Register People", command=lambda: getPage1()).pack(pady=10)
    tk.Button(btn_frame, text="2. Image Observation", command=lambda: getPage2()).pack(pady=10)
    tk.Button(btn_frame, text="3. Video Observation", command=lambda: selectvideo1()).pack(pady=10)
    tk.Button(btn_frame, text="4. Live Observation", command=web).pack(pady=10)

    pages[0].lift()
    root.mainloop()
