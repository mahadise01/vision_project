  
from flask import Flask, render_template, Response, request, jsonify
import cv2
from ultralytics import YOLO
import PIL.Image as Image
from threading import Thread, Event
import random
import time
from datetime import datetime
import supervision as sv
import pymysql
from pymysql.cursors import DictCursor
from multiprocessing import Process, Queue, Pool, Manager

import pandas as pd
from datetime import datetime
import psutil
import GPUtil  # New library for GPU stats
import os


app = Flask(__name__)
model = YOLO('yolo11s.pt')

db_config = {
    'host': 'localhost',      # Replace with your remote server's IP address
    'user': 'mahadi',       # Replace with your MySQL username
    'password': '123@Mahadi',   # Replace with your MySQL password
    'database': 'vision_database',   # Replace with the target database name
    'port': 3306,                  # Default MySQL port is 3306, change if needed
    'cursorclass': DictCursor      # Returns results as dictionaries for easier handling
}

def find_camera(id):
    cameras = [
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=1&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=3&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=4&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=5&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=6&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=7&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=8&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=9&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=10&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=11&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=12&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=13&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=14&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=15&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=16&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=17&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=18&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=19&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=20&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=21&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=22&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=23&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=24&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=25&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=26&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0",
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=2&subtype=0"


               ]
    print(f"total : {len(cameras)} current : {id}")
    return cameras[int(id)]



def get_db_connection():
    try:
        connection = pymysql.connect(**db_config)
        return connection
    except pymysql.MySQLError as e:
        print("Error connecting to MySQL database:", e)
        return None
    

    
def gen_frames(camera_id):
     
    cam = find_camera(camera_id)
    cap=  cv2.VideoCapture(cam)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    # cap.set(cv2.CAP_PROP_FPS, 5)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)

    
    
    while True:
        success, frame = cap.read()  # read the camera frame
        if not success:
            break
        else:
            pil_img = Image.fromarray(frame[..., ::-1])  # Convert BGR to RGB
            result = model.predict(source=pil_img,device=0,save=False,verbose=False,classes=[0])
            for r in result:
                im_array = r.plot()
                processed_frame = Image.fromarray(im_array[..., ::-1])   
                       
            ret, buffer = cv2.imencode('.jpg', im_array)    
            # ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')  # concat frame one by one and show result


@app.route('/get_data', methods=['POST'])
def get_data():
    try:
        # DataTables parameters
        draw = request.form.get('draw')
        start = int(request.form.get('start'))
        length = int(request.form.get('length'))
        search_value = request.form.get('search[value]')

        # Database connection
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Base query
        base_query = "SELECT * FROM detections_log"
        count_query = "SELECT COUNT(*) as total FROM detections_log"

        # Search condition
        where_clause = ""
        if search_value:
            where_clause = f" WHERE class_name LIKE '%{search_value}%' OR Cam LIKE '%{search_value}%'"

        # Total records
        cursor.execute(count_query + where_clause)
        total_records = cursor.fetchone()['total']

        # Paginated query
        query = (base_query + where_clause + 
                 f" LIMIT {length} OFFSET {start}")
        cursor.execute(query)
        data = cursor.fetchall()

        # Prepare response
        response = {
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': total_records,
            'data': data
        }

        cursor.close()
        connection.close()

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/video_feed/<string:id>/', methods=["GET"])
def video_feed(id):
   
    """Video streaming route. Put this in the src attribute of an img tag."""
    return Response(gen_frames(id),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/', methods=["GET"])
def index():
    return render_template('/home/cam.html')


@app.route('/index',methods=["GET"])
def index_page():
    return render_template('/home/index.html')

def start_detections(url: str,cam: str, source: str) -> None:
    cap=  cv2.VideoCapture(url)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 5)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    connection = get_db_connection()
    
    while True:
        
        success, frame = cap.read()  # read the camera frame
        if not success:
            break
        else:
            results = model.predict(source=frame,device=0,save=False,verbose=False,classes=[0])[0]
            detections = sv.Detections.from_ultralytics(results)   
            cursor = connection.cursor() 
            # Display the original and annotated frames using matplotlib
            try :
                if(len(detections)>0):
                    print(f"Cam: {cam} Total count : {len(detections)} Accuracy Scores : {detections.confidence[0]:0.2f}  Object Type : {model.model.names[detections.class_id[0]]} Time : {time.ctime()} ")
    
                    query = """
                                INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """
                    cursor.execute(query, (model.model.names[detections.class_id[0]], len(detections), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(detections.confidence[0]), source))
                    connection.commit()
                    print("inserted successfully")

                            
                elif (len(detections)==0) :
                    print(f"Cam: {cam} Total count : 0  Time : {time.ctime()}")
                    query = """
                                INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """
                    cursor.execute(query, ('blank', int(0), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(0), source))
                    connection.commit()
                    print("inserted successfully")
                    
            except pymysql.MySQLError as e:
                print("MySQL Error:", e)    
                connection.rollback()
            finally :
                cursor.close()        
 
            time.sleep(0.30)  

