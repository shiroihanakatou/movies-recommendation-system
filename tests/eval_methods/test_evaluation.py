
#====================================================
# Unit Tests for Evaluation
#    - Invalid configurations and input validation
#    - Per-user stratified split and reproducibility
#    - Dataset mappings and unknown filtering
#    - Recall@K and NDCG@K correctness
#    - Evaluation pipeline and candidate filtering
#    - Per-user results and macro averaging
#====================================================
import os
import random
import sys
import unittest
from collections import Counter
from math import log2

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.data.reader import Reader
from implement.eval_methods.base_method import BaseMethod, ranking_eval
from implement.eval_methods.stratified_split import StratifiedSplit
from implement.metrics.ranking import RankingMetric, Recall, NDCG


class FixedModel:
    """Model giả trả item theo index tăng dần để tính tay kết quả."""

    name = "FixedModel"

    def __init__(self):
        self.is_fitted = False
        self.calls = []
        self.invalid_ranking = None

    def fit(self, train_set):
        self.calls.append(("fit", train_set))
        self.uid_map = train_set.uid_map.copy()
        self.iid_map = train_set.iid_map.copy()
        self.num_users = train_set.num_users
        self.num_items = train_set.num_items
        self.is_fitted = True
        return self

    def transform(self, test_set):
        self.calls.append(("transform", test_set))
        return self

    def rank(self, user_idx, item_indices, k=-1):
        self.calls.append(("rank", user_idx, list(item_indices), k))
        ranking = sorted(item_indices)
        if self.invalid_ranking is not None:
            ranking = self.invalid_ranking
        return ranking, [0.0] * len(ranking)


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.data = Reader().read(os.path.join(ROOT_DIR, "tests", "data.txt"), fmt="UIR", sep=",")
        # Train chứa đủ ba user và ba item; hai tương tác còn lại dùng làm test.
        self.train = [self.data[1], self.data[2], self.data[4]]
        self.test = [self.data[0], self.data[3]]
        self.method = BaseMethod().build(self.train, self.test)
        self.model = FixedModel()


class TestRankingMetrics(unittest.TestCase):
    def test_report_manual_example(self):
        relevant = {"A", "C", "F"}
        ranking = ["B", "A", "D", "C", "F", "E"]
        self.assertAlmostEqual(Recall(3).compute(relevant, ranking), 1 / 3)
        self.assertAlmostEqual(NDCG(3).compute(relevant, ranking), 0.2960819109658652)

    def test_metric_names_and_base_class(self):
        for metric in (Recall(3), NDCG(3)):
            self.assertIsInstance(metric, RankingMetric)
            self.assertEqual(metric.k, 3)
            self.assertEqual(metric.name, type(metric).__name__ + "@3")
        with self.assertRaises(TypeError):
            RankingMetric(3)

    def test_invalid_k(self):
        for cls in (Recall, NDCG):
            for k in (True, False, 0, -1, 3.0, "3", None):
                with self.subTest(metric=cls.__name__, k=k), self.assertRaises(ValueError):
                    cls(k)

    def test_perfect_missing_and_empty_ranking(self):
        for metric in (Recall(3), NDCG(3)):
            with self.subTest(metric=metric.name):
                self.assertEqual(metric.compute([1, 2], [1, 2, 3]), 1.0)
                self.assertEqual(metric.compute([1, 2], [3, 4]), 0.0)
                self.assertEqual(metric.compute([1, 2], []), 0.0)

    def test_short_ranking_and_repeated_relevant(self):
        self.assertEqual(Recall(3).compute([1, 1, 2], [1]), 0.5)
        self.assertAlmostEqual(NDCG(3).compute([1, 1, 2], [1]), 1 / (1 + 1 / log2(3)))

    def test_cutoff_and_position(self):
        self.assertEqual(Recall(1).compute([1], [2, 1]), 0)
        self.assertEqual(NDCG(1).compute([1], [2, 1]), 0)
        self.assertEqual(Recall(3).compute([1], [2, 1]), Recall(3).compute([1], [1, 2]))
        self.assertGreater(NDCG(3).compute([1], [1, 2]), NDCG(3).compute([1], [2, 1]))

    def test_invalid_metric_inputs(self):
        for metric in (Recall(1), NDCG(1)):
            for relevant, ranking in (([], [1]), ([1], [1, 2, 2])):
                with self.subTest(metric=metric.name, ranking=ranking), self.assertRaises(ValueError):
                    metric.compute(relevant, ranking)


