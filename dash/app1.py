import mysql.connector
import pandas as pd
import streamlit as st
import plotly.express as px
from datetime import datetime

# Database connection details
db_config = {
    "host": "45.63.87.86",
    "user": "faisal",
    "password": "12345678",
    "database": "vision_database",
}

def fetch_data(query, params):
    try:
        # Establish the connection
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Execute the query
        cursor.execute(query, params)
        data = cursor.fetchall()

        # Convert data to DataFrame
        return pd.DataFrame(data)
    except mysql.connector.Error as err:
        st.error(f"Error: {err}")
        return pd.DataFrame()
    finally:
        # Ensure the connection is closed
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def plot_bar_chart(data, title):
    # Plot using Plotly
    fig = px.bar(
        data,
        x='date_time_log',
        y='count',
        title=title,
        labels={"date_time_log": "Date Time Log", "count": "Count"},
    )
    fig.update_layout(xaxis_title="Date Time Log", yaxis_title="Count", xaxis_tickangle=45, yaxis=dict(range=[0, max(data['count'].max(), 1)]))
    return fig

def plot_line_chart(data, title):
    # Plot using Plotly
    fig = px.line(
        data,
        x='date_time_log',
        y='count',
        color='Cam',
        title=title,
        labels={"date_time_log": "Date Time Log", "count": "Count"},
    )
    fig.update_layout(xaxis_title="Date Time Log", yaxis_title="Count", xaxis_tickangle=45, yaxis=dict(range=[0, max(data['count'].max(), 1)]))
    return fig

# Streamlit app
st.title("Data Visualization for Vision Database")

# Input filters
col1, col2 = st.columns(2)
with col1:
    start_date = st.date_input("Start Date")
with col2:
    start_time = st.time_input("Start Time")

col3, col4 = st.columns(2)
with col3:
    end_date = st.date_input("End Date")
with col4:
    end_time = st.time_input("End Time")

cam = st.text_input("Camera ID")

if st.button("Generate Chart"):
    if not start_date or not end_date or not cam:
        st.error("Please provide all inputs.")
    else:
        # Combine date and time into a single datetime
        start_datetime = datetime.combine(start_date, start_time)
        end_datetime = datetime.combine(end_date, end_time)

        # Calculate time difference
        time_difference = (end_datetime - start_datetime).total_seconds() / 3600

        # Convert datetimes to string format for SQL query
        start_datetime_str = start_datetime.strftime('%Y-%m-%d %H:%M:%S')
        end_datetime_str = end_datetime.strftime('%Y-%m-%d %H:%M:%S')

        if cam == "0":
            # Query for all cams
            query = """
            SELECT date_time_log, AVG(count) as count
            FROM hour_averages
            WHERE date_time_log BETWEEN %s AND %s
            GROUP BY date_time_log
            """
            avg_data = fetch_data(query, (start_datetime_str, end_datetime_str))

            line_query = """
            SELECT date_time_log, count, Cam
            FROM hour_averages
            WHERE date_time_log BETWEEN %s AND %s
            """
            line_data = fetch_data(line_query, (start_datetime_str, end_datetime_str))

            # Calculate metrics for all cams
            if not line_data.empty:
                highest_count = line_data['count'].max()
                highest_row = line_data.loc[line_data['count'].idxmax()]
                highest_cam = highest_row['Cam']
                highest_time = highest_row['date_time_log']

                # Display cards with borders
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Highest Count</h4>
                        <p style='font-size: 18px; margin: 0;'>{highest_count}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )
                with col2:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Highest Cam</h4>
                        <p style='font-size: 18px; margin: 0;'>{highest_cam}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )
                with col3:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Date/Time</h4>
                        <p style='font-size: 18px; margin: 0;'>{highest_time.strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )

            # Plot average bar chart
            st.subheader("Bar Chart - Average Count Across All Cameras")
            bar_chart = plot_bar_chart(avg_data, "Average Count Across All Cameras")
            st.plotly_chart(bar_chart)

            # Plot line chart for individual cams
            st.subheader("Line Chart - Count Per Camera")
            line_chart = plot_line_chart(line_data, "Count Per Camera")
            st.plotly_chart(line_chart)

            # Display filtered data
            st.subheader("Filtered Data Table - Average Count")
            st.dataframe(avg_data)

            st.subheader("Filtered Data Table - Count Per Camera")
            st.dataframe(line_data)
        else:
            if time_difference <= 1:
                # Query for minute averages
                query = """
                SELECT ID, date_time_log, score, count, Cam
                FROM minute_averages
                WHERE date_time_log BETWEEN %s AND %s AND Cam = %s
                """
                data = fetch_data(query, (start_datetime_str, end_datetime_str, cam))
                chart_title = "Count vs Date Time Log (Minute Averages)"
            else:
                # Query for hourly averages
                query = """
                SELECT ID, date_time_log, score, count, Cam
                FROM hour_averages
                WHERE date_time_log BETWEEN %s AND %s AND Cam = %s
                """
                data = fetch_data(query, (start_datetime_str, end_datetime_str, cam))
                chart_title = "Count vs Date Time Log (Hourly Averages)"

            # Calculate metrics
            if not data.empty:
                data['date_time_log'] = pd.to_datetime(data['date_time_log'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
                highest_count = data['count'].max()
                highest_time = data.loc[data['count'].idxmax(), 'date_time_log']
                average_count = data['count'].mean()

                # Display cards with borders
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Highest Count</h4>
                        <p style='font-size: 18px; margin: 0;'>{highest_count}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )
                with col2:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Highest Time</h4>
                        <p style='font-size: 18px; margin: 0;'>{highest_time.strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )
                with col3:
                    st.markdown(
                        f"""<div style='border: 1px solid #ccc; padding: 10px; border-radius: 5px; text-align: center;'>
                        <h4>Average Count</h4>
                        <p style='font-size: 18px; margin: 0;'>{average_count:.2f}</p>
                        </div>""",
                        unsafe_allow_html=True
                    )

                # Display charts
                st.subheader("Charts")
                col1, col2 = st.columns(2)
                with col1:
                    bar_chart = plot_bar_chart(data, chart_title)
                    st.plotly_chart(bar_chart)
                with col2:
                    line_chart = plot_line_chart(data, chart_title)
                    st.plotly_chart(line_chart)

                # Display filtered data
                st.subheader("Filtered Data Table")
                st.dataframe(data)
            else:
                st.warning("No data available for the selected filters.")
