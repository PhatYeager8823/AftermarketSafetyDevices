# 🚀 HƯỚNG DẪN KHỞI ĐỘNG NHANH (QUICK START)

Tài liệu này giúp bạn hoặc đồng đội cài đặt và chạy toàn bộ hệ thống **Aftermarket Safety Devices** từ GitHub về máy tính chỉ trong 5 - 10 phút.

---

## ⚡ CÁCH 1: KHỞI CHẠY 1-CLICK TỰ ĐỘNG (KHUYÊN DÙNG)

Dự án đã tích hợp sẵn kịch bản khởi động tự động toàn diện:

1. Đảm bảo máy tính đã cài đặt **Docker Desktop** và **Python 3.10**.
2. Nhấp đúp chuột vào file:
   ```cmd
   Start_AftermarketSafety.bat
   ```
3. Hệ thống sẽ tự động:
   - Khởi động Docker Desktop & kích hoạt 3 container (`PostgreSQL`, `pgAdmin`, `Qdrant`).
   - Kích hoạt môi trường ảo Python và khởi chạy Backend AI FastAPI trên cổng `8005`.
   - Tự động mở 4 tab trình duyệt Chrome:
     - Giao diện tài xế (HUD Driver): `http://localhost:8005/`
     - Trung tâm giám sát đội xe (Fleet Admin): `http://localhost:8005/admin`
     - Quản trị CSDL (pgAdmin 4): `http://localhost:5055`
     - Vector Database Console (Qdrant Dashboard): `http://localhost:6333/dashboard`

Để dừng toàn bộ hệ thống sau ca làm việc, chỉ cần nhấp đúp file:
```cmd
Stop_AftermarketSafety.bat
```

---

## 🛠️ CÁCH 2: CÀI ĐẶT & CHẠY THỦ CÔNG TỪNG BƯỚC

### Bước 1: Clone mã nguồn từ GitHub
```bash
git clone https://github.com/PhatYeager8823/AftermarketSafetyDevices.git
cd AftermarketSafetyDevices
```

### Bước 2: Tạo & Kích hoạt Môi trường ảo (Virtual Environment)
```powershell
# Tạo môi trường ảo với Python 3.10
python -m venv drowsy_env

# Kích hoạt môi trường trên Windows PowerShell
.\drowsy_env\Scripts\Activate.ps1
```
*(Nếu gặp lỗi PowerShell Execution Policy, chạy lệnh sau rồi kích hoạt lại:)*
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Bước 3: Cài đặt các thư viện phụ thuộc
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Bước 4: Khởi động Hạ tầng Dữ liệu với Docker
Khởi động Docker Desktop trên máy, sau đó mở terminal tại thư mục dự án và chạy:
```powershell
docker compose up -d
```
Lệnh này sẽ tải và chạy ngầm 3 dịch vụ:
- **PostgreSQL 15** (`localhost:5432`): Lưu trữ hồ sơ tài xế và lịch sử vi phạm.
- **pgAdmin 4** (`localhost:5055`): Giao diện quản lý CSDL trực quan.
- **Qdrant Vector DB** (`localhost:6333`): Lưu trữ và tìm kiếm vector khuôn mặt Face ID 512 chiều.

### Bước 5: Khởi chạy Máy chủ AI (FastAPI & Computer Vision)
```powershell
# Cách 1: Dùng script PowerShell có sẵn
.\run_app.ps1

# Cách 2: Chạy trực tiếp qua Uvicorn
uvicorn src.main:app --reload --port 8005
```

---

## 🌐 CÁC ĐỊA CHỈ TRUY CẬP HỆ THỐNG

| Dịch vụ | Địa chỉ URL | Tài khoản mặc định |
| :--- | :--- | :--- |
| **Giao diện Tài xế (HUD)** | `http://localhost:8005/` | Nhận diện khuôn mặt hoặc PIN: `1234` |
| **Trung tâm Điều hành (Admin)** | `http://localhost:8005/admin` | Truy cập trực tiếp |
| **pgAdmin 4 (Quản trị SQL)** | `http://localhost:5055` | Email: `admin@admin.com` / Pass: `admin` |
| **Qdrant Vector Console** | `http://localhost:6333/dashboard` | Không cần mật khẩu |

---

## 🔧 KHẮC PHỤC CÁC SỰ CỐ PHỔ BIẾN

| Hiện tượng | Nguyên nhân | Cách xử lý |
| :--- | :--- | :--- |
| `Cannot open camera / index 0, 2` | Camera đang bị phần mềm khác chiếm dụng hoặc sai chỉ số | Tắt Zoom/Teams/Discord; chạy script `python src\select_camera.py` để xem trực tiếp và chọn camera phù hợp. |
| `Lỗi kết nối CSDL PostgreSQL` | Docker Desktop chưa được bật | Mở Docker Desktop và chạy `docker compose up -d`. |
| `Lỗi nhận diện khuôn mặt Face ID` | Model DeepFace đang nạp lần đầu | Hệ thống cần 15 - 30 giây trong lần đầu để tải trọng số mạng Facenet512 và MTCNN. Có thể nhập mã PIN `1234` để mở khóa ngay. |
| `Bị báo gạch đỏ trong VS Code` | IDE chưa nhận diện đúng Virtualenv | Nhấn `Ctrl + Shift + P` → gõ `Python: Select Interpreter` → chọn đường dẫn `.\drowsy_env\Scripts\python.exe`. |
