#====================================================
# Unit Tests for Temporal Integration
#    - MovieLens UIRT loader and real MF
#    - Timestamp alignment and temporal ordering
#    - Unknown filtering and diagnostics
#    - Full MovieLens pipeline (RUN_SLOW=1)
#====================================================
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(TEST_DIR, "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from implement.datasets import movielens
from implement.eval_methods import TemporalSplit, SPLIT_REGISTRY, ranking_eval
from implement.metrics import Recall, NDCG
from implement.models import MF


class TestTemporalIntegration(unittest.TestCase):
    def setUp(self):
        # i9 chỉ có trong test, u2 không có positive test, u3 là singleton.
        self.content = ('userId,movieId,rating,timestamp\n'
                        'u1,i1,4,10\nu1,i2,3,20\nu1,i3,5,30\n'
                        'u2,i3,4,10\nu2,i2,2,20\nu3,i4,5,10\n'
                        'u4,i1,4,10\nu4,i9,5,40\n')

    def _check_pipeline(self, data, factors=2, epochs=2):
        """Kiểm tra pipeline loader → split/build → MF → evaluation.

        Parameters
        ----------
        data : list
            Các bản ghi UIRT đã đọc qua loader.
        factors : int
            Số chiều ẩn của MF.
        epochs : int
            Số vòng huấn luyện.

        Returns
        -------
        TemporalSplit
            Phương pháp chia đã evaluate thành công.
        """
        self.assertIs(SPLIT_REGISTRY["temporal"], TemporalSplit)
        split = SPLIT_REGISTRY["temporal"](data, seed=42)
        self.assertEqual(split.split_name, "temporal")
        before = split.diagnostics.copy()
        train, test = split.train_set, split.test_set
        self.assertEqual(train.uid_map, test.uid_map)
        self.assertEqual(train.iid_map, test.iid_map)

        # Đối chiếu timestamp với record gốc, kể cả sau lọc unknown.
        original = {(u, i): ts for u, i, _, ts in data}
        uid = {idx: raw for raw, idx in train.uid_map.items()}
        iid = {idx: raw for raw, idx in train.iid_map.items()}
        pairs = []
        latest_train = {}
        for dataset in (train, test):
            self.assertEqual(len(dataset.uir_tuple), 3)
            self.assertEqual(dataset.timestamps.dtype, np.dtype('int64'))
            self.assertEqual(len(dataset.timestamps), dataset.num_ratings)
            selected = set()
            for u, i, ts in zip(dataset.uir_tuple[0], dataset.uir_tuple[1], dataset.timestamps):
                self.assertEqual(int(ts), original[(uid[u], iid[i])])
                selected.add((u, i))
                if dataset is train:
                    latest_train[u] = max(latest_train.get(u, int(ts)), int(ts))
                else:
                    self.assertIn(u, latest_train)
                    self.assertLessEqual(latest_train[u], ts)
            pairs.append(selected)
        self.assertFalse(pairs[0] & pairs[1])
        self.assertEqual(before['n_interactions'], len(data))
        self.assertEqual(before['n_train'] + before['n_test_raw'], len(data))
        self.assertEqual(before['n_train'], train.num_ratings)
        self.assertEqual(before['n_test_kept'], test.num_ratings)
        self.assertEqual(before['n_test_raw'], before['n_test_kept'] + before['n_unknown_dropped'])

        model = MF(k=factors, max_iter=epochs, seed=42)
        metrics = [Recall(10), NDCG(10)]
        result, validation = split.evaluate(model, metrics)
        self.assertTrue(model.is_fitted)
        self.assertIsNone(validation)
        self.assertEqual(set(result.metric_avg_results), {'Recall@10', 'NDCG@10'})
        for score in result.metric_avg_results.values():
            self.assertTrue(np.isfinite(score))
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)
        for key, value in before.items():
            self.assertEqual(split.diagnostics[key], value)
        self.assertGreater(split.diagnostics['evaluated_users'], 0)
        self.assertEqual(split.diagnostics['test_users'], split.diagnostics['evaluated_users'] + split.diagnostics['skipped_no_positive_users'] + split.diagnostics['skipped_unknown_users'])

        # API hai/ba phần tử phải trả cùng điểm với evaluate trên MF đã fit.
        old = ranking_eval(model, metrics, train, test)
        new = ranking_eval(model, metrics, train, test, return_diagnostics=True)
        self.assertEqual(len(old), 2)
        self.assertEqual(len(new), 3)
        self.assertEqual(old, new[:2])
        self.assertEqual(new[2]['evaluated_users'], split.diagnostics['evaluated_users'])
        for metric, average, per_user in zip(metrics, old[0], old[1]):
            self.assertAlmostEqual(average, result.metric_avg_results[metric.name])
            self.assertEqual(per_user, result.metric_user_results[metric.name])
        return split

    def test_small_csv_with_real_mf(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'ratings.csv'
            path.write_text(self.content, encoding='utf-8')
            data = movielens.load_feedback(str(path), fmt='UIRT')
        split = self._check_pipeline(data)
        self.assertEqual(split.diagnostics['n_unknown_dropped'], 1)
        self.assertEqual(split.diagnostics['evaluated_users'], 1)
        self.assertEqual(split.diagnostics['skipped_no_positive_users'], 1)

    @unittest.skipUnless(os.environ.get("RUN_SLOW"), "slow")
    def test_full_movielens_with_real_mf(self):
        path = os.path.join(ROOT_DIR, 'data', 'ratings.csv')
        self.assertTrue(os.path.isfile(path), 'Thiếu data/ratings.csv; dùng dữ liệu MovieLens của nhóm')
        self._check_pipeline(movielens.load_feedback(path, fmt='UIRT'), factors=10, epochs=20)


if __name__ == '__main__':
    unittest.main()
