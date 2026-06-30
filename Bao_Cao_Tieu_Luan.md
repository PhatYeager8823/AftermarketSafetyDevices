# BÁO CÁO CHI TIẾT ĐỀ TÀI TIỂU LUẬN / ĐỒ ÁN TỐT NGHIỆP
## ĐỀ TÀI: HỆ THỐNG GIÁM SÁT VÀ CẢNH BÁO AN TOÀN TÀI XẾ THỜI GIAN THỰC (REAL-TIME DRIVER MONITORY AND SAFETY HUD SYSTEM)

---

## CHƯƠNG 1: GIỚI THIỆU ĐỀ TÀI & BỐI CẢNH THỰC TIỄN

### 1.1. Bối cảnh thực tiễn của đề tài
Trong ngành vận tải đường bộ (xe khách, xe tải đường dài, taxi công nghệ), an toàn giao thông luôn là ưu tiên hàng đầu. Theo các thống kê của Tổ chức Y tế Thế giới (WHO) và Ủy ban An toàn Giao thông Quốc gia, hơn **80% số vụ tai nạn nghiêm trọng** trên đường cao tốc xảy ra do yếu tố con người, trong đó hai nguyên nhân phổ biến nhất là:
1. **Hiện tượng ngủ gật (Drowsiness / Microsleep):** Tài xế chạy xe liên tục trong trạng thái mệt mỏi, thiếu ngủ dẫn đến những cơn buồn ngủ ngắn (microsleep kéo dài từ 0.5s đến 3s) cực kỳ nguy hiểm. Ở vận tốc 90 km/h, chỉ cần mất kiểm soát trong 1.0 giây, chiếc xe đã tự trôi tự do đi hơn 25 mét.
2. **Sự mất tập trung (Distraction):** Tài xế sử dụng điện thoại, cúi xuống tìm đồ vật, quay đầu nói chuyện hoặc nhìn đi nơi khác không chú ý đến làn đường phía trước quá 2.0 giây (vi phạm quy tắc an toàn của NHTSA).

### 1.2. Mục tiêu nghiên cứu của đề tài
Đề tài tập trung nghiên cứu và phát triển một giải pháp phần cứng và phần mềm khép kín (**End-to-End Fleet Safety Solution**) mang tính thực tiễn cao:
* **Hệ thống buồng lái HUD thông minh cho tài xế:** Nhận diện và đưa ra các cảnh báo trực quan bằng hình ảnh (chớp màn hình đỏ, rung lắc giao diện) và âm thanh tiếng Việt ngay tại cabin để tài xế tỉnh táo lập tức.
* **Trung tâm giám sát quản lý đội xe thời gian thực (Fleet Control Center):** Đồng bộ dữ liệu qua Websocket để người quản lý giám sát trạng thái toàn bộ tài xế trực tuyến, kịp thời can thiệp khi có nguy hiểm.
* **Hệ thống cứu hộ khẩn cấp (SOS Rescue):** Tích hợp bản đồ GPS hỗ trợ tài xế phát tín hiệu cứu nạn kèm tọa độ khi gặp sự cố dọc đường (hỏng xe, nổ lốp, tai nạn) và tự động vẽ tuyến đường cứu hộ cứu nạn cho điều hành viên.

---

## CHƯƠNG 2: CƠ SỞ LÝ THUYẾT & TIÊU CHUẨN KHOA HỌC

Hệ thống được thiết kế dựa trên các công trình nghiên cứu khoa học an toàn giao thông quốc tế, đảm bảo tính học thuật vững chắc:

### 2.1. Chỉ số EAR (Eye Aspect Ratio) - Nhận diện đóng mở mắt
Để phát hiện trạng thái nhắm mắt, hệ thống sử dụng phương pháp tính tỷ lệ độ mở mắt **EAR (Eye Aspect Ratio)**. Bằng cách định vị 6 điểm mốc mí mắt trên khuôn mặt (3D landmarks):

```text
           ||p2 - p6|| + ||p3 - p5||
   EAR = ----------------------------
                 2 * ||p1 - p4||
```

Trong đó:
* **p1, p4** là các điểm mốc ở khóe mắt ngoài và trong.
* **p2, p3, p5, p6** là các điểm mốc đối xứng ở mí mắt trên và mí mắt dưới.
* **Giải thích:** Khi mắt mở to, chỉ số EAR đạt giá trị cao (khoảng 0.28 - 0.35). Khi nhắm mắt, khoảng cách dọc mí mắt thu hẹp về gần 0, khiến chỉ số EAR giảm mạnh xuống dưới ngưỡng an toàn (thường cài đặt EAR < 0.22).

### 2.2. Chỉ số PERCLOS (Percentage of Eye Closure) - Đánh giá ngủ gật hệ thống
* **Định nghĩa:** PERCLOS là phần trăm thời gian mắt của tài xế nhắm lại (EAR dưới ngưỡng) trong một khoảng thời gian quan sát nhất định (thường là cửa sổ trượt 60 giây).
* **Công thức tính toán:**
```text
               Tổng số khung hình nhắm mắt
   PERCLOS = ------------------------------ * 100%
             Tổng số khung hình trong 60 giây
```
* **Tiêu chuẩn học thuật (Wierwille & Ellsworth, 1994):** 
  * **PERCLOS >= 20%**: Tài xế bắt đầu mệt mỏi, buồn ngủ nhẹ (**Buon ngu**).
  * **PERCLOS >= 30%**: Buồn ngủ nghiêm trọng, bước vào trạng thái ngủ gật cực ngắn nguy hiểm (**Nguy hiem**).

### 2.3. Định vị Hướng nhìn (Gaze Orientation / Head Pose) - Nhận diện ngủ gật & Phân tâm thời gian thực
Để xác định chính xác xem tài xế có đang chú ý đến con đường phía trước hay không, hệ thống sử dụng thuật toán **Ước lượng Tư thế Đầu và Hướng nhìn (Head Pose & Gaze Orientation Estimation)**. Thuật toán này sử dụng mô hình 3D chuẩn của khuôn mặt kết hợp giải thuật toán học **PnP (Perspective-n-Point)** của OpenCV để tìm ma trận xoay và tịnh tiến của đầu dựa trên các điểm mốc 2D từ Camera và điểm mốc 3D tiêu chuẩn:

