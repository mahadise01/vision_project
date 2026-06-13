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

# Module-level global variables
db = None
cursor = None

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
    try:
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
        error_log.error(
            f"SAVE IMAGE FAILED | Camera: {camera_id} | Track: {track_id} | Error: {e}",
            exc_info=True
        )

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
                    print(f"frameID : {frame_number} track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: entry")
                else:
                    self.exit_count += 1
                    print(f"frameID : {frame_number} track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: exit")
                
                # Insert tracking data
                insert_tracking_data(
                    int(frame_number),
                    str(track_id),
                    event,
                    float(cen_x),
                    float(cen_y),
                    str(camera_id)
                )
                
                # Save detection image (optional - uncomment if needed)
                # save_detection_image(frame, box, camera_id, frame_number, track_id, event)
                
                self.seen_tracks.add(track_id)
        except Exception as e:
            error_log.error(
                f"UPDATE COUNTERS FAILED | Camera: {camera_id} | Track: {track_id} | Frame: {frame_number} | Error: {e}",
                exc_info=True
            )

    def cleanup(self, active_ids):
        for tid in list(self.track_history):
            if tid not in active_ids:
                del self.track_history[tid]
                self.seen_tracks.discard(tid)

def init_db():
    """Initialize database connection for the current worker process"""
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
        error_log.critical(
            f"DATABASE CONNECTION FAILED | Cannot connect to MySQL server | Error: {de}",
            exc_info=True
        )
        raise
    except Exception as e:
        error_log.critical(
            f"DATABASE INIT FAILED | Unexpected error | Error: {e}",
            exc_info=True
        )
        raise

def ensure_db_connection():
    """Ensure database connection is alive, reconnect if needed"""
    global db, cursor
    try:
        # Check if connection exists and is alive
        if db is None or not db.is_connected():
            error_log.error("DATABASE RECONNECTING | Connection was lost")
            init_db()
            return
        
        # Ping to verify connection is really alive
        db.ping(reconnect=True, attempts=3, delay=1)
        
    except (mysql.connector.errors.InterfaceError,
            mysql.connector.errors.OperationalError,
            mysql.connector.errors.DatabaseError) as e:
        error_log.error(f"DATABASE CONNECTION CHECK FAILED | Reconnecting | Error: {e}")
        try:
            if db:
                db.close()
        except:
            pass
        init_db()
    except Exception as e:
        error_log.critical(
            f"DATABASE RECONNECT FAILED | Error: {e}",
            exc_info=True
        )
        try:
            if db:
                db.close()
        except:
            pass
        init_db()

def insert_tracking_data(frame_number, object_id, event_type, center_x, center_y, cam_id):
    """Insert tracking data into MySQL with retry logic"""
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            ensure_db_connection()
            
            sql = """INSERT INTO tracking_log 
                     (frame_number, object_id, event_type, center_x, center_y, cam_id) 
                     VALUES (%s, %s, %s, %s, %s, %s)"""
            values = (frame_number, object_id, event_type, center_x, center_y, cam_id)
            
            cursor.execute(sql, values)
            db.commit()
            return  # Success - exit function
            
        except (mysql.connector.errors.InterfaceError,
                mysql.connector.errors.OperationalError,
                mysql.connector.errors.DatabaseError) as e:
            error_log.error(
                f"DATABASE ERROR | Attempt {attempt + 1}/{max_retries} | Frame: {frame_number} | Track: {object_id} | Error: {e}"
            )
            # Force reconnection
            try:
                if db:
                    db.close()
            except:
                pass
            
            if attempt < max_retries - 1:
                time.sleep(1)  # Wait before retry
                try:
                    init_db()
                except:
                    continue
            else:
                error_log.critical(
                    f"DATABASE INSERT FAILED | All retries exhausted | Frame: {frame_number} | Track: {object_id}"
                )
                
        except mysql.connector.errors.ProgrammingError as pe:
            error_log.error(
                f"DATABASE QUERY ERROR | SQL syntax or table issue | Frame: {frame_number} | Track: {object_id} | Error: {pe}",
                exc_info=True
            )
            break  # Don't retry syntax errors
            
        except Exception as e:
            error_log.error(
                f"DATABASE INSERT FAILED | Frame: {frame_number} | Track: {object_id} | Event: {event_type} | Error: {e}",
                exc_info=True
            )
            break

