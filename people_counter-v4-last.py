import cv2
from collections import defaultdict, deque
from ultralytics import YOLO
import numpy as np
import time
import os
from multiprocessing import Process, Pool
import mysql.connector
import threading
import logging
from logging.handlers import RotatingFileHandler
import sys

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.makedirs("detections", exist_ok=True)
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
model = YOLO("yolov8m.pt")



def setup_error_logger():
    """Setup a single logger that only captures errors and exceptions"""
    
    os.makedirs("logs", exist_ok=True)
    
    # Simple formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # File handler - only ERROR and above (max 20MB, keep 10 backups)
    file_handler = RotatingFileHandler(
        'logs/errors.log', 
        maxBytes=20*1024*1024,
        backupCount=10
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.ERROR)
    
    # Console handler - only ERROR and above
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.ERROR)
    
    # Create logger
    logger = logging.getLogger('app_errors')
    logger.setLevel(logging.ERROR)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

# Single logger for all errors
error_log = setup_error_logger()

def save_detection_image(frame, box, camera_id, frame_number, track_id, event_type):
    try :
        """Save cropped detection image optimized for size"""
        # Convert box coordinates to integers
        x1, y1, x2, y2 = map(int, box)
        
        # Validate coordinates
        height, width = frame.shape[:2]
        x1 = max(0, min(x1, width-1))
        y1 = max(0, min(y1, height-1))
        x2 = max(0, min(x2, width))
        y2 = max(0, min(y2, height))
        
        if x1 >= x2 or y1 >= y2:
            return
        
        # Crop detection region
        crop_img = frame[y1:y2, x1:x2]
        
        # Skip empty crops
        if crop_img.size == 0:
            return
        
        # Resize to optimized dimensions
        crop_img = cv2.resize(crop_img, (128, 128))
        
        # Create camera-specific directory
        cam_dir = f"detections/{camera_id}"
        os.makedirs(cam_dir, exist_ok=True)
        
        # Generate filename with metadata
        filename = f"{cam_dir}/{camera_id}_{frame_number}_{track_id}_{event_type}_{int(time.time())}.jpg"
        
        # Save as JPEG with optimized quality
        cv2.imwrite(filename, crop_img, [int(cv2.IMWRITE_JPEG_QUALITY), 75])

    except Exception as e:
        error_log.error(f"SAVE IMAGE FAILED | Camera: {camera_id} | Track: {track_id} | Error: {e}", exc_info=True)
    

class LineCounter:
    def __init__(self, line_points, max_history=5):
        self.A = np.array(line_points[0])
        self.B = np.array(line_points[1])
        self.vector_AB = self.B - self.A
        self.normal_vector = np.array([-self.vector_AB[1], self.vector_AB[0]])
        self.entry_count = 0
        self.exit_count = 0
        self.track_history = defaultdict(lambda: deque(maxlen=max_history))
        self.seen_tracks = set()

    def compute_side(self, point):
        return np.cross(self.vector_AB, np.array(point) - self.A)

    def update_counters(self, track_id, centroid, camera_id, frame_number, cen_x, cen_y, frame, box):
        try: 
            history = self.track_history[track_id]
            side = self.compute_side(centroid)
            history.append((centroid, side))
            if len(history) < 2:
                return
            (_, s_prev), (_, s_curr) = history[-2], history[-1]
            if s_prev * s_curr < 0 and track_id not in self.seen_tracks:
                disp = np.array(centroid) - np.array(history[-2][0])
                direction = np.sign(disp.dot(self.normal_vector))
                event = "entry" if direction > 0 else "exit"
                if event == "entry":
                    self.entry_count += 1
                    print(f"frameID : {frame_number}  track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: entry")
                    
                else:
                    self.exit_count += 1
                    print(f"frameID : {frame_number}  track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: exit")
                    #insert_tracking_data(int(frame_number),str(track_id),"exit", float(cen_x), float(cen_y), str(camera_id))

                insert_tracking_data(int(frame_number),str(track_id), event, float(cen_x), float(cen_y), str(camera_id))
                # Save detection image
                # save_detection_image(frame, box, camera_id, frame_number, track_id, event)    
                self.seen_tracks.add(track_id)

        except Exception as e:
            error_log.error(f"UPDATE COUNTERS FAILED | Camera: {camera_id} | Track: {track_id} | Frame: {frame_number} | Error: {e}", exc_info=True)     


    def cleanup(self, active_ids):
        for tid in list(self.track_history):
            if tid not in active_ids:
                del self.track_history[tid]
                self.seen_tracks.discard(tid)

               

def VideoProcessor(rtsp_url, line_points, camera_id, skip_frames=1):
    while True:
        cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            print(f"Cannot open stream: {rtsp_url}")
            time.sleep(2)
            continue

 
        counter = LineCounter(line_points)
        while True:
            try :  
                ret, frame = cap.read()
                if not ret:
                    break

                results = model.track(
                        frame, persist=True, classes=[0], verbose=False, save=False, device='cuda',
                        tracker="botsort.yaml", conf=0.5
                    )
                ids = results[0].boxes.id
                active_ids = set()
                if ids is not None:
                    boxes = results[0].boxes.xyxy.cpu().numpy()
                    track_ids = ids.cpu().numpy().astype(int)
                    centroids = [(int((x1+x2)/2), int((y1+y2)/2)) for x1,y1,x2,y2 in boxes]
                    frame_num = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                    for tid, cen, box in zip(track_ids, centroids, boxes):
                        active_ids.add(tid)
                        cen_x, cen_y = cen
                        counter.update_counters(tid, cen,camera_id,int(cap.get(cv2.CAP_PROP_POS_FRAMES)),cen_x,cen_y, frame, box)

                    # Periodic cleanup
                    if time.time() % 10 < 0.05:
                        counter.cleanup(active_ids)
            except Exception as ex:
                print(f"[{camera_id}] Frame processing error: {ex}")
                # optional: sleep briefly to avoid tight error loop
                time.sleep(0.1)
                continue  # try next frame

        cap.release()
        print(f"Camera {camera_id} processing ended. trying to re connect after 2 seconds jsut wait")
        time.sleep(2)




