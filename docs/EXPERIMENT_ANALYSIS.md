# Đánh giá Thực nghiệm & phân tích Kết quả (Giai đoạn 2)

> Phân tích này dùng các kết quả chốt trong `results/final_stratified.csv` và `results/final_temporal.csv`; các số liệu đã được đối chiếu lại ngày 13/12/2026.

## 1. Thiết lập thực nghiệm

- **Bộ dữ liệu:** MovieLens `ml-latest-small` (`100.836` lượt tương tác; ngưỡng đánh giá tích cực `rating_threshold = 4.0`).
- **Giao thức phân chia dữ liệu:**
  - `StratifiedSplit` (`test_size = 0.2`): Phân tầng ngẫu nhiên theo từng người dùng trên 3 giá trị khởi tạo (`seed ∈ {1, 42, 3005}`).
  - `TemporalSplit` (`test_size = 0.2`): Lấy $20\%$ tương tác gần nhất theo dấu thời gian (`timestamp`) của mỗi người dùng làm tập kiểm tra.
- **Các mô hình đối chứng:**
  - `Popularity` (`PopularityRecommender`, `mode="count"`): Mô hình cơ sở không cá nhân hóa dựa trên tần suất tương tác toàn cục.
  - `ItemKNN` (`k=50`, `binarize=True`): Mô hình lọc cộng tác dựa trên độ tương đồng Cosine của không gian sản phẩm.
  - `Self MF` ($k \in \{10, 20, 50\}$, `lr=0.01`, `lambda_reg=0.02`, `20` epochs): Mô hình phân rã ma trận có độ lệch (Biased MF) tối ưu bằng SGD kết hợp suy giảm tốc độ học.
  - `Cornac MF` ($k \in \{10, 20, 50\}$): Mô hình chuẩn đối chứng biên dịch bằng Cython từ thư viện Cornac.
- **Cách thức đánh giá:** Đo lường `Recall@10` và `NDCG@10` trên toàn bộ tập sản phẩm huấn luyện mà người dùng chưa từng tương tác; kết quả cuối cùng là trung bình cộng đều trên toàn bộ người dùng hợp lệ.

---

## 2. Kết quả định lượng (Trung bình ± Độ lệch chuẩn trên 3 seeds)

### 2.1 Giao thức `StratifiedSplit`

| Mô hình | `k` | `Recall@10` | `NDCG@10` | Thời gian huấn luyện | Thời gian xếp hạng |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **ItemKNN** | 50 | **0.1801 ± 0.0042** | **0.2492 ± 0.0080** | 1.1338s | 3.958s |
| **Popularity** | – | 0.0990 ± 0.0037 | 0.1550 ± 0.0070 | 0.0003s | 1.972s |
| **Self MF** | 10 | 0.0228 ± 0.0047 | 0.0362 ± 0.0095 | 11.5640s | 2.196s |
| **Self MF** | 20 | 0.0226 ± 0.0044 | 0.0362 ± 0.0093 | 11.5121s | 2.200s |
| **Self MF** | 50 | 0.0229 ± 0.0046 | 0.0369 ± 0.0098 | 11.6753s | 2.301s |
| **Cornac MF** | 10 | 0.0179 ± 0.0036 | 0.0281 ± 0.0085 | 0.1807s | 2.115s |
| **Cornac MF** | 20 | 0.0189 ± 0.0027 | 0.0308 ± 0.0061 | 0.2070s | 2.134s |
| **Cornac MF** | 50 | 0.0200 ± 0.0033 | 0.0361 ± 0.0075 | 0.3181s | 2.160s |

### 2.2 Giao thức `TemporalSplit`