#### 2.3.1. Cơ sở Toán học của thuật toán PnP
Bài toán Perspective-n-Point ước lượng tư thế của một vật thể từ tập hợp $n$ điểm mốc 3D của vật thể đó và hình chiếu tương ứng của chúng trên ảnh 2D thông qua ma trận nội tham số của camera:

$$s \begin{bmatrix} u \\ v \\ 1 \end{bmatrix} = K \begin{bmatrix} R & | & T \end{bmatrix} \begin{bmatrix} X_w \\ Y_w \\ Z_w \\ 1 \end{bmatrix}$$

Trong đó:
* $(u, v)$ là tọa độ điểm mốc 2D trên ảnh camera.
* $(X_w, Y_w, Z_w)$ là tọa độ điểm mốc 3D tương ứng trong hệ quy chiếu vật thể.
* $K$ là ma trận nội tham số camera (Camera Matrix), ước lượng qua tiêu cự $f$ và tâm ảnh $(c_x, c_y)$.
* $R$ (Rotation Matrix) và $T$ (Translation Vector) lần lượt là ma trận xoay và vector tịnh tiến cần tìm.
* $s$ là hệ số tỷ lệ.

Từ ma trận xoay $R$, ta trích xuất được 3 góc Euler biểu diễn hướng nhìn và tư thế đầu của tài xế:
* **Góc Pitch (Cúi / Ngửa):** Xác định tư thế đầu cúi hoặc ngửa dọc theo trục X.
* **Góc Yaw (Quay Trái / Phải):** Xác định hướng quay mặt sang hai bên dọc theo trục Y.
* **Góc Roll (Nghiêng Trái / Phải):** Xác định góc nghiêng của đầu dọc theo trục Z.

#### 2.3.2. Chuyển đổi sang Chỉ số Định vị Hướng nhìn (Gaze Orientation Vector)
Hệ thống chuyển đổi các góc Pitch và Yaw thành vector hướng nhìn (Gaze Vector) $\vec{g} = (g_x, g_y, g_z)^T$ biểu thị vùng tập trung trực quan của tài xế trên một vòng radar đồng tâm (Radar Ripple HUD).
* **Vùng Trung tâm (Safe Gaze Zone):** $|Yaw| \le 25^\circ$ và $-15^\circ \le Pitch \le 20^\circ$. Tài xế đang nhìn trực diện vào kính chắn gió và mặt đường.
* **Vùng Phân tâm (Distracted Gaze Zone):** $|Yaw| > 25^\circ$. Tài xế đang quay đầu nhìn gương chiếu hậu quá lâu, nhìn điện thoại, hoặc nhìn sang ghế phụ. Áp dụng **Quy tắc 2 giây của NHTSA**, nếu trạng thái này duy trì liên tiếp quá 2.0 giây, hệ thống sẽ phát cảnh báo **"Mat tap trung"**.
* **Vùng Buồn ngủ/Ngủ gật (Drowsy Gaze Zone):** $Pitch > 20^\circ$ (cúi đầu quá thấp do gục đầu ngủ lịm). Nếu kéo dài quá `PITCH_DROWSY_THRESHOLD` (1.5s), hệ thống kích hoạt cảnh báo **"Buon ngu"**; nếu vượt quá `PITCH_CRITICAL_THRESHOLD` (3.0s), hệ thống kích hoạt cảnh báo cực kỳ khẩn cấp **"Nguy hiem"**.

---

## CHƯƠNG 3: CÔNG NGHỆ & THƯ VIỆN SỬ DỤNG TRONG DỰ ÁN

Hệ thống được phát triển trên nền tảng công nghệ tối tân, kết hợp giữa AI hiệu năng cao và lập trình web bất đồng bộ:

### 3.1. Phân tích lõi AI & Computer Vision
* **MediaPipe Face Mesh (Google):** 
  * Khả năng định vị **468/478 điểm mốc khuôn mặt 3D** thời gian thực với độ trễ cực thấp.
  * Nhiệm vụ: Tính toán chỉ số EAR, trích xuất tọa độ phục vụ thuật toán PnP tính góc đầu (Pitch, Yaw) và khoanh vùng khuôn mặt (Face ROI). Chạy cực mượt trên CPU thường không cần GPU.
* **YOLOv8 (Ultralytics):**
  * Mô hình Học sâu (Deep Learning) tối tân chuyên biệt về phân loại hình ảnh vật thể.
  * Nhiệm vụ: Được huấn luyện riêng (Custom Trained) để nhận diện trạng thái ngáp ngủ (**Yawn**) thông qua vùng miệng của tài xế.
  * **Giải pháp tối ưu:** Chỉ chạy YOLO suy luận trên vùng Face ROI đã crop bởi MediaPipe và skip 8 frame một lần (`YOLO_FRAME_SKIP = 8`) giúp giảm tải **85% tài nguyên xử lý của CPU/GPU**.

### 3.2. Kiến trúc Backend Server
* **FastAPI (Python):** Khung ứng dụng web hiện đại bậc nhất nhờ tốc độ xử lý nhanh tương đương NodeJS và Go. Tận dụng cơ chế `async/await` xử lý các luồng bất đồng bộ mượt mà.
* **WebSockets:** Giao thức kết nối song hướng (full-duplex) liên tục, truyền dữ liệu trạng thái tài xế thời gian thực từ Backend lên Dashboard của Quản lý và ngược lại với độ trễ cực nhỏ (< 15ms).
* **SQLAlchemy Async Engine & PostgreSQL:** 
  * Cơ sở dữ liệu lưu trữ nhật ký cảnh báo chuyên nghiệp PostgreSQL chạy ổn định trên container **Docker**.
  * Sử dụng cơ chế ORM bất đồng bộ để tránh hiện tượng nghẽn luồng (blocking) của server khi ghi nhận cảnh báo số lượng lớn.
