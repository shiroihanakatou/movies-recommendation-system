# Breakage Log — Trần Đình Hưng (Model Layer)

> **Quy ước (SPEC mục 1 & 8):** Viết unit test đỏ làm lộ lỗi **trước** khi sửa code nguồn, dán nguyên văn đoạn `Traceback` vào mục tương ứng rồi mới sửa cho test xanh. Chỉ sửa file này để tránh xung đột khi merge PR.

---

### BRK-5 — `Recommender.rank` không ổn định khi hòa điểm (`argpartition` vs `argsort`)
- **Trạng thái:** Đã sửa
- **Ngày / người ghi:** 24/11/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình xếp hạng không cá nhân hóa `PopularityRecommender`. Với tập dữ liệu thưa, nhiều bộ phim có số lượt xem (hoặc số lượt đánh giá tích cực) bằng nhau tuyệt đối.
- **Test làm lộ lỗi & Traceback:** `tests/model/test_recommender.py::test_rank_tie_break_prefers_smaller_position`
     ```text
     FAIL: test_rank_tie_break_prefers_smaller_position
     File "tests/model/test_recommender.py", line 237, in test_rank_tie_break_prefers_smaller_position
          np.testing.assert_array_equal(ranked_all, np.array([0, 1, 2]))
     ... (numpy testing internal frames) ...
     AssertionError: Arrays are not equal (Mismatched elements: 2 / 3)
     ACTUAL: array([2, 1, 0])
     DESIRED: array([0, 1, 2])
     ```
- **Cái gì vỡ:** Tính tất định (Determinism) của hệ thống gợi ý. Một bài toán khuyến nghị chuẩn bắt buộc: *cùng input $\rightarrow$ cùng output*.
- **Nguyên nhân gốc:**
     - Trong v1 với mô hình `MF`, điểm dự đoán là số thực liên tục $\hat{r}_{ui} \in \mathbb{R}$ tính từ tích vô hướng vector ma trận thực, xác suất hòa điểm là cực kỳ thấp ($< 10^{-6}$). Vì vậy, v1 đã chọn dùng `np.argpartition` để tối ưu $O(N + K \log K)$ mà không tính đến bài toán hòa điểm (tie-break).
     - Sang v2, mô hình `Popularity` đếm số lượng nguyên (`counts` là số nguyên), dẫn đến hàng loạt item hòa điểm cùng lúc.
- **Nguyên tắc SOLID/OOP liên quan:** **LSP (Liskov Substitution Principle):** `PopularityRecommender` kế thừa từ `Recommender` nhưng không đảm bảo được hợp đồng về tính tất định như kỳ vọng của client.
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
- **Commit / PR:** `Model_Phase2` (test đỏ: `266651c`, `a282a9b`; sửa lỗi: `f5f3cff`)

---

### BRK-6 — `Recommender.fit` và `rate` giả định mọi mô hình đều dự đoán explicit rating
- **Trạng thái:** Đã sửa
- **Ngày / người ghi:** 24/11/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình chỉ làm nhiệm vụ xếp hạng (Non-rating / Ranking-only model) như `PopularityRecommender` (hoặc `ItemKNN`).
- **Test làm lộ lỗi & Traceback:**
     - *Nhánh `rate()` (`tests/model/test_popularity.py::test_rate_raises_not_implemented_error`):*
     ```text
     FAIL: test_rate_raises_not_implemented_error
          File "tests/model/test_popularity.py", line 175, in test_rate_raises_not_implemented_error
          with self.assertRaises(NotImplementedError):
     AssertionError: NotImplementedError not raised
     ```
     - *Nhánh `fit()` (`tests/model/test_recommender.py::test_fit_works_without_precomputed_rating_metadata`):*
     ```text
     ERROR: test_fit_works_without_precomputed_rating_metadata
          File "tests/model/test_recommender.py", line 248, in test_fit_works_without_precomputed_rating_metadata
          model.fit(raw_dataset)
          File "implement/models/recommender.py", line 295, in fit
          self.min_rating = train_set.min_rating
     AttributeError: 'Dataset' object has no attribute 'min_rating'. Did you mean: 'num_ratings'?
     ```
- **Cái gì vỡ:** 
     - Phương thức `rate()` của model chỉ xếp hạng trả về kết quả sai lệch ngữ nghĩa (gán nhãn điểm rating giả mạo từ số đếm tương tác).
     - Phương thức `fit()` bị crash khi huấn luyện trên tập dữ liệu dạng implicit/ranking không có các trường rating thống kê (`min_rating`, `max_rating`, `global_mean`).
- **Nguyên nhân gốc:** 
     - V1 ngầm định mọi `Recommender` đều là mô hình dự đoán điểm đánh giá (Rating Prediction).
     - Lớp cơ sở `Recommender` ôm đồm cả hai trách nhiệm (Rating và Ranking) trong cùng một hợp đồng, đồng thời bị kết hợp chặt (tight coupling) vào metadata cụ thể của `Dataset`.
