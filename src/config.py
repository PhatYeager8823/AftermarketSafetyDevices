"""
Configuration file for Driver Drowsiness Detection System
Tất cả các tham số có thể được điều chỉnh ở đây
"""

import os
import numpy as np


def _get_env(name, default=""):
    """Read environment variables without hard-coding deployment secrets."""
    return os.getenv(name, default)

# ===================================================================
# 1. ĐƯỜNG DẪN FILES & MODELS
# ===================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_YAWN_PATH = os.path.join(BASE_DIR, "best_1.pt")

# ===================================================================
# 2. CAMERA & FRAME SETTINGS
# ===================================================================
# CAMERA_INDEX: 0 = mặc định (laptop), 1 = webcam rời, 2, 3... tùy máy
CAMERA_INDEX = 2

FRAME_DISPLAY_WIDTH = 960
FRAME_DISPLAY_HEIGHT = 540
DISPLAY_WINDOW_NAME = "Driver Drowsiness System - Stage 2"

# ===================================================================
# 3. EYE DETECTION PARAMETERS (MediaPipe)
# ===================================================================
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
LEFT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
EAR_THRESHOLD = 0.22        # Ngưỡng Eye Aspect Ratio (mắt nhắm)
PITCH_ANGLE_THRESHOLD = 20  # Góc cúi đầu tối thiểu (độ) coi là gật ngủ (dùng trong decision tree)

# ===================================================================
# 4. HEAD POSE ESTIMATION (3D Model)
# ===================================================================
# Tọa độ 3D chuẩn của khuôn mặt (mũi là gốc)
FACE_3D_MODEL = np.array([
    [0.0, 0.0, 0.0],            # Đỉnh mũi
    [0.0, 330.0, 65.0],         # Cằm
    [-225.0, -170.0, 135.0],    # Đuôi mắt trái
    [225.0, -170.0, 135.0],     # Đuôi mắt phải
    [-150.0, 150.0, 125.0],     # Khóe miệng trái
    [150.0, 150.0, 125.0]       # Khóe miệng phải
], dtype=np.float64)

HEAD_POSE_INDICES = [1, 152, 226, 446, 57, 287]

# ===================================================================
# 5. TIME-BASED THRESHOLDS (DELTA TIME)
# ===================================================================
# Thời gian nhắm mắt liên tục
EYE_CLOSED_FATAL_THRESH = 0.5 # Giảm xuống 0.5s để báo ngay
                               # Nguồn: NHTSA (2014), Mobileye/Volvo DMS spec
                               # Ở 100km/h: 1.0s = ~27.8m không kiểm soát

# Góc cúi đầu (Pitch)
PITCH_DROWSY_THRESHOLD = 1.5   # Gật nhẹ → DROWSY
PITCH_CRITICAL_THRESHOLD = 3.0 # Gật lâu → CRITICAL

# Góc quay đầu (Yaw)
YAW_ANGLE_THRESHOLD = 25       # Quay đầu bao nhiêu độ coi là phân tán
YAW_TIME_THRESHOLD = 2.0       # Quay đầu lâu hơn này → DISTRACTED

# Tín hiệu khẩn cấp (SOS)
SOS_TIMEOUT_SECONDS = 1800     # Thời gian tự động hủy SOS nếu không có phản hồi (30 phút)

# ===================================================================
# 6. PERCLOS (Percentage Eye Closure Over time)
# ===================================================================
PERCLOS_TIME_WINDOW = 60           # Cửa sổ 60 giây
PERCLOS_THRESHOLD = 20.0           # Ngưỡng DROWSY (Nguồn: Wierwille & Ellsworth, 1994)
PERCLOS_CRITICAL_THRESHOLD = 30.0  # Ngưỡng CRITICAL: ≥30% = buồn ngủ nghiêm trọng
                                   # (40% thuộc microsleep - đã quá muộn để cảnh báo)

