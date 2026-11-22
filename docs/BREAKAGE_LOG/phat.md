# Breakage Log — Vương Thành Phát (Data Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-1 — `Reader._filter` crash khi lọc dữ liệu `UIRT` (4 phần tử)
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `Reader._filter` unpack cứng đúng 3 phần tử (`for u, i, r in tuples:`), gây lỗi `ValueError: too many values to unpack` khi gặp tuple 4 trường `(uid, iid, rating, timestamp)`.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-10 — `Dataset.__init__` nhận tham số `timestamps` nhưng bỏ qua âm thầm
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** Chữ ký `Dataset.__init__` đã khai báo tham số `timestamps` nhưng không lưu vào thuộc tính đối tượng và cũng không kiểm tra độ dài khớp với `num_ratings` (API hứa mà không làm).
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**