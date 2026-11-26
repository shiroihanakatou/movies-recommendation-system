# Breakage Log — Lê Thanh Phi (Service Layer & Tích hợp)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-4 — `App._train_and_load` từ chối bản ghi dữ liệu 4 trường (`UIRT`)
- **Trạng thái:** Đã gặp
- **Ngày / người ghi:** 26/11/2026 - Lê Thanh Phi
- **Thay đổi gây ra:** Truyền danh sách tương tác định dạng `UIRT` gồm 4 trường `(user_id, item_id, rating, timestamp)` vào `App` phục vụ `TemporalSplit`.
- **Test làm lộ lỗi & Traceback:** `TestApp.test_train_and_load_accepts_uirt_four_field_records`.
```
  Traceback (most recent call last):
    File "/home/shiroihana/Projects/movies-recommendation-system/tests/serving/test_app.py", line 136, in test_train_and_load_accepts_uirt_four_field_records
        app._train_and_load(cache_dir="/tmp")
    File "/home/shiroihana/Projects/movies-recommendation-system/implement/serving/app.py", line 62, in _train_and_load
        raise ValueError("Mỗi bản ghi trong data phải có dạng (user, item, rating).")
    ValueError: Mỗi bản ghi trong data phải có dạng (user, item, rating).
```
- **Cái gì vỡ:** Phương thức `App._train_and_load` ném `ValueError` ngay bước kiểm tra dữ liệu đầu vào trước khi gọi `Experiment`.
- **Nguyên nhân gốc:** `App._train_and_load` kiểm tra cứng `len(record) != 3` (tầng Service biết quá nhiều về cấu trúc bản ghi dữ liệu thô).
- **Nguyên tắc SOLID/OOP liên quan:** Dependency Inversion Principle (DIP) & Encapsulation - tầng Service biết và kiểm tra quá sâu cấu trúc bản ghi thô thay vì ủy quyền hoàn toàn việc xác thực định dạng cho tầng Data/Evaluation.
- **Cách sửa:** Nới điều kiện kiểm tra độ dài bản ghi trong `App._train_and_load` sang chấp nhận 3 hoặc 4 trường (`len(record) not in (3, 4)`), đồng thời giữ nguyên từ khóa `"dạng"` trong thông báo ngoại lệ để tương thích test cũ.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Không truyền data thô vào App để kiểm tra lại, vì `eval_method` đã đóng gói sẵn `train_set` và `test_set` sau khi `Reader` và `BaseMethod` xác thực.
- **Commit / PR:**

---

### BRK-12 — `main.py` và `compare.py` khóa cứng thuật toán `MF`, `StratifiedSplit` và định dạng `UIR`
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `main.py` và `compare.py` khởi tạo trực tiếp `MF`, `StratifiedSplit` và hard-code `fmt="UIR"`, khiến việc thêm model hoặc phương pháp chia mới bắt buộc phải sửa mã nguồn ở cả hai điểm chạy.
- **Nguyên tắc SOLID/OOP liên quan:** OCP / DIP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-13+ — *(Mẫu dự phòng cho lỗi phát sinh lúc tích hợp #1 / #2)*
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:**
- **Cái gì vỡ:**
- **Nguyên nhân gốc:**
- **Nguyên tắc SOLID/OOP liên quan:**
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**