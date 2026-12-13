# Movie Recommendation System (v2)

Hệ thống gợi ý phim trên bộ dữ liệu **MovieLens**, tổ chức theo kiến trúc phân tầng (Data → Evaluation → Model → Service) để tách biệt việc đọc dữ liệu, huấn luyện, đánh giá và phục vụ gợi ý.

- **v1 (đồ án 1):** Matrix Factorization tự triển khai, đánh giá bằng chia ngẫu nhiên theo user.
- **v2 (đồ án 2):** đánh giá **theo thời gian** và thêm **model không dự đoán rating**, nhằm kiểm tra mức độ mở rộng của kiến trúc v1.

> **Trạng thái:** dự án v2 và báo cáo đồ án đã hoàn tất; tài liệu kế hoạch/phân công bên dưới được giữ làm hồ sơ lịch sử, không phải backlog đang hoạt động.
>
> Tài liệu: [`docs/SPEC.md`](docs/SPEC.md) (đặc tả kỹ thuật v2) · [`docs/compare_SPEC.md`](docs/compare_SPEC.md) (quyết định thiết kế benchmark) · [`docs/EXPERIMENT_ANALYSIS.md`](docs/EXPERIMENT_ANALYSIS.md) (phân tích CSV kết quả) · [`docs/TODO.md`](docs/TODO.md), [`docs/report_SPEC.md`](docs/report_SPEC.md), [`docs/report_TODO.md`](docs/report_TODO.md) (hồ sơ kế hoạch đã lưu trữ) · [`docs/BREAKAGE_LOG/`](docs/BREAKAGE_LOG/) (nhật ký lỗi và bằng chứng) · [`report/`](report/) (báo cáo và UML).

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
| Điều kiện dùng dữ liệu | MovieLens có điều khoản riêng; xem [`data/README.txt`](data/README.txt). Không dùng dữ liệu cho mục đích thương mại nếu chưa có sự cho phép theo điều khoản đó. |

Repository hiện chưa khai báo giấy phép cho mã nguồn. Không suy diễn giấy phép mã nguồn từ điều khoản riêng của bộ dữ liệu; cần xác định giấy phép mã trước khi tái phân phối hoặc phát hành gói.

## 2. Điểm mới ở v2

| Tính năng | Tầng ảnh hưởng | Trạng thái |
|---|---|---|
| Giữ `timestamp` (định dạng `UIRT`) | Data | ✅ Đã phát triển |
| `TemporalSplit`: tập test là các tương tác muộn nhất của từng user | Evaluation | ✅ Đã phát triển |
| `diagnostics` chuẩn hóa (số unknown bị loại, số user được chấm, ...) | Evaluation | ✅ Đã phát triển |
| `PopularityRecommender` (baseline) | Model | ✅ Đã phát triển |
| `ItemKNN` | Model | ✅ Đã phát triển |
| `Recommender.predicts_rating`, `rank()` tie-break ổn định | Model | ✅ Đã phát triển |
| CLI có tham số (`--split`, `--model`, ...) | Service | ✅ Đã phát triển |
| `compare.py` đa model / đa split, xuất CSV | Benchmark | ✅ Đã phát triển |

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
4. **Model layer:** lớp cơ sở `Recommender` và các model cụ thể.
5. **Experiment layer:** điều phối đánh giá một hoặc nhiều model, lưu checkpoint.
6. **Serving layer:** train/load model và phục vụ truy vấn `user_id`, `k`.

## 4. Cấu trúc thư mục

```text
.
├── data/                      # MovieLens ml-latest-small
├── docs/
│   ├── SPEC.md                # Đặc tả kỹ thuật v2
│   ├── compare_SPEC.md        # Quyết định thiết kế benchmark
│   ├── EXPERIMENT_ANALYSIS.md # Phân tích kết quả CSV
│   ├── TODO.md                # Kế hoạch lịch sử
│   ├── report_SPEC.md         # Quy ước báo cáo đã lưu trữ
│   ├── report_TODO.md         # Tiến độ báo cáo đã lưu trữ
│   └── BREAKAGE_LOG/          # Nhật ký lỗi và bằng chứng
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
│   │   └── itemknn/           # ItemKNN (v2)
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

Thư viện chính: `numpy`, `pandas`, `scipy`, `cornac`. Python 3.11.9 và NumPy 2.4.6 / SciPy 1.17.1 / Cornac 3.1.0 là môi trường tham chiếu đã thử, không phải môi trường của benchmark v2. Benchmark v2 được chạy với Python 3.14.6, NumPy 2.5.4, Pandas 3.1.0, SciPy 1.18.1 và Cornac 3.0.1; xem báo cáo đồ án để biết phần cứng và chi tiết phép đo. Các phiên bản trong `requirements.txt` chưa được khóa.

Đây là cách chạy từ bản checkout của repository; hiện chưa có metadata đóng gói để cài dự án bằng `pip install .`.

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

Kết quả xuất ra `results/<split>_<thời-gian>.csv` với các cột `split, model, factors, seed, recall@10, ndcg@10, train_s, rank_s, evaluated_users, skipped_no_positive_users, n_test_raw, n_test_kept, n_unknown_dropped`. Hai cột thời gian lần lượt đo thời gian huấn luyện và xếp hạng; các cột còn lại cuối danh sách là diagnostics. Cornac chỉ là mốc đối chiếu cho MF, không thuộc protocol chính.

### 6.3 Tạo lại biểu đồ so sánh split/model

Biểu đồ trong báo cáo có thể được tạo lại từ hai CSV kết quả chuẩn:

```bash
python -m pip install matplotlib
python plot_model_split.py --stratified results/final_stratified.csv \
                           --temporal results/final_temporal.csv \
                           --output report/figures/thai
