# 🚗 Hệ Thống Giám Sát & Cảnh Báo An Toàn Lái Xe Thời Gian Thực (Aftermarket Safety Devices)

Hệ thống hỗ trợ an toàn lái xe thông minh kết hợp giữa **Computer Vision**, **Học sâu (Deep Learning)** và **Kiến trúc IoT / Fleet Telemetry** thời gian thực. Hệ thống giúp phát hiện sớm các hiện tượng ngủ gật, mất tập trung, xác thực bảo mật tài xế bằng Face ID sinh trắc học và cung cấp trung tâm điều hành giám sát đội xe đa luồng kèm bản đồ định vị cứu hộ khẩn cấp SOS.

---

## 📋 Mục Lục
1. [🌟 Tính Năng Nổi Bật](#-tính-năng-nổi-bật)
2. [🏗️ Kiến Trúc Công Nghệ](#️-kiến-trúc-công-nghệ)
3. [💻 Yêu Cầu Hệ Thống](#-yêu-cầu-hệ-thống)
4. [⚡ Hướng Dẫn Cài Đặt & Chạy Nhanh](#-hướng-dẫn-cài-đặt--chạy-nhanh)
5. [📁 Cấu Trúc Thư Mục Dự Án](#-cấu-trúc-thư-mục-dự-án)
6. [📊 Các Chỉ Số Khoa Học Sử Dụng](#-các-chỉ-số-khoa-học-sử-dụng)
7. [🛡️ Xác Thực Bảo Mật (Face ID & PIN Code)](#️-xác-thực-bảo-mật-face-id--pin-code)
8. [🚨 Trung Tâm Điều Hành & Giám Sát Đội Xe (Admin Panel)](#-trung-tâm-điều-hành--giám-sát-đội-xe-admin-panel)
9. [🔧 Xử Lý Sự Cố Thường Gặp](#-xử-lý-sự-cố-thường-gặp)

---

## 🌟 Tính Năng Nổi Bật

### 1. Phân Tích Hành Vi Tài Xế Thời Gian Thực (AI Driver Monitoring)
* **Nhận diện nhắm mắt (Eye Aspect Ratio - EAR):** Phân tích 6 điểm mốc mí mắt 3D bằng MediaPipe Face Mesh để phát hiện chớp mắt hoặc nhắm mắt kéo dài.
* **Chỉ số mệt mỏi tích lũy (PERCLOS):** Theo dõi tỷ lệ phần trăm thời gian nhắm mắt trong cửa sổ trượt 60 giây theo tiêu chuẩn NHTSA.
* **Nhận diện hành vi ngáp (YOLOv8 Object Detection):** Mô hình YOLOv8 tùy chỉnh (`best_1.pt`) phát hiện chính xác dấu hiệu ngáp và tính toán tần suất ngáp trong 3 phút.
* **Ước lượng tư thế đầu 3D (3D Head Pose Estimation):** Tính toán góc gập đầu (Pitch) phát hiện ngủ gục và góc quay đầu sang hai bên (Yaw) phát hiện mất tập trung khi lái xe.
* **Cảnh báo âm thanh đa tầng:** Còi báo động tần số cao, file MP3 cảnh báo thực tế kết hợp phát âm thanh cảnh báo bằng giọng nói tiếng Việt (Web Speech API).

### 2. An Ninh Sinh Trắc Học & Chống Trộm (Biometric Face ID)
* **Xác thực khuôn mặt tài xế (Face ID):** Sử dụng DeepFace (FaceNet-512 + MTCNN Alignment) trích xuất vector 512 chiều và đối sánh độ tương đồng Cosine qua Qdrant Vector Database.
* **Mã PIN dự phòng (Anti-Theft Fallback):** Nếu quét khuôn mặt sai quá 3 lần, hệ thống tự động khóa an toàn và chuyển sang bàn phím số PIN 4 chữ số. Nếu nhập sai mã PIN, hệ thống kích hoạt chuông báo động xâm nhập trái phép và gửi cảnh báo đỏ về trung tâm.

### 3. Trung Tâm Giám Sát Đội Xe Tập Trung (Fleet Telemetry HUD)
* **Giao tiếp thời gian thực qua WebSocket:** Truyền tải dữ liệu trạng thái, chỉ số sinh trắc học và hình ảnh chụp bằng chứng vi phạm liên tục mà không bị nghẽn mạng.
* **Định vị & Bản đồ cứu hộ (GPS & Reverse Geocoding):** Giám sát vị trí xe trên bản đồ, tự động giải mã tọa độ thành địa chỉ tiếng Việt cụ thể thông qua OpenStreetMap Nominatim API.
* **Cơ chế Cứu nạn Khẩn cấp (SOS Alert System):** Tài xế có thể phát tín hiệu SOS khi gặp tai nạn, hỏng động cơ; trung tâm nhận thông báo còi hú, tự động mở định vị Google Maps và điều phối cứu hộ.
* **Lưu trữ đám mây Cloudinary:** Tự động chụp và lưu trữ ảnh vi phạm/tai nạn lên Cloudinary làm bằng chứng pháp lý.

---

## 🏗️ Kiến Trúc Công Nghệ

```
                                  [ CAMERA / WEBCAM ]
                                           │
                                           ▼
             ┌───────────────────────────────────────────────────────────┐
             │                  FASTAPI AI BACKEND (Python)              │
             │  • Multithreaded Video Capture (30 FPS)                   │
             │  • MediaPipe Face Mesh (468 3D Landmarks)                 │
             │  • YOLOv8 Deep Learning Detector (src/best_1.pt)          │
             │  • Head Pose Estimation (SolvePnP 3D Rotation)            │
             │  • DeepFace FaceNet512 + MTCNN Alignment                  │
             └──────────────┬─────────────────────────────┬──────────────┘
                            │                             │
               (Full-Duplex WebSocket)        (Async Database Engines)
                            │                             │
             ┌──────────────▼────────────┐  ┌─────────────▼──────────────┐
             │       WEB CLIENTS         │  │     DOCKER DATA CLUSTER    │
             │  • Driver HUD View (:8005)│  │  • PostgreSQL 15 (:5432)   │
             │  • Fleet Command (:8005)  │  │  • pgAdmin 4 (:5055)       │
             │  • HTML5 / Bootstrap 5    │  │  • Qdrant Vector DB (:6333)│
             │  • Chart.js Neon Graphics │  │  • Cloudinary Cloud Storage│
             └───────────────────────────┘  └────────────────────────────┘
```

---

## 💻 Yêu Cầu Hệ Thống

* **Hệ điều hành:** Windows 10 / Windows 11 (64-bit).
* **Phần cứng đề xuất:**
  * CPU: Intel Core i5 / AMD Ryzen 5 trở lên.
  * RAM: Tối thiểu 8GB (khuyến nghị 16GB).
  * Camera: Webcam USB ngoài hoặc Camera tích hợp laptop (độ phân giải ≥ 720p).
  * GPU: NVIDIA GPU hỗ trợ CUDA (tùy chọn - nếu không có, hệ thống tự động fallback sang CPU).
* **Phần mềm cần cài trước:**
  * **Python 3.10**: [Tải tại python.org](https://www.python.org/downloads/release/python-31011/) (Tích chọn *"Add Python to PATH"* khi cài đặt).
  * **Docker Desktop**: [Tải tại docker.com](https://www.docker.com/products/docker-desktop/) (để chạy cụm cơ sở dữ liệu PostgreSQL & Qdrant).
  * **Git**: [Tải tại git-scm.com](https://git-scm.com/).

---

## ⚡ Hướng Dẫn Cài Đặt & Chạy Nhanh

### Cách 1: Khởi động 1-Click tự động (Khuyên dùng)

1. Mở Docker Desktop trên máy tính.
2. Nhấp đúp chuột vào file:
   ```cmd
   Start_AftermarketSafety.bat
   ```
   File script sẽ tự động khởi động các container dữ liệu, bật máy chủ AI và tự động mở sẵn các trang điều khiển trên trình duyệt.
3. Khi kết thúc phiên làm việc, nhấp đúp file:
   ```cmd
   Stop_AftermarketSafety.bat
   ```

---

### Cách 2: Cài đặt và khởi chạy thủ công bằng dòng lệnh

#### Bước 1: Clone kho lưu trữ từ GitHub
```bash
git clone https://github.com/PhatYeager8823/AftermarketSafetyDevices.git
cd AftermarketSafetyDevices
```

#### Bước 2: Tạo và kích hoạt môi trường ảo Python
```powershell
# Tạo môi trường ảo
python -m venv drowsy_env

# Kích hoạt môi trường (Windows PowerShell)
.\drowsy_env\Scripts\Activate.ps1
```
*(Nếu PowerShell báo lỗi Execution Policy, chạy `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

#### Bước 3: Cài đặt các thư viện phụ thuộc
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

#### Bước 4: Khởi động hạ tầng cơ sở dữ liệu với Docker
```powershell
docker compose up -d
```
Lệnh này sẽ kích hoạt 3 container:
* **PostgreSQL** (`localhost:5432`): Lưu trữ dữ liệu tài xế và lịch sử vi phạm.
* **pgAdmin 4** (`localhost:5055`): Quản lý cơ sở dữ liệu (User: `admin@admin.com`, Pass: `admin`).
* **Qdrant Vector DB** (`localhost:6333`): Lưu trữ vector sinh trắc học Face ID.

#### Bước 5: Cấu hình biến môi trường (Tùy chọn)
Sao chép file mẫu:
```powershell
copy .env.example .env
```
*(Nếu muốn sử dụng tính năng tự động upload ảnh bằng chứng vi phạm lên đám mây, hãy điền thông tin tài khoản Cloudinary vào file `.env`)*

#### Bước 6: Khởi chạy máy chủ AI
```powershell
# Khởi chạy bằng script PowerShell
.\run_app.ps1

# Hoặc khởi chạy trực tiếp với Uvicorn
uvicorn src.main:app --reload --port 8005
```

Truy cập hệ thống trên trình duyệt:
* **Giao diện Tài xế (Driver HUD):** `http://localhost:8005/`
* **Trung tâm Điều hành (Fleet Admin):** `http://localhost:8005/admin`
* **Quản trị SQL (pgAdmin):** `http://localhost:5055`
* **Quản trị Vector (Qdrant Dashboard):** `http://localhost:6333/dashboard`

---

## 📁 Cấu Trúc Thư Mục Dự Án

```
AftermarketSafetyDevices/
│
├── .vscode/                     # Cấu hình IDE VS Code (tự động chọn Python interpreter)
│   └── settings.json
│
├── src/                         # Mã nguồn cốt lõi của hệ thống
│   ├── best_1.pt                # 🤖 Mô hình học sâu YOLOv8 nhận diện ngáp/mất tập trung
│   ├── config.py                # ⚙️ Toàn bộ tham số cấu hình hệ thống & thuật toán
│   ├── database.py              # 💾 Tích hợp PostgreSQL, Qdrant Vector & Cloudinary
│   ├── main.py                  # 🚀 Ứng dụng FastAPI, xử lý Computer Vision & WebSocket
│   ├── reset_alerts.py          # 🧹 Script dọn dẹp lịch sử vi phạm và reset bộ đếm ID
│   ├── select_camera.py         # 🎥 Công cụ quét và chuyển đổi cổng camera vật lý trực quan
│   ├── user_config.json         # 💾 File lưu cấu hình động của người dùng
│   └── Nhạc Chuông ... .mp3     # 🔊 File âm thanh còi cảnh báo thực tế
│
├── templates/                   # Giao diện Web hiện đại (Cyberpunk Dark HUD)
│   ├── admin.html               # 🖥️ Trung tâm điều hành hạm đội xe đa luồng
│   └── index.html               # 🚗 Màn hình buồng lái tài xế (Driver HUD)
│
├── .env.example                 # Mẫu cấu hình biến môi trường
├── .gitignore                   # Cấu hình bỏ qua các file rác / file tạm
├── docker-compose.yml           # Khởi tạo cụm PostgreSQL + pgAdmin + Qdrant
├── requirements.txt             # Danh sách thư viện Python cần thiết
├── run_app.ps1                  # Script khởi động server nhanh qua PowerShell
├── servers.json                 # Cấu hình tự động kết nối PostgreSQL cho pgAdmin
├── Start_AftermarketSafety.bat  # ⚡ Khởi động toàn diện hệ thống với 1 click
├── Stop_AftermarketSafety.bat   # 🛑 Dừng toàn bộ server và container
├── QUICKSTART.md                # Hướng dẫn nhanh cho người mới bắt đầu
└── README.md                    # Tài liệu hướng dẫn đầy đủ này
```

---

## 📊 Các Chỉ Số Khoa Học Sử Dụng

### 1. Chỉ số EAR (Eye Aspect Ratio)
Đo khoảng cách tỷ lệ mí mắt trên và mí mắt dưới so với chiều ngang của mắt:
$$\text{EAR} = \frac{\|p_2 - p_6\| + \|p_3 - p_5\|}{2 \cdot \|p_1 - p_4\|}$$
* **Ngưỡng nhắm mắt:** $\text{EAR} < 0.22$.

### 2. Chỉ số PERCLOS (Percentage of Eye Closure)
Tỷ lệ thời gian mắt nhắm (EAR < 0.22) trong 60 giây:
* **Mệt mỏi (Drowsy):** $\text{PERCLOS} > 20\%$.
* **Nguy hiểm (Critical):** $\text{PERCLOS} > 30\%$.

### 3. Ước lượng tư thế đầu 3D (Head Pose)
* **Góc Pitch (Gật đầu):** Nhận diện tài xế gục đầu khi ngủ gật ($> 20^\circ$).
* **Góc Yaw (Quay đầu):** Nhận diện tài xế quay đầu nhìn sang bên, không tập trung vào đường ($> 25^\circ$ quá 2 giây).

---

## 🛡️ Xác Thực Bảo Mật (Face ID & PIN Code)

1. Khi tài xế bước lên xe và mở giao diện HUD, camera sẽ quét khuôn mặt sinh trắc học.
2. Mô hình MTCNN căn chỉnh khuôn mặt và FaceNet-512 trích xuất vector đặc trưng.
3. Hệ thống đối sánh vector với cơ sở dữ liệu khuôn mặt trong **Qdrant**:
   * Nếu điểm tương đồng Cosine $\ge 0.75$: **Mở khóa thành công**, đồng bộ hồ sơ tài xế lên hệ thống.
   * Nếu quét sai 3 lần liên tiếp: **Khóa an toàn** và chuyển sang màn hình nhập **mã PIN**.
   * Mã PIN mặc định: **`1234`**. Nhập sai mã PIN sẽ kích hoạt còi hú báo động và cảnh báo đột nhập về máy chủ trung tâm.

---

## 🚨 Trung Tâm Điều Hành & Giám Sát Đội Xe (Admin Panel)

* **Dashboard giám sát live:** Hiển thị thẻ trạng thái từng tài xế (Bình thường, Buồn ngủ, Nguy hiểm, Cần cứu hộ SOS).
* **Bản đồ định vị GPS:** Tra cứu vị trí chính xác của từng phương tiện thông qua OpenStreetMap.
* **Quản lý danh sách tài xế (CRUD):** Thêm tài xế mới, chụp ảnh Face ID trực tiếp qua webcam trình duyệt, chỉnh sửa và xóa tài xế.
* **Cấu hình tham số AI từ xa:** Thanh trượt điều chỉnh độ nhạy EAR, thời gian nhắm mắt, góc quay đầu trực tiếp tới luồng AI mà không cần khởi động lại máy chủ.

---

## 🔧 Xử Lý Sự Cố Thường Gặp

| Lỗi | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| **`Cannot open camera index 0 / 2`** | Camera bị ứng dụng khác chiếm dụng hoặc Windows gán chỉ số khác | Tắt Zoom/Teams/Discord. Chạy lệnh `python src/select_camera.py` để xem thử hình ảnh và nhấn phím `N` để đổi camera, nhấn phím `S` để lưu cấu hình. |
| **`Lỗi kết nối cơ sở dữ liệu`** | Docker chưa được khởi chạy | Đảm bảo Docker Desktop đang chạy và thực hiện lệnh `docker compose up -d`. |
| **`Không tải được ảnh lên Cloudinary`** | Chưa nhập API Key trong file `.env` | Kiểm tra file `.env`, điền đúng Cloud Name, API Key và API Secret từ bảng điều khiển Cloudinary. Nếu để trống, hệ thống vẫn hoạt động bình thường với cơ sở dữ liệu cục bộ. |
| **`Gạch đỏ báo lỗi import trong VS Code`** | VS Code dùng sai Python Interpreter | Nhấn `Ctrl + Shift + P` gõ `Python: Select Interpreter` và chọn đường dẫn `.\drowsy_env\Scripts\python.exe`. |

---

## 📜 Bản Quyền & Giấy Phép

Dự án được xây dựng phục vụ nghiên cứu Tiểu luận / Đồ án tốt nghiệp chuyên ngành Công nghệ Thông tin & Khoa học Dữ liệu.
Mọi thắc mắc hoặc yêu cầu hỗ trợ, vui lòng tạo Issue trên kho lưu trữ GitHub.
