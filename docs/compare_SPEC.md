# compare.py: Đặc tả chi tiết (v1 → v2)
 
> **Trạng thái:** bản cuối (23/11/2026), đầu ra task T0.7; các quyết định T0.6 đã chốt ở mục 9. **Chủ sở hữu:** Phi (tác giả `compare.py`). **Kiểm thử & thực nghiệm:** Phát.
> **Lưu trữ:** đặc tả này ghi lại yêu cầu và quyết định ở giai đoạn triển khai. Các checklist `[ ]` bên dưới là checklist thiết kế ban đầu, không phải danh sách việc còn mở; dùng `compare.py` và README để xem cách chạy hiện tại.
> **Vị trí trong bộ tài liệu:** đặc tả chi tiết của [`SPEC.md`](SPEC.md) mục 6.4. Giao diện (CLI, cột CSV) **không vượt quá** SPEC 6.4; chỗ SPEC còn bỏ ngỏ ("...") được làm rõ ở mục 3.6 và phải sửa lại trong SPEC cùng PR (G2).
> **Task liên quan:** T0.7, S2.4, S2.5, S2.3, D2.3, X3.1, X3.2, X3.6. **Điểm vỡ:** BRK-12 (Phi; `main.py`, `compare.py`); BRK-11 (Thái; `ranking_eval`, được `compare.py` sử dụng).
> **Đã đối chiếu với:** `compare.py` v1 (144 dòng, đã đọc từng dòng), `SPEC.md` 0.3 (mục 0.1 hàng 17-20, 4.4, 5.4, 6.2, 6.4, 8, 9, 10), `TODO.md` (T0.7, S2.x, D2.3, X3.x, mục 4), `README.md` (mục 6.2).
> **Báo cáo Đồ án 1** (`main.pdf`, 67 trang): đã đọc đầy đủ chương 6 và các đoạn nhắc `compare.py`, `ranking_eval`, `diagnostics` ở chương 1, 2, 4; tài liệu này khớp với báo cáo (xem mục 2 và phụ lục B). **Chưa thấy:** mã nguồn `ranking_eval`, `Dataset`, `MF`.
> Nếu code khác tài liệu này: **sửa tài liệu trong cùng PR** (G2).
 
---
 
## 0. Mục tiêu, phạm vi và nguyên tắc áp dụng
 
`compare.py` là **trình điều phối thực nghiệm đối chuẩn (Benchmark Runner)** thuộc module Service, CLI, Benchmark (SPEC mục 6), tách biệt khỏi luồng phục vụ (`main.py` / `App` / `Experiment`).
 
**Trong phạm vi:** đo `Recall@10`, `NDCG@10`, `train_s`, `rank_s` trên nhiều tổ hợp split × model × factors × seed; dùng `cornac.models.MF` làm **mốc đối chiếu** cho `MF` tự triển khai trên cùng split và cùng `ranking_eval` (không thuộc protocol chính, README mục 6.2).
 
**Ngoài phạm vi:** lưu checkpoint `.pkl`; adapter Cornac cho `Popularity` / `ItemKNN`; sửa thuật toán `MF` (G6); sửa `Result` (SPEC 6.3); tách seed của split khỏi seed của model (báo cáo 6.1.4); đồng bộ lịch decay giữa Self MF và Cornac MF (báo cáo 6.4.2, 6.5.4): giữ như v1.
 
| Hạng mục | v1 | v2 |
|---|---|---|
| Split | `StratifiedSplit` hard-code | `--split {stratified,temporal}` qua `SPLIT_REGISTRY` |
| Model | `MF` và `CornacModel` hard-code | `--models` qua `build_model` + khóa đặc biệt `cornac_mf` |
| Dữ liệu | `fmt="UIR"` | `UIR` (stratified) / `UIRT` (temporal) |
| Cấu hình | hằng số (`CONFIGS`, `SEEDS`) | CLI; hằng số v1 thành giá trị mặc định |
| Đầu ra | console | console + CSV |
| Môi trường đo | không ép số luồng | ép số luồng = 1 trước `import numpy` |
| `cornac` | import ở đầu file | import lười |
 
| Nguyên tắc | Hệ quả cho `compare.py` |
|---|---|
| **G1** Tương thích ngược | `python compare.py` không tham số cho đúng lưới v1: `stratified`, `mf,cornac_mf`, 3 factors × 3 seed = **18 lượt**, DETAILS 18 dòng, SUMMARY 6 dòng, cùng tiêu đề bảng (`DETAIL_HEADER`, `SUMMARY_HEADER`) |
| **G2** Contract trước, code sau | Sửa SPEC 6.4 cùng PR (mục 3.6) |
| **G3** Ghi log mỗi lần vỡ | BRK-12 ghi ở `docs/BREAKAGE_LOG/phi.md`, có test đỏ + traceback (mục 7) |
| **G4** Bám phong cách v1/Cornac | Giữ `train_s`, `rank_s`, `ranking_eval`, `METRICS`, hằng `UPPER_CASE`, 4 dấu cách |
| **G5** Không thêm dependency | Chỉ dùng thư viện chuẩn (`argparse`, `csv`, `pathlib`, `datetime`, `statistics`) |
| **G6** Không sửa `MF` | `learning_rate = 0.01`, `lambda_reg = 0.02`, `max_iter = 20` giữ nguyên |
 
