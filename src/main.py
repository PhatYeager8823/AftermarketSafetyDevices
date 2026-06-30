import cv2
import mediapipe as mp
import math
import time
import numpy as np
from ultralytics import YOLO
from collections import deque
import winsound
import logging
import sys
import os
from threading import Thread, Lock
import asyncio
import gc
import base64

from fastapi import FastAPI, WebSocket, Request, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field

# ===== IMPORT CONFIG & DB =====
import sys
import os

# Add parent directory of this file to sys.path to resolve imports when moved to a subdirectory
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from config import *
    import database
except ImportError as e:
    print(f"❌ Lỗi: Không tìm thấy module {e}")
    sys.exit(1)

# ===== SETUP LOGGING =====
from logging.handlers import RotatingFileHandler

if ENABLE_LOGGING:
    # Tự động cắt file log khi đạt 5MB, giữ tối đa 3 file cũ
    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=3)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            file_handler,
            logging.StreamHandler()
        ]
    )
else:
    logging.basicConfig(level=logging.WARNING)

logger = logging.getLogger(__name__)

# --- 1. CÁC HÀM TOÁN HỌC ---
def euclidean_distance(p1, p2, frame_width, frame_height):
    x1, y1 = int(p1.x * frame_width), int(p1.y * frame_height)
    x2, y2 = int(p2.x * frame_width), int(p2.y * frame_height)
    return math.sqrt((x1 - x2)**2 + (y1 - y2)**2)

def calculate_ear(landmarks, eye_indices, w, h):
    p1 = landmarks[eye_indices[0]]
    p2, p3 = landmarks[eye_indices[1]], landmarks[eye_indices[2]]
    p4 = landmarks[eye_indices[3]]
    p5, p6 = landmarks[eye_indices[4]], landmarks[eye_indices[5]]
    A = euclidean_distance(p2, p6, w, h)
    B = euclidean_distance(p3, p5, w, h)
    C = euclidean_distance(p1, p4, w, h)
    if C == 0: return 0.0
    return (A + B) / (2.0 * C)


# ===================================================================
# --- CLASS COMPONENT REFACTORING ---
# ===================================================================

class DrowsinessDetector:
    def __init__(self):
        self.reset_buffers()

    def reset_buffers(self):
        self.ear_buffer = deque(maxlen=EAR_BUFFER_SIZE)
        self.pitch_buffer = deque(maxlen=PITCH_BUFFER_SIZE)
        self.yaw_buffer = deque(maxlen=YAW_BUFFER_SIZE)
        self.yawn_history = deque()
        self.eye_history = deque()
        self.current_closed_frames = 0
        self.last_yawn_time = 0
        self.yawn_start_time = None
        self.eye_start = None
        self.pitch_start_time = None
        self.yaw_start_time = None

    def update_eye_state(self, ear, current_time, is_closed):
        self.ear_buffer.append(ear)
        smooth_ear = np.mean(self.ear_buffer) if self.ear_buffer else 0.0
        
        self.eye_history.append((current_time, is_closed))
        self.current_closed_frames += is_closed
        
        # PERCLOS window cleanup
        while self.eye_history and self.eye_history[0][0] < current_time - PERCLOS_TIME_WINDOW:
            _, oldest_state = self.eye_history.popleft()
            self.current_closed_frames -= oldest_state
            
        perclos = 0.0
        if len(self.eye_history) > 30:
            perclos = (self.current_closed_frames / len(self.eye_history)) * 100
            
        if is_closed:
            if self.eye_start is None:
                self.eye_start = current_time
            eye_closed_duration = current_time - self.eye_start
        else:
            self.eye_start = None
            eye_closed_duration = 0.0
            
        return smooth_ear, perclos, eye_closed_duration

    def update_head_pose(self, pitch_angle, yaw_angle, current_time):
        self.pitch_buffer.append(pitch_angle)
        self.yaw_buffer.append(yaw_angle)
        smooth_pitch = np.mean(self.pitch_buffer) if self.pitch_buffer else 0.0
        smooth_yaw = np.mean(self.yaw_buffer) if self.yaw_buffer else 0.0
        
        if smooth_pitch > PITCH_ANGLE_THRESHOLD:
            if self.pitch_start_time is None:
                self.pitch_start_time = current_time
            pitch_duration = current_time - self.pitch_start_time
        else:
            self.pitch_start_time = None
            pitch_duration = 0.0
            
        if abs(smooth_yaw) > YAW_ANGLE_THRESHOLD:
            if self.yaw_start_time is None:
                self.yaw_start_time = current_time
            yaw_duration = current_time - self.yaw_start_time
        else:
            self.yaw_start_time = None
            yaw_duration = 0.0
            
        return smooth_pitch, smooth_yaw, pitch_duration, yaw_duration

    def update_yawn_state(self, is_yawning_current_frame, current_time):
        if is_yawning_current_frame:
            if self.yawn_start_time is None:
                self.yawn_start_time = current_time
            if current_time - self.yawn_start_time > MIN_YAWN_DURATION:
                if current_time - self.last_yawn_time > MIN_YAWN_GAP:
                    self.yawn_history.append(current_time)
                    self.last_yawn_time = current_time
        else:
            self.yawn_start_time = None
            
        while self.yawn_history and self.yawn_history[0] < current_time - YAWN_TIME_WINDOW:
            self.yawn_history.popleft()
            
        return len(self.yawn_history)


class StateManager:
    def __init__(self):
        self.current_state = "Binh thuong"
        self.state_start_time = time.time()
        
    def determine_new_state(self, fatigue_score, perclos, yawn_count, pitch_duration, yaw_duration, eye_closed_duration, is_yawning, current_time):
        state_age = current_time - self.state_start_time
        
        # Check database/in-memory lock state
        with fleet_state_lock:
            tx01_state = current_fleet_states.get("TX01", {}).get("state", "Binh thuong")
            sos_timestamp = current_fleet_states.get("TX01", {}).get("sos_timestamp")
            
        if tx01_state == "SOS":
            if sos_timestamp and (current_time - sos_timestamp > SOS_TIMEOUT_SECONDS):
                with fleet_state_lock:
                    if "TX01" in current_fleet_states:
                        current_fleet_states["TX01"]["state"] = "Binh thuong"
                        current_fleet_states["TX01"]["score"] = 0
                        current_fleet_states["TX01"].pop("sos_type", None)
                        current_fleet_states["TX01"].pop("sos_timestamp", None)
                logger.info("⏰ TÍN HIỆU SOS CỦA TX01 ĐÃ TỰ ĐỘNG HẾT HẠN (TIMEOUT 30 PHÚT)")
                self.current_state = "Binh thuong"
                return "Binh thuong", 0
            else:
                self.current_state = "SOS"
                return "SOS", 100
                
        if state_age < STATE_HOLD_TIME:
            return self.current_state, fatigue_score
            
        # Triggers
        current_eye_fatal_thresh = EYE_CLOSED_FATAL_THRESH
        if is_yawning:
            current_eye_fatal_thresh += 1.5
            
        is_critical = (eye_closed_duration > current_eye_fatal_thresh) or \
                      (perclos > PERCLOS_CRITICAL_THRESHOLD) or \
                      (pitch_duration > PITCH_CRITICAL_THRESHOLD and perclos > PERCLOS_CRITICAL_COMBINED) or \
                      (perclos > PERCLOS_YAWN_CRITICAL and yawn_count >= 2) or \
                      (yaw_duration > YAW_TIME_THRESHOLD and eye_closed_duration > EYE_CLOSED_YAW_COMBINED)
                      
        is_distracted = (yaw_duration > YAW_TIME_THRESHOLD)
        
        is_drowsy = (fatigue_score > FATIGUE_SCORE_DROWSY_THRESH) or \
                    (perclos > PERCLOS_THRESHOLD) or \
                    (pitch_duration > PITCH_DROWSY_THRESHOLD and perclos > PERCLOS_DROWSY_COMBINED) or \
                    (yawn_count >= YAWN_WARNING_THRESHOLD and perclos > PERCLOS_DROWSY_COMBINED)
                    
        # Recoveries
        can_recover_critical = (eye_closed_duration == 0) and (perclos < 20.0) and (pitch_duration == 0)
        can_recover_distracted = (yaw_duration == 0)
        can_recover_drowsy = (fatigue_score < 40) and (perclos < 15.0) and (pitch_duration == 0)
        
        # State Priority
        new_state = self.current_state
        if is_critical:
            new_state = "Nguy hiem"
        elif is_distracted:
            new_state = "Mat tap trung"
        elif is_drowsy:
            new_state = "Buon ngu"
        else:
            if self.current_state == "Nguy hiem" and not can_recover_critical:
                new_state = "Nguy hiem"
            elif self.current_state == "Mat tap trung" and not can_recover_distracted:
                new_state = "Mat tap trung"
            elif self.current_state == "Buon ngu" and not can_recover_drowsy:
                new_state = "Buon ngu"
            else:
                new_state = "Binh thuong"
                
        if new_state != self.current_state:
            self.current_state = new_state
            self.state_start_time = current_time
            
        return new_state, fatigue_score


