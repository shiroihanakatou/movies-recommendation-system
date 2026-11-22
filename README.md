# Movie Recommendation System (v2)

Hệ thống gợi ý phim trên bộ dữ liệu **MovieLens**, tổ chức theo kiến trúc phân tầng (Data → Evaluation → Model → Service) để tách biệt việc đọc dữ liệu, huấn luyện, đánh giá và phục vụ gợi ý.

- **v1 (đồ án 1):** Matrix Factorization tự triển khai, đánh giá bằng chia ngẫu nhiên theo user.
- **v2 (đồ án 2):** đánh giá **theo thời gian** và thêm **model không dự đoán rating**, nhằm kiểm tra mức độ mở rộng của kiến trúc v1.

> Tài liệu kỹ thuật: [`docs/SPEC.md`](docs/SPEC.md) (quy ước & hợp đồng giữa các module) · [`docs/TODO.md`](docs/TODO.md) (phân công & lịch) · [`docs/BREAKAGE_LOG.md`](docs/BREAKAGE_LOG.md) (nhật ký những chỗ v1 bị vỡ khi nâng cấp) · [`report/`](report/) (báo cáo & UML).

---

## 1. Tổng quan & Quick Specs

| Mục | Nội dung |
|---|---|
| Mục tiêu | Gợi ý danh sách phim cho một user dựa trên lịch sử tương tác `(user, movie, rating[, timestamp])` |
| Dataset | MovieLens `ml-latest-small` trong [`data/`](data/): 100.836 ratings, 610 user, 9.724 phim có rating (metadata 9.742 phim) |
| Model | `MF` (Biased Matrix Factorization, SGD) · `Popularity` · `ItemKNN` *(tùy chọn)* |
| Phương pháp chia dữ liệu | `StratifiedSplit` (ngẫu nhiên theo user) · `TemporalSplit` (theo thời gian, theo user) |
| Metrics | `Recall@10`, `NDCG@10`, macro-average trên các user có relevant item trong test |
| Quy ước relevant | Rating ≥ 4.0 (binary relevance) |
| Candidate set | Item trong train mà user chưa xem |
| Giao diện | CLI (terminal) |
| Benchmark | `compare.py`: so sánh các model, xuất CSV (có Cornac MF làm mốc đối chiếu) |

## 2. Điểm mới ở v2

| Tính năng | Tầng ảnh hưởng | Trạng thái |
|---|---|---|
| Giữ `timestamp` (định dạng `UIRT`) | Data | 🚧 Đang phát triển |
| `TemporalSplit`: tập test là các tương tác muộn nhất của từng user | Evaluation | 🚧 Đang phát triển |
| `diagnostics` chuẩn hóa (số unknown bị loại, số user được chấm, ...) | Evaluation | 🚧 Đang phát triển |
| `PopularityRecommender` (baseline) | Model | 🚧 Đang phát triển |
| `ItemKNN` | Model | ⬜ Tùy chọn |
| `Recommender.predicts_rating`, `rank()` tie-break ổn định | Model | 🚧 Đang phát triển |
| CLI có tham số (`--split`, `--model`, ...) | Service | 🚧 Đang phát triển |
| `compare.py` đa model / đa split, xuất CSV | Benchmark | 🚧 Đang phát triển |

> Cập nhật cột *Trạng thái* (✅ / 🚧 / ⬜) khi từng mục được merge vào `main`.

**Cam kết tương thích ngược:** chạy `python main.py` không tham số cho kết quả giống v1 (được khóa bằng *golden test*).

## 3. Kiến trúc & luồng xử lý

```text
MovieLens CSV
    ↓
Reader / Dataset Loader        (UIR hoặc UIRT)
    ↓
StratifiedSplit | TemporalSplit        (chọn bằng --split)
    ↓
MF | Popularity | ItemKNN              (chọn bằng --model)
    ↓
Recall@10, NDCG@10 (+ diagnostics)
    ↓
Recommendation Service (CLI)
```

Các tầng:

1. **Data layer:** `Reader`, `Dataset`, `exceptions`; đọc/kiểm tra `UIR` và `UIRT`, ánh xạ ID sang index 0-based.
2. **Dataset layer:** loader cho `ratings.csv`, `movies.csv` (`tags.csv`, `links.csv` chưa dùng).
3. **Evaluation layer:** các phương pháp chia dữ liệu, lọc unknown item, tính metrics xếp hạng.
4. **Model layer:** lớp trừu tượng `Recommender` và các model cụ thể.
5. **Experiment layer:** điều phối đánh giá một hoặc nhiều model, lưu checkpoint.
6. **Serving layer:** train/load model và phục vụ truy vấn `user_id`, `k`.

## 4. Cấu trúc thư mục