| Mô hình | `k` | `Recall@10` | `NDCG@10` | Thời gian huấn luyện | Thời gian xếp hạng |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **ItemKNN** | 50 | **0.0740 ± 0.0000** | **0.0897 ± 0.0000** | 1.0327s | 3.591s |
| **Popularity** | – | 0.0514 ± 0.0000 | 0.0743 ± 0.0000 | 0.0002s | 1.868s |
| **Self MF** | 10 | 0.0130 ± 0.0011 | 0.0206 ± 0.0005 | 11.6316s | 2.033s |
| **Self MF** | 20 | 0.0131 ± 0.0010 | 0.0210 ± 0.0005 | 11.7799s | 2.080s |
| **Self MF** | 50 | 0.0131 ± 0.0009 | 0.0213 ± 0.0005 | 11.8428s | 2.054s |
| **Cornac MF** | 10 | 0.0096 ± 0.0002 | 0.0146 ± 0.0006 | 0.1719s | 1.932s |
| **Cornac MF** | 20 | 0.0103 ± 0.0003 | 0.0164 ± 0.0007 | 0.2065s | 1.963s |
| **Cornac MF** | 50 | 0.0119 ± 0.0006 | 0.0202 ± 0.0018 | 0.3185s | 2.012s |

---

## 3. Thống kê Diagnostics và Tỷ lệ tương tác `unknown` bị loại

| Giao thức | `seed` | `n_test_raw` | `n_test_kept` | `n_unknown_dropped` | Tỷ lệ bị loại | `evaluated_users` | `skipped_no_positive_users` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `StratifiedSplit` | 1 | 19.940 | 19.160 | 780 | 3.91% | 597 | 13 |
| `StratifiedSplit` | 42 | 19.940 | 19.138 | 802 | 4.02% | 595 | 15 |
| `StratifiedSplit` | 3005 | 19.940 | 19.103 | 837 | 4.20% | 602 | 8 |
| **TB `StratifiedSplit`** | – | **19.940** | **19.133,7** | **806,3** | **4.04%** | **598,0** | **12,0** |
| **`TemporalSplit`** | 1 / 42 / 3005 | **19.940** | **18.258** | **1.682** | **8.44%** | **590** | **20** |

---

## 4. Phân tích 

### 4.1 Tác động của đánh giá theo thời gian (`TemporalSplit` so với `StratifiedSplit`)
- **Suy giảm đồng loạt các chỉ số xếp hạng:** Khi chuyển từ phân chia ngẫu nhiên sang phân chia theo trình tự thời gian, chất lượng gợi ý trên cả 4 mô hình đều giảm đáng kể:
  - `Self MF` ($k=10$): `Recall@10` và `NDCG@10` cùng giảm **43.1%** (tương ứng $0.0228 \rightarrow 0.0130$ và $0.0362 \rightarrow 0.0206$).
  - `Popularity`: `Recall@10` giảm **48.1%** ($0.0990 \rightarrow 0.0514$), `NDCG@10` giảm **52.1%** ($0.1550 \rightarrow 0.0743$).
  - `ItemKNN`: `Recall@10` giảm **58.9%** ($0.1801 \rightarrow 0.0740$), `NDCG@10` giảm **64.0%** ($0.2492 \rightarrow 0.0897$).
- **Nguyên nhân cốt lõi:**
  1. **Ngăn việc dùng dữ liệu tương lai để dự đoán** `StratifiedSplit` vô tình cho phép mô hình khai thác các tương tác ở thời điểm sau để suy đoán ngược về quá khứ, làm các chỉ số bị đánh giá cao hơn thực tế. Ngược lại, `TemporalSplit` mô phỏng đúng bối cảnh vận hành thực tế — sử dụng hành vi quá khứ để dự báo tương lai.
  2. **Gia tăng bài toán Item Cold-Start:** Tỷ lệ tương tác kiểm tra bị loại do sản phẩm chưa từng xuất hiện trong tập huấn luyện tăng từ **4.04%** (trung bình `806,3` lượt) lên **8.44%** (`1.682` lượt), tương ứng mức tăng **+108.6%**. Điều này xảy ra do các bộ phim mới ra mắt ở giai đoạn sau thường tập trung trong $20\%$ lịch sử cuối của người dùng nhưng chưa kịp tích lũy dữ liệu huấn luyện. Đồng thời, số lượng người dùng đủ điều kiện đánh giá (`evaluated_users`) giảm từ `595–602` xuống còn `590` (với `20` người dùng không còn mục tích cực hợp lệ).
  3. **Dịch chuyển thị hiếu theo thời gian:** Sự thay đổi xu hướng tiêu thụ nội dung qua các giai đoạn khiến các mẫu đồng xuất hiện lịch sử của `ItemKNN` và bảng xếp hạng phổ biến của `Popularity` bị suy giảm độ phù hợp rõ rệt hơn so với mô hình không gian ẩn.

