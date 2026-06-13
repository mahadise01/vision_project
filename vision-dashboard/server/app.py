from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
import pymysql
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'db': os.getenv('DB_NAME', 'your_db_name'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

@app.route('/api/data')
def get_data():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # Get data from the last 24 hours
            query = """
                SELECT 
                    Id,
                    class_name as detection_type,
                    detection_count as count,
                    date_time,
                    Cam as Cam_no,
                    cam_source as source,
                    accuracy_score as score
                    
                FROM detections_log 
                WHERE date_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                ORDER BY date_time DESC
            """
            cursor.execute(query)
            results = cursor.fetchall()
            
            # Format the data to match the frontend expectations
            formatted_data = []
            for row in results:
                formatted_data.append({
                    'id': row['Id'],
                    'source': f"Cam {row['Cam_no']}" if row['Cam_no'] else row['source'],
                    'count': row['count'],
                    'datetime': row['date_time'].isoformat(),
                    'detection_type': row['detection_type'],
                    'score': row['score']
                })
            
            return jsonify(formatted_data)
    except Exception as e:
        print(f"Error fetching data: {e}")
        return jsonify([]), 500
    finally:
        if 'conn' in locals():
            conn.close()



@app.route('/api/cameras', methods=['POST'])
def add_camera():
    """Add a new camera to the database"""
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # Insert new camera
            insert_query = """
            INSERT INTO cameras (name, source_type, location, camera_type, status, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            
            now = datetime.now()
            params = (
                data['name'],
                data['source_type'],
                data['location'],
                data['camera_type'],
                'active',  # default status
                now,
                now
            )
            
            camera_id = db_manager.execute_query(insert_query, params)
            
            logger.info(f"Camera added successfully: ID {camera_id}, Name: {data['name']}")
            
            return jsonify({
                'message': 'Camera added successfully',
                'camera_id': camera_id,
                'camera': {
                    'id': camera_id,
                    'name': data['name'],
                    'source_type': data['source_type'],
                    'location': data['location'],
                    'camera_type': data['camera_type'],
                    'status': 'active',
                    'created_at': now.isoformat()
                }
            }), 201
    
    except Exception as e:
        print(f"Error fetching data: {e}")
        return jsonify([]), 500
    finally:
        if 'conn' in locals():
            conn.close()


@app.route('/api/tracker')
def get_tracker():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # Get data from the last 24 hours
            query = """
                SELECT frame_number, object_id, event_type, center_x, center_y, timestamp  
                FROM tracking_log 
                WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                ORDER BY timestamp DESC
            """
            cursor.execute(query)
            results = cursor.fetchall()
            
            # Format the data to match the frontend expectations
            formatted_data = []
            for row in results:
                formatted_data.append({
                    'id': row['frame_number'],
                    'object_id': row['object_id'],
                    'event_type': row['event_type'],
                    'datetime': row['timestamp'].isoformat(),
                    'center_x': row['center_x'],
                    'center_y': row['center_y']
                })
            
            return jsonify(formatted_data)
    except Exception as e:
        print(f"Error fetching data: {e}")
        return jsonify([]), 500
    finally:
        if 'conn' in locals():
            conn.close()







@app.route('/api/stats')
def get_stats():
    
    cam = request.args.get('filter', default='all', type=str).lower()  # Force lowercase
    if cam == 'all':
        cam = None
        
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:

            # Get current stats
            query = """
                WITH
                    stats AS (
                        SELECT
                            COUNT(*) AS total_count,
                            AVG(detection_count) AS avg_count,
                            MAX(detection_count) AS highest_count
                        FROM vision_database.detections_log
                        WHERE date_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                    ),
                    top_rec AS (
                        SELECT
                            cam,
                            date_time AS detection_log,
                            detection_count AS top_count
                        FROM vision_database.detections_log
                        WHERE date_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                        ORDER BY detection_count DESC
                        LIMIT 1
                    )
                SELECT
                    s.total_count,
                    s.avg_count,
                    s.highest_count,
                    t.cam AS camera,
                    t.detection_log,
                    t.top_count AS count
                FROM stats AS s
                CROSS JOIN top_rec AS t
            """

            # If camera filter is specified, modify the query
            if cam:
                query = """
                    WITH
                        stats AS (
                            SELECT
                                COUNT(*) AS total_count,
                                AVG(detection_count) AS avg_count,
                                MAX(detection_count) AS highest_count
                            FROM vision_database.detections_log
                            WHERE date_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                            AND cam = %s
                        ),
                        top_rec AS (
                            SELECT
                                cam,
                                date_time AS detection_log,
                                detection_count AS top_count
                            FROM vision_database.detections_log
                            WHERE date_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                            AND cam = %s
                            ORDER BY detection_count DESC
                            LIMIT 1
                        )
                    SELECT
                        s.total_count,
                        s.avg_count,
                        s.highest_count,
                        t.cam AS camera,
                        t.detection_log,
                        t.top_count AS count
                    FROM stats AS s
                    CROSS JOIN top_rec AS t
                """
                cursor.execute(query, (cam, cam))
            else:
                cursor.execute(query)

            current_stats = cursor.fetchone()
            query2 = """ 
               
                  SELECT  
                        SUM(CASE WHEN event_type = 'Exit' THEN 1 ELSE 0 END) AS Total_Exit, 
                        SUM(CASE WHEN event_type='Entry' THEN 1 ELSE 0 END) AS Total_Entry 
                    FROM tracking_log 
                    WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 24 HOUR)

                   """
            cursor.execute(query2)
            current_tracks = cursor.fetchone()

        
            return jsonify({
                'totalCount': current_stats['total_count'],
                'highestCount': current_stats['highest_count'],
                'heightDetectionLog': current_stats['detection_log'],
                'heightCamera': current_stats['camera'],
                'TotalEntry' : current_tracks['Total_Entry'],
                'TotalExit' : current_tracks['Total_Exit']
            })
    except Exception as e:
        print(f"Error fetching stats: {e}")
        return jsonify({
            'totalCount': 0,
            'highestCount': 0,
            'heightDetectionLog': '',
            'heightCamera': '',
            'TotalEntry' : 0,
            'TotalExit' : 0,
            'message': e
        }), 500
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)