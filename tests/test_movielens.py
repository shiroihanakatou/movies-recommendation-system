import os
import sys
import unittest
import tempfile
# Thiết lập đường dẫn chuẩn
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
from implement.datasets import movielens



class TestMovielens(unittest.TestCase):

    def setUp(self):
        self.ratings_path = os.path.join(ROOT_DIR, "data", "ratings.csv")
        self.movies_path = os.path.join(ROOT_DIR, "data", "movies.csv")

    def test_load_feedback(self):
        if os.path.exists(self.ratings_path):
            feedback = movielens.load_feedback(self.ratings_path)
            self.assertEqual(len(feedback), 100836)
            self.assertEqual(feedback[0],("1","1",4.0))

    def test_load_movies(self):
        if os.path.exists(self.movies_path):
            movies = movielens.load_movies(self.movies_path)
            self.assertEqual(len(movies), 9742)
            self.assertIn("1", movies)
            self.assertEqual(movies['1']['title'],"Toy Story (1995)")
            self.assertIn("Animation", movies["1"]["genres"])

    def test_load_movies_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            movielens.load_movies("HAT.csv")

    def test_load_feedback_uirt_fast(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("userId,movieId,rating,timestamp\n")
            f.write("1,1,4.0,964982703\n")
            f.write("1,3,4.0,964981247\n")
            tmp_path = f.name
        try:
            feedback = movielens.load_feedback(tmp_path, fmt="UIRT")
            self.assertEqual(len(feedback), 2)
            self.assertEqual(feedback[0], ("1", "1", 4.0, 964982703))
        finally:
            os.remove(tmp_path)

    @unittest.skipUnless(os.environ.get("RUN_SLOW"), "slow")
    def test_load_feedback_uirt_slow(self):
        feedback = movielens.load_feedback(self.ratings_path, fmt="UIRT")
        self.assertEqual(len(feedback), 100836)
        self.assertEqual(feedback[0], ("1", "1", 4.0, 964982703))

if __name__ == "__main__":
    unittest.main()