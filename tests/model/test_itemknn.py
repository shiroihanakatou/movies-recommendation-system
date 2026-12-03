# ===================================================
# Unit tests cho ItemKNN
# ===================================================

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
import numpy as np

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.data.dataset import Dataset
from implement.data.reader import Reader
from implement.eval_methods import StratifiedSplit
from implement.experiment import Experiment
from implement.metrics import NDCG, Recall
from implement.models import MODEL_REGISTRY, build_model
from implement.models.itemknn import ItemKNN
from implement.models.recommender import Recommender, ScoreException

class TestItemKNNCases(unittest.TestCase):
    """Kiểm thử ItemKNN theo SPEC 5.3"""

    def setUp(self):
        """Khởi tạo tập dữ liệu nhỏ từ tests/data.txt"""
        self.data_file = os.path.join(ROOT_DIR, "tests", "data.txt")
        self.reader = Reader()
        self.data = self.reader.read(self.data_file, fmt="UIR", sep=",")
        self.dataset = Dataset.from_uir(self.data, seed=42)

    def test_invalid_hyperparameters_raise_value_error(self):
        """k <= 0 hoặc binarize không phải bool phải ném ValueError."""
        with self.assertRaises(ValueError):
            ItemKNN(k=0)
        with self.assertRaises(ValueError):
            ItemKNN(k=-3)
        with self.assertRaises(ValueError):
            ItemKNN(k=True)
        with self.assertRaises(ValueError):
            ItemKNN(binarize="yes")

    def test_predicts_rating_is_false_and_rate_raises(self):
        """ItemKNN chỉ xếp hạng nên predicts_rating=False và rate() ném NotImplementedError."""
        model = ItemKNN(k=10).fit(self.dataset)
        self.assertFalse(model.predicts_rating)
        with self.assertRaises(NotImplementedError):
            model.rate(user_idx=0, item_idx=0)

    def test_similarity_matrix_is_symmetric_on_small_dataset(self):
        """Khi k đủ lớn trên dataset nhỏ, ma trận tương đồng phải đối xứng."""
        model = ItemKNN(k=50, binarize=True).fit(self.dataset)
        sim = model.sim_mat

        # Kiểm tra đối xứng: S - S^T phải không còn phần tử khác 0
        diff = sim - sim.T
        diff.eliminate_zeros()
        self.assertEqual(diff.nnz, 0)

        # Đường chéo bằng 0
        np.testing.assert_array_equal(sim.diagonal(), np.zeros(self.dataset.num_items))

        # Trên tests/data.txt, i1 và i2 có tập user giống hệt nhau -> cos(i1, i2) = 1.0
        i1 = self.dataset.iid_map["i1"]
        i2 = self.dataset.iid_map["i2"]
        i3 = self.dataset.iid_map["i3"]
        self.assertAlmostEqual(sim[i1, i2], 1.0, places=5)
        self.assertAlmostEqual(sim[i1, i3], 0.0, places=5)

    def test_topk_neighbor_pruning(self):
        """Mỗi item chỉ được giữ tối đa k láng giềng trong sim_mat."""
        records = [
            ("u1", "i1", 5.0), ("u1", "i2", 5.0), ("u1", "i3", 5.0), ("u1", "i4", 5.0),
            ("u2", "i1", 4.0), ("u2", "i2", 4.0), ("u2", "i3", 4.0),
            ("u3", "i1", 4.0), ("u3", "i2", 4.0),
        ]
        ds = Dataset.from_uir(records, seed=42)
        model = ItemKNN(k=1, binarize=True).fit(ds)

        col_nnz = np.diff(model.sim_mat.indptr)
        self.assertTrue(np.all(col_nnz <= 1))

    def test_score_modes_and_exceptions(self):
        """Kiểm tra score scalar/vector, chưa fit -> RuntimeError, user/item lạ -> ScoreException."""
        model = ItemKNN(k=10)
        with self.assertRaises(RuntimeError):
            model.score(user_idx=0)

        model.fit(self.dataset)

        scores_vec = model.score(user_idx=0)
        self.assertEqual(scores_vec.dtype, np.float64)
        self.assertEqual(len(scores_vec), self.dataset.num_items)

        scalar = model.score(user_idx=0, item_idx=1)
        self.assertAlmostEqual(scalar, scores_vec[1], places=10)

        with self.assertRaises(ScoreException):
            model.score(user_idx=9999)
        with self.assertRaises(ScoreException):
            model.score(user_idx=0, item_idx=9999)

    def test_save_load_preserves_recommendations_without_train_set(self):
        """Sau save() -> load(), train_set bị bỏ nhưng recommend() vẫn chạy đúng (BRK-8)."""
        model = ItemKNN(name="ItemKNNTest", k=10).fit(self.dataset)
        recs_before = model.recommend(user_id="u1", k=3)

        with tempfile.TemporaryDirectory() as tmpdir:
            saved_path = model.save(tmpdir)
            loaded = Recommender.load(saved_path)

            self.assertIsInstance(loaded, ItemKNN)
            self.assertFalse(hasattr(loaded, "train_set"))
            self.assertIsNotNone(loaded.user_history)
            recs_after = loaded.recommend(user_id="u1", k=3)
            self.assertEqual(recs_before, recs_after)

    def test_deterministic_ranking(self):
        """Gọi rank() nhiều lần trên cùng input phải cho kết quả giống hệt nhau."""
        model = ItemKNN(k=10).fit(self.dataset)
        r1, s1 = model.rank(user_idx=2, k=3)
        r2, s2 = model.rank(user_idx=2, k=3)
        np.testing.assert_array_equal(r1, r2)
        np.testing.assert_array_equal(s1, s2)

    def test_registry_and_experiment_integration(self):
        """ItemKNN đăng ký được trong MODEL_REGISTRY và chạy qua Experiment."""
        self.assertIs(MODEL_REGISTRY.get("itemknn"), ItemKNN)

        records = [
            ("u1", "i1", 5.0), ("u1", "i2", 4.0), ("u1", "i3", 4.5), ("u1", "i4", 2.0),
            ("u2", "i1", 5.0), ("u2", "i2", 4.5), ("u2", "i4", 4.0), ("u2", "i3", 1.0),
            ("u3", "i1", 4.0), ("u3", "i3", 5.0), ("u3", "i2", 4.0), ("u3", "i4", 2.0),
            ("u4", "i2", 5.0), ("u4", "i3", 4.0), ("u4", "i1", 4.5), ("u4", "i4", 5.0),
        ]
        eval_method = StratifiedSplit(
            data=records, test_size=0.25, seed=42, rating_threshold=4.0
        )
        model = build_model("itemknn", k=3)
        metrics = [Recall(k=2), NDCG(k=2)]

        exp = Experiment(
            eval_method=eval_method,
            models=[model],
            metrics=metrics,
            show_validation=False,
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            exp.run()

        output = buf.getvalue()
        self.assertIn("ItemKNN", output)
        self.assertIn("Recall@2", output)

if __name__ == "__main__":
    unittest.main()