---
 
## 1. Hiện trạng v1 (đối chiếu `compare.py` thật, 144 dòng)
 
### 1.1 Luồng 5 bước
 
1. **Cấu hình (dòng 1-32).** Import `numpy`, `cornac`, module nội bộ; hằng số `SEEDS = (1, 42, 3005)`, `CONFIGS` (k ∈ {10, 20, 50}, `max_iter = 20`), `LEARNING_RATE = 0.01`, `LAMBDA_REG = 0.02`, `METRICS = (Recall(10), NDCG(10))`, `DETAIL_HEADER`, `SUMMARY_HEADER`.
2. **Adapter `CornacModel` (dòng 35-65).** Bọc `CornacMF`; `fit()` dựng `CornacDataset.from_uir(zip(*train_set.uir_tuple), seed=...)` rồi chép `num_users`, `num_items`, `uid_map`, `iid_map` từ `train_set`; `rank()` lấy `self.model.score(user_idx)` rồi `np.argsort(scores)[::-1]`.
3. **`evaluate(model, split)` (dòng 68-82).** `perf_counter()` đo riêng `model.fit()` (`train_seconds`, gồm cả bước tạo `CornacDataset`) và `ranking_eval()` (`rank_seconds`); `model.transform()` nằm ngoài hai khoảng đo.
4. **`run(data)`, phần chạy lưới (dòng 85-111).** `for config in CONFIGS: for seed in SEEDS:` dựng `StratifiedSplit(data=data, seed=seed, fmt="UIR")`, dùng chung cho `("Self MF", MF(...))` và `("Cornac MF", CornacModel(...))`; mỗi lượt thêm một dict vào `results`.
5. **`run(data)`, phần in (dòng 113-140) và `__main__` (143-144).** In DETAILS (18 dòng, thứ tự k → seed → model); gom theo `(model, k)` in SUMMARY (6 dòng) với mean và `statistics.stdev`; chạy bằng `run(movielens.load_feedback())`.
### 1.2 Giải phẫu
 
| Dòng | Thành phần | Hạn chế khi lên v2 |
|---|---|---|
| 3-13 | Import trực tiếp `cornac` (dòng 7-8), `StratifiedSplit` (11), `MF` (13) | Không ép số luồng; lệ thuộc cứng vào `cornac` |
| 16-32 | Hằng số | Không tùy biến từ dòng lệnh |
| 35-65 | `CornacModel` | Không kiểm tra `uid_map` / `iid_map` của `CornacDataset` |
| 68-82 | `evaluate` | `scores, _ = ranking_eval(...)`: bỏ `user_results`, và `diagnostics` không được trả về (BRK-11) |
| 85-111 | Chạy lưới | Hard-code `MF`, `StratifiedSplit`, `fmt="UIR"` (BRK-12); dựng lại split 3 lần cho 3 mức k của cùng một seed |
| 113-140 | In báo cáo | `stdev` ném `StatisticsError` khi chỉ có 1 seed; không có CSV |
| 143-144 | `__main__` | `load_feedback()` mặc định `UIR`, không nhận tham số |
 
**Hợp đồng ngầm giữa `CornacModel` và `ranking_eval` (duck typing, không kế thừa `Recommender`):** thuộc tính `name`, `is_fitted`, `num_users`, `num_items`, `uid_map`, `iid_map`; phương thức `fit(train_set)`, `transform(test_set)`, `rank(user_idx, item_indices=None, k=-1)`. Chữ ký `rank` đúng tên tham số vì evaluator gọi bằng keyword (SPEC mục 1). Mọi thay đổi `CornacModel` phải giữ các tên này.
 
---
 
## 2. Kiểm toán sai lệch giữa Báo cáo Đồ án 1 và code thật
 
Hàng 1 là khẳng định trong báo cáo mà **không có trong code** (đã xác nhận trên file thật: không có kiểm tra mapping, không ghi `mapping_checks.json`). Hàng 2: `compare.py` không có `os.environ`, nhưng báo cáo chỉ nói các biến "được đặt" mà không nói đặt ở đâu nên chưa kết luận được là sai.
 
