import cv2
import base64
import requests
import time
import numpy as np
import os
from ultralytics import YOLO

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000/api/logs/"
MODEL = YOLO('yolov8n.pt')
SIMULATION_MODE = True 

# --- VIDEO PATH SETUP ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILES = [
    os.path.join(BASE_DIR, "lane5.mp4"),
    os.path.join(BASE_DIR, "lane2.mp4"),
    os.path.join(BASE_DIR, "lane3.mp4"),
    os.path.join(BASE_DIR, "lane4.mp4")
]

FRAME_WIDTH = 640
FRAME_HEIGHT = 360

# --- CUMULATIVE STATS STORAGE ---
# This keeps track of total vehicles passed since the server started
cumulative_stats = [
    {"cars": 0, "buses": 0, "trucks": 0, "motorcycles": 0, "ambulances": 0, "total": 0},
    {"cars": 0, "buses": 0, "trucks": 0, "motorcycles": 0, "ambulances": 0, "total": 0},
    {"cars": 0, "buses": 0, "trucks": 0, "motorcycles": 0, "ambulances": 0, "total": 0},
    {"cars": 0, "buses": 0, "trucks": 0, "motorcycles": 0, "ambulances": 0, "total": 0}
]

def frame_to_base64(frame):
    _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
    return base64.b64encode(buffer).decode('utf-8')

def process_lanes():
    caps = [cv2.VideoCapture(f) for f in VIDEO_FILES]
    timers = [0, 0, 0, 0]
    statuses = ["RED", "RED", "RED", "RED"]
    active_lane = 0
    statuses[0] = "GREEN"
    timers[0] = 10 

    print("🚀 Starting Dashboard Stream... Press Ctrl+C to stop.")

    while True:
        payload_data = []
        
        # 1. Loop through all 4 Lanes
        for i, cap in enumerate(caps):
            ret, frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                _, frame = cap.read()

            frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
            results = MODEL(frame, verbose=False, stream=True)
            
            # Per-frame counters
            current_counts = {"cars": 0, "buses": 0, "trucks": 0, "motorcycles": 0, "ambulances": 0}
            density = 0
            emergency = False

            for r in results:
                for box in r.boxes:
                    cls = int(box.cls[0])
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    conf = float(box.conf[0])
                    
                    # 2=Car, 3=Motorcycle, 5=Bus, 7=Truck
                    if cls in [2, 3, 5, 7]: 
                        density += 1
                        
                        # --- CLASSIFICATION LOGIC ---
                        label = ""
                        color = (0, 255, 0)

                        # Check Ambulance (Simulation)
                        box_area = (x2-x1) * (y2-y1)
                        is_ambulance = False
                        if SIMULATION_MODE and cls in [5, 7] and box_area > 3000:
                            is_ambulance = True

                        if is_ambulance:
                            emergency = True
                            current_counts["ambulances"] += 1
                            color = (0, 0, 255)
                            label = "AMBULANCE"
                        elif cls == 2:
                            current_counts["cars"] += 1
                            label = "Car"
                            color = (255, 200, 0)
                        elif cls == 3:
                            current_counts["motorcycles"] += 1
                            label = "Bike"
                            color = (255, 100, 0)
                        elif cls == 5:
                            current_counts["buses"] += 1
                            label = "Bus"
                            color = (0, 255, 255)
                        elif cls == 7:
                            current_counts["trucks"] += 1
                            label = "Truck"
                            color = (200, 0, 255)

                        # Draw Box
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(frame, label, (x1, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            # Draw Status
            cv2.rectangle(frame, (0, FRAME_HEIGHT-40), (FRAME_WIDTH, FRAME_HEIGHT), (0, 0, 0), -1)
            status_text = f"Density: {density} | Amb: {current_counts['ambulances']} | Time: {timers[i]}"
            cv2.putText(frame, status_text, (20, FRAME_HEIGHT-15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            payload_data.append({
                "id": i+1,
                "image": frame_to_base64(frame),
                "status": statuses[i],
                "density": density,
                "breakdown": current_counts, # Sending current frame details
                "cumulative": cumulative_stats[i] # Sending historical totals
            })

        # 2. Traffic Light Logic
        # Update Cumulative Stats only when a lane turns RED (Approximation of "Vehicles Passed")
        if timers[active_lane] == 0:
            # Add current density to cumulative totals for the lane that just finished
            # (In a real system, you'd track IDs, but this works for the demo)
            prev_lane_data = payload_data[active_lane]["breakdown"]
            cumulative_stats[active_lane]["cars"] += prev_lane_data["cars"]
            cumulative_stats[active_lane]["buses"] += prev_lane_data["buses"]
            cumulative_stats[active_lane]["trucks"] += prev_lane_data["trucks"]
            cumulative_stats[active_lane]["motorcycles"] += prev_lane_data["motorcycles"]
            cumulative_stats[active_lane]["ambulances"] += prev_lane_data["ambulances"]
            cumulative_stats[active_lane]["total"] += payload_data[active_lane]["density"]

            # Switch Lane
            statuses[active_lane] = "RED"
            active_lane = (active_lane + 1) % 4
            statuses[active_lane] = "GREEN"
            
            next_density = payload_data[active_lane]['density']
            timers[active_lane] = max(5, min(next_density, 30))
        else:
            timers[active_lane] -= 1

        # 3. Send to Django
        try:
            requests.post(API_URL, json={"lanes": payload_data})
            print(".", end="", flush=True)
        except:
            pass

if __name__ == "__main__":
    process_lanes()