import os
import sys
import unittest
import tempfile

# Đường dẫn thư mục tests và thư mục gốc của dự án
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, ".."))

# Thêm ROOT_DIR vào sys.path để luôn import được dù đứng ở bất kỳ đâu
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.data.reader import Reader
from implement.data.exceptions import DataFormatError, EmptyDataError


class TestReader(unittest.TestCase):
    def setUp(self):
        # Dùng os.path.join với TEST_DIR và ROOT_DIR để đường dẫn luôn đúng 100%
        self.data_uirt_file = os.path.join(TEST_DIR, "data_uirt.txt")
        
        self.data_file = os.path.join(TEST_DIR, "data.txt")
        self.real_data_file = os.path.join(ROOT_DIR, "data", "ratings.csv")
        self.reader = Reader()

    def test_read_data_file(self):
        data = self.reader.read(self.data_file, fmt="UIR", sep=',')
        self.assertEqual(len(data), 5)
        self.assertEqual(data[0], ("u1", "i1", 4.0))

    def test_bin_threshold(self):
        """Chọn 3.5 làm mức phân loại nhị phân"""
        reader = Reader(bin_threshold=3.5)
        data = reader.read(self.data_file, fmt="UIR", sep=',')
        self.assertEqual(data[0], ("u1", "i1", 1.0))
        self.assertEqual(data[1], ("u1", "i2", 0.0))
        self.assertEqual(data[2], ("u2", "i1", 1.0))

    def test_min_frequency_filter(self):
        """Chọn min_user_freq = 1 và min_item_freq = 2"""
        reader = Reader(min_item_freq=2)
        data = reader.read(self.data_file, fmt="UIR", sep=',')
        self.assertEqual(len(data), 4)
        self.assertNotIn(("u3", "i3", 1.0), data)

    def test_validate_format_exception(self):
        with self.assertRaises(ValueError):
            self.reader.read(self.data_file, fmt="PhatVuongDepTrai")

    def test_file_not_found_exception(self):
        with self.assertRaises(FileNotFoundError):
            self.reader.read("kkkk.abc")

    def test_read_real_movielens_data(self):
        if os.path.exists(self.real_data_file):
            feedback = self.reader.read(self.real_data_file, fmt="UIR", sep=',', skip_line=1)
            self.assertEqual(len(feedback), 100836)
            self.assertEqual(feedback[0], ('1', '1', 4.0))
    def test_uirt_bin_threshold_preserves_timestamp(self):
        reader = Reader(bin_threshold=3.5)
        filtered = reader._filter([("u1", "i1", 4.0, 300)])
        self.assertEqual(filtered, [("u1", "i1", 1.0, 300)])


    def test_read_uirt_file(self):
        """Đọc đúng 4 trường UIRT, timestamp là int"""
        data = self.reader.read(self.data_uirt_file, fmt="UIRT", sep=',')
        self.assertEqual(len(data), 8)
        self.assertEqual(data[0], ("u1", "i1", 4.0, 300))
        self.assertIsInstance(data[0][3], int)

    def test_uirt_min_item_freq_preserves_timestamp(self):
        """UIRT + min_item_freq=2 lọc đúng và giữ timestamp"""
        reader = Reader(min_item_freq=2)
        data = reader.read(self.data_uirt_file, fmt="UIRT", sep=',')
        self.assertEqual(len(data), 6)
        self.assertNotIn(("u1", "i4", 2.0, 400), data)
        self.assertEqual(data[0], ("u1", "i1", 4.0, 300))

    def test_data_format_error_uirt(self):
        """Thiếu cột 4 hoặc timestamp không phải số ném DataFormatError"""
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("u1,i1,4.0\n")
            missing_path = f.name
        try:
            with self.assertRaises(DataFormatError) as ctx:
                self.reader.read(missing_path, fmt="UIRT", sep=',')
            self.assertEqual(ctx.exception.line_num, 1)
            self.assertEqual(ctx.exception.line_content, "u1,i1,4.0")
        finally:
            os.remove(missing_path)

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("u1,i1,4.0,not_a_ts\n")
            bad_ts_path = f.name
        try:
            with self.assertRaises(DataFormatError) as ctx:
                self.reader.read(bad_ts_path, fmt="UIRT", sep=',')
            self.assertEqual(ctx.exception.line_num, 1)
            self.assertEqual(ctx.exception.line_content, "u1,i1,4.0,not_a_ts")
        finally:
            os.remove(bad_ts_path)

    def test_data_format_error_uir(self):
        """Thiếu cột hoặc rating không phải số trong UIR ném DataFormatError"""
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("u1,i1\n")
            missing_path = f.name
        try:
            with self.assertRaises(DataFormatError) as ctx:
                self.reader.read(missing_path, fmt="UIR", sep=',')
            self.assertEqual(ctx.exception.line_num, 1)
            self.assertEqual(ctx.exception.line_content, "u1,i1")
        finally:
            os.remove(missing_path)

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("u1,i1,bad_rating\n")
            bad_rating_path = f.name
        try:
            with self.assertRaises(DataFormatError) as ctx:
                self.reader.read(bad_rating_path, fmt="UIR", sep=',')
            self.assertEqual(ctx.exception.line_num, 1)
            self.assertEqual(ctx.exception.line_content, "u1,i1,bad_rating")
        finally:
            os.remove(bad_rating_path)

    def test_empty_data_error_header_only(self):
        """File chỉ có dòng tiêu đề ném EmptyDataError cho cả UIR và UIRT"""
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("userId,movieId,rating,timestamp\n")
            empty_path = f.name
        try:
            for fmt in ("UIR", "UIRT"):
                with self.assertRaises(EmptyDataError):
                    self.reader.read(empty_path, fmt=fmt, sep=',', skip_line=1)
        finally:
            os.remove(empty_path)

if __name__ == "__main__":
    unittest.main()