| # | Hạng mục | Báo cáo Đồ án 1 nói | Code thật v1 | Xử lý ở v2 | SPEC 6.4 / BRK |
|---|---|---|---|---|---|
| 1 | Kiểm tra ID mapping | 6.4.2: đã kiểm tra toàn bộ mapping user và item ở cả ba seed (index trong Dataset Cornac trùng index đầu vào), lưu `mapping_checks.json` | Không có; dòng 50 đưa thẳng dữ liệu vào `from_uir` | Kiểm tra trong `CornacModel.fit()`, sai ⇒ `RuntimeError`; **không** ghi JSON (mục 3.4) | mục 1 |
| 2 | Giới hạn số luồng | 6.1.5: `OMP`, `OpenBLAS`, `MKL`, `NumExpr` = 1 trước khi import thư viện (không nói đặt ở đâu) | `compare.py` không đặt | `os.environ.setdefault(..., "1")` đầu file (mục 3.1) | mục 2 |
| 3 | Khóa cứng split & model | Kiến trúc mở rộng được | Dòng 90, 92-98 hard-code | `SPLIT_REGISTRY`, `build_model`, CLI | mục 3, **BRK-12** |
| 4 | Mất diagnostics | 6.5.1: báo cáo số interaction bị loại và số user được chấm, không chỉ metric cuối | `ranking_eval` chỉ trả `(scores, user_results)`; `BaseMethod.diagnostics` của v1 không đếm unknown đã bị lọc lúc `build()` (báo cáo 4.2) | `return_diagnostics=True`, ghi vào CSV | mục 4, **BRK-11** |
| 5 | Import thư viện ngoài | Cornac chỉ là mốc đối chiếu | Dòng 7-8 import ở cấp module | Import lười (mục 3.1) | mục 5 |
 
**Hệ quả cho báo cáo v2**
- **Phi xác nhận cách chạy v1:** biến thread có được đặt từ shell / script khởi chạy không? Có ⇒ số đo v1 hợp lệ và `setdefault` ở v2 cho cùng điều kiện. Không ⇒ khẳng định ở 6.1.5 sai và không so trực tiếp `train_s` / `rank_s` v1 với v2.
- Câu cuối mục 6.6 ("Mapping đã được kiểm tra") cũng dựa vào mapping check; chỉ giữ sau khi mục 3.4 đã kiểm chứng trên dữ liệu thật.
- X3.1 chạy lưới trên **một máy** và ghi theo 6.1.5: CPU, RAM, hệ điều hành, phiên bản Python / NumPy / SciPy / Cornac, giá trị 4 biến thread (ghi tay vào báo cáo, không cần code).
- Báo cáo v2 chỉ được viết "có kiểm tra mapping và ép thread" **sau khi** S2.4 đưa hai cơ chế này vào code, và mô tả mapping check đúng như thực tế (kiểm tra trong bộ nhớ, không lưu JSON). Khi sửa báo cáo: bỏ câu về `mapping_checks.json` ở 6.4.2; ở 6.4.3 thêm rằng bước kiểm tra nằm trong `fit()` nên được tính vào `train_s` của Cornac.
---
 
## 3. Hợp đồng v2 (cho S2.4, S2.5)
 
> `compare.py` giữ **4 dấu cách** (đã xác nhận trên file v1). Docstring **tiếng Việt, NumPy-style** cho mọi hàm/lớp công khai **mới** (SPEC mục 1). Tên đánh dấu *(đề xuất)* do tài liệu này đặt.
 
### 3.1 Môi trường & import
 
Ngay đầu file, **trước `import numpy` và trước mọi import từ `implement`** (vì `implement/__init__.py` import eager các package kéo theo numpy, SPEC 0.1 hàng 29):
 
```python
import os
 
for _env_var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_env_var, "1")
```
 
- `setdefault` để không ghi đè cấu hình từ shell. Chỉ có tác dụng khi `compare.py` là điểm vào của tiến trình.
- **Import lười:** xóa dòng 7-8. `CornacMF` import trong `CornacModel.__init__()`, `CornacDataset` import trong `CornacModel.fit()`. Thiếu `cornac` ⇒ `ImportError` có hướng dẫn `pip install cornac` ném từ `__init__()`.
### 3.2 CLI (đúng SPEC 6.4)
 
```text
python compare.py [--split {stratified,temporal}] [--models mf,popularity,cornac_mf]
                  [--factors 10,20,50] [--seeds 1,42,3005] [--out results/]
```
 
| Tham số | Kiểu | Mặc định (G1) | Quy tắc |
|---|---|---|---|
| `--split` | `str` ∈ `{stratified, temporal}` | `stratified` | `temporal` ⇒ `load_feedback(fmt="UIRT")`; `stratified` ⇒ `fmt="UIR"` |
| `--models` | danh sách, phân cách `,` | `mf,cornac_mf` | Khóa trong `MODEL_REGISTRY` hoặc `cornac_mf` |
| `--factors` | danh sách số nguyên | `10,20,50` | Chỉ áp dụng cho `mf`, `cornac_mf` |
| `--seeds` | danh sách số nguyên | `1,42,3005` | Truyền cho split và cho model có tham số `seed` |
| `--out` | thư mục | `results/` | Tự tạo: `Path(out).mkdir(parents=True, exist_ok=True)` |
 
Không có `--test-size`: v1 không truyền `test_size`, `compare.py` v2 tiếp tục dùng mặc định của split.
 
