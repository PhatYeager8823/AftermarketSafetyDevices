import asyncio
import base64  # Dùng để mã hóa ảnh sang Base64 trước khi upload Cloudinary
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, text
import cloudinary
import cloudinary.uploader
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
import numpy as np
import uuid

# Import DeepFace ở cấp module để tránh lag lần đầu quét Face ID.
# Nếu TensorFlow chưa được cài, DeepFace = None và hệ thống sẽ bỏ qua nhận diện khuôn mặt.
try:
    from deepface import DeepFace
    logging.info("✅ DeepFace imported thành công.")
except ImportError:
    DeepFace = None
    logging.warning("⚠️ DeepFace/TensorFlow chưa được cài. Nhận diện khuôn mặt sẽ bị bỏ qua. Hãy cài: pip install deepface tf-keras tensorflow")

# ⚠️  LƯU Ý TRƯỚC KHI KHỞI ĐỘNG:
# SQLAlchemy chỉ tự động tạo BẢNG (Table), KHÔNG tự tạo CƠ SỞ DỮ LIỆU (Database).
# Nếu chưa có DB 'drowsiness_db' trong PostgreSQL, hãy mở pgAdmin hoặc psql
# và chạy lệnh sau trước khi khởi động server:
#   CREATE DATABASE drowsiness_db;
# Đồng thời đảm bảo đã cài: pip install asyncpg

import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from config import DB_URL, CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET
except ImportError:
    logging.error("❌ config.py is missing!")
    DB_URL = "sqlite+aiosqlite:///./test.db"
    CLOUDINARY_CLOUD_NAME = ""
    CLOUDINARY_API_KEY = ""
    CLOUDINARY_API_SECRET = ""

# Configure Cloudinary
if CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET:
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET
    )

engine = create_async_engine(DB_URL, echo=False, pool_pre_ping=True, pool_recycle=3600)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class Driver(Base):
    __tablename__ = "drivers"

    driver_id = Column(String(20), primary_key=True)
    full_name = Column(String(100), nullable=False)
    vehicle_plate = Column(String(20))
    status = Column(String(20), default="Offline")
    camera_source = Column(String(100), default="Simulator")
    pin_code = Column(String(20), default="1234") # BỔ SUNG CỘT MÃ PIN
    face_image_url = Column(Text, nullable=True) # BỔ SUNG CỘT FACE_IMAGE_URL

class AlertLog(Base):
    __tablename__ = "alert_logs"

    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(String(20), nullable=True) # Liên kết với driver_id
    alert_type = Column(String(100), nullable=False)
    fatigue_score = Column(Integer)
    image_url = Column(Text, nullable=True)
    manager_note = Column(Text, nullable=True) # Ghi chú của quản lý
    status_resolution = Column(String(50), default="Chưa xử lý") # Trạng thái xử lý
    created_at = Column(DateTime, default=datetime.utcnow)

async def init_db():
    global engine, AsyncSessionLocal
    try:
        # Thử kết nối tới PostgreSQL
        async with engine.begin() as conn:
            # Tự động tạo bảng nếu chưa có
            await conn.run_sync(Base.metadata.create_all)
            # Self-healing scheme: Tự động thêm các cột camera_source, pin_code và face_image_url nếu chưa tồn tại
            try:
                if conn.dialect.name == "sqlite":
                    # SQLite không hỗ trợ IF NOT EXISTS trong ADD COLUMN trực tiếp.
                    try:
                        await conn.execute(text("ALTER TABLE drivers ADD COLUMN camera_source VARCHAR(100) DEFAULT 'Simulator';"))
                    except Exception as sqlite_err:
                        if "duplicate column name" not in str(sqlite_err).lower():
                            raise sqlite_err
                    try:
                        await conn.execute(text("ALTER TABLE drivers ADD COLUMN pin_code VARCHAR(20) DEFAULT '1234';"))
                    except Exception as sqlite_err:
                        if "duplicate column name" not in str(sqlite_err).lower():
                            raise sqlite_err
                    try:
                        await conn.execute(text("ALTER TABLE drivers ADD COLUMN face_image_url TEXT;"))
                    except Exception as sqlite_err:
                        if "duplicate column name" not in str(sqlite_err).lower():
                            raise sqlite_err
                else:
                    # Cú pháp chuẩn hỗ trợ cho PostgreSQL
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN IF NOT EXISTS camera_source VARCHAR(100) DEFAULT 'Simulator';"))
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN IF NOT EXISTS pin_code VARCHAR(20) DEFAULT '1234';"))
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN IF NOT EXISTS face_image_url TEXT;"))
            except Exception as e:
                logging.warning(f"⚠️ Không thể thực thi tự động cập nhật schema (ALTER TABLE): {e}")
        logging.info("✅ Database PostgreSQL initialized successfully.")
    except Exception as pg_err:
        logging.warning(f"⚠️ Không thể kết nối tới PostgreSQL ({pg_err}). Tự động chuyển sang cơ sở dữ liệu dự phòng SQLite...")
        fallback_url = "sqlite+aiosqlite:///./drowsiness_db.db"
        engine = create_async_engine(fallback_url, echo=False)
        AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            try:
                try:
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN camera_source VARCHAR(100) DEFAULT 'Simulator';"))
                except Exception as sqlite_err:
                    if "duplicate column name" not in str(sqlite_err).lower():
                        raise sqlite_err
                try:
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN pin_code VARCHAR(20) DEFAULT '1234';"))
                except Exception as sqlite_err:
                    if "duplicate column name" not in str(sqlite_err).lower():
                        raise sqlite_err
                try:
                    await conn.execute(text("ALTER TABLE drivers ADD COLUMN face_image_url TEXT;"))
                except Exception as sqlite_err:
                    if "duplicate column name" not in str(sqlite_err).lower():
                        raise sqlite_err
            except Exception as schema_err:
                logging.warning(f"⚠️ Không thể thực thi tự động cập nhật schema (SQLite): {schema_err}")
        logging.info("✅ Database dự phòng SQLite initialized successfully.")

    # Tự động thêm dữ liệu mẫu tài xế đã được tắt theo yêu cầu
    pass

