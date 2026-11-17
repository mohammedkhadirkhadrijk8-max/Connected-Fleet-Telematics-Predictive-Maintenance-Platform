import time
import random
import requests
from datetime import datetime, timezone

CLOUD_API_URL = "http://127.0.0.1:8000/ingest"

def generate_sensor_data(vehicle_id="BMW_X5_001"):
    """Simulates realistic vehicle telemetry with occasional fault spikes."""
    # 15% chance of simulating an engine overheating or tire pressure drop anomaly
    fault_roll = random.random()

    speed = round(random.uniform(85.0, 135.0), 1)
    rpm = random.randint(1800, 3600)
    temp = round(random.uniform(86.0, 102.0), 1)
    tire_psi = round(random.uniform(31.0, 34.5), 1)

    if fault_roll < 0.08:
        # Simulate Engine Overheating + High RPM stress
        temp = round(random.uniform(112.0, 126.0), 1)
        rpm = random.randint(4600, 5800)
    elif fault_roll < 0.15:
        # Simulate Low Tire Pressure Warning
        tire_psi = round(random.uniform(21.0, 25.5), 1)

    return {
        "vehicle_id": vehicle_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "speed_kmh": speed,
        "engine_rpm": rpm,
        "engine_temp_c": temp,
        "tire_pressure_psi": tire_psi
    }

print("Starting Vehicle Simulator with Fault Injection... Press Ctrl+C to stop.")

while True:
    try:
        telemetry = generate_sensor_data()
        response = requests.post(CLOUD_API_URL, json=telemetry, timeout=2)
        if response.status_code == 200:
            res_json = response.json()
            print(f"📡 Sent -> Status: {res_json.get('health_status')} | Health: {res_json.get('health_score')}%")
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed. Is FastAPI running?")
    time.sleep(1)
