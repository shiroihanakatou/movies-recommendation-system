import json
import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.datasets import movielens
from implement.eval_methods import StratifiedSplit
from implement.metrics import NDCG, Recall
from implement.models import MF

DATA_PATH = os.path.join(ROOT_DIR, "data", "ratings.csv")
GOLDEN_JSON_PATH = os.path.join(ROOT_DIR, "tests", "golden", "v1_mf_seed42.json")


@unittest.skipUnless(os.environ.get("RUN_SLOW"), "slow")
class TestGoldenV1(unittest.TestCase):
    """Khóa hành vi và số liệu chuẩn của hệ thống Đồ án 1 (v1)."""

    @classmethod
    def setUpClass(cls):
        cls.data = movielens.load_feedback(DATA_PATH)

    def test_stratified_split_and_diagnostics_three_seeds(self):
        expected = {
            1: (80896, 19940, 19160, 780, 597, 13),
            42: (80896, 19940, 19138, 802, 595, 15),
            3005: (80896, 19940, 19103, 837, 602, 8),
        }

        for seed, (
            exp_train,
            exp_test_raw,
            exp_test_kept,
            exp_dropped,
            exp_eval_users,
            exp_skipped_users,
        ) in expected.items():
            with self.subTest(seed=seed):
                splitter = StratifiedSplit(data=self.data, seed=seed)
                _, raw_test = splitter.split(self.data)

                train_count = splitter.train_set.num_ratings
                test_raw_count = len(raw_test)
                test_kept_count = splitter.test_set.num_ratings
                dropped_count = test_raw_count - test_kept_count

                self.assertEqual(train_count, exp_train)
                self.assertEqual(test_raw_count, exp_test_raw)
                self.assertEqual(test_kept_count, exp_test_kept)
                self.assertEqual(dropped_count, exp_dropped)

                model = MF(k=10, seed=seed)
                splitter.evaluate(model, [Recall(10), NDCG(10)])

                self.assertEqual(
                    splitter.diagnostics["evaluated_users"], exp_eval_users
                )
                self.assertEqual(
                    splitter.diagnostics["skipped_no_positive_users"],
                    exp_skipped_users,
                )

    def test_mf_seed42_metrics_match_v1_golden(self):
        with open(GOLDEN_JSON_PATH, "r", encoding="utf-8") as f:
            expected_metrics = json.load(f)

        splitter = StratifiedSplit(data=self.data, seed=42)
        model = MF(k=10, seed=42)
        result, _ = splitter.evaluate(model, [Recall(10), NDCG(10)])

        for metric_name, expected_val in expected_metrics.items():
            with self.subTest(metric=metric_name):
                actual_val = result.metric_avg_results[metric_name]
                self.assertLess(abs(actual_val - expected_val), 1e-9)


if __name__ == "__main__":
    unittest.main()