# Ngưỡng PERCLOS phụ cho Decision Tree kết hợp (combined triggers)
PERCLOS_CRITICAL_COMBINED = 25.0   # PERCLOS > 25% + gật đầu lâu → CRITICAL
PERCLOS_YAWN_CRITICAL    = 25.0   # PERCLOS > 25% + ≥2 ngáp → CRITICAL (giảm từ 30%)
PERCLOS_DROWSY_COMBINED  = 15.0   # PERCLOS > 15% + gật đầu/ngáp → DROWSY

# ===================================================================
# 7. YAWN DETECTION
# ===================================================================
YAWN_TIME_WINDOW = 180          # Cửa sổ 3 phút
YAWN_WARNING_THRESHOLD = 3      # Cảnh báo nếu ≥3 cái ngáp trong 3 phút
MIN_YAWN_GAP = 3.0              # Khoảng cách tối thiểu giữa 2 ngáp (giây)
MIN_YAWN_DURATION = 0.8         # Ngáp phải kéo dài tối thiểu 0.8s để tính
                               # Giảm từ 1.5s → tránh under-count do model miss frames
                               # Nguồn: Vgontzas et al. — peak yawn ~0.8–1.2s

# ===================================================================
# 8. STATE SMOOTHING (HYSTERESIS)
# ===================================================================
STATE_HOLD_TIME = 0.5           # Giảm xuống 0.5s để chuyển trạng thái nhanh hơn

# ===================================================================
# 9. AUDIO ALERTS
# ===================================================================
ALERT_COOLDOWN = 8.0             # Cooldown 8s cho mức DROWSY (~200m ở 90km/h)
                               # Giảm từ 12s (300m) → phản ứng nhanh hơn, an toàn hơn
AUDIO_VOLUME = 100              # 0-100 (mục đích: có thể điều chỉnh sau)

# ===================================================================
# 9. PROCESSING OPTIMIZATION
# ===================================================================
YOLO_FRAME_SKIP = 8             # Chạy YOLO mỗi 8 frame để giảm tải CPU cực lớn (nháp lâu >0.8s nên skip 8 vẫn đảm bảo bắt được)
EAR_BUFFER_SIZE = 5             # Temporal smoothing cho EAR
PITCH_BUFFER_SIZE = 5           # Temporal smoothing cho Pitch
YAW_BUFFER_SIZE = 5             # Temporal smoothing cho Yaw

# ===================================================================
# 10. MEDIAPIPE SETTINGS
# ===================================================================
MAX_NUM_FACES = 1
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5

# ===================================================================
# 11. YOLO INFERENCE SETTINGS
# ===================================================================
YOLO_CONF_THRESHOLD = 0.25      # Confidence threshold cho YOLO
YOLO_IMG_SIZE = 256             # Giảm xuống 256 để YOLO xử lý nhanh hơn 40% mà vẫn nhận diện ngáp chính xác do đã crop sát khuôn mặt
SHOW_AI_BOXES = True            # TỐI ƯU MỚI: True = Vẽ khung nhận diện ngáp; False = Ẩn khung giúp video sạch

# ------------------------------------------------------------------
# 12. IMAGE PRE‑PROCESSING (brightness & gamma settings)
# ------------------------------------------------------------------
# BRIGHTNESS_LEVEL = 0.7          # CAP_PROP_BRIGHTNESS (0.0‑1.0 typical)
# EXPOSURE_LEVEL   = -4           # CAP_PROP_EXPOSURE (negative often means auto)
# BRIGHTNESS_GAMMA = 2.5          # Gamma >1 brightens shadows

# ===================================================================
# 12. DECISION TREE THRESHOLDS (Rule-based fusion)
# ===================================================================
# Các ngưỡng bổ sung cho logic kết hợp (combined triggers)
FATIGUE_SCORE_DROWSY_THRESH = 60   # Điểm mệt mỏi tổng hợp > 60 → DROWSY
EYE_CLOSED_YAW_COMBINED     = 0.8  # Nhắm mắt > 0.8s đồng thời quay đầu → CRITICAL
                                   # (giảm từ 1.0s — kết hợp 2 yếu tố nguy hiểm)

