# Breakage Log — Lê Thanh Phi (Service Layer & Tích hợp)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-4 — `App._train_and_load` từ chối bản ghi dữ liệu 4 trường (`UIRT`)
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `App._train_and_load` kiểm tra cứng `len(record) != 3` (tầng Service biết quá nhiều về cấu trúc bản ghi dữ liệu thô).
- **Nguyên tắc SOLID/OOP liên quan:** DIP / Encapsulation
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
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