import cv2
from ultralytics import YOLO
import requests
import time

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000/api/logs/"
INTERSECTION_NAME = "Camera Feed 1"
CONFIDENCE_THRESHOLD = 0.5  # Only count objects with 50% match confidence

# COCO Class IDs: 2=Car, 3=Motorcycle, 5=Bus, 7=Truck
VEHICLE_CLASSES = [2, 3, 5, 7]

# Load the YOLOv8 model (Nano version for speed)
print("Loading AI Model...")
model = YOLO('yolov8n.pt')

# Open Webcam (0 is usually the default laptop cam)
# cap = cv2.VideoCapture(0)
cap = cv2.VideoCapture('test_video.mp4')

if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

print("AI Camera Started. Press 'q' to quit.")

# Timer to limit API calls (don't spam the server every millisecond)
last_sent_time = 0
SEND_INTERVAL = 2  # Send data every 2 seconds

while True:
    ret, frame = cap.read()
    if not ret:
        # Video finished? Rewind to the start!
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    # 1. Run AI Detection
    results = model(frame, stream=True, verbose=False)

    vehicle_count = 0
    emergency_detected = False

    # 2. Process Results
    for r in results:
        boxes = r.boxes
        
        for box in boxes:
            # Check class (cls) and confidence (conf)
            cls = int(box.cls[0])
            conf = float(box.conf[0])

            if cls in VEHICLE_CLASSES and conf > CONFIDENCE_THRESHOLD:
                vehicle_count += 1
                
                # OPTIONAL: Simulate Emergency detection
                # Standard YOLO doesn't detect "Ambulances" specifically.
                # For this demo, let's pretend a 'Truck' (ID 7) is a priority vehicle.
                if cls == 7: 
                    emergency_detected = True

                # Draw bounding box on the video frame
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, model.names[cls], (x1, y1 - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    # 3. Add text to the video feed
    cv2.putText(frame, f"Vehicles: {vehicle_count}", (20, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

    # 4. Send Data to Django (Every X seconds)
    current_time = time.time()
    if current_time - last_sent_time > SEND_INTERVAL:
        data = {
            "intersection_name": INTERSECTION_NAME,
            "vehicle_count": vehicle_count,
            "is_emergency": emergency_detected
        }
        try:
            requests.post(API_URL, data=data)
            print(f"📡 Sent to API: Count={vehicle_count} | Emergency={emergency_detected}")
        except Exception as e:
            print(f"❌ Error sending data: {e}")
        
        last_sent_time = current_time

    # 5. Show the Video Feed
    cv2.imshow('Smart City AI Camera', frame)

    # Press 'q' to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()