```text
.
├── data/                      # MovieLens ml-latest-small
├── docs/
│   ├── SPEC.md                # Đặc tả kỹ thuật & quy ước tích hợp
│   ├── TODO.md                # Phân công, lịch, cut-line
│   └── BREAKAGE_LOG/          # Nhật ký "v1 vỡ ở đâu, sửa thế nào"
├── implement/
│   ├── data/                  # Reader, Dataset, exceptions
│   ├── datasets/              # movielens loader
│   ├── eval_methods/          # BaseMethod, StratifiedSplit, TemporalSplit, SPLIT_REGISTRY
│   ├── experiment/            # Experiment, Result, ExperimentResult
│   ├── metrics/               # RankingMetric, Recall, NDCG
│   ├── models/
│   │   ├── recommender.py     # Lớp trừu tượng Recommender
│   │   ├── mf/                # Matrix Factorization
│   │   ├── popularity/        # Popularity baseline (v2)
│   │   └── itemknn/           # ItemKNN (v2, tùy chọn)
│   ├── serving/               # App (train → save → load → phục vụ)
│   └── utils/                 # Hàm tiện ích dùng chung
├── tests/                     # Unit test + golden test
├── results/                   # CSV benchmark (chỉ final_*.csv được commit)
├── report/                    # Báo cáo kỹ thuật & UML
├── main.py                    # Chạy huấn luyện + gợi ý
├── compare.py                 # Benchmark nhiều model / split
└── requirements.txt
```

## 5. Cài đặt

**Yêu cầu:** Python 3.11+ (đã thử với 3.11.9), `pip`. Chạy mọi lệnh từ thư mục gốc.

```bash
python -m venv .venv

# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Thư viện chính: `numpy`, `pandas`, `scipy`, `cornac`. Môi trường đã dùng để đo thực nghiệm: NumPy 2.4.6, SciPy 1.17.1, Cornac 3.1.0.

## 6. Cách chạy

### 6.1 Hệ thống gợi ý

```bash
python main.py [--split {stratified,temporal}] [--model {mf,popularity,itemknn}]
               [--seed INT] [--factors INT] [--test-size FLOAT]
```

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--split` | `stratified` | Cách chia train/test. `temporal` tự đọc dữ liệu ở dạng `UIRT` |
| `--model` | `mf` | Model cần huấn luyện/đánh giá/phục vụ |
| `--seed` | `3005` | Seed ngẫu nhiên |
| `--factors` | `10` | Số latent factors (chỉ áp dụng cho `mf`) |
| `--test-size` | `0.2` | Tỷ lệ test mục tiêu theo từng user |

Ví dụ:

```bash
python main.py                                        # y hệt v1
python main.py --split temporal --model popularity    # baseline, đánh giá theo thời gian
python main.py --split temporal --model mf --factors 20
```

Sau khi in kết quả đánh giá, chương trình hỏi:

```text
Nhập user_id, hoặc q để thoát: 1
Nhập số lượng phim muốn gợi ý: 10
```

Nhập `q` để thoát.

### 6.2 Benchmark

```bash
python compare.py                                           # mặc định: MF vs Cornac MF, stratified
python compare.py --split temporal --models mf,popularity,cornac_mf \
                  --factors 10,20,50 --seeds 1,42,3005 --out results/
```

Kết quả xuất ra `results/<split>_<thời-gian>.csv` gồm: `split, model, factors, seed, recall@10, ndcg@10, fit_s, eval_s` cùng các số liệu `diagnostics` (số user được chấm, số interaction unknown bị loại, ...). Cornac chỉ là mốc đối chiếu cho MF, không thuộc protocol chính.

## 7. Giao thức đánh giá

| | `StratifiedSplit` | `TemporalSplit` |
|---|---|---|
| Với mỗi user | Chọn ngẫu nhiên `t_u` interaction vào test | Chọn `t_u` interaction **muộn nhất** vào test |
| `t_u` | `0` nếu `n_u = 1`, ngược lại `min(n_u-1, max(1, ⌊n_u·p⌋))` | giống |
| Tính tất định | Phụ thuộc seed | Không phụ thuộc seed |
| Dùng timestamp | Không | Có |
| Ý nghĩa | Khả năng tìm lại positive bị giấu ngẫu nhiên | Gần với bài toán "dự đoán cái user sẽ xem tiếp theo" hơn |

Quy ước chung:

- Rating ≥ 4.0 là relevant; item user đã thấy trong train bị loại khỏi candidate set.
- Item chỉ xuất hiện trong test (không có trong train) bị loại trước khi chấm, và **được đếm trong `diagnostics`**.
- `Recall@10`, `NDCG@10` tính theo từng user rồi lấy macro-average. Luôn đọc điểm cùng số user được đánh giá.
- Đây là đánh giá **warm-start**: không đo khả năng gợi ý cho user/phim hoàn toàn mới.

