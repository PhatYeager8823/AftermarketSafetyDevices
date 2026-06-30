# 🚗 Driver Drowsiness Detection System (DDDS)

Hệ thống phát hiện buồn ngủ khi lái xe sử dụng **AI/Deep Learning** kết hợp với **Computer Vision**. Ứng dụng giám sát tình trạng của tài xế trong thời gian thực và cảnh báo khi phát hiện nguy hiểm.

---

## 📋 Mục Lục

- [✨ Tính Năng Chính](#-tính-năng-chính)
- [🔧 Yêu Cầu Hệ Thống](#-yêu-cầu-hệ-thống)
- [📥 Cài Đặt](#-cài-đặt)
- [▶️ Chạy Ứng Dụng](#-chạy-ứng-dụng)
- [⚙️ Cấu Hình](#-cấu-hình)
- [📊 Các Tham Số Chính](#-các-tham-số-chính)
- [🎯 Hệ Thống Cảnh Báo](#-hệ-thống-cảnh-báo)
- [🐛 Xử Lý Lỗi](#-xử-lý-lỗi)
- [📁 Cấu Trúc Thư Mục](#-cấu-trúc-thư-mục)
- [📝 Ghi Chú](#-ghi-chú)

---

## ✨ Tính Năng Chính

### 🎯 Ba Phương Pháp Phát Hiện Buồn Ngủ:

1. **👁️ Eye Aspect Ratio (EAR) - Phân Tích Mắt**
   - Tính toán khoảng cách giữa các điểm landmark mắt
   - Phát hiện khi mắt nhắm (EAR < 0.22)
   - Sử dụng MediaPipe Face Mesh

2. **😴 PERCLOS (Percentage Eye Closure Over Time)**
   - Theo dõi tỷ lệ thời gian mắt nhắm trong 60 giây
   - Cảnh báo DROWSY nếu PERCLOS > 20%
   - Cảnh báo CRITICAL nếu PERCLOS > 30%

3. **😁 Yawn Detection with YOLO**
   - Sử dụng mô hình YOLO để phát hiện ngáp
   - Đếm số lần ngáp trong 3 phút
   - Cảnh báo nếu ≥3 cái ngáp trong 3 phút

4. **🤔 Head Pose Estimation (3D)**
   - Tính góc cúi đầu (Pitch) để phát hiện gật gù
   - Tính góc quay đầu (Yaw) để phát hiện mất tập trung
   - Sử dụng SolvePnP và MediaPipe landmarks

---

## 🔧 Yêu Cầu Hệ Thống

### Hardware (Phần cứng)

- **CPU**: Intel Core i5 trở lên (hoặc tương đương)
- **RAM**: Tối thiểu 4GB
- **Camera**: Webcam với độ phân giải ≥ 720p
- **GPU** (Tùy chọn): NVIDIA GPU với CUDA hỗ trợ YOLO (tăng tốc)

### Software (Phần mềm)

- **OS**: Windows 10/11
- **Python**: 3.8 - 3.11
- **Git** (để clone repo)

---

## 📥 Cài Đặt

### Bước 1: Clone hoặc Download Dự Án

```bash
# Nếu dùng Git
git clone <repository-url>
cd "Aftermarket Safety Devices"

# Hoặc download ZIP và giải nén
```

### Bước 2: Tạo Virtual Environment

```powershell
# Sử dụng venv (có sẵn trong Python)
python -m venv drowsy_env

# Kích hoạt virtual environment
.\drowsy_env\Scripts\Activate.ps1
```

> **Lưu ý**: Nếu gặp lỗi PowerShell Execution Policy, chạy:
>
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### Bước 3: Cài Đặt Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Thời gian**: ~5-10 phút (phụ thuộc vào internet)

### Bước 4: Xác Thực Cài Đặt

```python
# Kiểm tra xem các thư viện đã cài đúng không
python -c "import cv2, mediapipe, ultralytics; print('✅ Mọi thư viện đã cài!'); print(f'OpenCV: {cv2.__version__}'); from ultralytics import YOLO; print(f'YOLO: OK')"
```

---

## ▶️ Chạy Ứng Dụng

### Khởi Động Ứng Dụng

```bash
# Đảm bảo virtual environment đã được kích hoạt
uvicorn main:app --reload --port 8005

# Hoặc dùng script có sẵn trên Windows
.\run_app.ps1
```

Sau khi server chạy, mở:

- Driver HUD: `http://localhost:8005/`
- Admin Dashboard: `http://localhost:8005/admin`

### Output Trên Màn Hình

**Góc Trên Trái** hiển thị các thông số:

- **FPS**: Số khung hình/giây (chuẩn ≥ 20 FPS)
- **PERCLOS**: Tỷ lệ mắt nhắm (%)
  - ✅ Xanh: < 20% (Bình thường)
  - 🟠 Cam: > 20% (Buồn ngủ)
  - 🔴 Đỏ: > 30% (Nguy hiểm)
- **Yawns (3m)**: Số ngáp trong 3 phút
- **Pitch/Yaw**: Góc cúi/quay đầu (độ)

**Khung Video**:

- 🟢 Khung xanh: Bình thường
- 🟡 Khung vàng: DISTRACTED (mất tập trung)
- 🟠 Khung cam: DROWSY (buồn ngủ)
- 🔴 Khung đỏ: CRITICAL (nguy cấp)

---

## ⚙️ Cấu Hình

### File `config.py` - Tùy Chỉnh Tham Số

Mở `config.py` và điều chỉnh theo nhu cầu:

```python
# Ví dụ: Tăng độ nhạy phát hiện ngáp
YOLO_CONF_THRESHOLD = 0.20  # Giảm từ 0.25 → dễ phát hiện hơn

# Hoặc thay đổi ngưỡng PERCLOS
PERCLOS_THRESHOLD = 15.0  # Cảnh báo sớm hơn
```

### Các Phần Chính Trong `config.py`:

| Phần              | Mục Đích                                 |
| ----------------- | ---------------------------------------- |
| **PATHS**         | Đường dẫn models, audio files            |
| **CAMERA**        | Cấu hình camera (index, resolution)      |
| **EYE_DETECTION** | Hai ngưỡng EAR, chi số landmarks         |
| **HEAD_POSE**     | 3D model khuôn mặt, camera matrix        |
| **THRESHOLDS**    | Ngưỡng cảnh báo (PERCLOS, Pitch, Yaw...) |
| **AUDIO**         | Cooldown âm thanh, volume                |
| **OPTIMIZATION**  | Frame skip, buffer size                  |

---

## 📊 Các Tham Số Chính

### 👁️ Eye Detection

```python
EAR_THRESHOLD = 0.22          # Ngưỡng nhắm mắt
```

### 📊 PERCLOS

```python
PERCLOS_TIME_WINDOW = 60      # Cửa sổ 60s
PERCLOS_THRESHOLD = 20.0      # Cảnh báo khi > 20%
```

### 😴 Yawn

```python
MIN_YAWN_DURATION = 0.8       # Ngáp phải ≥ 0.8s
MIN_YAWN_GAP = 3.0            # Cách nhau tối thiểu 3s
YAWN_WARNING_THRESHOLD = 3    # Cảnh báo nếu ≥ 3 ngáp/3 phút
```

### 🤔 Head Pose

```python
PITCH_DROWSY_THRESHOLD = 1.5  # Gật nhẹ (giây)
PITCH_CRITICAL_THRESHOLD = 3.0  # Gật lâu (giây)
YAW_ANGLE_THRESHOLD = 25      # Quay >25 độ = mất tập trung
YAW_TIME_THRESHOLD = 2.0      # Quay > 2 giây = DISTRACTED
```

### 🔊 Audio Alert

```python
ALERT_COOLDOWN = 8.0          # Chờ 8s trước khi hú lại
```

---

## 🎯 Hệ Thống Cảnh Báo (Decision Tree)

### Mức Độ 1: NORMAL (Bình Thường) ✅

- Mắt mở, không quay đầu, không ngáp

### Mức Độ 2: DROWSY (Buồn Ngủ) 🟠 [Cảnh báo cam]

**Kích hoạt khi**:

- PERCLOS > 20%, HOẶC
- Gật nhẹ (Pitch > 1.5s) + PERCLOS > 15%, HOẶC
- ≥ 3 ngáp + PERCLOS > 15%

### Mức Độ 3: DISTRACTED (Mất Tập Trung) 🟡 [Cảnh báo vàng]

**Kích hoạt khi**:

- Quay đầu quá lâu (Yaw > 2 giây)

### Mức Độ 4: CRITICAL (Nguy Cấp) 🔴 [Cảnh báo đỏ]

**Kích hoạt khi**:

- PERCLOS > 30%, HOẶC
- Gật lâu (Pitch > 3s) + PERCLOS > 25%, HOẶC
- PERCLOS > 30% + ≥ 2 ngáp, HOẶC
- Quay đầu + Mắt nhắm kéo dài

---

## 🐛 Xử Lý Lỗi

### Lỗi 1: "Không tìm thấy file model"

```
❌ Không tìm thấy file model: best_1.pt
```

**Giải pháp**:

- Đảm bảo `best_1.pt` có trong thư mục chính
- Kiểm tra file có bị rename hay không

### Lỗi 2: "Không thể mở camera"

```
❌ Không thể khởi tạo camera: Cannot open camera
```

**Giải pháp**:

- Kiểm tra camera đã kết nối (USB hoặc built-in)
- Đóng các ứng dụng khác dùng camera (Zoom, Discord, etc.)
- Thử mengubah `CAMERA_INDEX` trong `config.py` từ 0 → 1 → 2
- Khởi động lại camera/máy tính

### Lỗi 3: "Không upload được ảnh Cloudinary"

```
⚠️ Chưa cấu hình Cloudinary, bỏ qua upload ảnh.
```

**Giải pháp**:

- Copy `.env.example` thành `.env`
- Điền `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
- Chạy lại `.\run_app.ps1`

### Lỗi 4: "Module 'X' không tìm thấy"

```
ModuleNotFoundError: No module named 'ultralytics'
```

**Giải pháp**:

```bash
pip install ultralytics torch
pip install -r requirements.txt --force-reinstall
```

### Lỗi 5: "Execution Policy"

```
PowerShell script cannot be loaded
```

**Giải pháp**:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## 📁 Cấu Trúc Thư Mục

```
Aftermarket Safety Devices/
├── main.py                      # 🎯 FastAPI app chính
├── config.py                    # ⚙️ Tất cả tham số cấu hình
├── database.py                  # 💾 PostgreSQL + Cloudinary helpers
├── templates/                   # 🖥️ Driver HUD và Admin Dashboard
├── collect_data.py              # 📊 Script thu thập dữ liệu training
├── test_yawn_mediapipe.py       # 🧪 Test MediaPipe landmarks
│
├── best_1.pt                    # 🤖 Model YOLO đã train
├── best_2.pt                    # 🤖 Model YOLO backup
│
├── requirements.txt             # 📦 Danh sách dependencies
├── README.md                    # 📖 File này
│
├── audio_alerts/                # 🔊 Thư mục âm thanh cảnh báo (tạo thêm)
│   ├── bao_dong_gap.wav        # Báo động gấp
│   ├── nhac_nho_nhin_duong.wav # Nhắc nhở nhìn đường
│   └── canh_bao_met_moi.wav    # Cảnh báo mệt mỏi
│
├── drowsy_env/                  # 🐍 Virtual environment
│   ├── Scripts/
│   │   └── Activate.ps1         # Kích hoạt env (PowerShell)
│   ├── Lib/                     # Thư viện Python
│   └── ...
│
└── driver_drowsiness.log        # 📝 Log file output (tạo tự động)
```

---

## 📝 Ghi Chú

### 🎯 Để Hệ Thống Hoạt động Tốt Nhất:

1. **Điều Kiện Ánh Sáng**
   - Ánh sáng tốt, không quá sáng, không quá tối
   - Tránh backlit (ánh sáng từ phía sau)

2. **Vị Trí Camera**
   - Để camera cân bằng với mặt
   - Khoảng cách 40-60cm từ khuôn mặt

3. **Trang Phục & Phụ Kiện**
   - Tránh kính râm, mặt nạ, tóc che mắt
   - Trang điểm không ảnh hưởng (bình thường)

4. **Calibration (Nếu Cần)**
   - Chạy ứng dụng vài phút để model "quen" với bạn
   - Các thông số sẽ chính xác hơn theo thời gian

5. **Hiệu Năng**
   - Tăng `YOLO_FRAME_SKIP` nếu FPS quá thấp
   - Giảm resolution nếu cần
   - Tắt `SHOW_FPS` để tiết kiệm CPU

### ⚠️ Lưu Ý Pháp Lý

- Chỉ sử dụng trong phương tiện của bạn
- Tuân thủ luật bảo vệ quyền riêng tư khi áp dụng

### 🚀 Cải Thiện Trong Tương Lai

- [ ] Cập nhật mô hình YOLO lên phiên bản mới
- [ ] Thêm logging chi tiết (CSV export)
- [ ] Giao diện GUI tương tác
- [ ] Hỗ trợ GPU acceleration

---

## 📞 Liên Hệ & Hỗ Trợ

**Tài Liệu Tham Khảo**:

- [OpenCV Documentation](https://docs.opencv.org/)
- [MediaPipe Solutions](https://mediapipe.dev/)
- [Ultralytics YOLO](https://docs.ultralytics.com/)

**Vấn Đề Gặp Phải?**

- Kiểm tra file `driver_drowsiness.log` để xem chi tiết lỗi
- Đảm bảo tất cả dependencies đã cài: `pip list`
- Thử restart ứng dụng

---

**Phiên Bản**: 1.0  
**Cập Nhật Lần Cuối**: March 2026  
**Tác Giả**: Dự Án Tốt Nghiệp - Aftermarket Safety Devices

---

> 🎯 **Lời Cuối**: Hệ thống này giúp bạn phát hiện sớm dấu hiệu buồn ngủ, nhưng không thay thế được sự cảnh thức của con người. Luôn lái xe an toàn và tuân thủ luật giao thông! 🚗💙