### 4.2 Đối chiếu năng lực mô hình: `MF`, `Popularity` và `ItemKNN`
- **Các biến thể MF đạt hiệu năng xếp hạng thấp hơn mô hình cơ sở `Popularity`:**
  - Trên bài toán xếp hạng Top-10 toàn danh mục, `Popularity` đạt `Recall@10` cao gấp **4.35 lần** `Self MF (k=10)` ở `StratifiedSplit` (`0.0990` so với `0.0228`) và gấp **3.97 lần** ở `TemporalSplit` (`0.0514` so với `0.0130`).
  - Xét riêng cùng họ thuật toán phân rã ma trận, `Self MF (k=10)` vẫn vượt qua `Cornac MF (k=10)` tới **+26.8% Recall@10 / +28.8% NDCG@10** trên `StratifiedSplit` và **+34.6% Recall@10 / +40.8% NDCG@10** trên `TemporalSplit`, nhờ chiến lược suy giảm tốc độ học (Learning Rate Decay) giúp hội tụ ổn định hơn.
- **Lý giải sự chênh lệch về bản chất tối ưu:** `MF` được huấn luyện theo hàm mục tiêu **pointwise RMSE** chỉ trên các cặp tương tác đã ghi nhận (bài toán hồi quy điểm số), hoàn toàn thiếu cơ chế lấy mẫu âm cho các mục chưa xem. Khi mở rộng đánh giá ra toàn bộ danh mục gần 9.700 bộ phim chưa xem, các mục có tần suất ít dễ phát sinh sai số dự đoán cao, làm sai lệch thứ tự Top-10.
- **Sự vượt trội của `ItemKNN`:**
  - Trên `StratifiedSplit`, `ItemKNN` đạt `Recall@10 = 0.1801` và `NDCG@10 = 0.2492` — **vượt `Popularity` +81.8% Recall@10 (+60.7% NDCG@10)** và cao gấp **7.91 lần `Self MF (k=10)` về Recall@10** (**6.88 lần** về `NDCG@10`).
  - Trên `TemporalSplit`, `ItemKNN` tiếp tục dẫn đầu với `Recall@10 = 0.0740` và `NDCG@10 = 0.0897` — **vượt `Popularity` +43.8% Recall@10 (+20.7% NDCG@10)** và cao gấp **5.71 lần `Self MF (k=10)` về Recall@10** (**4.35 lần** về `NDCG@10`).

### 4.3 Tính tất định (`SD = 0.0000`) trên `TemporalSplit`
- Ở `TemporalSplit`, cả `Popularity` (`0.0514 ± 0.0000`) và `ItemKNN` (`0.0740 ± 0.0000`) đều ghi nhận độ lệch chuẩn bằng **0 tuyệt đối** qua cả 3 giá trị `seed`.
- **Cơ sở kiến trúc:** `TemporalSplit` sắp xếp ổn định theo cặp khóa `(timestamp, thứ tự gốc)` nên tạo ra hai tập train/test duy nhất, độc lập với `seed`. Tương tự, `Popularity` (thống kê tần suất) và `ItemKNN` (tính độ tương đồng Cosine giải tích) không chứa bước khởi tạo ngẫu nhiên và đã được chuẩn hóa cơ chế xử lý hòa điểm (`np.lexsort` tại lớp cơ sở `Recommender` kết hợp phần bù định vị ở độ chính xác `float64`). Ngược lại, `MF` vẫn duy trì độ lệch chuẩn `SD > 0` (`0.0009–0.0011` cho `Recall@10`) do quá trình khởi tạo ngẫu nhiên các ma trận nhân tố ẩn $P, Q \sim \mathcal{N}(0, 0.01^2)$.

