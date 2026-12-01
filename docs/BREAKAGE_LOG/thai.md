# Breakage Log — Nguyễn Quốc Thái (Evaluation Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

## Phạm vi và nguồn bằng chứng

Kiểm tra ngày 01/12/2026 trên `movies-recommendation-system(3).zip`. Baseline đối chiếu là `movies-recommendation-system(2).zip` ngày 29/11/2026.

**Các test đỏ dưới đây được tái hiện khi review, sau khi tác giả đã implement Phase 1. Đây không phải bằng chứng lịch sử rằng tác giả đã viết test trước khi sửa.** Không có commit/PR hoặc log TDD gốc trong đầu vào để xác nhận trình tự đó.

Script tái hiện: `docs/review/check_breakages.py`. Cùng 5 test: baseline lỗi cả 5; bản Phase 1 qua cả 5. Output nguyên văn nằm trong `docs/review/baseline_red.txt` và `phase1_green.txt`.

---

### BRK-2 — `BaseMethod._validate_records` khóa cứng `len(row) != 3` và bị dùng chung cho cả `build` lẫn `_evaluate`
- **Trạng thái:** Đã sửa trong bản Phase 1; xác nhận bằng test khi review.
- **Ngày / người ghi:** 01/12/2026 — review phần Evaluation của Nguyễn Quốc Thái.
- **Thay đổi gây ra:** Mở rộng input từ UIR sang UIRT nhưng giữ uir_tuple nội bộ có 3 mảng.
- **Test làm lộ lỗi & Traceback:** `TestBreakages.test_BRK_2`, chạy trên baseline cũ.

```text
Traceback (most recent call last):
  File "/workspace/scratch/17ed3c405085/phase1_delivery/docs/review/check_breakages.py", line 13, in test_BRK_2
    self.assertEqual(BaseMethod()._validate_records([('u','i',4,100)], n_fields=4), {('u','i')})
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: BaseMethod._validate_records() got an unexpected keyword argument 'n_fields'
```
- **Cái gì vỡ:** Lời gọi kiểm tra nêu trong traceback; cùng lời gọi thành công trên bản Phase 1.
- **Nguyên nhân gốc:** `_validate_records` kiểm tra cứng `len(row) != 3` (làm hỏng `build()` khi nhận dữ liệu `UIRT`), đồng thời lại được gọi trong `_evaluate()` trên `zip(*uir_tuple)` (vốn luôn có 3 phần tử).
- **Nguyên tắc SOLID/OOP liên quan:** SRP / OCP
- **Cách sửa:** Thêm n_fields=3; build chọn 3/4 theo fmt, còn _validate giữ mặc định 3. Validate timestamp nguyên, loại bool.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách validation bản ghi đầu vào khỏi validation biểu diễn UIR nội bộ; có thể dùng Strategy theo format.
- **Commit / PR:** Chưa cung cấp; bổ sung hash/link thật trước khi nộp.

---

### BRK-3 — `BaseMethod.__init__` từ chối mọi định dạng khác `"UIR"`
- **Trạng thái:** Đã sửa trong bản Phase 1; xác nhận bằng test khi review.
- **Ngày / người ghi:** 01/12/2026 — review phần Evaluation của Nguyễn Quốc Thái.
- **Thay đổi gây ra:** Khởi tạo evaluation với fmt="UIRT".
- **Test làm lộ lỗi & Traceback:** `TestBreakages.test_BRK_3`, chạy trên baseline cũ.

```text
Traceback (most recent call last):
  File "/workspace/scratch/17ed3c405085/phase1_delivery/docs/review/check_breakages.py", line 15, in test_BRK_3
    BaseMethod(fmt='UIRT')
  File "/workspace/scratch/17ed3c405085/current_v2/movies-recommendation-system/implement/eval_methods/base_method.py", line 14, in __init__
    raise ValueError("This baseline only supports UIR data")
ValueError: This baseline only supports UIR data
```
- **Cái gì vỡ:** Lời gọi kiểm tra nêu trong traceback; cùng lời gọi thành công trên bản Phase 1.
- **Nguyên nhân gốc:** `BaseMethod.__init__` kiểm tra `if fmt != "UIR": raise ValueError(...)`, làm `TemporalSplit(fmt="UIRT")` lỗi ngay lúc khởi tạo.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:** Cho phép UIR/UIRT, lưu self.fmt; build chọn factory tương ứng.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Đăng ký format và strategy thay cho việc sửa danh sách điều kiện trong BaseMethod khi thêm format.
- **Commit / PR:** Chưa cung cấp; bổ sung hash/link thật trước khi nộp.

---

### BRK-7 — `BaseMethod.evaluate` ghi đè `self.diagnostics` và `unknown_item_interactions` luôn bằng 0
- **Trạng thái:** Đã sửa trong bản Phase 1; xác nhận bằng test khi review.
- **Ngày / người ghi:** 01/12/2026 — review phần Evaluation của Nguyễn Quốc Thái.
- **Thay đổi gây ra:** Cần theo dõi test trước/sau lọc unknown và giữ thống kê sau evaluate.
- **Test làm lộ lỗi & Traceback:** `TestBreakages.test_BRK_7`, chạy trên baseline cũ.

