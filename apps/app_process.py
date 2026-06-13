  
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



app = Flask(__name__)
model = YOLO('yolo11s.pt')

db_config = {
    'host': '45.63.87.86',      # Replace with your remote server's IP address
    'user': 'dashboard',       # Replace with your MySQL username
    'password': '123@Mahadi',   # Replace with your MySQL password
    'database': 'vision_database',   # Replace with the target database name
    'port': 3306,                  # Default MySQL port is 3306, change if needed
    'cursorclass': DictCursor      # Returns results as dictionaries for easier handling
}



def get_all_cameras_from_db():
    try:
        # Establish DB connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # Query to get all camera records
        cursor.execute("SELECT cam_link, cam_name, cam_source FROM cameras")
        cameras = cursor.fetchall()

        return cameras

    except conn.Error as err:
        print(f"Error: {err}")
        return []

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.open:
            conn.close()


def get_db_connection():
    try:
        connection = pymysql.connect(**db_config)
        return connection
    except pymysql.MySQLError as e:
        print("Error connecting to MySQL database:", e)
        return None
    


def processTest (cam, cam_name, data_queue, source):
    if source=="Test":
       return
    cap=  cv2.VideoCapture(cam)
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
        result = {"cam":cam_name, "detection": detections, "source": source}   
        data_queue.put(result)
    #return  result
    return None



    
def camera_producer(data_queue):

    cams = get_all_cameras_from_db()
    # This loop continuously spawns a pool to process all camera tasks.
    while True:
        start_cycle = time.time()
        # Process data from all 24 cameras using a pool with 4 worker processes.
        with Pool(processes=4) as pool:
            
            source ="test"
            # Prepare arguments for each camera
            args = [(cam['cam_link'],cam['cam_name'], data_queue, cam['cam_source']) for cam in cams]
            pool.starmap(processTest, args)
        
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



def main():

    manager = Manager()
    data_queue = manager.Queue()
    
    # Start the producer (camera polling) and consumer (database logging) as separate processes.
    producer_process = Process(target=camera_producer, args=(data_queue,))
    consumer_process = Process(target=db_consumer, args=(data_queue,))
    
    producer_process.start()
    
    consumer_process.start()
    
    # Optionally, join processes (or run them as daemons, or use a signal handler for graceful shutdown)
    producer_process.join()

    consumer_process.join()



if __name__ == '__main__':
     main()

         
    