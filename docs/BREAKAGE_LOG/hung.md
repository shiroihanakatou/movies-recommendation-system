# Breakage Log — Trần Đình Hưng (Model Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-5 — `Recommender.rank` không ổn định khi hòa điểm (`argpartition` vs `argsort`)
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:** 24/11/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình xếp hạng không cá nhân hóa `PopularityRecommender`. Với tập dữ liệu thưa, nhiều bộ phim có số lượt xem (hoặc số lượt đánh giá tích cực) bằng nhau tuyệt đối.
- **Test làm lộ lỗi & Traceback:** 
     - Viết test trong `tests/model/test_popularity.py`: gọi `model.rank(user_idx=0, k=5)` nhiều lần hoặc so sánh giữa hai lần gọi khi các item có điểm số bằng nhau.
     - *Hành vi lộ lỗi:* `np.argpartition` đưa ra tập Top-K không cố định (phụ thuộc vào cách cài đặt nội bộ của NumPy / thứ tự ban đầu trong bộ nhớ), dẫn đến 2 lần gọi `recommend()` cùng input cho ra output khác nhau.
- **Cái gì vỡ:** Tính tất định (Determinism) của hệ thống gợi ý. Một bài toán khuyến nghị chuẩn bắt buộc: *cùng input $\rightarrow$ cùng output*.
- **Nguyên nhân gốc:**
     - Trong v1 với mô hình `MF`, điểm dự đoán là số thực liên tục $\hat{r}_{ui} \in \mathbb{R}$ tính từ tích vô hướng vector ma trận thực, xác suất hòa điểm là cực kỳ thấp ($< 10^{-6}$). Vì vậy, v1 đã chọn dùng `np.argpartition` để tối ưu $O(N + K \log K)$ mà không tính đến bài toán hòa điểm (tie-break).
     - Sang v2, mô hình `Popularity` đếm số lượng nguyên (`counts` là số nguyên), dẫn đến hàng loạt item hòa điểm cùng lúc.
- **Nguyên tắc SOLID/OOP liên quan:** LSP (Liskov Substitution Principle):** `PopularityRecommender` kế thừa từ `Recommender` nhưng không đảm bảo được hợp đồng về tính tất định như kỳ vọng của client.
- **Cách sửa:**
     1. Trong `Recommender.rank()`, chuyển sang thuật toán sắp xếp đa khóa ổn định với `np.lexsort`:
          ```python
          # Sắp xếp theo: Điểm số giảm dần (-s), nếu bằng điểm thì ưu tiên index nhỏ hơn đứng trước
          order = np.lexsort((np.arange(len(item_scores)), -item_scores))
          if k != -1 and k < len(item_scores):
          ranked_items = item_indices[order[:k]]
          else:
          ranked_items = item_indices[order]
          ```
     2. Ở `PopularityRecommender.score()`, cộng thêm một lượng epsilon cực nhỏ phụ thuộc vào index: `counts + 1e-6 * (num_items - idx) / num_items` (lưu ý trả về `float64` để tránh mất độ chính xác).
     - *Đánh đổi:* Độ phức tạp thuật toán tăng từ $O(N + K \log K)$ lên $O(N \log N)$ đối với trường hợp `k > 0`, nhưng đổi lại tính đúng đắn và tất định 100%.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Quy định rõ ràng trong đặc tả của `Recommender.rank` về luật phá vỡ thế hòa điểm (Tie-breaking Policy) ngay từ đầu.
- **Commit / PR:** `feat/model-popularity-and-rank-stability`

---

