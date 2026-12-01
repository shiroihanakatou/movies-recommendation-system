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
- **Trạng thái:** Đã gặp
- **Ngày / người ghi:** 01/12/2026 — Lê Thanh Phi
- **Thay đổi gây ra:** Bổ sung `TemporalSplit` (`UIRT`) và `PopularityRecommender` trong v2, yêu cầu cấu hình linh hoạt qua tham số dòng lệnh (`--split`, `--model`, `--seed`, `--factors`, `--test-size`).
- **Test làm lộ lỗi & Traceback:**
    - Test: `tests/test_main.py::TestMainCLI::test_main_entrypoint_supports_temporal_and_popularity`
    - Traceback:
    ```text
    Traceback (most recent call last):
        File "C:\Users\Dell\Desktop\projects\movies-recommendation-system\tests\test_main.py", line 24, in test_main_entrypoint_supports_temporal_and_popularity
            from main import main
    ImportError: cannot import name 'main' from 'main' (C:\Users\Dell\Desktop\projects\movies-recommendation-system\main.py)
    ```
- **Cái gì vỡ:** Không thể truyền cấu hình động hoặc gọi hàm khởi chạy có kiểm soát từ test/CLI; toàn bộ pipeline huấn luyện và vòng lặp `App.run()` tự động kích hoạt ngay khi `import main`.
- **Nguyên nhân gốc:** `main.py` viết dạng script chạy thẳng ở cấp module, gắn cứng `MF`, `StratifiedSplit` và định dạng `fmt="UIR"`.
- **Nguyên tắc SOLID/OOP liên quan:**
  - **Open/Closed Principle (OCP):** Mỗi lần thêm mô hình (`Popularity`, `ItemKNN`) hoặc phương pháp chia (`TemporalSplit`) đều phải sửa trực tiếp mã nguồn khởi tạo tại `main.py`.
  - **Dependency Inversion Principle (DIP):** Điểm khởi chạy cấp cao phụ thuộc trực tiếp vào các lớp cụ thể (`MF`, `StratifiedSplit`) thay vì các registry/factory trừu tượng.
- **Cách sửa:** Đóng gói luồng điều phối vào `main(argv=None)` kèm `if __name__ == "__main__": main()`, sử dụng `argparse` và tra cứu qua `SPLIT_REGISTRY` / `build_model` (kèm fallback an toàn).
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách cấu hình thành hàm `parse_args(argv)` và hàm khởi chạy `main(argv=None)` ngay từ đầu, không đặt logic thực thi I/O ở phạm vi toàn cục của module.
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