def VideoProcessor(rtsp_url, line_points, camera_id, skip_frames=1):
    """Process video stream and track objects"""
    # Initialize database connection for this worker process
    init_db()
    
    while True:
        cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        if not cap.isOpened():
            print(f"Cannot open stream: {rtsp_url}")
            time.sleep(2)
            continue
        
        counter = LineCounter(line_points)
        
        while True:
            try:
                ret, frame = cap.read()
                if not ret:
                    break
                
                results = model.track(
                    frame,
                    persist=True,
                    classes=[0],
                    verbose=False,
                    save=False,
                    device='cuda',
                    tracker="botsort.yaml",
                    conf=0.5
                )
                
                ids = results[0].boxes.id
                active_ids = set()
                
                if ids is not None:
                    boxes = results[0].boxes.xyxy.cpu().numpy()
                    track_ids = ids.cpu().numpy().astype(int)
                    centroids = [(int((x1+x2)/2), int((y1+y2)/2)) for x1, y1, x2, y2 in boxes]
                    frame_num = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                    
                    for tid, cen, box in zip(track_ids, centroids, boxes):
                        active_ids.add(tid)
                        cen_x, cen_y = cen
                        counter.update_counters(
                            tid, cen, camera_id, frame_num, cen_x, cen_y, frame, box
                        )
                    
                    # Periodic cleanup
                    if time.time() % 10 < 0.05:
                        counter.cleanup(active_ids)
                        
            except Exception as ex:
                error_log.error(
                    f"[{camera_id}] Frame processing error: {ex}",
                    exc_info=True
                )
                time.sleep(0.1)
                continue
        
        cap.release()
        print(f"Camera {camera_id} processing ended. Trying to reconnect after 2 seconds...")
        time.sleep(2)

def remove_images_from_dir():
    """Remove all image files in detection directories"""
    IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp")
    
    dirs = [
        "/home/ubuntu/detections/Camera_A",
        "/home/ubuntu/detections/Camera_B"
    ]
    
    # Uncomment for Windows paths
    # dirs = [
    #     "C:\\Users\\hassan.mahadi\\Downloads\\detections\\Camera_A",
    #     "C:\\Users\\hassan.mahadi\\Downloads\\detections\\Camera_B"
    # ]
    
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
                    error_log.error(f"Failed to remove {fpath}: {e}")
        
        if removed_any:
            print(f"[INFO] Removed images from {dir_path}")
        else:
            print(f"[INFO] No images to remove in {dir_path}")

def camera_producer(streams):
    """Producer function to manage camera processing workers"""
    try:
        with Pool(processes=4) as pool:
            args = [
                (stream["url"], stream["pts"], stream["camera_id"]) 
                for stream in streams
            ]
            pool.starmap(VideoProcessor, args)
    except Exception as e:
        error_log.critical(
            f"PROCESS POOL FAILED | Application may shutdown | Error: {e}",
            exc_info=True
        )
        raise

def image_removal():
    """Background process to periodically remove old detection images"""
    while True:
        time.sleep(30 * 60)  # Run every 30 minutes
        try:
            remove_images_from_dir()
        except Exception as e:
            error_log.error(f"Image removal failed: {e}", exc_info=True)

def main():
    """Main entry point"""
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
        imgRemoval_process.start()
        
        producer_process.join()
        imgRemoval_process.join()
        
    except KeyboardInterrupt:
        error_log.error("APPLICATION STOPPED | User interrupted (Ctrl+C)")
        producer_process.terminate()
        imgRemoval_process.terminate()
    except Exception as e:
        error_log.critical(
            f"APPLICATION CRASHED | Unexpected shutdown | Error: {e}",
            exc_info=True
        )
        raise
    finally:
        error_log.error("APPLICATION SHUTDOWN")

if __name__ == "__main__":
    main()