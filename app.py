import csv, os, threading, time
import serial
import serial.tools.list_ports
import tkinter as tk
from PIL import Image, ImageTk
import pyttsx3

BAUD = 115200
CSV_FILE = "students.csv"
MAP_DIR = "maps"


# ================= AUTO DETECT COM PORT =================
def find_arduino():

    ports = serial.tools.list_ports.comports()

    for port in ports:
        desc = port.description.lower()

        if "arduino" in desc or "usb serial" in desc or "ch340" in desc:
            print("Arduino detected on:", port.device)
            return port.device

    return None


PORT = find_arduino()


# ================= VOICE =================
def speak_message(text):

    engine = pyttsx3.init()
    engine.setProperty("rate",150)

    engine.say(text)
    engine.runAndWait()

    engine.stop()


# ================= LOAD STUDENTS =================
students = {}

with open(CSV_FILE, newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)

    for row in r:
        students[row["uid"].strip().upper()] = row


# ================= WINDOW =================
root = tk.Tk()
root.configure(bg="#f2f2f2")

root.attributes("-fullscreen", True)
root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))


# ================= HEADER =================
header = tk.Frame(root, bg="white")
header.pack(fill="x")

header_inner = tk.Frame(header, bg="white")
header_inner.pack(pady=10)

logo_img = Image.open("logo.jpeg")
logo_img = logo_img.resize((80,80))
logo = ImageTk.PhotoImage(logo_img)

logo_label = tk.Label(header_inner, image=logo, bg="white")
logo_label.pack(side="left", padx=20)

title_frame = tk.Frame(header_inner, bg="white")
title_frame.pack(side="left")

college_label = tk.Label(
    title_frame,
    text="Dr. NGP Institute of Technology",
    font=("Segoe UI",24,"bold"),
    bg="white"
)
college_label.pack(anchor="w")

project_label = tk.Label(
    title_frame,
    text="GuidEx - Exam Hall Guidance System",
    font=("Segoe UI",16),
    bg="white",
    fg="#444"
)
project_label.pack(anchor="center")

line = tk.Frame(root, height=2, bg="#d0d0d0")
line.pack(fill="x")


# ================= SCREENS =================
screen1 = tk.Frame(root, bg="#f2f2f2")
screen2 = tk.Frame(root, bg="#f2f2f2")

screen1.pack(fill="both", expand=True)


# ================= SCREEN 1 =================
title = tk.Label(
    screen1,
    text="Waiting for Student...",
    font=("Segoe UI",30,"bold"),
    bg="#f2f2f2"
)
title.pack(pady=60)

details = tk.Label(
    screen1,
    text="",
    font=("Segoe UI",18),
    bg="#f2f2f2",
    justify="left"
)
details.pack()


# ================= SCREEN 2 =================
reset_btn = tk.Button(
    screen2,
    text="NEXT STUDENT",
    font=("Segoe UI",16,"bold"),
    bg="#f57c00",
    fg="white",
    padx=30,
    pady=8,
    bd=0,
    cursor="hand2"
)
reset_btn.pack(pady=20)

map_label = tk.Label(screen2, bg="#f2f2f2")
map_label.pack(pady=10)


current_uid = None


# ================= MAP =================
def show_map(filename):

    if not filename:
        map_label.config(image="")
        map_label.image = None
        return

    path = os.path.join(MAP_DIR, filename)

    if os.path.exists(path):

        img = Image.open(path)

        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()

        map_width = int(screen_width * 0.65)
        map_height = int(screen_height * 0.45)

        img = img.resize((map_width, map_height))

        photo = ImageTk.PhotoImage(img)

        map_label.config(image=photo)
        map_label.image = photo


# ================= OPEN MAP =================
def open_map_screen():

    s = students[current_uid]

    show_map(s["map_file"])

    screen1.pack_forget()
    screen2.pack(fill="both", expand=True)

    root.after(4000, reset_system)


# ================= HANDLE RFID =================
def handle_uid(uid):

    global current_uid

    if current_uid == uid:
        return

    current_uid = uid

    if uid not in students:

        title.config(text="Unauthorized Student ❌", fg="red")
        details.config(text="")
        return

    s = students[uid]

    title.config(text="Student Identified → Scan Fingerprint", fg="blue")

    details.config(text=
        f"Name  : {s['name']}\n"
        f"Roll  : {s['roll']}\n"
        f"Room  : {s['room']}\n"
        f"Floor : {s['floor']}\n"
        f"Seat  : {s['seat']}"
    )


# ================= FP MATCH =================
def handle_fp_match(fid):

    if not current_uid or current_uid not in students:
        return

    s = students[current_uid]

    if str(fid).strip() == s["template_id"].strip():

        title.config(text=f"Welcome {s['name']}", fg="green", font=("Segoe UI",34,"bold"))
        details.config(text="Verification Successful")

        message = f"Welcome {s['name']}. Your exam hall is room {s['room']} on floor {s['floor']}."
        threading.Thread(target=speak_message, args=(message,), daemon=True).start()

        root.after(2000, open_map_screen)

    else:

        title.config(text="Fingerprint Mismatch ❌", fg="red")
        details.config(text="Please try again")

        root.after(3000, reset_system)


# ================= FP FAIL =================
def handle_fp_fail():

    title.config(text="Fingerprint Not Recognized ❌", fg="red")
    details.config(text="Please try again")

    root.after(3000, reset_system)


# ================= RESET =================
def reset_system():

    global current_uid
    current_uid = None

    screen2.pack_forget()
    screen1.pack(fill="both", expand=True)

    title.config(text="Waiting for Student...", fg="black", font=("Segoe UI",30,"bold"))
    details.config(text="")
    show_map("")


reset_btn.config(command=reset_system)


# ================= SERIAL =================
def serial_loop():

    global PORT

    if PORT is None:
        title.config(text="Arduino not detected ❌", fg="red")
        return

    try:
        ser = serial.Serial(PORT, BAUD, timeout=1)
        time.sleep(2)
    except:
        title.config(text="Unable to connect to Arduino ❌", fg="red")
        return

    print("Connected to:", PORT)

    while True:

        line = ser.readline().decode(errors="ignore").strip()

        if not line:
            continue

        print(line)

        if line.startswith("UID:"):

            uid = line.split(":",1)[1].strip().upper()
            root.after(0, handle_uid, uid)

        elif line.startswith("FP_MATCH:"):

            fid = line.split(":",1)[1].strip()
            root.after(0, handle_fp_match, fid)

        elif line.startswith("FP_FAIL"):

            root.after(0, handle_fp_fail)


threading.Thread(target=serial_loop, daemon=True).start()

root.mainloop()