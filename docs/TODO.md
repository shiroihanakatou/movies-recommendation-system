# TODO v2: Phân công, lịch và cut-line

> **Hôm nay:** 22/11/2026 (CN). **Giả định hạn nộp:** ~09/12/2026. Nếu hạn thật khác, dời các mốc theo tỷ lệ.
> Tick `[x]` khi task thỏa *Definition of Done* (SPEC mục 10). Phi cập nhật bảng tiến độ ở cuối.
> **Lưu trữ:** kế hoạch này mô tả tiến độ v2 trong giai đoạn 22/11–09/12/2026. Các phase và mốc báo cáo đã kết thúc; đây là hồ sơ lịch sử, không phải backlog đang hoạt động.
> **Ký hiệu:** `P0` bắt buộc · `P1` nên có · `P2` nếu dư thời gian · `h` = giờ ước lượng

---

## 1. Phân công: **mỗi người giữ đúng layer đã làm ở đồ án 1**

Lý do: ai viết layer nào ở đồ án 1 thì hiểu code đó nhất, sửa nhanh nhất, và trả lời vấn đáp được.

| Thành viên | Layer đồ án 1 | Sở hữu ở v2 |
|---|---|---|
| **Vương Thành Phát** | Data | `Reader`, `Dataset`, `movielens`, `utils/common.py`; viết `tests/test_compare.py` và chạy thí nghiệm |
| **Trần Đình Hưng** | Model | `Recommender`, `MF` (chỉ giữ nguyên), `PopularityRecommender`, `ItemKNN`, `MODEL_REGISTRY` |
| **Nguyễn Quốc Thái** | Evaluation | `BaseMethod`, `StratifiedSplit`, `TemporalSplit`, `diagnostics`, `SPLIT_REGISTRY`, metrics |
| **Lê Thanh Phi** | Service | `App`, `Experiment`, `main.py`, **`compare.py` (tác giả)**, golden test, tích hợp, ghép báo cáo |

> `compare.py` do Phi viết (vibe coding) nên Phi giữ; Phát viết test và chạy thí nghiệm để có người thứ hai thật sự hiểu file này (thầy có thể hỏi vấn đáp).

---

## 2. Lịch tổng thể

| Phase | Ngày | Mục tiêu | Điểm kiểm tra |
|---|---|---|---|
| **0: Đóng băng contract** | 22-24/11 | SPEC chốt, tag v1, golden test | `main` xanh, mọi người đã đối chiếu code |
| **1: Lõi** | 25-29/11 | UIRT chạy xuyên Reader→Dataset→build; Popularity chạy; `App` nhận 4 trường | 🔗 **Tích hợp #1 (29/11 tối)** |
| **2: Tính năng** | 30/11-03/12 | `TemporalSplit` end-to-end, registry, CLI, `compare.py`, (ItemKNN) | 🔗 **Tích hợp #2 (03/12 tối)** |
| **3: Thí nghiệm** | 04-06/12 | Chạy lưới thí nghiệm, chốt số liệu; **code freeze 06/12 hết ngày** | ❄️ |
| **4: Báo cáo & demo** | 07-09/12 | Viết báo cáo, UML before/after, demo, nộp | 📦 |

Họp 10 phút mỗi tối. Bị chặn quá 3 giờ thì báo ngay.

**Cut-line:**
- Cuối 03/12 chưa xong `TemporalSplit` + Popularity + CLI ⇒ **bỏ ItemKNN** và mọi mục P2.
- Cuối 05/12 chưa xong thí nghiệm ⇒ dùng lưới rút gọn (mục 4).
- **Không bao giờ cắt:** golden test, breakage log, báo cáo.

---

## 3. Task chi tiết

### Phase 0 (22-24/11)

