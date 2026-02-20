import cv2
import mediapipe as mp
import numpy as np
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import serial
import time

# --- Serial setup ---
try:
    ser = serial.Serial('COM5', 9600, timeout=1)
    time.sleep(2)  # Wait for connection to initialize
except serial.SerialException as e:
    print(f"Serial port error: {e}")
    ser = None

# --- MediaPipe setup ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_drawing = mp.solutions.drawing_utils

# --- Drawing and font ---
FONT_LABEL = cv2.FONT_HERSHEY_SIMPLEX
COLOR_BOX = (0, 255, 0)  # Green bounding box
COLOR_LANDMARK = (255, 0, 0)  # Blue landmarks
COLOR_CONNECTION = (0, 255, 255)  # Yellow connections

# --- Functions ---

def vector(a, b):
    return np.array([b.x - a.x, b.y - a.y, b.z - a.z])

def angle_between(v1, v2):
    v1, v2 = np.array(v1), np.array(v2)
    cos_theta = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
    return np.arccos(np.clip(cos_theta, -1.0, 1.0)) * 180 / np.pi

def is_finger_extended(lms, mcp_idx, pip_idx, dip_idx, tip_idx, threshold=30):
    v1 = vector(lms[mcp_idx], lms[pip_idx])
    v2 = vector(lms[pip_idx], lms[dip_idx])
    v3 = vector(lms[dip_idx], lms[tip_idx])
    angle_pip = angle_between(v1, v2)
    angle_dip = angle_between(v2, v3)
    return angle_pip < threshold and angle_dip < threshold

def is_thumb_extended(lms, hand_label):
    wrist = lms[0]
    cmc = lms[1]
    mcp = lms[2]
    tip = lms[4]
    v1 = vector(wrist, cmc)
    v2 = vector(mcp, tip)
    angle = angle_between(v1, v2)
    if hand_label == "Right":
        return lms[4].x > lms[3].x and angle < 40
    else:
        return lms[4].x < lms[3].x and angle < 40

def count_fingers(lms, label):
    extended = [is_thumb_extended(lms, label)]
    finger_joints = [
        (5, 6, 7, 8),
        (9, 10, 11, 12),
        (13, 14, 15, 16),
        (17, 18, 19, 20)
    ]
    for joints in finger_joints:
        extended.append(is_finger_extended(lms, *joints))
    return sum(extended)

def draw_hand_info(frame, landmarks, label, finger_count):
    h, w = frame.shape[:2]
    points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks.landmark]
    x_min, x_max = min(p[0] for p in points), max(p[0] for p in points)
    y_min, y_max = min(p[1] for p in points), max(p[1] for p in points)
    
    # Draw bounding box
    cv2.rectangle(frame, (x_min - 20, y_min - 20), (x_max + 20, y_max + 20), COLOR_BOX, 2)

    # Draw label
    label_text = f"{label} Hand: {finger_count}"
    cv2.putText(frame, label_text, (x_min, y_min - 10), FONT_LABEL, 0.8, COLOR_BOX, 2)

    # Draw landmarks manually
    for (x, y) in points:
        cv2.circle(frame, (x, y), 4, COLOR_LANDMARK, -1)
    for start, end in mp_hands.HAND_CONNECTIONS:
        x1, y1 = points[start]
        x2, y2 = points[end]
        cv2.line(frame, (x1, y1), (x2, y2), COLOR_CONNECTION, 2)

def draw_metrics(landmarks, index):
    coords = np.array([[lm.x, lm.y, lm.z] for lm in landmarks.landmark])
    avg = np.mean(coords, axis=0)
    std = np.std(coords, axis=0)
    spread = np.linalg.norm(np.ptp(coords, axis=0))
    info = [
        f"Hand {index+1} Stats:",
        f"Avg Pos: ({avg[0]:.2f}, {avg[1]:.2f})",
        f"Std Dev: {std.mean():.2f}",
        f"Spread: {spread:.2f}"
    ]
    return info

# --- Tkinter UI ---

class HandTrackerApp:
    def __init__(self, window, window_title):
        self.window = window
        self.window.title(window_title)
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Video display
        self.video_label = tk.Label(window)
        self.video_label.grid(row=0, column=0)

        # Stats display (right side)
        self.stats_text = tk.Text(window, width=30, height=20, bg='black', fg='lime', font=("Consolas", 12))
        self.stats_text.grid(row=0, column=1, sticky="n")

        # Start video capture
        self.cap = cv2.VideoCapture(0)
        self.delay = 15
        self.update_frame()

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.window.after(self.delay, self.update_frame)
            return
        
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        self.stats_text.delete('1.0', tk.END)

        if results.multi_hand_landmarks:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                label = results.multi_handedness[i].classification[0].label
                finger_count = count_fingers(hand_landmarks.landmark, label)
                draw_hand_info(frame, hand_landmarks, label, finger_count)

                # Show stats on Tkinter text widget
                stats_lines = draw_metrics(hand_landmarks, i)
                self.stats_text.insert(tk.END, f"{label} Hand - Fingers: {finger_count}\n")
                for line in stats_lines:
                    self.stats_text.insert(tk.END, line + "\n")
                self.stats_text.insert(tk.END, "\n")

                # Send to serial if available
                if ser and ser.is_open:
                    message = f"{label}: {finger_count}\n"
                    ser.write(message.encode('utf-8'))

        # Convert frame to ImageTk format for Tkinter
        img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        imgtk = ImageTk.PhotoImage(image=img)
        self.video_label.imgtk = imgtk
        self.video_label.configure(image=imgtk)

        self.window.after(self.delay, self.update_frame)

    def on_closing(self):
        self.cap.release()
        if ser and ser.is_open:
            ser.close()
        self.window.destroy()


# --- Main ---

if __name__ == "__main__":
    root = tk.Tk()
    app = HandTrackerApp(root, "Hand Tracking with Serial Output")
    root.mainloop()
