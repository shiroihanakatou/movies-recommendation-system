#================================================
# Unit Tests cho PopularityRecommender 
#================================================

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

try: 
    from implement.eval_methods import TemporalSplit
except ImportError:
    TemporalSplit = None

from implement.experiment import Experiment
from implement.metrics import NDCG, Recall
from implement.models import build_model
from implement.models.popularity import PopularityRecommender
from implement.models.recommender import Recommender, ScoreException

class TestPopularityRecommenderCases(unittest.TestCase):
    """Kiểm thử PopularityRecommender"""

    def setUp(self):
        """Khởi tạo tập dữ liệu nhỏ từ tests/data.txt"""
        self.data_file = os.path.join(ROOT_DIR, "tests", "data.txt")
        self.reader = Reader()
        self.data = self.reader.read(self.data_file, fmt="UIR", sep=",")
        self.dataset = Dataset.from_uir(self.data, seed = 42)

        ratings = self.dataset.uir_tuple[2]
        self.dataset.min_rating = float(np.min(ratings))
        self.dataset.max_rating = float(np.max(ratings))
        self.dataset.global_mean = float(np.mean(ratings))

    def test_invalid_mode_raises_value_error(self):
        """mode không hợp lệ phải trả ValueError ngay khi khởi tạo"""
        with self.assertRaises(ValueError):
            PopularityRecommender(mode = "invalid_mode")

    def test_predicts_rating_flag_is_false(self):
        """PopularityRecommender chỉ xếp hạng nên predicts_rating là False"""
        model = PopularityRecommender()
        self.assertFalse(model.predicts_rating)

    def test_counts_and_most_popular_first(self):
        """Đếm số lượng tương tác và xếp item phổ biến nhất"""
        model = PopularityRecommender(mode = "count").fit(self.dataset)
        self.assertTrue(model.is_fitted)

        i1_idx = self.dataset.iid_map["i1"]
        i2_idx = self.dataset.iid_map["i2"]
        i3_idx = self.dataset.iid_map["i3"]

        self.assertEqual(model.item_counts[i1_idx], 2)
        self.assertEqual(model.item_counts[i2_idx], 2)
        self.assertEqual(model.item_counts[i3_idx], 1)

        scores = model.score(user_idx=0)
        self.assertEqual(scores.dtype, np.float64)
        self.assertGreater(scores[i1_idx], scores[i3_idx])
        self.assertGreater(scores[i1_idx], scores[i2_idx])

        recs = model.recommend(user_id="u3", k=3)
        self.assertEqual(recs, ["i1", "i2", "i3"])

    def test_positive_mode_counts_only_high_ratings(self):
        """mode='positive' chỉ đếm các tương tác có rating >= 4.0"""
        model = PopularityRecommender(mode="positive").fit(self.dataset)

        i1_idx = self.dataset.iid_map["i1"]
        i2_idx = self.dataset.iid_map["i2"]
        i3_idx = self.dataset.iid_map["i3"]

        self.assertEqual(model.item_counts[i1_idx], 2)
        self.assertEqual(model.item_counts[i2_idx], 0)
        self.assertEqual(model.item_counts[i3_idx], 0)

        recs = model.recommend(user_id="u1", k=2)
        self.assertEqual(recs[0], "i1")

    def test_rank_deterministic_in_ties(self):
        """Gọi rank() hai lần liên tiếp trên item cùng điểm phải cho kết quả giống nhau"""
        model = PopularityRecommender(mode="positive").fit(self.dataset)
        r1, s1 = model.rank(user_idx=0, k=3)
        r2, s2 = model.rank(user_idx=0, k=3)

        np.testing.assert_array_equal(r1, r2)
        np.testing.assert_array_equal(s1, s2)

    def test_unknown_user_still_gets_score_and_unknown_item_raises(self):
        """User lạ vẫn nhận điểm bình thường; item lạ trả về ScoreException"""
        model = PopularityRecommender().fit(self.dataset)

        score_unknown_user = model.score(user_idx=9999)
        score_known_user = model.score(user_idx=0)
        np.testing.assert_array_equal(score_unknown_user, score_known_user)

        scalar_unknown_user = model.score(user_idx=9999, item_idx=0)
        self.assertIsInstance(scalar_unknown_user, float)
        self.assertAlmostEqual(scalar_unknown_user, score_unknown_user[0])

        with self.assertRaises(ScoreException):
            model.score(user_idx=0, item_idx=9999)

    def test_score_rank_recommend_before_fit_raise_runtime_error(self):
        """Gọi dự đoán trước khi fit()"""
        model = PopularityRecommender()

        with self.assertRaises(RuntimeError):
            model.score(user_idx=0, item_idx=0)
        with self.assertRaises(RuntimeError):
            model.score(user_idx=0)
        with self.assertRaises(RuntimeError):
            model.rank(user_idx=0)
        with self.assertRaises(RuntimeError):
            model.recommend(user_id="u1")

    def test_save_load_preserves_recommendations(self):
        """save() rồi load() phải giữ nguyên kết quả recommend()"""
        model = PopularityRecommender(name="PopTest", mode="count").fit(self.dataset)
        recs_before = model.recommend(user_id="u1", k = 3)

        with tempfile.TemporaryDirectory() as tmpdir:
            saved_path = model.save(tmpdir)
            self.assertIsNotNone(saved_path)
            loaded = Recommender.load(saved_path)

            self.assertIsInstance(loaded, PopularityRecommender)
            self.assertFalse(loaded.trainable)
            self.assertFalse(loaded.predicts_rating)
            recs_after = loaded.recommend(user_id = "u1", k=3)
            self.assertEqual(recs_before, recs_after)

    def test_runs_with_experiment_stratified_split(self):
        """Chạy hoàn chỉnh qua Experiment với StratifiedSplit."""
        records = [
            ("u1", "i1", 5.0), ("u1", "i2", 4.0), ("u1", "i3", 4.5), ("u1", "i4", 2.0),
            ("u2", "i1", 5.0), ("u2", "i2", 4.5), ("u2", "i4", 4.0), ("u2", "i3", 1.0),
            ("u3", "i1", 4.0), ("u3", "i3", 5.0), ("u3", "i2", 4.0), ("u3", "i4", 2.0),
            ("u4", "i2", 5.0), ("u4", "i3", 4.0), ("u4", "i1", 4.5), ("u4", "i4", 5.0),
        ]

        eval_method = StratifiedSplit(
            data=records, test_size=0.25, seed=42, rating_threshold=4.0
        )
        model = PopularityRecommender(name="Popularity")
        metrics = [Recall(k = 2), NDCG(k = 2)]

        exp = Experiment(
            eval_method=eval_method,
            models=[model],
            metrics=metrics,
            show_validation=False
        )

        buf = io.StringIO()
        with redirect_stdout(buf):
            exp.run()

        output = buf.getvalue()
        self.assertIn("Popularity", output)
        self.assertIn("Recall@2", output)
        self.assertIn("NDCG@2", output)

    def test_rate_raises_not_implemented_error(self):
        """rate() trên model không dự đoán rating (BRK-6)"""
        model = PopularityRecommender().fit(self.dataset)
        with self.assertRaises(NotImplementedError):
            model.rate(user_idx=0, item_idx=0)

    def test_runs_positive_mode_with_experiment_stratified_split(self):
        """Chạy Experiment với PopularityRecommender(mode = 'positive') qua build_model"""
        records = [
            ("u1", "i1", 5.0), ("u1", "i2", 4.0), ("u1", "i3", 2.0), ("u1", "i4", 4.5),
            ("u2", "i1", 5.0), ("u2", "i2", 1.5), ("u2", "i4", 4.0), ("u2", "i3", 4.0),
            ("u3", "i1", 4.0), ("u3", "i3", 5.0), ("u3", "i2", 4.0), ("u3", "i4", 2.0),
            ("u4", "i2", 5.0), ("u4", "i3", 4.0), ("u4", "i1", 4.5), ("u4", "i4", 5.0),
        ]

        eval_method = StratifiedSplit(
            data=records, test_size=0.25, seed=42, rating_threshold=4.0
        )
        model = build_model("popularity", name="PopPositive", mode = "positive")
        metrics = [Recall(k = 2), NDCG(k = 2)]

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
        self.assertIn("PopPositive", output)
        self.assertIn("Recall@2", output)
        self.assertIn("NDCG@2", output)

    @unittest.skipIf(TemporalSplit is None, "TemporalSplit chưa có")

    def test_runs_with_experiment_temporal_split(self):
        """Chạy hoàn chỉnh PopularityRecommender qua Experiment với TemporalSplit"""
        uirt_records = [
            ("u1", "i1", 5.0, 100), ("u1", "i2", 4.0, 200), ("u1", "i3", 2.0, 300), ("u1", "i4", 4.5, 400),
            ("u2", "i4", 5.0, 110), ("u2", "i1", 4.0, 210), ("u2", "i2", 4.5, 310), ("u2", "i3", 5.0, 410),
            ("u3", "i3", 4.5, 120), ("u3", "i4", 2.0, 220), ("u3", "i1", 5.0, 320), ("u3", "i2", 4.5, 420),
            ("u4", "i2", 5.0, 130), ("u4", "i3", 4.0, 230), ("u4", "i4", 4.5, 330), ("u4", "i1", 4.5, 430),
        ]

        eval_method = TemporalSplit(
            data = uirt_records, test_size = 0.25, seed = 42, rating_threshold = 4.0, fmt = "UIRT"
        )

        models = [
            PopularityRecommender(name="PopCount", mode = "count"),
            PopularityRecommender(name = "PopPositive", mode = "positive")
        ]

        metrics = [Recall(k = 2), NDCG(k = 2)]
        exp = Experiment(
            eval_method=eval_method,
            models=models,
            metrics=metrics,
            show_validation=False,
        )

        buf = io.StringIO()
        with redirect_stdout(buf):
            exp.run()

        output = buf.getvalue()
        self.assertIn("PopCount", output)
        self.assertIn("PopPositive", output)
        self.assertIn("Recall@2", output)
        self.assertIn("NDCG@2", output)
        
if __name__ == "__main__":
    unittest.main()