def upload_to_cloudinary_sync(image_bytes: bytes, driver_id: str, alert_type: str) -> str:
    """Hàm upload đồng bộ, sẽ được bọc lại để chạy không chặn luồng."""
    if not CLOUDINARY_CLOUD_NAME:
        logging.warning("⚠️ Chưa cấu hình Cloudinary, bỏ qua upload ảnh.")
        return ""
    try:
        now = datetime.now()
        date_str = now.strftime("%d-%m-%Y")
        time_str = now.strftime("%H%M%S")
        
        folder_path = f"Aftermarket_Safety_Devices/{driver_id}/{date_str}/{alert_type}"
        public_id = f"{driver_id}_{alert_type}_{time_str}"
        
        # FIX: Ép kiểu bytes sang chuỗi Base64 chuẩn JPEG để tương thích
        # mọi phiên bản thư viện Cloudinary Python, tránh lỗi TypeError
        b64_image = f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode('utf-8')}"
        
        response = cloudinary.uploader.upload(
            b64_image,
            folder=folder_path,
            public_id=public_id,
            overwrite=True,
            resource_type="image",
            timeout=10
        )
        return response.get("secure_url", "")
    except Exception as e:
        logging.error(f"❌ Lỗi upload Cloudinary: {e}")
        return ""

def clean_filename_vietnamese(text: str) -> str:
    if not text:
        return ""
    import unicodedata
    import re
    text = unicodedata.normalize('NFD', text)
    text = "".join([c for c in text if not unicodedata.combining(c)])
    text = text.replace('đ', 'd').replace('Đ', 'D')
    cleaned = re.sub(r'[^a-zA-Z0-9_\s-]', '', text).strip()
    return re.sub(r'[\s-]+', '_', cleaned)

def upload_driver_face_to_cloudinary_sync(image_bytes: bytes, driver_id: str, driver_name: str) -> str:
    """Tải ảnh chụp khuôn mặt tài xế lên thư mục Aftermarket_Safety_Devices/Driver_Faces"""
    if not CLOUDINARY_CLOUD_NAME:
        logging.warning("⚠️ Chưa cấu hình Cloudinary, bỏ qua upload ảnh khuôn mặt tài xế.")
        return ""
    try:
        clean_name = clean_filename_vietnamese(driver_name)
        folder_path = "Aftermarket_Safety_Devices/Driver_Faces"
        public_id = f"face_{driver_id}_{clean_name}"
        
        b64_image = f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode('utf-8')}"
        
        response = cloudinary.uploader.upload(
            b64_image,
            folder=folder_path,
            public_id=public_id,
            overwrite=True,
            resource_type="image",
            timeout=15
        )
        url = response.get("secure_url", "")
        logging.info(f"📤 Đã tải ảnh khuôn mặt tài xế lên Cloudinary: {url}")
        return url
    except Exception as e:
        logging.error(f"❌ Lỗi upload ảnh khuôn mặt tài xế: {e}")
        return ""

