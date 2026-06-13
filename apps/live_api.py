from flask import Flask, jsonify, request
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta
import logging
import calendar
from functools import wraps

# Initialize Flask app
app = Flask(__name__)
#CORS(app)  # Enable CORS for all routes
CORS(app, resources={r"/api/*": {"origins": "http://localhost:8080"}}, supports_credentials=True)

# Database configuration
db_config = {
    'host': '45.63.87.86',
    'port': 3306,
    'user': 'vision',
    'password': '123@Mahadi',
    'database': 'vision_database'
}

# Table names
USER_TABLE = 'user'
HOURLY_TABLE = 'hourly_traffic_summary'
DAILY_TABLE = 'daily_traffic_summary_final'
WEEKLY_TABLE = 'weekly_traffic_summary_final'
MONTHLY_TABLE = 'monthly_traffic_summary_final'
YEARLY_TABLE = 'yearly_traffic_summary_final'
MINUTE_TABLE = 'minute_update_traffic_summary'

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def format_timedelta_to_time(td):
    """Convert timedelta to HH:MM:SS string."""
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def require_username(f):
    """Decorator to validate user_name in X-Username header and use it as cam_source."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_name = request.headers.get('X-Username')
        if not user_name:
            return jsonify({'error': 'Missing X-Username header'}), 401

        try:
            conn = mysql.connector.connect(**db_config)
            cursor = conn.cursor(dictionary=True)
            query = f"SELECT user_name FROM {USER_TABLE} WHERE user_name = %s"
            cursor.execute(query, (user_name,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if not user:
                return jsonify({'error': 'Invalid user_name'}), 401

            # Pass user_name as cam_source to the endpoint
            return f(cam_source=user_name, *args, **kwargs)
        except Error as e:
            logger.error(f"Database error during user validation: {str(e)}")
            return jsonify({'error': f"Database error: {str(e)}"}), 500
        except Exception as e:
            logger.error(f"Server error during user validation: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500
    return decorated_function

@app.route('/api/authenticate', methods=['POST'])
def authenticate_user():
    try:
        # Check for required JSON body parameters
        data = request.get_json()
        if not data or 'user_name' not in data or 'password' not in data:
            return jsonify({'error': 'Missing parameters: user_name and password are required'}), 400

        user_name = data['user_name']
        password = data['password']

        # Establish database connection
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Query user table with AES_DECRYPT
        query = f"""
            SELECT user_name, 
                   CAST(AES_DECRYPT(FROM_BASE64(password), 'vision_app') AS CHAR) AS decrypted_password
            FROM {USER_TABLE}
            WHERE user_name = %s
        """
        cursor.execute(query, (user_name,))
        user = cursor.fetchone()

        # Close database connections
        cursor.close()
        conn.close()

        if not user or user['decrypted_password'] != password:
            return jsonify({'error': 'Invalid username or password'}), 401

        return jsonify({'message': 'Authentication successful', 'user_name': user_name}), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/traffic', methods=['GET'])
@require_username
def get_traffic_data(cam_source):
    try:
        input_date = request.args.get('date')
        if not input_date:
            return jsonify({'error': 'Missing parameter: date is required'}), 400

        try:
            parsed_date = datetime.strptime(input_date, '%m/%d/%Y').date()
            formatted_date = parsed_date.strftime('%Y-%m-%d')
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use MM/DD/YYYY (e.g., 8/27/2025)'}), 400

        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Hourly data query
        query_hourly = f"""
            SELECT work_hour, total_entry, total_entry_90
            FROM {HOURLY_TABLE}
            WHERE cam_source = %s AND work_date = %s
            ORDER BY work_hour ASC
        """
        cursor.execute(query_hourly, (cam_source, formatted_date))
        hourly_data = cursor.fetchall()

        for row in hourly_data:
            row['work_hour'] = format_timedelta_to_time(row['work_hour'])

        # Daily data query
        query_daily = f"""
            SELECT total_entry, total_entry_90, peak_count, peak_date, peak_day, peak_time,
                   offpeak_count, offpeak_date, offpeak_day, offpeak_time
            FROM {DAILY_TABLE}
            WHERE cam_source = %s AND work_date = %s
        """
        cursor.execute(query_daily, (cam_source, formatted_date))
        daily_data = cursor.fetchone()

        cursor.close()
        conn.close()

        if not hourly_data and not daily_data:
            return jsonify({'message': 'No data found for the given user and date'}), 200

        if daily_data:
            daily_data['peak_date'] = daily_data['peak_date'].strftime('%Y-%m-%d') if daily_data['peak_date'] else None
            daily_data['offpeak_date'] = daily_data['offpeak_date'].strftime('%Y-%m-%d') if daily_data['offpeak_date'] else None
            daily_data['peak_time'] = format_timedelta_to_time(daily_data['peak_time']) if daily_data['peak_time'] else None
            daily_data['offpeak_time'] = format_timedelta_to_time(daily_data['offpeak_time']) if daily_data['offpeak_time'] else None

        return jsonify({
            'hourly_data': hourly_data,
            'daily_data': daily_data
        }), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/weekly_traffic', methods=['GET'])
@require_username
def get_weekly_traffic_data(cam_source):
    try:
        input_date = request.args.get('date')
        if not input_date:
            return jsonify({'error': 'Missing parameter: date is required'}), 400

        try:
            parsed_date = datetime.strptime(input_date, '%m/%d/%Y').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use MM/DD/YYYY (e.g., 8/28/2025)'}), 400

        year = parsed_date.year
        month = parsed_date.month
        week_num = (parsed_date.day - 1) // 7 + 1
        start_date = parsed_date - timedelta(days=parsed_date.weekday())
        end_date = start_date + timedelta(days=6)

        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Daily data query
        query_daily = f"""
            SELECT work_date, total_entry, total_entry_90, 
                   total_entry_morning, total_entry_morning_90,
                   total_entry_afternoon, total_entry_afternoon_90,
                   total_entry_evening, total_entry_evening_90,
                   total_entry_night, total_entry_night_90
            FROM {DAILY_TABLE}
            WHERE cam_source = %s AND work_date BETWEEN %s AND %s
            ORDER BY work_date ASC
        """
        cursor.execute(query_daily, (cam_source, start_date, end_date))
        daily_data = cursor.fetchall()

        for row in daily_data:
            row['work_date'] = row['work_date'].strftime('%Y-%m-%d')

        # Weekly data query
        query_weekly = f"""
            SELECT total_entry, total_entry_90, peak_count, peak_date, peak_day, peak_time,
                   offpeak_count, offpeak_date, offpeak_day, offpeak_time
            FROM {WEEKLY_TABLE}
            WHERE cam_source = %s AND work_week = %s AND work_month = %s AND work_year = %s
        """
        cursor.execute(query_weekly, (cam_source, week_num, month, year))
        weekly_data = cursor.fetchone()

        cursor.close()
        conn.close()

        if not daily_data and not weekly_data:
            return jsonify({'message': 'No data found for the given user and week'}), 200

        if weekly_data:
            weekly_data['peak_date'] = weekly_data['peak_date'].strftime('%Y-%m-%d') if weekly_data['peak_date'] else None
            weekly_data['offpeak_date'] = weekly_data['offpeak_date'].strftime('%Y-%m-%d') if weekly_data['offpeak_date'] else None
            weekly_data['peak_time'] = format_timedelta_to_time(weekly_data['peak_time']) if weekly_data['peak_time'] else None
            weekly_data['offpeak_time'] = format_timedelta_to_time(weekly_data['offpeak_time']) if weekly_data['offpeak_time'] else None

        return jsonify({
            'week_number': week_num,
            'month': month,
            'year': year,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'daily_data': daily_data,
            'weekly_data': weekly_data
        }), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/monthly_traffic', methods=['GET'])
@require_username
def get_monthly_traffic_data(cam_source):
    try:
        input_date = request.args.get('date')
        if not input_date:
            return jsonify({'error': 'Missing parameter: date is required'}), 400

        try:
            parsed_date = datetime.strptime(input_date, '%m/%d/%Y').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use MM/DD/YYYY (e.g., 8/30/2025)'}), 400

        year = parsed_date.year
        month = parsed_date.month
        _, last_day = calendar.monthrange(year, month)
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, last_day).date()

        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Daily data query
        query_daily = f"""
            SELECT work_date, total_entry, total_entry_90, 
                   total_entry_morning, total_entry_morning_90,
                   total_entry_afternoon, total_entry_afternoon_90,
                   total_entry_evening, total_entry_evening_90,
                   total_entry_night, total_entry_night_90
            FROM {DAILY_TABLE}
            WHERE cam_source = %s AND work_date BETWEEN %s AND %s
            ORDER BY work_date ASC
        """
        cursor.execute(query_daily, (cam_source, start_date, end_date))
        daily_data = cursor.fetchall()

        for row in daily_data:
            row['work_date'] = row['work_date'].strftime('%Y-%m-%d')

        # Monthly data query
        query_monthly = f"""
            SELECT total_entry, total_entry_90, peak_count, peak_date, peak_day, peak_time,
                   offpeak_count, offpeak_date, offpeak_day, offpeak_time
            FROM {MONTHLY_TABLE}
            WHERE cam_source = %s AND work_month = %s AND work_year = %s
        """
        cursor.execute(query_monthly, (cam_source, month, year))
        monthly_data = cursor.fetchone()

        cursor.close()
        conn.close()

        if not daily_data and not monthly_data:
            return jsonify({'message': 'No data found for the given user and month'}), 200

        if monthly_data:
            monthly_data['peak_date'] = monthly_data['peak_date'].strftime('%Y-%m-%d') if monthly_data['peak_date'] else None
            monthly_data['offpeak_date'] = monthly_data['offpeak_date'].strftime('%Y-%m-%d') if monthly_data['offpeak_date'] else None
            monthly_data['peak_time'] = format_timedelta_to_time(monthly_data['peak_time']) if monthly_data['peak_time'] else None
            monthly_data['offpeak_time'] = format_timedelta_to_time(monthly_data['offpeak_time']) if monthly_data['offpeak_time'] else None

        return jsonify({
            'month': month,
            'year': year,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'daily_data': daily_data,
            'monthly_data': monthly_data
        }), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/yearly_traffic', methods=['GET'])
@require_username
def get_yearly_traffic_data(cam_source):
    try:
        input_date = request.args.get('date')
        if not input_date:
            return jsonify({'error': 'Missing parameter: date is required'}), 400

        try:
            parsed_date = datetime.strptime(input_date, '%m/%d/%Y').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use MM/DD/YYYY (e.g., 8/30/2025)'}), 400

        year = parsed_date.year
        start_date = datetime(year, 1, 1).date()
        end_date = datetime(year, 12, 31).date()

        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        # Monthly data query
        query_monthly = f"""
            SELECT work_month, total_entry, total_entry_90, 
                   total_entry_morning, total_entry_morning_90,
                   total_entry_afternoon, total_entry_afternoon_90,
                   total_entry_evening, total_entry_evening_90,
                   total_entry_night, total_entry_night_90
            FROM {MONTHLY_TABLE}
            WHERE cam_source = %s AND work_year = %s
            ORDER BY work_month ASC
        """
        cursor.execute(query_monthly, (cam_source, year))
        monthly_data = cursor.fetchall()

        # Yearly data query
        query_yearly = f"""
            SELECT total_entry, total_entry_90, peak_count, peak_date, peak_day, peak_time,
                   offpeak_count, offpeak_date, offpeak_day, offpeak_time
            FROM {YEARLY_TABLE}
            WHERE cam_source = %s AND work_year = %s
        """
        cursor.execute(query_yearly, (cam_source, year))
        yearly_data = cursor.fetchone()

        cursor.close()
        conn.close()

        if not monthly_data and not yearly_data:
            return jsonify({'message': 'No data found for the given user and year'}), 200

        if yearly_data:
            yearly_data['peak_date'] = yearly_data['peak_date'].strftime('%Y-%m-%d') if yearly_data['peak_date'] else None
            yearly_data['offpeak_date'] = yearly_data['offpeak_date'].strftime('%Y-%m-%d') if yearly_data['offpeak_date'] else None
            yearly_data['peak_time'] = format_timedelta_to_time(yearly_data['peak_time']) if yearly_data['peak_time'] else None
            yearly_data['offpeak_time'] = format_timedelta_to_time(yearly_data['offpeak_time']) if yearly_data['offpeak_time'] else None

        return jsonify({
            'year': year,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'monthly_data': monthly_data,
            'yearly_data': yearly_data
        }), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/minute_traffic', methods=['GET'])
@require_username
def get_minute_traffic_data(cam_source):
    try:
        input_date = request.args.get('date')
        if not input_date:
            return jsonify({'error': 'Missing parameter: date is required'}), 400

        try:
            parsed_date = datetime.strptime(input_date, '%m/%d/%Y').date()
            formatted_date = parsed_date.strftime('%Y-%m-%d')
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use MM/DD/YYYY (e.g., 8/27/2025)'}), 400

        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)

        query = f"""
            SELECT date_time, total_entry, net_difference
            FROM {MINUTE_TABLE}
            WHERE cam_source = %s AND DATE(date_time) = %s
            ORDER BY date_time ASC
        """
        cursor.execute(query, (cam_source, formatted_date))
        minute_data = cursor.fetchall()

        cursor.close()
        conn.close()

        if not minute_data:
            return jsonify({'message': 'No data found for the given user and date'}), 200

        for row in minute_data:
            row['date_time'] = row['date_time'].strftime('%Y-%m-%d %H:%M:%S')

        return jsonify({'minute_data': minute_data}), 200

    except Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f"Database error: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5500)