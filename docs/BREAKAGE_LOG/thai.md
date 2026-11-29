# Breakage Log — Nguyễn Quốc Thái (Evaluation Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-2 — `BaseMethod._validate_records` khóa cứng `len(row) != 3` và bị dùng chung cho cả `build` lẫn `_evaluate`
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `_validate_records` kiểm tra cứng `len(row) != 3` (làm hỏng `build()` khi nhận dữ liệu `UIRT`), đồng thời lại được gọi trong `_evaluate()` trên `zip(*uir_tuple)` (vốn luôn có 3 phần tử).
- **Nguyên tắc SOLID/OOP liên quan:** SRP / OCP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-3 — `BaseMethod.__init__` từ chối mọi định dạng khác `"UIR"`
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `BaseMethod.__init__` kiểm tra `if fmt != "UIR": raise ValueError(...)`, làm `TemporalSplit(fmt="UIRT")` lỗi ngay lúc khởi tạo.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-7 — `BaseMethod.evaluate` ghi đè `self.diagnostics` và `unknown_item_interactions` luôn bằng 0
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `evaluate()` gán đè `self.diagnostics = result["diagnostics"]` làm mất các thống kê ở bước `build()`, đồng thời đếm `unknown_item_interactions` sau khi `build()` đã lọc bỏ unknown nên luôn trả về 0.
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-9 — `StratifiedSplit.split` unpack cứng 3 trường từ mỗi bản ghi
- **Trạng thái:** Chưa gặp *(tùy chọn P2 nếu mở rộng `StratifiedSplit` nhận `UIRT`)*
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `StratifiedSplit.split()` thực hiện `user_id, item_id, rating = row`, gây crash nếu truyền đầu vào `UIRT` 4 trường.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-11 — Hàm `ranking_eval` làm rơi mất thông tin `diagnostics`
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `ranking_eval()` chỉ trả về `(avg_results, user_results)` và bỏ qua `diagnostics` của evaluator, khiến `compare.py` không thu thập được số user được chấm hay số lượng unknown bị loại.
- **Nguyên tắc SOLID/OOP liên quan:** SRP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**
