import cv2
import numpy as np
import mss
from ultralytics import YOLO
import requests
import time

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000/api/logs/"

# Lower confidence to 0.15 to ensure we see boxes on screens (which have glare/pixels)
CONFIDENCE_THRESHOLD = 0.15  

# Class IDs: 2=Car, 3=Motorcycle, 5=Bus, 7=Truck
VEHICLE_CLASSES = [2, 3, 5, 7] 

# AREA TO WATCH (Adjust 'top' and 'left' to match where you put your YouTube window)
monitor = {"top": 100, "left": 100, "width": 800, "height": 600}

print("Loading AI Model...")
model = YOLO('yolov8n.pt')
print("AI Ready. Opening Screen Capture...")

with mss.mss() as sct:
    last_sent_time = 0
    
    while True:
        # 1. Capture the screen area
        screenshot = np.array(sct.grab(monitor))
        
        # 2. Convert Color (MSS gives BGRA, OpenCV needs BGR)
        frame = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)

        # 3. Run AI Detection
        results = model(frame, stream=True, verbose=False)
        vehicle_count = 0
        emergency_detected = False

        # Create a copy for the transparent overlay
        overlay = frame.copy()

        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Get the Class ID and Confidence
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                name = model.names[cls]

                # CHECK: Is confidence high enough?
                if conf > CONFIDENCE_THRESHOLD:
                    
                    # We only count it for the database if it is a vehicle
                    is_vehicle = cls in VEHICLE_CLASSES
                    
                    if is_vehicle:
                        vehicle_count += 1
                        if cls == 7: # Truck = Emergency Simulation
                            emergency_detected = True

                    # Get Coordinates
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    # --- DRAWING THE GREEN BOX ---
                    # We draw boxes for EVERYTHING found (even people) so you can debug
                    
                    # 1. Draw semi-transparent green fill
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 255, 0), -1)
                    
                    # 2. Draw solid green border
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # 3. Add Label with Confidence Score
                    label = f"{name} {conf:.2f}"
                    cv2.putText(frame, label, (x1, y1 - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                    
                    # Optional: Print to terminal to prove it sees things
                    # print(f"Found: {name} ({conf:.2f})")

        # Apply the transparency effect
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)

        # 4. Add UI Text to the Camera Window
        cv2.putText(frame, f"Vehicles: {vehicle_count}", (20, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

        # 5. Send to Django Backend (Every 2 seconds)
        if time.time() - last_sent_time > 2:
            try:
                data = {
                    "intersection_name": "YouTube Feed", 
                    "vehicle_count": vehicle_count, 
                    "is_emergency": emergency_detected
                }
                requests.post(API_URL, data=data)
                print(f"📡 Sent: {vehicle_count} Vehicles")
            except Exception as e:
                print(f"Error sending to API: {e}")
            last_sent_time = time.time()

        # 6. Show the "Mirror" Window
        cv2.imshow('Smart City AI Vision', frame)

        # Press 'q' to quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

cv2.destroyAllWindows()