**Giá trị sai**
- `--split` ngoài tập cho phép ⇒ `argparse` (`choices`) thoát `SystemExit(2)`.
- `--factors` / `--seeds` không phải số nguyên ⇒ `argparse` tự thoát (`type=int` cho từng phần tử); **không** thêm kiểm tra khoảng giá trị.
- `--models` có tên ngoài `MODEL_REGISTRY` ∪ `{cornac_mf}` ⇒ kiểm tra **sau khi parse**, ném `ValueError` liệt kê tên hợp lệ (cùng kiểu lỗi với `build_model`, SPEC 5.4).
**Lệnh cho lưới thí nghiệm (TODO mục 4, X3.1), chạy cho từng `--split`**
 
| Lưới | Tham số | Số lượt / split | Tổng |
|---|---|---|---|
| Đầy đủ | `--models mf,popularity,cornac_mf --factors 10,20,50 --seeds 1,42,3005` | 21 (24 nếu thêm `itemknn`) | 42 (48) |
| Rút gọn | `--models mf,popularity,cornac_mf --factors 20 --seeds 1,42,3005` | 9 | 18 |
 
Số lượt = Σ theo seed, Σ theo model của (|factors| nếu model nhận factors, ngược lại 1).
 
Ước lượng thời gian từ Bảng 6.6 của báo cáo: ≈ 13 s / lượt `mf` (fit ≈ 11 s + đánh giá ≈ 1,8 s), ≈ 2 s / lượt `cornac_mf`; lưới đầy đủ ≈ 2,5-3 phút mỗi split (chưa tính `itemknn`).
 
### 3.3 Cấu trúc & vòng lặp
 
Tách `run(data)` thành các đơn vị (SRP, mục 5). Giữ nguyên `CornacModel`, `evaluate` (trừ mục 3.4-3.5), `DETAIL_HEADER`, `SUMMARY_HEADER`, `METRICS`, `SEEDS`, `LEARNING_RATE`, `LAMBDA_REG`.
 
| Thành phần | Trách nhiệm |
|---|---|
| `parse_args(argv=None)` | Phân tích tham số; trả `Namespace` (`split`, `models: list[str]`, `factors: list[int]`, `seeds: list[int]`, `out`); kiểm tra tên model |
| `run_benchmark(data, split_name, models, factors, seeds)` | Chạy lưới, trả `list[dict]` bản ghi có khóa = `CSV_COLUMNS` |
| `print_report(records)` *(đề xuất)* | In DETAILS và SUMMARY (mã in v1 chuyển sang, thêm xử lý `None` và 1 seed) |
| `write_csv(records, out_dir, split_name)` *(đề xuất)* | Ghi CSV, trả đường dẫn |
| `main(argv=None)` | `parse_args` → `load_feedback` → `run_benchmark` → `print_report` → `write_csv`; thay dòng 143-144 bằng `if __name__ == "__main__": main()` |
| Hằng số | Giữ `SEEDS`; thay `CONFIGS` bằng `FACTORS = (10, 20, 50)` và `MAX_ITER = 20`; thêm `CSV_COLUMNS`, `LABELS = {"mf": "Self MF", "cornac_mf": "Cornac MF"}` *(đề xuất tên)* |
 
```python
def _build(name, factors, seed):                      # (đề xuất)
    if name == "cornac_mf":
        return CornacModel(seed=seed, k=factors, max_iter=MAX_ITER)
    if name == "mf":
        return build_model(name, k=factors, max_iter=MAX_ITER,
                           learning_rate=LEARNING_RATE, lambda_reg=LAMBDA_REG, seed=seed)
    return build_model(name)                          # popularity, itemknn: không nhận factors, seed
 
for seed in seeds:
    split = SPLIT_REGISTRY[split_name](data=data, seed=seed, fmt=fmt)     # 1 lần / seed
    for name in models:
        for factors in (FACTORS_LIST if name in ("mf", "cornac_mf") else [None]):
            model = _build(name, factors, seed)
            scores, train_s, rank_s, diagnostics = evaluate(model, split)
```
 
Kwargs của `MF` (`k`, `max_iter`, `learning_rate`, `lambda_reg`, `seed`) lấy từ dòng 92-98 của v1; cách dựng split giống `main.py` (SPEC 6.2: `data` bắt buộc, `seed` là `int`, chia và `build()` ngay trong constructor).
 
**Quy tắc**
1. **Dựng split một lần mỗi seed**, dùng chung cho mọi model và factors của seed đó. Khác v1 (dựng lại cho từng k).
2. **Model không có factors (`popularity`, `itemknn`) chạy 1 lần mỗi seed**, `factors = None`. Không viết adapter Cornac cho chúng.
3. **Không mutate dữ liệu dùng chung:** `split.diagnostics` được dùng lại cho nhiều model nên phải sao chép trước khi gộp (mục 3.5).
4. **Thứ tự hàng:** DETAILS theo thứ tự thực thi (seed → model → factors), **khác v1** (k → seed → model); SUMMARY gom theo `(model, factors)` theo lần xuất hiện đầu tiên nên vẫn là model → factors như v1. Không sắp xếp lại.
5. **`TemporalSplit` tất định** (SPEC 4.3): 3 seed chỉ khác khởi tạo `MF`; `Popularity` giống hệt qua 3 seed nên SD = 0 trong SUMMARY. **Nói rõ trong báo cáo** (TODO mục 4).
### 3.4 `CornacModel.fit` & kiểm tra ID mapping
 