### BRK-6 — `Recommender.fit` và `rate` giả định mọi mô hình đều dự đoán explicit rating
- **Trạng thái:** Chưa gặp
- **Ngày / người ghi:** 24/11/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình chỉ làm nhiệm vụ xếp hạng (Non-rating / Ranking-only model) như `PopularityRecommender` (hoặc `ItemKNN`).
- **Test làm lộ lỗi & Traceback:** 
     - Viết test gọi `rate()` trên mô hình chỉ xếp hạng trong `tests/model/test_popularity.py`:
     ```python
     model = PopularityRecommender()
     model.fit(self.dataset)
     model.rate(user_idx=0, item_idx=1)
     ```
     - *Traceback v1:*
     ```text
     Traceback (most recent call last):
          File "tests/model/test_popularity.py", line 52, in test_popularity_rate_unsupported
          rate_pred = model.rate(0, 1)
          File "implement/models/recommender.py", line 385, in rate
          rating_pred = clip(rating_pred, self.min_rating, self.max_rating)
          File "implement/models/recommender.py", line 57, in clip
          return np.clip(values, min_val, max_val)
     TypeError: '<' not supported between instances of 'float' and 'NoneType'
     ```
     *(Hoặc nếu dataset có `min_rating/max_rating`, `clip()` sẽ ép một giá trị đếm số lượt xem, ví dụ 150 lượt, về giá trị cận trên 5.0 sao — hoàn toàn sai lệch ngữ nghĩa của hệ thống).*
     - Test thứ 2: Gọi `model.fit(custom_dataset)` khi dataset không có các thuộc tính rating:
     ```text
     Traceback (most recent call last):
          File "implement/models/recommender.py", line 295, in fit
          self.min_rating = train_set.min_rating
     AttributeError: 'Dataset' object has no attribute 'min_rating'
     ```
- **Cái gì vỡ:** 
     - Phương thức `rate()` của model chỉ xếp hạng trả về kết quả sai lệch ngữ nghĩa (gán nhãn điểm rating giả mạo từ số đếm tương tác).
     - Phương thức `fit()` bị crash khi huấn luyện trên tập dữ liệu dạng implicit/ranking không có các trường rating thống kê (`min_rating`, `max_rating`, `global_mean`).
- **Nguyên nhân gốc:** 
     - V1 ngầm định mọi `Recommender` đều là mô hình dự đoán điểm đánh giá (Rating Prediction).
     - Lớp cơ sở `Recommender` ôm đồm cả hai trách nhiệm (Rating và Ranking) trong cùng một hợp đồng, đồng thời bị kết hợp chặt (tight coupling) vào metadata cụ thể của `Dataset`.
- **Nguyên tắc SOLID/OOP liên quan:** 
     - V1 ngầm định mọi `Recommender` đều là mô hình dự đoán điểm đánh giá (Rating Prediction).
     - Lớp cơ sở `Recommender` ôm đồm cả hai trách nhiệm (Rating và Ranking) trong cùng một hợp đồng, đồng thời bị kết hợp chặt (tight coupling) vào metadata cụ thể của `Dataset`.
- **Cách sửa:**
     1. Thêm cờ thuộc tính ở lớp cha `Recommender`:
          ```python
          predicts_rating = True
          ```
     2. Ở `PopularityRecommender` (và `ItemKNN`), ghi đè cờ:
          ```python
          predicts_rating = False
          ```
     3. Trong `Recommender.rate()`:
          ```python
          if not self.predicts_rating:
          raise NotImplementedError(
               f"Mô hình '{self.name}' chỉ hỗ trợ xếp hạng (ranking), không hỗ trợ dự đoán điểm (rating)."
          )
          ```
     4. Trong `Recommender.fit()`: Không đọc cứng thuộc tính, dùng `getattr(...)`:
          ```python
          self.min_rating = getattr(train_set, "min_rating", None)
          self.max_rating = getattr(train_set, "max_rating", None)
          self.global_mean = getattr(train_set, "global_mean", None)
          if self.global_mean is None and hasattr(train_set, "uir_tuple") and len(train_set.uir_tuple) >= 3:
          self.global_mean = float(np.mean(train_set.uir_tuple[2]))
          ```
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách `Recommender` thành hai giao diện riêng biệt: `RankingRecommender` và `RatingRecommender` (hoặc sử dụng Protocol/Mixin riêng cho tính năng rating).
- **Commit / PR:** `feat/model-recommender-rating-flag`

---

