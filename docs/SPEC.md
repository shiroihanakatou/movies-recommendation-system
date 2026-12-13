# SPEC v2: Đặc tả kỹ thuật & quy ước tích hợp

> **Trạng thái:** 0.3, 22/11/2026. **Chủ sở hữu:** Phi (trưởng nhóm).
> **Lưu ý:** Đây là ảnh chụp đặc tả/audit trong giai đoạn phát triển v2, không phải bảng trạng thái hiện hành. Các nhận xét trong mục 0.1 được ghi tại thời điểm đối chiếu tương ứng; các cập nhật sau được ghi rõ bên dưới.
> **Đã đối chiếu với code thật:** `reader.py`, `dataset.py`, `movielens.py`, `common.py`, `base_method.py`, `stratified_split.py`, `recommender.py`, `recom_mf.py`, `models/__init__.py`, `experiment.py`, `result.py`, `app.py`, `main.py`, `compare.py`.
> **Đã xem tests:** `test_app`, `test_common`, `test_dataset`, `test_experiment`, `test_mf`, `test_movielens`, `test_reader`, `test_recommender`, `test_result`, `data.txt`.
> **Đã xem thêm:** cả 9 `__init__.py` của `implement/` và cây thư mục `tests/`.
> **Chưa thấy (không nằm trong phạm vi sửa):** `metrics/ranking.py`, `data/exceptions.py`.
> Nếu code khác SPEC: **sửa SPEC trong cùng PR** (nguyên tắc G2).

---

## 0. Mục tiêu v2 và nguyên tắc vàng

**Chủ đề nâng cấp:** *từ "đánh giá offline ngẫu nhiên trên explicit rating" sang "đánh giá theo thời gian + thêm model không dự đoán rating".*

| Hạng mục | v1 | v2 |
|---|---|---|
| Định dạng dữ liệu | `UIR` | `UIR` **và** `UIRT` (giữ timestamp) |
| Cách chia | `StratifiedSplit` | thêm `TemporalSplit` |
| Model | `MF` | thêm `PopularityRecommender` (bắt buộc), `ItemKNN` (tùy chọn) |
| Chạy | `python main.py` | `python main.py --split ... --model ...` |
| Benchmark | `compare.py` (MF vs Cornac) | thêm `--split`, `--models`, xuất CSV |

### Nguyên tắc vàng

- **G1. Tương thích ngược.** Không truyền tham số mới ⇒ chạy y như v1 (khóa bằng golden test, mục 7).
- **G2. Contract trước, code sau.** Đổi giao diện công khai ⇒ sửa `SPEC.md` trong cùng PR.
- **G3. Mỗi lần "vỡ" phải ghi log** vào file riêng của mình trong docs/BREAKAGE_LOG/<tên>.md (mục 8) trước khi mở PR.
- **G4. Bám phong cách v1/Cornac:** tên hàm, tên tham số, layout thư mục.
- **G5. Không thêm dependency** ngoài `numpy`, `pandas`, `scipy`, `cornac`.
- **G6. Không sửa thuật toán `MF`.** Số liệu MF phải giữ nguyên (golden).

### 0.1 Kết quả verify với code thật (22/11)

