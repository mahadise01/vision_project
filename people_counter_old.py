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

    def update_counters(self, track_id, centroid, camera_id, frame_number, cen_x, cen_y):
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
                insert_tracking_data(int(frame_number),str(track_id),"entry", float(cen_x), float(cen_y), str(camera_id))
            else:
                self.exit_count += 1
                print(f"frameID : {frame_number}  track_id : {track_id} cen_x: {cen_x} cen_y : {cen_y} camera {camera_id} event: exit")
                insert_tracking_data(int(frame_number),str(track_id),"exit", float(cen_x), float(cen_y), str(camera_id))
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
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        results = model.track(
                frame, persist=True, classes=[0], verbose=False, device=0,
                tracker="botsort.yaml", conf=0.5
            )
        ids = results[0].boxes.id
        active_ids = set()
        if ids is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            track_ids = ids.cpu().numpy().astype(int)
            centroids = [(int((x1+x2)/2), int((y1+y2)/2)) for x1,y1,x2,y2 in boxes]
            frame_num = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
            for tid, cen in zip(track_ids, centroids):
                active_ids.add(tid)
                cen_x, cen_y = cen
                counter.update_counters(tid, cen,camera_id,int(cap.get(cv2.CAP_PROP_POS_FRAMES)),cen_x,cen_y)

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

# Function to insert tracking data into MySQL
def insert_tracking_data(frame_number, object_id, event_type, center_x, center_y, cam_id):
    sql = "INSERT INTO tracking_log (frame_number, object_id, event_type, center_x, center_y, cam_id) VALUES (%s, %s, %s, %s, %s, %s)"
    values = (frame_number, object_id, event_type, center_x, center_y, cam_id)
    cursor.execute(sql, values)
    db.commit()
    
def camera_producer(streams):        
    
    with Pool(processes=4) as pool:
            
            source ="15 min task test"
            source2 = "15 min process temp1"
            # Prepare arguments for each camera
            args = [(stream["url"], stream["pts"], stream["camera_id"]) for stream in streams ]
            pool.starmap(VideoProcessor, args)

        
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
    },   
    
    
]        
     producer_process = Process(target=camera_producer, args=(streams,))
     producer_process.start()
     producer_process.join()
    
     
if __name__ == "__main__":

   main()