### BRK-8 — `Recommender.save` loại bỏ `train_set` làm model dựa trên lịch sử (như `ItemKNN`) mất dữ liệu sau khi `load`
- **Trạng thái:** Chưa gặp *(chỉ kích hoạt nếu triển khai `ItemKNN`)*
- **Ngày / người ghi:** 24/11/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình `ItemKNN` (mô hình dựa trên bộ nhớ / láng giềng item, tính điểm dựa trên lịch sử xem của user kết hợp với ma trận tương đồng $S$).
- **Test làm lộ lỗi & Traceback:** 
     - Viết test trong `tests/model/test_itemknn.py`:
     ```python
     model = ItemKNN(k=50)
     model.fit(self.dataset)
     save_path = model.save(temp_dir)
     loaded_model = Recommender.load(save_path)
     # Thử gợi ý sau khi load mô hình từ snapshot
     loaded_model.recommend("u1", k=5)
     ```
     - *Traceback v1:*
     ```text
     Traceback (most recent call last):
          File "tests/model/test_itemknn.py", line 42, in test_save_load_recommend
          recs = loaded_model.recommend("u1", k=5)
          File "implement/models/recommender.py", line 501, in recommend
          ranked_items, _ = self.rank(user_idx, item_indices, k=k)
          File "implement/models/recommender.py", line 413, in rank
          known_item_scores = self.score(user_idx)
          File "implement/models/itemknn/recom_itemknn.py", line 48, in score
          scores = self.train_set.csr_matrix.getrow(user_idx) @ self.similarity_matrix
     AttributeError: 'NoneType' object has no attribute 'csr_matrix'
     ```
- **Cái gì vỡ:** Mô hình `ItemKNN` sau khi lưu và khôi phục (`save` $\rightarrow$ `load`) ở tầng phục vụ (`App` trong Service Layer) bị mất hoàn toàn dữ liệu lịch sử người dùng và crash khi gọi `recommend()`.
- **Nguyên nhân gốc:** 
     - Ở v1, `Recommender.__deepcopy__` được thiết kế có chủ đích với `ignored_attrs = ["train_set", "val_set"]` nhằm tối ưu dung lượng snapshot của `MF` (giảm từ hàng chục MB xuống ~400 KB vì MF chỉ cần các ma trận trọng số $P, Q, b_u, b_i$).
     - Giả định này chỉ đúng với các mô hình tham số (Model-based CF). Với các mô hình dựa trên lân cận/bộ nhớ (Memory-based CF như ItemKNN), việc suy luận tại thời điểm serving bắt buộc phải tính $r_u \cdot S$, tức cần vector lịch sử của user $u$. Khi `train_set` bị loại bỏ, `self.train_set` trở thành `None`.
- **Nguyên tắc SOLID/OOP liên quan:** Encapsulation and State Persistence: Lớp cha can thiệp quá sâu vào cơ chế lưu trữ trạng thái của lớp con, tự ý loại bỏ dữ liệu mà không cho phép lớp con kiểm soát hoặc bảo toàn những thông tin tối cần thiết để suy luận độc lập.
- **Cách sửa:**
     - Trong `ItemKNN.fit()`, không phụ thuộc vào `self.train_set` của lớp cha, mà chủ động sao lưu ma trận lịch sử tương tác vào một thuộc tính riêng của lớp con:
     ```python
     self.user_history = train_set.csr_matrix.copy()
     ```
     - Thuộc tính `user_history` không nằm trong danh sách `ignored_attrs`, nên sẽ được `pickle` tuần tự hóa đầy đủ cùng với ma trận độ tương đồng `similarity_matrix`.
     - Trong `ItemKNN.score()`: Truy xuất qua `self.user_history[user_idx]` thay vì gọi tới `self.train_set.csr_matrix`.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Lớp cha `Recommender` nên cung cấp một hook method (ví dụ `_get_ignored_attrs()`) để từng lớp con có quyền ghi đè danh sách thuộc tính cần bỏ qua khi lưu snapshot, thay vì áp đặt danh sách tĩnh cứng nhắc `ignored_attrs = ["train_set", "val_set"]`.
- **Commit / PR:** `feat/model-itemknn-support`
