import cv2
from ultralytics import YOLO
import requests
import time
import threading

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000/api/logs/"
VIDEO_FILES = ['lane1.mp4', 'lane2.mp4', 'lane3.mp4', 'lane4.mp4']
MODEL = YOLO('yolov8n.pt')

# Weights for density (Bus causes more traffic than a bike)
VEHICLE_WEIGHTS = {2: 1, 3: 0.5, 5: 2, 7: 2} # Car, Bike, Bus, Truck
EMERGENCY_CLASS = 7 # Using Truck as fake ambulance for demo (Standard YOLO doesn't have ambulance)

# Global State
lane_data = [
    {"id": 1, "density": 0, "emergency": False, "status": "RED", "timer": 0},
    {"id": 2, "density": 0, "emergency": False, "status": "RED", "timer": 0},
    {"id": 3, "density": 0, "emergency": False, "status": "RED", "timer": 0},
    {"id": 4, "density": 0, "emergency": False, "status": "RED", "timer": 0}
]

def process_lanes():
    caps = [cv2.VideoCapture(f) for f in VIDEO_FILES]
    active_lane = 0 # Lane 0 (ID 1) starts with Green
    
    while True:
        results_data = []
        
        # 1. Process all 4 videos
        for i, cap in enumerate(caps):
            ret, frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                _, frame = cap.read()

            # Run AI (Fast mode)
            results = MODEL(frame, verbose=False, stream=True)
            
            density = 0
            has_emergency = False
            
            # Draw boxes logic (Simplified for backend)
            for r in results:
                for box in r.boxes:
                    cls = int(box.cls[0])
                    if cls in VEHICLE_WEIGHTS:
                        density += VEHICLE_WEIGHTS[cls]
                    if cls == EMERGENCY_CLASS:
                        has_emergency = True

            # Update Global Lane Data
            lane_data[i]["density"] = int(density)
            lane_data[i]["emergency"] = has_emergency
            
            # Show Feed (Optional - creates 4 windows)
            # cv2.imshow(f"Lane {i+1}", cv2.resize(frame, (320, 240)))

        # 2. Traffic Signal Logic ( The "Brain" )
        current_green = active_lane
        
        # Emergency Override Logic
        for i, lane in enumerate(lane_data):
            if lane["emergency"]:
                active_lane = i # Switch directly to ambulance lane
                break
        
        # Standard Timer Logic
        if lane_data[active_lane]["timer"] <= 0:
            # Switch to next lane
            lane_data[active_lane]["status"] = "RED"
            active_lane = (active_lane + 1) % 4 # Loop 0 -> 1 -> 2 -> 3 -> 0
            
            # Calculate new timer based on density
            # More cars = Longer Green Light (Max 30s)
            new_time = min(max(lane_data[active_lane]["density"], 5), 30)
            lane_data[active_lane]["timer"] = new_time
            lane_data[active_lane]["status"] = "GREEN"
        else:
            lane_data[active_lane]["timer"] -= 1 # Countdown

        # 3. Send Data to Django/React
        try:
            payload = {"lanes": lane_data}
            requests.post(API_URL, json=payload)
            print(f"📡 Update: Green Lane {active_lane+1} | Time: {lane_data[active_lane]['timer']}s")
        except:
            pass

        # cv2.waitKey(1)
        time.sleep(1) # simulate 1-second ticks

if __name__ == "__main__":
    process_lanes()