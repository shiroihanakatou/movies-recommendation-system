import importlib
import os
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


class TestPackageImports(unittest.TestCase):
    """Kiểm thử smoke test việc import các gói và phát hiện lỗi vòng import bị nuốt."""

    def test_top_level_package_exposes_experiment(self):
        """Đảm bảo implement.Experiment không bị mất do try/except nuốt ImportError."""
        import implement

        self.assertTrue(
            hasattr(implement, "Experiment"),
            "implement.Experiment bị thiếu — kiểm tra circular import trong implement/__init__.py",
        )
        self.assertIsNotNone(implement.Experiment)

    def test_core_subpackages_importable(self):
        """Đảm bảo toàn bộ các tầng nghiệp vụ import được độc lập không lỗi."""
        subpackages = [
            "implement.data",
            "implement.datasets",
            "implement.eval_methods",
            "implement.experiment",
            "implement.metrics",
            "implement.models",
            "implement.serving",
            "implement.utils",
        ]
        for pkg_name in subpackages:
            with self.subTest(package=pkg_name):
                module = importlib.import_module(pkg_name)
                self.assertIsNotNone(module)

    def test_registries_exposed_when_available(self):
        """Kiểm tra MODEL_REGISTRY và SPLIT_REGISTRY ngay khi được merge ở Phase 2."""
        import implement.eval_methods as eval_mod
        import implement.models as model_mod

        if hasattr(model_mod, "MODEL_REGISTRY"):
            self.assertIn("mf", model_mod.MODEL_REGISTRY)
            self.assertTrue(hasattr(model_mod, "build_model"))

        if hasattr(eval_mod, "SPLIT_REGISTRY"):
            self.assertIn("stratified", eval_mod.SPLIT_REGISTRY)