| # | SPEC 0.1 nói | Code thật | Hệ quả |
|---|---|---|---|
| 1 | `Reader._filter` "rơi" timestamp | `for u, i, r in tuples:` ⇒ với tuple 4 phần tử sẽ **crash** `ValueError: too many values to unpack` (chỉ khi dùng `bin_threshold`); `read()` thì chưa hề đọc cột 4 | Sửa đúng như SPEC 3.1, mức độ là crash chứ không phải rơi âm thầm |
| 2 | `_validate_records` unpack cứng | Đúng: `len(row) != 3` ⇒ `ValueError` | Xem 4.1; **cẩn thận**: hàm này còn được `_evaluate` gọi trên tuple 3 phần tử |
| 3 | (mới) | `BaseMethod.__init__` có `if fmt != "UIR": raise ValueError` | `TemporalSplit(fmt="UIRT")` sẽ chết ngay khi khởi tạo |
| 4 | (mới) | `App._train_and_load` có `len(record) != 3 ⇒ ValueError` | `python main.py --split temporal` sẽ chết trong `App` dù code khác đã sửa xong |
| 5 | `App` crash khi user lạ | **Sai.** `_serve_request` đã bắt `ValueError` (do `recommend()` ném) và in thông báo | Bỏ task sửa; chỉ viết test khóa hành vi |
| 6 | `rank()` dùng `argpartition` nên không ổn định | Chỉ đúng khi `k != -1`. Evaluator gọi `k=-1` ⇒ dùng `np.argsort(...)[::-1]` (cũng không đảm bảo tie-break). Ngoài ra `recommend()` gọi `rank(k=k)` ⇒ dùng argpartition | Vấn đề tie-break vẫn có thật, ở **cả hai nhánh** |
| 7 | `diagnostics` đếm thiếu unknown | Đúng, và nặng hơn: `unknown_item_interactions` **luôn bằng 0** vì `build()` đã lọc từ trước; `evaluate()` còn **ghi đè** `self.diagnostics` | Xem 4.4 |
| 8 | Chữ ký `score(u, i)`, `recommend(uid,...)` | Thật là `score(user_idx, item_idx=None)`, `rank(user_idx, item_indices=None, k=-1)`, `recommend(user_id, k=-1, remove_seen=False, train_set=None)` | Model mới phải dùng **đúng tên tham số** (evaluator gọi `rank(user_idx=...)` bằng keyword) |
| 9 | Layout `models/mf/` | Thật: `implement/models/mf/recom_mf.py`, import `from ..recommender import Recommender, ANNMixin, ScoreException` | Popularity đặt ở `models/popularity/recom_popularity.py` |
| 10 | (mới) | `Recommender.save()` bỏ `train_set` khỏi file (`ignored_attrs`), nên model sau `load()` **không còn lịch sử user** | `ItemKNN` bắt buộc tự giữ lịch sử user trong thuộc tính riêng (5.3) |
| 11 | (mới) | `MF(seed=None)` mặc định không tất định | Golden test phải truyền `MF(k=10, seed=42)` |
| 12 | Docstring Google-style | Code thật dùng **NumPy-style, tiếng Việt**; `recommender.py` và `recom_mf.py` thụt lề **5 dấu cách** | Xem mục 1 |
| 13 | (mới) | `base_method.py` import `from ..experiment.result import Result` (tầng Evaluation phụ thuộc tầng Service) | Không sửa trong v2, chỉ ghi vào báo cáo như một "mùi thiết kế" của v1 |
| 14 | `Dataset` chưa có `timestamps` | `__init__` **đã có** tham số `timestamps` (đứng trước `seed`) nhưng **nhận rồi bỏ qua**: không lưu, không báo lỗi | SPEC cũ ("keyword-only đặt cuối") sai. Không cần đổi chữ ký, chỉ cần lưu và validate (BRK-10) |
| 15 | `TemporalSplit(data=None, seed=None)` | `StratifiedSplit` **split + `build()` ngay trong constructor**, `data` bắt buộc, `seed` phải là `int` (không nhận `None`), `split()` unpack 3 trường | `TemporalSplit` theo cùng mẫu (4.3); `StratifiedSplit.split` sẽ crash với UIRT (BRK-9) |
| 16 | Phải thêm `Result.diagnostics` | Không cần: `eval_method.diagnostics` đã có sẵn cho `Experiment` đọc | Bỏ việc sửa `Result` (6.3) |
| 17 | `compare.py` lấy diagnostics | `ranking_eval()` **chỉ trả điểm**, bỏ `diagnostics` | Thêm `return_diagnostics=False` (4.1, BRK-11) |
| 18 | `compare.py` do Phát làm | Do Phi viết (vibe coding) | Phi giữ ownership, Phát viết test (TODO) |
| 19 | Báo cáo v1 6.4.2 và 6.1.5: "kiểm tra mapping, lưu `mapping_checks.json`" và "ép thread = 1 trước khi import" | **`compare.py` không có cả hai** | Phải làm rõ và bổ sung ở v2 (6.4) |
| 20 | `main.py` | Script chạy thẳng ở cấp module (không có `main()`, không có `if __name__`), hard-code `MF`, `StratifiedSplit`, `fmt="UIR"` | Refactor (6.2, BRK-12) |
| 21 | `models/__init__.py` | Chỉ có `Recommender`, `MF`, `__all__` (thụt lề 5 dấu cách) | Đặt registry tại đây (5.4) |
| 22 | `movielens.load_feedback` | Đúng như dự đoán: hard-code `fmt="UIR"` | Xem 3.2 |
| 23 | Vị trí các file test | **Quan sát tại 22/11:** các thư mục con trong `tests/` chưa có `__init__.py`, khiến discovery bỏ qua test trong thư mục con | TODO T0.8 khắc phục việc này. **Hiện trạng 13/12/2026:** các thư mục test con có `__init__.py`; đây là ghi nhận lịch sử, không phải lỗi hiện tại |
| 24 | Có test cho Evaluation | **Quan sát tại 22/11:** chưa có test cho `eval_methods`/`metrics` | TODO E0.1 đã bổ sung `tests/eval_methods/` với test Evaluation; ghi nhận cũ không còn mô tả độ bao phủ hiện tại |
| 25 | `test_reader` kiểm lỗi cú pháp | **Quan sát tại 22/11:** file import `DataFormatError`, `EmptyDataError` nhưng chưa dùng; chưa có test cho dòng thiếu cột, rating không phải số, file rỗng | Mục 3.4 đề xuất bổ sung test. **Hiện trạng 13/12/2026:** `tests/test_reader.py` đã kiểm tra các lỗi dữ liệu này |
| 26 | `Recommender` là lớp trừu tượng (ABC) | `test_recommender` khởi tạo thẳng `Recommender(name=...)` và `score()` ném `NotImplementedError` ⇒ **không phải ABC thật** | Model quên override `score` chỉ lỗi lúc chạy; ghi vào báo cáo |
| 27 | Test dữ liệu thật | `test_reader`, `test_movielens` dùng `if os.path.exists(...)` ⇒ thiếu file thì **pass im lặng** | Golden test dùng `skipUnless` để thấy được lệnh skip |
| 28 | `test_experiment.py` chạy trực tiếp | **Quan sát tại 22/11:** cuối file gọi `unittest.main()` nhưng chưa import module `unittest` ⇒ `NameError` khi chạy trực tiếp (không ảnh hưởng `discover`) | **Hiện trạng 13/12/2026:** đã import `unittest`; lỗi chạy trực tiếp được khắc phục |
| 29 | `implement/__init__.py` | Import eager `data, datasets, eval_methods, models, metrics, utils`; sau đó `try: from .experiment import Experiment / except (ImportError, AttributeError): pass` **nuốt lỗi im lặng**; `serving` không import ở đây | Khi thêm import (registry, package mới) mà tạo vòng import, `implement.Experiment` biến mất mà không báo lỗi ⇒ thêm smoke test (TODO S1.5) |
| 30 | Các `__init__.py` còn lại | `data/` (export exception, `Reader`, `Dataset`), `datasets/` (`movielens`), `eval_methods/` (`BaseMethod, ranking_eval, StratifiedSplit` + `__all__`), `experiment/` (3 tên + `__all__`), `metrics/` (`from .ranking import RankingMetric, Recall, NDCG`, **không có `__all__`**), `models/` (như 5.4), `models/mf/` (một dòng `from .recom_mf import MF`, không `__all__`), `utils/` (9 hàm + `__all__`) | Không cần sửa `data/`, `datasets/`, `experiment/`, `metrics/`, `utils/`; chỉ thêm vào `eval_methods/` và `models/`, và tạo `models/popularity/__init__.py` theo mẫu `models/mf/` |


### 0.2 Hành vi đang bị test hiện có khóa (không được đổi)

| Test | Ràng buộc với kế hoạch v2 |
|---|---|
| `test_experiment` | `print` phải được gọi **đúng 1 lần** (`assert_called_once`), nội dung lấy từ `call_args.args[0]` ⇒ diagnostics phải **gộp vào chuỗi `output`**. `evaluate()` phải nhận **đúng 4 kwargs** `model, metrics, user_based, show_validation` (test so sánh dict). Fake `eval_method` **không có** `diagnostics` ⇒ dùng `getattr(..., None)` |
| `test_result` | Khóa từng ký tự của `Result.__str__` / `ExperimentResult.__str__` ⇒ **không sửa `Result`** (xác nhận quyết định 6.3) |
| `test_app` | `_train_and_load` với bản ghi 2 trường phải ném `ValueError` có chữ **"dạng"**; `_serve_request` gọi `model.recommend(user_id=..., k=...)` **chỉ với hai kwargs này** (fake không nhận `remove_seen`); `KeyError` khi thiếu metadata **là hành vi được test** (`item_id '2'`); user lạ và `k` sai đã có test |
| `test_recommender` | Chuỗi thông báo bị khóa: `"không tồn tại"`, `"Cần cung cấp train_set"`, `"không được rỗng"`, `"chưa được train"`; `fit()` lần hai phải phát `UserWarning`; `fit(None)` và dataset rỗng (`DummyEmptyDataset` **không có `uir_tuple`**) phải ném `ValueError` ⇒ kiểm tra rỗng phải chạy **trước** mọi truy cập `uir_tuple`; `rank(user_idx=9999)` trả điểm mặc định cho mọi item |
| `test_mf` | `recommend(..., k=2)` đúng 2 phần tử; `remove_seen=True` trả `["i3"]`; user lạ ⇒ `ValueError`; item lạ ⇒ `ScoreException` |
| `test_reader` | Kết quả là **tuple** (`data[0] == ("u1","i1",4.0)`), `fmt` sai ném `ValueError` **trước** khi kiểm tra file tồn tại |
| `test_movielens` | `load_feedback(path)` mặc định vẫn trả tuple 3 phần tử |
| `test_dataset` | `from_uir`, `csr_matrix`, `user_data`, các iterator không đổi |