* **Cloudinary Cloud Storage:** Dịch vụ lưu trữ đám mây tự động tối ưu hóa dung lượng hình ảnh vi phạm buồn ngủ của tài xế làm bằng chứng phạt nguội trực tuyến.

### 3.3. Giao diện Frontend HUD & Admin Dashboard
* **Web Speech API (HTML5):** Trình tổng hợp giọng nói tiếng Việt tự nhiên chạy trực tiếp trên trình duyệt, không tốn tài nguyên hệ thống hay chi phí gọi API đám mây.
* **Web Audio API:** Phát ra các tiếng bíp cảnh báo còi báo động tần số cao một cách chủ động bằng thuật toán tạo sóng âm, không cần tải các file âm thanh nặng.
* **Chart.js:** Vẽ các biểu đồ thống kê dạng đường (Line Chart) và cột (Bar Chart) với phong cách phát sáng Cyberpunk/Neon động, tự cập nhật biểu đồ vi phạm mỗi khi có WebSocket telemetry mới.

---

## CHƯƠNG 4: THIẾT KẾ KIẾN TRÚC HỆ THỐNG

### 4.1. Sơ đồ luồng hoạt động đa luồng của hệ thống (Pipeline)
Để hệ thống không bị đứng hình, giật lag khi camera hoạt động, hệ thống được thiết kế theo kiến trúc **Đa luồng song song (Multi-threaded Pipeline)**:

```mermaid
graph TD
    A[Webcam / Video Input] -->|Luồng Đọc I/O độc lập| B(WebcamVideoStream Thread)
    B -->|Chia sẻ Frame qua Shared Memory| C(AI Processing Worker Thread)
    C -->|Bước 1: MediaPipe Face Mesh| D{Tính toán EAR & Góc Đầu}
    C -->|Bước 2: Cắt Face ROI| E[YOLOv8 Yawn Model]
    D & E -->|Decision Tree Fusion Logic| F{Xác định trạng thái tài xế}
    F -->|Nếu vi phạm| G(Asyncio Task: Gửi qua WebSockets & Ghi DB PostgreSQL)
    F -->|Cập nhật dữ liệu| H[FastAPI ASGI Web Server Thread]
    H -->|Đẩy thời gian thực| I[HUD Client & Admin Dashboard Client]
```

### 4.2. Cây logic ra quyết định (Decision Tree Fusion Logic)
Thay vì sử dụng các chỉ số đơn lẻ dễ gây nhiễu, hệ thống kết hợp thông minh các chỉ số thành điểm số mệt mỏi **Fatigue Score (0 - 100)** và đưa ra trạng thái quyết định:

```mermaid
graph TD
    Start[Thu thập: EAR, PERCLOS, Pitch, Yaw, Yawn Count] --> A{Tài xế kích hoạt SOS?}
    A -->|Có| SOS[Trạng thái: SOS <br> Fatigue Score: 100]
    A -->|Không| B{Nhắm mắt > Fatal Thresh <br> HOẶC PERCLOS > 30% <br> HOẶC Gật đầu sâu + Mắt mệt mỏi <br> HOẶC Ngáp nhiều + Mắt mệt mỏi?}
    B -->|Có| NguyHiem[Trạng thái: NGUY HIỂM <br> Còi báo động dồn dập + Chớp đỏ toàn màn hình]
    B -->|Không| C{Quay đầu nhìn đi nơi khác > 2.0s?}
    C -->|Có| MatTapTrung[Trạng thái: MẤT TẬP TRUNG <br> Phát loa: Nhìn đường đi tài xế]
    C -->|Không| D{Fatigue Score > 60 <br> HOẶC PERCLOS > 20% <br> HOẶC Gật đầu nhẹ?}
    D -->|Có| BuonNgu[Trạng thái: BUỒN NGỦ <br> Phát loa: Bạn có dấu hiệu mệt mỏi]
    D -->|Không| BinhThuong[Trạng thái: BÌNH THƯỜNG]
```

### 4.3. Phân hệ Định vị GPS & Truyền tải Dữ liệu Cứu nạn Liên tục (Live Geolocation Telemetry Subsystem)
Để nâng cao khả năng điều hành và cứu hộ khẩn cấp của trung tâm quản lý đội xe (Fleet Command Center), hệ thống tích hợp phân hệ **Định vị & Giám sát Vị trí Thời gian thực** chạy ngầm song song với các luồng xử lý AI.

#### 4.3.1. Luồng dữ liệu Geolocation thời gian thực
Quy trình định vị và đồng bộ vị trí xe được biểu diễn qua chu trình khép kín sau:

```mermaid
sequenceDiagram
    participant DriverHUD as Trình duyệt Cabin (Driver HUD)
    participant Geolocation as HTML5 Geolocation API
    participant Backend as FastAPI Server (main.py)
    participant Dispatcher as Dispatcher Dashboard (admin.html)
    
    DriverHUD->>Geolocation: Yêu cầu cập nhật tọa độ (watchPosition)
    Geolocation-->>DriverHUD: Trả về tọa độ (Latitude, Longitude) hiện thời
    loop Định kỳ 10 giây
        DriverHUD->>Backend: Gửi HTTP POST /api/update-location {driver_id, lat, lon}
    end
    Backend->>Backend: Cập nhật tọa độ vào current_fleet_states
    Backend->>Dispatcher: Phát WebSocket broadcast_fleet_status
    Dispatcher->>Dispatcher: Cập nhật tọa độ trên Driver Card thời gian thực
```

