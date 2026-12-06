#====================================================
# Unit Tests for Evaluation
#    - Invalid configurations and input validation
#    - Per-user stratified and temporal split
#    - Dataset mappings, timestamps and unknown filtering
#    - Recall@K and NDCG@K correctness
#    - Evaluation pipeline, diagnostics and candidate filtering
#    - Per-user results, macro averaging and split registry
#====================================================
import os
import random
import sys
import unittest
from collections import Counter
from math import log2

import numpy as np

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.data.reader import Reader
from implement.eval_methods import SPLIT_REGISTRY
from implement.eval_methods.base_method import BaseMethod, ranking_eval
from implement.eval_methods.stratified_split import StratifiedSplit
from implement.eval_methods.temporal_split import TemporalSplit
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
        self.data_uirt = Reader().read(os.path.join(ROOT_DIR, "tests", "data_uirt.txt"), fmt="UIRT", sep=",")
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
        self.assertEqual(split.split_name, "stratified")
        train, test = split.split(self.data)
        self.assertEqual(Counter(train + test), Counter(self.data))
        self.assertFalse(set(train) & set(test))
        self.assertEqual(Counter(row[0] for row in train), {"u1": 1, "u2": 1, "u3": 1})
        self.assertEqual(Counter(row[0] for row in test), {"u1": 1, "u2": 1})
        self.assertIn(self.data[4], train)
        self.assertEqual(split.train_set.uid_map, split.test_set.uid_map)
        self.assertEqual(split.train_set.iid_map, split.test_set.iid_map)

    def test_uirt_support_and_timestamps(self):
        split = StratifiedSplit(self.data_uirt, seed=7, fmt="UIRT")
        train, test = split.split(self.data_uirt)
        self.assertTrue(all(len(row) == 4 for row in train + test))
        self.assertTrue(split.train_set.has_timestamps)
        self.assertTrue(split.test_set.has_timestamps)
        self.assertEqual(split.train_set.timestamps.dtype, np.int64)
        self.assertEqual(split.test_set.timestamps.dtype, np.int64)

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


