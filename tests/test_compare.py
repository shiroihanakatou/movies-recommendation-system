"""Kiểm thử kịch bản benchmark compare.py theo đặc tả docs/compare_SPEC.md (D2.3)."""

import csv
import glob
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import compare


EXPECTED_CSV_COLUMNS = [
    "split",
    "model",
    "factors",
    "seed",
    "recall@10",
    "ndcg@10",
    "train_s",
    "rank_s",
    "evaluated_users",
    "skipped_no_positive_users",
    "n_test_raw",
    "n_test_kept",
    "n_unknown_dropped",
]


class TestCompareCLIAndBenchmark(unittest.TestCase):
    """Kiểm thử parse_args, chạy lưới benchmark, xuất CSV và kiểm tra mapping Cornac."""

    def setUp(self):
        """Khởi tạo dữ liệu UIRT/UIR tổng hợp thỏa điều kiện evaluate cho cả 2 split."""
        self.uirt_data = [
            ("u1", "i1", 4.0, 100),
            ("u1", "i2", 4.5, 200),
            ("u1", "i3", 5.0, 300),
            ("u1", "i4", 4.0, 400),
            ("u1", "i5", 4.5, 500),
            ("u2", "i2", 4.0, 110),
            ("u2", "i3", 4.5, 210),
            ("u2", "i4", 5.0, 310),
            ("u2", "i5", 4.0, 410),
            ("u2", "i1", 4.5, 510),
            ("u3", "i3", 4.0, 120),
            ("u3", "i4", 4.5, 220),
            ("u3", "i5", 4.0, 320),
            ("u3", "i1", 4.5, 420),
            ("u3", "i2", 5.0, 520),
            ("u4", "i4", 5.0, 130),
            ("u4", "i5", 4.0, 230),
            ("u4", "i1", 4.5, 330),
            ("u4", "i2", 4.0, 430),
            ("u4", "i3", 4.5, 530),
        ]
        self.uir_data = [(u, i, r) for u, i, r, _ in self.uirt_data]

    def test_parse_args_defaults(self):
        """Kiểm tra giá trị mặc định của parse_args([]) khớp giao thức v1/spec."""
        args = compare.parse_args([])
        self.assertEqual(args.split, "stratified")
        self.assertEqual(args.models, ["mf", "cornac_mf"])
        self.assertEqual(args.factors, [10, 20, 50])
        self.assertEqual(args.seeds, [1, 42, 3005])
        self.assertEqual(args.out, "results/")

    def test_parse_args_custom_values(self):
        """Kiểm tra parse_args đọc đúng các cờ cấu hình tùy chọn."""
        args = compare.parse_args(
            [
                "--split",
                "temporal",
                "--models",
                "mf,popularity",
                "--factors",
                "5,10",
                "--seeds",
                "42",
                "--out",
                "custom_results",
            ]
        )
        self.assertEqual(args.split, "temporal")
        self.assertEqual(args.models, ["mf", "popularity"])
        self.assertEqual(args.factors, [5, 10])
        self.assertEqual(args.seeds, [42])
        self.assertEqual(args.out, "custom_results")

    def test_parse_args_invalid_inputs(self):
        """Kiểm tra --split sai ném SystemExit và --models sai ném ValueError."""
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                compare.parse_args(["--split", "invalid"])
            with self.assertRaises(SystemExit):
                compare.parse_args(["--factors", "abc"])
            with self.assertRaises(SystemExit):
                compare.parse_args(["--seeds", "xyz"])

        with self.assertRaises(ValueError) as ctx:
            compare.parse_args(["--models", "unknown_model"])
        msg = str(ctx.exception).lower()
        self.assertIn("mf", msg)
        self.assertIn("cornac_mf", msg)

    def test_main_temporal_small_end_to_end_and_csv_schema(self):
        """Chạy main() cấu hình nhỏ trên temporal, kiểm tra stdout và cấu trúc CSV 13 cột."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            buf = io.StringIO()
            with (
                patch(
                    "compare.movielens.load_feedback",
                    return_value=self.uirt_data,
                ) as mock_load,
                redirect_stdout(buf),
            ):
                compare.main(
                    [
                        "--split",
                        "temporal",
                        "--models",
                        "mf,popularity",
                        "--factors",
                        "5",
                        "--seeds",
                        "42",
                        "--out",
                        tmp_dir,
                    ]
                )

            mock_load.assert_called_once_with(fmt="UIRT")
            output = buf.getvalue()
            self.assertIn("DETAILS", output)
            self.assertIn("SUMMARY", output)
            self.assertIn("+/- 0.0000", output)

            csv_files = glob.glob(os.path.join(tmp_dir, "temporal_*.csv"))
            self.assertEqual(len(csv_files), 1)

            if hasattr(compare, "CSV_COLUMNS"):
                self.assertEqual(list(compare.CSV_COLUMNS), EXPECTED_CSV_COLUMNS)

            with open(csv_files[0], "r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames, EXPECTED_CSV_COLUMNS)
                rows = list(reader)

            self.assertEqual(len(rows), 2)
            by_model = {row["model"]: row for row in rows}
            self.assertEqual(set(by_model.keys()), {"mf", "popularity"})
            self.assertEqual(by_model["mf"]["factors"], "5")
            self.assertEqual(by_model["popularity"]["factors"], "")

            for row in rows:
                self.assertEqual(row["split"], "temporal")
                self.assertEqual(row["seed"], "42")
                n_raw = int(row["n_test_raw"])
                n_kept = int(row["n_test_kept"])
                n_dropped = int(row["n_unknown_dropped"])
                self.assertEqual(n_raw, n_kept + n_dropped)
                self.assertEqual(int(row["evaluated_users"]), 4)
                self.assertEqual(int(row["skipped_no_positive_users"]), 0)
                self.assertGreaterEqual(float(row["recall@10"]), 0.0)
                self.assertGreaterEqual(float(row["ndcg@10"]), 0.0)
                self.assertGreaterEqual(float(row["train_s"]), 0.0)
                self.assertGreaterEqual(float(row["rank_s"]), 0.0)

    def test_main_stratified_multiple_seeds_uses_uir_and_writes_csv(self):
        """Chạy stratified với nhiều seed đọc fmt='UIR' và xuất đủ 4 dòng CSV."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            buf = io.StringIO()
            with (
                patch(
                    "compare.movielens.load_feedback",
                    return_value=self.uir_data,
                ) as mock_load,
                redirect_stdout(buf),
            ):
                compare.main(
                    [
                        "--split",
                        "stratified",
                        "--models",
                        "mf,popularity",
                        "--factors",
                        "5",
                        "--seeds",
                        "1,42",
                        "--out",
                        tmp_dir,
                    ]
                )

            mock_load.assert_called_once_with(fmt="UIR")
            csv_files = glob.glob(os.path.join(tmp_dir, "stratified_*.csv"))
            self.assertEqual(len(csv_files), 1)

            with open(csv_files[0], "r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames, EXPECTED_CSV_COLUMNS)
                rows = list(reader)

            self.assertEqual(len(rows), 4)
            for row in rows:
                self.assertEqual(row["split"], "stratified")
                expected_factors = "5" if row["model"] == "mf" else ""
                self.assertEqual(row["factors"], expected_factors)
                self.assertEqual(
                    int(row["n_test_raw"]),
                    int(row["n_test_kept"]) + int(row["n_unknown_dropped"]),
                )

    def test_cornac_verify_mapping_with_mock_datasets(self):
        """Kiểm tra CornacModel._verify_mapping với dữ liệu giả hợp lệ và bị lệch."""
        train_set = SimpleNamespace(
            num_users=2,
            num_items=2,
            uid_map={"u1": 0, "u2": 1},
            iid_map={"i1": 0, "i2": 1},
        )
        valid_cornac = SimpleNamespace(
            num_users=2,
            num_items=2,
            uid_map={0: 0, 1: 1},
            iid_map={0: 0, 1: 1},
        )
        compare.CornacModel._verify_mapping(valid_cornac, train_set)

        bad_cases = [
            SimpleNamespace(
                num_users=2,
                num_items=2,
                uid_map={0: 1, 1: 0},
                iid_map={0: 0, 1: 1},
            ),
            SimpleNamespace(
                num_users=2,
                num_items=2,
                uid_map={0: 0, 1: 1},
                iid_map={0: 1, 1: 0},
            ),
            SimpleNamespace(
                num_users=1,
                num_items=2,
                uid_map={0: 0},
                iid_map={0: 0, 1: 1},
            ),
            SimpleNamespace(
                num_users=2,
                num_items=1,
                uid_map={0: 0, 1: 1},
                iid_map={0: 0},
            ),
        ]
        for bad_cornac in bad_cases:
            with self.subTest(bad_cornac=bad_cornac):
                with self.assertRaises(RuntimeError) as ctx:
                    compare.CornacModel._verify_mapping(bad_cornac, train_set)
                self.assertIn("không khớp", str(ctx.exception))

    def test_itemknn_runs_once_per_seed_without_factors(self):
        """Kiểm tra itemknn chạy đúng 1 lần mỗi seed dù truyền nhiều giá trị --factors."""
        records = compare.run_benchmark(
            data=self.uirt_data,
            split_name="temporal",
            models=["itemknn"],
            factors=[5, 10, 20],
            seeds=[1, 42],
        )
        self.assertEqual(len(records), 2)
        for row in records:
            self.assertEqual(row["model"], "itemknn")
            self.assertIsNone(row["factors"])


if __name__ == "__main__":
    unittest.main()
