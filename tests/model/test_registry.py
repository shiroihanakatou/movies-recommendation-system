#====================================================
# Unit test for MODEL_REGISTRY and build_model
#====================================================

import os
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, "../.."))
if ROOT_DIR not in sys.path:
     sys.path.insert(0, ROOT_DIR)

import implement
from implement.models import (
     MF, 
     MODEL_REGISTRY,
     PopularityRecommender,
     Recommender,
     build_model
)

class TestModelRegistry(unittest.TestCase):
     """Kiểm thử đăng kí và khởi tạo mô hình qua build_model()"""

     def test_registry_contains_expected_models(self):
          """MODEL_REGISTRY phải chứa đầy đủ 'mf' và 'popularity'"""
          self.assertIs(MODEL_REGISTRY.get("mf"), MF)
          self.assertIs(MODEL_REGISTRY.get("popularity"), PopularityRecommender)

     def test_build_model_mf_and_popularity(self):
          """build_model() khởi tạo đúng lớp và truyền đúng kwargs"""
          mf_model = build_model("mf", k = 5, seed = 42)
          self.assertIsInstance(mf_model, MF)
          self.assertIsInstance(mf_model, Recommender)
          self.assertEqual(mf_model.k, 5)
          self.assertEqual(mf_model.seed, 42)

          pop_model = build_model("popularity", mode = "positive")
          self.assertIsInstance(pop_model, PopularityRecommender)
          self.assertEqual(pop_model.mode, "positive")

     def test_build_model_is_case_insensitive_and_strips_spaces(self):
          """Châp nhận chữ hoa/thường và khoảng trắng thừa ở tên model"""
          model = build_model("  MF ", k = 8)
          self.assertIsInstance(model, MF)
          self.assertEqual(model.k, 8)

     def test_build_model_invalid_name_lists_valid_options(self):
          """Tên sai hoặc không phải chuỗi thì trả về ValueError"""
          with self.assertRaises(ValueError) as ctx:
               build_model("unknown_model")
          msg = str(ctx.exception)
          self.assertIn("mf", msg)
          self.assertIn("popularity", msg)

          with self.assertRaises(ValueError) as ctx_none:
               build_model(None)
          self.assertIn("mf", str(ctx_none.exception))

     def test_no_circular_import_breaks_experiment_export(self):
          """Đảm bảo import implement.models không làm gãy implement.Experiment"""
          self.assertTrue(hasattr(implement, "Experiment"))

if __name__ == "__main__":
     unittest.main()