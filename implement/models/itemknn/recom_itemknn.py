#====================================================
# Triển kahi mô hình ItemKNN (Item-Based Collaborative Filtering)
#
# Tham khảo cấu trúc từ Cornac
# https://github.com/PreferredAI/cornac/blob/master/cornac/models/knn/recom_knn.py
#====================================================

import numpy as np
from scipy.sparse import csr_matrix, diags
from ..recommender import Recommender, ScoreException

class ItemKNN(Recommender):
     """Mô hình lọc cộng tác dựa trên độ tương đồng giữa các item
     
     Parameters
     ----------
     name: str, optional, default: "ItemKNN"
          Tên mô hình
     k: int, optional, default: 50
          Số lượng láng giềng gần nhất (top-k) được giữ lại cho mỗi item
     binarize: bool, optional, default: True
          Nếu True, nhị phân hóa mọi tương tác đã xuất hiện thành 1.0 trước khi tính độ tương đồng Cosine
     trainable: bool, optional, default: True
          Nếu False, bỏ qua bước tính lại ma trận tương đồng khi gọi fit()
     verbose: bool, optional, default: False
          Nếu True, in thông tin tiến trình huấn luyện
     
     Attributes
     ----------
     user_history: scipy.sparse.csr_matrix, shape (num_users, num_items)
          Bản sao ma trận lịch sử tương tác của user
     sim_mat: scipy.sparse.csc_matrix, shape (num_items, num_items)
          Ma trận thưa lưu đỘ tương đồng giữa các item (cột j chứa top-k láng giềng của item j)
     """

     predicts_rating = False

     def __init__(
          self, 
          name = "ItemKNN",
          k = 50,
          binarize = True,
          trainable = True,
          verbose = False,
     ):
          if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
               raise ValueError(f"k = {k} không hợp lệ. Yêu cầu k > 0")

          if not isinstance(binarize, bool):
               raise ValueError("binarize phải là kiểu bool")

          super().__init__(name = name, trainable=trainable, verbose=verbose)
          self.k = k
          self.binarize = binarize
          self.user_history = None
          self.sim_mat = None

     def fit(self, train_set, val_set = None):
          """Xây dựng ma trận tương đồng item từ dữ liệu train
          
          Parameters
          ----------
          train_set: Dataset
               Tập dữ liệu train có thuộc tính ''csr_matrix''
          val_set: Dataset, optional, default: None
               Tập kiểm định 
          
          Returns
          -------
          self: ItemKNN
               Trả về chính đối tượng để hỗ trợ method chaining
          """

          super().fit(train_set, val_set)

          if self.trainable:
               X = train_set.csr_matrix.copy().astype(np.float32)
               X.eliminate_zeros()

               if self.binarize and X.nnz > 0:
                    X.data = np.ones_like(X.data, dtype = np.float32)

               # Lưu lịch sử tương tác riêng
               self.user_history = X

               # Chuẩn hóa L2 theo từng cột (mỗi hàng của X_item là vector của 1 item)
               X_item = X.T.tocsr()
               col_sq_norms = np.asarray(X_item.power(2).sum(axis = 1)).ravel()
               col_norms = np.sqrt(col_sq_norms)
               inv_norms = np.where(col_norms > 0, 1.0/col_norms, 0.0).astype(np.float32)
               X_norm = diags(inv_norms, format = "csr") @ X_item

               # Tính cosine theo từng khối 
               top_k = min(self.k, max(0, self.num_items - 1))
               block_size = 512
               rows_list, cols_list, data_list = [], [], []

               if top_k > 0:
                    for start in range(0, self.num_items, block_size):
                         end = min(start + block_size, self.num_items)
                         block_sim = (X_norm[start:end] @ X_norm.T).toarray()

                         for offset, item_idx in enumerate(range(start, end)):
                              row = block_sim[offset]
                              row[item_idx] = 0.0

                              pos_idx = np.flatnonzero(row > 0)
                              if len(pos_idx) == 0:
                                   continue

                              if len(pos_idx) > top_k:
                                   # Sắp xếp tương đồng giảm dần, hòa thì idx nhỏ trước
                                   order = np.lexsort((pos_idx, -row[pos_idx]))[:top_k]
                                   pos_idx = pos_idx[order]

                              rows_list.append(np.full(len(pos_idx), item_idx, dtype = np.int32))
                              cols_list.append(pos_idx.astype(np.int32))
                              data_list.append(row[pos_idx].astype(np.float32))

               if rows_list:
                    rows = np.concatenate(rows_list)
                    cols = np.concatenate(cols_list)
                    data = np.concatenate(data_list)
               
               else:
                    rows = np.array([], dtype = np.int32)
                    cols = np.array([], dtype = np.int32)
                    data = np.array([], dtype = np.float32)

               # Hàng i của S_rows chứa top-k láng giềng của item i 
               # Chuyển vị sang CSC để cột j là tập láng giềng phục vụ X[u] @ sim_mat

               S_rows = csr_matrix(
                    (data, (rows, cols)),
                    shape = (self.num_items, self.num_items),
                    dtype = np.float32,
               )
               self.sim_mat = S_rows.T.tocsc()

               if self.verbose:
                    print(
                         f"[{self.name}] Đã tính ma trận tương đồng ItemKNN"
                         f"(items = {self.num_items}, k = {self.k}, nnz = {self.sim_mat.nnz})"
                    )

          return self

     def score(self, user_idx, item_idx=None):
          """Tính điểm gợi ý cho cặp (user, item) dựa trên lịch sử user và sim_mat
          
          Parameters
          ----------
          user_idx: int
               Chỉ số của user
          item_idx: int, optional, default: None
               Chỉ số của item
               - Nếu None: return vector điểm ''np.float64'' của toàn bộ items
               - Nếu được truyền: trả về một giá trị scalar ''float'' (64-bit)
          
          Returns
          -------
          float hoặc np.ndarray
               Điểm tương đồng kèm thành phần tie-break ở độ chính xác ''float64''
          
          Raises
          -------
          RuntimeError
               Khi mô hình chưa được train qua fit()
          ScoreException
               Khi user_idx hoặc item_idx chưa từng xuất hiện trong train
          """

          self._check_is_fitted()

          if not self.knows_user(user_idx):
               raise ScoreException(
                    f"Không thể dự đoán cho user {user_idx} vì không có trong tập train"
               )

          if item_idx is not None and not self.knows_item(item_idx):
               raise ScoreException(
                    f"Không thể dự đoán cho item {item_idx} vì không có trong tập train"
               )

          user_vec = self.user_history.getrow(user_idx)

          if item_idx is None:
               raw_score = (user_vec @ self.sim_mat).toarray().ravel().astype(np.float64)
               indices = np.arange(self.num_items, dtype = np.float64)
               return raw_score + 1e-6 * (self.num_items - indices) / self.num_items

          raw_score = float((user_vec @ self.sim_mat.getcol(item_idx)).toarray().item())
          return float(
               raw_score + 1e-6 * (self.num_items - item_idx) / self.num_items
          )