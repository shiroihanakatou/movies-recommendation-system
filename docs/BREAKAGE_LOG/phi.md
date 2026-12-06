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
- **Commit / PR:** PR #21 (`fe1a94f`)

---

### BRK-12 — `main.py` và `compare.py` khóa cứng thuật toán `MF`, `StratifiedSplit` và định dạng `UIR`
- **Trạng thái:** Đã gặp
- **Ngày / người ghi:** 01/12/2026 (cập nhật `compare.py`: 02/12/2026) — Lê Thanh Phi
- **Thay đổi gây ra:** Bổ sung `TemporalSplit` (`UIRT`) và `PopularityRecommender` trong v2, yêu cầu cấu hình động qua tham số dòng lệnh cho cả ứng dụng phục vụ (`main.py`) lẫn trình chạy benchmark (`compare.py`).
- **Test làm lộ lỗi & Traceback:**
  - Test 1 (`main.py`): `tests/test_main.py::TestMainCLI::test_main_entrypoint_supports_temporal_and_popularity`
    ```text
    Traceback (most recent call last):
        File "C:\Users\Dell\Desktop\projects\movies-recommendation-system\tests\test_main.py", line 24, in test_main_entrypoint_supports_temporal_and_popularity
            from main import main
    ImportError: cannot import name 'main' from 'main' (C:\Users\Dell\Desktop\projects\movies-recommendation-system\main.py)
    ```
  - Test 2 (`compare.py`): `tests/test_compare.py::TestCompareCLI::test_parse_args_default_values`
    ```text
    Traceback (most recent call last):
        File "C:\Users\Dell\Desktop\projects\movies-recommendation-system\tests\test_compare.py", line 16, in test_parse_args_default_values
            from compare import parse_args
    ImportError: cannot import name 'parse_args' from 'compare' (C:\Users\Dell\Desktop\projects\movies-recommendation-system\compare.py)
    ```
- **Cái gì vỡ:**
  - Tại `main.py`: không thể truyền cấu hình động từ CLI/test; toàn bộ pipeline huấn luyện và vòng lặp `App.run()` tự chạy ngay khi `import main`.
  - Tại `compare.py`: không thể chọn phương pháp chia (`temporal`), thêm mô hình mới (`popularity`), tùy biến lưới tham số từ CLI hay xuất kết quả CSV; ngoài ra vòng lặp dựng lại `StratifiedSplit` 3 lần cho cùng một `seed` ở các mức `k` khác nhau.
- **Nguyên nhân gốc:** Cả hai điểm vào đều viết theo dạng thủ tục gắn cứng các lớp cụ thể (`MF`, `StratifiedSplit`) và định dạng `fmt="UIR"` (ở `compare.py` dòng 90, 92–98 và dòng 144).
- **Nguyên tắc SOLID/OOP liên quan:**
  - **Open/Closed Principle (OCP):** Mỗi khi bổ sung mô hình (`Popularity`, `ItemKNN`) hoặc phương pháp chia (`TemporalSplit`) đều phải sửa trực tiếp mã nguồn vòng lặp khởi tạo ở cả `main.py` và `compare.py`.
  - **Dependency Inversion Principle (DIP):** Các module điều phối cấp cao phụ thuộc trực tiếp vào lớp cài đặt cụ thể thay vì phụ thuộc vào các bảng đăng ký/factory trừu tượng (`SPLIT_REGISTRY`, `build_model`).
- **Cách sửa:**
  - Đóng gói luồng điều phối thành `main(argv=None)` + `parse_args(argv)` kèm `if __name__ == "__main__": main()` ở cả hai tệp.
  - Tra cứu động phương pháp chia qua `SPLIT_REGISTRY` và khởi tạo mô hình qua `build_model` (kèm fallback an toàn); giữ đặc cách `cornac_mf` làm mốc đối chiếu trong `compare.py`.
  - Tách `compare.py` theo SRP thành `parse_args`, `run_benchmark`, `print_report`, `write_csv`; dựng split đúng 1 lần mỗi `seed` và xuất CSV 13 cột kèm `diagnostics` từ `ranking_eval(..., return_diagnostics=True)`.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách cấu hình tham số (`parse_args`) khỏi luồng thực thi chính ngay từ đầu, và thiết kế runner nhận factory/registry để khởi tạo mô hình và bộ chia dữ liệu thay vì gọi trực tiếp constructor cụ thể.
- **Commit / PR:** PR #31 (`5f78512`), PR #34 (`652a846`)

---

