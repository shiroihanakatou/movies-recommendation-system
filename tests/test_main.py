"""Kiểm thử giao diện dòng lệnh (CLI) cho main.py."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import main as main_module
from implement.eval_methods import TemporalSplit
from implement.models.popularity import PopularityRecommender
from implement.models.itemknn import ItemKNN


class TestMainCLI(unittest.TestCase):
    """Kiểm thử điều phối tham số dòng lệnh tại điểm khởi chạy main.py."""

    def test_default_cli_matches_v1_behavior(self):
        fake_data = [("u1", "i1", 4.0)]
        fake_movies = {"i1": {"title": "Movie 1", "genres": "Drama"}}
        mock_model = MagicMock(name="mf_instance")
        mock_split = MagicMock(name="stratified_instance")
        mock_app_instance = MagicMock(name="app_instance")

        with (
            patch.object(
                main_module.movielens, "load_feedback", return_value=fake_data
            ) as mock_load_fb,
            patch.object(
                main_module.movielens, "load_movies", return_value=fake_movies
            ) as mock_load_mv,
            patch.object(
                main_module, "_create_model", return_value=mock_model
            ) as mock_create_model,
            patch.object(
                main_module, "_create_split", return_value=mock_split
            ) as mock_create_split,
            patch.object(
                main_module, "App", return_value=mock_app_instance
            ) as mock_app_cls,
        ):
            main_module.main([])

        mock_load_fb.assert_called_once_with(fmt="UIR")
        mock_load_mv.assert_called_once_with()
        mock_create_model.assert_called_once_with(
            model_name="mf", factors=10, seed=3005
        )
        mock_create_split.assert_called_once_with(
            split_name="stratified",
            data=fake_data,
            seed=3005,
            test_size=0.2,
            fmt="UIR",
        )
        mock_app_cls.assert_called_once()
        mock_app_instance.run.assert_called_once_with()

    def test_temporal_split_and_popularity_model_cli(self):
        fake_data = [
            ("u1", "i1", 4.0, 1000),
            ("u1", "i2", 5.0, 2000),
            ("u2", "i2", 4.0, 1500),
            ("u2", "i1", 3.0, 2500),
        ]
        fake_movies = {
            "i1": {"title": "Movie 1", "genres": "Drama"},
            "i2": {"title": "Movie 2", "genres": "Action"},
        }
        mock_model = MagicMock(name="popularity_instance")
        mock_split = MagicMock(name="temporal_instance")
        mock_app_instance = MagicMock(name="app_instance")

        with (
            patch.object(
                main_module.movielens, "load_feedback", return_value=fake_data
            ) as mock_load_fb,
            patch.object(
                main_module.movielens, "load_movies", return_value=fake_movies
            ),
            patch.object(
                main_module, "_create_model", return_value=mock_model
            ) as mock_create_model,
            patch.object(
                main_module, "_create_split", return_value=mock_split
            ) as mock_create_split,
            patch.object(main_module, "App", return_value=mock_app_instance),
        ):
            main_module.main(
                [
                    "--split",
                    "temporal",
                    "--model",
                    "popularity",
                    "--seed",
                    "42",
                    "--test-size",
                    "0.25",
                ]
            )

        mock_load_fb.assert_called_once_with(fmt="UIRT")
        mock_create_model.assert_called_once_with(
            model_name="popularity", factors=10, seed=42
        )
        mock_create_split.assert_called_once_with(
            split_name="temporal",
            data=fake_data,
            seed=42,
            test_size=0.25,
            fmt="UIRT",
        )
        mock_app_instance.run.assert_called_once_with()

    def test_create_split_and_model_real_instances(self):
        sample_uirt = [
            ("u1", "i1", 4.0, 1000),
            ("u1", "i2", 5.0, 2000),
            ("u2", "i2", 4.0, 1500),
            ("u2", "i1", 3.0, 2500),
        ]
        split_obj = main_module._create_split(
            split_name="temporal",
            data=sample_uirt,
            seed=42,
            test_size=0.5,
            fmt="UIRT",
        )
        model_obj = main_module._create_model(
            model_name="popularity",
            factors=10,
            seed=42,
        )
        knn_obj = main_module._create_model(
            model_name="itemknn",
            factors=10,
            seed=42,
        )

        self.assertIsInstance(split_obj, TemporalSplit)
        self.assertIsInstance(model_obj, PopularityRecommender)
        self.assertEqual(split_obj.train_set.num_ratings, 2)
        self.assertEqual(split_obj.test_set.num_ratings, 2)
        self.assertIsInstance(knn_obj, ItemKNN)

    def test_invalid_arguments_exit_cleanly(self):
        with self.assertRaises(SystemExit):
            main_module.main(["--split", "invalid_split"])
        with self.assertRaises(SystemExit):
            main_module.main(["--factors", "0"])
        with self.assertRaises(SystemExit):
            main_module.main(["--test-size", "1.5"])


if __name__ == "__main__":
    unittest.main()