class TestStratifiedSplit(FixtureCase):
    def test_fixture_split_and_inheritance(self):
        split = StratifiedSplit(self.data, seed=7)
        self.assertIsInstance(split, BaseMethod)
        train, test = split.split(self.data)
        self.assertEqual(Counter(train + test), Counter(self.data))
        self.assertFalse(set(train) & set(test))
        self.assertEqual(Counter(row[0] for row in train), {"u1": 1, "u2": 1, "u3": 1})
        self.assertEqual(Counter(row[0] for row in test), {"u1": 1, "u2": 1})
        self.assertIn(self.data[4], train)
        self.assertEqual(split.train_set.uid_map, split.test_set.uid_map)
        self.assertEqual(split.train_set.iid_map, split.test_set.iid_map)

    def test_reproducible_without_mutating_input_or_global_random(self):
        original = self.data.copy()
        state = random.getstate()
        first = StratifiedSplit(self.data, seed=7)
        second = StratifiedSplit(self.data, seed=7)
        self.assertEqual(first.split(self.data), second.split(self.data))
        self.assertEqual(self.data, original)
        self.assertEqual(random.getstate(), state)

    def test_per_user_rounding_and_minimum_train(self):
        rows = [("u", str(i), 4.0) for i in range(5)]
        for ratio, expected in ((0.01, 1), (0.5, 2), (0.99, 4)):
            with self.subTest(ratio=ratio):
                split = StratifiedSplit(self.data, seed=7, test_size=ratio)
                train, test = split.split(rows)
                self.assertEqual(len(test), expected)
                self.assertEqual(len(train), 5 - expected)

    def test_no_test_interactions(self):
        for rows in ([], [("u", "i", 4.0)]):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "No test interactions"):
                StratifiedSplit(rows)

    def test_invalid_parameters(self):
        for size in (True, 0, 1, -0.1, float("nan"), float("inf"), "0.2"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                StratifiedSplit(self.data, test_size=size)
        for seed in (True, 1.0, "42", None):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                StratifiedSplit(self.data, seed=seed)

    def test_fixture_can_lose_all_test_items_after_filtering(self):
        # Với seed 42, i1 chỉ xuất hiện trong test nên build loại toàn bộ test.
        with self.assertRaisesRegex(ValueError, "No known test interactions"):
            StratifiedSplit(self.data, seed=42)


class TestBaseMethod(FixtureCase):
    def test_build_mappings_and_train_statistics(self):
        train, test = self.method.train_set, self.method.test_set
        self.assertEqual(train.uid_map, {"u1": 0, "u2": 1, "u3": 2})
        self.assertEqual(train.iid_map, {"i2": 0, "i1": 1, "i3": 2})
        self.assertEqual(test.uid_map, train.uid_map)
        self.assertEqual(test.iid_map, train.iid_map)
        self.assertEqual((test.num_users, test.num_items), (3, 3))
        self.assertEqual(list(zip(*test.uir_tuple)), [(0, 1, 4.0), (1, 0, 2.0)])
        self.assertEqual((train.min_rating, train.max_rating, train.global_mean), (1.0, 5.0, 3.0))
        self.assertIsNone(self.method.val_set)
        self.assertIs(self.method.build(iter(self.train), iter(self.test)), self.method)

    def test_unknown_users_and_items_are_filtered(self):
        unknown = [("new", "i1", 5), ("u1", "new", 5)]
        self.method.build(self.train, self.test + unknown)
        self.assertEqual(len(self.method.test_set.uir_tuple[0]), 2)
        with self.assertRaisesRegex(ValueError, "No known test interactions"):
            self.method.build(self.train, unknown)

    def test_empty_overlap_and_duplicate_records(self):
        for train, test in (([], self.test), (self.train, []), (self.train, [self.train[0]]), (self.train * 2, self.test), (self.train, self.test * 2)):
            with self.subTest(train=train, test=test), self.assertRaises(ValueError):
                BaseMethod().build(train, test)

    def test_invalid_records(self):
        rows = [("u", "i"), ("u", "i", 4, 123), (["u"], "i", 4), ("u", "i", True), ("u", "i", "4"), ("u", "i", float("nan")), ("u", "i", float("inf"))]
        for row in rows:
            with self.subTest(row=row), self.assertRaises(ValueError):
                BaseMethod().build([row], self.test)

    def test_current_configuration_restrictions(self):
        for kwargs in ({"fmt": "CSV"}, {"fmt": ""}, {"exclude_unknowns": False}, {"rating_threshold": True}, {"rating_threshold": float("nan")}, {"rating_threshold": float("inf")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                BaseMethod(**kwargs)
        # UIRT giờ hợp lệ (BRK-3 đã sửa).
        BaseMethod(fmt="UIRT")
        with self.assertRaises(ValueError):
            self.method.build(self.train, self.test, val_data=[])

    def test_evaluate_flow_threshold_candidates_and_result(self):
        result, validation = self.method.evaluate(self.model, [Recall(1), NDCG(1)])
        self.assertIsNone(validation)
        self.assertEqual(result.model_name, "FixedModel")
        self.assertEqual(result.metric_avg_results, {"Recall@1": 1.0, "NDCG@1": 1.0})
        self.assertEqual(result.metric_user_results, {"Recall@1": {0: 1.0}, "NDCG@1": {0: 1.0}})
        self.assertEqual(self.model.calls, [("fit", self.method.train_set), ("transform", self.method.test_set), ("rank", 0, [1, 2], -1)])
        for key, value in {"test_users": 2, "evaluated_users": 1, "skipped_no_positive_users": 1, "skipped_unknown_users": 0, "unknown_item_interactions": 0}.items():
            self.assertEqual(self.method.diagnostics[key], value)

    def test_no_positive_users(self):
        method = BaseMethod(rating_threshold=6).build(self.train, self.test)
        with self.assertRaisesRegex(ValueError, "No users have known positive"):
            method.evaluate(self.model, [Recall(3)])

    def test_requires_build_and_valid_metrics(self):
        with self.assertRaisesRegex(ValueError, "Build train and test"):
            BaseMethod().evaluate(self.model, [Recall(3)])
        for metrics, error in (([], ValueError), ([Recall(3), Recall(3)], ValueError), ([object()], TypeError)):
            with self.subTest(metrics=metrics), self.assertRaises(error):
                self.method.evaluate(self.model, metrics)
        self.assertEqual(self.model.calls, [])

    def test_invalid_model_rankings(self):
        for ranking in ([1], [1, 1], [1, 99]):
            self.model.invalid_ranking = ranking
            with self.subTest(ranking=ranking), self.assertRaisesRegex(ValueError, "every candidate exactly once"):
                self.method.evaluate(self.model, [Recall(1)])


class TestRankingEval(FixtureCase):
    def test_return_order_and_no_fit_or_transform(self):
        self.model.fit(self.method.train_set)
        self.model.calls.clear()
        averages, users = ranking_eval(self.model, [Recall(1), NDCG(3)], self.method.train_set, self.method.test_set)
        self.assertEqual(averages, [1.0, 1.0])
        self.assertEqual(users, [{0: 1.0}, {0: 1.0}])
        self.assertEqual([call[0] for call in self.model.calls], ["rank"])

    def test_macro_average_and_metric_order(self):
        # User a có 1/1 hit, user b có 1/2 hit: macro Recall = 0.75, không phải 2/3.
        train = [("a", "x", 5), ("b", "x", 5), ("c", "y", 5), ("c", "z", 5)]
        test = [("a", "y", 5), ("b", "y", 5), ("b", "z", 5)]
        method = BaseMethod().build(train, test)
        self.model.fit(method.train_set)
        averages, users = ranking_eval(self.model, [NDCG(1), Recall(1)], method.train_set, method.test_set)
        self.assertEqual(averages, [1.0, 0.75])
        self.assertEqual(users, [{0: 1.0, 1: 1.0}, {0: 1.0, 1: 0.5}])

    def test_empty_metrics(self):
        self.assertEqual(ranking_eval(self.model, [], None, None), ([], []))
        self.assertEqual(self.model.calls, [])

    def test_requires_fitted_model(self):
        with self.assertRaisesRegex(ValueError, "Model must be fitted"):
            ranking_eval(self.model, [Recall(3)], self.method.train_set, self.method.test_set)

    def test_rejects_mismatched_model(self):
        for attribute, value in (("uid_map", {}), ("iid_map", {}), ("num_users", 99), ("num_items", 99)):
            self.model.fit(self.method.train_set)
            setattr(self.model, attribute, value)
            with self.subTest(attribute=attribute), self.assertRaises(ValueError):
                ranking_eval(self.model, [Recall(3)], self.method.train_set, self.method.test_set)

    def test_rejects_validation_set(self):
        with self.assertRaises(ValueError):
            ranking_eval(self.model, [], None, None, val_set=self.method.test_set)


if __name__ == "__main__":
    unittest.main()