```text
Traceback (most recent call last):
  File "/workspace/scratch/17ed3c405085/phase1_delivery/docs/review/check_breakages.py", line 19, in test_BRK_7
    self.assertEqual(method.diagnostics['n_unknown_dropped'], 1)
                     ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
KeyError: 'n_unknown_dropped'
```
- **Cái gì vỡ:** Lời gọi kiểm tra nêu trong traceback; cùng lời gọi thành công trên bản Phase 1.
- **Nguyên nhân gốc:** `evaluate()` gán đè `self.diagnostics = result["diagnostics"]` làm mất các thống kê ở bước `build()`, đồng thời đếm `unknown_item_interactions` sau khi `build()` đã lọc bỏ unknown nên luôn trả về 0.
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation
- **Cách sửa:** build ghi 6 khóa mới; evaluate dùng update. n_unknown_dropped đếm interaction bị loại bởi unknown user hoặc item. unknown_item_interactions giữ nghĩa cũ nên vẫn bằng 0 sau build, đúng SPEC 4.4.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Phân biệt thống kê build và evaluate, xác định vòng đời diagnostics; reset kết quả evaluate khi build lại.
- **Commit / PR:** Chưa cung cấp; bổ sung hash/link thật trước khi nộp.

---

### BRK-9 — `StratifiedSplit.split` unpack cứng 3 trường từ mỗi bản ghi
- **Trạng thái:** Đã sửa trong bản Phase 1; xác nhận bằng test khi review.
- **Ngày / người ghi:** 01/12/2026 — review phần Evaluation của Nguyễn Quốc Thái.
- **Thay đổi gây ra:** Cho StratifiedSplit nhận UIRT (mục E1.8 tùy chọn đã được triển khai).
- **Test làm lộ lỗi & Traceback:** `TestBreakages.test_BRK_9`, chạy trên baseline cũ.

```text
Traceback (most recent call last):
  File "/workspace/scratch/17ed3c405085/phase1_delivery/docs/review/check_breakages.py", line 26, in test_BRK_9
    train, test = method.split([('u','i1',4,1),('u','i2',5,2)])
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/workspace/scratch/17ed3c405085/current_v2/movies-recommendation-system/implement/eval_methods/stratified_split.py", line 26, in split
    self._validate_records(interactions)
  File "/workspace/scratch/17ed3c405085/current_v2/movies-recommendation-system/implement/eval_methods/base_method.py", line 52, in _validate_records
    raise ValueError("Each interaction must contain (user_id, item_id, rating)")
ValueError: Each interaction must contain (user_id, item_id, rating)
```
- **Cái gì vỡ:** Lời gọi kiểm tra nêu trong traceback; cùng lời gọi thành công trên bản Phase 1.
- **Nguyên nhân gốc:** `StratifiedSplit.split()` thực hiện `user_id, item_id, rating = row`, gây crash nếu truyền đầu vào `UIRT` 4 trường.
- **Nguyên tắc SOLID/OOP liên quan:** OCP
- **Cách sửa:** split validate số trường theo fmt và lấy user bằng row[0], giữ nguyên row khi chia.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Split chỉ phụ thuộc user và các trường cần thiết, không unpack toàn bộ record theo độ dài cố định.
- **Commit / PR:** Chưa cung cấp; bổ sung hash/link thật trước khi nộp.

---


**Lưu ý tái hiện:** baseline dừng ở validator 3 trường trước khi đến dòng unpack. Traceback ghi đúng lỗi đầu tiên quan sát được; không thay bằng traceback unpack giả định. Test dùng __new__ để cô lập split, không phải cách khởi tạo trong production.
### BRK-11 — Hàm `ranking_eval` làm rơi mất thông tin `diagnostics`
- **Trạng thái:** Đã sửa trong bản Phase 1; xác nhận bằng test khi review.
- **Ngày / người ghi:** 01/12/2026 — review phần Evaluation của Nguyễn Quốc Thái.
- **Thay đổi gây ra:** Bên gọi cần diagnostics trong khi API v1 chỉ trả 2 phần tử.
- **Test làm lộ lỗi & Traceback:** `TestBreakages.test_BRK_11`, chạy trên baseline cũ.

```text
Traceback (most recent call last):
  File "/workspace/scratch/17ed3c405085/phase1_delivery/docs/review/check_breakages.py", line 32, in test_BRK_11
    result = ranking_eval(model,[Recall(1)],method.train_set,method.test_set,return_diagnostics=True)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: ranking_eval() got an unexpected keyword argument 'return_diagnostics'
```
- **Cái gì vỡ:** Lời gọi kiểm tra nêu trong traceback; cùng lời gọi thành công trên bản Phase 1.
- **Nguyên nhân gốc:** `ranking_eval()` chỉ trả về `(avg_results, user_results)` và bỏ qua `diagnostics` của evaluator, khiến `compare.py` không thu thập được số user được chấm hay số lượng unknown bị loại.
- **Nguyên tắc SOLID/OOP liên quan:** SRP
- **Cách sửa:** Thêm return_diagnostics=False ở cuối chữ ký; True trả thêm result["diagnostics"]. Metrics rỗng trả ([],[],{}) nếu bật cờ. Hàm không fit/transform model.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Thiết kế đối tượng kết quả chứa metrics và diagnostics; vẫn cần adapter nếu phải giữ API tuple v1.
- **Commit / PR:** Chưa cung cấp; bổ sung hash/link thật trước khi nộp.

**Phạm vi diagnostics:** ranking_eval chỉ có Dataset đã lọc, nên trả thống kê _evaluate; không thể khôi phục n_test_raw/n_unknown_dropped. Bên gọi cần lấy các khóa đó từ eval_method.diagnostics.
