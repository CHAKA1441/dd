import cv2
import numpy as np
import mediapipe as mp
import time
from collections import deque
import serial

# === Configuration ===
EAR_THRESH = 0.25
MAR_THRESH = 0.6
CONSEC_FRAMES = 30
TIRED_RESET_TIME = 5

# === Serial Port Setup ===
SERIAL_PORT = 'COM12'  # Change this to your Arduino's port
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"[INFO] Connected to {SERIAL_PORT}")
except Exception as e:
    print(f"[ERROR] Could not open serial port: {e}")
    ser = None

# === Mediapipe Setup ===
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
OUTER_LIPS = [61, 291, 81, 178, 13, 14, 87, 317]

# === Aspect Ratio Functions ===
def eye_aspect_ratio(eye):
    A = np.linalg.norm(eye[1] - eye[5])
    B = np.linalg.norm(eye[2] - eye[4])
    C = np.linalg.norm(eye[0] - eye[3])
    return (A + B) / (2.0 * C)

def mouth_aspect_ratio(mouth):
    A = np.linalg.norm(mouth[2] - mouth[5])
    B = np.linalg.norm(mouth[3] - mouth[4])
    C = np.linalg.norm(mouth[0] - mouth[1])
    return (A + B) / (2.0 * C)

# === State Variables ===
frame_counter = 0
blink_count = 0
yawn_count = 0
tired_flag = False
last_tired_time = 0
asleep_start_time = None

ear_history = deque(maxlen=30)
blink_window = deque(maxlen=50)
yawn_window = deque(maxlen=50)

cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    h, w = frame.shape[:2]
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(frame_rgb)

    status = "Awake"
    current_time = time.time()

    if results.multi_face_landmarks:
        face_landmarks = results.multi_face_landmarks[0]
        landmarks = np.array([(int(p.x * w), int(p.y * h)) for p in face_landmarks.landmark])

        for pt in landmarks:
            cv2.circle(frame, pt, 1, (0, 255, 0), -1)

        left_eye = np.array([landmarks[i] for i in LEFT_EYE])
        right_eye = np.array([landmarks[i] for i in RIGHT_EYE])
        mouth = np.array([landmarks[i] for i in OUTER_LIPS])

        left_ear = eye_aspect_ratio(left_eye)
        right_ear = eye_aspect_ratio(right_eye)
        ear = (left_ear + right_ear) / 2.0
        mar = mouth_aspect_ratio(mouth)

        ear_history.append(ear)

        # Blink and eye closure tracking
        if ear < EAR_THRESH:
            frame_counter += 1
        else:
            if frame_counter > 2:
                blink_count += 1
                blink_window.append(current_time)
            frame_counter = 0

        # Yawn tracking
        if mar > MAR_THRESH:
            yawn_count += 1
            yawn_window.append(current_time)

        # Sliding windows for last 10 seconds
        blink_window = deque(t for t in blink_window if current_time - t < 10)
        yawn_window = deque(t for t in yawn_window if current_time - t < 10)

        # Base status
        if frame_counter >= CONSEC_FRAMES:
            status = "Asleep"
            if asleep_start_time is None:
                asleep_start_time = current_time
            elif current_time - asleep_start_time >= 5:
                status = "Danger"
        else:
            status = "Awake"
            asleep_start_time = None

        # Tired detection
        if len(blink_window) >= 8 or len(yawn_window) >= 3:
            tired_flag = True
            last_tired_time = current_time
        if current_time - last_tired_time > TIRED_RESET_TIME:
            tired_flag = False

        # === Display and Drawing ===
        cv2.rectangle(frame, (20, 20), (320, 300), (30, 30, 30), -1)

        color = (0, 0, 255) if status in ["Asleep", "Danger"] else (0, 255, 0)
        cv2.putText(frame, f"Status: {status}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        if tired_flag:
            cv2.putText(frame, "Tired!", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

        if status == "Danger":
            cv2.putText(frame, "DANGER!", (30, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)

        # EAR & MAR feedback
        ear_avg = np.mean(ear_history) if ear_history else 0
        ear_std = np.std(ear_history) if ear_history else 0

        cv2.putText(frame, f"EAR: {ear:.3f}", (30, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(frame, f"EAR_avg: {ear_avg:.3f}", (30, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 255), 1)
        cv2.putText(frame, f"EAR_std: {ear_std:.3f}", (30, 185), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 200), 1)
        cv2.putText(frame, f"MAR: {mar:.3f}", (30, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 255, 200), 1)
        cv2.putText(frame, f"Blinks: {blink_count}", (30, 235), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(frame, f"Yawns: {yawn_count}", (30, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(frame, f"Blink rate: {len(blink_window)}/10s", (30, 285), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 255, 200), 1)
        cv2.putText(frame, f"Yawn rate: {len(yawn_window)}/10s", (30, 305), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 255, 200), 1)

        # === Serial Communication ===
        if ser and ser.is_open:
            try:
                if status == "Danger":
                    ser.write("Danger\n".encode('utf-8'))
                elif tired_flag:
                    ser.write("Tired\n".encode('utf-8'))
                else:
                    ser.write((status + '\n').encode('utf-8'))
            except Exception as e:
                print(f"[SERIAL ERROR] {e}")

    # === Display window ===
    cv2.imshow("Drowsiness Analyzer", frame)

    if cv2.waitKey(1) & 0xFF == 27:  # ESC key
        break

cap.release()
cv2.destroyAllWindows()