event = Event()

def process2 (cam,data_queue, source):
    cap=  cv2.VideoCapture(find_camera(int(cam+1)))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 5)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    success, frame = cap.read()  # read the camera frame
    if not success:
        print("faield")
    else:
        results = model.predict(source=frame,device='cuda',save=False,verbose=False,classes=[0])[0]
        detections = sv.Detections.from_ultralytics(results)  
        result = {"cam":cam+2, "detection": detections, "source": source}   
        data_queue.put(result)
        log_system_info(cam)
    #return  result
    return None



def processTest (cam,data_queue, source):
    cap=  cv2.VideoCapture(find_camera(int(cam+1)))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 5)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    success, frame = cap.read()  # read the camera frame
    if not success:
        print("faield")
    else:
        results = model.predict(source=frame,device='cuda',save=False,verbose=False,classes=[0])[0]
        detections = sv.Detections.from_ultralytics(results)  
        result = {"cam_test":cam+2, "detection": detections, "source": source}   
        data_queue.put(result)
        log_system_info(cam)
    #return  result
    return None

def camera_producer(data_queue):
    # This loop continuously spawns a pool to process all camera tasks.
    while True:
        start_cycle = time.time()
        # Process data from all 24 cameras using a pool with 4 worker processes.
        with Pool(processes=4) as pool:
            
            source ="15 min task test"
            source2 = "15 min process temp1"
            # Prepare arguments for each camera
            args = [(cam, data_queue,source) for cam in range(2,24)]
            pool.starmap(process2, args)
        
        cycle_duration = time.time() - start_cycle
        print(f"Camera cycle completed in {cycle_duration:.2f} seconds.")
        # Sleep a short time to allow a new cycle (adjust if needed)
        time.sleep(900.00)    
        
def camera_producer2(data_queue):
    # This loop continuously spawns a pool to process all camera tasks.
    while True:
        start_cycle = time.time()
        # Process data from all 24 cameras using a pool with 4 worker processes.
        with Pool(processes=4) as pool:
            
            source ="15 min process temp1"
            # Prepare arguments for each camera
            args = [(cam, data_queue,source) for cam in range(2,66)]
            pool.starmap(process2, args)
        
        cycle_duration = time.time() - start_cycle
        print(f"Camera cycle completed in {cycle_duration:.2f} seconds.")
        # Sleep a short time to allow a new cycle (adjust if needed)
        time.sleep(900.00)           
    
def db_consumer(data_queue):
    while True:
        # Wait 15 minutes (900 seconds)
        time.sleep(900.00)
        logs = []
        # Retrieve all items currently in the queue
        while not data_queue.empty():
            try:
                logs.append(data_queue.get_nowait())
            except Exception as e:
                print("Error getting from queue:", e)
                break
        
        # If there are any logs, write them to the database (or a CSV file here)
        if logs:
            current_time = datetime.now()
            connection = get_db_connection()
            cursor = connection.cursor()
            for detections in logs:
                try :
                    detection = detections['detection']
                    cam = detections['cam']
                    source = detections['source']

                    if(len(detection)>0):
                        print(f"Cam: {cam} Total count : {len(detection)} Accuracy Scores : {detection.confidence[0]:0.2f}  Object Type : {model.model.names[detection.class_id[0]]} Time : {time.ctime()} ")
            
                        query = """
                                        INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                        VALUES (%s, %s, %s, %s, %s, %s)
                                        """
                        cursor.execute(query, (model.model.names[detection.class_id[0]], len(detection), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(detection.confidence[0]), source))
                        
                        print("15 min inserted successfully")

                                    
                    elif (len(detection)==0) :
                        print(f"Cam: {cam} Total count : 0  Time : {time.ctime()}")
                        query = """
                                        INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                        VALUES (%s, %s, %s, %s, %s, %s)
                                        """
                        cursor.execute(query, ('blank', int(0), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam, float(0), source))
                        
                        print("15 min inserted successfully")
                            
                except pymysql.MySQLError as e:
                    print("MySQL Error:", e)    
                    connection.rollback()

  
            connection.commit()
            cursor.close() 

