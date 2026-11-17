import streamlit as st
import requests
import pandas as pd
import time
import plotly.graph_objects as go

# 1. Page Config for Ultra-Wide F1 Layout
st.set_page_config(page_title="Pit Wall Telemetry", layout="wide", initial_sidebar_state="collapsed")

# 2. Custom CSS to inject an aggressive, dark-mode racing aesthetic
st.markdown("""
    <style>
    .block-container { padding-top: 1rem; padding-bottom: 1rem; }
    h1 { color: #FF1801; font-family: 'Helvetica Neue', sans-serif; text-transform: uppercase; font-weight: 900; }
    .stMetric { background-color: #0E1117; padding: 15px; border-radius: 8px; border-left: 5px solid #FF1801; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
    </style>
""", unsafe_allow_html=True)

st.title("🏎️ Paddock Pit Wall — Live Telemetry HUD")
st.caption("High-Frequency Edge Telemetry & Real-Time Diagnostics [Active Chassis: BMW_X5_001]")

TELEMETRY_URL = "http://127.0.0.1:8000/telemetry"
ALERTS_URL = "http://127.0.0.1:8000/alerts"

# UI Placeholders
status_placeholder = st.empty()
kpi_placeholder = st.empty()
gauges_placeholder = st.empty()
charts_placeholder = st.empty()

def create_gauge(val, title, max_val, color, warning_threshold):
    """Creates a sleek, F1-style Plotly gauge."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=val,
        title={'text': title, 'font': {'size': 18, 'color': 'white'}},
        number={'font': {'size': 40, 'color': color}},
        gauge={
            'axis': {'range': [0, max_val], 'tickcolor': "white"},
            'bar': {'color': color},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, warning_threshold], 'color': "rgba(255, 255, 255, 0.1)"},
                {'range': [warning_threshold, max_val], 'color': "rgba(255, 0, 0, 0.3)"} # Redline zone
            ],
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'color': "white"})
    return fig

while True:
    try:
        res_tel = requests.get(TELEMETRY_URL, timeout=2)
        res_alt = requests.get(ALERTS_URL, timeout=2)

        if res_tel.status_code == 200:
            data = res_tel.json()
            alerts = res_alt.json() if res_alt.status_code == 200 else []

            if len(data) > 1:
                df = pd.DataFrame(data)
                latest = df.iloc[-1]
                previous = df.iloc[-2] # Used to calculate live deltas!

                status = latest.get("health_status", "HEALTHY")
                score = latest.get("health_score", 100)

                # 1. LIVE SYSTEM HEALTH BANNER
                with status_placeholder.container():
                    if status == "CRITICAL":
                        st.error(f"🚨 **CRITICAL CHASSIS ALERT** — Immediate Pit Stop Required! (Health: {score}%)")
                    elif status == "WARNING":
                        st.warning(f"⚠️ **DIAGNOSTICS WARNING** — Monitor Telemetry Closely (Health: {score}%)")
                    else:
                        st.success(f"🏁 **SYSTEMS OPTIMAL** — Full Send Allowed (Health: {score}%)")

                # 2. DELTA KPI METRICS (Showing acceleration/deceleration)
                with kpi_placeholder.container():
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Current Speed", f"{latest['speed_kmh']} km/h", f"{round(latest['speed_kmh'] - previous['speed_kmh'], 1)} km/h")
                    c2.metric("Engine RPM", f"{latest['engine_rpm']}", f"{latest['engine_rpm'] - previous['engine_rpm']} RPM")
                    c3.metric("Core Temp", f"{latest['engine_temp_c']} °C", f"{round(latest['engine_temp_c'] - previous['engine_temp_c'], 1)} °C", delta_color="inverse")
                    c4.metric("Tire Pressure", f"{latest['tire_pressure_psi']} PSI", f"{round(latest['tire_pressure_psi'] - previous['tire_pressure_psi'], 1)} PSI")

                # 3. HIGH-PERFORMANCE GAUGES
                with gauges_placeholder.container():
                    g1, g2, g3 = st.columns(3)
                    with g1:
                        st.plotly_chart(create_gauge(latest['speed_kmh'], "SPEED (km/h)", 200, "#00E5FF", 140), use_container_width=True)
                    with g2:
                        st.plotly_chart(create_gauge(latest['engine_rpm'], "RPM", 8000, "#39FF14", 5500), use_container_width=True)
                    with g3:
                        st.plotly_chart(create_gauge(latest['engine_temp_c'], "TEMP (°C)", 150, "#FF1801", 110), use_container_width=True)

                # 4. OVERLAPPING TELEMETRY TRACES & ALERTS
                with charts_placeholder.container():
                    col_chart, col_alerts = st.columns([2, 1])
                    
                    with col_chart:
                        st.markdown("**🏎️ Live Telemetry Traces**")
                        # Overlapping speed and RPM on the same chart (scaled) for correlation
                        st.line_chart(df[["speed_kmh", "engine_temp_c"]], height=300)
                        
                    with col_alerts:
                        st.markdown("**🚨 Pit Wall Comm Log**")
                        if len(alerts) > 0:
                            st.dataframe(pd.DataFrame(alerts)[::-1], use_container_width=True, height=300)
                        else:
                            st.info("Radio check. Channel clear. No anomalies.")

            else:
                status_placeholder.info("Awaiting telemetry uplink from vehicle...")
    except Exception:
        status_placeholder.error("❌ SIGNAL LOST: Cannot reach Pit Wall Server (FastAPI).")

    time.sleep(1) # 1Hz Refresh Rate
