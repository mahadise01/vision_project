import time
import os
import pandas as pd
from datetime import datetime
import psutil
import GPUtil  # New library for GPU stats

# File to store logs
LOG_FILE = "gpu_status_logs.xlsx"

# Function to fetch GPU status and system info
def get_system_info():
    gpu_data = {
        "GPU Utilization (%)": None,
        "Memory Utilization (%)": None,
        "Temperature (C)": None,
    }

    try:
        # Get the available GPU(s)
        gpus = GPUtil.getGPUs()
        if gpus:
            gpu = gpus[0]  # Assuming the first GPU (index 0)
            gpu_data["GPU Utilization (%)"] = gpu.load * 100  # GPU utilization in percentage
            gpu_data["Memory Utilization (%)"] = gpu.memoryUsed / gpu.memoryTotal * 100  # Memory utilization in percentage
            gpu_data["Temperature (C)"] = gpu.temperature  # GPU temperature

    except Exception as e:
        print(f"Error fetching GPU data: {e}")

    # Add system information
    system_data = {
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "CPU Utilization (%)": psutil.cpu_percent(),
        "Total Memory (GB)": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        "Available Memory (GB)": round(psutil.virtual_memory().available / (1024 ** 3), 2),
        "Memory Usage (%)": psutil.virtual_memory().percent,
        "Total Disk Space (GB)": round(psutil.disk_usage('/').total / (1024 ** 3), 2),
        "Used Disk Space (GB)": round(psutil.disk_usage('/').used / (1024 ** 3), 2),
        "Disk Usage (%)": psutil.disk_usage('/').percent,
        "Processes Running": len(psutil.pids()),
    }

    return {**system_data, **gpu_data}

# Function to append status to Excel file
def log_system_info():
    info = get_system_info()
    if info:
        # Remove entries with empty or invalid GPU data
        if any(value is not None for value in [info["GPU Utilization (%)"], info["Memory Utilization (%)"], info["Temperature (C)"]]):
            if not os.path.exists(LOG_FILE):
                df = pd.DataFrame([info])
                df.to_excel(LOG_FILE, index=False)
                print("Log file created and initial log saved.")
            else:
                try:
                    df = pd.read_excel(LOG_FILE)
                except Exception as e:
                    print(f"Error reading the log file: {e}")
                    df = pd.DataFrame()

                new_row = pd.DataFrame([info])
                df = pd.concat([df, new_row], ignore_index=True)
                df.to_excel(LOG_FILE, index=False)
                print("Log appended.")
        else:
            print("No valid GPU data to append.")

# Continuous logging
def start_logging():
    while True:
        log_system_info()
        time.sleep(60)

if __name__ == "__main__":
    print("Starting system and GPU status logging. Logs will be updated every 1 minute.")
    start_logging()
