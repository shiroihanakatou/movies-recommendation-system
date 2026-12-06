"""Kiểm thử smoke test việc import các gói và khóa hợp đồng Registry (S1.5)."""

import importlib
import os
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


class TestPackageImports(unittest.TestCase):
    """Kiểm thử import độc lập các gói, registry và phát hiện vòng import bị nuốt."""

    def test_top_level_package_exposes_experiment(self):
        """Đảm bảo implement.Experiment không bị mất do try/except nuốt ImportError."""
        import implement

        self.assertTrue(
            hasattr(implement, "Experiment"),
            "implement.Experiment bị thiếu — kiểm tra circular import trong implement/__init__.py",
        )
        self.assertIsNotNone(implement.Experiment)

    def test_core_subpackages_importable(self):
        """Đảm bảo toàn bộ các tầng nghiệp vụ và gói mô hình import được độc lập."""
        subpackages = [
            "implement.data",
            "implement.datasets",
            "implement.eval_methods",
            "implement.experiment",
            "implement.metrics",
            "implement.models",
            "implement.models.mf",
            "implement.models.popularity",
            "implement.models.itemknn",
            "implement.serving",
            "implement.utils",
        ]
        for pkg_name in subpackages:
            with self.subTest(package=pkg_name):
                module = importlib.import_module(pkg_name)
                self.assertIsNotNone(module)

    def test_split_registry_contract(self):
        """Khóa đầy đủ SPLIT_REGISTRY và __all__ của gói eval_methods."""
        import implement.eval_methods as eval_mod
        from implement.eval_methods import StratifiedSplit, TemporalSplit

        self.assertTrue(hasattr(eval_mod, "SPLIT_REGISTRY"))
        registry = eval_mod.SPLIT_REGISTRY
        self.assertIs(registry.get("stratified"), StratifiedSplit)
        self.assertIs(registry.get("temporal"), TemporalSplit)

        if hasattr(eval_mod, "__all__"):
            for symbol in ("TemporalSplit", "SPLIT_REGISTRY"):
                self.assertIn(symbol, eval_mod.__all__)

    def test_model_registry_and_factory_contract(self):
        """Khóa MODEL_REGISTRY, __all__ và hành vi khởi tạo / báo lỗi của build_model."""
        import implement.models as model_mod
        from implement.models import MF, build_model
        from implement.models.itemknn import ItemKNN
        from implement.models.popularity import PopularityRecommender

        self.assertTrue(hasattr(model_mod, "MODEL_REGISTRY"))
        self.assertTrue(callable(build_model))

        registry = model_mod.MODEL_REGISTRY
        self.assertIs(registry.get("mf"), MF)
        self.assertIs(registry.get("popularity"), PopularityRecommender)
        self.assertIs(registry.get("itemknn"), ItemKNN)

        if hasattr(model_mod, "__all__"):
            for symbol in (
                "PopularityRecommender",
                "ItemKNN",
                "MODEL_REGISTRY",
                "build_model",
            ):
                self.assertIn(symbol, model_mod.__all__)

        self.assertIsInstance(build_model("mf", k=5, seed=42), MF)
        self.assertIsInstance(build_model("popularity"), PopularityRecommender)
        self.assertIsInstance(build_model("itemknn", k=10), ItemKNN)

        with self.assertRaises(ValueError) as ctx:
            build_model("ten_model_khong_ton_tai")
        err_msg = str(ctx.exception).lower()
        for valid_name in ("mf", "popularity", "itemknn"):
            self.assertIn(valid_name, err_msg)


if __name__ == "__main__":
    unittest.main()