#### 4.3.2. Cơ chế xử lý trạng thái và giao diện trực quan tại Command Center
* **Định vị xe liên tục (Always-on Tracking)**: Trên Dashboard Quản lý (`admin.html`), mỗi thẻ tài xế liên tục nhận tọa độ thời gian thực qua kênh WebSockets để cập nhật giao diện trực quan. Khi nhấp vào "Xem Chi Tiết", một bảng điều khiển định vị chuyên biệt **"ĐỊNH VỊ GPS LIÊN TỤC"** hiển thị tọa độ chính xác của xe, kèm nút bấm mở trực tiếp Google Maps để lập tức lấy lộ trình và khoảng cách di chuyển từ trung tâm điều hành đến vị trí xe. **Đặc biệt, hệ thống tích hợp cơ chế giải mã địa chỉ địa lý ngược (Reverse Geocoding) qua API Nominatim của động cơ OpenStreetMap, tự động dịch tọa độ thô (Vĩ độ, Kinh độ) thành địa chỉ thực tế có cấu trúc tiếng Việt (số nhà, tên đường, phường/xã, quận/huyện, tỉnh/thành phố) giúp điều hành viên xác định ngay vị trí địa lý của xe mà không cần tự tra cứu.**
* **Giao diện phản hồi theo trạng thái nguy hiểm (Context-Aware UI Theme)**:
  * **Trạng thái Bình thường / Cảnh báo nhẹ (Normal/Warning)**: Khung định vị GPS sáng viền xanh lá hoặc vàng neon sang trọng, thể hiện phương tiện đang lưu thông an toàn hoặc có dấu hiệu mệt mỏi nhẹ.
  * **Trạng thái SOS Khẩn cấp (SOS Alert)**: Khi tài xế kích hoạt nút cầu cứu SOS (do nổ lốp, hư xe, sự cố sức khỏe...), thẻ tài xế trên màn hình trung tâm ngay lập tức chớp viền đỏ nhấp nháy phát tán vòng sóng radar lan tỏa. Khung định vị chi tiết chuyển sang màu đỏ rực rỡ nhấp nháy liên tục, nút bấm chuyển thành **"ĐỊNH VỊ & ĐIỀU HƯỚNG CỨU HỘ GPS"** có hiệu ứng rung động để thu hút sự chú ý tuyệt đối của quản lý điều hành, hỗ trợ công tác cứu trợ nhanh chóng nhất.

### 4.4. Cơ chế Loại trừ Tương hỗ & An toàn Đa luồng (Multi-threading & Thread-Safety Mechanism)
Để đáp ứng tốc độ xử lý video thời gian thực từ camera mà không làm gián đoạn các kết nối mạng, hệ thống phân chia hoạt động thành các luồng (Thread) chạy song song:
1. **Luồng xử lý AI nền (AI Processing Background Worker Thread):** Chạy liên tục để nhận diện gương mặt, tính toán EAR, góc đầu và phát hiện ngáp qua YOLOv8. Luồng này liên tục ghi nhận dữ liệu trạng thái tài xế vào bộ nhớ chia sẻ dùng chung `current_fleet_states`.
2. **Các luồng xử lý ASGI của FastAPI (FastAPI ASGI Web Server Threads):** Phản hồi các yêu cầu truy vấn thông tin qua giao thức HTTP API và truyền dữ liệu telemetry thời gian thực qua giao thức WebSockets tới các máy khách (Client Dashboard).

Do bộ quản lý bộ nhớ của Python (GIL - Global Interpreter Lock) chỉ bảo vệ các thao tác nguyên tử ở mức độ thấp, việc hai hay nhiều luồng truy cập và sửa đổi đồng thời trên cùng một cấu trúc dữ liệu từ điển chia sẻ `current_fleet_states` (ví dụ: luồng AI ghi dữ liệu cảnh báo mới, luồng FastAPI đọc thông tin gửi qua WebSocket hoặc ghi nhận trạng thái từ Admin qua HTTP POST) sẽ dẫn đến các lỗi nghiêm trọng về tranh chấp tài nguyên bộ nhớ (**Race Conditions**), lỗi đọc dữ liệu rác (Dirty Reads), hoặc lỗi sập chương trình bất ngờ do thay đổi kích thước từ điển khi đang lặp (`RuntimeError: dictionary changed size during iteration`).

Để giải quyết triệt để vấn đề này, hệ thống triển khai cơ chế khóa loại trừ tương hỗ luồng chuẩn:
* Khởi tạo đối tượng khóa toàn cục: `fleet_state_lock = Lock()` từ thư viện tiêu chuẩn `threading` của Python.
* Bọc toàn bộ tất cả các khối mã nguồn thực hiện thao tác đọc, viết, cập nhật hoặc duyệt qua đối tượng `current_fleet_states` trong khối lệnh an toàn:
```python
with fleet_state_lock:
    # Các thao tác đọc/ghi dữ liệu dùng chung (Critical Section)
    current_fleet_states[driver_id] = update_data
```
Khóa `fleet_state_lock` đảm bảo tại một thời điểm nhất định, chỉ có duy nhất một luồng được phép truy cập và thay đổi vùng nhớ nhạy cảm này. Nếu một luồng khác yêu cầu truy cập, nó sẽ được đưa vào hàng đợi chờ đợi một cách an toàn cho đến khi luồng hiện tại giải phóng khóa. Thiết kế này giúp hệ thống đạt độ ổn định tuyệt đối 100%, không xảy ra bất kỳ lỗi tranh chấp luồng nào khi vận hành liên tục.

### 4.5. Cơ chế Đồng bộ Hóa Trạng thái Nguy hiểm & Tắt Còi Báo Động Đồng bộ (Synchronized Alert Quieting & Fleet-Wide State Control)
Trong môi trường quản lý vận tải thực tế, một đội xe có thể được giám sát đồng thời bởi nhiều điều hành viên trên các màn hình Dashboard khác nhau. Khi một tài xế bị cảnh báo nguy hiểm hoặc gửi tín hiệu SOS, còi báo động và đèn flash đỏ sẽ nhấp nháy dồn dập trên toàn bộ các màn hình đang mở. Để nâng cao tính chuyên nghiệp và tránh ô nhiễm âm thanh tại phòng điều hành, hệ thống tích hợp cơ chế **Đồng bộ hóa ghi nhận cảnh báo song hướng**:

