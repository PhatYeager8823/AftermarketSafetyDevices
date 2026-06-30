import cv2
import time
import os
import re
import json

def save_to_config(camera_index):
    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    if not os.path.exists(config_path):
        print(f"❌ Không tìm thấy file {config_path} để lưu!")
        return False
        
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        # Sử dụng Regex để thay thế giá trị CAMERA_INDEX = ...
        pattern = r"(CAMERA_INDEX\s*=\s*)\d+"
        new_content, count = re.subn(pattern, f"\\g<1>{camera_index}", content)
        
        if count > 0:
            with open(config_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            print(f"💾 Đã lưu CAMERA_INDEX = {camera_index} vào file config.py thành công!")
            
            # Đồng thời lưu vào user_config.json để cập nhật cấu hình động
            user_config_path = "user_config.json"
            try:
                user_config_data = {}
                if os.path.exists(user_config_path):
                    with open(user_config_path, "r", encoding="utf-8") as uf:
                        user_config_data = json.load(uf)
                user_config_data["camera_index"] = int(camera_index)
                with open(user_config_path, "w", encoding="utf-8") as uf:
                    json.dump(user_config_data, uf, indent=4, ensure_ascii=False)
                print(f"💾 Đã đồng bộ cấu hình vào user_config.json!")
            except Exception as ue:
                print(f"⚠️ Cảnh báo: Không thể cập nhật user_config.json: {ue}")
                
            return True
        else:
            print("❌ Không tìm thấy dòng cấu hình CAMERA_INDEX trong config.py để sửa.")
            return False
    except Exception as e:
        print(f"❌ Lỗi ghi cấu hình: {e}")
        return False

def select_camera():
    print("==================================================================")
    print("   HỆ THỐNG LỰA CHỌN CAMERA THÔNG MINH - ĐỒ ÁN TỐT NGHIỆP")
    print("==================================================================")
    print("Đang quét các cổng camera trên máy tính của bạn...")
    
    # Quét nhanh camera từ 0 đến 5
    working_indices = []
    for idx in range(6):
        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            # Thử đọc thử 1 frame xem thực sự có hình không
            ret, frame = cap.read()
            if ret and frame is not None:
                working_indices.append(idx)
            cap.release()
            
    if not working_indices:
        print("❌ Không tìm thấy bất kỳ camera nào đang hoạt động!")
        print("Vui lòng cắm lại webcam và kiểm tra xem có ứng dụng nào khác đang chiếm camera không.")
        input("Nhấn Enter để thoát...")
        return
        
    print(f"✅ Đã tìm thấy các cổng camera hoạt động: {working_indices}")
    print("\n🎥 Đang mở cửa sổ hiển thị camera...")
    print("💡 HƯỚNG DẪN ĐIỀU KHIỂN (Nhấn phím khi đang chọn cửa sổ camera):")
    print("  - Phím [N] : Chuyển sang Camera TIẾP THEO")
    print("  - Phím [S] : LƯU camera đang xem vào cấu hình config.py và THOÁT")
    print("  - Phím [Q] hoặc [ESC] : THOÁT (không lưu)")
    print("------------------------------------------------------------------")

    current_list_idx = 0
    current_camera_idx = working_indices[current_list_idx]
    
    # Mở camera đầu tiên
    cap = cv2.VideoCapture(current_camera_idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(current_camera_idx)
        
    window_name = "He Thong Chon Camera - Nhan 'N' doi cam, 'S' de Luu, 'Q' de Thoat"
    cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)
    
    last_switch_time = 0
    saved_successfully = False
    save_msg_start_time = 0
    
    while True:
        ret, frame = cap.read()
        
        # Nếu mất kết nối hoặc không đọc được frame
        if not ret or frame is None:
            # Tạo frame đen cảnh báo
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, f"Loi camera index {current_camera_idx}", (50, 200),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            cv2.putText(frame, "Dang thu ket noi lai...", (50, 250),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        h, w, _ = frame.shape
        
        # Thêm khung Overlay thông tin đẹp mắt
        # Tạo mask overlay mờ ở đáy
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - 110), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)
        
        # Viết chữ hướng dẫn
        cv2.putText(frame, f"CAMERA CHAY THUC TE: INDEX {current_camera_idx}", (20, h - 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, "N: Camera tiep theo | S: LUU & THOAT | Q: Dong", (20, h - 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Hiển thị thông báo lưu thành công trên màn hình
        if saved_successfully:
            # Mask overlay trung tâm
            cv2.rectangle(frame, (80, 180), (w - 80, 300), (0, 180, 0), -1)
            cv2.putText(frame, f"DA LUU CAMERA INDEX {current_camera_idx}!", (100, 230),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.putText(frame, "Dang tu dong thoat...", (100, 270),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.imshow(window_name, frame)
            cv2.waitKey(1)
            time.sleep(2.0)
            break
            
        cv2.imshow(window_name, frame)
        
        # Lấy phím bấm
        key = cv2.waitKey(30) & 0xFF
        
        # Thoát nếu bấm Q hoặc ESC
        if key == ord('q') or key == ord('Q') or key == 27:
            print("👋 Đã thoát trình chọn camera (không lưu thay đổi).")
            break
            
        # Chuyển camera nếu bấm N
        elif key == ord('n') or key == ord('N'):
            now = time.time()
            if now - last_switch_time > 0.8: # Tránh double tap nhanh quá
                last_switch_time = now
                
                # Giải phóng camera cũ
                cap.release()
                
                # Chọn index tiếp theo
                current_list_idx = (current_list_idx + 1) % len(working_indices)
                current_camera_idx = working_indices[current_list_idx]
                print(f"🔄 Đang chuyển sang Camera Index {current_camera_idx}...")
                
                # Hiển thị màn hình chờ chuyển camera
                wait_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(wait_frame, f"Dang mo Camera Index {current_camera_idx}...", (120, 240),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
                cv2.imshow(window_name, wait_frame)
                cv2.waitKey(1)
                
                # Mở camera mới
                cap = cv2.VideoCapture(current_camera_idx, cv2.CAP_DSHOW)
                if not cap.isOpened():
                    cap = cv2.VideoCapture(current_camera_idx)
                    
        # Lưu cấu hình nếu bấm S
        elif key == ord('s') or key == ord('S'):
            print(f"💾 Đang lưu cổng camera hoạt động: Index {current_camera_idx}...")
            if save_to_config(current_camera_idx):
                saved_successfully = True
                
    cap.release()
    cv2.destroyAllWindows()
    print("🏁 Đã kết thúc chương trình chọn camera.")

if __name__ == "__main__":
    import numpy as np
    select_camera()
