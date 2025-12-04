# home.py
import threading
import time
import os
import cv2
import shutil
import csv
import tkinter as tk
from tkinter import *
from tkinter import filedialog, messagebox
from tkinter import scrolledtext
from PIL import Image, ImageTk
import winsound

# Keep references to PhotoImage objects to avoid premature GC and PIL destructor warnings
image_refs = []
from tkvideo import tkvideo
from register import registerCriminal
from facerec import train_model, recognize_face, get_criminal_data, get_all_criminals, update_criminal_record, delete_criminal_record
from face_detection import detect_faces
from login import *

# global variables
active_page = 0
thread_event = None
left_frame = None
right_frame = None
heading = None
img_label = None
img_read = None
img_list = []
current_slide = -1
slide_caption = None
slide_control_panel = None


def home():
    global left_frame, right_frame, heading, img_label

    root = Toplevel()
    root.title("Criminal Detection Project")
    root.geometry("1100x1300")

    # Add a menubar with Admin access so it's always reachable
    try:
        menubar = Menu(root)
        admin_menu = Menu(menubar, tearoff=0)
        admin_menu.add_command(label="Open Admin Panel", command=lambda: getPage3())
        menubar.add_cascade(label="Admin", menu=admin_menu)
        root.config(menu=menubar)
    except Exception:
        # If Menu isn't available for some reason, ignore silently
        pass

    # Create pages
    pages = []
    for i in range(5):
        pages.append(Frame(root, bg="#051729"))
        pages[i].pack(side="top", fill="both", expand=True)
        pages[i].place(x=0, y=0, relwidth=1, relheight=1)

    # ------------------- Basic functions -------------------
    def goBack():
        global active_page
        for widget in pages[active_page].winfo_children():
            widget.destroy()
        pages[0].lift()
        active_page = 0

    def basicPageSetup(pageNo):
        global left_frame, right_frame, heading

        # Back button (use image if available, else text)
        back_button = None
        back_img = None
        for candidate in ("Images/back.png", "back.png"):
            try:
                tmp_img = ImageTk.PhotoImage(file=candidate)
                image_refs.append(tmp_img)
                back_img = tmp_img
                break
            except Exception:
                back_img = None
        if back_img:
            back_button = Button(pages[pageNo], image=back_img, bg="#051729", bd=0,
                                 highlightthickness=2, highlightbackground="white",
                                 activebackground="#051729", command=goBack)
            back_button.image = back_img
        else:
            back_button = Button(pages[pageNo], text="Back", bg="#051729", fg="white", bd=0,
                                 highlightthickness=2, highlightbackground="white", command=goBack)
        back_button.place(x=10, y=10)

        # Heading
        heading = Label(pages[pageNo], fg="white", bg="#051729",
                        font="Verdana 20 bold", pady=10)
        heading.pack()

        # Content frame
        content = Frame(pages[pageNo], bg="#051729", pady=20)
        content.pack(expand=True, fill="both")

        # Left frame (image display)
        left_frame = Frame(content, bg="#051729")
        left_frame.grid(row=0, column=0, sticky="nsew")

        # Right frame (detected criminals or form)
        right_frame = LabelFrame(content, text="Detected Criminals", fg="white",
                                 bg="#051729", font="Verdana 20 bold", bd=4,
                                 labelanchor="n")
        right_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

    def showImage(frame, img_size):
        global img_label, left_frame
        try:
            # Validate inputs
            if frame is None:
                return
            try:
                img_size = int(img_size)
            except Exception:
                img_size = 200
            # ensure a sensible minimum size to avoid cv2 resize errors
            if img_size <= 20:
                img_size = max(100, left_frame.winfo_height() - 40 if left_frame else 200)

            # Resize and convert image for Tk
            img = cv2.resize(frame, (img_size, img_size))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(img)
            img = ImageTk.PhotoImage(img)
            image_refs.append(img)

            if img_label is None:
                img_label = Label(left_frame, image=img, bg="#051729")
                img_label.image = img
                img_label.pack(padx=20)
            else:
                img_label.configure(image=img)
                img_label.image = img
        except Exception:
            # swallow UI/frame errors to keep video loop running
            return

    # ------------------- Image Slide Selection -------------------
    def getNewSlide(control):
        global img_list, current_slide
        if len(img_list) > 1:
            current_slide = (current_slide - 1) % len(img_list) if control == "prev" else (current_slide + 1) % len(img_list)
            img_size = left_frame.winfo_height() - 200
            showImage(img_list[current_slide], img_size)
            slide_caption.configure(text=f"Image {current_slide + 1} of {len(img_list)}", fg="white")

    def selectMultiImage():
        global img_list, current_slide, slide_caption, slide_control_panel
        filetype = [("Images", "*.png *.jpg *.jpeg *.pgm")]
        path_list = filedialog.askopenfilenames(title="Choose at least 5 images", filetypes=filetype)
        if len(path_list) < 5:
            messagebox.showerror("Error", "Choose at least 5 images.")
            return

        img_list = [cv2.imread(path) for path in path_list]
        current_slide = 0
        img_size = left_frame.winfo_height() - 200
        showImage(img_list[current_slide], img_size)

        # Slide control panel
        slide_control_panel = Frame(left_frame, bg="#051729", pady=20)
        slide_control_panel.pack()

        # Load previous/next images with fallbacks
        prev_img = None
        next_img = None
        for candidate in ("Images/previous.png", "previous.png"):
            try:
                tmp_prev = PhotoImage(file=candidate)
                image_refs.append(tmp_prev)
                prev_img = tmp_prev
                break
            except Exception:
                prev_img = None
        for candidate in ("Images/next.png", "next.png"):
            try:
                tmp_next = PhotoImage(file=candidate)
                image_refs.append(tmp_next)
                next_img = tmp_next
                break
            except Exception:
                next_img = None

        if prev_img:
            prev_btn = Button(slide_control_panel, image=prev_img, bg="#051729", bd=0, highlightthickness=0,
                              activebackground="#051729", command=lambda: getNewSlide("prev"))
            prev_btn.image = prev_img
            prev_btn.grid(row=0, column=0, padx=60)
        else:
            Button(slide_control_panel, text="Prev", bg="#051729", fg="white", bd=0,
                   command=lambda: getNewSlide("prev")).grid(row=0, column=0, padx=60)

        slide_caption = Label(slide_control_panel, text=f"Image 1 of {len(img_list)}", fg="white", bg="#051729", font="Verdana 13 bold")
        slide_caption.grid(row=0, column=1)

        if next_img:
            next_btn = Button(slide_control_panel, image=next_img, bg="#051729", bd=0, highlightthickness=0,
                              activebackground="#051729", command=lambda: getNewSlide("next"))
            next_btn.image = next_img
            next_btn.grid(row=0, column=2, padx=60)
        else:
            Button(slide_control_panel, text="Next", bg="#051729", fg="white", bd=0,
                   command=lambda: getNewSlide("next")).grid(row=0, column=2, padx=60)

    # ------------------- Register Criminal -------------------
    def register(entries, required):
        global img_list
        if len(img_list) == 0:
            messagebox.showerror("Error", "Select Images first.")
            return

        entry_data = {}
        for field, entry in entries:
            val = entry.get()
            if required.get(field) and not val:
                messagebox.showerror("Field Error", f"Required field missing: {field}")
                return
            entry_data[field] = val.lower()

        # Temp path for storing images
        path = os.path.join('face_samples', "temp_criminal")
        os.makedirs(path, exist_ok=True)

        for i, img in enumerate(img_list):
            registerCriminal(img, path, i + 1)

        # Move folder to name of criminal
        dest_path = os.path.join('face_samples', entry_data.get("Name", "unknown"))
        shutil.move(path, dest_path)
        messagebox.showinfo("Success", "Criminal Registered Successfully.")
        goBack()

    # ------------------- Pages -------------------
    def getPage1():  # Register
        global active_page, left_frame, right_frame, img_label
        active_page = 1
        img_label = None
        pages[1].lift()
        basicPageSetup(1)
        heading.configure(text="Register Criminal here", fg="white", bg="#051729")

        right_frame.configure(text="Enter Details")
        btn_grid = Frame(left_frame, bg="#051729")
        btn_grid.pack()
        Button(btn_grid, text="Select Images", command=selectMultiImage, font="Verdana 13 bold", bg="#000000",
               fg="white", pady=10, bd=0).grid(row=0, column=0, padx=25, pady=25)

        # Scrollable form
        canvas = Canvas(right_frame, bg="#051729", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar = Scrollbar(right_frame, command=canvas.yview, width=20, bg="#000000")
        scrollbar.pack(side="left", fill="y")
        scroll_frame = Frame(canvas, bg="#051729", pady=20)
        scroll_win = canvas.create_window((0, 0), window=scroll_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        # Input fields
        input_fields = ["Criminal-ID","Address","Phone","Name", "Father's Name", "Gender",
                        "DOB(yyyy-mm-dd)","Crimes Done","Date of Arrest(yyyy-mm-dd)",
                        "Place of Arrest","Profile Image"]
        required = {"Criminal-ID": True, "Name": True, "Profile Image": True}
        entries = []
        for field in input_fields:
            row = Frame(scroll_frame, bg="#051729")
            row.pack(side="top", fill="x", pady=15)
            label = Label(row, text=field + (" *" if required.get(field) else ""), bg="#051729", fg="white", font="Verdana 13 bold")
            label.pack(side="left")
            ent = Entry(row, font="Verdana 13")
            ent.pack(side="right", fill="x", expand=True, padx=10)
            entries.append((field, ent))

        Button(scroll_frame, text="Register", command=lambda: register(entries, required), font="Verdana 13 bold",
               bg="#000000", fg="white", pady=10, padx=30, bd=0).pack(pady=25)

    # ------------------- Image Detection -------------------
    def getPage2():
        global active_page, img_label, img_read
        active_page = 2
        img_label = None
        pages[2].lift()
        basicPageSetup(2)
        heading.configure(text="Detect Criminal", fg="white", bg="#051729")
        right_frame.configure(text="Detected Criminals")

        btn_grid = Frame(left_frame, bg="#051729")
        btn_grid.pack()
        def selectImage():
            global img_read
            for wid in right_frame.winfo_children():
                wid.destroy()
            filetype = [("Images", "*.jpg *.jpeg *.png")]
            path = filedialog.askopenfilename(title="Choose an image", filetypes=filetype)
            if path:
                img_read = cv2.imread(path)
                showImage(img_read, left_frame.winfo_height() - 40)

        def startRecognition():
            global img_read
            if img_read is None:
                messagebox.showerror("Error", "No image selected!")
                return
            frame = cv2.flip(img_read, 1)
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            face_coords = detect_faces(gray_frame)
            if len(face_coords) == 0:
                messagebox.showerror("Error", "No face detected or unclear.")
                return
            model, names = train_model()
            res = recognize_face(model, frame, gray_frame, face_coords, names)
            if isinstance(res, tuple) and len(res) == 2:
                frame, recognized = res
            else:
                frame = res
                recognized = []
            showImage(frame, left_frame.winfo_height() - 40)
            for wid in right_frame.winfo_children():
                wid.destroy()
            if recognized:
                for crim in recognized:
                    Label(right_frame, text=crim[0], bg="black", fg="white", font="Verdana 13 bold", pady=20).pack(fill="x", padx=20, pady=10)
            else:
                messagebox.showerror("Oops", "No criminal recognized.")

        Button(btn_grid, text="Select Image", command=selectImage, font="Verdana 13 bold",
               bg="#000000", fg="white", pady=10, bd=0).grid(row=0, column=0, padx=25, pady=25)
        Button(btn_grid, text="Recognize", command=startRecognition, font="Verdana 13 bold",
               bg="#000000", fg="white", pady=10, bd=0).grid(row=0, column=1, padx=25, pady=25)

    # ------------------- Video Detection -------------------
    def getPage4(path):
        global active_page, thread_event
        active_page = 4
        pages[4].lift()
        basicPageSetup(4)
        heading.configure(text="Video Observation", fg="white", bg="#051729")
        right_frame.configure(text="Detected Criminals")

        model, names = train_model()
        thread_event = threading.Event()

        def videoLoop():
            print(f"[DEBUG] Starting video playback from: {path}", flush=True)
            webcam = cv2.VideoCapture(path)
            print(f"[DEBUG] Video capture opened: {webcam.isOpened()}", flush=True)
            
            if not webcam.isOpened():
                print("[ERROR] Could not open video file!")
                return
            
            start_time = time.time()
            frame_count = 0
            detected_criminals = {}  # Track detected criminals to avoid repeated beeps
            
            # UI updates must run on the main thread. We'll prepare frame and recognition
            # results in this background thread and schedule UI updates via `root.after`.
            def update_ui(frame_to_show, recognized_list):
                try:
                    if not right_frame.winfo_exists():
                        return
                    for wid in right_frame.winfo_children():
                        wid.destroy()
                except Exception:
                    # if widget is gone, skip
                    return
                
                showImage(frame_to_show, min(left_frame.winfo_width(), left_frame.winfo_height()) - 20)
                
                for crim in recognized_list:
                    crim_name = crim[0]
                    confidence = crim[1]
                    
                    # Fetch criminal data and display (also print to console for debugging)
                    criminal_data = get_criminal_data(crim_name)
                    print(f"[DEBUG] Criminal data lookup for '{crim_name}': {criminal_data}", flush=True)
                    
                    if criminal_data:
                        # Create criminal info frame
                        info_frame = Frame(right_frame, bg="darkred", relief="raised", bd=2)
                        info_frame.pack(fill="x", padx=20, pady=10)
                        
                        # Criminal name (prominent)
                        Label(info_frame, text=f"⚠ {crim_name.upper()}", bg="darkred", fg="yellow",
                              font="Verdana 14 bold", pady=10).pack(fill="x")
                        
                        # Confidence
                        Label(info_frame, text=f"Match: {100 - confidence:.1f}%", bg="darkred", fg="white",
                              font="Verdana 10", pady=5).pack(fill="x")
                        
                        # Criminal details
                        details_text = f"""ID: {criminal_data.get('Criminal_ID', 'N/A')}
Phone: {criminal_data.get('Phone', 'N/A')}
Address: {criminal_data.get('Address', 'N/A')}
Crimes: {criminal_data.get('Crimes', 'N/A')}
Arrest Date: {criminal_data.get('Arrest_Date', 'N/A')}"""
                        
                        details = Label(info_frame, text=details_text, bg="darkred", fg="white",
                                       font="Verdana 9", justify="left", pady=10)
                        details.pack(fill="x", padx=10)
                        
                        # Beep once per criminal per session (to avoid spam)
                        if crim_name not in detected_criminals:
                            detected_criminals[crim_name] = True
                            try:
                                # Play beep sound: frequency 1000Hz, duration 500ms
                                winsound.Beep(1000, 500)
                                time.sleep(0.1)
                                winsound.Beep(1000, 500)  # Double beep for emphasis
                            except Exception as e:
                                print(f"Beep error: {e}")
                    else:
                        # No criminal record, just show name
                        Label(right_frame, text=crim_name, bg="black", fg="white",
                              font="Verdana 13 bold", pady=20).pack(fill="x", padx=20, pady=10)

            try:
                while not thread_event.is_set():
                    ret, frame = webcam.read()
                    frame_count += 1
                    
                    if not ret:
                        print(f"[DEBUG] End of video reached or error reading frame {frame_count}")
                        break
                    
                    if frame_count % 10 == 0:
                        print(f"[DEBUG] Processing frame {frame_count}")
                    
                    frame = cv2.flip(frame, 1)
                    gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    face_coords = detect_faces(gray_frame)
                    
                    if frame_count % 10 == 0 and len(face_coords) > 0:
                        print(f"[DEBUG] Frame {frame_count}: Detected {len(face_coords)} faces")
                    
                    res = recognize_face(model, frame, gray_frame, face_coords, names)
                    if isinstance(res, tuple) and len(res) == 2:
                        frame_proc, recognized = res
                    else:
                        frame_proc = res
                        recognized = []
                    
                    if recognized:
                        print(f"[DEBUG] Frame {frame_count}: Recognized criminals: {recognized}", flush=True)
                    
                    # schedule UI update on main thread; pass a copy of the frame
                    try:
                        fcopy = frame_proc.copy()
                        root.after(0, lambda f=fcopy, r=recognized: update_ui(f, r))
                    except Exception as e:
                        print(f"[DEBUG] Error in UI update: {e}")
                        pass
            finally:
                try:
                    webcam.release()
                    print(f"[DEBUG] Video released after {frame_count} frames")
                except Exception as e:
                    print(f"[DEBUG] Error releasing video: {e}")

        threading.Thread(target=videoLoop, daemon=True).start()

    # ------------------- Admin Panel -------------------
    def getPage3():
        global active_page
        active_page = 3
        pages[3].lift()
        basicPageSetup(3)
        heading.configure(text="Admin Panel - Criminal Database", fg="white", bg="#051729")

        # Left: list of criminal names
        left_list_frame = Frame(left_frame, bg="#051729")
        left_list_frame.pack(fill="y", side="left", padx=10, pady=10)

        lb_label = Label(left_list_frame, text="Criminals", bg="#051729", fg="white", font="Verdana 14 bold")
        lb_label.pack()

        listbox = Listbox(left_list_frame, width=30, height=25)
        listbox.pack(padx=10, pady=10)

        # Right: details and edit form
        form_frame = Frame(right_frame, bg="#051729")
        form_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Fields to display/edit (friendly keys)
        fields = ["Criminal_ID", "Name", "Fathers_Name", "Phone", "Address", "Gender", "DOB", "Crimes", "Arrest_Date", "Arrest_Place"]
        entries = {}
        for f in fields:
            row = Frame(form_frame, bg="#051729")
            row.pack(fill="x", pady=4)
            lbl = Label(row, text=f.replace('_', ' ')+":", bg="#051729", fg="white", width=18, anchor='w')
            lbl.pack(side='left')
            ent = Entry(row, width=40)
            ent.pack(side='left', padx=6)
            entries[f] = ent

        status_label = Label(form_frame, text="", bg="#051729", fg="lightgreen")
        status_label.pack(pady=6)

        def refresh_list():
            listbox.delete(0, END)
            names = get_all_criminals()
            for n in names:
                listbox.insert(END, n)

        def on_select(evt=None):
            sel = listbox.curselection()
            if not sel:
                return
            name = listbox.get(sel[0])
            data = get_criminal_data(name)
            print(f"[DEBUG] Admin loaded record for {name}: {data}", flush=True)
            if data:
                entries['Criminal_ID'].delete(0, END); entries['Criminal_ID'].insert(0, data.get('Criminal_ID',''))
                entries['Name'].delete(0, END); entries['Name'].insert(0, data.get('Name',''))
                entries['Fathers_Name'].delete(0, END); entries['Fathers_Name'].insert(0, data.get('Fathers_Name',''))
                entries['Phone'].delete(0, END); entries['Phone'].insert(0, data.get('Phone',''))
                entries['Address'].delete(0, END); entries['Address'].insert(0, data.get('Address',''))
                entries['Gender'].delete(0, END); entries['Gender'].insert(0, data.get('Gender',''))
                entries['DOB'].delete(0, END); entries['DOB'].insert(0, data.get('DOB',''))
                entries['Crimes'].delete(0, END); entries['Crimes'].insert(0, data.get('Crimes',''))
                entries['Arrest_Date'].delete(0, END); entries['Arrest_Date'].insert(0, data.get('Arrest_Date',''))
                entries['Arrest_Place'].delete(0, END); entries['Arrest_Place'].insert(0, data.get('Arrest_Place',''))

        def save_changes():
            sel = listbox.curselection()
            if not sel:
                status_label.config(text="No record selected", fg="orange")
                return
            original = listbox.get(sel[0])
            updates = {
                'Criminal_ID': entries['Criminal_ID'].get(),
                'Name': entries['Name'].get(),
                'Fathers_Name': entries['Fathers_Name'].get(),
                'Phone': entries['Phone'].get(),
                'Address': entries['Address'].get(),
                'Gender': entries['Gender'].get(),
                'DOB': entries['DOB'].get(),
                'Crimes': entries['Crimes'].get(),
                'Arrest_Date': entries['Arrest_Date'].get(),
                'Arrest_Place': entries['Arrest_Place'].get()
            }
            ok = update_criminal_record(original, updates)
            if ok:
                status_label.config(text="Saved successfully", fg="lightgreen")
                refresh_list()
            else:
                status_label.config(text="Save failed (check console)", fg="red")

        def delete_record():
            sel = listbox.curselection()
            if not sel:
                status_label.config(text="No record selected", fg="orange")
                return
            name = listbox.get(sel[0])
            if not messagebox.askyesno("Confirm Delete", f"Delete record for '{name}'?"):
                return
            ok = delete_criminal_record(name)
            if ok:
                status_label.config(text="Deleted", fg="lightgreen")
                refresh_list()
                for e in entries.values():
                    e.delete(0, END)
            else:
                status_label.config(text="Delete failed (check console)", fg="red")

        # Buttons
        btn_row = Frame(form_frame, bg="#051729")
        btn_row.pack(pady=10)
        Button(btn_row, text="Save Changes", command=save_changes, bg="#0A84FF", fg="white", bd=0, padx=12, pady=6).pack(side='left', padx=6)
        Button(btn_row, text="Delete Record", command=delete_record, bg="#FF3B30", fg="white", bd=0, padx=12, pady=6).pack(side='left', padx=6)
        Button(btn_row, text="Refresh List", command=refresh_list, bg="#34C759", fg="white", bd=0, padx=12, pady=6).pack(side='left', padx=6)

        listbox.bind('<<ListboxSelect>>', on_select)
        refresh_list()

    def selectvideo():
        filetype = [("Videos", "*.mp4 *.mkv")]
        path = filedialog.askopenfilename(title="Choose a video", filetypes=filetype)
        if path:
            getPage4(path)

    # ------------------- Home Page -------------------
    Label(pages[0], text="Face Recognition System for Criminal Detection",
          fg="#ffffff", font="Helvetica 25 bold", bg="#051729", pady=10).pack(padx=50, pady=20)
    # Load logo image (try several common locations). If not found, skip image.
    logo = None
    for candidate in ("Images/logo1.png", "logo1.png", "Images/logo.png", "logo.png"):
        try:
            tmp_logo = PhotoImage(file=candidate)
            image_refs.append(tmp_logo)
            logo = tmp_logo
            break
        except Exception:
            logo = None
    if logo:
        Label(pages[0], image=logo, bg="#051729").pack(side='top', padx=20, pady=30)
    else:
        # leave a small spacer so layout remains similar when logo missing
        Label(pages[0], height=3, bg="#051729").pack(side='top', padx=20, pady=30)

    btn_frame = Frame(pages[0], bg="#051729", pady=30)
    btn_frame.pack()
    # Use a visible blue background so white text is readable
    btn_bg = "#0A84FF"
    btn_active_bg = "#005BBB"
    b1 = Button(btn_frame, text="1. Register Criminal  👤", command=getPage1, bg=btn_bg, fg="#ffffff", activebackground=btn_active_bg, activeforeground="#ffffff", bd=0)
    b2 = Button(btn_frame, text="2. Image Observation  🖼️", command=getPage2, bg=btn_bg, fg="#ffffff", activebackground=btn_active_bg, activeforeground="#ffffff", bd=0)
    b3 = Button(btn_frame, text="3. Video Observation  🎥", command=selectvideo, bg=btn_bg, fg="#ffffff", activebackground=btn_active_bg, activeforeground="#ffffff", bd=0)
    # Replace the non-functional Live Observation button with Admin Panel for direct access
    b4 = Button(btn_frame, text="4. Admin Panel  ⚙️", command=getPage3, bg=btn_bg, fg="#ffffff", activebackground=btn_active_bg, activeforeground="#ffffff", bd=0)
    for btn in [b1, b2, b3, b4]:
        btn.configure(font="Verdana 20 bold", width=30, fg="#ffffff",
                      pady=15, bd=0, highlightthickness=4, highlightbackground="#051729")
        btn.pack(pady=30)

    # Admin button (page 3)
    b_admin = Button(btn_frame, text="Admin Panel", command=lambda: getPage3(), bg=btn_bg, fg="#ffffff", activebackground=btn_active_bg, activeforeground="#ffffff", bd=0)
    b_admin.configure(font="Verdana 20 bold", width=17, fg="#ffffff", pady=15, bd=0, highlightthickness=4, highlightbackground="#051729")
    b_admin.pack(pady=30)

    pages[0].lift()

    # Floating Admin quick-access button and keyboard shortcut (Ctrl+Shift+A)
    try:
        def _open_admin(event=None):
            try:
                getPage3()
            except Exception as e:
                print(f"[DEBUG] Open admin error: {e}", flush=True)

        root.bind('<Control-Shift-A>', _open_admin)
        admin_quick = Button(root, text="Admin", bg="#FFB000", fg="#000000", bd=0, command=_open_admin)
        # Place the button at top-right so it's always accessible
        admin_quick.place(relx=0.98, y=10, anchor='ne')
    except Exception:
        pass

    # Front page video (try a few candidate locations)
    video_label = Label(root)
    video_label.place(x=400, y=130)
    video_path = None
    for candidate in ("Images/criminal.mp4", "criminal.mp4", "Images/Face-recognition.mp4", "Face-recognition.mp4"):
        if os.path.exists(candidate):
            video_path = candidate
            break
    if video_path:
        try:
            # Protect label.configure/config from being called after widget is destroyed
            try:
                orig_config = video_label.configure
                def _safe_config(*a, **k):
                    try:
                        if video_label.winfo_exists():
                            return orig_config(*a, **k)
                    except Exception:
                        return None
                video_label.configure = _safe_config
                video_label.config = _safe_config
            except Exception:
                pass

            player = tkvideo(video_path, video_label, loop=1, size=(300, 200))
            # When the Toplevel is destroyed, ensure we disable future configure calls
            def _on_destroy(event=None):
                try:
                    video_label.configure = lambda *a, **k: None
                    video_label.config = lambda *a, **k: None
                except Exception:
                    pass
            try:
                root.bind('<Destroy>', _on_destroy)
            except Exception:
                pass

            player.play()
        except Exception:
            # ignore playback errors
            pass