| ID | Việc | Owner | P | h |
|---|---|---|---|---|
| ~~T0.1~~ | Tag `v1.0-do-an-1`; bảo vệ `main`; thêm `docs/` | Phi | P0 | 0.5 |
| ~~T0.2~~ | **Mỗi người đọc SPEC mục của layer mình, đối chiếu code, báo chỗ sai.** Các file đã được đối chiếu ở SPEC mục 0.1 (hàng 14-22); ai thấy SPEC còn lệch code thì báo | Cả nhóm | P0 | 1.5 |
| ~~T0.3~~ | `tests/test_golden_v1.py` (bảng seed 1/42/3005, SPEC mục 7) | Phi | P0 | 2 |
| ~~T0.4~~ | Chạy v1: `StratifiedSplit(seed=42)` + `MF(k=10, seed=42)`, lưu `tests/golden/v1_mf_seed42.json` + test so sánh | Phi | P0 | 1.5 |
| ~~T0.5~~ | Tạo thư mục docs/BREAKAGE_LOG/ và 4 file khung (phi.md, phat.md, hung.md, thai.md) điền sẵn các mã BRK được phân công ở trạng thái "chưa gặp" theo mẫu SPEC mục 8. | Phi | P0 | 0.5 |
| ~~T0.6~~ | Chốt SPEC 1.0 sau phản hồi T0.2 | Phi | P0 | 1 |
| ~~T0.7~~ | **Phi đọc `compare.py` từng dòng**, viết 5 dòng mô tả luồng; làm rõ hai chỗ lệch với báo cáo v1 (mapping check, ép thread = 1: SPEC 6.4) và quyết định bổ sung vào code v2 | Phi | P0 | 1.5 |
| ~~T0.8~~ | **Tạo `__init__.py` rỗng** trong `tests/experiment/`, `tests/model/`, `tests/serving/` (cây hiện không có ⇒ lệnh `discover` trong README bỏ qua 5 file test ở đó). Chạy `python -m unittest discover -s tests -p "test*.py" -v` **trước và sau** khi thêm, ghi số test baseline. Test nào đỏ lần đầu được discover thì chỉ ghi lại; sửa thiếu `import unittest` ở `test_experiment.py` | Phi | P0 | 1.5 |
| ~~E0.1~~ | **(Đã xác nhận: Evaluation chưa có test nào)** tạo `tests/eval_methods/` (kèm `__init__.py`, `ROOT_DIR = TEST_DIR/../..`) và viết test mô tả hành vi hiện tại của `StratifiedSplit`/`BaseMethod`/`Recall`/`NDCG`/`ranking_eval` trên `tests/data.txt` (ví dụ tay ở báo cáo v1 4.2.2, 4.2.3: Recall@3 = 1/3, NDCG@3 ≈ 0,29608) | Thái | P0 | 4 |

**Xong khi:** lệnh unittest xanh trên `main`, golden có và xanh.

### Phase 1 (25-29/11)

**Phát (Data)**

| ID | Việc | P | h |
|---|---|---|---|
| ~~D1.0~~ | Tạo fixture `tests/data_uirt.txt` đúng nội dung SPEC phụ lục B | P0 | 0.5 |
| ~~D1.1~~ | `Reader.read(fmt="UIRT")`: đọc cột 4, `DataFormatError` khi thiếu/sai (SPEC 3.1) | P0 | 2 |
| ~~D1.2~~ | Sửa `Reader._filter` giữ timestamp (BRK-1); **viết test UIRT + `bin_threshold` trước, thấy đỏ rồi mới sửa** | P0 | 1.5 |
| ~~D1.3~~ | `Dataset.from_uirt`; **lưu** `timestamps` (tham số đã có sẵn nhưng đang bị bỏ qua, BRK-10), validate độ dài, `has_timestamps` (SPEC 3.3) | P0 | 3 |
| ~~D1.4~~ | `movielens.load_feedback(..., fmt="UIRT")` | P0 | 0.5 |
| ~~D1.5~~ | Test Data theo checklist SPEC 3.4 (kể cả slow 100.836 dòng, **thêm test `DataFormatError`/`EmptyDataError` mà `test_reader` import nhưng chưa dùng**) | P0 | 3.5 |
| ~~D1.6~~ | Ghi BRK-1 và BRK-10 (kèm traceback test đỏ) vào docs/BREAKAGE_LOG/phat.md | P0 | 0.5 |
| | **Merge D1.1-D1.5 trước 27/11** để mở khóa Thái và Phi | | |

**Thái (Evaluation)**