```python
cornac_dataset = CornacDataset.from_uir(
    zip(*train_set.uir_tuple), seed=self.model.seed
)
self._verify_mapping(cornac_dataset, train_set)
self.model.fit(cornac_dataset)
# phần còn lại của fit() (chép num_users, num_items, uid_map, iid_map; is_fitted) giữ nguyên
```
 
`_verify_mapping(cornac_dataset, train_set)` là `@staticmethod` (để test bằng đối tượng giả, không cần cài `cornac`), kiểm tra:
- `cornac_dataset.num_users == train_set.num_users` và `cornac_dataset.num_items == train_set.num_items`;
- mọi `u` trong `range(train_set.num_users)`: `cornac_dataset.uid_map.get(u) == u`; tương tự `iid_map` cho item;
- sai ⇒ `RuntimeError("ID mapping của CornacDataset không khớp với Dataset nội bộ.")`. Chuỗi con **"không khớp"** được test khóa.
⚠ Điều kiện `i → i` phụ thuộc cách Cornac gán index (SPEC 6.4 mục 1). Báo cáo 6.4.2 cũng mô tả kiểm tra theo kiểu này ("index trong Dataset Cornac trùng index đầu vào") nhưng code v1 không có, nên chưa có bằng chứng. Hai việc kèm theo:
 
1. **Chạy thử sớm, ngay khi viết xong `_verify_mapping`** (trước khi refactor phần còn lại của S2.4). Chỉ dựng dataset, không huấn luyện nên chạy trong vài giây; chạy tay, không cần commit:
 
```python
data = movielens.load_feedback()
for seed in (1, 42, 3005):                       # ba seed như báo cáo 6.4.2
    split = StratifiedSplit(data=data, seed=seed, fmt="UIR")
    ds = CornacDataset.from_uir(zip(*split.train_set.uir_tuple), seed=seed)
    CornacModel._verify_mapping(ds, split.train_set)
```
 
   Ghi kết quả (pass / lỗi) một dòng vào mục chung ở `phi.md`. Lần chạy `python compare.py` mặc định ở DoD (mục 8) là lần xác nhận thứ hai.
2. **Nếu `i → i` sai** (`_verify_mapping` ném lỗi ở thử nghiệm trên): dừng, không merge S2.4. Vì ta đưa index nội bộ làm ID gốc cho Cornac, `cornac_dataset.uid_map` / `iid_map` khi đó có thể là hoán vị so với index nội bộ, và `CornacModel.rank()` đang đưa `user_idx` nội bộ thẳng vào `self.model.score(...)`. Hai hướng: (a) dịch index trong `rank()` qua `uid_map` / `iid_map` của Cornac thay vì kiểm tra đồng nhất; (b) tìm cách để Cornac giữ nguyên thứ tự index. Chọn hướng, ghi vào `phi.md`, sửa mục này, và **đánh giá lại số Cornac MF của v1** vì khi đó chúng có thể đã dùng index lệch.
 
`_verify_mapping` nằm trong `fit()` nên được tính vào `train_s` của Cornac, giống bước tạo `CornacDataset` ở v1; chi phí O(`num_users + num_items`), không đáng kể. `CornacModel.rank()` giữ nguyên.
 
### 3.5 `evaluate()` & diagnostics
 
```python
def evaluate(model, split):
    start = perf_counter()
    model.fit(split.train_set)
    train_seconds = perf_counter() - start
 
    model.transform(split.test_set)
    start = perf_counter()
    scores, _, eval_diagnostics = ranking_eval(
        model, METRICS, split.train_set, split.test_set,
        return_diagnostics=True,
    )
    rank_seconds = perf_counter() - start
 
    merged_diagnostics = dict(getattr(split, "diagnostics", {}))   # sao chép, không mutate split
    merged_diagnostics.update(eval_diagnostics)
    return scores, train_seconds, rank_seconds, merged_diagnostics
```
 
`return_diagnostics=True` trả phần tử thứ 3 là `diagnostics` (SPEC 4.1, E1.7); `scores[0]`, `scores[1]` ứng với `METRICS` (`recall@10`, `ndcg@10`). Khóa dùng cho CSV: từ `build()` (E1.5) `n_test_raw`, `n_test_kept`, `n_unknown_dropped`; từ `_evaluate` `evaluated_users`, `skipped_no_positive_users`. Bất biến (SPEC 4.4): `n_test_raw == n_test_kept + n_unknown_dropped`.
 
### 3.6 Đầu ra (S2.5)
 
