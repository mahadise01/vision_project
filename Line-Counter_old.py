import cv2
from collections import defaultdict, deque
from ultralytics import YOLO
import numpy as np
import time
import os
from multiprocessing import Process, Pool
import mysql.connector
import threading

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
# Create detection directory if not exists
os.makedirs("detections", exist_ok=True)

def save_detection_image(frame, box, camera_id, frame_number, track_id, event_type):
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
                insert_tracking_data(int(frame_number), str(track_id), "entry", float(cen_x), float(cen_y), str(camera_id))
            else:
                self.exit_count += 1
                print(f"frameID : {frame_number}  track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: exit")
                insert_tracking_data(int(frame_number), str(track_id), "exit", float(cen_x), float(cen_y), str(camera_id))
            
            # Save detection image
            save_detection_image(frame, box, camera_id, frame_number, track_id, event)
            self.seen_tracks.add(track_id)

    def cleanup(self, active_ids):
        for tid in list(self.track_history):
            if tid not in active_ids:
                del self.track_history[tid]
                self.seen_tracks.discard(tid)

def VideoProcessor(rtsp_url, line_points, camera_id, skip_frames=1):
    cap = cv2.VideoCapture(rtsp_url)
    if not cap.isOpened():
        print(f"Cannot open stream: {rtsp_url}")
        return
    
    model = YOLO("yolov8n.pt")
    counter = LineCounter(line_points)
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        if frame_count % skip_frames != 0:
            continue
            
        results = model.track(
            frame, persist=True, classes=[0], verbose=False, device='cpu',
            tracker="ocsort.yaml", conf=0.5
        )
        
        if results[0].boxes.id is None:
            continue
            
        ids = results[0].boxes.id
        boxes = results[0].boxes.xyxy.cpu().numpy()
        track_ids = ids.cpu().numpy().astype(int)
        centroids = [(int((x1+x2)/2), int((y1+y2)/2)) for x1, y1, x2, y2 in boxes]
        frame_num = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
        
        active_ids = set()
        for tid, cen, box in zip(track_ids, centroids, boxes):
            active_ids.add(tid)
            cen_x, cen_y = cen
            counter.update_counters(tid, cen, camera_id, frame_num, cen_x, cen_y, frame, box)
        
        # Periodic cleanup
        if time.time() % 10 < 0.05:
            counter.cleanup(active_ids)

    cap.release()
    print(f"Camera {camera_id} processing ended.")

# Database connection
db = mysql.connector.connect(
    host="45.63.87.86",
    user="vision",
    password="123@Mahadi",
    database="vision_database"
)
cursor = db.cursor()

def insert_tracking_data(frame_number, object_id, event_type, center_x, center_y, cam_id):
    sql = "INSERT INTO tracking_log (frame_number, object_id, event_type, center_x, center_y, cam_id) VALUES (%s, %s, %s, %s, %s, %s)"
    values = (frame_number, object_id, event_type, center_x, center_y, cam_id)
    cursor.execute(sql, values)
    db.commit()

def remove_images_from_dir() -> None:

    # 1) image file extensions to target
    IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp")

    """
    Remove all image files in two pre-defined directories.
    """
    dirs = [
        "/home/ubuntu/images_dir1",
        "/home/ubuntu/images_dir2"
    ]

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

    
def camera_producer(streams):        
    with Pool(processes=4) as pool:
        # Prepare arguments for each camera
        args = [(stream["url"], stream["pts"], stream["camera_id"]) for stream in streams]
        pool.starmap(VideoProcessor, args)

def image_removal():  
    while True:   
        time.sleep(2*60)   
        with Pool(processes=4) as pool:
            pool.apply(remove_images_from_dir)     
               
        
def main():
    streams = [
        {
            "url": "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=27&subtype=0",
            "pts": [(174, 723), (517, 431)],
            "camera_id": "Camera_A"
        },
        {
            "url": "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=18&subtype=0",
            "pts": [(198, 477), (607, 678)],
            "camera_id": "Camera_B"
        }  
    ]        
    
    producer_process = Process(target=camera_producer, args=(streams,))
    imgRemoval_process = Process(target=image_removal)
    producer_process.start()
    #imgRemoval_process.start()
    producer_process.join()
    #imgRemoval_process.Joint()
    
if __name__ == "__main__":
    main()