Kết luận: các thay đổi đã lên kế hoạch **không làm test cũ đỏ** nếu tuân thủ bảng trên. Hệ quả cho báo cáo: **không điểm vỡ BRK nào bị test cũ phát hiện**, vì chúng nằm ở chỗ chưa có test. Đó là lý do phải viết test đỏ trước khi sửa (mục 8).

---

## 1. Quy ước chung

| Chủ đề | Quy ước |
|---|---|
| Đặt tên | hàm/biến `snake_case`; lớp `PascalCase`; hằng `UPPER_CASE`; nội bộ có tiền tố `_` |
| Tên tham số chuẩn | `user_idx`, `item_idx`, `item_indices` (index nội bộ, `int`); `user_id`, `item_id` (ID gốc, `str`). **Không đổi tên**: evaluator gọi bằng keyword |
| ID | ID gốc luôn là `str`; index nội bộ `int` 0-based. API công khai (`recommend`) trả `list[str]` |
| dtype | index `np.int32`; rating `np.float32`; **timestamp `np.int64`**; điểm của `score()` trả `np.float64` |
| Ngẫu nhiên | RNG qua `get_rng(seed)` hoặc `np.random.RandomState(seed)`; split dùng `random.Random(seed)`. Không gọi `np.random.seed()` toàn cục |
| Tất định | Cùng input + seed ⇒ cùng output. **Hòa điểm phải có luật cố định** (vị trí nhỏ hơn đứng trước) |
| Lỗi | Dữ liệu: kế thừa `RecommendationSystemError`. Tham số sai: `ValueError`. Chưa fit: `RuntimeError`. Cold-start: `ScoreException` |
| Cấm | `except Exception: pass`; `print` trong code thư viện (chỉ `Experiment`/`App`/`verbose`) |
| Input | Không mutate list/array của người gọi |
| Docstring | **Tiếng Việt, NumPy-style** (`Parameters / Returns / Raises` với dòng gạch `----------`), giống `recommender.py` |
| **Thụt lề** | **File mới: 4 dấu cách (PEP 8). Khi sửa `recommender.py` và `recom_mf.py`: GIỮ 5 dấu cách** của file đó (trộn sẽ gây `IndentationError`). **Không reformat file cũ** trong PR (tránh diff nhiễu). Bật "show whitespace" trong editor |
| Pickle | Model phải pickle được: không lambda; chỉ giữ đồ nặng trong thuộc tính **không** nằm trong `ignored_attrs` nếu thật sự cần lúc phục vụ |

### Quy ước test

- `unittest`. File `tests/test_<module>.py`, lớp `Test<ClassName>`, hàm `test_<hành_vi>`.
- Không mạng, không phụ thuộc thứ tự. Dữ liệu nhỏ dùng `tests/data.txt` hoặc tự dựng trong `setUp`.
- Test chạy trên toàn bộ MovieLens gắn `@unittest.skipUnless(os.environ.get("RUN_SLOW"), "slow")`. **Không dùng kiểu `if os.path.exists(...)`** của `test_reader`/`test_movielens` (thiếu file thì pass im lặng).
- **Vị trí test (theo cây thật):** test Data đặt trực tiếp trong `tests/` (đầu file `ROOT_DIR = TEST_DIR/..`); `tests/model/` (model, `ROOT_DIR = TEST_DIR/../..`), `tests/experiment/`, `tests/serving/`; **thư mục mới `tests/eval_methods/`** cho Evaluation (Thái). Golden, `test_compare.py`, `test_package_imports.py` đặt trực tiếp trong `tests/`. **Mọi thư mục con phải có `__init__.py`** (hiện chưa có, task T0.8).
- **Fixture:** `tests/data.txt` (UIR, 5 dòng) giữ nguyên; thêm `tests/data_uirt.txt` (phụ lục B).
- **Quy trình bắt buộc khi gặp điểm vỡ (Red-Test First / Test đỏ trước):**
  1. Viết unit test làm lộ lỗi của v1 **trước** khi sửa code nguồn.
  2. Chạy `unittest`, chụp/copy nguyên văn đoạn `Traceback` báo lỗi dán vào file `docs/BREAKAGE_LOG/<tên_thành_viên>.md` (mỗi người chỉ sửa file của mình để tránh merge conflict).
  3. Tiến hành sửa code cho test chuyển xanh rồi mới commit/tạo PR.
- Lệnh chuẩn: `python -m unittest discover -s tests -p "test*.py"`. **Đỏ thì không merge.**

### Quy ước Git

- `main` luôn xanh; chỉ merge qua PR, Phi review (PR của Phi thì người khác review).
- Nhánh `feat/<module>-<mô-tả>`; commit `<module>: <việc>`; PR dưới ~300 dòng, ghi rõ đổi gì, test nào thêm, đã ghi breakage log chưa.
- Tag `v1.0-do-an-1` trên commit nộp đồ án 1 (task T0.1).

---

## 2. Hợp đồng dữ liệu xuyên module

| Tên | Kiểu | Sinh ra bởi | Dùng bởi |
|---|---|---|---|
| Interaction `UIR` | `(str, str, float)` | `Reader.read(fmt="UIR")` | `from_uir`, `StratifiedSplit` |
| Interaction `UIRT` | `(str, str, float, int)` | `Reader.read(fmt="UIRT")` | `from_uirt`, `TemporalSplit` |
| `Dataset.uir_tuple` | `(int32[], int32[], float32[])` | `from_uir` / `from_uirt` | `MF`, `Popularity`, `_evaluate` |
| `Dataset.timestamps` | `int64[]` hoặc `None` | `from_uirt` | `TemporalSplit`, test |
| `rank()` | `(ranked_items: ndarray, item_scores: ndarray)` | `Recommender.rank` | `_evaluate` |
| `recommend()` | `list[str]` | `Recommender.recommend` | `App` |