# Database connection
# db = mysql.connector.connect(
#     host="45.63.87.86",
#     user="vision",
#     password="123@Mahadi",
#     database="vision_database"
# )
#cursor = db.cursor()

def init_db():
    """This runs once in each worker process when it starts."""
    global db, cursor
    try:
        db = mysql.connector.connect(
            host="45.63.87.86",
            user="vision",
            password="123@Mahadi",
            database="vision_database"
        )
        cursor = db.cursor()

    except mysql.connector.errors.DatabaseError as de:
        error_log.critical(f"DATABASE CONNECTION FAILED | Cannot connect to MySQL server | Error: {de}", exc_info=True)
        raise
    except Exception as e:
        error_log.critical(f"DATABASE INIT FAILED | Unexpected error | Error: {e}", exc_info=True)
        raise    

def remove_images_from_dir() -> None:

    # 1) image file extensions to target
    IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp")

    """
    Remove all image files in two pre-defined directories.
    """
    dirs = [
         "/home/ubuntu/detections/Camera_A",
         "/home/ubuntu/detections/Camera_B"
     ]

    # dirs = [
    #    "C:\\Users\hassan.mahadi\\Downloads\\detections\\Camera_A",
    #    "C:\\Users\hassan.mahadi\\Downloads\\detections\\Camera_B" ]

    for dir_path in dirs:
        if not os.path.isdir(dir_path):
            print(f"[WARN] Directory does not exist: {dir_path}")
            continue

        removed_any = False
        for fname in os.listdir(dir_path):
            if fname.lower().endswith(IMAGE_EXTENSIONS):
                fpath = os.path.join(dir_path, fname)
                try:
                    os.remove(fpath)
                    removed_any = True
                except Exception as e:
                    print(f"[ERROR] Failed to remove {fpath}: {e}")

        if removed_any:
            print(f"[INFO] Removed images from {dir_path}")
        else:
            print(f"[INFO] No images to remove in {dir_path}")  

# Function to insert tracking data into MySQL
def insert_tracking_data(frame_number, object_id, event_type, center_x, center_y, cam_id):
    try :
        sql = "INSERT INTO tracking_log (frame_number, object_id, event_type, center_x, center_y, cam_id) VALUES (%s, %s, %s, %s, %s, %s)"
        values = (frame_number, object_id, event_type, center_x, center_y, cam_id)
        cursor.execute(sql, values)
        db.commit()
        
    except mysql.connector.errors.InterfaceError as ie:
        error_log.critical(f"DATABASE CONNECTION LOST | Cannot insert data | Frame: {frame_number} | Track: {object_id} | Error: {ie}", exc_info=True)
    except mysql.connector.errors.OperationalError as oe:
        error_log.critical(f"DATABASE OPERATIONAL ERROR | Server may be down | Frame: {frame_number} | Track: {object_id} | Error: {oe}", exc_info=True)
    except mysql.connector.errors.ProgrammingError as pe:
        error_log.error(f"DATABASE QUERY ERROR | SQL syntax or table issue | Frame: {frame_number} | Track: {object_id} | Error: {pe}", exc_info=True)
    except Exception as e:
        error_log.error(f"DATABASE INSERT FAILED | Frame: {frame_number} | Track: {object_id} | Event: {event_type} | Error: {e}", exc_info=True)    
    
def camera_producer(streams):        
    try: 
        with Pool(processes=4, initializer=init_db) as pool:
                
            args = [(stream["url"], stream["pts"], stream["camera_id"]) for stream in streams ]
            pool.starmap(VideoProcessor, args)
    except Exception as e:
        error_log.critical(f"PROCESS POOL FAILED | Application may shutdown | Error: {e}", exc_info=True)
        raise        

def image_removal():  
    while True:   
        time.sleep(30*60)   
        with Pool(processes=4) as pool:
            pool.apply(remove_images_from_dir)  
        
def main():
     streams = [
    {
        "url": "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=27&subtype=0",
        "pts": [(174, 723), (517, 431)],
        "camera_id": "Gusto"
    }  
       
]        
     try:
        producer_process = Process(target=camera_producer, args=(streams,))
        imgRemoval_process = Process(target=image_removal)
        producer_process.start()
        #imgRemoval_process.start()


        producer_process.join()
        #imgRemoval_process.join()

     except KeyboardInterrupt:
         error_log.error("APPLICATION STOPPED | User interrupted (Ctrl+C)")
     except Exception as e:
         error_log.critical(f"APPLICATION CRASHED | Unexpected shutdown | Error: {e}", exc_info=True)
         raise
     finally:
         error_log.error("APPLICATION SHUTDOWN")    
    
     
if __name__ == "__main__":

   main()