```

Lệnh tạo biểu đồ PNG/PDF và các bảng tổng hợp trong thư mục output. `matplotlib` là phụ thuộc tùy chọn cho biểu đồ, không nằm trong `requirements.txt`. `run_experiment_report.py` và `plot_experiment_report.py` thuộc quy trình thực nghiệm cũ, không phải quy trình benchmark hiện hành.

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

> Các chỉ số dưới đây là trung bình trên 3 seed (1, 42, 3005), lấy từ `results/final_*.csv`.

| Split | Model | Recall@10 | NDCG@10 | Số user được chấm |
|---|---|---|---|---|
| stratified | MF (k=20) | 0,0226 | 0,0362 | 595–602 |
| stratified | Popularity | 0,0990 | 0,1550 | 595–602 |
| stratified | ItemKNN | 0,1801 | 0,2492 | 595–602 |
| temporal | MF (k=20) | 0,0131 | 0,0210 | 590 |
| temporal | Popularity | 0,0514 | 0,0743 | 590 |
| temporal | ItemKNN | 0,0740 | 0,0897 | 590 |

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

`tests/test_golden_v1.py` khóa hành vi của v1 (số interaction train/test, số user được chấm, điểm MF). Mọi thay đổi làm lệch các số này phải được giải thích trong [`docs/BREAKAGE_LOG/`](docs/BREAKAGE_LOG/).

## 11. Giới hạn đã biết

- Chỉ đánh giá warm-start; chưa có cold-start cho user/phim mới.
- Rating chưa quan sát không có nghĩa là user không thích; Recall/NDCG chỉ đo khả năng tìm lại positive đã quan sát.
- `TemporalSplit` chia theo thời gian *từng user*, chưa phải một mốc cắt thời gian toàn cục; timestamp MovieLens hay trùng nhau nên thứ tự trong cùng timestamp chỉ là quy ước.
- Số lần chạy ít (3 seed); độ lệch chuẩn không phải khoảng tin cậy.
- Đánh giá offline không đo diversity, novelty hay độ hài lòng thực tế.

## 12. Quy ước đóng góp (hồ sơ lịch sử của đồ án)

Các quy ước nhánh, review và phân công dưới đây được dùng trong quá trình làm đồ án v2; xem [`docs/TODO.md`](docs/TODO.md) như hồ sơ tiến độ đã hoàn tất, không phải quy trình cộng tác đang được duy trì.

1. Đọc [`docs/SPEC.md`](docs/SPEC.md) trước khi sửa code; khi còn phát triển, đổi giao diện công khai thì cập nhật đặc tả trong cùng PR.
2. Quy ước lịch sử: nhánh `feat/<module>-<mô-tả>`, PR nhỏ, review chéo, giữ `main` xanh.
3. Các lỗi nâng cấp được lưu trong [`docs/BREAKAGE_LOG/`](docs/BREAKAGE_LOG/).

## 13. Nhóm thực hiện

**FMM team** · Trường Đại học Khoa học Tự nhiên, ĐHQG TP.HCM · Giảng viên hướng dẫn: TS. Lê Trung Hoàng

| MSSV | Họ tên | Phụ trách (v2) |
|---|---|---|
| 25122003 | Lê Thanh Phi | Service layer (`App`, `Experiment`, `main.py`), `compare.py`, golden test, tích hợp |
| 25122007 | Trần Đình Hưng | Model layer (`Recommender`, Popularity, ItemKNN) |
| 25122015 | Nguyễn Quốc Thái | Evaluation layer (`BaseMethod`, `TemporalSplit`) |
| 25122034 | Vương Thành Phát | Data layer (`Reader`, `Dataset`), kiểm thử và chạy thí nghiệm |

Dataset: F. Maxwell Harper và Joseph A. Konstan, *The MovieLens Datasets: History and Context*, ACM TiiS 2015 (GroupLens, Đại học Minnesota).
