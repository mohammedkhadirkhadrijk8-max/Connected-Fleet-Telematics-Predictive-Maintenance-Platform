# Connected Fleet Telematics & Predictive Maintenance Platform

Follow one vehicle update from the [simulator](simulator.py) through the [API](backend.py) to the [dashboard](dashboard.py). Use `GET /telemetry` to inspect readings and `GET /alerts` to inspect triggered rules.

A real-time automotive IoT demo that streams simulated vehicle telemetry to a FastAPI service, scores vehicle health with configurable rules, and presents live diagnostics in a Streamlit dashboard.

> **Scope:** The maintenance score in this demo is rule-based anomaly detection, not a trained machine-learning model or a safety-certified diagnostic system. Thresholds and generated sensor values are illustrative.

## Features

- Simulated edge telemetry for vehicle speed, engine RPM, engine temperature, and tire pressure.
- Probabilistic injection of overheating/high-RPM and low-pressure faults.
- Pydantic request validation and FastAPI ingestion/read endpoints.
- A bounded in-memory telemetry history and anomaly alert feed.
- A 0–100 health score with `HEALTHY`, `WARNING`, and `CRITICAL` states.
- A live Streamlit control room with health banners, delta metrics, Plotly gauges, time-series charts, and diagnostics.

## Tech Stack

- **Backend API:** Python, FastAPI, Uvicorn, Pydantic
- **Edge simulation:** Python, Requests
- **Control room UI:** Streamlit, Pandas, Plotly

## Architecture and Data Flow

```text
simulator.py  -- POST /ingest -->  backend.py
                                      |  stores scored telemetry
                                      |  stores anomaly alerts
dashboard.py  -- GET /telemetry ----|
              -- GET /alerts --------
```

1. The simulator creates a timestamped sensor reading approximately once per second.
2. The backend validates each reading, calculates a health score and severity, and stores the enriched record.
3. If one or more diagnostic rules are triggered, the backend adds an alert record.
4. The dashboard polls the telemetry and alert endpoints and redraws its panels.

## Code Walkthrough

### `simulator.py` — edge device simulator

`generate_sensor_data()` builds a payload with a vehicle ID, UTC timestamp, and sensor values. Normal readings use bounded random ranges. A single random draw chooses between the fault paths:

- Below `0.08` (8%): inject high engine temperature and high RPM together.
- From `0.08` up to (but not including) `0.15` (7%): inject low tire pressure.
- Otherwise (85%): generate normal-range values.

The main loop posts each payload as JSON to `http://127.0.0.1:8000/ingest`, waits up to two seconds for a response, prints the returned health status/score, and sleeps for one second before sending the next reading. The vehicle ID defaults to `BMW_X5_001`; change the function's default to simulate a different vehicle.

### `backend.py` — ingestion and diagnostics API

`VehicleTelemetry` is the Pydantic schema for incoming requests. FastAPI uses it to parse and validate the required fields before `ingest_telemetry()` runs.

`evaluate_vehicle_health()` starts at 100 and applies these independent deductions:

| Condition | Score deduction | Severity effect |
| --- | ---: | --- |
| Engine temperature `>= 110°C` | 45 | `CRITICAL` |
| Engine temperature `>= 103°C` and `< 110°C` | 15 | `WARNING` |
| Engine RPM `>= 4500` | 25 | `CRITICAL` |
| Tire pressure `<= 26 PSI` | 30 | `WARNING`, unless already `CRITICAL` |

Deductions accumulate when multiple conditions occur, and the final score is clamped to at least zero. Critical conditions take precedence over a tire-pressure warning. The function also returns human-readable diagnostic messages for triggered rules.

`POST /ingest` enriches the validated payload with `health_score` and `health_status`, then appends it to `telemetry_history`. When there are diagnostics, it also appends a timestamped alert to `alerts_history`. Both histories are in-memory `deque` objects: telemetry retains at most 100 records and alerts at most 25. Older entries are discarded as new ones arrive; data is lost when the process restarts.

| Endpoint | Purpose |
| --- | --- |
| `POST /ingest` | Validate a telemetry payload, score it, and return the resulting status and score. |
| `GET /telemetry` | Return the retained telemetry records, including health fields. |
| `GET /alerts` | Return the retained diagnostic alerts. |

FastAPI's interactive API documentation is available at `http://127.0.0.1:8000/docs` while the backend is running.

### `dashboard.py` — Streamlit control room

The dashboard requests `/telemetry` and `/alerts` on a one-second loop. It converts the telemetry records to a Pandas DataFrame, uses the two newest rows to calculate KPI deltas, and draws Plotly speed, RPM, and temperature gauges. It charts speed and temperature history alongside a live diagnostics panel. If fewer than two readings have arrived, it shows a waiting state; if the API cannot be reached, it shows a backend connection message.

The displayed health score summarizes the backend's current rule evaluation for each reading. The demo does not train a model, estimate future failures, or persist records across restarts.

## Requirements

- Python 3.9 or newer
- `pip`

## Run Locally

Open three terminals in the project directory.

1. Install the dependencies:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

2. Start the API:

   ```bash
   uvicorn backend:app --reload
   ```

3. Start the simulator:

   ```bash
   python3 simulator.py
   ```

4. Start the dashboard:

   ```bash
   streamlit run dashboard.py
   ```

The simulator and dashboard use `127.0.0.1:8000` by default. Keep the backend running while using either process.

## Example Telemetry Payload

```json
{
  "vehicle_id": "BMW_X5_001",
  "timestamp": "2026-11-17T17:00:00+00:00",
  "speed_kmh": 105.4,
  "engine_rpm": 2600,
  "engine_temp_c": 94.2,
  "tire_pressure_psi": 33.1
}
```

## Configuration and Limitations

- The service binds to localhost in the simulator/dashboard defaults; update their URLs if running components on different hosts.
- Sensor values and injected faults are synthetic. They are intended for development and demonstrations only.
- Health thresholds are implemented in `evaluate_vehicle_health()` in `backend.py`.
- Histories are process-local and bounded; use a database or message broker for durable or multi-instance deployments.
- The simulator currently sends one vehicle stream. Multiple streams can be modeled by changing the vehicle ID or running additional simulator processes with distinct IDs.