**Console.** Giữ hai bảng DETAILS và `SUMMARY (mean +/- std)`, cùng định dạng v1 (điểm 4 chữ số, thời gian 3 chữ số).
- Cột `k` hiển thị `-` khi `factors is None`. Cột `model` dùng `LABELS` (`Self MF`, `Cornac MF`), model khác dùng khóa registry.
- SD là SD mẫu (chia n − 1, `statistics.stdev`), khớp công thức ở báo cáo 6.3.5. Khi nhóm chỉ có 1 giá trị, SD = 0 (`stdev(v) if len(v) > 1 else 0.0`): in `0.0000` cho điểm, `0.000` cho thời gian.
- Mỗi lần chạy chỉ một split và ghi một CSV; kết quả `temporal` được báo cáo riêng, không đặt cạnh `stratified` để giải thích mọi chênh lệch bằng chất lượng model (báo cáo 6.5.2).
**CSV.** `<out>/<split>_<yyyymmdd-hhmm>.csv`, ví dụ `results/temporal_20261204-1430.csv`. Mở tệp bằng `newline=""`, `encoding="utf-8"`. Cột `model` ghi khóa registry (`mf`, `popularity`, `cornac_mf`). Thứ tự cột, thành hằng `CSV_COLUMNS` (**13 cột**):
 
```text
split, model, factors, seed, recall@10, ndcg@10, train_s, rank_s,
evaluated_users, skipped_no_positive_users, n_test_raw, n_test_kept, n_unknown_dropped
```
 
- 8 cột đầu và 5 khóa diagnostics đều do SPEC 6.4 nêu; dấu "..." của SPEC 6.4 được hiểu là **không có cột nào khác**. Sửa SPEC 6.4 thay "..." bằng danh sách này (G2).
- Đủ cho các số liệu 6.1.5 và 6.5.1 yêu cầu: test thô (`n_test_raw`), interaction bị loại (`n_unknown_dropped`), user được chấm (`evaluated_users`), user không còn positive (`skipped_no_positive_users`). Số train không có cột riêng nhưng suy ra được: `n_train = 100.836 - n_test_raw` (100.836 là số rating của `ml-latest-small`; `load_feedback()` dùng `Reader()` mặc định, không lọc). Khớp Bảng 6.2: 100.836 − 19.940 = 80.896.
- `factors` để trống khi `None`. Khóa diagnostics thiếu ⇒ ô rỗng (không crash).
- Tên cột thời gian là `train_s`, `rank_s`. **Lịch sử:** README từng ghi `fit_s`, `eval_s`; lỗi này đã được sửa (X3.6).
- Phát đặt tên tệp chốt `results/final_stratified.csv`, `results/final_temporal.csv` (X3.2).
### 3.7 `.gitignore` (S2.5)
 
```gitignore
results/*
!results/final_*.csv
```
 
Không cần file `.gitkeep`: thư mục được giữ bởi các CSV kết quả chuẩn đang được commit. Test ghi CSV vào thư mục tạm, không ghi vào `results/`.
 
---
 
## 4. Phụ thuộc & thứ tự (SPEC mục 9)
 
| Cần | Chủ sở hữu | Task |
|---|---|---|
| `load_feedback(..., fmt="UIRT")` | Phát | D1.4 |
| `TemporalSplit`, `SPLIT_REGISTRY` | Thái | E1.1, E1.4, E2.2 |
| `build()` ghi diagnostics | Thái | E1.5 |
| `ranking_eval(return_diagnostics=True)` | Thái | E1.7 |
| `PopularityRecommender`, `MODEL_REGISTRY`, `build_model` | Hưng | M1.1, M2.1 |
| Golden test v1 | Phi | T0.3, T0.4 |
 
