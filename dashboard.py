import streamlit as st
import requests
import pandas as pd
import time

st.set_page_config(page_title="Fleet Control Room", layout="wide")

st.title("🛰️ Connected Fleet Telematics — Predictive Maintenance HUD")
st.caption("Real-time sensor stream, vehicle health scoring, and automated anomaly diagnostics")

TELEMETRY_URL = "http://127.0.0.1:8000/telemetry"
ALERTS_URL = "http://127.0.0.1:8000/alerts"

status_placeholder = st.empty()
kpi_placeholder = st.empty()
charts_placeholder = st.empty()
alerts_placeholder = st.empty()

while True:
    try:
        res_tel = requests.get(TELEMETRY_URL, timeout=2)
        res_alt = requests.get(ALERTS_URL, timeout=2)

        if res_tel.status_code == 200:
            data = res_tel.json()
            alerts = res_alt.json() if res_alt.status_code == 200 else []

            if len(data) > 0:
                df = pd.DataFrame(data)
                latest = df.iloc[-1]
                status = latest.get("health_status", "HEALTHY")
                score = latest.get("health_score", 100)

                # 1. Live System Health Banner
                with status_placeholder.container():
                    if status == "CRITICAL":
                        st.error(f"🚨 CRITICAL MAINTENANCE ALERT — Vehicle `{latest['vehicle_id']}` Health Dropped to **{score}%**!")
                    elif status == "WARNING":
                        st.warning(f"⚠️ PREVENTIVE WARNING — Vehicle `{latest['vehicle_id']}` Health at **{score}%**")
                    else:
                        st.success(f"✅ ALL SYSTEMS NOMINAL — Vehicle `{latest['vehicle_id']}` Health: **{score}%**")

                # 2. Live KPI Metric Cards
                with kpi_placeholder.container():
                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("Vehicle Health", f"{score}%")
                    c2.metric("Speed", f"{latest['speed_kmh']} km/h")
                    c3.metric("Engine RPM", f"{latest['engine_rpm']} RPM")
                    c4.metric("Engine Temp", f"{latest['engine_temp_c']} °C")
                    c5.metric("Tire Pressure", f"{latest['tire_pressure_psi']} PSI")

                # 3. Live Time-Series Charts
                with charts_placeholder.container():
                    col_left, col_right = st.columns(2)
                    with col_left:
                        st.markdown("**📈 Speed (km/h) & Engine Temp (°C)**")
                        st.line_chart(df[["speed_kmh", "engine_temp_c"]])
                    with col_right:
                        st.markdown("**💚 Vehicle Health Score (%) & RPM**")
                        st.line_chart(df[["health_score"]])

                # 4. Predictive Maintenance Alerts Feed
                with alerts_placeholder.container():
                    st.markdown("**🚨 Live Predictive Maintenance & Anomaly Log**")
                    if len(alerts) > 0:
                        st.dataframe(pd.DataFrame(alerts)[::-1], use_container_width=True)
                    else:
                        st.info("No anomalies detected yet. Monitoring stream...")
            else:
                status_placeholder.info("Waiting for vehicle telemetry stream...")
    except Exception:
        status_placeholder.error("❌ Cannot reach FastAPI backend at http://127.0.0.1:8000.")

    time.sleep(1)
