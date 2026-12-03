"""Kiểm thử trình điều phối benchmark compare.py."""

import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


class TestCompareCLI(unittest.TestCase):
    """Kiểm thử giao diện dòng lệnh của compare.py."""

    def test_parse_args_default_values(self):
        from compare import parse_args

        args = parse_args([])
        self.assertEqual(args.split, "stratified")
        self.assertEqual(args.models, ["mf", "cornac_mf"])
        self.assertEqual(args.factors, [10, 20, 50])
        self.assertEqual(args.seeds, [1, 42, 3005])
        self.assertEqual(args.out, "results/")


if __name__ == "__main__":
    unittest.main()