Thứ tự: S2.4 → S2.5 → D2.3 → S2.3 (Tích hợp #2) → X3.1, X3.2.
 
---
 
## 5. OOP & Design Patterns (tư liệu cho báo cáo v2)
 
1. **Adapter (`CornacModel`).** Bọc `cornac.models.MF` thành giao diện duck-typed tương thích `ranking_eval` (mục 1.2), không để `CornacDataset` rò sang tầng Evaluation.
2. **OCP & DIP (BRK-12).** v1 phụ thuộc lớp cụ thể `StratifiedSplit` và `MF`. v2 đi qua `SPLIT_REGISTRY` và `build_model`, chỉ giao tiếp với `BaseMethod` và `Recommender`; thêm model/split không phải sửa vòng lặp. `Recommender` chưa phải ABC thật (SPEC 0.1 hàng 26) và `CornacModel` không kế thừa nó; ghi rõ khi viết báo cáo.
3. **SRP.** `parse_args` (CLI); `run_benchmark` / `evaluate` (điều phối, đo thời gian); `print_report` (console); `write_csv` (CSV).
---
 
## 6. Yêu cầu kiểm thử (D2.3)
 
**File:** `tests/test_compare.py`, đặt trực tiếp trong `tests/` (đầu file `ROOT_DIR = TEST_DIR/..`). Lớp `Test<Tên>`, hàm `test_<hành_vi>`; `unittest`, không mạng, tệp tạm dùng `tempfile`.
 
**Dữ liệu:** không dùng `tests/data_uirt.txt` hay `tests/data.txt` để gọi `evaluate()` (user còn lại không có positive nên `_evaluate` ném `ValueError`, SPEC phụ lục B). Dựng dữ liệu UIRT tổng hợp trong `setUp`: ≥ 3 user, mỗi user ≥ 5 interaction trên cùng tập item, timestamp tăng dần, **interaction muộn nhất của mỗi user có rating ≥ 4.0 và item đó xuất hiện trong train**. `main()` đọc toàn bộ MovieLens nên test `patch("compare.movielens.load_feedback", return_value=data)`.
 
**Test bắt buộc (P1)**
- [ ] **CLI mặc định:** `parse_args([])` ⇒ `split="stratified"`, `models=["mf", "cornac_mf"]`, `factors=[10, 20, 50]`, `seeds=[1, 42, 3005]`, `out="results/"`.
- [ ] **Đầu vào sai:** `--split invalid` ⇒ `SystemExit`; `--models unknown_model` ⇒ `ValueError` (thông báo liệt kê tên hợp lệ).
- [ ] **End-to-end bản nhỏ:** `main(["--split","temporal","--models","mf,popularity","--factors","5","--seeds","42","--out",tmp_dir])` chạy xong; stdout chứa `+/- 0.0000` (1 seed, không crash).
- [ ] **Cấu trúc CSV:** `tmp_dir` có `temporal_*.csv`; header khớp `CSV_COLUMNS`; đúng 2 dòng (mf k=5, popularity); dòng `popularity` có `factors` rỗng; mọi dòng thỏa `n_test_raw == n_test_kept + n_unknown_dropped`.
- [ ] **Mapping check:** `CornacModel._verify_mapping` với đối tượng giả (`SimpleNamespace`): khớp thì pass; `uid_map` hoặc `iid_map` lệch ⇒ `RuntimeError` chứa "không khớp".
**Red-Test First cho BRK-12 (SPEC mục 1 và 8).** Trước khi refactor, Phi viết **một** test: `parse_args([])`. Trên v1 test đỏ vì chưa có `parse_args` (`ImportError`). Dán nguyên văn `Traceback` vào `phi.md`; Phát viết các test còn lại ở D2.3.
 
---
 
## 7. Nhật ký vỡ liên quan
 
| Mục | Ai ghi | Nội dung chính |
|---|---|---|
| **BRK-12** (`compare.py`) | Phi, `phi.md` | Giả định cứng `MF`, `StratifiedSplit`, `fmt="UIR"` (dòng 90, 92-98, 144); thêm model/split phải sửa file. OCP / DIP. Test đỏ: `parse_args`. Sửa: registry + CLI. Nếu thiết kế lại v1: runner nhận split/model qua factory |
| **BRK-11** | Thái, `thai.md` (E1.6) | `ranking_eval` không trả `diagnostics`; `compare.py` chỉ tiêu thụ, tham chiếu chéo |
| Lệch báo cáo #1, #2, #5 | Phi, `phi.md`, **một** mục "lỗi phát sinh lúc tích hợp" | Mapping check và ép thread có trong báo cáo nhưng không có trong code; import `cornac` cứng. Không gán mã BRK |
 
---
 
## 8. Definition of Done (S2.4, S2.5, D2.3; SPEC mục 10)
 
- [ ] Merge vào `main` qua PR có review (PR của Phi do người khác review).
- [ ] Test mới xanh; toàn bộ test cũ, kể cả golden, vẫn xanh (`python -m unittest discover -s tests -p "test*.py"`).
- [ ] Docstring tiếng Việt NumPy-style cho hàm/lớp công khai mới.
- [ ] Test đỏ + traceback đã ghi vào `docs/BREAKAGE_LOG/phi.md`.
- [ ] Đã chạy thử `_verify_mapping` trên 3 seed (1, 42, 3005) ngay khi viết hàm, kết quả ghi trong `phi.md` (mục 3.4).
- [ ] SPEC 6.4 đã thay "..." bằng danh sách 13 cột (mục 3.6).
- [ ] `python compare.py` không tham số: DETAILS 18 dòng, SUMMARY 6 dòng, mapping check pass trên dữ liệu thật; SUMMARY khớp Bảng 6.5 của báo cáo (trung bình Recall/NDCG, 5 chữ số thập phân; phụ lục B). Lệch ⇒ điều tra theo SPEC 5.1 (tie-break `rank()`) và ghi log; chỉ chạy lại tag `v1.0-do-an-1` khi cần. Thời gian chỉ để đối chiếu cỡ độ lớn (Bảng 6.6).
- [ ] `python compare.py --models mf --factors 10 --seeds 1,42,3005`: các cột diagnostics trong CSV khớp Bảng 6.2 (phụ lục B).
- [ ] `python compare.py --split temporal --models mf,popularity,cornac_mf --factors 10,20,50 --seeds 1,42,3005 --out results/` cho CSV 21 dòng.
- [ ] Phi giải thích được luồng 5 bước; Phát giải thích được CSV và mapping check, mỗi người trong 2 phút.
---
 
## 9. Quyết định T0.6 (chọn phương án ít việc nhất)
 
| # | Vấn đề | Quyết định | Bớt được |
|---|---|---|---|
| 1 | `--test-size` | **Bỏ.** v1 không truyền `test_size` | 1 tham số CLI, 1 dòng SPEC/README, 1 test |
| 2 | Cột diagnostics trong CSV | **5 khóa SPEC 6.4 đã nêu** (13 cột); "..." = không có thêm | 4 cột, `split_name` / `unknown_item_interactions` trùng hoặc luôn 0 |
| 3 | Tên model sai | **`ValueError`** sau khi parse (như T0.7 gốc và `build_model`); `--split` dùng `choices` | Không viết validator argparse riêng, không kiểm tra khoảng giá trị |
| 4 | Test đỏ cho BRK-12 | **Một test** (`parse_args([])`) do Phi viết trước S2.4; bắt buộc theo SPEC mục 1, 8 | Phần còn lại của file giữ cho Phát (D2.3) như TODO |
| 5 | Mã BRK cho lệch #1, #2, #5 | **Không gán mã**; một mục chung trong `phi.md` | 3 mục BRK |
| 6 | Thứ tự hàng DETAILS | **Không giữ thứ tự v1**; SUMMARY tự giữ thứ tự | Không viết bước sắp xếp lại |
| 7 | Kiểm tra `cornac` trước khi chạy lưới | **Bỏ**; chấp nhận `ImportError` từ `CornacModel.__init__()` | Không có `find_spec` |
 
**Còn mở (kiểm chứng, không phải quyết định):** (1) chạy thử `_verify_mapping` trên 3 seed (mục 3.4); (2) Phi xác nhận biến thread của lần chạy v1 được đặt ở đâu (mục 2).
 
**Không làm trong S2.4-D2.3:** hàm `_plan_runs` và test đếm 18 lượt; test ép thread, import lười, parity slow; đổi `CornacModel.rank()` sang `lexsort`; lưu `mapping_checks.json`; test chạy Cornac thật (đã có lần chạy mặc định ở DoD).
 
---
 
## Phụ lục A: Thuật ngữ & tên chuẩn
 
| Thuật ngữ | Ý nghĩa / tên chuẩn |
|---|---|
| `factors` (CSV), `k` (console) | Số latent factors; chỉ cho `mf`, `cornac_mf`. Khác `ItemKNN(k=...)` là số láng giềng |
| `train_s`, `rank_s` | Thời gian `fit` (gồm tạo `CornacDataset`) và `ranking_eval`; **không** dùng `fit_s`, `eval_s`. Báo cáo gọi là "Fit (s)" và "Đánh giá (s)" (Bảng 6.6); console in `train(s)`, `rank(s)` |
| Implementation (báo cáo) | `Self MF`, `Cornac MF`; `d` trong báo cáo = `factors` = `k` |
| `n_test_raw` / `n_test_kept` / `n_unknown_dropped` | Test thô / test sau lọc / bị loại (unknown item) |
| `diagnostics` | Dict thống kê của split (`build()`) và của chấm điểm (`_evaluate`), SPEC 4.4 |
| DETAILS / SUMMARY | Bảng từng lượt / bảng mean +/- std theo `(model, factors)` |
| Lượt | Một bản ghi `(split, model, factors, seed)` |
| Mốc đối chiếu | Cornac MF, ngoài protocol chính |
| BRK-n, G1-G6, P0-P2 | Mã điểm vỡ, nguyên tắc vàng, mức ưu tiên theo SPEC/TODO |
 
---
 
## Phụ lục B: Số liệu tham chiếu từ báo cáo (lần chạy 11/11/2026, `stratified`, 3 seed)
 
**Bảng 6.5: Recall@10 và NDCG@10, trung bình ± SD mẫu** (dùng cho DoD mục 8)
 
| Implementation | d | Recall@10 | NDCG@10 |
|---|---|---|---|
| Self MF | 10 | 0.02276 ± 0.00471 | 0.03621 ± 0.00953 |
| Cornac MF | 10 | 0.01795 ± 0.00360 | 0.02812 ± 0.00854 |
| Self MF | 20 | 0.02257 ± 0.00441 | 0.03620 ± 0.00928 |
| Cornac MF | 20 | 0.01892 ± 0.00275 | 0.03075 ± 0.00613 |
| Self MF | 50 | 0.02285 ± 0.00459 | 0.03687 ± 0.00976 |
| Cornac MF | 50 | 0.02002 ± 0.00328 | 0.03615 ± 0.00746 |
 
**Bảng 6.2: Quy mô tập theo seed** (ứng với các cột CSV; `n_train` = 80.896 ở cả ba seed)
 
| seed | `n_test_raw` | `n_test_kept` | `n_unknown_dropped` | `evaluated_users` | `skipped_no_positive_users` |
|---|---|---|---|---|---|
| 1 | 19.940 | 19.160 | 780 | 597 | 13 |
| 42 | 19.940 | 19.138 | 802 | 595 | 15 |
| 3005 | 19.940 | 19.103 | 837 | 602 | 8 |
 
**Bảng 6.6: Thời gian trung bình (giây)**: Self MF fit 11,17-11,27, Cornac MF fit 0,174-0,297; đánh giá 1,79-1,93 cho cả hai.
 