## 8. Kết quả thực nghiệm

> Bảng sẽ được điền từ `results/final_*.csv` sau khi chốt thí nghiệm (xem `docs/TODO.md`, Phase 3).

| Split | Model | Recall@10 | NDCG@10 | Số user được chấm |
|---|---|---|---|---|
| stratified | MF (k=20) | _TBD_ | _TBD_ | _TBD_ |
| stratified | Popularity | _TBD_ | _TBD_ | _TBD_ |
| temporal | MF (k=20) | _TBD_ | _TBD_ | _TBD_ |
| temporal | Popularity | _TBD_ | _TBD_ | _TBD_ |

Kết quả của v1 (stratified, 3 seed, trung bình ± SD): MF Recall@10 ≈ 0,0226 và NDCG@10 ≈ 0,036; chi tiết trong báo cáo đồ án 1.

## 9. Sử dụng dataset khác

```python
from implement.datasets import movielens

ratings = movielens.load_feedback("path/to/ratings.csv")                  # UIR
ratings_t = movielens.load_feedback("path/to/ratings.csv", fmt="UIRT")    # UIRT (có timestamp)
movies = movielens.load_movies("path/to/movies.csv")
```

File rating cần có các cột `userId`, `movieId`, `rating` (và `timestamp` khi dùng `UIRT`); metadata phim cần `movieId`, `title`, `genres`.

## 10. Kiểm thử

```bash
# Toàn bộ test nhanh
python -m unittest discover -s tests -p "test*.py"

# Gồm cả test chậm (golden test trên toàn bộ MovieLens)
RUN_SLOW=1 python -m unittest discover -s tests -p "test*.py"        # Linux/macOS
$env:RUN_SLOW=1; python -m unittest discover -s tests -p "test*.py"  # Windows PowerShell
```

> Mỗi thư mục con của `tests/` (`experiment/`, `model/`, `serving/`, `eval_methods/`) phải có `__init__.py`, nếu không lệnh trên sẽ bỏ qua test trong đó.

`tests/test_golden_v1.py` khóa hành vi của v1 (số interaction train/test, số user được chấm, điểm MF). Mọi thay đổi làm lệch các số này phải được giải thích trong `docs/BREAKAGE_LOG.md`.

## 11. Giới hạn đã biết

- Chỉ đánh giá warm-start; chưa có cold-start cho user/phim mới.
- Rating chưa quan sát không có nghĩa là user không thích; Recall/NDCG chỉ đo khả năng tìm lại positive đã quan sát.
- `TemporalSplit` chia theo thời gian *từng user*, chưa phải một mốc cắt thời gian toàn cục; timestamp MovieLens hay trùng nhau nên thứ tự trong cùng timestamp chỉ là quy ước.
- Số lần chạy ít (3 seed); độ lệch chuẩn không phải khoảng tin cậy.
- Đánh giá offline không đo diversity, novelty hay độ hài lòng thực tế.

## 12. Đóng góp (cho thành viên nhóm)

1. Đọc [`docs/SPEC.md`](docs/SPEC.md) trước khi sửa code, **đổi giao diện công khai thì phải sửa SPEC trong cùng PR**.
2. Nhánh `feat/<module>-<mô-tả>`, PR nhỏ, Phi review; `main` luôn xanh.
3. Gặp chỗ nâng cấp làm vỡ code cũ, ghi vào [`docs/BREAKAGE_LOG.md`](docs/BREAKAGE_LOG.md).
4. Tiến độ và phân công: [`docs/TODO.md`](docs/TODO.md).

## 13. Nhóm thực hiện

**FMM team** · Trường Đại học Khoa học Tự nhiên, ĐHQG TP.HCM · Giảng viên hướng dẫn: TS. Lê Trung Hoàng

| MSSV | Họ tên | Phụ trách (v2) |
|---|---|---|
| 25122003 | Lê Thanh Phi | Service layer (`App`, `Experiment`, `main.py`), `compare.py`, golden test, tích hợp |
| 25122007 | Trần Đình Hưng | Model layer (`Recommender`, Popularity, ItemKNN) |
| 25122015 | Nguyễn Quốc Thái | Evaluation layer (`BaseMethod`, `TemporalSplit`) |
| 25122034 | Vương Thành Phát | Data layer (`Reader`, `Dataset`), kiểm thử và chạy thí nghiệm |

Dataset: F. Maxwell Harper và Joseph A. Konstan, *The MovieLens Datasets: History and Context*, ACM TiiS 2015 (GroupLens, Đại học Minnesota).
