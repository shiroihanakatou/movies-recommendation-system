# Breakage Log — Trần Đình Hưng (Model Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-5 — `Recommender.rank` không ổn định khi hòa điểm (`argpartition` vs `argsort`)
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `Recommender.rank()` dùng `np.argpartition` (khi `k > 0`) và `np.argsort(...)[::-1]` (khi `k = -1`) mà không có quy tắc phá vỡ thế hòa (tie-break) cố định, khiến các model dễ trùng điểm như `PopularityRecommender` cho thứ tự xếp hạng không tất định.
- **Nguyên tắc SOLID/OOP liên quan:** LSP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-6 — `Recommender.fit` và `rate` giả định mọi mô hình đều dự đoán explicit rating
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** Lớp cha `Recommender` mặc định mọi model con đều tính được điểm dự đoán rating (`rate()`) và bắt buộc `train_set` phải có sẵn `min_rating`, `max_rating`, `global_mean`.
- **Nguyên tắc SOLID/OOP liên quan:** LSP / ISP
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**

---

### BRK-8 — `Recommender.save` loại bỏ `train_set` làm model dựa trên lịch sử (như `ItemKNN`) mất dữ liệu sau khi `load`
- **Trạng thái:** Chưa gặp *(chỉ kích hoạt nếu triển khai `ItemKNN`)*
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** *(tên test + dòng lỗi; viết test đỏ trước khi sửa)*
- **Cái gì vỡ:** *(test/hàm/kết quả)*
- **Nguyên nhân gốc:** `Recommender.save()` đưa `train_set` vào `ignored_attrs` để giảm dung lượng file `.pkl`, khiến các mô hình không tham số hóa (memory-based) như `ItemKNN` không còn lịch sử tương tác của user sau khi nạp lại ở `App`.
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**