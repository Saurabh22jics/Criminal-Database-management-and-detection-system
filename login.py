import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageTk, Image
import pymysql

# ------------------------------------------------------------------------
#                      MAIN LOGIN FUNCTION (CALLED FROM main.py)
# ------------------------------------------------------------------------

def mainfunction():

    # --------------------------- LOGIN WINDOW ---------------------------
    win = tk.Toplevel()
    win.title("User Login")
    win.geometry("700x500")
    win.resizable(False, False)

    # Background Image
    bg_img = Image.open("Images/bg.png").resize((700, 500))
    bg_photo = ImageTk.PhotoImage(bg_img)

    bg_label = tk.Label(win, image=bg_photo)
    bg_label.place(x=0, y=0, relwidth=1, relheight=1)

    # --------------------------- TITLE ---------------------------
    tk.Label(
        win, text="Login", font=("Verdana", 28, "bold"),
        bg="#051729", fg="white"
    ).place(relx=0.5, y=60, anchor="center")

    # --------------------------- ENTRY FIELDS ---------------------------
    tk.Label(win, text="Username", bg="#051729", fg="white",
             font=("Verdana", 12, "bold")).place(x=150, y=160)

    tk.Label(win, text="Password", bg="#051729", fg="white",
             font=("Verdana", 12, "bold")).place(x=150, y=220)

    username_var = tk.StringVar()
    password_var = tk.StringVar()

    username_entry = tk.Entry(win, width=30, font=("Verdana", 12),
                              textvariable=username_var, bg="#E8F0FE")
    username_entry.place(x=260, y=160)

    password_entry = tk.Entry(win, width=30, font=("Verdana", 12),
                              textvariable=password_var, show="*", bg="#E8F0FE")
    password_entry.place(x=260, y=220)

    # --------------------------- LOGIN FUNCTION ---------------------------

    def login():
        user = username_var.get()
        pwd = password_var.get()

        if user == "" or pwd == "":
            messagebox.showerror("Error", "All fields required", parent=win)
            return

        try:
            con = pymysql.connect(
                host="localhost", user="root", password="", database="criminaldb"
            )
            cur = con.cursor()
            cur.execute(
                "SELECT * FROM user_information WHERE username=%s AND password=%s",
                (user, pwd)
            )
            row = cur.fetchone()

            if row is None:
                messagebox.showerror("Error", "Invalid username or password", parent=win)
            else:
                messagebox.showinfo("Success", "Login Successful!", parent=win)
                win.destroy()

            con.close()

        except Exception as es:
            messagebox.showerror("Error", f"Database Error: {str(es)}", parent=win)

    def clear_login():
        username_var.set("")
        password_var.set("")

    # --------------------------- LOGIN BUTTONS ---------------------------

    login_btn = tk.Button(
        win, text="Login", font=("Verdana", 12, "bold"),
        bg="#0A84FF", fg="white", width=12,
        activebackground="#005BBB", command=login
    )
    login_btn.place(x=260, y=270)

    clear_btn = tk.Button(
        win, text="Clear", font=("Verdana", 12, "bold"),
        bg="#FF2D55", fg="white", width=12,
        activebackground="#C70039", command=clear_login
    )
    clear_btn.place(x=390, y=270)

    # ---------------------------------------------------------------------
    #                            SIGNUP WINDOW
    # ---------------------------------------------------------------------

    def open_signup():
        signup = tk.Toplevel()
        signup.title("User Sign-Up")
        signup.geometry("750x550")
        signup.resizable(False, False)

        bg2 = Image.open("Images/bg.png").resize((750, 550))
        bg2_photo = ImageTk.PhotoImage(bg2)

        tk.Label(signup, image=bg2_photo).place(x=0, y=0, relwidth=1, relheight=1)
        signup.bg = bg2_photo

        tk.Label(
            signup, text="Create Account", font=("Verdana", 22, "bold"),
            bg="#051729", fg="white"
        ).place(relx=0.5, y=50, anchor="center")

        # Variables
        fname_var = tk.StringVar()
        lname_var = tk.StringVar()
        gender_var = tk.StringVar(value="Male")
        uname_var = tk.StringVar()
        pwd_var = tk.StringVar()
        cpwd_var = tk.StringVar()

        # Labels
        labels = [
            ("First Name", 140), ("Last Name", 180),
            ("Gender", 220), ("Username", 260),
            ("Password", 300), ("Confirm Password", 340)
        ]
        for text, y in labels:
            tk.Label(signup, text=text, bg="#051729", fg="white",
                     font=("Verdana", 12, "bold")).place(x=130, y=y)

        # Entry Fields
        tk.Entry(signup, width=30, textvariable=fname_var,
                 bg="#E8F0FE", font=("Verdana", 11)).place(x=300, y=140)

        tk.Entry(signup, width=30, textvariable=lname_var,
                 bg="#E8F0FE", font=("Verdana", 11)).place(x=300, y=180)

        ttk.Radiobutton(signup, text="Male", value="Male",
                        variable=gender_var).place(x=300, y=220)
        ttk.Radiobutton(signup, text="Female", value="Female",
                        variable=gender_var).place(x=380, y=220)

        tk.Entry(signup, width=30, textvariable=uname_var,
                 bg="#E8F0FE", font=("Verdana", 11)).place(x=300, y=260)

        tk.Entry(signup, width=30, textvariable=pwd_var,
                 bg="#E8F0FE", show="*", font=("Verdana", 11)).place(x=300, y=300)

        tk.Entry(signup, width=30, textvariable=cpwd_var,
                 bg="#E8F0FE", show="*", font=("Verdana", 11)).place(x=300, y=340)

        # Signup Function
        def signup_user():
            if (fname_var.get() == "" or lname_var.get() == "" or
                uname_var.get() == "" or pwd_var.get() == "" or
                cpwd_var.get() == ""):
                messagebox.showerror("Error", "All fields required", parent=signup)
                return

            if pwd_var.get() != cpwd_var.get():
                messagebox.showerror("Error", "Passwords do not match", parent=signup)
                return

            try:
                con = pymysql.connect(
                    host="localhost", user="root", password="", database="criminaldb"
                )
                cur = con.cursor()

                cur.execute("SELECT * FROM user_information WHERE username=%s",
                            uname_var.get())
                if cur.fetchone():
                    messagebox.showerror("Error", "Username already exists", parent=signup)
                    return

                cur.execute(
                    "INSERT INTO user_information(first_name,last_name,gender,username,password) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (fname_var.get(), lname_var.get(), gender_var.get(),
                     uname_var.get(), pwd_var.get())
                )
                con.commit()
                con.close()

                messagebox.showinfo("Success", "Registration Successful", parent=signup)
                signup.destroy()

            except Exception as es:
                messagebox.showerror("Error", f"Database Error: {str(es)}", parent=signup)

        # Buttons
        tk.Button(
            signup, text="Register", bg="#0A84FF", fg="white",
            font=("Verdana", 12, "bold"), width=12,
            command=signup_user
        ).place(x=300, y=390)

        tk.Button(
            signup, text="Clear", bg="#FF2D55", fg="white",
            font=("Verdana", 12, "bold"), width=12,
            command=lambda: (
                fname_var.set(""), lname_var.set(""), uname_var.set(""),
                pwd_var.set(""), cpwd_var.set(""), gender_var.set("Male")
            )
        ).place(x=430, y=390)

    # --------------------------- SWITCH TO SIGNUP BUTTON ---------------------------
    signup_btn = tk.Button(
        win, text="Create New Account", fg="#0A84FF",
        font=("Verdana", 11, "bold"), bg="white", bd=0,
        cursor="hand2", command=open_signup
    )
    signup_btn.place(relx=0.5, y=330, anchor="center")

    win.mainloop()
