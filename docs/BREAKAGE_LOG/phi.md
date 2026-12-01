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
- **Trạng thái:** Đã sửa
- **Ngày / người ghi:** 01/12/2026 — Lê Thanh Phi
- **Thay đổi gây ra:** Bổ sung `TemporalSplit` (`UIRT`), `PopularityRecommender` (mô hình không dự đoán rating) và `diagnostics` chuẩn hóa trong v2; yêu cầu chạy ứng dụng lẫn benchmark linh hoạt qua tham số dòng lệnh (`--split`, `--model`/`--models`, `--seed`/`--seeds`, `--factors`, `--test-size`, `--out`) và xuất kết quả thực nghiệm ra CSV.
- **Test làm lộ lỗi & Traceback:**
  - Test (`main.py`): `tests/test_main.py::TestMainCLI::test_main_entrypoint_supports_temporal_and_popularity`
  - Traceback:
    ```text
    Traceback (most recent call last):
        File "C:\Users\Dell\Desktop\projects\movies-recommendation-system\tests\test_main.py", line 24, in test_main_entrypoint_supports_temporal_and_popularity
            from main import main
    ImportError: cannot import name 'main' from 'main' (C:\Users\Dell\Desktop\projects\movies-recommendation-system\main.py)
    ```
  - Ghi chú (`compare.py`): Tương tự `main.py`, kịch bản `compare.py` ở v1 cũng viết dạng script cứng ở cấp module (không có hàm `main(argv)` hay `argparse`), không thể chọn `temporal` split, `PopularityRecommender` hoặc xuất CSV; kịch bản kiểm thử tự động được bổ sung tại `tests/test_compare.py` (task `D2.3`).
- **Cái gì vỡ:**
  - Tại `main.py`: Không thể truyền cấu hình động hoặc gọi hàm khởi chạy có kiểm soát từ test/CLI; toàn bộ pipeline huấn luyện và vòng lặp `App.run()` tự động kích hoạt ngay khi `import main`.
  - Tại `compare.py`: Không thể chạy benchmark trên `TemporalSplit` (`UIRT`) hoặc các mô hình không có tham số `factors` (như `PopularityRecommender`); luồng cũ bỏ qua `diagnostics` của `ranking_eval()`, import cứng `cornac` ngay đầu file, dựng lại split nhiều lần trên cùng một `seed`, và chỉ in bảng console mà không lưu được tệp CSV phục vụ tổng hợp số liệu.
- **Nguyên nhân gốc:** Cả hai tệp điều phối cấp cao (`main.py` và `compare.py`) đều được thiết kế theo kiểu script thủ tục gắn chặt với bộ ba `MF` + `StratifiedSplit` + `fmt="UIR"`, đồng thời trộn lẫn phần phân tích cấu hình với phần thực thi thuật toán.
- **Nguyên tắc SOLID/OOP liên quan:**
  - **Open/Closed Principle (OCP):** Mỗi lần bổ sung mô hình mới (`PopularityRecommender`, `ItemKNN`) hoặc phương pháp chia dữ liệu mới (`TemporalSplit`) đều buộc phải sửa trực tiếp mã nguồn khởi tạo tại cả `main.py` và `compare.py`.
  - **Dependency Inversion Principle (DIP):** Hai điểm khởi chạy cấp cao phụ thuộc trực tiếp vào các lớp triển khai cụ thể (`MF`, `StratifiedSplit`) thay vì phụ thuộc vào lớp trừu tượng (`Recommender`, `BaseMethod`) và các bộ đăng ký/khởi tạo (`SPLIT_REGISTRY`, `MODEL_REGISTRY` / `build_model`).
- **Cách sửa:**
  - **Đối với `main.py`:** Đóng gói luồng điều phối vào `parse_args(argv)` và `main(argv=None)` kèm `if __name__ == "__main__": main()`; tự động chuyển đổi định dạng `UIR`/`UIRT` theo `--split` và khởi tạo đối tượng qua `SPLIT_REGISTRY` / `build_model` (có fallback an toàn).
  - **Đối với `compare.py`:** Tách thành `parse_args(argv)`, `run(...)` và `main(argv=None)` với `argparse`; tái sử dụng một đối tượng split cho mọi mô hình trong cùng `seed`; phân tách mô hình dùng `factors` (`mf`, `cornac_mf`) với mô hình không dùng `factors` (`popularity`); chuyển `cornac` sang lazy import và kiểm tra khớp ID mapping thực tế trong `CornacModel.fit()`; ép đơn luồng (`OMP/OPENBLAS/MKL/NUMEXPR = 1`) trước khi nạp NumPy; thu thập đầy đủ `diagnostics` qua `ranking_eval(..., return_diagnostics=True)` và xuất ra `results/<split>_<yyyymmdd-hhmm>.csv`.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách biệt hoàn toàn lớp cấu hình CLI (`parse_args`) khỏi hàm thực thi (`main`) ngay từ đầu, không đặt logic I/O hay huấn luyện ở phạm vi toàn cục của module, và sử dụng Registry/Factory Pattern để ánh xạ tên thuật toán/phương pháp chia sang lớp cụ thể.
- **Commit / PR:** PR `feat/service-main-cli` (`main.py`) & PR `feat/benchmark-compare-cli` (`compare.py`)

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