# Ghi chú nguồn tham khảo toàn hệ thống:
#   EYE_CLOSED_FATAL_THRESH  : NHTSA (2014); Mobileye/Volvo DMS commercial spec
#   PERCLOS_THRESHOLD/CRITICAL: Wierwille & Ellsworth (1994) — PERCLOS metric gốc
#   YAW_TIME_THRESHOLD       : NHTSA "2-Second Rule" for visual distraction (2013)
#   MIN_YAWN_DURATION        : Vgontzas et al. — yawn peak detection window
#   ALERT_COOLDOWN           : Tính theo khoảng cách an toàn ở vận tốc 90 km/h

# ===================================================================

# 13. LOG & DEBUG SETTINGS
# ===================================================================
ENABLE_LOGGING = True
LOG_FILE = os.path.join(BASE_DIR, "driver_drowsiness.log")
DEBUG_MODE = False              # True để in debug info
SHOW_FPS = True                 # Hiển thị FPS trên video

# ===================================================================
# 15. DATABASE & CLOUD CONFIGURATION (FastAPI Refactor)
# ===================================================================
# PostgreSQL Connection (Dùng asyncpg cho FastAPI)
# Có thể override bằng biến môi trường DB_URL khi triển khai.
DB_URL = _get_env("DB_URL", "postgresql+asyncpg://postgres:123456@localhost:5432/drowsiness_db")


# Cloudinary Configuration
CLOUDINARY_CLOUD_NAME = _get_env("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = _get_env("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = _get_env("CLOUDINARY_API_SECRET")

# Web/API security settings
# Ví dụ: CORS_ALLOWED_ORIGINS=http://localhost:8005,http://127.0.0.1:8005
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in _get_env("CORS_ALLOWED_ORIGINS", "http://localhost:8005,http://127.0.0.1:8005").split(",")
    if origin.strip()
]

# ===================================================================
# 16. LOAD DYNAMIC USER CONFIG FALLBACK (JSON)
# ===================================================================
import json
USER_CONFIG_PATH = os.path.join(BASE_DIR, "user_config.json")
BYPASS_AUTH = False  # Bỏ qua xác thực Face ID và PIN bảo mật ở màn hình HUD

def load_user_config():
    global CAMERA_INDEX, EAR_THRESHOLD, EYE_CLOSED_FATAL_THRESH, PITCH_ANGLE_THRESHOLD, SHOW_AI_BOXES, BYPASS_AUTH
    if os.path.exists(USER_CONFIG_PATH):
        try:
            with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            CAMERA_INDEX = data.get("camera_index", CAMERA_INDEX)
            EAR_THRESHOLD = data.get("ear_threshold", EAR_THRESHOLD)
            EYE_CLOSED_FATAL_THRESH = data.get("eye_closed_fatal", EYE_CLOSED_FATAL_THRESH)
            PITCH_ANGLE_THRESHOLD = data.get("pitch_threshold", PITCH_ANGLE_THRESHOLD)
            SHOW_AI_BOXES = data.get("show_ai_boxes", SHOW_AI_BOXES)
            BYPASS_AUTH = data.get("bypass_auth", BYPASS_AUTH)
            print(f"⚙️ Loaded user configuration from user_config.json: CAMERA_INDEX={CAMERA_INDEX}, BYPASS_AUTH={BYPASS_AUTH}")
        except Exception as e:
            print(f"⚠️ Cannot load user_config.json: {e}")

def save_user_config(camera_index=None, ear_threshold=None, eye_closed_fatal=None, pitch_threshold=None, show_ai_boxes=None, bypass_auth=None):
    try:
        data = {}
        if os.path.exists(USER_CONFIG_PATH):
            try:
                with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except:
                pass
        
        if camera_index is not None: data["camera_index"] = camera_index
        if ear_threshold is not None: data["ear_threshold"] = ear_threshold
        if eye_closed_fatal is not None: data["eye_closed_fatal"] = eye_closed_fatal
        if pitch_threshold is not None: data["pitch_threshold"] = pitch_threshold
        if show_ai_boxes is not None: data["show_ai_boxes"] = show_ai_boxes
        if bypass_auth is not None: data["bypass_auth"] = bypass_auth

        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"⚠️ Cannot save user_config.json: {e}")
        return False

# Tải cấu hình động ngay khi module được import
load_user_config()
