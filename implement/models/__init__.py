from .recommender import Recommender
from .mf import MF
from .popularity import PopularityRecommender

MODEL_REGISTRY = {
     "mf": MF,
     "popularity": PopularityRecommender,
}

def build_model(name, **kwargs):
     """Khởi tạo mô hình gợi ý theo tên trong MODEL_REGISTRY
     
     Parameters 
     ----------
     name: str
          Tên khóa của mô hình
     **kwargs: dict
          Các tham số khởi tạo truyền thẳng vào lớp mô hình tương ứng
          
     Returns
     -------
     Recommender
          Thể hiện của lớp mô hình được yêu cầu
          
     Raises
     ------
     ValueError 
          Khi ''name'' không phải chuỗi hợp lệ hoặc không có trong MODEL_REGISTRY
     """
     if not isinstance(name, str):
          valid_names = ", ".join(sorted(MODEL_REGISTRY.keys()))
          raise ValueError(
               f"Tên mô hình không hợp lệ: {name!r}. Các mô hình hỗ trợ: {valid_names}"
          )

     key = name.strip().lower()
     if key not in MODEL_REGISTRY:
          valid_names = ", ".join(sorted(MODEL_REGISTRY.keys()))
          raise ValueError(
               f"Tên mô hình không hợp lệ: {name!r}. Các mô hình hỗ trợ: {valid_names}"
          )
     
     return MODEL_REGISTRY[key](**kwargs)

__all__ = [
     "Recommender",
     "MF",
     "PopularityRecommender",
     "MODEL_REGISTRY",
     "build_model",
]