| ID | Việc | P | h |
|---|---|---|---|
| ~~E1.1~~ | `TemporalSplit.split()` thuần trên list tuple 4 phần tử (chưa cần Dataset); constructor theo mẫu `StratifiedSplit`: split + build ngay trong `__init__`, `data` bắt buộc, `seed: int = 42` (SPEC 4.3) | P0 | 4 |
| ~~E1.2~~ | Test bất biến của `TemporalSplit` trên dữ liệu nhỏ | P0 | 3 |
| ~~E1.3~~ | `BaseMethod.__init__` cho phép `UIRT`; `_validate_records(records, n_fields=3)`; `_validate()` giữ mặc định 3 (BRK-2, BRK-3, SPEC 4.1) | P0 | 3 |
| ~~E1.4~~ | `build()` nhận UIRT: `from_uirt`, gom `timestamps` cho test; test end-to-end nhỏ | P0 | 3 |
| ~~E1.5~~ | Diagnostics: `build()` ghi 6 khóa mới, `evaluate()` đổi sang `update` (BRK-7); test khóa cũ không đổi | P0 | 2 |
| ~~E1.6~~ | Ghi BRK-2, BRK-3, BRK-7, BRK-11 (kèm traceback test đỏ) vào docs/BREAKAGE_LOG/thai.md | P0 | 0.5 |
| ~~E1.7~~ | `ranking_eval(..., return_diagnostics=False)`: `True` ⇒ trả thêm `diagnostics` (BRK-11); test cả hai chế độ | P0 | 1.5 |
| ~~E1.8~~ | (P2) `StratifiedSplit.split` chấp nhận UIRT (`row[0], row[1]`), ghi BRK-9 | P2 | 1 |

**Hưng (Model)**

| ID | Việc | P | h |
|---|---|---|---|
| ~~M1.1~~ | Tạo `models/popularity/recom_popularity.py` (SPEC 5.2) và `models/popularity/__init__.py` một dòng theo mẫu `models/mf/__init__.py`; tạm đặt `predicts_rating = False` ngay trong lớp con | P0 | 3 |
| ~~M1.2~~ | Test Popularity theo checklist SPEC 5.2, đặt ở `tests/model/test_popularity.py`, mẫu theo `test_recommender.py` | P0 | 3 |
| ~~M1.3~~ | `Recommender`: thuộc tính `predicts_rating` + guard trong `rate()` (SPEC 5.1; nhớ **thụt lề 5 dấu cách**) | P0 | 1.5 |
| ~~M1.4~~ | `Recommender.rank()` tie-break ổn định bằng `lexsort`; viết test hòa điểm; chạy lại golden MF; ghi BRK-5 (và BRK-6 ở M1.5) kèm traceback test đỏ vào docs/BREAKAGE_LOG/hung.md | P0 | 3 |
| ~~M1.5~~ | `fit()` dùng `getattr`/tính từ `uir_tuple` khi thiếu `min/max/global_mean`; **giữ kiểm tra rỗng chạy trước** (`DummyEmptyDataset` không có `uir_tuple`); ghi BRK-6 | P1 | 1.5 |

**Phi (Service)**

| ID | Việc | P | h |
|---|---|---|---|
| ~~S1.1~~ | `App._train_and_load` chấp nhận bản ghi 3 hoặc 4 trường (BRK-4); giữ chữ "dạng" trong thông báo; test 4 trường bằng `patch("implement.serving.app.Experiment")` (SPEC 6.1) | P0 | 1.5 |
| ~~S1.2~~ | ~~Test user lạ / `k` sai~~ **đã có sẵn** trong `test_app.py`, không làm | | 0 |
| ~~S1.5~~ | `tests/test_package_imports.py`: `import implement` và `assert hasattr(implement, "Experiment")` (khóa `try/except` nuốt lỗi ở `implement/__init__.py`); sau khi có registry thì kiểm import được `MODEL_REGISTRY`, `SPLIT_REGISTRY` | P1 | 0.5 |
| ~~S1.3~~ | Review PR cả nhóm (~1 giờ/ngày); Ghi BRK-4 và BRK-12 (kèm traceback test đỏ) vào docs/BREAKAGE_LOG/phi.md | P0 | 5 |
| ~~S1.4~~ | **Tích hợp #1:** merge hết, full test + `python main.py` (chế độ v1) không đổi hành vi | P0 | 2 |

### Phase 2 (30/11-03/12)