### 4.4 Đánh đổi kiến trúc và hiệu năng tính toán
| Tiêu chí đánh đổi | `Popularity` | `ItemKNN` | `Self MF` | `Cornac MF` |
| :--- | :---: | :---: | :---: | :---: |
| **Chất lượng xếp hạng Top-10** | Trung bình | **Cao nhất** | Thấp | Thấp nhất |
| **Thời gian huấn luyện (`train_s`)** | Tức thời (~0.0003s) | Nhanh (~1.03–1.13s) | Chậm (~11.5–11.8s, Python SGD) | Rất nhanh (~0.17–0.32s, Cython) |
| **Thời gian xếp hạng (`rank_s`)** | **Nhanh nhất (~1.87–1.97s)** | Cao nhất (~3.59–3.96s) | Nhanh (~2.03–2.30s, BLAS GEMV) | Nhanh (~1.93–2.16s) |
| **Chi phí lưu trữ Snapshot** | Tối thiểu (vector `item_counts`) | Cao hơn (lưu `user_history` + `sim_mat`) | Gọn nhẹ (~400 KB trọng số $P, Q, b$) | Không dùng cho tầng Serving |

- `ItemKNN` đánh đổi chi phí thời gian ở khâu suy luận (`rank_s` cao hơn gần gấp đôi so với `MF`, từ `3.59–3.96s` so với `2.03–2.30s`) do phép nhân ma trận thưa và yêu cầu lưu giữ `user_history` (nhằm khắc phục `BRK-8`), nhưng mang lại thời gian huấn luyện nhanh hơn `Self MF` xấp xỉ **10 lần** cùng độ chính xác xếp hạng vượt trội.

### 4.5 Độ nhạy theo số chiều ẩn $k \in \{10, 20, 50\}$ của `MF`
- Khi mở rộng kích thước không gian ẩn từ $10 \rightarrow 20 \rightarrow 50$, hiệu năng của `Self MF` gần như đạt trạng thái bão hòa trên cả hai giao thức:
  - `StratifiedSplit`: `Recall@10` dao động hẹp trong khoảng `0.0226–0.0229`; `NDCG@10` giữ mức `0.0362–0.0369`.
  - `TemporalSplit`: `Recall@10` ổn định ở `0.0130–0.0131`; `NDCG@10` cải thiện nhẹ từ `0.0206` lên `0.0213`.
- Trong khi đó, `Cornac MF` cải thiện đáng kể hơn khi tăng $k$ (`Recall@10` từ `0.0096` lên `0.0119` trên `TemporalSplit`), khiến biên độ vượt trội của `Self MF` thu hẹp từ **+34.6%** (tại $k=10$) xuống còn **+9.5%** (tại $k=50$). Điều này cho thấy việc tăng số chiều ẩn không giải quyết được hạn chế cố hữu của hàm mất mát RMSE trong bài toán xếp hạng Top-K.

---

## 5. Kết luận chung và hướng phát triển
1. **Về đánh giá:** Giao thức `TemporalSplit` cung cấp thước đo tin cậy hơn trong thực tiễn nhờ loại bỏ rò rỉ dữ liệu tương lai, đồng thời phản ánh rõ thách thức về **Item Cold-Start** khi tỷ lệ tương tác bị loại tăng hơn gấp đôi (`4.04%` lên `8.44%`).
2. **Về lựa chọn mô hình:** Kết quả thực nghiệm khẳng định sự khác biệt căn bản giữa bài toán *dự đoán điểm số* (`MF`) và bài toán *xếp hạng gợi ý* (`ItemKNN`, `Popularity`). Trong kiến trúc hiện tại, **`ItemKNN` là mô hình đạt hiệu quả cao nhất** trên cả hai giao thức phân chia dữ liệu.
3. **Hướng cải tiến tiếp theo:** Để phát huy sức mạnh biểu diễn của mô hình nhân tố ẩn trong bài toán Top-K, hướng nâng cấp trọng tâm là thay thế hàm mất mát hồi quy RMSE bằng hàm mục tiêu xếp hạng theo cặp như **BPR (Bayesian Personalized Ranking)** kết hợp kỹ thuật lấy mẫu âm.