def start_detections_optimize(url: str,cam: str, source: str) -> None:
    cap=  cv2.VideoCapture(url)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 5)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    connection = get_db_connection()
    
    while True:
        event.wait()
        connection = get_db_connection()
        success, frame = cap.read()  # read the camera frame
        if not success:
            break
        else:
            results = model.predict(source=frame,device=0,save=False,verbose=False,classes=[0])[0]
            detections = sv.Detections.from_ultralytics(results)   
            cursor = connection.cursor() 
            # Display the original and annotated frames using matplotlib
            try :
                if(len(detections)>0):
                    print(f"Cam: {cam} Total count : {len(detections)} Accuracy Scores : {detections.confidence[0]:0.2f}  Object Type : {model.model.names[detections.class_id[0]]} Time : {time.ctime()} ")
    
                    query = """
                                INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """
                    cursor.execute(query, (model.model.names[detections.class_id[0]], len(detections), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(detections.confidence[0]), source))
                    connection.commit()
                    print("15 min inserted successfully")

                            
                elif (len(detections)==0) :
                    print(f"Cam: {cam} Total count : 0  Time : {time.ctime()}")
                    query = """
                                INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score, cam_source)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """
                    cursor.execute(query, ('blank', int(0), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(0), source))
                    connection.commit()
                    print("15 min inserted successfully")
                    
            except pymysql.MySQLError as e:
                print("MySQL Error:", e)    
                connection.rollback()
            finally :
                cursor.close()        
 
            #time.sleep(120.00)
            event.clear()

# threads = []
# for i in range(1, 26):
#   cam = Thread(target=start_detections_optimize, args=(find_camera(int(i)),f"{i+1}","15_min_process_test"))
#   threads.append(cam)
#   cam.start()

# while True:
#     # Set the event to allow all threads to execute at the same time
#     event.set()
    
#     # Wait for 15 minutes before the next execution cycle
#     time.sleep(15 * 60)
# Function to fetch GPU status and system info
# File to store logs
LOG_FILE = "gpu_status_logs_new.xlsx"

def get_system_info(cam: str):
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
        "camera" : f"{cam}"
    }

    return {**system_data, **gpu_data}

# Function to append status to Excel file
def log_system_info(cam : str):
    info = get_system_info(cam)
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


def initial_logging():
    for i in range(3):  # Loops 3 times: 0, 1, 2
        log_system_info()
        if i < 2:  # Sleep after the first and second iteration only
            time.sleep(60)


def main():
    initial_logging()
    manager = Manager()
    data_queue = manager.Queue()
    
    # Start the producer (camera polling) and consumer (database logging) as separate processes.
    producer_process = Process(target=camera_producer, args=(data_queue,))
    producer_process2 = Process(target=camera_producer2, args=(data_queue,))
    
    consumer_process = Process(target=db_consumer, args=(data_queue,))
    
    producer_process.start()
    producer_process2.start()
    consumer_process.start()
    
    # Optionally, join processes (or run them as daemons, or use a signal handler for graceful shutdown)
    producer_process.join()
    producer_process2.join()
    consumer_process.join()

    
  
# Thread(target=start_detections_optimize, args=(find_camera(int(2)),"3","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(3)),"4","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(4)),"5","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(5)),"6","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(6)),"7","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(7)),"8","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(8)),"9","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(9)),"10","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(10)),"11","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(11)),"12","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(12)),"13","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(13)),"14","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(14)),"15","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(15)),"16","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(16)),"17","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(17)),"18","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(18)),"19","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(19)),"20","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(20)),"21","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(21)),"22","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(22)),"23","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(23)),"24","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(24)),"25","15_min_process_test")).start()
# Thread(target=start_detections_optimize, args=(find_camera(int(25)),"26","15_min_process_test")).start()

# Thread(target=start_detections, args=(find_camera(int(0)),"1","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(1)),"2","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(2)),"3","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(3)),"4","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(4)),"5","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(5)),"6","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(6)),"7","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(7)),"8","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(8)),"9","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(9)),"10","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(10)),"11","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(11)),"12","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(12)),"13","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(13)),"14","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(14)),"15","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(15)),"16","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(16)),"17","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(17)),"18","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(18)),"19","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(19)),"20","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(20)),"21","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(21)),"22","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(22)),"23","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(23)),"24","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(24)),"25","Test")).start()
# Thread(target=start_detections, args=(find_camera(int(25)),"26","Test")).start()



if __name__ == '__main__':
     main()

         
    