- **Nguyên tắc SOLID/OOP liên quan:**
     - **LSP (Liskov Substitution Principle):** `PopularityRecommender` và `ItemKNN` là lớp con của `Recommender`, nhưng không thể thực hiện hành vi `rate()` hợp lệ như lớp cha.
     - **ISP (Interface Segregation Principle):** Giao diện `Recommender` bị phình to (Fat Interface) khi gộp chung trách nhiệm Rating Prediction và Ranking, đồng thời phụ thuộc chặt vào metadata rating của `Dataset`.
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
     4. Trong `Recommender.fit()`: giữ bước kiểm tra rỗng chạy trước, đọc metadata qua `getattr(...)` và tự tính dự phòng `min_rating`, `max_rating`, `global_mean` từ `train_set.uir_tuple[2]` khi thiếu:
          ```python
          self.min_rating = getattr(train_set, "min_rating", None)
          self.max_rating = getattr(train_set, "max_rating", None)
          self.global_mean = getattr(train_set, "global_mean", None)
          if (self.min_rating is None or self.max_rating is None or self.global_mean is None) and hasattr(train_set, "uir_tuple"):
               ratings = np.asarray(train_set.uir_tuple[2], dtype=np.float64)
               if self.min_rating is None: self.min_rating = float(np.min(ratings))
               if self.max_rating is None: self.max_rating = float(np.max(ratings))
               if self.global_mean is None: self.global_mean = float(np.mean(ratings))
          ```
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Tách `Recommender` thành hai giao diện riêng biệt: `RankingRecommender` và `RatingRecommender` (hoặc sử dụng Protocol/Mixin riêng cho tính năng rating).
- **Commit / PR:** `Model_Phase2` (test đỏ: `266651c`, `a282a9b`; sửa lỗi: `f5f3cff`)

---

### BRK-8 — `Recommender.save` loại bỏ `train_set` làm model dựa trên lịch sử (như `ItemKNN`) mất dữ liệu sau khi `load`
- **Trạng thái:** Đã sửa 
- **Ngày / người ghi:** 03/12/2026 - Đình Hưng
- **Thay đổi gây ra:** Bổ sung mô hình `ItemKNN` (`implement/models/itemknn/recom_itemknn.py`), mô hình lọc cộng tác dựa trên bộ nhớ, cần lịch sử tương tác của user để nhân với ma trận tương đồng `sim_mat` lúc suy luận.
- **Test làm lộ lỗi & Traceback:**
  - Kiểm chứng trực tiếp sau `Recommender.save()` $\rightarrow$ `Recommender.load()` rằng `train_set` đã bị loại bỏ khỏi object:
    ```text
    Traceback (most recent call last):
      File "<string>", line 1, in <module>
    AttributeError: 'ItemKNN' object has no attribute 'train_set'
    ```
  - Test khóa hành vi sau khi sửa: `tests/model/test_itemknn.py::test_save_load_preserves_recommendations_without_train_set` xác nhận `hasattr(loaded, "train_set")` là `False`, nhưng `loaded.user_history` vẫn được giữ nguyên và `loaded.recommend("u1", k=3)` cho kết quả giống hệt trước khi lưu.
- **Cái gì vỡ:** Nếu `ItemKNN.score()` phụ thuộc vào `self.train_set.csr_matrix`, mô hình sau khi `save` $\rightarrow$ `load` ở Service Layer (`App`) sẽ mất hoàn toàn dữ liệu lịch sử người dùng và crash khi gọi `recommend()`.
- **Nguyên nhân gốc:**
  - Ở v1, `Recommender.__deepcopy__` khai báo `ignored_attrs = ["train_set", "val_set"]` để tối ưu dung lượng snapshot cho `MF` (~400 KB).
  - Giả định này chỉ đúng với mô hình tham số (`MF`), không đúng với mô hình dựa trên bộ nhớ (`ItemKNN`) vốn cần vector lịch sử $r_u$ tại thời điểm suy luận.
- **Nguyên tắc SOLID/OOP liên quan:** **Encapsulation & State Persistence** — Lớp cha can thiệp cứng vào cơ chế lưu trữ trạng thái thông qua `ignored_attrs`, chưa cung cấp hook để lớp con tự định nghĩa dữ liệu tối thiểu cần bảo toàn.
- **Cách sửa:**
  - Trong `ItemKNN.fit()`, sao lưu riêng ma trận lịch sử tương tác vào thuộc tính `self.user_history = X` (không nằm trong `ignored_attrs`).
  - Trong `ItemKNN.score()`, truy xuất `self.user_history.getrow(user_idx)` thay vì `self.train_set.csr_matrix`.
- **Nếu thiết kế lại v1 thì sẽ làm gì:** Cung cấp hook method (ví dụ `_get_ignored_attrs()`) ở lớp cha `Recommender` để từng lớp con tự quyết định danh sách thuộc tính cần bỏ qua khi lưu snapshot.
- **Commit / PR:** `Model_Phase2` (commit `7ebd87b`)