async def log_critical_alert(driver_id: str, alert_type: str, fatigue_score: int, image_bytes: bytes = None):
    """Lưu cảnh báo vào DB và upload ảnh."""
    image_url = ""
    if image_bytes:
        # Đẩy việc upload ảnh sang một thread khác để không block event loop của FastAPI
        image_url = await asyncio.to_thread(upload_to_cloudinary_sync, image_bytes, driver_id, alert_type)

    async with AsyncSessionLocal() as session:
        new_log = AlertLog(
            driver_id=driver_id,
            alert_type=alert_type,
            fatigue_score=fatigue_score,
            image_url=image_url
        )
        session.add(new_log)
        try:
            await session.commit()
            await session.refresh(new_log)
            logging.info(f"💾 Lịch sử cảnh báo đã lưu DB: {alert_type} (Score: {fatigue_score})")
            return {
                "id": new_log.id,
                "driver_id": new_log.driver_id,
                "type": new_log.alert_type,
                "score": new_log.fatigue_score,
                "image": new_log.image_url,
                "time": new_log.created_at.strftime("%H:%M:%S %d/%m/%Y"),
                "note": new_log.manager_note,
                "status": new_log.status_resolution
            }
        except Exception as e:
            logging.error(f"❌ Lỗi lưu DB: {e}")
            await session.rollback()
            return None

def get_public_id_from_url(url: str) -> str:
    """Bóc tách public_id từ URL Cloudinary bao gồm cả thư mục cha và không kèm phần mở rộng."""
    try:
        if not url:
            return ""
        parts = url.split("/image/upload/")
        if len(parts) < 2:
            return ""
        # Bỏ qua phần version (e.g. v123456789)
        sub_parts = parts[1].split("/")
        if len(sub_parts) < 2:
            return ""
        public_id_with_ext = "/".join(sub_parts[1:])
        # Bỏ đuôi file (e.g. .jpg, .png)
        public_id = public_id_with_ext.rsplit(".", 1)[0]
        from urllib.parse import unquote
        return unquote(public_id)
    except Exception as e:
        logging.error(f"❌ Lỗi phân tích public_id từ URL Cloudinary: {e}")
        return ""

def delete_from_cloudinary_sync(public_id: str):
    """Gọi API Cloudinary đồng bộ để xóa ảnh."""
    if not CLOUDINARY_CLOUD_NAME or not public_id:
        return
    try:
        res = cloudinary.uploader.destroy(public_id)
        logging.info(f"🗑️ Đã xóa ảnh trên Cloudinary. Public ID: {public_id}. Kết quả: {res}")
    except Exception as e:
        logging.error(f"❌ Lỗi khi xóa ảnh trên Cloudinary: {e}")

async def delete_image_from_cloudinary(url: str):
    """Hàm bất tuần tự xóa ảnh trên Cloudinary dùng thread pool."""
    if not url:
        return
    public_id = get_public_id_from_url(url)
    if public_id:
        await asyncio.to_thread(delete_from_cloudinary_sync, public_id)


# ===== INTEGRATE QDRANT & DEEPFACE WITH MTCNN ALIGNMENT =====
COLLECTION_NAME = "driver_faces"
qdrant_client = None

try:
    # Thử kết nối Docker Qdrant trên port 6333 trước
    logging.info("🔄 Đang kết nối tới Qdrant Docker (localhost:6333)...")
    qdrant_client = QdrantClient(host="localhost", port=6333, timeout=5)
    # Lấy thông tin các collection để kiểm chứng kết nối thực tế
    qdrant_client.get_collections()
    logging.info("✅ Kết nối thành công tới Qdrant Server trên Docker (localhost:6333).")
except Exception as docker_err:
    logging.warning(f"⚠️ Không thể kết nối tới Qdrant Server trên Docker ({docker_err}). Tự động chuyển sang Qdrant cục bộ (path='./qdrant_faces_db')...")
    try:
        qdrant_client = QdrantClient(path="./qdrant_faces_db")
        logging.info("✅ Khởi tạo Qdrant Client lưu trữ cục bộ thành công.")
    except Exception as local_err:
        logging.error(f"❌ Lỗi nghiêm trọng khi khởi tạo Qdrant cục bộ: {local_err}")

# Tạo collection trên Qdrant nếu chưa có (FaceNet512 trả về vector kích thước 512)
if qdrant_client is not None:
    try:
        qdrant_client.get_collection(COLLECTION_NAME)
        logging.info(f"📁 Qdrant Collection '{COLLECTION_NAME}' đã tồn tại.")
    except Exception:
        try:
            qdrant_client.recreate_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=512, distance=Distance.COSINE),
            )
            logging.info(f"✅ Đã khởi tạo mới Qdrant Collection '{COLLECTION_NAME}' (512D, Cosine).")
        except Exception as create_err:
            logging.error(f"❌ Không thể tạo Collection trên Qdrant: {create_err}")


