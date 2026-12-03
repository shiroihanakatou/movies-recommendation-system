# Breakage Log — Vương Thành Phát (Data Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-1 — `Reader._filter` crash khi lọc dữ liệu `UIRT` (4 phần tử)
- **Trạng thái:** Đã ghi nhận test đỏ
- **Ngày / người ghi:**27/11/2026 — Vương Thành Phát
- **Thay đổi gây ra:** Hỗ trợ định dạng UIRT (4 trường) kết hợp bin_threshold trong Reader.
- **Test làm lộ lỗi & Traceback:** tests/test_reader.py::TestReader::test_uirt_bin_threshold_preserves_timestamp
ERROR: test_uirt_bin_threshold_preserves_timestamp (tests.test_reader.TestReader.test_uirt_bin_threshold_preserves_timestamp)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "E:\RCMST_1\movies-recommendation-system\tests\test_reader.py", line 61, in test_uirt_bin_threshold_preserves_timestamp
    filtered = reader._filter([("u1", "i1", 4.0, 300)])
  File "E:\RCMST_1\movies-recommendation-system\implement\data\reader.py", line 85, in _filter
    for u, i, r in tuples:
        ^^^^^^^
ValueError: too many values to unpack (expected 3, got 4)
- **Cái gì vỡ:** Reader._filter() bị crash ValueError khi bin_threshold is not None trên dữ liệu 4 trường UIRT; đồng thời Reader.read(fmt="UIRT") trước đó không đọc cột thứ 4.
- **Nguyên nhân gốc:** `Reader._filter` unpack cứng đúng 3 phần tử (`for u, i, r in tuples:`), gây lỗi `ValueError: too many values to unpack` khi gặp tuple 4 trường `(uid, iid, rating, timestamp)`.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:** Trong Reader.read(), khi fmt == "UIRT" kiểm tra len(tokens) >= 4, parse ts = int(float(tokens[3])) (lỗi thì ném DataFormatError). Trong Reader._filter(), đổi thành for t in tuples: và giữ các trường còn lại bằng (t[0], t[1], bin_r) + tuple(t[3:]).
- **Nếu thiết kế lại v1 thì sẽ làm gì:**Chỉ truy cập cột rating (t[2]) để nhị phân hóa và giữ nguyên phần đuôi của bản ghi thay vì unpack cứng độ dài tuple.
- **Commit / PR:** `fcf19a3` / PR #25 (`feat/data-uirt`, merged at `a4e8b25`)

---

### BRK-10 — `Dataset.__init__` nhận tham số `timestamps` nhưng bỏ qua âm thầm
- **Trạng thái:** Đã ghi nhận test đỏ
- **Ngày / người ghi:**27/11/2026 — Vương Thành Phát
- **Thay đổi gây ra:**Lưu và kiểm tra độ dài timestamps trong Dataset.__init__, bổ sung has_timestamps và Dataset.from_uirt.
- **Test làm lộ lỗi & Traceback:** tests/test_dataset.py::TestDataset::test_init_stores_timestamps_and_has_timestamps, test_init_timestamps_length_mismatch_raises_value_error

ERROR: test_init_stores_timestamps_and_has_timestamps (tests.test_dataset.TestDataset.test_init_stores_timestamps_and_has_timestamps)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "E:\RCMST_1\movies-recommendation-system\tests\test_dataset.py", line 94, in test_init_stores_timestamps_and_has_timestamps
    self.assertTrue(ds.has_timestamps)
                    ^^^^^^^^^^^^^^^^^
AttributeError: 'Dataset' object has no attribute 'has_timestamps'

======================================================================
FAIL: test_init_timestamps_length_mismatch_raises_value_error (tests.test_dataset.TestDataset.test_init_timestamps_length_mismatch_raises_value_error)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "E:\RCMST_1\movies-recommendation-system\tests\test_dataset.py", line 99, in test_init_timestamps_length_mismatch_raises_value_error
    with self.assertRaises(ValueError):
         ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
AssertionError: ValueError not raised

- **Cái gì vỡ:** Dataset.__init__ nhận tham số timestamps nhưng không lưu vào thuộc tính đối tượng, không có has_timestamps, và không báo ValueError khi độ dài timestamps khác num_ratings.
- **Nguyên nhân gốc:** Chữ ký `Dataset.__init__` đã khai báo tham số `timestamps` nhưng không lưu vào thuộc tính đối tượng và cũng không kiểm tra độ dài khớp với `num_ratings` (API hứa mà không làm).
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation
- **Cách sửa:**Trong Dataset.__init__, lưu self.timestamps = None if timestamps is None else np.asarray(timestamps, dtype=np.int64) và kiểm tra len(self.timestamps) == self.num_ratings (sai ném ValueError); thêm @property has_timestamps và @classmethod from_uirt().
- **Nếu thiết kế lại v1 thì sẽ làm gì:**Không khai báo tham số chưa cài đặt trong __init__, hoặc kiểm tra và lưu đầy đủ ngay từ đầu.
- **Commit / PR:** `fcf19a3` / PR #25 (`feat/data-uirt`, merged at `a4e8b25`)
