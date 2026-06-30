## 🚀 HƯỚNG DẪN NHANH (QUICK START)

### ⏱️ 5 Bước Chạy Ứng Dụng

#### **Bước 1**: Mở PowerShell (Windows)

```powershell
# Press: Windows Key + X → Chọn PowerShell
```

#### **Bước 2**: Vào thư mục dự án

```powershell
cd "C:\Users\bdpha\OneDrive\Máy tính\i will win\Tiểu luận tốt nghiệp\Aftermarket Safety Devices"
```

#### **Bước 3**: Kích hoạt Virtual Environment

```powershell
.\drowsy_env\Scripts\Activate.ps1
```

> Nếu lỗi "Execution Policy", chạy:
>
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

#### **Bước 4**: Cài Dependencies (Lần Đầu Thôi)

```powershell
pip install -r requirements.txt
```

#### **Bước 5**: Chạy Ứng Dụng! 🎬

```powershell
.\run_app.ps1
```

Hoặc chạy trực tiếp:

```powershell
uvicorn main:app --reload --port 8005
```

Sau đó mở `http://localhost:8005/` và `http://localhost:8005/admin`.

---

## 📂 Những File Mới Được Tạo Ra

| File                 | Mô Tả                                      |
| -------------------- | ------------------------------------------ |
| **config.py**        | Tất cả tham số cấu hình (dễ dàng thay đổi) |
| **README.md**        | Hướng dẫn chi tiết (đọc lần đầu tiên)      |
| **requirements.txt** | ✅ Đã cập nhật với đầy đủ thư viện         |
| **main.py**          | ✅ Đã thêm error handling & logging        |

---

## ✅ Những Cải Thiện Đã Thực Hiện

### 1️⃣ **Config File (config.py)**

- ✅ Tất cả 60+ tham số tập trung ở một chỗ
- ✅ Có comment chi tiết mỗi tham số
- ✅ Dễ điều chỉnh mà không cần sửa code chính

### 2️⃣ **Error Handling**

```python
✅ Try-Except cho YOLO model load
✅ Kiểm tra camera trước khi dùng
✅ Verify file audio trước khi phát
✅ Logging chi tiết để debug
```

### 3️⃣ **Logging System**

```python
✅ File log: driver_drowsiness.log
✅ In log vừa lên Console vừa storage file
✅ Chi tiết lỗi, warning, info
```

### 4️⃣ **Requirements.txt**

- ✅ Đã thêm version specs (tránh incompatible)
- ✅ Thêm missing: torch, PyYAML, Pillow
- ✅ Dễ share & cài đặt lại

### 5️⃣ **README.md**

- ✅ 1000+ dòng, chi tiết toàn diện
- ✅ Hướng dẫn cài từng bước
- ✅ Giải quyết các lỗi thường gặp
- ✅ Mô tả hệ thống cảnh báo rõ ràng

---

## 🔧 Cách Sử Dụng Config

**Muốn thay đổi tham số?**

1. Mở `config.py` bằng VS Code
2. Tìm tham số muốn sửa (ví dụ: `PERCLOS_THRESHOLD = 20.0`)
3. Thay giá trị (ví dụ: `PERCLOS_THRESHOLD = 15.0` → nhạy hơn)
4. Lưu file (Ctrl+S)
5. Chạy `.\run_app.ps1` lại

**Ví dụ cụ thể**:

```python
# Trong config.py - Muốn cảnh báo sớm hơn?
PERCLOS_THRESHOLD = 15.0          # Từ 20 → 15 (cảnh báo sớm)
YOLO_CONF_THRESHOLD = 0.20        # Từ 0.25 → 0.20 (dễ phát hiện ngáp)
EAR_THRESHOLD = 0.20              # Từ 0.22 → 0.20 (nhạy hơn)
```

---

## 📊 Theo Dõi Logs

**Xem logs thời gian thực**:

```powershell
# PowerShell - Xem log file realtime
Get-Content "driver_drowsiness.log" -Tail 10 -Wait
```

**Hoặc** mở file `driver_drowsiness.log` bằng Notepad/VS Code để xem toàn bộ lịch sử

---

## 🎯 Tiếp Theo?

1. **Chạy thử** ứng dụng lần đầu (5 phút)
2. **Đọc README** để hiểu hệ thống (15 phút)
3. **Điều chỉnh config** theo nhu cầu (10 phút)
4. **Test lại** với config mới

---

## ❌ Nếu Gặp Lỗi?

| Lỗi                   | Giải Pháp                                           |
| --------------------- | --------------------------------------------------- |
| `ModuleNotFoundError` | `pip install -r requirements.txt`                   |
| Camera không mở       | Đóng Zoom/Discord, thử `CAMERA_INDEX = 1`           |
| File model không tìm  | Kiểm tra `best_1.pt` có trong thư mục chính         |
| Audio không phát      | Tạo thư mục `audio_alerts/`                         |
| PowerShell error      | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned` |

**Xem log file** để chi tiết lỗi:

```powershell
notepad driver_drowsiness.log
```

---

## 💡 Tips Hữu Ích

- **Tăng hiệu năng**: Tăng `YOLO_FRAME_SKIP` từ 3 → 5 (chạy YOLO ít hơn)
- **Giảm toàn bộ tham số**: Giảm `PERCLOS_THRESHOLD`, `EAR_THRESHOLD` → cảnh báo sớm hơn
- **Debug mode**: Cập nhật `DEBUG_MODE = True` trong config

---

**Chúc mừng! 🎉 Ứng dụng của bạn giờ đã sẵn sàng sử dụng!**

Bất kỳ câu hỏi nào, kiểm tra `README.md` hoặc xem `driver_drowsiness.log` 📖