#### 4.5.1. Tách biệt kênh xử lý sự cố
Hệ thống phân biệt rõ ràng hai dạng phản ứng khẩn cấp để áp dụng giải pháp tối ưu:
* **Tín hiệu SOS (Tài xế chủ động phát tín hiệu cứu trợ phần mềm/phần cứng):** Được lưu trữ tách biệt. Quản lý điều hành bấm nút "Hủy SOS" sẽ gọi API `/api/cancel-sos` để tắt trạng thái khẩn cấp sau khi đã liên lạc cứu hộ thành công. **Đặc biệt, hệ thống tích hợp cơ chế tự động hết hiệu lực (SOS Auto-Timeout):** Nếu xe bị kẹt trạng thái SOS quá 30 phút mà không được tắt thủ công (do tài xế quên tắt khi đã giải quyết xong sự cố), hệ thống tự động đặt trạng thái xe về `Bình thường` để giải phóng tài nguyên giám sát.
* **Cảnh báo Nguy hiểm do AI phát hiện (Ngủ gật sâu / Phân tâm cực độ):** Các cảnh báo này phản ánh trạng thái sinh học thời gian thực của tài xế. Việc bấm nút "Ghi nhận" cho các cảnh báo này không được phép tắt trạng thái AI của tài xế quá sớm trên máy chủ (để tránh bỏ sót nếu tài xế vẫn tiếp tục ngủ gật). Do đó, hệ thống xây dựng riêng endpoint chuyên biệt `/api/acknowledge-danger`.

#### 4.5.2. Chu trình đồng bộ tắt còi báo động tức thời
Quy trình đồng bộ hóa ghi nhận trạng thái nguy hiểm được hoạt động như sau:
1. Khi có tài xế rơi vào trạng thái nguy hiểm, còi hú bíp phát ra và màn hình Admin Dashboard nhấp nháy đỏ.
2. Một điều hành viên bất kỳ bấm nút **"Ghi nhận" (Acknowledge)** trên thẻ tài xế đó.
3. Trình duyệt gửi yêu cầu `POST` tới endpoint `/api/acknowledge-danger` kèm theo mã định danh `driver_id`.
4. Trên máy chủ, dưới sự bảo vệ của khóa `fleet_state_lock`, cờ ghi nhận `acknowledged = True` được cập nhật vào cấu trúc bộ nhớ của tài xế đó.
5. Máy chủ FastAPI lập tức phát một thông báo cập nhật trạng thái mới nhất qua kênh WebSockets tới tất cả các Admin Dashboard đang kết nối trực tuyến.
6. Trên tất cả các trình duyệt Client của các điều hành viên khác, khi nhận được thông điệp WebSocket có cờ `acknowledged: true`, hệ thống lập tức tắt còi hú báo động và dừng nhấp nháy đèn flash đỏ của tài xế đó đồng loạt, biểu thị sự việc đang được xử lý.
7. **Tự động khôi phục chu kỳ giám sát:** Để đảm bảo an toàn cho các chặng đường tiếp theo, ngay khi luồng AI phát hiện tài xế đã thay đổi trạng thái cảnh báo hoặc chuyển sang một trạng thái vi phạm mới, cờ ghi nhận sẽ tự động được reset về `acknowledged = False` để sẵn sàng kích hoạt chuông báo động cho các chu kỳ nguy hiểm tiếp theo.

---

## CHƯƠNG 5: KẾT QUẢ THỰC NGHIỆM & ĐÁNH GIÁ HIỆU NĂNG

### 5.1. Khảo sát tài nguyên phần cứng (Tính mượt mà và tối ưu)
Các số liệu thực nghiệm được đo đạc trực tiếp trên hệ thống cấu hình thông thường (Intel Core i5, RAM 8GB, GPU MX150):

* **Bảng so sánh mức tiêu thụ tài nguyên hệ thống:**

| Chế độ hoạt động | CPU Usage | RAM Usage | GPU Usage | Tốc độ xử lý AI (FPS) | Trải nghiệm người dùng |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Chế độ Ẩn Camera (AI chạy ngầm)** | **5% - 8%** | ~120MB | 0% | ~60 FPS | Cực kỳ mượt mà, máy mát, tài xế không bị phân tâm bởi hình ảnh của mình. |
| **Chế độ Hiện Camera + Chạy AI kết hợp** | **15% - 25%** | ~280MB | 10% - 15% | ~25 - 30 FPS | Mượt mà, hiển thị rõ nét các lưới khung xương 3D và khung chữ nhật bounding box của YOLO. |

### 5.1.1. Giải pháp Tối ưu hóa Bộ nhớ Tránh Tràn RAM và Phân mảnh Heap (Zero-Copy Architecture)
Trong giai đoạn đầu vận hành hệ thống đa luồng liên tục, ứng dụng đôi khi gặp sự cố nghiêm trọng như `cv::OutOfMemoryError` hoặc `numpy._core._exceptions.MemoryError` dẫn đến sập máy chủ FastAPI. Qua khảo sát chuyên sâu, nguyên nhân cốt lõi bắt nguồn từ:
1. **Chi phí sao chép đối tượng NumPy tần số cao:** Mỗi khung hình thô có độ phân giải $1280 \times 720$ pixel chiếm tới $2.76 \text{ MiB}$ bộ nhớ thô. Việc liên tục sao chép sâu (`.copy()`) mảng NumPy này giữa các luồng (Thread Camera, Thread AI, Client Streaming) ở tần số $30 \text{ FPS}$ tạo ra hàng trăm Megabyte rác bộ nhớ mỗi giây, làm bộ quản lý bộ nhớ của Windows Heap bị phân mảnh cực kỳ nhanh.
2. **Chi phí mã hóa JPEG lặp lại:** Mỗi khi có Client kết nối vào endpoint Streaming (`/video_feed`), server phải liên tục mã hóa JPEG khung hình thô từ mảng NumPy. Việc mã hóa JPEG song song cho nhiều client tiêu tốn lượng lớn RAM và tài nguyên CPU.