### BRK-13 — Sai lệch giữa Báo cáo Đồ án 1 và mã nguồn `compare.py` khi tích hợp benchmark v2
- **Trạng thái:** Đã gặp
- **Ngày / người ghi:** 02/12/2026 — Lê Thanh Phi
- **Thay đổi gây ra:** Đối chiếu mã nguồn `compare.py` v1 (144 dòng) với các mô tả trong Báo cáo Đồ án 1 (Mục 6.1.5, 6.4.2, 6.6) trước khi mở rộng trình benchmark sang đa mô hình (`mf`, `popularity`, `itemknn`, `cornac_mf`) và đa phương pháp chia dữ liệu (`stratified`, `temporal`) ở v2.
- **Test làm lộ lỗi & Traceback:**
  - *Cơ chế phát hiện:* Không phát sinh exception crash ở v1 mà lộ ra qua rà soát đối chiếu code–báo cáo (task T0.7) và được khóa hành vi bằng bộ kiểm thử tự động trong `tests/test_compare.py` (kiểm tra cấu hình biến môi trường số luồng, lazy import `cornac` và kiểm tra ánh xạ ID qua `CornacModel._verify_mapping`).
  - *Kết quả kiểm chứng thực tế trên MovieLens (`seed = 1, 42, 3005`):*
    - **Lần 1 (02/12/2026, kiểm chứng sớm trước khi chốt S2.4):** Pass 100% (`OK: CornacDataset ID mapping khop 100% tren ca 3 seed (1, 42, 3005).`), xác nhận `num_users`, `num_items` và ánh xạ `uid_map`, `iid_map` của `CornacDataset.from_uir()` trùng khớp 1-1 (`0..N-1`) với `Dataset` nội bộ.
    - **Lần 2 (nghiệm thu CLI sau tích hợp):** Pass 100% trên cả lệnh mặc định `python compare.py` (18 lượt chạy) lẫn `python compare.py --split temporal ...` (21 lượt chạy); bảng `SUMMARY` khớp Bảng 6.5 và các cột `diagnostics` trong CSV khớp Bảng 6.2 của Báo cáo Đồ án 1.
- **Cái gì vỡ:**
  1. **Thiếu kiểm tra ánh xạ ID của Cornac (Mục 6.4.2):** Báo cáo nêu script kiểm tra index trong `CornacDataset` trùng index nội bộ trên 3 seed và xuất `mapping_checks.json`, nhưng `compare.py` v1 truyền thẳng `zip(*train_set.uir_tuple)` vào `CornacDataset.from_uir()` mà không có bước xác minh nào, tiềm ẩn rủi ro lệch chỉ số âm thầm nếu thư viện thay đổi thứ tự lập chỉ mục.
  2. **Thiếu cấu hình giới hạn số luồng (Mục 6.1.5):** Báo cáo nêu các biến `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS` được đặt bằng `1` trước khi import thư viện tính toán, nhưng mã nguồn v1 không thiết lập các biến này.
  3. **Phụ thuộc cứng vào `cornac`:** `compare.py` v1 đặt `import cornac` ở cấp module (dòng 7–8), khiến toàn bộ tiến trình benchmark phụ thuộc vào thư viện đối chiếu bên ngoài ngay cả khi người dùng chỉ chạy các mô hình nội bộ (`mf`, `popularity`, `itemknn`).
- **Nguyên nhân gốc:** `compare.py` v1 được viết như một kịch bản thử nghiệm đơn lẻ cho Đồ án 1, ngầm giả định `CornacDataset.from_uir()` luôn bảo toàn thứ tự chỉ số nguyên `0..N-1` đầu vào và giả định thư viện `cornac` luôn cần nạp sẵn cho mọi kịch bản thực nghiệm.
- **Nguyên tắc SOLID/OOP liên quan:**
  - **Dependency Inversion Principle (DIP) & Interface Segregation Principle (ISP):** Module điều phối benchmark (`compare.py`) bị ràng buộc cứng (`eager import`) vào thư viện đối chiếu ngoại vi (`cornac`) ngay cấp module thay vì chỉ nạp bên trong thành phần adapter `CornacModel` khi mô hình này thực sự được chọn.
  - **Encapsulation & Defensive Programming (Lập trình phòng vệ):** Lớp adapter `CornacModel` chưa tự đóng gói cơ chế kiểm tra bất biến (`invariant check`) của bảng ánh xạ ID ngay sau khi chuyển đổi dữ liệu sang định dạng của thư viện ngoài.
- **Cách sửa:**
  - Đặt vòng lặp `os.environ.setdefault(..., "1")` cho 4 biến môi trường (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`) ở ngay đầu `compare.py`, trước `import numpy` và trước mọi import từ `implement`.
  - Chuyển `import cornac` sang cơ chế lazy import bên trong `CornacModel.__init__()` và `CornacModel.fit()`.
  - Bổ sung `@staticmethod CornacModel._verify_mapping(cornac_dataset, train_set)` trong `fit()` để đối chiếu `num_users`, `num_items` và ánh xạ `0..N-1` của `uid_map`, `iid_map` (ném `RuntimeError` nếu lệch; kiểm tra trực tiếp trong bộ nhớ thay vì xuất file JSON).
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách adapter của thư viện đối chiếu (`CornacModel`) thành module riêng với cơ chế lazy import ngay từ đầu, tích hợp sẵn hàm kiểm tra bất biến ánh xạ ID (`_verify_mapping`) bên trong bước dựng dataset của adapter, và thiết lập biến môi trường giới hạn luồng tại điểm khởi chạy benchmark trước khi nạp các thư viện tính toán số học.
- **Commit / PR:** PR #34 (`652a846`)