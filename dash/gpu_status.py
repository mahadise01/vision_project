import time
import pandas as pd
import streamlit as st
import psutil
import os
from datetime import datetime
import plotly.express as px

# File to store logs
LOG_FILE = "gpu_status_logs.xlsx"

# Function to fetch GPU status (dummy implementation for non-NVIDIA GPU)
def get_gpu_status():
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        if gpus:
            gpu = gpus[0]  # Fetch stats of the first GPU
            return {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "GPU Utilization (%)": gpu.load * 100,
                "Memory Utilization (%)": gpu.memoryUtil * 100,
                "Temperature (C)": gpu.temperature,
            }
    except ImportError:
        st.warning("GPUtil module not found. Please install it using `pip install gputil`.")
        return None
    return {
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "GPU Utilization (%)": psutil.cpu_percent(),
        "Memory Utilization (%)": psutil.virtual_memory().percent,
        "Temperature (C)": None,  # No temperature for non-GPU
    }

# Function to append status to Excel file
def log_gpu_status():
    status = get_gpu_status()
    if status:
        if not os.path.exists(LOG_FILE):
            df = pd.DataFrame([status])
            df.to_excel(LOG_FILE, index=False)
        else:
            df = pd.read_excel(LOG_FILE, engine='openpyxl')
            df = df.append(status, ignore_index=True)
            df.to_excel(LOG_FILE, index=False)

# Background logging thread
def start_background_logging():
    while True:
        log_gpu_status()
        time.sleep(60)

# Export Excel feature
def export_excel():
    with open(LOG_FILE, "rb") as f:
        return f.read()

# Streamlit app
def main():
    st.title("GPU Status Dashboard")

    # Sidebar controls
    st.sidebar.title("Controls")
    export_btn = st.sidebar.button("Export Logs")

    if export_btn:
        if os.path.exists(LOG_FILE):
            export_data = export_excel()
            st.sidebar.download_button(
                label="Download Logs",
                data=export_data,
                file_name=f"gpu_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        else:
            st.sidebar.warning("No logs available to export!")

    # Load logs
    if os.path.exists(LOG_FILE):
        data = pd.read_excel(LOG_FILE, engine='openpyxl')

        # Show summary
        st.subheader("Summary")
        if not data.empty():
            col1, col2, col3 = st.columns(3)
            col1.metric("Max GPU Utilization", f"{data['GPU Utilization (%)'].max():.2f}%")
            col2.metric("Max Memory Utilization", f"{data['Memory Utilization (%)'].max():.2f}%")
            col3.metric(
                "Max Temperature",
                f"{data['Temperature (C)'].max() if data['Temperature (C)'].notna().any() else 'N/A'} \u00b0C",
            )

            # Visualization
            st.subheader("Visualizations")
            time_chart = px.line(data, x="Timestamp", y=["GPU Utilization (%)", "Memory Utilization (%)"],
                                 title="GPU and Memory Utilization Over Time")
            st.plotly_chart(time_chart)

            if "Temperature (C)" in data.columns and data["Temperature (C)"].notna().any():
                temp_chart = px.line(data, x="Timestamp", y="Temperature (C)", title="GPU Temperature Over Time")
                st.plotly_chart(temp_chart)

    else:
        st.warning("No logs found. Please wait for data to be logged.")

if __name__ == "__main__":
    from threading import Thread

    # Start logging in a separate thread
    if not os.path.exists(LOG_FILE) or os.path.getsize(LOG_FILE) == 0:
        logging_thread = Thread(target=start_background_logging, daemon=True)
        logging_thread.start()

    main()