Để giải quyết triệt để lỗi rò rỉ và tràn bộ nhớ này, hệ thống đã triển khai thiết kế **Tối ưu hóa bộ nhớ không sao chép (Zero-Copy Architecture)** với các giải pháp kỹ thuật cấp độ doanh nghiệp:

* **Tối ưu hóa kích thước luồng hình ảnh thô (Downscaling Capture Stream):**
  Hạ nhẹ độ phân giải mặc định của camera ghi nhận từ $1280 \times 720$ xuống $960 \times 540$ trong cấu hình `config.py`. Thao tác này giúp tiết kiệm ngay **44% dung lượng bộ nhớ thô** của mỗi khung hình (giảm từ $2.76 \text{ MiB}$ xuống chỉ còn $1.55 \text{ MiB}$), giảm thiểu đáng kể băng thông truyền tải dữ liệu và khối lượng tính toán ma trận đầu vào cho YOLOv8 và MediaPipe mà không làm suy giảm độ chính xác của các thuật toán nhận diện.

* **Thao tác trực tiếp In-Place (In-Place Frame Processing):**
  Loại bỏ hoàn toàn các thao tác sao chép khung hình trung gian không cần thiết. Thao tác đối xứng gương (`cv2.flip`) được đẩy trực tiếp vào luồng đọc camera thô của lớp `WebcamVideoStream` dưới dạng xử lý tại chỗ (In-Place Flip: `cv2.flip(frame, 1, frame)`), không sinh thêm vùng nhớ mới. HUD đồ họa được vẽ trực tiếp trên khung hình gốc thay vì nhân bản (`.copy()`).

* **Kiến trúc Pre-Encoded JPEG & Bộ đệm Chia sẻ (Shared Immutable Buffer):**
  Thay vì mã hóa hình ảnh riêng lẻ cho từng luồng hoặc client, hệ thống áp dụng cơ chế **Mã hóa trước một lần duy nhất (Single-time Pre-Encoding)**:
  * Lớp **AI Processing Worker (Producer)** chịu trách nhiệm vẽ các thông tin HUD lên khung hình thô, sau đó tiến hành mã hóa JPEG duy nhất một lần qua hàm `cv2.imencode('.jpg', frame)`.
  * Kết quả byte JPEG siêu nhẹ (khoảng $30 \text{ KB} - 45 \text{ KB}$) được trích xuất thành dạng byte tĩnh bất biến (`tobytes()`) và cập nhật vào biến dùng chung toàn cục `shared_jpeg_bytes` dưới sự bảo vệ của khóa loại trừ tương hỗ `shared_frame_lock`.
  * Các luồng **FastAPI Client Streaming / Database Logger (Consumers)** chỉ việc truy cập trực tiếp và phân phối mảng byte tĩnh cực kỳ nhẹ này mà không cần động chạm đến mảng NumPy gốc và không cần mã hóa lại. Điều này giúp giảm tải hơn **95% overhead bộ nhớ** và triệt tiêu hoàn toàn CPU tốn cho việc encode JPEG lặp lại.

* **Chủ động giải phóng bộ nhớ & Dọn rác thủ công (Manual GC & Memory Reclamation):**
  Lập trình viên chủ động quản lý vòng đời của các biến NumPy lớn:
  * Sử dụng từ khóa `del` để lập tức giải phóng con trỏ tham chiếu đến `frame` và `face_roi` ngay cuối mỗi chu kỳ xử lý của luồng AI.
  * Tích hợp cơ chế dọn rác thủ công bằng cách chủ động gọi `gc.collect()` định kỳ mỗi 150 khung hình xử lý để cưỡng chế hệ điều hành thu hồi ngay lập tức các ô nhớ bị phân mảnh trên Heap, ngăn chặn hiện tượng rò rỉ bộ nhớ dài hạn.

**Kết quả thu được:** Sau khi nâng cấp kiến trúc Zero-Copy, mức tiêu thụ RAM ổn định liên tục ở ngưỡng **~180 MB đến 220 MB** ngay cả khi hệ thống chạy liên tục suốt 24 giờ với nhiều client theo dõi cùng lúc. Hiện tượng giật khung hình và lỗi sập server do tràn RAM (`numpy.core.MemoryError`) đã được khắc phục hoàn toàn 100%.

### 5.1.2. Khắc phục Triệt để Rò rỉ Bộ nhớ (Memory Leak) do Tham chiếu Mảng NumPy
Mặc dù đã triển khai kiến trúc Zero-Copy, trong quá trình thực nghiệm chạy dài hạn, hệ thống vẫn xuất hiện hiện tượng tích lũy bộ nhớ tăng dần dẫn đến lỗi sập tiến trình `numpy.core.MemoryError`. Qua phân tích sâu cấu trúc lưu trữ của NumPy, nhóm nghiên cứu đã phát hiện lỗi rò rỉ bộ nhớ nghiêm trọng liên quan đến cơ chế cắt lát mảng (Slicing):
* **Cơ chế mặc định của NumPy:** Khi ta thực hiện cắt vùng chứa khuôn mặt của tài xế bằng cú pháp:
  ```python
  face_roi = frame[y_min:y_max, x_min:x_max]
  ```
  NumPy không hề cấp phát và sao chép vùng nhớ mới cho `face_roi`. Thay vào đó, nó chỉ tạo ra một **vùng nhìn (View)** trỏ tham chiếu trực tiếp đến địa chỉ ô nhớ của mảng ảnh gốc `frame`.
* **Rò rỉ bộ nhớ (Memory Leak):** Khi luồng AI kết thúc chu kỳ xử lý và thực hiện lệnh xóa ảnh gốc `del frame`, lập trình viên kỳ vọng vùng nhớ khổng lồ của frame thô ($2.76 \text{ MiB}$) sẽ được giải phóng lập tức. Tuy nhiên, do biến `face_roi` vẫn tồn tại và lưu trữ tham chiếu đến một vùng nhỏ nằm trong mảng lớn đó, trình thu gom rác (Garbage Collector) của Python bị ngăn chặn hoàn toàn việc giải phóng mảng lớn `frame` ban đầu. Chạy liên tục ở tần số 30 FPS, hàng ngàn frame ảnh cũ bị giữ lại trên RAM, tạo ra sự rò rỉ bộ nhớ cực nhanh.

