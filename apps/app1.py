from flask import Flask, render_template, Response, request, jsonify
import cv2
from ultralytics import YOLO
import PIL.Image as Image
from threading import Thread
import random
import time
from datetime import datetime
import supervision as sv
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
model = YOLO('yolo11s.pt')

db_config = {
    'host': 'localhost',      # Replace with your remote server's IP address
    'user': 'mahadi',       # Replace with your MySQL username
    'password': '123456',   # Replace with your MySQL password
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
               "rtsp://admin:admin1234@103.232.100.17:80/cam/realmonitor?channel=26&subtype=0"            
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

def start_detections(url: str,cam: str) -> None:
    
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
            print(f"{cam} : inside loop new")
            results = model.predict(source=frame,device=0,save=False,verbose=False,classes=[0])[0]
            detections = sv.Detections.from_ultralytics(results)   
            # Display the original and annotated frames using matplotlib
            print(f"{cam} : inside loop new detections {len(detections)}")
            if(len(detections)>0):
                  print(f"Cam: {cam} Total count : {len(detections)} Accuracy Scores : {detections.confidence[0]:0.2f}  Object Type : {model.model.names[detections.class_id[0]]} Time : {time.ctime()} ")
                  try:
                      with connection.cursor() as cursor:
                            # Use parameterized query to prevent SQL injection
                            query = """
                            INSERT INTO detections_log (class_name, detection_count, date_time, Cam, accuracy_score)
                            VALUES (%s, %s, %s, %s, %s)
                            """
                            cursor.execute(query, (model.model.names[detections.class_id[0]], len(detections), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), cam,float(detections.confidence[0])))
                            connection.commit()
                            print("inserted successfully")
                  except pymysql.MySQLError as e:
                        print("MySQL Error:", e)
                        
            else :
                  print(f"Cam: {cam} Total count : 0  Time : {time.ctime()}")
                  
            # cursor.close()
            time.sleep(0.30)  


Thread(target=start_detections, args=(find_camera(int(0)),"1")).start()
Thread(target=start_detections, args=(find_camera(int(1)),"2")).start()
Thread(target=start_detections, args=(find_camera(int(2)),"3")).start()
Thread(target=start_detections, args=(find_camera(int(3)),"4")).start()
Thread(target=start_detections, args=(find_camera(int(4)),"5")).start()
Thread(target=start_detections, args=(find_camera(int(5)),"6")).start()
Thread(target=start_detections, args=(find_camera(int(6)),"7")).start()
Thread(target=start_detections, args=(find_camera(int(7)),"8")).start()
Thread(target=start_detections, args=(find_camera(int(8)),"9")).start()
Thread(target=start_detections, args=(find_camera(int(9)),"10")).start()
Thread(target=start_detections, args=(find_camera(int(10)),"11")).start()
Thread(target=start_detections, args=(find_camera(int(11)),"12")).start()
Thread(target=start_detections, args=(find_camera(int(12)),"13")).start()
Thread(target=start_detections, args=(find_camera(int(13)),"14")).start()
Thread(target=start_detections, args=(find_camera(int(14)),"15")).start()
Thread(target=start_detections, args=(find_camera(int(15)),"16")).start()
Thread(target=start_detections, args=(find_camera(int(16)),"17")).start()
Thread(target=start_detections, args=(find_camera(int(17)),"18")).start()
Thread(target=start_detections, args=(find_camera(int(18)),"19")).start()
Thread(target=start_detections, args=(find_camera(int(19)),"20")).start()
Thread(target=start_detections, args=(find_camera(int(20)),"21")).start()
Thread(target=start_detections, args=(find_camera(int(21)),"22")).start()
Thread(target=start_detections, args=(find_camera(int(22)),"23")).start()
Thread(target=start_detections, args=(find_camera(int(23)),"24")).start()
Thread(target=start_detections, args=(find_camera(int(24)),"25")).start()
Thread(target=start_detections, args=(find_camera(int(25)),"26")).start()


Thread(target=start_detections, args=(find_camera(int(0)),"1_1")).start()
Thread(target=start_detections, args=(find_camera(int(1)),"2_2")).start()
Thread(target=start_detections, args=(find_camera(int(2)),"3_3")).start()
Thread(target=start_detections, args=(find_camera(int(3)),"4_4")).start()
Thread(target=start_detections, args=(find_camera(int(4)),"5_5")).start()
Thread(target=start_detections, args=(find_camera(int(5)),"6_6")).start()
Thread(target=start_detections, args=(find_camera(int(6)),"7_7")).start()
Thread(target=start_detections, args=(find_camera(int(7)),"8_8")).start()
Thread(target=start_detections, args=(find_camera(int(8)),"9_9")).start()
Thread(target=start_detections, args=(find_camera(int(9)),"10_10")).start()
Thread(target=start_detections, args=(find_camera(int(10)),"11_11")).start()
Thread(target=start_detections, args=(find_camera(int(11)),"12_12")).start()
Thread(target=start_detections, args=(find_camera(int(12)),"13_13")).start()
Thread(target=start_detections, args=(find_camera(int(13)),"14_14")).start()
Thread(target=start_detections, args=(find_camera(int(14)),"15_15")).start()
Thread(target=start_detections, args=(find_camera(int(15)),"16_16")).start()
Thread(target=start_detections, args=(find_camera(int(16)),"17_17")).start()
Thread(target=start_detections, args=(find_camera(int(17)),"18_18")).start()
Thread(target=start_detections, args=(find_camera(int(18)),"19_19")).start()
Thread(target=start_detections, args=(find_camera(int(19)),"20_20")).start()
Thread(target=start_detections, args=(find_camera(int(20)),"21_21")).start()
Thread(target=start_detections, args=(find_camera(int(21)),"22_22")).start()
Thread(target=start_detections, args=(find_camera(int(22)),"23_23")).start()
Thread(target=start_detections, args=(find_camera(int(23)),"24_24")).start()
Thread(target=start_detections, args=(find_camera(int(24)),"25_25")).start()
Thread(target=start_detections, args=(find_camera(int(25)),"26_26")).start()




if __name__ == '__main__':
     app.run(host="0.0.0.0", port="5000") 
     