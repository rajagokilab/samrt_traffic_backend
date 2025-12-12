import requests
import random
import time

# In a real project, put your YOLO logic here.
# For now, we simulate data to test the Fullstack flow.

API_URL = "http://127.0.0.1:8000/api/logs/"

while True:
    # Simulate detecting cars
    cars = random.randint(0, 30)
    emergency = random.choice([True, False])
    
    data = {
        "intersection_name": "Main St & 4th",
        "vehicle_count": cars,
        "is_emergency": emergency
    }
    
    try:
        response = requests.post(API_URL, data=data)
        print(f"Sent data: {data} | Status: {response.status_code}")
    except Exception as e:
        print("Error sending data:", e)
        
    time.sleep(5) # Send data every 5 seconds