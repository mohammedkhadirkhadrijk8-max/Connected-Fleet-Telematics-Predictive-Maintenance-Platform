from fastapi import FastAPI
from pydantic import BaseModel
from collections import deque

app = FastAPI(title="Fleet Telematics & Predictive Maintenance API")

telemetry_history = deque(maxlen=100)
alerts_history = deque(maxlen=25)

class VehicleTelemetry(BaseModel):
    vehicle_id: str
    timestamp: str
    speed_kmh: float
    engine_rpm: int
    engine_temp_c: float
    tire_pressure_psi: float

def evaluate_vehicle_health(data: VehicleTelemetry):
    """Calculates a 0-100% health score and detects maintenance anomalies."""
    score = 100
    issues = []
    severity = "HEALTHY"

    if data.engine_temp_c >= 110.0:
        score -= 45
        severity = "CRITICAL"
        issues.append(f"Engine Overheating ({data.engine_temp_c}°C >= 110°C)")
    elif data.engine_temp_c >= 103.0:
        score -= 15
        if severity != "CRITICAL":
            severity = "WARNING"
        issues.append(f"Elevated Coolant Temp ({data.engine_temp_c}°C)")

    if data.engine_rpm >= 4500:
        score -= 25
        severity = "CRITICAL"
        issues.append(f"High Engine Stress ({data.engine_rpm} RPM)")

    if data.tire_pressure_psi <= 26.0:
        score -= 30
        if severity != "CRITICAL":
            severity = "WARNING"
        issues.append(f"Low Tire Pressure ({data.tire_pressure_psi} PSI)")

    return max(0, score), severity, issues

@app.post("/ingest")
async def ingest_telemetry(data: VehicleTelemetry):
    health_score, severity, issues = evaluate_vehicle_health(data)

    record = data.model_dump()
    record["health_score"] = health_score
    record["health_status"] = severity
    telemetry_history.append(record)

    if issues:
        alert_entry = {
            "timestamp": data.timestamp,
            "vehicle_id": data.vehicle_id,
            "severity": severity,
            "health_score": health_score,
            "diagnostics": " | ".join(issues)
        }
        alerts_history.append(alert_entry)
        print(f"🚨 [{severity}] {data.vehicle_id}: {alert_entry['diagnostics']}")

    return {
        "status": "success",
        "health_score": health_score,
        "health_status": severity
    }

@app.get("/telemetry")
async def get_telemetry():
    return list(telemetry_history)

@app.get("/alerts")
async def get_alerts():
    return list(alerts_history)