| ID | Việc | Owner | P | h |
|---|---|---|---|---|
| ~~E2.1~~ | Ghép `TemporalSplit` với `build()` thật: `load_feedback(UIRT)` → split → build → `MF.fit` → evaluate | Thái | P0 | 4 |
| ~~E2.2~~ | `SPLIT_REGISTRY`; thuộc tính lớp `split_name`; export `TemporalSplit`, `SPLIT_REGISTRY` trong `eval_methods/__init__.py` (import + `__all__`) | Thái | P0 | 1 |
| ~~E2.3~~ | Chạy thử, ghi số `n_unknown_dropped`, `evaluated_users` của temporal split cho báo cáo | Thái | P0 | 1.5 |
| ~~M2.1~~ | `MODEL_REGISTRY` + `build_model()`; chú ý import vòng | Hưng | P0 | 1.5 |
| ~~M2.2~~ | Test `Experiment` với Popularity × 2 split | Hưng | P0 | 2 |
| ~~M2.3~~ | `ItemKNN` (SPEC 5.3, **nhớ giữ lịch sử user**, test `save→load→recommend`) | Hưng | **P2** | 8 |
| ~~M2.4~~ | Nếu bỏ ItemKNN: thay bằng `Popularity(mode="positive")` + test | Hưng | P1 | 2 |
| ~~S2.1~~ | `Experiment.run()` **nối** dòng `eval_method.diagnostics` vào chuỗi `output` (`print` vẫn đúng 1 lần; `getattr(..., None)`; không đổi kwargs `evaluate()`), không sửa `Result` + test mới (SPEC 6.3) | Phi | P1 | 1 |
| ~~S2.2~~ | Refactor `main.py` thành `main(argv)` + `argparse` (SPEC 6.2); không tham số = hành vi v1; Ghi BRK-4 và BRK-12 (kèm traceback test đỏ) vào docs/BREAKAGE_LOG/phi.md | Phi | P0 | 3 |
| ~~S2.4~~ | Refactor `compare.py` (SPEC 6.4): registry, `--split/--models/--factors/--seeds/--out`, import Cornac lười, ép thread = 1 trước `import numpy`, mapping check trong `CornacModel.fit` | Phi | P0 | 5 |
| ~~S2.5~~ | Xuất CSV kèm diagnostics (dùng `ranking_eval(return_diagnostics=True)`); `.gitignore results/` | Phi | P0 | 2 |
| ~~D2.3~~ | `tests/test_compare.py`: chạy cấu hình rất nhỏ, CSV đủ cột; cũng là lúc Phát đọc hiểu `compare.py` | Phát | P1 | 2 |
| ~~S2.3~~ | **Tích hợp #2 (03/12 tối):** full test; `main.py` 4 tổ hợp (2 split × MF/Popularity); `compare.py` bản nhỏ; quyết định cut-line | Phi | P0 | 2 |

### Phase 3 (04-06/12)