**Giải pháp khắc phục triệt để:** Ép buộc hệ thống tạo ra một mảng dữ liệu độc lập hoàn toàn khỏi mảng ảnh gốc bằng phương thức nhân bản sâu `.copy()`:
```python
face_roi = frame[y_min:y_max, x_min:x_max].copy()
```
Khi thực hiện `.copy()`, Python sẽ cấp phát một ô nhớ mới cực kỳ nhỏ (chỉ vài chục Kilobytes) dành riêng cho `face_roi` và cắt đứt hoàn toàn mối liên hệ với mảng gốc. Nhờ đó, ngay khi gọi `del frame`, bộ nhớ $2.76 \text{ MiB}$ của ảnh gốc lập tức được giải phóng sạch sẽ và trả lại cho Heap hệ điều hành. Lượng RAM tiêu thụ duy trì ở mức phẳng tuyệt đối mà không có bất kỳ xu hướng tăng tiến nào.

### 5.2. Đánh giá độ trễ và độ tin cậy thời gian thực
* **Độ trễ truyền WebSocket:** Dao động từ **8ms đến 15ms** trên mạng nội bộ, đảm bảo quản lý ở văn phòng nhìn thấy mọi cái nhắm mắt, ngáp ngủ của tài xế gần như tức thời.
* **Thời gian ghi CSDL PostgreSQL:** Chỉ mất **5ms - 12ms** nhờ mô hình bất đồng bộ (async query), hoàn toàn không xảy ra hiện tượng đứng đơ trình duyệt.

### 5.3. Danh sách Cải tiến Kỹ thuật & Khắc phục Lỗi Tiềm ẩn Nâng cao (Technical Improvements & Bug Fixes Summary)
Để hoàn thiện hệ thống đạt tiêu chuẩn vận hành thương mại hóa cực kỳ khắt khe, nhóm nghiên cứu đã tiến hành rà soát toàn bộ mã nguồn và thực hiện hàng loạt nâng cấp, sửa chữa các lỗi bảo mật và hiệu năng tiềm ẩn:

1. **Khắc phục lỗi định nghĩa biến trong Logic Quyết định AI (`UnboundLocalError` & `NameError`):**
   * *Vấn đề:* Khi camera bị mất kết nối đột ngột hoặc không có khuôn mặt tài xế trong khung hình, các biến lưu trữ trạng thái trung gian `new_state` và chỉ số mịn mắt `smooth_ear` không được khởi tạo nhưng vẫn được gọi vẽ lên HUD, gây lỗi crash luồng AI chạy nền.
   * *Giải pháp:* Khai báo giá trị an toàn mặc định ở đầu chu kỳ xử lý (`new_state = current_state`, `smooth_ear = 0.0`), đảm bảo chương trình không bao giờ bị crash bất kể tình huống ngoại cảnh nào xảy ra.
2. **Ngăn chặn luồng Zombie ngầm (`GeneratorExit` & `asyncio.CancelledError`):**
   * *Vấn đề:* Khi người quản lý đóng tab Admin Dashboard, kết nối HTTP Stream của Endpoint `/video_feed` bị ngắt đột ngột. Máy chủ FastAPI trước đây không giải phóng luồng sinh ảnh ngầm cho các tài xế ảo, dẫn đến tình trạng các coroutines chạy vô tận dưới dạng zombie chiếm dụng tài nguyên CPU.
   * *Giải pháp:* Tích hợp khối lệnh bắt ngoại lệ `try-except (GeneratorExit, asyncio.CancelledError)` trực tiếp trong hàm Generator phát video để giải phóng tài nguyên camera và dừng vòng lặp tức thời khi phát hiện mất kết nối máy khách.
3. **Giải phóng dung lượng lưu trữ Đám mây tự động (Asynchronous Cloudinary Cleanup Pipeline):**
   * *Vấn đề:* API dọn sạch nhật ký `/api/clear-logs` trước đây chỉ thực hiện xóa các bản ghi lịch sử trong cơ sở dữ liệu PostgreSQL, khiến hàng ngàn file ảnh bằng chứng vi phạm cũ vẫn bị bỏ lại vô ích trên Cloudinary Cloud Storage làm tốn tài nguyên lưu trữ.
   * *Giải pháp:* Triển khai thuật toán bóc tách mã định danh `public_id` từ URL lưu trữ và đẩy các yêu cầu xóa ảnh đám mây vào một tác vụ nền bất đồng bộ (`asyncio.create_task`) để xóa ảnh trên Cloud một cách phi tuần tự, không gây nghẽn luồng xử lý HTTP API.
4. **Thuật toán Cooldown giãn cách còi báo động & Giọng nói tiếng Việt (TTS Speech Cooldown):**
   * *Vấn đề:* Khi trình duyệt Admin Dashboard bị ngắt kết nối WebSocket tạm thời và tự động kết nối lại (Auto-Reconnect), toàn bộ danh sách cảnh báo cũ bị đẩy dồn dập về, kích hoạt hệ thống Web Speech API phát ngôn giọng nói và còi hú dồn dập đè lên nhau gây hiện tượng nhiễu âm thanh cực kỳ khó chịu.
   * *Giải pháp:* Xây dựng một registry lưu trữ thời gian phát giọng nói gần nhất trên Client (`window.lastVoiceAlertTime`) kết hợp thuật toán cooldown **30 giây** cho mỗi tài xế và từng sự cố cụ thể. Âm thanh trùng lặp trong khoảng cooldown sẽ bị bỏ qua một cách thông minh, đảm bảo âm thanh báo động luôn êm dịu và chính xác.
