import dash
from dash import dcc, html
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import pandas as pd
import numpy as np
from datetime import datetime
import os
import stat
import psutil
import GPUtil

# ==== CONFIGURATION ====
LOG_DIR = os.path.expanduser("~/system_logs")
os.makedirs(LOG_DIR, exist_ok=True)
CSV_FILENAME = os.path.join(LOG_DIR, "system_monitoring_logs.csv")

CSV_COLUMNS = [
    "Timestamp", "CPU Utilization (%)", "Total Memory (GB)", "Available Memory (GB)",
    "Memory Usage (%)", "Total Disk Space (GB)", "Used Disk Space (GB)", "Disk Usage (%)",
    "Processes Running", "GPU Utilization (%)", "Memory Utilization (%)", "Temperature (C)"
]

# ==== DASH APP SETUP ====
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
historical_data = []

# ==== GET SYSTEM INFO ====
def get_system_info():
    gpu_data = {
        "GPU Utilization (%)": 0.0,
        "Memory Utilization (%)": 0.0,
        "Temperature (C)": 0.0,
    }
    try:
        gpus = GPUtil.getGPUs()
        if gpus:
            gpu = gpus[0]
            gpu_data["GPU Utilization (%)"] = round(gpu.load * 100, 2)
            gpu_data["Memory Utilization (%)"] = round(gpu.memoryUsed / gpu.memoryTotal * 100, 2)
            gpu_data["Temperature (C)"] = round(gpu.temperature, 2)
    except Exception as e:
        print(f"[GPU ERROR] {e}")

    system_data = {
        "Timestamp": datetime.now().isoformat(sep=' ', timespec='seconds'),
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

# ==== LOG TO CSV ====
def log_to_csv(data):
    try:
        file_exists = os.path.exists(CSV_FILENAME)
        df = pd.DataFrame([data])
        df.to_csv(CSV_FILENAME, mode='a', header=not file_exists, index=False)

        if not file_exists:
            os.chmod(CSV_FILENAME, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP |
                     stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH)
    except Exception as e:
        print(f"[LOG ERROR] {e}")

# ==== DASH LAYOUT ====
app.layout = dbc.Container([
    html.H1("System Monitoring Dashboard", className="text-center my-4"),
    dbc.Row([
        dbc.Col(dbc.Card([dbc.CardHeader("CPU"), dbc.CardBody(html.H3(id='cpu-util', className='text-center'))]), width=2),
        dbc.Col(dbc.Card([dbc.CardHeader("Memory"), dbc.CardBody(html.H3(id='mem-usage', className='text-center'))]), width=2),
        dbc.Col(dbc.Card([dbc.CardHeader("Disk"), dbc.CardBody(html.H3(id='disk-usage', className='text-center'))]), width=2),
        dbc.Col(dbc.Card([dbc.CardHeader("GPU"), dbc.CardBody(html.H3(id='gpu-util', className='text-center'))]), width=2),
        dbc.Col(dbc.Card([dbc.CardHeader("GPU Mem"), dbc.CardBody(html.H3(id='gpu-mem-util', className='text-center'))]), width=2),
        dbc.Col(dbc.Card([dbc.CardHeader("Processes"), dbc.CardBody(html.H3(id='process-count', className='text-center'))]), width=2),
    ], className="mb-4"),
    dbc.Row([
        dbc.Col(dbc.Card([dbc.CardHeader("CPU Usage"), dbc.CardBody(dcc.Graph(id='cpu-graph'))]), width=6),
        dbc.Col(dbc.Card([dbc.CardHeader("Memory Usage"), dbc.CardBody(dcc.Graph(id='mem-graph'))]), width=6),
    ]),
    dbc.Row([
        dbc.Col(dbc.Card([dbc.CardHeader("Disk Usage"), dbc.CardBody(dcc.Graph(id='disk-graph'))]), width=6),
        dbc.Col(dbc.Card([dbc.CardHeader("Processes"), dbc.CardBody(dcc.Graph(id='process-graph'))]), width=6),
    ]),
    dbc.Row([
        dbc.Col(dbc.Card([dbc.CardHeader("GPU Usage"), dbc.CardBody(dcc.Graph(id='gpu-graph'))]), width=6),
        dbc.Col(dbc.Card([dbc.CardHeader("GPU Memory Usage"), dbc.CardBody(dcc.Graph(id='gpu-mem-graph'))]), width=6),
    ]),
    dbc.Row([
        dbc.Col(dbc.Button("Export Logs", id='export-button', color='primary', className='mt-3')),
    ]),
    dcc.Download(id='export-download'),
    dcc.Interval(id='interval-component', interval=1*1000, n_intervals=0)
], fluid=True)

# ==== DASH CALLBACKS ====
@app.callback(
    [
        Output('cpu-util', 'children'),
        Output('mem-usage', 'children'),
        Output('disk-usage', 'children'),
        Output('process-count', 'children'),
        Output('gpu-util', 'children'),
        Output('gpu-mem-util', 'children'),
        Output('cpu-graph', 'figure'),
        Output('mem-graph', 'figure'),
        Output('disk-graph', 'figure'),
        Output('process-graph', 'figure'),
        Output('gpu-graph', 'figure'),
        Output('gpu-mem-graph', 'figure'),
    ],
    [Input('interval-component', 'n_intervals')]
)
def update_dashboard(n):
    data = get_system_info()
    historical_data.append(data)
    log_to_csv(data)
    if len(historical_data) > 100:
        historical_data.pop(0)
    df = pd.DataFrame(historical_data)

    def line_fig(df, column, title, color):
        return {
            'data': [go.Scatter(x=df['Timestamp'], y=df[column], mode='lines+markers', line=dict(color=color))],
            'layout': go.Layout(title=title, xaxis={'title': 'Time'}, yaxis={'title': column})
        }

    return [
        f"{data['CPU Utilization (%)']}%",
        f"{data['Memory Usage (%)']}%",
        f"{data['Disk Usage (%)']}%",
        f"{data['Processes Running']}",
        f"{data['GPU Utilization (%)']}%",
        f"{data['Memory Utilization (%)']}%",
        line_fig(df, 'CPU Utilization (%)', 'CPU Utilization', 'blue'),
        line_fig(df, 'Memory Usage (%)', 'Memory Usage', 'green'),
        line_fig(df, 'Disk Usage (%)', 'Disk Usage', 'red'),
        line_fig(df, 'Processes Running', 'Running Processes', 'purple'),
        line_fig(df, 'GPU Utilization (%)', 'GPU Utilization', 'orange'),
        line_fig(df, 'Memory Utilization (%)', 'GPU Memory Utilization', 'teal'),
    ]

# ==== DOWNLOAD CALLBACK ====
@app.callback(
    Output('export-download', 'data'),
    [Input('export-button', 'n_clicks')],
    prevent_initial_call=True
)
def export_logs(n):
    try:
        if os.path.exists(CSV_FILENAME):
            df = pd.read_csv(CSV_FILENAME)
        else:
            df = pd.DataFrame(columns=CSV_COLUMNS)
        return dcc.send_data_frame(df.to_csv, "system_monitoring_logs.csv", index=False)
    except Exception as e:
        print(f"[EXPORT ERROR] {e}")
        return dcc.send_data_frame(pd.DataFrame(columns=CSV_COLUMNS).to_csv, "system_monitoring_logs.csv", index=False)

# ==== RUN APP ====
if __name__ == '__main__':
    app.run_server(debug=True, port=8501, host='0.0.0.0')