| ID | Việc | Owner | P | h |
|---|---|---|---|---|
| ~~X3.1~~ | Chạy lưới thí nghiệm trên **một máy**, ghi CPU/RAM/phiên bản thư viện | Phát | P0 | 3 |
| ~~X3.2~~ | Chốt `results/final_stratified.csv`, `final_temporal.csv` | Phát | P0 | 0.5 |
| ~~X3.3~~ | Biểu đồ so sánh model × split (phong cách hình 6.1-6.3 đồ án 1) | Thái | P1 | 4 |
| ~~X3.4~~ | Phân tích: temporal làm điểm đổi thế nào? MF có thắng Popularity không? Tỷ lệ unknown bị loại? | Thái + Hưng | P0 | 3 |
| ~~X3.5~~ | Soát toàn bộ thư mục docs/BREAKAGE_LOG/*.md: đảm bảo đủ ≥ 5 mục BRK, mỗi mục đều có test đỏ + traceback thật, rồi tổng hợp thành chương Nhật ký vỡ trong báo cáo. | Phi | P0 | 1 |
| ~~X3.6~~ | Cập nhật README (bảng kết quả, trạng thái tính năng) | Phi | P0 | 1.5 |
| ~~X3.7~~ | **Code freeze 06/12.** Chỉ sửa lỗi chặn demo | Phi | P0 | |

### Phase 4 (07-09/12): xem mục 5

---

## 4. Lưới thí nghiệm

| | Đầy đủ | Rút gọn |
|---|---|---|
| Split | `stratified`, `temporal` | giống |
| Model | MF (k=10/20/50), Popularity, (ItemKNN), Cornac MF | MF (k=20), Popularity, Cornac MF |
| Seed | 1, 42, 3005 | giống |
| Số lượt | ~48 | 18 |

MF fit ~11 giây/lượt (đồ án 1) nên chạy nhanh. `TemporalSplit` tất định ⇒ 3 seed chỉ khác khởi tạo MF; **nói rõ điều này trong báo cáo**.

---

## 5. Báo cáo & demo

### 5.1 Cấu trúc báo cáo v2 (mỗi người viết chương layer mình)

| Chương | Nội dung | Owner |
|---|---|---|
| Mở đầu | Mục tiêu, lý do chọn hướng, giới hạn v1 đã tự nhận | Phi |
| Data layer v2 | UIRT, `from_uirt`, BRK-1/10, UML before/after | Phát |
| Evaluation layer v2 | `TemporalSplit`, BRK-2/3/7/9/11, so sánh 2 split | Thái |
| Model layer v2 | `predicts_rating`, Popularity, BRK-5/6 (+BRK-8 nếu làm ItemKNN) | Hưng |
| Service/CLI/Benchmark | `App`, `main.py`, `compare.py`, BRK-4, BRK-12 | Phi (+ Phát cho phần test) |
| **Nhật ký vỡ & sửa** | Tổng hợp BRK: v1 vỡ ở đâu, sửa thế nào, bài học OCP/LSP/DIP | Phi tổng hợp |
| Thực nghiệm | Kết quả, phân tích, giới hạn | Thái + Hưng |
| Kết luận | Gồm nhận xét "mùi thiết kế" v1: Evaluation import từ `experiment` | Phi |

### 5.2 Việc cần làm

| ID | Việc | Owner | P | h |
|---|---|---|---|---|
| ~~R4.1~~ | UML before/after cho layer mình | Mỗi người | P0 | 2 |
| ~~R4.2~~ | Viết chương của mình | Mỗi người | P0 | 4-6 |
| ~~R4.3~~ | Ghép báo cáo, thống nhất thuật ngữ/đánh số | Phi | P0 | 4 |
| ~~R4.4~~ | Soát chéo số liệu với `results/final_*.csv` | Chéo | P0 | 2 |
| ~~R4.5~~ | Kịch bản demo 5 phút: stratified → temporal → Popularity vs MF, kèm đoạn "đây là chỗ v1 vỡ" | Phi | P0 | 2 |
| ~~R4.6~~ | Luyện vấn đáp phần của mình | Mỗi người | P0 | 1 |
| ~~R4.7~~ | Nộp, **đừng để còn 4 phút 44 giây như đồ án 1** | Phi | P0 | |

---

## 6. Rủi ro

| Rủi ro | Mức | Cách giảm |
|---|---|---|
| `from_uirt` trễ, chặn Thái và Phi | Cao | Thái làm `split()` thuần list; Phi sửa `App` độc lập; Phát merge sớm |
| SPEC lệch code ở các file chưa kiểm | Cao | T0.2 |
| Sửa `rank()` làm lệch số MF | Trung bình | Golden MF + lưu log nếu lệch |
| Trộn thụt lề 4/5 dấu cách trong `recommender.py`/`recom_mf.py` | Trung bình | Quy ước mục 1 SPEC; không reformat |
| `_validate_records` bị làm phụ thuộc `self.fmt` ⇒ `_evaluate` vỡ | Trung bình | Test end-to-end E1.4 + chú thích ở SPEC 4.1 |
| ItemKNN mất lịch sử user sau `load` | Trung bình (nếu làm) | Là P2; checklist test `save→load` |
| Cả nhóm bận đồ án khác | Cao | Task ≤ 4h, họp 10 phút, cut-line rõ |
| `compare.py` do AI viết, bị hỏi vấn đáp không trả lời được | Cao | T0.7 (Phi đọc từng dòng) + D2.3 (Phát viết test) |
| `Dataset` nhận `timestamps` nhưng bỏ qua âm thầm | Trung bình | Test khóa BRK-10 (SPEC 3.4) |
| Báo cáo v2 lặp lại khẳng định (mapping check, thread = 1) mà code không có | Trung bình | S2.4 bổ sung thật vào code trước khi viết |
| Lưới an toàn test của v1 mỏng ở Evaluation, `compare.py`, `main.py`; test cũ không bắt được BRK nào | Cao | E0.1; mỗi BRK có test đỏ trước (SPEC mục 8) |
| Test ở thư mục con thiếu `__init__.py` ⇒ `discover` bỏ qua im lặng | **Cao (đã xảy ra với 5 file hiện có)** | T0.8; so số test baseline sau mỗi lần tích hợp |
| Kết quả temporal "không đẹp" | Không phải rủi ro | Điểm thấp hơn là bình thường; báo cáo trung thực là điểm mạnh |

---

## 7. Bảng tiến độ (Phi cập nhật mỗi tối)

| Phase | Trạng thái | Ghi chú |
|---|---|---|
| 0: Contract | ✅ | Trước: 36 tests -> Sau: 61 tests |
| 1: Lõi | ✅ | |
| Tích hợp #1 | ✅ | |
| 2: Tính năng | ✅ | Có bổ sung model ItemKNN|
| Tích hợp #2 | ✅ | |
| 3: Thí nghiệm | ✅ | |
| 4: Báo cáo & nộp | ✅ | |