**Bất biến của Dataset:**
1. `len(timestamps) == num_ratings` nếu khác `None`, thẳng hàng theo vị trí với `uir_tuple`.
2. `uir_tuple` **giữ nguyên 3 mảng như v1** (nhờ đó `MF` và `_evaluate` không phải sửa).
3. `train_set` và `test_set` dùng chung `uid_map`, `iid_map`.

---

## 3. Module Data (**Phát**)

**Files:** `implement/data/reader.py`, `implement/data/dataset.py`, `implement/datasets/movielens.py`, `implement/utils/common.py`

### 3.1 `Reader`

| Thay đổi | Chi tiết |
|---|---|
| `read(fpath, fmt="UIR", sep=",", skip_line=0)` | Giữ chữ ký. `"UIR"` y hệt v1 |
| `fmt="UIRT"` | Hiện `fmt` chỉ được validate rồi bỏ. Sau khi sửa: nếu `fmt == "UIRT"` thì bắt buộc `len(tokens) >= 4`, `ts = int(float(tokens[3]))`, thêm vào bản ghi. Thiếu cột 4 hoặc không phải số ⇒ `DataFormatError(line_num=..., line_content=...)` |
| `_filter()` | **Sửa dòng `for u, i, r in tuples`** (đang unpack cứng 3) thành giữ nguyên phần tử thứ 4, ví dụ `new_tuples.append((t[0], t[1], bin_r) + tuple(t[3:]))`. Dòng `Counter(t[0] ...)` và `t[1]` đã an toàn |
| `if len(tokens) < 3` | Giữ nguyên cho `UIR` |

### 3.2 `movielens` (đã đối chiếu code)

`load_feedback(fpath="data/ratings.csv", reader=None)` đang **hard-code** `fmt="UIR"` khi gọi `reader.read(...)`. Sửa:

```python
def load_feedback(fpath="data/ratings.csv", reader=None, fmt="UIR") -> list: ...   # truyền fmt xuống reader.read
def load_movies(fpath="data/movies.csv") -> dict: ...                               # không đổi
```
`fmt` mặc định `"UIR"` (G1). `utils/common.validate_format` đã chấp nhận `"UIRT"` và trả chuỗi in hoa, không cần sửa.

### 3.3 `Dataset` (đã đối chiếu code)

Hiện trạng: `__init__(num_users, num_items, uid_map, iid_map, uir_tuple, timestamps: tuple = None, seed: int = None)`. Tham số `timestamps` **đã tồn tại nhưng bị bỏ qua hoàn toàn** (BRK-10: lỗi "im lặng", gọi vào mà không có tác dụng và không báo lỗi). `from_uir` unpack cứng `for uid, iid, rating in data`. Mọi chỗ gọi hiện nay (`from_uir`, `BaseMethod.build`) đều truyền `seed=` bằng keyword nên **không cần đổi chữ ký**.

Sửa:
- `__init__`: giữ nguyên chữ ký; thêm `self.timestamps = None if timestamps is None else np.asarray(timestamps, dtype=np.int64)`; nếu khác `None` mà `len != num_ratings` ⇒ `ValueError`. Sửa type hint thành `np.ndarray`.
- `@property has_timestamps`.
- `@classmethod from_uirt(cls, data, seed=None)`: như `from_uir` nhưng nhận `(uid, iid, rating, ts)` và truyền `timestamps=np.array(t_list, dtype=np.int64)`; phần tử 3 trường ⇒ `ValueError`.
- `from_uir`: không đổi.

### 3.4 Test bắt buộc