def warmup_deepface_model():
    """Khởi động ấm FaceNet512 + MTCNN để tránh lag lần quét Face ID đầu tiên.
    Gọi hàm này trong lifespan của FastAPI, ngay sau khi YOLO/MediaPipe warm-up."""
    if DeepFace is None:
        logging.warning("⚠️ Bỏ qua warm-up DeepFace vì thư viện chưa được cài.")
        return
    try:
        logging.info("🔥 Đang khởi động ấm FaceNet512 + MTCNN (DeepFace)...")
        # Dùng ảnh đen 160x160 (kích thước tối thiểu MTCNN chấp nhận)
        dummy_img = np.zeros((160, 160, 3), dtype=np.uint8)
        DeepFace.represent(
            img_path=dummy_img,
            model_name="Facenet512",
            detector_backend="mtcnn",
            enforce_detection=False,
            align=True
        )
        logging.info("✅ DeepFace FaceNet512 + MTCNN warm-up hoàn tất.")
    except Exception as e:
        logging.warning(f"⚠️ Không thể warm-up DeepFace (không ảnh hưởng chạy thực tế): {e}")


def extract_face_vector(img_array: np.ndarray):
    """Trích xuất 512 đặc trưng vector khuôn mặt dùng MTCNN Align + FaceNet512"""
    if DeepFace is None:
        logging.error("❌ DeepFace chưa được cài. Hãy cài: pip install deepface tf-keras tensorflow")
        return None
    try:
        # alignment=True kết hợp mtcnn sẽ xoay thẳng góc mặt của tài xế
        objs = DeepFace.represent(
            img_path=img_array,
            model_name="Facenet512",
            detector_backend="mtcnn",
            enforce_detection=False,
            align=True
        )
        if objs and len(objs) > 0:
            return objs[0]["embedding"]
    except Exception as e:
        logging.warning(f"⚠️ FaceNet/MTCNN không thể mã hóa khuôn mặt: {e}")
    return None


def register_face_to_qdrant(driver_id: str, embedding: list):
    """Lưu vector khuôn mặt của tài xế vào Qdrant"""
    if qdrant_client is None:
        logging.error("❌ Qdrant Client chưa được kết nối. Bỏ qua lưu trữ Vector.")
        return False
    try:
        point_id = str(uuid.uuid4())
        qdrant_client.upsert(
            collection_name=COLLECTION_NAME,
            points=[
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={"driver_id": driver_id}
                )
            ]
        )
        logging.info(f"📌 Đã lưu vector Face ID cho tài xế {driver_id} vào Qdrant thành công.")
        return True
    except Exception as e:
        logging.error(f"❌ Lỗi ghi vector Face ID tài xế vào Qdrant: {e}")
        return False


def search_face_in_qdrant(embedding: list, threshold: float = 0.75):
    """Tìm kiếm vector khuôn mặt khớp trong Qdrant. Trả về driver_id và độ tương đồng Cosine"""
    if qdrant_client is None:
        logging.error("❌ Qdrant Client chưa được kết nối. Bỏ qua đối sánh Vector.")
        return None, 0.0
    try:
        response = qdrant_client.query_points(
            collection_name=COLLECTION_NAME,
            query=embedding,
            limit=1
        )
        if response and hasattr(response, 'points') and len(response.points) > 0:
            best_match = response.points[0]
            if best_match.score >= threshold:
                driver_id = best_match.payload.get("driver_id")
                logging.info(f"🎯 Khớp khuôn mặt tài xế: {driver_id} (Score: {best_match.score:.2f})")
                return driver_id, best_match.score
    except Exception as e:
        logging.error(f"❌ Lỗi truy vấn so khớp trên Qdrant: {e}")
    return None, 0.0


def delete_face_from_qdrant(driver_id: str):
    """Xóa tất cả các vector của driver_id được lưu trữ trong Qdrant"""
    if qdrant_client is None:
        logging.error("❌ Qdrant Client chưa được kết nối. Bỏ qua yêu cầu xóa vector.")
        return False
    try:
        qdrant_client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="driver_id",
                        match=MatchValue(value=driver_id)
                    )
                ]
            )
        )
        logging.info(f"🗑️ Đã xóa sạch vector Face ID của tài xế {driver_id} trên Qdrant.")
        return True
    except Exception as e:
        logging.warning(f"⚠️ Lỗi khi xóa vector của tài xế {driver_id} trên Qdrant: {e}")
        return False