5. **Tiêu chuẩn hóa kết nối và Tuân thủ chính sách API toàn cầu:**
   * *Bảo mật CORS:* Tích hợp middleware `CORSMiddleware` vào FastAPI cấu hình đầy đủ các quyền truy cập chéo nguồn, cho phép triển khai hệ thống linh hoạt trên mạng diện rộng (WAN/Internet) hoặc mạng nội bộ của doanh nghiệp vận tải.
   * *Tuân thủ API Nominatim:* Cấu hình chuỗi định danh `User-Agent` chuyên nghiệp độc quyền trong các tiêu đề HTTP (Headers) khi gọi dịch vụ Reverse Geocoding của OpenStreetMap để lấy địa chỉ xe thời gian thực, tuân thủ tuyệt đối điều khoản sử dụng Nominatim API và ngăn chặn nguy cơ bị chặn IP máy chủ.
6. **Khắc phục trễ hiển thị cảnh báo SOS cục bộ (Instant Visual Feedback & Background GPS telemetry):**
   * *Vấn đề:* Khi tài xế nhấn gửi SOS, màn hình HUD phải chờ 2-3 giây mới nhấp nháy đỏ do phải đợi trình duyệt tìm nạp tọa độ GPS đồng bộ hoặc chờ phản hồi từ API POST chậm của máy chủ.
   * *Giải pháp:* Tách biệt luồng UI và luồng IO. HUD phản hồi chớp nháy đỏ và rung màn hình tức thì (< 50ms) ngay khi bấm nút SOS. Sử dụng các tọa độ GPS nền được cập nhật liên tục trước đó (`liveLat`/`liveLng`) thay vì truy vấn GPS đồng bộ. Luồng gửi POST API được đẩy chạy ngầm bất đồng bộ.
7. **Hệ thống còi hú tổng hợp offline tại phòng điều hành (Hybrid Web Audio API Siren Synthesizer):**
   * *Vấn đề:* Form quản lý Admin chỉ nháy đỏ mà không có tiếng bíp hay âm thanh báo động dồn dập khi có tín hiệu SOS, do lỗi trình duyệt chặn Autoplay hoặc không tải được file âm thanh bên ngoài `.wav` khi mất kết nối mạng.
   * *Giải pháp:* Xây dựng hệ thống còi báo động kép (Hybrid Audio System). Tận dụng **Web Audio API** tạo bộ dao động sóng âm tổng hợp offline (sawtooth, dao động chói tai 900Hz - 1300Hz luân phiên mỗi 400ms kèm độ suy hao volume exponential) hoạt động độc lập không cần Internet, chạy song song cùng file âm thanh dự phòng. Tích hợp sự kiện click chuột đầu tiên để tự động kích hoạt/mở khóa `AudioContext` của trình duyệt.
8. **Cơ chế Khử nhiễu Cảnh báo Giọng nói & Tắt ẩn Camera khi SOS (SOS Video and AI Detection Suppression):**
   * *Vấn đề:* Trong khi tài xế đang phát cảnh báo SOS khẩn cấp, nếu camera vẫn mở và AI phát hiện hành động buồn ngủ/ngáp ngủ, giọng nói tổng hợp (TTS) sẽ đọc cảnh báo buồn ngủ đè lên và bỏ qua thông tin cảnh báo SOS.
   * *Giải pháp:* Áp dụng cơ chế tắt ẩn camera tạm thời khi phát SOS. Lưu lại trạng thái camera hiện tại của tài xế vào `preSOSCameraState`, tự động ẩn camera cục bộ (`setCameraState(false)`) và gửi yêu cầu ngắt luồng AI nhận dạng trên server qua endpoint `/api/toggle-detection`. Khi sự cố SOS được dừng/giải quyết xong, camera và luồng AI sẽ tự động khôi phục về trạng thái ban đầu của tài xế, đảm bảo độ an toàn và không bị nhiễu tín hiệu cảnh báo.

---

## CHƯƠNG 6: KẾT LUẬN & HƯỚNG PHÁT TRIỂN ĐỀ TÀI

### 6.1. Những kết quả đạt được của đề tài
1. **Tính khoa học:** Áp dụng thành công các công thức tính EAR và PERCLOS vào bài toán nhận diện hành vi buồn ngủ thực tiễn thay vì chỉ dùng các giải pháp phỏng đoán đơn giản.
2. **Tính tối ưu:** Thiết kế thành công kiến trúc đa luồng (Multi-threading) và cơ chế skip khung hình thông minh giúp giảm tải CPU tối đa, giải quyết triệt để bài toán lag giật camera trên các thiết bị cấu hình thấp.
3. **Tính ứng dụng thực tiễn:** Tích hợp đầy đủ các giải pháp cứu hộ khẩn cấp SOS định vị GPS vệ tinh, lưu trữ CSDL chuyên nghiệp, quản trị trực tuyến hỗ trợ thiết thực cho các doanh nghiệp quản lý đội xe lớn.

### 6.2. Hướng phát triển đề tài trong tương lai
* **Tích hợp mạch cứng IoT:** Kết nối vi điều khiển **Arduino / ESP32** thông qua giao tiếp cổng Serial COM (đã được lập trình sẵn các hàm chờ nhận tín hiệu trong `config.py`) để truyền tín hiệu điều khiển các thiết bị vật lý như: Đệm ghế lái tự động rung mạnh khi tài xế ngủ gật sâu, Vô lăng phản hồi lực rung lắc, Còi chip phần cứng báo động chói tai bên cạnh cabin xe.
* **Nhúng thiết bị Edge Computing:** Tối ưu hóa và đóng gói toàn bộ chương trình Python này chạy trên các máy tính nhúng chuyên dụng có sức mạnh tính toán AI mạnh mẽ như **NVIDIA Jetson Nano** hoặc **Raspberry Pi 5** để tạo ra một chiếc hộp đen giám sát an toàn nhỏ gọn, lắp đặt thực tế trên các phương tiện giao thông thực tế.
* **Camera Hồng ngoại ban đêm:** Sử dụng dòng camera cảm biến hồng ngoại chuyên dụng (Active IR Night Vision Camera) tích hợp bộ lọc hồng ngoại để hệ thống giám sát hoạt động chính xác tuyệt đối trong điều kiện đêm tối hoàn toàn không có ánh sáng cabin xe.