- [ ] `UIR` cho kết quả y hệt v1 trên `tests/data.txt`.
- [ ] `UIRT` đọc đúng 4 trường, timestamp là `int`.
- [ ] `UIRT` + `bin_threshold` ⇒ rating nhị phân **và** timestamp còn nguyên (test này chính là test khóa lỗi #1).
- [ ] `UIRT` + `min_item_freq=2` ⇒ lọc đúng, giữ timestamp.
- [ ] Thiếu cột 4 / timestamp không phải số ⇒ `DataFormatError`.
- [ ] `from_uirt`: `timestamps.dtype == int64`, thẳng hàng; nhận phần tử 3 trường ⇒ `ValueError`.
- [ ] `Dataset(..., timestamps=arr)` **lưu** `arr` (test khóa BRK-10); độ dài sai ⇒ `ValueError`.
- [ ] Slow: `load_feedback(fmt="UIRT")` trả 100.836 phần tử, phần tử đầu `('1','1',4.0,964982703)`.
- [ ] (Bổ sung cho lỗ hổng v1) `DataFormatError` khi dòng thiếu cột / rating không phải số, kèm `line_num`, `line_content`; `EmptyDataError` khi file chỉ có dòng tiêu đề (tạo bằng `tempfile`). Cả `UIR` và `UIRT`.
- [ ] `load_feedback()` không tham số vẫn trả tuple 3 phần tử (khóa tương thích với `test_movielens`).

---

## 4. Module Evaluation (**Thái**)

**Files:** `eval_methods/base_method.py`, `stratified_split.py`, **`temporal_split.py` (mới)**, `metrics/*`

### 4.1 `BaseMethod` (đã đối chiếu code)

| Vị trí | Hiện tại | Sửa thành |
|---|---|---|
| `__init__` | `if fmt != "UIR": raise ValueError(...)` | Cho phép `fmt in ("UIR", "UIRT")`; lưu `self.fmt = fmt` |
| `_validate_records(self, records)` | `len(row) != 3` | Thêm tham số `n_fields=3`: `len(row) != n_fields`. **`build()` gọi với `n_fields = 4 if self.fmt == "UIRT" else 3`** |
| `_validate()` (do `_evaluate` gọi) | gọi `_validate_records` trên `zip(*uir_tuple)` | **Giữ mặc định 3.** ⚠ Bẫy: nếu cho `_validate_records` tự đọc `self.fmt` thì `_evaluate` sẽ vỡ vì `uir_tuple` luôn là 3 mảng |
| `build()` | `Dataset.from_uir(train)`; vòng lặp test gom `users/items/ratings` | `fmt == "UIRT"` ⇒ `Dataset.from_uirt(train)`; trong vòng lặp test gom thêm `timestamps` (chỉ cho interaction được giữ) và truyền `timestamps=np.asarray(ts, np.int64)` vào test `Dataset` |
| `build()` | không ghi thống kê | ghi `self.diagnostics` (mục 4.4) |
| `evaluate()` | `self.diagnostics = result["diagnostics"]` **(ghi đè)** | `self.diagnostics.update(result["diagnostics"])` |
| `min_rating/max_rating/global_mean` | `build()` gắn vào `train_set` | Giữ nguyên; tính trên train |
| `StratifiedSplit.__init__` / `split()` | split + `build()` chạy ngay trong constructor; `split()` unpack `user_id, item_id, rating = row` | `TemporalSplit` làm y như vậy (4.3). Với UIRT, `StratifiedSplit.split` crash (BRK-9); chỉ sửa nếu muốn (P2: `row[0], row[1]`) |
| `ranking_eval()` | trả `(avg_results, user_results)`, **bỏ `diagnostics`** | Thêm `return_diagnostics=False`; `True` ⇒ trả thêm phần tử thứ 3 là `diagnostics` (BRK-11). Mặc định giữ nguyên để code cũ chạy |

### 4.2 `StratifiedSplit`: không đổi hành vi (golden). Đã xác nhận `fmt` được truyền xuống `super().__init__`; `seed` bắt buộc là `int`. Chỉ thêm thuộc tính lớp `split_name = "stratified"`.

### 4.3 `TemporalSplit(BaseMethod)` (MỚI)

```python
TemporalSplit(data, test_size=0.2, seed=42, rating_threshold=4.0,
              fmt="UIRT", exclude_unknowns=True, verbose=False)     # mirror StratifiedSplit
def split(self, interactions) -> tuple[list, list]
```
**Giống `StratifiedSplit`: constructor tự gọi `self.split(data)` rồi `self.build(train, test)`**; `data` bắt buộc; `seed` phải là `int` (dùng cho `Dataset`, không ảnh hưởng cách chia). `split()` gọi `self._validate_records(interactions, n_fields=4)`. Thuộc tính lớp `split_name = "temporal"`.

Thuật toán (theo thời gian, theo từng user):
1. Mọi interaction phải có 4 trường, nếu không ⇒ `ValueError("TemporalSplit cần dữ liệu UIRT")`.
2. Gom theo user; sắp xếp **ổn định** theo `(timestamp, thứ tự gốc)`.
3. `t_u` **dùng đúng công thức v1**: `0` nếu `n_u = 1`, ngược lại `min(n_u - 1, max(1, floor(n_u * p)))`.
4. `t_u` interaction muộn nhất ⇒ test; phần còn lại ⇒ train. Giữ thứ tự list gốc trong đầu ra.

Bất biến (viết thành test):
- [ ] `pairs(train) ∩ pairs(test) = ∅`; `|train| + |test| = |D|`.
- [ ] Mọi user: `max(ts_train) <= min(ts_test)`.
- [ ] Mọi test user có lịch sử train; số test mỗi user đúng `t_u` của v1.
- [ ] Tất định (gọi 2 lần giống nhau; `seed` chỉ để đồng bộ chữ ký).
- [ ] Mọi user chỉ có 1 interaction ⇒ báo lỗi như `StratifiedSplit`.

Giới hạn cần ghi vào báo cáo: timestamp MovieLens hay trùng (user chấm hàng loạt) nên tie-break chỉ là quy ước; chia theo thời gian *từng user* chưa phải một mốc cắt toàn cục; tỷ lệ unknown item có thể cao hơn random split (đó là kết quả đáng báo cáo).

### 4.4 `diagnostics`: **mở rộng, không đổi tên khóa cũ** (G1)

Khóa **đã có** (ghi bởi `_evaluate`): `test_users`, `evaluated_users`, `skipped_unknown_users`, `skipped_no_positive_users`, `unknown_item_interactions` (luôn 0 sau `build`; ghi chú trong docstring).
Khóa **thêm mới** (ghi bởi `build()`):

| Khóa | Ý nghĩa |
|---|---|
| `split_name` | thuộc tính lớp của split: `"stratified"` / `"temporal"` |
| `n_interactions` | tổng interaction đầu vào |
| `n_train` | số interaction train |
| `n_test_raw` | test trước lọc unknown |
| `n_test_kept` | test sau lọc |
| `n_unknown_dropped` | `n_test_raw - n_test_kept` |

Bất biến: `n_test_raw == n_test_kept + n_unknown_dropped`.

### 4.5 Metrics: không đổi. 4.6 `transform()`: giữ no-op có tài liệu (đã xác nhận trong code).

### 4.7 Đăng ký split

```python
SPLIT_REGISTRY = {"stratified": StratifiedSplit, "temporal": TemporalSplit}   # eval_methods/__init__.py (file hiện export `BaseMethod, ranking_eval, StratifiedSplit` kèm `__all__`: thêm `TemporalSplit`, `SPLIT_REGISTRY` vào cả import lẫn `__all__`)
```

---

## 5. Module Model (**Hưng**)

**Files:** `models/recommender.py`, `models/mf/recom_mf.py` (không đổi), **`models/popularity/recom_popularity.py` (mới)**, `models/itemknn/recom_itemknn.py` (tùy chọn), `models/__init__.py`

### 5.1 Thay đổi ở `Recommender` (⚠ file dùng thụt lề 5 dấu cách)

| Vị trí | Hiện tại (đã đọc) | Sửa |
|---|---|---|
| thuộc tính lớp | chưa có | `predicts_rating = True`; model không dự đoán rating đặt `False` |
| `rate()` | `score` → clip `[min_rating, max_rating]` | nếu `not self.predicts_rating` ⇒ `NotImplementedError("model này chỉ xếp hạng")` |
| `fit()` | đọc `train_set.min_rating/max_rating/global_mean`, thiếu thì `AttributeError` | (P1) dùng `getattr(...)`, thiếu thì tính từ `train_set.uir_tuple[2]`; **kiểm tra rỗng phải chạy trước** (`DummyEmptyDataset` trong test không có `uir_tuple`) |
| `rank()` | `k=-1`: `argsort(...)[::-1]`; `k>0`: `argpartition` ⇒ hòa điểm tùy ý | Dùng thứ tự **ổn định**: `order = np.lexsort((np.arange(len(s)), -s))`, rồi `order[:k]` nếu `k != -1`. Đánh đổi: độ phức tạp O(N log N) thay vì O(N + K log K) như báo cáo v1 ⇒ ghi breakage log |
| `recommend()` | không đổi | không đổi |

Sau sửa `rank()` **bắt buộc chạy lại golden MF**. Nếu lệch, điều tra (hòa điểm của MF rất hiếm) và ghi log.

### 5.2 `PopularityRecommender` (bắt buộc)

```python
PopularityRecommender(name="Popularity", mode="count", trainable=True, verbose=False)
```

| | |
|---|---|
| Kế thừa | `Recommender`; `from ..recommender import Recommender, ScoreException` |
| `predicts_rating` | `False` |
| `fit(train_set, val_set=None)` | `super().fit(...)`; `self.item_counts = np.bincount(train_set.uir_tuple[1], minlength=self.num_items)`; `mode="positive"`: chỉ đếm rating ≥ 4.0 |
| `score(user_idx, item_idx=None)` | `item_idx` cho trước ⇒ scalar; `None` ⇒ vector. **Trả `float64`**: `counts + 1e-6 * (num_items - idx) / num_items` (float32 sẽ làm mất phần tie-break) |
| User lạ | Vẫn có điểm, không ném `ScoreException` (khác MF), ghi rõ trong docstring |
| Item không biết | `item_idx` ngoài `[0, num_items)` ⇒ `ScoreException` |
| `save/load` | dùng của lớp cha |

Test (`tests/model/test_popularity.py`, bắt chước `setUp` và `ConcreteRecommender` của `test_recommender.py`): [ ] đếm đúng trên dataset nhỏ; [ ] `rank()` hai lần giống hệt kể cả khi hòa; [ ] phổ biến nhất đứng đầu; [ ] `rate()` ném `NotImplementedError`; [ ] `save` → `load` → `recommend` giống nhau; [ ] `score` trước `fit` ⇒ `RuntimeError`; [ ] chạy được qua `Experiment` với cả 2 split.

### 5.3 `ItemKNN` (tùy chọn P2)

```python
ItemKNN(name="ItemKNN", k=50, binarize=True, trainable=True, verbose=False)
```
- `fit`: `X = train_set.csr_matrix`; cosine giữa các cột; chỉ giữ top-k láng giềng mỗi item (thưa), tính theo khối, **không dựng ma trận dense 9.724² (≈ 380 MB)**.
- ⚠ **Phải lưu lại lịch sử user vào thuộc tính riêng** (ví dụ `self.user_history = X.copy()`): `Recommender.save()` bỏ `train_set`, nên sau `load()` trong `App` sẽ không còn dữ liệu để tính điểm.
- `score(user_idx, item_idx=None)`: `scores = X[user_idx] @ S`; `float64`; tie-break như Popularity. `predicts_rating = False`; user lạ ⇒ `ScoreException`.
- Test: ma trận tương tự đối xứng trên dataset nhỏ; `save → load → recommend` vẫn chạy (khóa bẫy ở trên); tất định.

### 5.4 Đăng ký model (`models/__init__.py`, đã đối chiếu)

Hiện chỉ có `from .recommender import Recommender`, `from .mf import MF`, `__all__ = ["Recommender", "MF"]` (thụt lề 5 dấu cách). Thêm:

```python
from .popularity import PopularityRecommender
from .itemknn import ItemKNN
MODEL_REGISTRY = {"mf": MF, "popularity": PopularityRecommender, "itemknn": ItemKNN}
def build_model(model_name, **kwargs): ...    # tên sai ⇒ ValueError liệt kê các tên hợp lệ
```
Tham số chọn model được đặt tên `model_name` để `name` vẫn có thể được truyền qua `**kwargs` làm tham số khởi tạo của lớp model.
và thêm tên lớp mới vào `__all__`. Mỗi package model có `__init__.py` một dòng (mẫu `models/mf/__init__.py`: `from .recom_mf import MF`); làm tương tự: `models/popularity/__init__.py` = `from .recom_popularity import PopularityRecommender` (và `models/itemknn/` nếu làm). Hiện `main.py` và `compare.py` **hard-code `MF`** (BRK-12); registry là cách gỡ. Chú ý import vòng.

---

## 6. Module Service, CLI, Benchmark

### 6.1 `App` (**Phi**), đã đối chiếu code

- **Sửa:** `_train_and_load` đang `len(record) != 3 ⇒ ValueError`. Đổi thành chấp nhận 3 hoặc 4 trường; thông báo mới **vẫn phải chứa chữ "dạng"** và bản ghi 2 trường vẫn bị từ chối. Test bản ghi 4 trường: `patch("implement.serving.app.Experiment")` như `test_train_and_load_reports_missing_model_artifact`, kỳ vọng `FileNotFoundError` (nghĩa là validation đã qua). `_data` chỉ được kiểm tra, không đưa vào `Experiment` (dữ liệu nằm trong `eval_method`).
- **Không cần sửa, không cần viết test:** user lạ và `k` không hợp lệ đã được bắt (`except ValueError`) và **đã có test** (`test_serve_request_rejects_unknown_user`, `test_serve_request_rejects_invalid_k`). `_serve_request` phải tiếp tục gọi `recommend(user_id=..., k=...)` chỉ với hai kwargs này.
- Lưu ý (không bắt buộc): `recommend()` gọi với `remove_seen=False` nên có thể gợi ý lại phim user đã xem; đây là thiết kế v1 vì model sau `load()` không còn `train_set`. Ghi vào phần giới hạn.
- `item_metadata[item_id]` thiếu key ⇒ `KeyError`: **đã được test khóa** (`test_serve_request_reports_missing_item_metadata`), không đổi.

### 6.2 `main.py` (**Phi**, đã đối chiếu)

Hiện là script chạy thẳng ở cấp module (không có hàm `main`, không có `if __name__ == "__main__"`), hard-code `SEED = 3005`, `MF(seed=SEED)`, `StratifiedSplit(data=DATA, seed=SEED, fmt="UIR")`. Đổi thành `main(argv=None)` + `if __name__ == "__main__": main()` (giữ khối `reconfigure` UTF-8 ở đầu file).

```text
python main.py [--split {stratified,temporal}] [--model {mf,popularity,itemknn}]
               [--seed INT] [--factors INT] [--test-size FLOAT]
```
Mặc định: `stratified`, `mf`, seed `3005`, factors `10`, test-size `0.2`. **Không tham số ⇒ y hệt v1.**
- `--split temporal` ⇒ `movielens.load_feedback(fmt="UIRT")`; split tạo bằng `SPLIT_REGISTRY[args.split](data=DATA, seed=args.seed, test_size=args.test_size, fmt=fmt)`.
- Model tạo qua `build_model`: `mf` nhận `k=args.factors, seed=args.seed`; các model khác không nhận tham số này.
- `App(...)` gọi như cũ. Dùng `argparse`, giá trị sai ⇒ thoát bằng thông báo rõ ràng.

### 6.3 `Experiment` / `Result` (đã đối chiếu)

**Không sửa `Result`** (`test_result` khóa định dạng chuỗi từng ký tự). `Experiment.run()` hiện gom mọi thứ vào chuỗi `output` rồi `print` một lần; thêm: sau bảng TEST, nếu `getattr(self._eval_method, "diagnostics", None)` khác rỗng thì **nối một dòng diagnostics vào `output`**. **Không gọi `print` lần thứ hai** (`assert_called_once` trong `test_experiment`) và **không đổi kwargs của `evaluate()`**. Thêm test mới dùng fake eval_method có thuộc tính `diagnostics`. `Experiment` yêu cầu model có `save()` (Popularity/ItemKNN kế thừa từ `Recommender` nên đủ; `CornacModel` trong `compare.py` không đi qua `Experiment`).

### 6.4 `compare.py` (**Phi**, tác giả; đã cập nhật & khóa bằng `tests/test_compare.py`)

**Khớp với báo cáo v1:** `train_s` bao `model.fit` (gồm tạo `CornacDataset`), `rank_s` bao `ranking_eval`, `transform` nằm ngoài hai đoạn đo, SD mẫu (`statistics.stdev`), lr 0.01, λ 0.02, 20 epoch, k 10/20/50, seed 1/42/3005, tất cả model trên cùng một `seed` dùng chung một đối tượng split.

**Đã xử lý & đồng bộ với code v2 (S2.4, S2.5):**
1. **Kiểm tra ID mapping thật:** Bổ sung `CornacModel._verify_mapping(cornac_dataset, train_set)` trong `CornacModel.fit()`, đối chiếu khớp 1-1 `num_users`, `num_items`, `uid_map` và `iid_map` (ném `RuntimeError` nếu lệch, thay cho việc xuất `mapping_checks.json` như ghi nhầm ở báo cáo v1).
2. **Ép luồng tính toán:** Đặt 4 biến môi trường (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`) bằng `"1"` qua `os.environ.setdefault` ở đầu file, **trước `import numpy`**.
3. **Khởi tạo qua Registry (gỡ BRK-12):** Dùng trực tiếp `SPLIT_REGISTRY` và `build_model` (thêm `"cornac_mf"` làm mốc đối chiếu ngoài registry); dựng đúng 1 đối tượng split cho mỗi `seed`.
4. **Thu thập `diagnostics`:** Gọi `ranking_eval(..., return_diagnostics=True)` và gộp `split.diagnostics` với `eval_diagnostics`.
5. **Import lười Cornac:** Chuyển `import cornac` vào trong `CornacModel.__init__` và `CornacModel.fit`, chỉ nạp khi `"cornac_mf"` được chọn.

```text
python compare.py [--split {stratified,temporal}] [--models mf,popularity,itemknn,cornac_mf]
                  [--factors 10,20,50] [--seeds 1,42,3005] [--out results/]
```
- Mặc định (không tham số) = hành vi v1: `--split stratified`, `--models mf,cornac_mf`, 3 `factors` (`10,20,50`) × 3 `seeds` (`1,42,3005`).
- Định dạng dữ liệu tự động: `--split temporal` nạp `fmt="UIRT"`; `--split stratified` nạp `fmt="UIR"`.
- Xuất báo cáo & CSV 13 cột (`CSV_COLUMNS`): In bảng `DETAILS` và `SUMMARY` ra console, đồng thời ghi `results/<split>_<yyyymmdd-hhmm>.csv` gồm: `split, model, factors, seed, recall@10, ndcg@10, train_s, rank_s, evaluated_users, skipped_no_positive_users, n_test_raw, n_test_kept, n_unknown_dropped`.
- Mô hình không dùng `factors` (`popularity`, `itemknn`): Chỉ chạy 1 lần mỗi `seed` (không lặp theo `--factors`); giá trị `factors` hiển thị `"-"` trên console và xuất chuỗi rỗng `""` trong CSV. Không viết adapter Cornac cho `popularity` và `itemknn`.
- Git ignore: Bỏ qua thư mục `results/`, chỉ giữ ngoại lệ `!results/final_*.csv`.

---

## 7. Golden test khóa hành vi v1 (Phi, ngày đầu)

`tests/test_golden_v1.py` (`RUN_SLOW`). **`StratifiedSplit` split và `build()` ngay trong constructor**, nên: `s = StratifiedSplit(data=DATA, seed=<seed>)`; số train / test sau lọc lấy từ `s.train_set.num_ratings`, `s.test_set.num_ratings`; số test thô từ `train, test = s.split(DATA)`; sau `s.evaluate(MF(k=10, seed=<seed>), [Recall(10), NDCG(10)])` đọc `s.diagnostics["evaluated_users"]` và `["skipped_no_positive_users"]` (không cần diagnostics mới).

| Seed | train | test thô | test sau lọc | bị loại | `evaluated_users` | `skipped_no_positive_users` |
|---|---|---|---|---|---|---|
| 1 | 80.896 | 19.940 | 19.160 | 780 | 597 | 13 |
| 42 | 80.896 | 19.940 | 19.138 | 802 | 595 | 15 |
| 3005 | 80.896 | 19.940 | 19.103 | 837 | 602 | 8 |

Thêm: chạy code v1 một lần trên tag `v1.0-do-an-1` với `StratifiedSplit(seed=42)` và `MF(k=10, seed=42)` (**phải truyền seed cho MF**, mặc định là `None`), lưu `Recall@10`, `NDCG@10` vào `tests/golden/v1_mf_seed42.json`; test so sánh sai số `1e-9`.

---

## 8. Breakage log

Để tránh xung đột khi merge PR từ nhiều nhánh, nhật ký vỡ được tách thành thư mục `docs/BREAKAGE_LOG/` gồm 4 file riêng biệt:
- `docs/BREAKAGE_LOG/phat.md` (phụ trách: `BRK-1`, `BRK-10`)
- `docs/BREAKAGE_LOG/thai.md` (phụ trách: `BRK-2`, `BRK-3`, `BRK-7`, `BRK-9`, `BRK-11`)
- `docs/BREAKAGE_LOG/hung.md` (phụ trách: `BRK-5`, `BRK-6`, `BRK-8`)
- `docs/BREAKAGE_LOG/phi.md` (phụ trách: `BRK-4`, `BRK-12` và các lỗi phát sinh lúc tích hợp)

**Mẫu ghi từng mục trong file cá nhân:**

```markdown
### BRK-<số> — <tiêu đề>
- **Ngày / người ghi:**
- **Thay đổi gây ra:**
- **Test làm lộ lỗi & Traceback:** (tên test + dòng lỗi; viết test đỏ trước khi sửa, đây là bằng chứng cho thầy)
- **Cái gì vỡ:** (test/hàm/kết quả)
- **Nguyên nhân gốc:** (giả định nào của v1 bị phá)
- **Nguyên tắc SOLID/OOP liên quan:** (OCP? LSP? ISP? Encapsulation?)
- **Cách sửa:**
- **Nếu thiết kế lại v1 thì sẽ làm gì:**
- **Commit / PR:**
```

**Điểm vỡ đã xác nhận trong code (mỗi điểm ≥ 1 mục log):**

| Mã | Vị trí | Giả định cứng của v1 | Nguyên tắc |
|---|---|---|---|
| BRK-1 | `Reader._filter` | unpack đúng 3 phần tử | OCP |
| BRK-2 | `BaseMethod._validate_records` | `len(row) == 3`, đồng thời bị dùng chung bởi `build` và `_evaluate` | SRP / OCP |
| BRK-3 | `BaseMethod.__init__` | `fmt` chỉ được là `"UIR"` | OCP |
| BRK-4 | `App._train_and_load` | bản ghi phải đúng 3 trường (tầng Service biết quá nhiều về dữ liệu) | DIP / Encapsulation |
| BRK-5 | `Recommender.rank` | hòa điểm không xác định; `argpartition` vs `argsort` | LSP (Popularity "thay thế được" nhưng kết quả không tất định) |
| BRK-6 | `Recommender.fit` / `rate` | mặc định mọi model dự đoán rating, `train_set` phải có `min/max/global_mean` | LSP / ISP |
| BRK-7 | `BaseMethod.evaluate` | ghi đè `diagnostics`; `unknown_item_interactions` luôn 0 | Encapsulation |
| BRK-8 | `Recommender.save` + `ItemKNN` | `train_set` bị bỏ khi lưu, model phục vụ không có lịch sử user | Encapsulation (nếu làm ItemKNN) |
| BRK-9 | `StratifiedSplit.split` | `user_id, item_id, rating = row` | OCP |
| BRK-10 | `Dataset.__init__` | nhận `timestamps` nhưng bỏ qua âm thầm (API hứa mà không làm) | Encapsulation |
| BRK-11 | `ranking_eval` | chỉ trả điểm trung bình, mất `diagnostics` | SRP |
| BRK-12 | `main.py`, `compare.py` | hard-code `MF`, `StratifiedSplit`, `fmt="UIR"`; thêm model mới phải sửa cả hai file | OCP / DIP |

Trong số file test đã gửi, **không test nào sẽ đỏ vì 12 điểm trên** (xem 0.2): chúng nằm ở nơi v1 chưa có test. Vì vậy mỗi BRK phải đi kèm một test mới viết đỏ trước.

---

## 9. Thứ tự tích hợp & phụ thuộc

```text
T0 (Phi): tag v1 + golden + SPEC chốt
   ├─ Phát (Data: UIRT) ──────────────────┐
   ├─ Thái (Eval: TemporalSplit, build) ◄─┤
   ├─ Hưng (Model: Recommender, Popularity)│
   └─ Phi (App, main.py, Experiment) ◄─────┘ ──► Phi: compare.py ──► Phát: test + chạy thí nghiệm ──► báo cáo
```

Stub để không ai bị chặn:
- Thái: viết/test `TemporalSplit.split()` thuần trên **list tuple 4 phần tử** trước khi `from_uirt` xong.
- Hưng: dựng `PopularityRecommender` ngay trên `Recommender` hiện tại (tự đặt `predicts_rating = False` trong lớp con), sửa lớp cha sau.
- Phi: sửa `App` độc lập (chỉ cần nới điều kiện `len`).
- Phát: merge `from_uirt` sớm nhất có thể (mở khóa Thái, Phi).

---

## 10. Definition of Done

1. Đã merge vào `main` qua PR có review.
2. Test mới đã viết và toàn bộ test cũ (kể cả golden) vẫn xanh.
3. Docstring tiếng Việt NumPy-style cho mọi hàm/lớp công khai mới.
4. Đã ghi đầy đủ test đỏ + traceback vào docs/BREAKAGE_LOG/<tên>.md nếu gặp vỡ.
5. Đổi giao diện ⇒ đã cập nhật `SPEC.md`.
6. Người làm giải thích được code của mình trong 2 phút (thầy có thể hỏi vấn đáp).

---

## 11. Phụ lục: từ điển nhanh

| Thuật ngữ | Hiểu nhanh |
|---|---|
| Explicit feedback | Người dùng chấm điểm rõ ràng (0,5-5 sao) |
| Warm-start | Gợi ý cho user đã có lịch sử trong train |
| Relevant set | Phim user chấm ≥ 4.0 trong test (và có trong train) |
| Candidate set | Phim trong train mà user chưa xem |
| Recall@K / NDCG@K | Tìm lại được bao nhiêu phim relevant trong top-K / chúng nằm sớm hay muộn |
| Popularity baseline | Gợi ý phim nhiều lượt rating nhất cho mọi người; model cá nhân hóa phải thắng được nó |
| Temporal split | Train = tương tác sớm, test = tương tác muộn |
| Data leakage | Thông tin test lọt vào lúc train làm kết quả đẹp giả |
| Cold-start | User/phim chưa từng có trong train |

---

## 12. Phụ lục B: fixture `tests/data_uirt.txt`

```text
# userId,movieId,rating,timestamp
u1,i1,4.0,300
u1,i2,3.0,100
u1,i3,5.0,200
u1,i4,2.0,400
u1,i5,4.5,500
u2,i1,5.0,10
u2,i2,2.0,20
u3,i3,1.0,5
```

Thứ tự timestamp của `u1` cố ý **không tăng dần** trong file. Với `test_size=0.2`:

| Kết quả mong đợi | Giá trị |
|---|---|
| `t_u` | u1 = 1, u2 = 1, u3 = 0 |
| Test thô | `(u1,i5,4.5,500)`, `(u2,i2,2.0,20)` |
| Train | u1: i1, i2, i3, i4; u2: i1; u3: i3 (6 interaction) |
| Sau `build()` | `n_train=6`, `n_test_raw=2`, `n_test_kept=1`, `n_unknown_dropped=1` (`i5` chỉ có ở test nên bị loại) |
| `Reader.read(fmt="UIRT")[0]` | `("u1","i1",4.0,300)` |

Lưu ý: fixture này dùng cho test split/build. **Không** gọi `evaluate()` trên nó (user còn lại không có positive nên `_evaluate` ném `ValueError`). Test hòa timestamp nên dựng list trong code.
