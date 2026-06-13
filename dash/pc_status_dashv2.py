import dash
import dash_core_components as dcc
import dash_html_components as html
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output, State
import plotly.graph_objs as go
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os
import io
import psutil

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Global variable to store historical data
historical_data = []

# Excel logging configuration
EXCEL_FILENAME = 'system_monitoring_logs.csv'



def get_cpu_info():
   
    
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

    return {**system_data}

def log_to_excel(data):
    """
    Log system monitoring data to an Excel file.
    Creates a new file if it doesn't exist, otherwise appends to existing file.
    """
    try:
        # Check if file exists
        if os.path.exists(EXCEL_FILENAME):
            # Read existing data
            df_existing = pd.read_csv(EXCEL_FILENAME)
            
            # Append new data
            df_new = pd.DataFrame([data])
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            # Create new DataFrame if file doesn't exist
            df_combined = pd.DataFrame([data])
        
        # Write to Excel
        df_combined.to_csv(EXCEL_FILENAME, index=False)
    except Exception as e:
        print(f"Error logging to Excel: {e}")

# Layout of the dashboard
app.layout = dbc.Container([
    html.H1("System Monitoring Dashboard", className="text-center my-4"),
    
    dbc.Row([
        # Summary Cards
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("CPU Utilization"),
                dbc.CardBody(html.H3(id='cpu-utilization-card', className='text-center'))
            ], className="mb-3 shadow")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Memory Usage"),
                dbc.CardBody(html.H3(id='memory-usage-card', className='text-center'))
            ], className="mb-3 shadow")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Disk Usage"),
                dbc.CardBody(html.H3(id='disk-usage-card', className='text-center'))
            ], className="mb-3 shadow")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Processes"),
                dbc.CardBody(html.H3(id='processes-card', className='text-center'))
            ], className="mb-3 shadow")
        ], width=3)
    ], className="mb-4"),
    
    # Graphs Row with Card and Shadow
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("CPU Utilization"),
                dbc.CardBody(dcc.Graph(id='cpu-utilization-graph'))
            ], className="mb-4 shadow")
        ], width=6),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Memory Usage"),
                dbc.CardBody(dcc.Graph(id='memory-usage-graph'))
            ], className="mb-4 shadow")
        ], width=6)
    ], className="mb-4"),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Disk Usage"),
                dbc.CardBody(dcc.Graph(id='disk-usage-graph'))
            ], className="mb-4 shadow")
        ], width=6),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Processes"),
                dbc.CardBody(dcc.Graph(id='processes-graph'))
            ], className="mb-4 shadow")
        ], width=6)
    ]),
    
    # Export Button and Interval Component
    dbc.Row([
        dbc.Col([
            dbc.Button("Export Logs", id='export-button', color='primary', className='mt-3')
        ])
    ]),
    
    # Download component for Excel export
    dcc.Download(id='export-download'),
    
    # Interval component for periodic updates
    dcc.Interval(
        id='interval-component',
        interval=1*1000,  # in milliseconds
        n_intervals=0
    )
], fluid=True)

# Callback to update data and graphs
@app.callback(
    [
        Output('cpu-utilization-card', 'children'),
        Output('memory-usage-card', 'children'),
        Output('disk-usage-card', 'children'),
        Output('processes-card', 'children'),
        Output('cpu-utilization-graph', 'figure'),
        Output('memory-usage-graph', 'figure'),
        Output('disk-usage-graph', 'figure'),
        Output('processes-graph', 'figure')
    ],
    [Input('interval-component', 'n_intervals')]
)
def update_dashboard(n):
    # Generate new data point
    new_data = get_cpu_info()
    historical_data.append(new_data)
    
    # Log to Excel
    log_to_excel(new_data)
    
    # Keep only last 20 data points
    if len(historical_data) > 20:
        historical_data.pop(0)
    
    # Convert to DataFrame for easier plotting
    df = pd.DataFrame(historical_data)
    
    # Card updates
    cpu_card = f"{new_data['CPU Utilization (%)']}%"
    memory_card = f"{new_data['Memory Usage (%)']}%"
    disk_card = f"{new_data['Disk Usage (%)']}%"
    processes_card = f"{new_data['Processes Running']}"
    
    # Create line graphs
    def create_line_graph(df, column, title, color):
        return {
            'data': [go.Scatter(
                x=df['Timestamp'], 
                y=df[column], 
                mode='lines+markers',
                line=dict(color=color),
                name=title
            )],
            'layout': go.Layout(
                title=title,
                xaxis={'title': 'Timestamp'},
                yaxis={'title': 'Value'}
            )
        }
    
    cpu_graph = create_line_graph(df, 'CPU Utilization (%)', 'CPU Utilization', 'blue')
    memory_graph = create_line_graph(df, 'Memory Usage (%)', 'Memory Usage', 'green')
    disk_graph = create_line_graph(df, 'Disk Usage (%)', 'Disk Usage', 'red')
    processes_graph = create_line_graph(df, 'Processes Running', 'Running Processes', 'purple')
    
    return [
        cpu_card, memory_card, disk_card, processes_card,
        cpu_graph, memory_graph, disk_graph, processes_graph
    ]

# Callback to handle Excel export
@app.callback(
    Output('export-download', 'data'),
    [Input('export-button', 'n_clicks')],
    prevent_initial_call=True
)
def export_logs(n_clicks):
    try:
        # Read the existing Excel file
        if os.path.exists(EXCEL_FILENAME):
            df = pd.read_csv(EXCEL_FILENAME)
            
            # Prepare download
            return dcc.send_data_frame(df.to_csv, "system_monitoring_logs.csv", index=False)
        else:
            # Return empty DataFrame if no logs exist
            return dcc.send_data_frame(pd.DataFrame().to_csv, "system_monitoring_logs.csv", index=False)
    except Exception as e:
        print(f"Error exporting logs: {e}")
        return None

# Run the app
if __name__ == '__main__':
    app.run_server(debug=True, port=8501, host="0.0.0.0")