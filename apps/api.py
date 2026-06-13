from flask import Flask, request, jsonify
from flask_cors import CORS,cross_origin
from database import DatabaseConnection
from datetime import datetime, timedelta
import json

app = Flask(__name__)
#CORS(app, resources={r"/api/*": {"origins": "http://localhost:3000"}})

db = DatabaseConnection()

@app.before_request
def before_request():
    db.connect()

@app.after_request
def after_request(response):
    db.disconnect()
    return response

# Utility function to parse time range
def get_date_range(time_range, start_date=None, end_date=None):
    now = datetime.now()
    
    if start_date and end_date:
        return start_date, end_date
    
    if time_range == 'day':
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif time_range == 'week':
        start = now - timedelta(days=7)
        end = now
    elif time_range == 'month':
        start = now - timedelta(days=30)
        end = now
    elif time_range == 'year':
        start = now - timedelta(days=365)
        end = now
    else:
        start = now - timedelta(days=7)
        end = now
    
    return start, end

@app.route('/api/detection-logs', methods=['GET'])
def get_detection_logs():
    """
    Get detection logs with filtering
    Query Parameters:
    - timeRange: day, week, month, year
    - camSource: camera source filter
    - startDate: custom start date
    - endDate: custom end date
    """
    try:
        time_range = request.args.get('timeRange', 'week')
        cam_source = request.args.get('camSource', '')
        start_date = request.args.get('startDate')
        end_date = request.args.get('endDate')
        
        # Parse dates
        if start_date:
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        start, end = get_date_range(time_range, start_date, end_date)
        
        query = """
        SELECT Id, Accuracy_score, detection_count, date_time, 
               class_name, cam_source, Cam as cam
        FROM detections_log
        WHERE date_time BETWEEN %s AND %s
        """
        params = [start, end]
        
        if cam_source:
            query += " AND cam_source = %s"
            params.append(cam_source)
            
        query += " ORDER BY date_time DESC"
        
        results = db.execute_query(query, params)
        
        # Convert datetime objects to ISO strings
        for result in results:
            if result['date_time']:
                result['date_time'] = result['date_time'].isoformat()
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/current-occupancy', methods=['GET'])
def get_current_occupancy():
    """
    Get current occupancy for all cameras
    """
    try:
        cam_source = request.args.get('camSource', '')
        
        query = """
        SELECT Cam as cam, SUM(detection_count) as detection_count
        FROM detections_log 
        WHERE date_time >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
        """
        params = []
        
        if cam_source:
            query += " AND cam_source = %s"
            params.append(cam_source)
            
        query += " GROUP BY Cam"
        
        results = db.execute_query(query, params)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cam-sources', methods=['GET'])
@cross_origin()
def get_cam_sources():
    """
    Get available camera sources with counts
    """
    try:
        query = """
        SELECT cam_source as value, COUNT(*) as count
        FROM detections_log 
        GROUP BY cam_source
        ORDER BY count DESC
        """
        
        results = db.execute_query(query)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/utilization-grid', methods=['GET'])
def get_utilization_grid():
    """
    Get utilization data for heatmap grid
    """
    try:
        time_range = request.args.get('timeRange', 'week')
        camera = request.args.get('camera')
        cam_source = request.args.get('camSource', '')
        
        start, end = get_date_range(time_range)
        
        query = """
        SELECT 
            Cam as camera,
            DATE_FORMAT(date_time, '%H:%i') as time_slot,
            DAYOFWEEK(date_time) - 1 as day_of_week,
            SUM(detection_count) as detection_count,
            50 as capacity,
            CASE 
                WHEN SUM(detection_count) = 0 THEN 'low'
                WHEN SUM(detection_count) <= 20 THEN 'medium'
                ELSE 'high'
            END as occupancy_level,
            ROUND((SUM(detection_count) / 50.0) * 100, 2) as utilization_percentage
        FROM detections_log 
        WHERE date_time BETWEEN %s AND %s
        """
        params = [start, end]
        
        if cam_source:
            query += " AND cam_source = %s"
            params.append(cam_source)
            
        if camera:
            query += " AND Cam = %s"
            params.append(camera)
            
        query += """
        GROUP BY Cam, DATE_FORMAT(date_time, '%H:%i'), DAYOFWEEK(date_time)
        ORDER BY Cam, day_of_week, time_slot
        """
        
        results = db.execute_query(query, params)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/rooms', methods=['GET'])
def get_rooms():
    """
    Get room/camera information
    """
    try:
        query = """
        SELECT DISTINCT 
            Cam as id,
            Cam as name,
            50 as capacity,
            'camera' as type,
            1 as is_active
        FROM detections_log 
        ORDER BY Cam
        """
        
        results = db.execute_query(query)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics-summary', methods=['GET'])
def get_analytics_summary():
    """
    Get summary analytics data
    """
    try:
        time_range = request.args.get('timeRange', 'week')
        cam_source = request.args.get('camSource', '')
        
        start, end = get_date_range(time_range)
        
        # Total visitors
        query = """
        SELECT SUM(detection_count) as total_visitors
        FROM detections_log 
        WHERE date_time BETWEEN %s AND %s
        """
        params = [start, end]
        
        if cam_source:
            query += " AND cam_source = %s"
            params.append(cam_source)
        
        total_result = db.execute_query(query, params)
        total_visitors = total_result[0]['total_visitors'] if total_result else 0
        
        # Current occupancy
        current_query = """
        SELECT SUM(detection_count) as current_occupancy
        FROM detections_log 
        WHERE date_time >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
        """
        current_params = []
        
        if cam_source:
            current_query += " AND cam_source = %s"
            current_params.append(cam_source)
        
        current_result = db.execute_query(current_query, current_params)
        current_occupancy = current_result[0]['current_occupancy'] if current_result else 0
        
        return jsonify({
            'total_visitors': total_visitors or 0,
            'current_occupancy': current_occupancy or 0,
            'time_range': time_range
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3355)