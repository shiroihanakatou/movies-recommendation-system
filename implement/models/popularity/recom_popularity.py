#====================================================
#
# Triển khai mô hình PopularityRecommender
#
# Tham khảo từ Cornac MostPop:
#    https://github.com/PreferredAI/cornac/blob/master/cornac/models/most_pop/recom_most_pop.py
#
#====================================================

import numpy as np
from ..recommender import Recommender, ScoreException

class PopularityRecommender(Recommender):
     """Mô hình gợi ý dựa trên độ phổ biến toàn cục
     
     Parameters
     ----------
     name: str, optional, default: "Popularity"
          Tên mô hình
     mode: str, optional, default: "count"
          Cách tính:
          - "count": đếm tổng số lượt tương tác mỗi item
          - "positive": chỉ đếm các lượt tương tác có rating >= 4.0
     trainable: bool, optional, default: True
          Nếu False, bỏ qua bước thống kê lại khi gọi fit()
     verbose: bool, optional, default: False
          Nếu True, in thông tin chi tiết trong quá trình huấn luyện
          
     Attributes
     ----------
     item_counts: np.ndarray, shape(num_items, )
          Mảng số lượt tươn tác của từng item trong tập train
     """

     predicts_rating = False

     def __init__(self, name = "Popularity", mode = "count", trainable = True, verbose = False):
          if mode not in ("count", "positive"):
               raise ValueError(
                    f"mode = '{mode}' không hợp lệ"
               )
          super().__init__(name=name, trainable=trainable, verbose=verbose)
          self.mode = mode
          self.item_counts = None

     def fit(self, train_set, val_set = None):
          """Thống kê độ phổ biến của từng item trong tập train
          
          Parameters
          ----------
          train_set: Dataset
               Tập dữ liệu huấn luyện có thuộc tính ''uir_tuple''
          val_set: Dataset, optional, default: None
               Tập kiểm định 
               
          Returns
          -------
          self: PopularityRecommender
               Trả về chính đối tượng để hỗ trợ method chaining
          """
          super().fit(train_set, val_set)

          if self.trainable:
               _, i_indices, ratings = train_set.uir_tuple
               i_indices = np.asarray(i_indices, dtype = np.int64)

               if self.mode == "count":
                    self.item_counts = np.bincount(i_indices, minlength = self.num_items)

               else:
                    pos_mask = np.asarray(ratings) >= 4.0
                    self.item_counts = np.bincount(
                         i_indices[pos_mask], minlength = self.num_items
                    )

               if self.verbose:
                    print(
                         f"{self.name} Đã thống kê độ phổ biến cho {self.num_items} items"
                         f" (mode = '{self.mode}')"
                    )
          return self

     def score(self, user_idx, item_idx = None):
          """Tính độ phổ biến cho item
          
          Parameters
          ----------
          user_idx: int
               Chỉ số của user
          item_idx: int, optional, default: None
               Chỉ số của item
               - Nếu None: trả về vector điểm của toàn bộ items
               - Ngược lại: trả về một giá trị scalar
          
          Returns
          -------
          float hoặc np.ndarray
               Điểm phổ biến kèm thành phần tie-break ở độ chính xác ''float64'' để đảm bảo thứ tự tất định khi bằng điểm
          
          Raises 
          ------
          RuntimeError
               Khi mô hình chưa được huấn luyện qua fit()
          ScoreException
               Khi item_idx được chỉ định nhưng không có trong train
          """
          self._check_is_fitted()

          if item_idx is None:
               indices = np.arange(self.num_items, dtype = np.float64)
               return (
                    self.item_counts.astype(np.float64) + 1e-6 * (self.num_items - indices) / self.num_items
               )

          if not self.knows_item(item_idx):
               raise ScoreException(
                    f"Không thể dự đoán cho item {item_idx} vì không có trong tập train"
               )
          
          return float(
               self.item_counts[item_idx] + 1e-6 * (self.num_items - item_idx) / self.num_items
          )