class TestTemporalSplit(FixtureCase):
    def test_fixture_uirt_split_and_diagnostics(self):
        split = TemporalSplit(self.data_uirt, test_size=0.2, seed=42)
        self.assertIsInstance(split, BaseMethod)
        self.assertEqual(split.split_name, "temporal")

        train, test = split.split(self.data_uirt)
        self.assertEqual(len(train) + len(test), len(self.data_uirt))
        self.assertFalse(set(train) & set(test))
        self.assertEqual(Counter(row[0] for row in train), {"u1": 4, "u2": 1, "u3": 1})
        self.assertEqual(test, [("u1", "i5", 4.5, 500), ("u2", "i2", 2.0, 20)])

        # Kiểm tra thứ tự tương đối của dữ liệu gốc được bảo toàn trong train.
        expected_train = [row for row in self.data_uirt if row not in test]
        self.assertEqual(train, expected_train)

        # Kiểm tra build() lọc unknown item (i5) và ghi nhận diagnostics.
        expected_diag = {
            "split_name": "temporal",
            "n_interactions": 8,
            "n_train": 6,
            "n_test_raw": 2,
            "n_test_kept": 1,
            "n_unknown_dropped": 1,
        }
        for key, value in expected_diag.items():
            self.assertEqual(split.diagnostics[key], value)
        self.assertEqual(
            split.diagnostics["n_test_raw"],
            split.diagnostics["n_test_kept"] + split.diagnostics["n_unknown_dropped"],
        )

    def test_temporal_ordering_and_timestamp_tie_break(self):
        # u1 có 3 tương tác trùng timestamp=100; phần tử xuất hiện trước phải nằm ở train.
        rows = [
            ("u1", "i1", 4.0, 100),
            ("u1", "i2", 5.0, 100),
            ("u1", "i3", 4.0, 100),
            ("u2", "i1", 5.0, 300),
            ("u2", "i2", 4.0, 100),
            ("u2", "i3", 4.5, 200),
        ]
        split = TemporalSplit(rows, test_size=0.4, seed=1)
        train, test = split.split(rows)

        self.assertEqual(test, [("u1", "i3", 4.0, 100), ("u2", "i1", 5.0, 300)])
        self.assertEqual(train, [("u1", "i1", 4.0, 100), ("u1", "i2", 5.0, 100), ("u2", "i2", 4.0, 100), ("u2", "i3", 4.5, 200)])

        # Bất biến: với mọi user, max(ts_train) <= min(ts_test).
        for uid in ("u1", "u2"):
            max_train_ts = max(r[3] for r in train if r[0] == uid)
            min_test_ts = min(r[3] for r in test if r[0] == uid)
            self.assertLessEqual(max_train_ts, min_test_ts)

    def test_deterministic_across_seeds_and_no_input_mutation(self):
        original = self.data_uirt.copy()
        first = TemporalSplit(self.data_uirt, seed=1)
        second = TemporalSplit(self.data_uirt, seed=3005)
        self.assertEqual(first.split(self.data_uirt), second.split(self.data_uirt))
        self.assertEqual(self.data_uirt, original)

    def test_end_to_end_evaluate_with_temporal_split(self):
        rows = [
            ("u1", "i1", 4.0, 10),
            ("u1", "i2", 3.0, 20),
            ("u1", "i3", 5.0, 30),
            ("u2", "i1", 2.0, 10),
            ("u2", "i3", 4.0, 20),
            ("u2", "i2", 4.5, 30),
        ]
        split = TemporalSplit(rows, test_size=0.34, seed=42)
        result, validation = split.evaluate(self.model, [Recall(2), NDCG(2)])
        self.assertIsNone(validation)
        self.assertEqual(result.metric_avg_results, {"Recall@2": 1.0, "NDCG@2": 1.0})
        self.assertEqual(split.diagnostics["split_name"], "temporal")
        self.assertEqual(split.diagnostics["evaluated_users"], 2)

    def test_invalid_inputs_and_parameters(self):
        # Dữ liệu UIR 3 trường hoặc fmt != "UIRT" phải bị từ chối.
        with self.assertRaises(ValueError):
            TemporalSplit(self.data)
        with self.assertRaises(ValueError):
            TemporalSplit(self.data_uirt, fmt="UIR")

        # Mọi user chỉ có 1 tương tác -> không tạo được test.
        with self.assertRaisesRegex(ValueError, "No test interactions"):
            TemporalSplit([("u1", "i1", 4.0, 10), ("u2", "i2", 5.0, 20)])

        for size in (True, 0, 1, -0.1, float("nan"), float("inf"), "0.2"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                TemporalSplit(self.data_uirt, test_size=size)
        for seed in (True, 1.0, "42", None):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                TemporalSplit(self.data_uirt, seed=seed)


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

    def test_build_uirt_timestamps_and_format_mismatch(self):
        train_uirt = [
            ("u1", "i2", 3.0, 100),
            ("u2", "i1", 5.0, 200),
            ("u3", "i3", 1.0, 300),
        ]
        test_uirt = [
            ("u1", "i1", 4.0, 400),
            ("u1", "i_unknown", 5.0, 500),
            ("u2", "i2", 2.0, 600),
        ]
        method = BaseMethod(fmt="UIRT").build(train_uirt, test_uirt)
        self.assertEqual(method.train_set.timestamps.dtype, np.int64)
        self.assertEqual(method.test_set.timestamps.dtype, np.int64)
        self.assertEqual(method.train_set.timestamps.tolist(), [100, 200, 300])
        self.assertEqual(method.test_set.timestamps.tolist(), [400, 600])

        # Sai lệch giữa fmt và số trường của dữ liệu.
        with self.assertRaises(ValueError):
            BaseMethod(fmt="UIRT").build(self.train, self.test)
        with self.assertRaises(ValueError):
            BaseMethod(fmt="UIR").build(train_uirt, test_uirt)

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

        # Kiểm tra timestamp không hợp lệ khi fmt="UIRT".
        bad_uirt = [("u", "i", 4.0, True), ("u", "i", 4.0, 12.5), ("u", "i", 4.0, "100")]
        for row in bad_uirt:
            with self.subTest(row=row), self.assertRaises(ValueError):
                BaseMethod(fmt="UIRT").build([row], [("u2", "i2", 4.0, 100)])

    def test_current_configuration_restrictions(self):
        for kwargs in ({"fmt": "CSV"}, {"fmt": ""}, {"exclude_unknowns": False}, {"rating_threshold": True}, {"rating_threshold": float("nan")}, {"rating_threshold": float("inf")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                BaseMethod(**kwargs)
        BaseMethod(fmt="UIRT")
        with self.assertRaises(ValueError):
            self.method.build(self.train, self.test, val_data=[])

    def test_evaluate_flow_threshold_candidates_and_diagnostics_preserved(self):
        result, validation = self.method.evaluate(self.model, [Recall(1), NDCG(1)])
        self.assertIsNone(validation)
        self.assertEqual(result.model_name, "FixedModel")
        self.assertEqual(result.metric_avg_results, {"Recall@1": 1.0, "NDCG@1": 1.0})
        self.assertEqual(result.metric_user_results, {"Recall@1": {0: 1.0}, "NDCG@1": {0: 1.0}})
        self.assertEqual(self.model.calls, [("fit", self.method.train_set), ("transform", self.method.test_set), ("rank", 0, [1, 2], -1)])

        # Cả 6 khóa diagnostics từ build() lẫn 5 khóa từ _evaluate() đều phải được giữ nguyên.
        expected_diag = {
            "split_name": "unknown",
            "n_interactions": 5,
            "n_train": 3,
            "n_test_raw": 2,
            "n_test_kept": 2,
            "n_unknown_dropped": 0,
            "test_users": 2,
            "evaluated_users": 1,
            "skipped_no_positive_users": 1,
            "skipped_unknown_users": 0,
            "unknown_item_interactions": 0,
        }
        for key, value in expected_diag.items():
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

    def test_return_diagnostics_flag(self):
        self.model.fit(self.method.train_set)
        averages, users, diagnostics = ranking_eval(
            self.model,
            [Recall(1), NDCG(3)],
            self.method.train_set,
            self.method.test_set,
            return_diagnostics=True,
        )
        self.assertEqual(averages, [1.0, 1.0])
        self.assertEqual(users, [{0: 1.0}, {0: 1.0}])
        self.assertEqual(diagnostics["evaluated_users"], 1)
        self.assertEqual(diagnostics["skipped_no_positive_users"], 1)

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
        self.assertEqual(ranking_eval(self.model, [], None, None, return_diagnostics=True), ([], [], {}))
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


class TestSplitRegistry(unittest.TestCase):
    def test_registry_contains_both_splits(self):
        self.assertEqual(set(SPLIT_REGISTRY.keys()), {"stratified", "temporal"})
        self.assertIs(SPLIT_REGISTRY["stratified"], StratifiedSplit)
        self.assertIs(SPLIT_REGISTRY["temporal"], TemporalSplit)


if __name__ == "__main__":
    unittest.main()