class Visualizer:
    @staticmethod
    def draw_hud(frame, ear, pitch, yaw, perclos, yawn_count, fps, current_state):
        try:
            cv2.putText(frame, f"EAR: {ear:.2f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"Pitch: {pitch:.1f}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"Yaw: {yaw:.1f}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"PERCLOS: {perclos:.1f}%", (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"FPS AI: {fps:.1f}", (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.putText(frame, f"Yawns: {yawn_count}", (10, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            cv2.putText(frame, f"DRIVER: TX01 | {current_state}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0) if current_state == "Binh thuong" else (0, 0, 255), 2)
        except Exception as e:
            logger.error(f"❌ Error rendering HUD: {e}")

    @staticmethod
    def draw_yolo_boxes(frame, parsed_boxes, show_boxes):
        is_yawning = False
        for box in parsed_boxes:
            x1, y1, x2, y2, cls, conf, label_name = box
            box_color = (0, 0, 255) if cls == 1 else (0, 255, 0)
            if show_boxes:
                cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
                cv2.putText(frame, f"{label_name} {conf:.2f}", (x1, max(15, y1 - 10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, box_color, 2)
            if cls == 1:
                is_yawning = True
        return is_yawning


# --- 2. KHỞI TẠO MÔ HÌNH VÀ THIẾT BỊ (Toàn cục) ---
logger.info("Đang tải mô hình YOLO...")
try:
    if not os.path.exists(MODEL_YAWN_PATH):
        raise FileNotFoundError(f"Model file not found: {MODEL_YAWN_PATH}")
    
    import torch
    DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
    logger.info(f"🖥️ Thiết bị sử dụng cho YOLO: {DEVICE.upper()} {'(' + torch.cuda.get_device_name(0) + ')' if DEVICE == 'cuda' else ''}")
    
    model = YOLO(MODEL_YAWN_PATH)
    try:
        model.to(DEVICE)
    except Exception as gpu_err:
        if DEVICE == 'cuda':
            logger.warning(f"⚠️ Lỗi khi tải mô hình lên GPU (VRAM có thể đầy): {gpu_err}. Tự động chuyển sang sử dụng CPU...")
            DEVICE = 'cpu'
            model.to(DEVICE)
        else:
            raise gpu_err
except Exception as e:
    logger.error(f"❌ Lỗi tải model YOLO: {str(e)}")
    sys.exit(1)

try:
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=MAX_NUM_FACES,
        refine_landmarks=True,
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE
    )
except Exception as e:
    logger.error(f"❌ Lỗi khởi tạo MediaPipe: {str(e)}")
    sys.exit(1)



# Biến luồng Camera đa luồng (I/O Bound)
class WebcamVideoStream:
    def __init__(self, src=0, width=640, height=480):
        self.src = src
        self.width = width
        self.height = height
        self.stream = None
        self.grabbed = False
        self.frame = None
        self.stopped = False
        self.lock = Lock()
        self.consecutive_failures = 0
        self.last_reconnect_attempt = 0
        self.last_frame_time = time.time()
        
        # Thử kết nối camera lần đầu nếu hệ thống đã được mở khóa
        global is_system_unlocked
        if is_system_unlocked:
            self._open_stream()

    def _open_stream(self):
        self.last_frame_time = time.time()
        try:
            if isinstance(self.src, int):
                # Thử mở với độ phân giải tùy chỉnh trước
                self.stream = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
                self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                
                if self.stream.isOpened():
                    grabbed, frame = self.stream.read()
                    if grabbed and frame is not None:
                        cv2.flip(frame, 1, frame)
                        with self.lock:
                            self.grabbed = True
                            self.frame = frame
                        self.consecutive_failures = 0
                        logger.info(f"🎥 Khởi tạo thành công Camera index {self.src} với độ phân giải tùy chỉnh ({self.width}x{self.height}).")
                        return True
                    else:
                        # Nếu lỗi không đọc được khung hình, giải phóng để thử cấu hình mặc định
                        self.stream.release()
                        time.sleep(0.4) # Cho phép driver camera trên Windows giải phóng hoàn toàn
                
                # Cấu hình dự phòng: Mở ở độ phân giải mặc định của thiết bị (sử dụng CAP_DSHOW)
                logger.info(f"🔄 Thử dự phòng: Mở camera index {self.src} ở độ phân giải mặc định...")
                self.stream = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
                if self.stream.isOpened():
                    grabbed, frame = self.stream.read()
                    if grabbed and frame is not None:
                        cv2.flip(frame, 1, frame)
                        with self.lock:
                            self.grabbed = True
                            self.frame = frame
                        self.consecutive_failures = 0
                        logger.info(f"🎥 Khởi tạo thành công Camera index {self.src} ở độ phân giải mặc định.")
                        return True
                    else:
                        self.stream.release()
                        time.sleep(0.4) # Cho phép driver camera giải phóng hoàn toàn
                
                # Dự phòng cuối: Thử backend mặc định của OpenCV (không có CAP_DSHOW)
                logger.info(f"🔄 Thử dự phòng cuối: Mở camera index {self.src} bằng backend mặc định...")
                self.stream = cv2.VideoCapture(self.src)
                if self.stream.isOpened():
                    grabbed, frame = self.stream.read()
                    if grabbed and frame is not None:
                        cv2.flip(frame, 1, frame)
                        with self.lock:
                            self.grabbed = True
                            self.frame = frame
                        self.consecutive_failures = 0
                        logger.info(f"🎥 Khởi tạo thành công Camera index {self.src} bằng backend mặc định.")
                        return True
            else:
                self.stream = cv2.VideoCapture(self.src)
                if self.stream.isOpened():
                    grabbed, frame = self.stream.read()
                    if grabbed and frame is not None:
                        cv2.flip(frame, 1, frame)
                        with self.lock:
                            self.grabbed = True
                            self.frame = frame
                        self.consecutive_failures = 0
                        logger.info(f"🎥 Khởi tạo thành công Camera index {self.src} (Stream/File).")
                        return True
            
            logger.warning(f"⚠️ Mở được camera index {self.src} nhưng tất cả các phương thức đọc khung hình ban đầu đều thất bại.")
        except Exception as e:
            logger.error(f"❌ Lỗi khi kết nối camera index {self.src}: {e}")
        
        with self.lock:
            self.grabbed = False
            self.frame = None
        return False

    def change_source(self, new_src):
        logger.info(f"🔄 Đang thay đổi nguồn camera của thread sang index {new_src}...")
        with self.lock:
            self.src = new_src
            self.grabbed = False
            self.frame = None
            self.consecutive_failures = 0
            self.last_frame_time = time.time()
            if self.stream is not None:
                try:
                    self.stream.release()
                except:
                    pass
                self.stream = None
            # Thiết lập để trigger reconnect tức thì trong luồng update
            self.last_reconnect_attempt = time.time() - 3.0

    def _watchdog(self):
        while not self.stopped:
            time.sleep(2.0)
            if isinstance(self.src, int) and self.stream is not None and self.stream.isOpened():
                now = time.time()
                if now - self.last_frame_time > 5.0:
                    logger.warning(f"⚠️ Watchdog phát hiện camera index {self.src} bị đơ (>5s). Đang tiến hành reset lại nguồn camera...")
                    with self.lock:
                        self.grabbed = False
                        self.frame = None
                    try:
                        self.stream.release()
                    except Exception as ex:
                        logger.error(f"❌ Lỗi giải phóng camera trong Watchdog: {ex}")
                    self.stream = None
                    self.last_reconnect_attempt = time.time()
                    self.last_frame_time = time.time()  # Reset bộ đếm tránh lặp liên tục trước khi kết nối lại

    def start(self):
        t = Thread(target=self.update, args=(), daemon=True)
        t.start()
        w = Thread(target=self._watchdog, args=(), daemon=True)
        w.start()
        return self

    def update(self):
        while not self.stopped:
            try:
                # Tự động giải phóng camera nếu hệ thống đang bị khóa hoặc đang đăng ký tài xế mới
                global is_system_unlocked, camera_released_for_registration
                if not is_system_unlocked or camera_released_for_registration:
                    if self.stream is not None:
                        logger.info("🔒 Tạm thời giải phóng camera (Chờ Face ID / Đăng ký tài xế)...")
                        with self.lock:
                            self.grabbed = False
                            self.frame = None
                        try:
                            self.stream.release()
                        except:
                            pass
                        self.stream = None
                    time.sleep(0.5)
                    continue

                # Nếu camera chưa mở hoặc mất kết nối
                if self.stream is None or not self.stream.isOpened():
                    now = time.time()
                    if now - self.last_reconnect_attempt > 2.0:  # Thử kết nối lại mỗi 2 giây
                        self.last_reconnect_attempt = now
                        logger.info(f"🔄 Đang thử kết nối lại camera index {self.src}...")
                        self._open_stream()
                    time.sleep(0.1)
                    continue

                grabbed, frame = self.stream.read()
                if grabbed and frame is not None:
                    cv2.flip(frame, 1, frame)  # Lật đối xứng in-place
                    with self.lock:
                        self.grabbed = grabbed
                        self.frame = frame
                    self.consecutive_failures = 0
                    self.last_frame_time = time.time()
                else:
                    self.consecutive_failures += 1
                    # Nếu lỗi liên tục quá 15 khung hình (~0.25 giây ở 60 FPS)
                    if self.consecutive_failures > 15:
                        logger.warning(f"⚠️ Lỗi đọc khung hình liên tục ({self.consecutive_failures}). Đang reset camera...")
                        with self.lock:
                            self.grabbed = False
                            self.frame = None
                        try:
                            self.stream.release()
                        except:
                            pass
                        self.stream = None
                        self.last_reconnect_attempt = time.time()
                    time.sleep(0.02)
            except Exception as e:
                logger.error(f"⚠️ Lỗi trong luồng phụ đọc camera: {e}")
                self.consecutive_failures += 1
                time.sleep(0.1)
            time.sleep(0.01)  # Khóa tốc độ đọc camera ~100 FPS để đảm bảo lấy frame mới nhất
        
        # Giải phóng camera khi dừng luồng
        try:
            if self.stream is not None:
                self.stream.release()
                logger.info("🎥 Đã giải phóng camera khi dừng luồng phụ.")
        except Exception as e:
            logger.error(f"❌ Lỗi giải phóng camera khi dừng: {e}")

    def read(self):
        with self.lock:
            if self.frame is not None:
                return self.grabbed, self.frame.copy()
            return False, None

    def stop(self):
        self.stopped = True
        try:
            if self.stream is not None:
                self.stream.release()
                logger.info("🎥 Đã giải phóng camera trực tiếp từ stop().")
        except Exception as e:
            logger.error(f"❌ Lỗi giải phóng camera từ stop(): {e}")

    def get(self, propId):
        if self.stream is not None:
            return self.stream.get(propId)
        return 0.0

    def isOpened(self):
        if self.stream is not None:
            return self.stream.isOpened()
        return False

# --- GLOBAL SHARED DATA & LOCKS (Chia sẻ tài nguyên giữa các Thread) ---
shared_frame_lock = Lock()
fleet_state_lock = Lock()  # Khóa bảo vệ ghi/đọc current_fleet_states an toàn đa luồng
shared_jpeg_bytes = None  # Bộ đệm chứa ảnh JPEG đã mã hóa sẵn để streaming siêu nhẹ
main_event_loop = None  # Quản lý vòng lặp chính của FastAPI cho Database task
cap = None  # Thiết bị camera WebcamVideoStream toàn cục

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast_status(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

current_fleet_states = {}

detection_paused = True
import config
is_system_unlocked = config.BYPASS_AUTH  # Trạng thái khóa chống trộm (mặc định lấy theo cấu hình bypass)
failed_pin_attempts = 0     # Đếm số lần nhập sai PIN
audio_alerts_active = True
last_sos_cancel_time = 0
background_tasks = set()
camera_released_for_registration = False  # Giải phóng camera cho việc đăng ký tài xế mới

async def log_and_broadcast_alert(driver_id: str, alert_type: str, fatigue_score: int, image_bytes: bytes = None):
    """Lưu cảnh báo vào DB và phát sự kiện qua WebSocket ngay khi lưu xong."""
    try:
        alert_data = await database.log_critical_alert(driver_id, alert_type, fatigue_score, image_bytes)
        if alert_data:
            payload = {
                "event": "new_alert",
                "alert": alert_data
            }
            await manager.broadcast_status(payload)
            logger.info(f"📡 [WS Alert] Đẩy sự kiện alert mới cho {driver_id} qua WebSocket thành công.")
    except Exception as e:
        logger.error(f"❌ Lỗi trong log_and_broadcast_alert: {e}")



# ===================================================================
# --- PRODUCER WORKER: LUỒNG XỬ LÝ AI CHẠY NGẦM ĐỘC LẬP (CPU/GPU) ---
# ===================================================================
def ai_processing_worker():
    global cap, shared_jpeg_bytes, detection_paused, current_fleet_states, main_event_loop, EAR_THRESHOLD, EYE_CLOSED_FATAL_THRESH, PITCH_ANGLE_THRESHOLD, SHOW_AI_BOXES
    
    RIGHT_EYE = RIGHT_EYE_INDICES
    LEFT_EYE = LEFT_EYE_INDICES
    
    last_db_log_time = 0
    YAW_TIME_THRESH = YAW_TIME_THRESHOLD
    
    detector = DrowsinessDetector()
    state_manager = StateManager()
    
    frame_count = 0
    parsed_boxes = []
    prev_time = 0
    fps_buffer = deque(maxlen=30)
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]

    while cap is not None and not cap.stopped:
        # [CHẾ ĐỘ TIẾT KIỆM CPU/GPU: Khi không có ai giám sát qua WebSocket]
        global is_system_unlocked
        if is_system_unlocked and len(manager.active_connections) == 0:
            time.sleep(0.2)
            continue
        
        # [CHỐT CHẶN AN NINH]
        if not is_system_unlocked:
            locked_frame = np.zeros((FRAME_DISPLAY_HEIGHT, FRAME_DISPLAY_WIDTH, 3), dtype=np.uint8)
            cv2.putText(locked_frame, "SYSTEM LOCKED - WAITING FOR FACE ID", (50, FRAME_DISPLAY_HEIGHT//2),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            ret_lock, buffer_lock = cv2.imencode('.jpg', locked_frame, encode_param)
            if ret_lock:
                with shared_frame_lock:
                    shared_jpeg_bytes = buffer_lock.tobytes()
            with fleet_state_lock:
                if "TX01" in current_fleet_states:
                    current_fleet_states["TX01"]["status"] = "Offline"
            time.sleep(0.1)
            continue

        try:
            ret, frame = cap.read()
            if not ret or frame is None:
                fatigue_score = 0
                with fleet_state_lock:
                    if "TX01" in current_fleet_states:
                        tx01_state = current_fleet_states["TX01"].get("state")
                        if tx01_state == "SOS":
                            state_manager.current_state = "SOS"
                            fatigue_score = 100
                            current_fleet_states["TX01"]["state"] = "SOS"
                            current_fleet_states["TX01"]["score"] = 100
                            current_fleet_states["TX01"]["status"] = "Offline"
                        else:
                            state_manager.current_state = "Offline"
                            current_fleet_states["TX01"]["state"] = "Offline"
                            current_fleet_states["TX01"]["score"] = 0
                            current_fleet_states["TX01"]["status"] = "Offline"
                detector.reset_buffers()
                parsed_boxes = []
                
                offline_frame = np.zeros((FRAME_DISPLAY_HEIGHT, FRAME_DISPLAY_WIDTH, 3), dtype=np.uint8)
                for y in range(0, FRAME_DISPLAY_HEIGHT, 40):
                    cv2.line(offline_frame, (0, y), (FRAME_DISPLAY_WIDTH, y), (15, 15, 20), 1)
                for x in range(0, FRAME_DISPLAY_WIDTH, 40):
                    cv2.line(offline_frame, (x, 0), (x, FRAME_DISPLAY_HEIGHT), (15, 15, 20), 1)
                
                pulse = int(127 + 127 * math.sin(time.time() * 5))
                cv2.rectangle(offline_frame, (10, 10), (FRAME_DISPLAY_WIDTH - 10, FRAME_DISPLAY_HEIGHT - 10), (0, 0, pulse), 2)
                
                global camera_released_for_registration
                if camera_released_for_registration:
                    cv2.putText(offline_frame, "CAMERA IN USE FOR FACE ID REGISTRATION", (FRAME_DISPLAY_WIDTH // 2 - 300, FRAME_DISPLAY_HEIGHT // 2 - 20), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    cv2.putText(offline_frame, "Please complete registration in Admin panel...", (FRAME_DISPLAY_WIDTH // 2 - 200, FRAME_DISPLAY_HEIGHT // 2 + 20), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
                else:
                    cv2.putText(offline_frame, "CAMERA DISCONNECTED", (FRAME_DISPLAY_WIDTH // 2 - 200, FRAME_DISPLAY_HEIGHT // 2 - 20), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                    cv2.putText(offline_frame, "Attempting to auto-reconnect...", (FRAME_DISPLAY_WIDTH // 2 - 150, FRAME_DISPLAY_HEIGHT // 2 + 20), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
                
                cv2.putText(offline_frame, f"DRIVER: TX01 | {state_manager.current_state}", (10, 30), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(offline_frame, "FPS AI: 0.0", (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                
                ret_paused, buffer_paused = cv2.imencode('.jpg', offline_frame, encode_param)
                if ret_paused:
                    with shared_frame_lock:
                        shared_jpeg_bytes = buffer_paused.tobytes()
                time.sleep(0.08)
                continue

            if detection_paused:
                state_manager.current_state = "Binh thuong"
                fatigue_score = 0
                with fleet_state_lock:
                    if "TX01" in current_fleet_states:
                        tx01_state = current_fleet_states["TX01"].get("state")
                        if tx01_state == "SOS":
                            state_manager.current_state = "SOS"
                            fatigue_score = 100
                            current_fleet_states["TX01"]["state"] = "SOS"
                            current_fleet_states["TX01"]["score"] = 100
                        else:
                            current_fleet_states["TX01"]["state"] = "Binh thuong"
                            current_fleet_states["TX01"]["score"] = 0
                        current_fleet_states["TX01"]["status"] = "Online"
                detector.reset_buffers()
                parsed_boxes = []
                
                paused_frame = np.zeros((frame.shape[0], frame.shape[1], 3), dtype=np.uint8)
                cv2.putText(paused_frame, "AI DETECTION PAUSED", (50, frame.shape[0]//2),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (100, 100, 100), 2)
                
                ret_paused, buffer_paused = cv2.imencode('.jpg', paused_frame, encode_param)
                if ret_paused:
                    with shared_frame_lock:
                        shared_jpeg_bytes = buffer_paused.tobytes()
                time.sleep(0.1)
                continue

            h, w, _ = frame.shape
            current_time = time.time()
            instant_fps = 1 / (current_time - prev_time) if current_time - prev_time > 0 else 0
            instant_fps = min(instant_fps, 120.0)
            prev_time = current_time
            fps_buffer.append(instant_fps)
            fps = sum(fps_buffer) / len(fps_buffer)
            frame_count += 1

            # --- LUỒNG 1: MEDIAPIPE (Tối ưu hóa: Thu nhỏ ảnh để giảm tải cho CPU) ---
            mp_w, mp_h = 640, 360
            small_frame = cv2.resize(frame, (mp_w, mp_h))
            rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False
            mesh_results = face_mesh.process(rgb_frame)
            rgb_frame.flags.writeable = True

            is_closed = 0
            pitch, yaw = 0.0, 0.0
            face_roi = None
            smooth_ear = 0.0
            x_min = y_min = x_max = y_max = 0

            if mesh_results.multi_face_landmarks:
                for face_landmarks in mesh_results.multi_face_landmarks:
                    xs = [lm.x for lm in face_landmarks.landmark]
                    ys = [lm.y for lm in face_landmarks.landmark]
                    x_min_sm, x_max_sm = int(min(xs) * mp_w), int(max(xs) * mp_w)
                    y_min_sm, y_max_sm = int(min(ys) * mp_h), int(max(ys) * mp_h)
                    
                    padding_x = int((x_max_sm - x_min_sm) * 0.2)
                    padding_y = int((y_max_sm - y_min_sm) * 0.2)
                    x_min_sm = max(0, x_min_sm - padding_x)
                    x_max_sm = min(mp_w, x_max_sm + padding_x)
                    y_min_sm = max(0, y_min_sm - padding_y)
                    y_max_sm = min(mp_h, y_max_sm + padding_y)

                    x_min = max(0, int(x_min_sm * (w / mp_w)))
                    x_max = min(w, int(x_max_sm * (w / mp_w)))
                    y_min = max(0, int(y_min_sm * (h / mp_h)))
                    y_max = min(h, int(y_max_sm * (h / mp_h)))
                    face_roi = frame[y_min:y_max, x_min:x_max].copy()

                    left_ear = calculate_ear(face_landmarks.landmark, LEFT_EYE, w, h)
                    right_ear = calculate_ear(face_landmarks.landmark, RIGHT_EYE, w, h)
                    ear = (left_ear + right_ear) / 2.0
                    if ear < EAR_THRESHOLD:
                        is_closed = 1
                    
                    smooth_ear, perclos, eye_closed_duration = detector.update_eye_state(ear, current_time, is_closed)

                    face_2d = []
                    for idx in HEAD_POSE_INDICES:
                        lm = face_landmarks.landmark[idx]
                        face_2d.append([int(lm.x * w), int(lm.y * h)])
                    face_2d = np.array(face_2d, dtype=np.float64)

                    focal_length = 1 * w
                    cam_matrix = np.array([[focal_length, 0, w / 2], [0, focal_length, h / 2], [0, 0, 1]])
                    dist_matrix = np.zeros((4, 1), dtype=np.float64)

                    success, rot_vec, trans_vec = cv2.solvePnP(FACE_3D_MODEL, face_2d, cam_matrix, dist_matrix)
                    if success:
                        rmat, _ = cv2.Rodrigues(rot_vec)
                        angles, _, _, _, _, _ = cv2.RQDecomp3x3(rmat)
                        smooth_pitch, smooth_yaw, pitch_duration, yaw_duration = detector.update_head_pose(angles[0], angles[1], current_time)
                        pitch, yaw = smooth_pitch, smooth_yaw
                    else:
                        pitch = np.mean(detector.pitch_buffer) if detector.pitch_buffer else 0.0
                        yaw = np.mean(detector.yaw_buffer) if detector.yaw_buffer else 0.0
                        detector.pitch_start_time = None
                        detector.yaw_start_time = None
                        pitch_duration = 0.0
                        yaw_duration = 0.0
            else:
                smooth_ear, perclos, eye_closed_duration = detector.update_eye_state(0.0, current_time, 0)
                pitch = np.mean(detector.pitch_buffer) if detector.pitch_buffer else 0.0
                yaw = np.mean(detector.yaw_buffer) if detector.yaw_buffer else 0.0
                detector.pitch_start_time = None
                detector.yaw_start_time = None
                pitch_duration = 0.0
                yaw_duration = 0.0

            # --- LUỒNG 2: YOLO (Ngáp - Chạy trên GPU) ---
            if frame_count % YOLO_FRAME_SKIP == 0 and face_roi is not None and face_roi.size != 0:
                if face_roi.shape[0] >= 10 and face_roi.shape[1] >= 10:
                    yolo_results = model(face_roi, conf=YOLO_CONF_THRESHOLD, imgsz=YOLO_IMG_SIZE, verbose=False, device=DEVICE)
                    parsed_boxes = []
                    if yolo_results is not None and len(yolo_results) > 0 and yolo_results[0].boxes is not None:
                        for box in yolo_results[0].boxes:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            x1, x2, y1, y2 = x1 + x_min, x2 + x_min, y1 + y_min, y2 + y_min
                            cls = int(box.cls[0])
                            conf = float(box.conf[0])
                            label_name = model.names[cls]
                            parsed_boxes.append((x1, y1, x2, y2, cls, conf, label_name))
                    yolo_results = None  # Free strong reference to face_roi immediately

            is_yawning_current_frame = Visualizer.draw_yolo_boxes(frame, parsed_boxes, SHOW_AI_BOXES)
            yawn_count = detector.update_yawn_state(is_yawning_current_frame, current_time)

            raw_score = (perclos * 1.2) + (yawn_count * 5) + (pitch_duration * 10)
            fatigue_score = min(100, int(raw_score))

            old_state = state_manager.current_state
            new_state, fatigue_score = state_manager.determine_new_state(
                fatigue_score, perclos, yawn_count, pitch_duration, yaw_duration, eye_closed_duration, is_yawning_current_frame, current_time
            )

            # --- VẼ THÔNG SỐ HUD TRÊN KHUNG HÌNH GỐC (In-place drawing) ---
            Visualizer.draw_hud(frame, smooth_ear, pitch, yaw, perclos, yawn_count, fps, new_state)

            ret_enc, buffer_enc = cv2.imencode('.jpg', frame, encode_param)
            jpeg_bytes = None
            if ret_enc:
                jpeg_bytes = buffer_enc.tobytes()
                with shared_frame_lock:
                    shared_jpeg_bytes = jpeg_bytes

            if new_state != old_state:
                with fleet_state_lock:
                    if "TX01" in current_fleet_states:
                        current_fleet_states["TX01"]["state"] = new_state
                        current_fleet_states["TX01"]["score"] = fatigue_score
                        current_fleet_states["TX01"]["acknowledged"] = False
                
                if new_state != "Binh thuong" and new_state != "SOS":
                    if current_time - last_db_log_time > 10.0:
                        last_db_log_time = current_time
                        logger.info(f"🔄 [TX01] CHUYỂN TRẠNG THÁI & LƯU DB: {new_state}")
                        if jpeg_bytes is not None and main_event_loop is not None:
                            try:
                                if main_event_loop.is_running():
                                    asyncio.run_coroutine_threadsafe(
                                        log_and_broadcast_alert("TX01", new_state, fatigue_score, jpeg_bytes),
                                        main_event_loop
                                    )
                                else:
                                    logger.warning("⚠️ Vòng lặp chính không chạy, bỏ quan lưu CSDL.")
                            except Exception as db_err:
                                logger.error(f"❌ Lỗi gửi coroutine ghi CSDL: {db_err}")
                    else:
                        logger.info(f"🔄 [TX01] CHUYỂN TRẠNG THÁI: {new_state} (Bỏ qua lưu DB do đang trong thời gian cooldown)")

            with fleet_state_lock:
                if "TX01" in current_fleet_states:
                    current_fleet_states["TX01"]["status"] = "Online"
                    current_fleet_states["TX01"]["score"] = fatigue_score
                    current_fleet_states["TX01"]["pitch"] = round(float(pitch), 1)
                    current_fleet_states["TX01"]["yaw"] = round(float(yaw), 1)
        except Exception as e:
            logger.error(f"⚠️ Lỗi trong vòng lặp AI chính: {e}")
            time.sleep(0.1)
        finally:
            # Explicitly deallocate frame-related variables to optimize memory
            if 'frame' in locals():
                del frame
            if 'small_frame' in locals():
                del small_frame
            if 'rgb_frame' in locals():
                del rgb_frame
            if 'face_roi' in locals():
                del face_roi
            
            # Python automatically handles reference counting. Explicit gc.collect() triggers a blocking 
            # stop-the-world garbage collection cycle every 60 frames which causes stuttering in the video feed.
            # if frame_count % 60 == 0:
            #     gc.collect()
            
            time.sleep(0.01)

# ===================================================================
# --- CONSUMER STREAMING: FASTAPI CHỈ TRUY XUẤT ẢNH CÓ SẴN (CỰC NHẸ) ---
# ===================================================================
async def generate_video(driver_id: str = "TX01"):
    if driver_id != "TX01":
        # FIX BUG-07: Thêm xử lý GeneratorExit để tránh zombie coroutine khi client đóng kết nối
        try:
            while True:
                mock_frame = np.zeros((360, 640, 3), dtype=np.uint8)
                cv2.putText(mock_frame, f"SIMULATION FEED: {driver_id}", (150, 180), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                ret_enc, buffer_enc = cv2.imencode('.jpg', mock_frame)
                if ret_enc:
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + buffer_enc.tobytes() + b'\r\n')
                await asyncio.sleep(0.5)
        except (GeneratorExit, asyncio.CancelledError):
            return  # Giải phóng tài nguyên khi client ngắt kết nối

    # Dành cho camera thật: Lấy ảnh đã mã hóa JPEG trực tiếp từ biến dùng chung của Thread AI
    global shared_jpeg_bytes
    try:
        while True:
            jpeg_to_send = None
            with shared_frame_lock:
                if shared_jpeg_bytes is not None:
                    jpeg_to_send = shared_jpeg_bytes

            if jpeg_to_send is not None:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_to_send + b'\r\n')
            
            # 0.04s đảm bảo tốc độ xuất khung hình ổn định ở mức ~25 FPS mượt mà cho Client Web và giảm tải CPU
            await asyncio.sleep(0.04)
    except (GeneratorExit, asyncio.CancelledError):
        logger.info("📡 Client disconnected from video feed stream.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    global cap, main_event_loop, DEVICE
    
    # 1. Khởi tạo cấu trúc bảng Database
    await database.init_db()
    
    # 1.1 Tải danh sách tài xế từ Database vào bộ nhớ giám sát (current_fleet_states)
    try:
        # Tọa độ mặc định cho các tài xế ảo để hiển thị đẹp trên bản đồ
        default_coords = {
            "TX01": (21.0285, 105.8542),
            "TX02": (21.0585, 105.8242),
            "TX03": (21.0165, 105.7836)
        }
        async with database.AsyncSessionLocal() as session:
            from sqlalchemy import select
            result = await session.execute(select(database.Driver))
            db_drivers = result.scalars().all()
            db_updated = False
            for d in db_drivers:
                lat, lng = default_coords.get(d.driver_id, (21.0285, 105.8542))
                
                cam_src = d.camera_source
                if d.driver_id == "TX01":
                    cam_src = f"Webcam (Index {CAMERA_INDEX})"
                    if d.camera_source != cam_src:
                        d.camera_source = cam_src
                        db_updated = True

                if d.driver_id not in current_fleet_states:
                    current_fleet_states[d.driver_id] = {
                        "driver_id": d.driver_id,
                        "name": d.full_name,
                        "state": "Binh thuong",
                        "score": 0,
                        "plate": d.vehicle_plate,
                        "pitch": 0.0,
                        "yaw": 0.0,
                        "latitude": lat,
                        "longitude": lng,
                        "status": d.status,
                        "camera_source": cam_src,
                        "face_image_url": getattr(d, "face_image_url", None)
                    }
            if db_updated:
                try:
                    await session.commit()
                    logger.info(f"💾 Đã tự động đồng bộ camera_source của TX01 sang index {CAMERA_INDEX} trong CSDL.")
                except Exception as db_sync_err:
                    logger.error(f"❌ Lỗi đồng bộ camera_source của TX01 vào CSDL: {db_sync_err}")
            logger.info(f"⚙️ Đã đồng bộ {len(db_drivers)} tài xế từ CSDL vào bộ nhớ giám sát.")
    except Exception as e:
        logger.error(f"❌ Lỗi đồng bộ tài xế từ CSDL: {e}")
    
    # --- WARM-UP MODELS TO PREVENT FIRST-RUN FREEZE ---
    logger.info("🔥 Đang khởi động ấm (warm-up) mô hình YOLO và MediaPipe...")
    try:
        dummy_frame = np.zeros((256, 256, 3), dtype=np.uint8)
        # Warm up YOLO
        try:
            _ = model(dummy_frame, conf=YOLO_CONF_THRESHOLD, imgsz=YOLO_IMG_SIZE, verbose=False, device=DEVICE)
        except Exception as yolo_warm_err:
            if DEVICE == 'cuda':
                logger.warning(f"⚠️ Lỗi khởi động ấm YOLO trên GPU (VRAM đầy): {yolo_warm_err}. Chuyển sang CPU...")
                DEVICE = 'cpu'
                model.to(DEVICE)
                _ = model(dummy_frame, conf=YOLO_CONF_THRESHOLD, imgsz=YOLO_IMG_SIZE, verbose=False, device=DEVICE)
            else:
                raise yolo_warm_err
                
        # Warm up MediaPipe
        dummy_rgb = cv2.cvtColor(dummy_frame, cv2.COLOR_BGR2RGB)
        _ = face_mesh.process(dummy_rgb)
        
        # Clear CUDA cache to reclaim memory
        if DEVICE == 'cuda':
            import torch
            torch.cuda.empty_cache()
            
        logger.info(f"✅ Khởi động ấm hoàn tất! Thiết bị chạy chính thức: {DEVICE.upper()}")
    except Exception as e:
        logger.warning(f"⚠️ Cảnh báo: Không thể khởi động ấm mô hình: {e}")
    
    # Warm-up DeepFace FaceNet512 + MTCNN (chạy trong thread riêng để không block lifespan)
    import threading
    threading.Thread(target=database.warmup_deepface_model, daemon=True).start()
    
    # 2. Khởi tạo Camera đa luồng nền (với fallback tự động nếu camera_index không hoạt động)
    logger.info("Đang khởi tạo camera đa luồng (Multithreading)...")
    cap = WebcamVideoStream(src=CAMERA_INDEX, width=FRAME_DISPLAY_WIDTH, height=FRAME_DISPLAY_HEIGHT).start()
    
    # Kiểm tra trạng thái kết nối camera ban đầu nếu hệ thống đã mở khóa
    global is_system_unlocked
    if is_system_unlocked:
        await asyncio.sleep(1.5)
        _test_grabbed, _test_frame = cap.read()
        if not _test_grabbed or _test_frame is None:
            logger.warning(f"⚠️ Không nhận được khung hình từ Camera Index {CAMERA_INDEX} khi khởi động. Hãy điều chỉnh cổng camera thủ công trên giao diện.")
        else:
            logger.info(f"✅ Camera Index {CAMERA_INDEX} hoạt động tốt tại thời điểm khởi động.")
    else:
        logger.info("🔒 Hệ thống đang bị khóa. Chờ tài xế xác thực Face ID bằng trình duyệt.")
    
    # 3. Lưu giữ Event Loop chính của FastAPI để Thread đồng bộ tương tác an toàn
    main_event_loop = asyncio.get_running_loop()
    
    # 4. Bật luồng xử lý AI (YOLO + MediaPipe) chạy song song độc lập hoàn toàn
    ai_thread = Thread(target=ai_processing_worker, daemon=True)
    ai_thread.start()
    logger.info("🔥 Hệ thống Producer-Consumer AI đã kích hoạt.")
    
    # 5. Kích hoạt Task phát dữ liệu qua WebSocket định kỳ
    broadcast_task = asyncio.create_task(broadcast_fleet_status())
    
    yield
    
    # Dọn dẹp tài nguyên khi tắt ứng dụng
    broadcast_task.cancel()
    try:
        await broadcast_task
    except asyncio.CancelledError:
        pass
    
    if cap is not None:
        cap.stop()

async def broadcast_fleet_status():
    global detection_paused, audio_alerts_active
    try:
        while True:
            # Giả lập di chuyển nhỏ cho các tài xế ảo (TX02, TX03) để tạo hiệu ứng chuyển động GPS mượt mà
            import random
            with fleet_state_lock:
                for driver_id in ["TX02", "TX03"]:
                    if driver_id in current_fleet_states:
                        # Chỉ dịch chuyển nếu tài xế không gặp sự cố nghiêm trọng (SOS)
                        if current_fleet_states[driver_id].get("state") != "SOS":
                            # Dịch chuyển ngẫu nhiên một khoảng siêu nhỏ (khoảng 1-3 mét)
                            current_fleet_states[driver_id]["latitude"] += random.uniform(-0.00003, 0.00003)
                            current_fleet_states[driver_id]["longitude"] += random.uniform(-0.00003, 0.00003)
                            
                drivers_list = [d.copy() for d in current_fleet_states.values()]
                
            payload = {
                "drivers": drivers_list,
                "engine_ai_active": not detection_paused,
                "audio_alerts_active": audio_alerts_active
            }
            await manager.broadcast_status(payload)
            await asyncio.sleep(0.5)
    except asyncio.CancelledError:
        logger.info("📡 Đã dừng task broadcast trạng thái đội xe.")


# Khởi tạo FastAPI App
app = FastAPI(lifespan=lifespan)

# Cấu hình CORS cho phép gọi API từ mọi nguồn (tiện ích cho môi trường WAN/Internet)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="templates")

@app.get("/")
async def get_driver_dashboard(request: Request):
    global is_system_unlocked, failed_pin_attempts
    import config
    is_system_unlocked = config.BYPASS_AUTH  # Reset lock state or keep unlocked if bypass is enabled
    failed_pin_attempts = 0
    logger.info(f"🔒 Trạng thái hệ thống: {'MỞ KHÓA' if is_system_unlocked else 'KHÓA'} khi tải lại trang HUD.")
    return templates.TemplateResponse(request=request, name="index.html", context={"request": request, "bypass_auth": config.BYPASS_AUTH})

@app.get("/admin")
async def get_admin_dashboard(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html", context={"request": request})

@app.get("/audio/alert")
async def get_alert_audio():
    """Phục vụ file âm thanh cảnh báo còi khẩn cấp (MP3) để trình duyệt phát trực tiếp."""
    audio_path = os.path.join(os.path.dirname(__file__), "Nhạc Chuông   ( tiếng còi cảnh báo)_mp3.mp3")
    if not os.path.exists(audio_path):
        return {"error": "Không tìm thấy file âm thanh."}
    return FileResponse(audio_path, media_type="audio/mpeg", filename="alert.mp3")

@app.get("/video_feed/{driver_id}")
async def video_feed(driver_id: str):
    return StreamingResponse(generate_video(driver_id), media_type="multipart/x-mixed-replace; boundary=frame")

@app.websocket("/ws/admin")
async def admin_websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            try:
                # Đợi tin nhắn nhận hoặc tự động gửi Ping định kỳ 40 giây để dọn dẹp Zombie
                await asyncio.wait_for(websocket.receive_text(), timeout=40.0)
            except asyncio.TimeoutError:
                # Gửi gói tin heartbeat kiểm tra kết nối
                await websocket.send_json({"event": "ping"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Lỗi WebSocket Admin: {e}")
        manager.disconnect(websocket)  # Đảm bảo dọn dẹp kết nối khi xảy ra lỗi bất kì

@app.post("/api/resolve-alert")
async def resolve_alert(data: dict):
    alert_id = data.get("alert_id")
    note = data.get("note")
    
    if alert_id is None:
        return {"status": "error", "message": "Mã cảnh báo (alert_id) không hợp lệ hoặc bị thiếu."}
        
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import update, select
        q = update(database.AlertLog).where(database.AlertLog.id == alert_id).values(
            manager_note=note,
            status_resolution="Đã xử lý"
        )
        await session.execute(q)
        await session.commit()
        
        # Reset driver state to Binh thuong when resolved
        result = await session.execute(select(database.AlertLog).where(database.AlertLog.id == alert_id))
        log_entry = result.scalar_one_or_none()
        if log_entry:
            with fleet_state_lock:
                if log_entry.driver_id in current_fleet_states:
                    current_fleet_states[log_entry.driver_id]["state"] = "Binh thuong"
                    current_fleet_states[log_entry.driver_id]["score"] = 0
                    if "sos_type" in current_fleet_states[log_entry.driver_id]:
                        del current_fleet_states[log_entry.driver_id]["sos_type"]
                    if "sos_timestamp" in current_fleet_states[log_entry.driver_id]:
                        del current_fleet_states[log_entry.driver_id]["sos_timestamp"]
                    if "acknowledged" in current_fleet_states[log_entry.driver_id]:
                        current_fleet_states[log_entry.driver_id]["acknowledged"] = False
            
            # Reset bộ đếm sai PIN khi giải quyết alert bảo mật
            is_pin_intrusion = log_entry.alert_type and "Xâm nhập" in log_entry.alert_type
            is_security_sos = log_entry.alert_type and ("Đe dọa an ninh" in log_entry.alert_type or log_entry.alert_type == "SOS")
            if is_pin_intrusion or is_security_sos:
                global failed_pin_attempts
                failed_pin_attempts = 0
                logger.info(f"🔓 Admin đã giải quyết cảnh báo bảo mật cho {log_entry.driver_id}. Reset failed_pin_attempts về 0.")
                
    return {"status": "success"}


class LocationUpdateRequest(BaseModel):
    driver_id: str
    latitude: float
    longitude: float

@app.post("/api/update-location")
async def update_location(req: LocationUpdateRequest):
    driver_id = req.driver_id
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            current_fleet_states[driver_id]["latitude"] = req.latitude
            current_fleet_states[driver_id]["longitude"] = req.longitude
            return {"status": "success"}
    return {"status": "error", "message": "Tài xế không tồn tại trong hệ thống."}

class SOSRequest(BaseModel):
    driver_id: str
    issue_type: str
    latitude: float = 21.0285
    longitude: float = 105.8542

@app.post("/api/send-sos")
async def send_sos(req: SOSRequest):
    driver_id = req.driver_id
    issue_type = req.issue_type
    lat = req.latitude
    lng = req.longitude
    
    with fleet_state_lock:
        if driver_id not in current_fleet_states:
            return {"status": "error", "message": "Tài xế không tồn tại trong hệ thống theo dõi."}
            
        current_fleet_states[driver_id]["state"] = "SOS"
        current_fleet_states[driver_id]["score"] = 100
        current_fleet_states[driver_id]["sos_type"] = issue_type
        current_fleet_states[driver_id]["latitude"] = lat
        current_fleet_states[driver_id]["longitude"] = lng
        current_fleet_states[driver_id]["sos_timestamp"] = time.time()  # Lưu timestamp cho việc auto-timeout
        current_fleet_states[driver_id]["acknowledged"] = False  # Reset cờ ghi nhận nguy hiểm
    
    alert_type = f"SOS: {issue_type}"
    async with database.AsyncSessionLocal() as session:
        new_alert = database.AlertLog(
            driver_id=driver_id,
            alert_type=alert_type,
            fatigue_score=100,
            image_url=None,
            status_resolution="Chưa xử lý",
            manager_note=f"📍 Tọa độ SOS: {lat}, {lng}"
        )
        session.add(new_alert)
        await session.commit()
        await session.refresh(new_alert)
        
        # Phát sự kiện SOS qua WebSocket
        alert_data = {
            "id": new_alert.id,
            "driver_id": new_alert.driver_id,
            "type": new_alert.alert_type,
            "score": new_alert.fatigue_score,
            "image": new_alert.image_url,
            "time": new_alert.created_at.strftime("%H:%M:%S %d/%m/%Y"),
            "note": new_alert.manager_note,
            "status": new_alert.status_resolution
        }
        payload = {
            "event": "new_alert",
            "alert": alert_data
        }
        await manager.broadcast_status(payload)
        
    logger.info(f"🚨 TÍN HIỆU SOS TỪ TÀI XẾ {driver_id}: Loại sự cố: {issue_type} tại {lat}, {lng}")
    return {"status": "success", "message": f"Đã gửi tín hiệu SOS: {issue_type} về trung tâm điều hành."}

@app.post("/api/cancel-sos")
async def cancel_sos(data: dict):
    global detection_paused, last_sos_cancel_time, failed_pin_attempts
    driver_id = data.get("driver_id")
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            current_fleet_states[driver_id]["state"] = "Binh thuong"
            current_fleet_states[driver_id]["score"] = 0
            if "sos_type" in current_fleet_states[driver_id]:
                del current_fleet_states[driver_id]["sos_type"]
            if "sos_timestamp" in current_fleet_states[driver_id]:
                del current_fleet_states[driver_id]["sos_timestamp"]
            if "acknowledged" in current_fleet_states[driver_id]:
                current_fleet_states[driver_id]["acknowledged"] = False
            last_sos_cancel_time = time.time()
            # Reset bộ đếm sai PIN nếu SOS từ đe dọa an ninh
            failed_pin_attempts = 0
            logger.info(f"🟢 TÀI XẾ {driver_id} ĐÃ HỦY TÍN HIỆU SOS")
            return {
                "status": "success",
                "message": "Đã hủy tín hiệu SOS thành công.",
                "engine_ai_active": not detection_paused
            }
    return {"status": "error", "message": "Tài xế không tồn tại."}


@app.post("/api/acknowledge-danger")
async def acknowledge_danger(data: dict):
    driver_id = data.get("driver_id")
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            current_fleet_states[driver_id]["acknowledged"] = True
            logger.info(f"🔔 ĐÃ GHI NHẬN CẢNH BÁO NGUY HIỂM CHO TÀI XẾ {driver_id}")
            return {"status": "success", "message": "Đã ghi nhận cảnh báo nguy hiểm thành công."}
    return {"status": "error", "message": "Tài xế không tồn tại."}

class AddDriverRequest(BaseModel):
    driver_id: str = Field(..., min_length=2, max_length=20)
    full_name: str = Field(..., min_length=2, max_length=100)
    vehicle_plate: str = Field(..., min_length=4, max_length=20)
    camera_source: str = Field("Simulator", max_length=100)
    pin_code: str = Field("1234", max_length=20)
    image_base64: str | None = None

@app.post("/api/add-driver")
async def add_driver(req: AddDriverRequest):
    driver_id = req.driver_id.strip()
    full_name = req.full_name.strip()
    vehicle_plate = req.vehicle_plate.strip()
    camera_source = req.camera_source.strip() if req.camera_source else "Simulator"
    pin_code = req.pin_code.strip() if req.pin_code else "1234"
    image_base64 = req.image_base64
    
    # 1. Kiểm tra ID trùng trong bộ nhớ hoặc DB
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            return {"status": "error", "message": f"Mã tài xế {driver_id} đã tồn tại trong hệ thống."}
            
    # [ATOMIC OPERATION] Phân tích Face ID bằng DeepFace MTCNN + FaceNet512 TRƯỚC KHI lưu vào SQL
    embedding = None
    face_image_url = None
    if image_base64:
        try:
            # Giải mã Base64
            img_data = base64.b64decode(image_base64.split(",")[1])
            nparr = np.frombuffer(img_data, np.uint8)
            img_cv2 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Trích xuất vector bất đồng bộ dùng thread pool để tránh block FastAPI event loop
            embedding = await asyncio.to_thread(database.extract_face_vector, img_cv2)
            if not embedding:
                return {"status": "error", "message": "MTCNN/FaceNet không nhận dạng được khuôn mặt rõ nét. Vui lòng căn chỉnh lại và chụp lại."}
            
            # Tải ảnh khuôn mặt lên Cloudinary (sử dụng thread pool tránh chặn event loop)
            face_image_url = await asyncio.to_thread(database.upload_driver_face_to_cloudinary_sync, img_data, driver_id, full_name)
        except Exception as face_err:
            logger.error(f"❌ Lỗi xử lý Face ID khi thêm tài xế: {face_err}")
            return {"status": "error", "message": f"Lỗi phân tích khuôn mặt: {str(face_err)}"}
        
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(database.Driver).where(database.Driver.driver_id == driver_id))
        existing_driver = result.scalar_one_or_none()
        if existing_driver:
            return {"status": "error", "message": f"Mã tài xế {driver_id} đã tồn tại trong CSDL."}
            
        # 2. Tạo đối tượng Driver mới lưu vào CSDL SQL
        new_driver = database.Driver(
            driver_id=driver_id,
            full_name=full_name,
            vehicle_plate=vehicle_plate,
            status="Offline",
            camera_source=camera_source,
            pin_code=pin_code,
            face_image_url=face_image_url
        )
        session.add(new_driver)
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Lỗi ghi CSDL khi thêm tài xế: {e}")
            return {"status": "error", "message": f"Lỗi cơ sở dữ liệu: {str(e)}"}
            
    # 3. Đăng ký vector vào Qdrant sau khi SQL commit thành công hoàn toàn
    if embedding:
        qdrant_success = False
        try:
            qdrant_success = await asyncio.to_thread(database.register_face_to_qdrant, driver_id, embedding)
        except Exception as q_err:
            logger.error(f"❌ Lỗi ghi Qdrant khi thêm tài xế: {q_err}")
            
        if not qdrant_success:
            # Giao dịch không toàn vẹn: Rollback xóa tài xế vừa tạo khỏi SQL để giữ tính nhất quán tuyệt đối
            try:
                async with database.AsyncSessionLocal() as rollback_session:
                    from sqlalchemy import delete
                    await rollback_session.execute(delete(database.Driver).where(database.Driver.driver_id == driver_id))
                    await rollback_session.commit()
                logger.warning(f"🛡️ Rollback SQL thành công: Đã xóa tài xế {driver_id} do lỗi đồng bộ Qdrant.")
            except Exception as sql_del_err:
                logger.error(f"❌ Không thể thực hiện rollback xóa SQL: {sql_del_err}")
            return {"status": "error", "message": "Lỗi lưu trữ vector Face ID (Qdrant gặp sự cố). Vui lòng thử lại."}
            
    # 4. Cập nhật vào current_fleet_states để hiển thị live tức thì
    with fleet_state_lock:
        current_fleet_states[driver_id] = {
            "driver_id": driver_id,
            "name": full_name,
            "state": "Binh thuong",
            "score": 0,
            "plate": vehicle_plate,
            "pitch": 0.0,
            "yaw": 0.0,
            "latitude": 21.0285,
            "longitude": 105.8542,
            "status": "Offline",
            "camera_source": camera_source,
            "face_image_url": face_image_url
        }
    
    logger.info(f"➕ Đã thêm tài xế mới: {full_name} ({driver_id}) | Biển số: {vehicle_plate} | Nguồn: {camera_source}")
    return {"status": "success", "message": f"Đã thêm tài xế {full_name} thành công."}

class EditDriverRequest(BaseModel):
    driver_id: str = Field(..., min_length=2, max_length=20)
    full_name: str = Field(..., min_length=2, max_length=100)
    vehicle_plate: str = Field(..., min_length=4, max_length=20)
    camera_source: str = Field("Simulator", max_length=100)
    pin_code: str | None = None
    image_base64: str | None = None

class DeleteDriverRequest(BaseModel):
    driver_id: str = Field(..., min_length=2, max_length=20)

@app.post("/api/edit-driver")
async def edit_driver(req: EditDriverRequest):
    driver_id = req.driver_id.strip()
    full_name = req.full_name.strip()
    vehicle_plate = req.vehicle_plate.strip()
    camera_source = req.camera_source.strip() if req.camera_source else "Simulator"
    pin_code = req.pin_code.strip() if req.pin_code else None
    image_base64 = req.image_base64
    
    # Phân tích khuôn mặt mới nếu có chụp lại
    embedding = None
    face_image_url = None
    if image_base64:
        try:
            img_data = base64.b64decode(image_base64.split(",")[1])
            nparr = np.frombuffer(img_data, np.uint8)
            img_cv2 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            embedding = await asyncio.to_thread(database.extract_face_vector, img_cv2)
            if not embedding:
                return {"status": "error", "message": "MTCNN không nhận diện được khuôn mặt mới. Vui lòng căn chỉnh lại."}
            
            # Tải ảnh khuôn mặt mới lên Cloudinary
            face_image_url = await asyncio.to_thread(database.upload_driver_face_to_cloudinary_sync, img_data, driver_id, full_name)
        except Exception as face_err:
            logger.error(f"❌ Lỗi xử lý Face ID khi sửa tài xế: {face_err}")
            return {"status": "error", "message": f"Lỗi phân tích khuôn mặt mới: {str(face_err)}"}
            
    # 1. Cập nhật trong CSDL SQL
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(database.Driver).where(database.Driver.driver_id == driver_id))
        driver = result.scalar_one_or_none()
        if not driver:
            return {"status": "error", "message": f"Tài xế {driver_id} không tồn tại trong hệ thống."}
            
        driver.full_name = full_name
        driver.vehicle_plate = vehicle_plate
        driver.camera_source = camera_source
        if pin_code:
            driver.pin_code = pin_code
        if face_image_url:
            driver.face_image_url = face_image_url
            
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Lỗi ghi CSDL khi cập nhật tài xế: {e}")
            return {"status": "error", "message": f"Lỗi cơ sở dữ liệu: {str(e)}"}
            
    # 2. Cập nhật Vector trong Qdrant nếu chụp lại khuôn mặt mới
    if embedding:
        # Xóa vector cũ để tránh lưu trữ rác dữ liệu trùng
        await asyncio.to_thread(database.delete_face_from_qdrant, driver_id)
        # Lưu vector mới
        await asyncio.to_thread(database.register_face_to_qdrant, driver_id, embedding)
            
    # 3. Cập nhật trong cache current_fleet_states
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            current_fleet_states[driver_id]["name"] = full_name
            current_fleet_states[driver_id]["plate"] = vehicle_plate
            current_fleet_states[driver_id]["camera_source"] = camera_source
            if face_image_url:
                current_fleet_states[driver_id]["face_image_url"] = face_image_url
            
    logger.info(f"📝 Đã cập nhật thông tin tài xế {driver_id}: {full_name} | Biển số: {vehicle_plate}")
    
    # Phát sự kiện đồng bộ toàn hạm đội
    with fleet_state_lock:
        drivers_list = [d.copy() for d in current_fleet_states.values()]
    payload = {
        "event": "fleet_update",
        "drivers": drivers_list
    }
    await manager.broadcast_status(payload)
    
    return {"status": "success", "message": f"Đã cập nhật thông tin tài xế {full_name} thành công."}

@app.post("/api/delete-driver")
async def delete_driver(req: DeleteDriverRequest):
    driver_id = req.driver_id.strip()
    
    # Bảo vệ tài xế TX01 (tài xế chính đang chạy AI thật)
    if driver_id == "TX01":
        return {"status": "error", "message": "Không thể xóa tài xế TX01 đang chạy AI giám sát thực tế."}
    
    # 1. Lấy thông tin tài xế để xóa ảnh Cloudinary trước
    face_image_url = None
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select, delete as sa_delete
        result = await session.execute(select(database.Driver).where(database.Driver.driver_id == driver_id))
        driver = result.scalar_one_or_none()
        if not driver:
            return {"status": "error", "message": f"Tài xế {driver_id} không tồn tại trong hệ thống."}
        face_image_url = getattr(driver, "face_image_url", None)
        
        # 2. Xóa các bản ghi cảnh báo liên quan trong CSDL
        await session.execute(sa_delete(database.AlertLog).where(database.AlertLog.driver_id == driver_id))
        # 3. Xóa tài xế khỏi CSDL SQL
        await session.execute(sa_delete(database.Driver).where(database.Driver.driver_id == driver_id))
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Lỗi xóa tài xế {driver_id} khỏi CSDL: {e}")
            return {"status": "error", "message": f"Lỗi cơ sở dữ liệu: {str(e)}"}
    
    # 4. Xóa vector Face ID khỏi Qdrant
    try:
        await asyncio.to_thread(database.delete_face_from_qdrant, driver_id)
    except Exception as q_err:
        logger.warning(f"⚠️ Không thể xóa vector Qdrant cho tài xế {driver_id}: {q_err}")
    
    # 5. Xóa ảnh khuôn mặt trên Cloudinary (nền)
    if face_image_url:
        try:
            await database.delete_image_from_cloudinary(face_image_url)
        except Exception as c_err:
            logger.warning(f"⚠️ Không thể xóa ảnh Cloudinary cho tài xế {driver_id}: {c_err}")
    
    # 6. Xóa khỏi bộ nhớ current_fleet_states
    with fleet_state_lock:
        if driver_id in current_fleet_states:
            del current_fleet_states[driver_id]
    
    logger.info(f"🗑️ Đã xóa tài xế {driver_id} khỏi hệ thống hoàn toàn.")
    
    # 7. Phát sự kiện đồng bộ toàn hạm đội
    with fleet_state_lock:
        drivers_list = [d.copy() for d in current_fleet_states.values()]
    payload = {"event": "fleet_update", "drivers": drivers_list}
    await manager.broadcast_status(payload)
    
    return {"status": "success", "message": f"Đã xóa tài xế {driver_id} thành công."}


@app.post("/api/save-config")
async def save_config(data: dict):
    global EAR_THRESHOLD, EYE_CLOSED_FATAL_THRESH, PITCH_ANGLE_THRESHOLD, detection_paused, audio_alerts_active, last_sos_cancel_time, SHOW_AI_BOXES, is_system_unlocked
    try:
        EAR_THRESHOLD = float(data.get("ear_threshold", EAR_THRESHOLD))
        EYE_CLOSED_FATAL_THRESH = float(data.get("eye_closed_fatal", EYE_CLOSED_FATAL_THRESH))
        PITCH_ANGLE_THRESHOLD = float(data.get("pitch_threshold", PITCH_ANGLE_THRESHOLD))
        
        # Cập nhật trạng thái ẩn/hiện Box YOLO
        if "show_ai_boxes" in data:
            SHOW_AI_BOXES = bool(data.get("show_ai_boxes"))
        
        # Đồng bộ trạng thái AI Engine
        engine_ai_active = data.get("engine_ai_active")
        if engine_ai_active is not None:
            should_pause = not bool(engine_ai_active)
            just_cancelled_sos = (time.time() - last_sos_cancel_time) < 3.0
            if should_pause and not detection_paused and just_cancelled_sos:
                logger.info("🛡️ Bỏ qua lệnh tạm dừng AI ngay sau khi hủy SOS để tránh kẹt AI DETECTION PAUSED.")
            else:
                detection_paused = should_pause
            
        # Đồng bộ trạng thái Loa cảnh báo
        audio_alerts_active = data.get("audio_alerts_active", audio_alerts_active)
        
        # Đồng bộ trạng thái Bypass Auth (Tắt/Bật quét khuôn mặt & mật khẩu)
        import config as _config
        if "bypass_auth" in data:
            bypass_auth_val = bool(data.get("bypass_auth"))
            _config.BYPASS_AUTH = bypass_auth_val
            # Nếu bật bypass, mở khóa ngay lập tức; nếu tắt bypass, hệ thống vẫn giữ trạng thái mở khóa hiện tại
            if bypass_auth_val:
                is_system_unlocked = True
            logger.info(f"🔒 Bypass Auth cập nhật: {'BẬT (Bỏ qua xác thực)' if bypass_auth_val else 'TẮT (Yêu cầu Face ID/PIN)'}")
        
        logger.info(f"⚙️ Cấu hình AI cập nhật động: EAR={EAR_THRESHOLD}, ShowBoxes={SHOW_AI_BOXES}, EngineAI={'BẬT' if not detection_paused else 'TẮT'}")
        
        # Lưu cấu hình mới vào user_config.json để tự động duy trì khi khởi động lại
        import config
        config.save_user_config(
            ear_threshold=EAR_THRESHOLD,
            eye_closed_fatal=EYE_CLOSED_FATAL_THRESH,
            pitch_threshold=PITCH_ANGLE_THRESHOLD,
            show_ai_boxes=SHOW_AI_BOXES,
            bypass_auth=config.BYPASS_AUTH
        )
        
        return {
            "status": "success", 
            "message": "Cấu hình hệ thống đã được cập nhật từ xa thành công!",
            "config": {
                "ear_threshold": EAR_THRESHOLD,
                "eye_closed_fatal": EYE_CLOSED_FATAL_THRESH,
                "pitch_threshold": PITCH_ANGLE_THRESHOLD,
                "engine_ai_active": not detection_paused,
                "audio_alerts_active": audio_alerts_active,
                "show_ai_boxes": SHOW_AI_BOXES  # Trả thêm trạng thái về frontend
            }
        }
    except Exception as e:
        logger.error(f"❌ Lỗi cập nhật cấu hình AI: {e}")
        return {"status": "error", "message": f"Không thể lưu cấu hình: {str(e)}"}

@app.get("/api/get-config")
async def get_config():
    global EAR_THRESHOLD, EYE_CLOSED_FATAL_THRESH, PITCH_ANGLE_THRESHOLD, detection_paused, audio_alerts_active, SHOW_AI_BOXES, CAMERA_INDEX
    import config
    return {
        "ear_threshold": EAR_THRESHOLD,
        "eye_closed_fatal": EYE_CLOSED_FATAL_THRESH,
        "pitch_threshold": PITCH_ANGLE_THRESHOLD,
        "engine_ai_active": not detection_paused,
        "audio_alerts_active": audio_alerts_active,
        "show_ai_boxes": SHOW_AI_BOXES,
        "camera_index": CAMERA_INDEX,
        "bypass_auth": config.BYPASS_AUTH
    }


@app.get("/api/drivers")
async def get_drivers():
    with fleet_state_lock:
        return [d.copy() for d in current_fleet_states.values()]

@app.get("/api/all-logs")
async def get_all_logs():
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select
        stmt = select(database.AlertLog).order_by(database.AlertLog.created_at.desc()).limit(100)
        result = await session.execute(stmt)
        logs = result.scalars().all()
        return [
            {
                "id": log.id,
                "driver_id": log.driver_id,
                "type": log.alert_type,
                "score": log.fatigue_score,
                "image": log.image_url,
                "time": log.created_at.strftime("%H:%M:%S %d/%m/%Y"),
                "note": log.manager_note,
                "status": log.status_resolution
            } for log in logs
        ]

@app.get("/api/logs/{driver_id}")
async def get_driver_logs(driver_id: str):
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select
        stmt = select(database.AlertLog).where(database.AlertLog.driver_id == driver_id).order_by(database.AlertLog.created_at.desc()).limit(10)
        result = await session.execute(stmt)
        logs = result.scalars().all()
        return [
            {
                "id": log.id,
                "type": log.alert_type,
                "score": log.fatigue_score,
                "image": log.image_url,
                "time": log.created_at.strftime("%H:%M:%S %d/%m/%Y"),
                "note": log.manager_note
            } for log in logs
        ]

@app.post("/api/change-camera")
async def change_camera(data: dict):
    global cap, CAMERA_INDEX
    camera_index = data.get("camera_index")
    if camera_index is None:
        return {"status": "error", "message": "Mã camera không được để trống."}
    
    try:
        camera_index = int(camera_index)
    except (ValueError, TypeError):
        return {"status": "error", "message": "Mã camera phải là số nguyên."}
        
    if cap is not None:
        # Thay đổi nguồn camera động trên luồng phụ
        cap.change_source(camera_index)
        CAMERA_INDEX = camera_index
        
        # Lưu cấu hình camera vào user_config.json để tự khôi phục khi khởi động lại
        import config
        config.save_user_config(camera_index=camera_index)
        logger.info(f"💾 Đã lưu cấu hình CAMERA_INDEX = {camera_index} vào user_config.json.")
        
        # Cập nhật trong bộ nhớ current_fleet_states cho TX01
        with fleet_state_lock:
            if "TX01" in current_fleet_states:
                current_fleet_states["TX01"]["camera_source"] = f"Webcam (Index {camera_index})"
                
        # Đồng bộ và lưu vào CSDL cho TX01
        try:
            async with database.AsyncSessionLocal() as session:
                from sqlalchemy import select
                result = await session.execute(select(database.Driver).where(database.Driver.driver_id == "TX01"))
                driver = result.scalar_one_or_none()
                if driver:
                    driver.camera_source = f"Webcam (Index {camera_index})"
                    await session.commit()
                    logger.info(f"💾 Đã lưu nguồn camera_source mới cho TX01 vào CSDL.")
        except Exception as db_err:
            logger.error(f"❌ Lỗi đồng bộ camera_source vào CSDL: {db_err}")
                
        return {"status": "success", "message": f"Đã chuyển sang Camera Index {camera_index} thành công!"}
    
    return {"status": "error", "message": "Camera stream chưa được khởi tạo trên server."}

@app.post("/api/camera/release")
async def release_camera_api():
    global camera_released_for_registration
    camera_released_for_registration = True
    logger.info("📷 Nhận yêu cầu TẠM GIẢI PHÓNG camera để đăng ký Face ID...")
    return {"status": "success", "message": "Camera released"}

@app.post("/api/camera/resume")
async def resume_camera_api():
    global camera_released_for_registration
    camera_released_for_registration = False
    logger.info("📷 Nhận yêu cầu TIẾP TỤC camera sau khi đăng ký Face ID xong...")
    return {"status": "success", "message": "Camera resumed"}

@app.post("/api/toggle-detection")
async def toggle_detection(data: dict = None):
    global detection_paused, last_sos_cancel_time
    target_paused = None
    if data:
        target_paused = data.get("paused")
        
    if not detection_paused and (time.time() - last_sos_cancel_time) < 3.0:
        logger.info("🛡️ Bỏ qua toggle pause ngay sau khi hủy SOS để tránh kẹt AI DETECTION PAUSED.")
        return {"status": "running", "paused": False, "ignored": "recent_sos_cancel"}
        
    if target_paused is not None:
        detection_paused = bool(target_paused)
    else:
        detection_paused = not detection_paused
        
    state = "paused" if detection_paused else "running"
    logger.info(f"🎛️ AI Detection {'TẠM DỪNG ⏸️' if detection_paused else 'TIẾP TỤC ▶️'}")
    return {"status": state, "paused": detection_paused}


@app.post("/api/clear-logs")
async def clear_logs():
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select, delete, text
        # 1. Lấy tất cả URL ảnh hiện có trước khi xóa
        stmt = select(database.AlertLog.image_url).where(database.AlertLog.image_url != "")
        result = await session.execute(stmt)
        image_urls = result.scalars().all()
        
        # 2. Xóa toàn bộ bản ghi trong CSDL
        await session.execute(delete(database.AlertLog))
        
        # BỔ SUNG: Tự động reset ID về 1 tùy theo loại Database đang chạy
        try:
            dialect_name = database.engine.dialect.name
            if dialect_name == "sqlite":
                # Với SQLite, thông tin autoincrement nằm trong bảng hệ thống sqlite_sequence
                await session.execute(text("DELETE FROM sqlite_sequence WHERE name='alert_logs';"))
            elif dialect_name == "postgresql":
                # Với PostgreSQL, ta cần reset lại đối tượng SEQUENCE quản lý cột ID
                await session.execute(text("ALTER SEQUENCE alert_logs_id_seq RESTART WITH 1;"))
            logger.info("🔄 Đã reset thành công sequence ID của bảng alert_logs về 1.")
        except Exception as seq_err:
            logger.warning(f"⚠️ Không thể reset tự động tăng ID (Có thể bảng chưa có dữ liệu): {seq_err}")
            
        # Lưu toàn bộ thay đổi vào DB
        await session.commit()
        
    # 3. Chạy tác vụ nền để xóa ảnh trên Cloudinary tránh block kết nối mạng của API
    async def delete_cloudinary_images_task(urls):
        for url in urls:
            if url:
                try:
                    await database.delete_image_from_cloudinary(url)
                except Exception as task_err:
                    logger.error(f"❌ Lỗi trong tác vụ nền xóa ảnh Cloudinary: {task_err}")
                
    task = asyncio.create_task(delete_cloudinary_images_task(image_urls))
    background_tasks.add(task)
    task.add_done_callback(background_tasks.discard)
    
    logger.info(f"🗑️ Đã xóa toàn bộ lịch sử vi phạm trong CSDL và lên lịch dọn dẹp {len(image_urls)} ảnh trên Cloudinary.")
    return {"status": "success"}


# ===== ENDPOINTS XÁC THỰC FACE ID & MÃ PIN CHỐNG TRỘM =====

class AuthFaceRequest(BaseModel):
    image: str

@app.post("/api/auth/face")
async def auth_by_face(req: AuthFaceRequest):
    global is_system_unlocked, failed_pin_attempts
    
    try:
        # Giải mã Base64 sang ảnh OpenCV
        img_data = base64.b64decode(req.image.split(",")[1])
        nparr = np.frombuffer(img_data, np.uint8)
        img_cv2 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Dùng hàm trích xuất bất đồng bộ qua asyncio.to_thread để tránh block event loop
        vector = await asyncio.to_thread(database.extract_face_vector, img_cv2)
        if not vector:
            return {"status": "fail", "message": "Không tìm thấy khuôn mặt rõ ràng, vui lòng nhìn thẳng."}
            
        driver_id, score = await asyncio.to_thread(database.search_face_in_qdrant, vector, 0.75)
        
        if driver_id:
            is_system_unlocked = True
            failed_pin_attempts = 0
            logger.info(f"🔓 MỞ KHÓA THÀNH CÔNG: Face ID khớp với tài xế {driver_id} (Score: {score:.2f})")
            return {"status": "success", "driver_id": driver_id}
        else:
            return {"status": "fail", "message": "Khuôn mặt lạ không khớp hệ thống! Vui lòng nhập mã PIN."}
    except Exception as e:
        logger.error(f"❌ Lỗi xử lý xác thực khuôn mặt Face ID: {e}")
        return {"status": "error", "message": f"Lỗi hệ thống: {str(e)}"}

class AuthPinRequest(BaseModel):
    driver_id: str
    pin: str

@app.post("/api/auth/pin")
async def auth_by_pin(req: AuthPinRequest):
    global is_system_unlocked, failed_pin_attempts
    
    async with database.AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(database.Driver).where(database.Driver.driver_id == req.driver_id))
        driver = result.scalar_one_or_none()
        
        if driver and driver.pin_code == req.pin:
            is_system_unlocked = True
            failed_pin_attempts = 0
            logger.info(f"🔓 MỞ KHÓA THÀNH CÔNG: Mã PIN hợp lệ cho tài xế {req.driver_id}")
            return {"status": "success"}
        else:
            failed_pin_attempts += 1
            attempts_left = max(0, 3 - failed_pin_attempts)
            if failed_pin_attempts >= 3:
                logger.warning(f"🚨 SOS CẢNH BÁO: Nhập sai mật khẩu PIN 3 lần cho tài xế {req.driver_id}! Hệ thống đã bị khóa!")
                
                # Tạo bản ghi cảnh báo xâm nhập trái phép trong CSDL
                alert_type = "Xâm nhập trái phép (Sai PIN 3 lần)"
                new_alert = database.AlertLog(
                    driver_id=req.driver_id,
                    alert_type=alert_type,
                    fatigue_score=100,
                    image_url=None,
                    status_resolution="Chưa xử lý",
                    manager_note="Cảnh báo: Tài xế/Người lạ cố ý nhập sai mã PIN 3 lần liên tiếp tại màn hình khóa!"
                )
                session.add(new_alert)
                try:
                    await session.commit()
                    await session.refresh(new_alert)
                    
                    # Phát sự kiện qua WebSocket tới Admin panel
                    alert_data = {
                        "id": new_alert.id,
                        "driver_id": new_alert.driver_id,
                        "type": new_alert.alert_type,
                        "score": new_alert.fatigue_score,
                        "image": new_alert.image_url,
                        "time": new_alert.created_at.strftime("%H:%M:%S %d/%m/%Y"),
                        "note": new_alert.manager_note,
                        "status": new_alert.status_resolution
                    }
                    payload = {
                        "event": "new_alert",
                        "alert": alert_data
                    }
                    await manager.broadcast_status(payload)
                except Exception as db_err:
                    logger.error(f"❌ Không thể lưu/phát cảnh báo nhập sai PIN: {db_err}")
                    
            return {"status": "fail", "attempts_left": attempts_left}
