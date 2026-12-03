"""Benchmark các mô hình gợi ý trên cùng tập dữ liệu và giao thức đánh giá."""

import os

for _env_var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_env_var, "1")

import argparse
import csv
from datetime import datetime
from pathlib import Path
from statistics import mean, stdev
from time import perf_counter

import numpy as np

from implement import eval_methods as eval_pkg
from implement import models as models_pkg
from implement.datasets import movielens
from implement.eval_methods import StratifiedSplit, TemporalSplit, ranking_eval
from implement.metrics import NDCG, Recall
from implement.models import MF
from implement.models.popularity import PopularityRecommender


SEEDS = (1, 42, 3005)
FACTORS = (10, 20, 50)
MAX_ITER = 20
LEARNING_RATE = 0.01
LAMBDA_REG = 0.02
METRICS = (Recall(10), NDCG(10))

LABELS = {
    "mf": "Self MF",
    "cornac_mf": "Cornac MF",
}

CSV_COLUMNS = (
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
)

DETAIL_HEADER = (
    f"{'model':<10} {'k':>3} {'seed':>6} {'Recall@10':>10} "
    f"{'NDCG@10':>10} {'train(s)':>10} {'rank(s)':>10}"
)
SUMMARY_HEADER = (
    f"{'model':<10} {'k':>3} {'Recall@10':>18} "
    f"{'NDCG@10':>18} {'train(s)':>18} {'rank(s)':>18}"
)


class CornacModel:
    """Adapter tối thiểu để Cornac dùng được với bộ đánh giá nội bộ.

    Parameters
    ----------
    seed : int
        Hạt giống ngẫu nhiên cho mô hình Cornac MF.
    **params : dict
        Các siêu tham số truyền tiếp cho ``cornac.models.MF`` (ví dụ ``k``, ``max_iter``).
    """

    def __init__(self, seed, **params):
        try:
            from cornac.models import MF as CornacMF
        except ImportError as exc:
            raise ImportError(
                "Không tìm thấy thư viện 'cornac'. Cài đặt bằng: pip install cornac"
            ) from exc

        self.name = "Cornac MF"
        self.model = CornacMF(
            name=self.name,
            learning_rate=LEARNING_RATE,
            lambda_reg=LAMBDA_REG,
            seed=seed,
            **params,
        )
        self.is_fitted = False

    @staticmethod
    def _verify_mapping(cornac_dataset, train_set) -> None:
        """Kiểm tra ánh xạ ID nội bộ của CornacDataset khớp với Dataset nội bộ.

        Parameters
        ----------
        cornac_dataset : object
            Đối tượng dataset của Cornac sau khi gọi ``from_uir``.
        train_set : Dataset
            Tập huấn luyện nội bộ của hệ thống.

        Raises
        ------
        RuntimeError
            Nếu số lượng hoặc chỉ số ánh xạ user/item không trùng khớp 1-1.
        """
        if (
            cornac_dataset.num_users != train_set.num_users
            or cornac_dataset.num_items != train_set.num_items
        ):
            raise RuntimeError(
                "ID mapping của CornacDataset không khớp với Dataset nội bộ."
            )

        users_match = all(
            cornac_dataset.uid_map.get(u) == u
            for u in range(train_set.num_users)
        )
        items_match = all(
            cornac_dataset.iid_map.get(i) == i
            for i in range(train_set.num_items)
        )
        if not (users_match and items_match):
            raise RuntimeError(
                "ID mapping của CornacDataset không khớp với Dataset nội bộ."
            )

    def fit(self, train_set):
        """Huấn luyện mô hình Cornac MF trên ``train_set``.

        Parameters
        ----------
        train_set : Dataset
            Tập dữ liệu huấn luyện nội bộ.

        Returns
        -------
        CornacModel
            Chính thực thể mô hình sau khi huấn luyện.
        """
        try:
            from cornac.data import Dataset as CornacDataset
        except ImportError as exc:
            raise ImportError(
                "Không tìm thấy thư viện 'cornac'. Cài đặt bằng: pip install cornac"
            ) from exc

        cornac_dataset = CornacDataset.from_uir(
            zip(*train_set.uir_tuple), seed=self.model.seed
        )
        self._verify_mapping(cornac_dataset, train_set)
        self.model.fit(cornac_dataset)
        self.num_users, self.num_items = train_set.num_users, train_set.num_items
        self.uid_map, self.iid_map = train_set.uid_map, train_set.iid_map
        self.is_fitted = True
        return self

    def transform(self, test_set):
        """Giữ tương thích giao diện đánh giá nội bộ."""
        return self

    def rank(self, user_idx, item_indices=None, k=-1):
        """Xếp hạng danh sách sản phẩm ứng viên cho một người dùng."""
        item_indices = (
            np.arange(self.num_items)
            if item_indices is None
            else np.asarray(item_indices)
        )
        scores = np.asarray(self.model.score(user_idx))[item_indices]
        order = np.argsort(scores)[::-1]
        if k != -1:
            order = order[:k]
        return item_indices[order], scores[order]


def _parse_int_list(raw: str) -> list[int]:
    """Chuyển chuỗi số nguyên phân cách bằng dấu phẩy thành danh sách ``int``."""
    parts = [p.strip() for p in raw.split(",")]
    if not parts or any(p == "" for p in parts):
        raise argparse.ArgumentTypeError(f"Danh sách số nguyên không hợp lệ: '{raw}'")
    try:
        return [int(p) for p in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Giá trị phải là số nguyên phân cách bởi dấu phẩy: '{raw}'"
        ) from exc


def _get_split_registry() -> dict:
    """Lấy bảng đăng ký phương pháp chia dữ liệu từ package eval_methods."""
    return getattr(
        eval_pkg,
        "SPLIT_REGISTRY",
        {"stratified": StratifiedSplit, "temporal": TemporalSplit},
    )


def _get_model_registry() -> dict:
    """Lấy bảng đăng ký mô hình từ package models."""
    return getattr(
        models_pkg,
        "MODEL_REGISTRY",
        {"mf": MF, "popularity": PopularityRecommender},
    )


def _build_benchmark_model(name: str, factors: int | None, seed: int):
    """Khởi tạo mô hình phục vụ benchmark theo tên đăng ký."""
    if name == "cornac_mf":
        return CornacModel(seed=seed, k=factors, max_iter=MAX_ITER)

    build_fn = getattr(models_pkg, "build_model", None)
    if callable(build_fn):
        if name == "mf":
            return build_fn(
                name,
                k=factors,
                max_iter=MAX_ITER,
                learning_rate=LEARNING_RATE,
                lambda_reg=LAMBDA_REG,
                seed=seed,
            )
        return build_fn(name)

    registry = _get_model_registry()
    if name not in registry:
        valid = list(registry.keys()) + ["cornac_mf"]
        raise ValueError(f"Mô hình '{name}' không hợp lệ. Hỗ trợ: {valid}")
    if name == "mf":
        return registry[name](
            k=factors,
            max_iter=MAX_ITER,
            learning_rate=LEARNING_RATE,
            lambda_reg=LAMBDA_REG,
            seed=seed,
        )
    return registry[name]()


def parse_args(argv=None) -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho trình chạy benchmark.

    Parameters
    ----------
    argv : list of str, optional
        Danh sách tham số dòng lệnh. Mặc định ``None`` (đọc từ ``sys.argv``).

    Returns
    -------
    argparse.Namespace
        Đối tượng chứa ``split``, ``models``, ``factors``, ``seeds`` và ``out``.

    Raises
    ------
    ValueError
        Nếu ``--models`` chứa tên mô hình không nằm trong registry hoặc ``cornac_mf``.
    """
    parser = argparse.ArgumentParser(
        description="Benchmark đa mô hình và đa phương pháp chia dữ liệu."
    )
    parser.add_argument(
        "--split",
        choices=["stratified", "temporal"],
        default="stratified",
        help="Phương pháp chia tập train/test (mặc định: stratified).",
    )
    parser.add_argument(
        "--models",
        default="mf,cornac_mf",
        help="Danh sách mô hình phân cách bởi dấu phẩy (mặc định: mf,cornac_mf).",
    )
    parser.add_argument(
        "--factors",
        type=_parse_int_list,
        default=list(FACTORS),
        help="Danh sách số latent factors cho MF/Cornac MF (mặc định: 10,20,50).",
    )
    parser.add_argument(
        "--seeds",
        type=_parse_int_list,
        default=list(SEEDS),
        help="Danh sách hạt giống ngẫu nhiên (mặc định: 1,42,3005).",
    )
    parser.add_argument(
        "--out",
        default="results/",
        help="Thư mục lưu file CSV kết quả (mặc định: results/).",
    )

    args = parser.parse_args(argv)
    model_names = [m.strip() for m in args.models.split(",") if m.strip()]
    valid_models = list(_get_model_registry().keys()) + ["cornac_mf"]
    invalid = [m for m in model_names if m not in valid_models]
    if not model_names or invalid:
        raise ValueError(
            f"Tên mô hình không hợp lệ: {invalid or args.models}. "
            f"Các mô hình hợp lệ: {valid_models}"
        )
    args.models = model_names
    return args


def evaluate(model, split):
    """Huấn luyện, đánh giá xếp hạng và gộp thống kê ``diagnostics``.

    Parameters
    ----------
    model : object
        Thực thể mô hình gợi ý tuân thủ giao diện ``fit/transform/rank``.
    split : BaseMethod
        Đối tượng đã chia sẵn ``train_set`` và ``test_set``.

    Returns
    -------
    tuple
        Bộ bốn ``(scores, train_seconds, rank_seconds, merged_diagnostics)``.
    """
    start = perf_counter()
    model.fit(split.train_set)
    train_seconds = perf_counter() - start

    model.transform(split.test_set)
    start = perf_counter()
    scores, _, eval_diagnostics = ranking_eval(
        model,
        METRICS,
        split.train_set,
        split.test_set,
        return_diagnostics=True,
    )
    rank_seconds = perf_counter() - start

    merged_diagnostics = dict(getattr(split, "diagnostics", {}))
    merged_diagnostics.update(eval_diagnostics)
    return scores, train_seconds, rank_seconds, merged_diagnostics


def run_benchmark(
    data,
    split_name: str = "stratified",
    models: list[str] | tuple[str, ...] = ("mf", "cornac_mf"),
    factors: list[int] | tuple[int, ...] = FACTORS,
    seeds: list[int] | tuple[int, ...] = SEEDS,
) -> list[dict]:
    """Chạy toàn bộ lưới thí nghiệm và trả về danh sách bản ghi kết quả.

    Parameters
    ----------
    data : list
        Danh sách tương tác đầu vào (``UIR`` cho stratified, ``UIRT`` cho temporal).
    split_name : str, optional
        Tên phương pháp chia (``"stratified"`` hoặc ``"temporal"``).
    models : sequence of str, optional
        Danh sách tên mô hình cần benchmark.
    factors : sequence of int, optional
        Danh sách số chiều ẩn áp dụng cho ``mf`` và ``cornac_mf``.
    seeds : sequence of int, optional
        Danh sách hạt giống ngẫu nhiên.

    Returns
    -------
    list of dict
        Danh sách bản ghi có các khóa khớp với ``CSV_COLUMNS``.
    """
    fmt = "UIRT" if split_name == "temporal" else "UIR"
    split_cls = _get_split_registry()[split_name]
    records = []

    for seed in seeds:
        split = split_cls(data=data, seed=seed, fmt=fmt)
        for name in models:
            factor_grid = factors if name in ("mf", "cornac_mf") else [None]
            for k in factor_grid:
                model = _build_benchmark_model(name=name, factors=k, seed=seed)
                scores, train_s, rank_s, diagnostics = evaluate(model, split)
                records.append(
                    {
                        "split": split_name,
                        "model": name,
                        "factors": k,
                        "seed": seed,
                        "recall@10": float(scores[0]),
                        "ndcg@10": float(scores[1]),
                        "train_s": float(train_s),
                        "rank_s": float(rank_s),
                        "evaluated_users": diagnostics.get("evaluated_users"),
                        "skipped_no_positive_users": diagnostics.get(
                            "skipped_no_positive_users"
                        ),
                        "n_test_raw": diagnostics.get("n_test_raw"),
                        "n_test_kept": diagnostics.get("n_test_kept"),
                        "n_unknown_dropped": diagnostics.get("n_unknown_dropped"),
                    }
                )
    return records


def print_report(records: list[dict]) -> None:
    """In bảng chi tiết (DETAILS) và bảng tổng hợp (SUMMARY) ra màn hình.

    Parameters
    ----------
    records : list of dict
        Danh sách kết quả thu được từ ``run_benchmark``.
    """
    print("DETAILS")
    print(DETAIL_HEADER)
    for row in records:
        label = LABELS.get(row["model"], row["model"])
        k_str = "-" if row["factors"] is None else str(row["factors"])
        print(
            f"{label:<10} {k_str:>3} {row['seed']:>6} "
            f"{row['recall@10']:>10.4f} {row['ndcg@10']:>10.4f} "
            f"{row['train_s']:>10.3f} {row['rank_s']:>10.3f}"
        )

    print("\nSUMMARY (mean +/- std)")
    print(SUMMARY_HEADER)
    groups: list[tuple[str, int | None]] = []
    for row in records:
        key = (row["model"], row["factors"])
        if key not in groups:
            groups.append(key)

    for model_key, k_val in groups:
        rows = [
            r
            for r in records
            if r["model"] == model_key and r["factors"] == k_val
        ]
        label = LABELS.get(model_key, model_key)
        k_str = "-" if k_val is None else str(k_val)

        def _fmt_metric(col: str, decimals: int) -> str:
            vals = [r[col] for r in rows]
            avg = mean(vals)
            sd = stdev(vals) if len(vals) > 1 else 0.0
            return f"{avg:.{decimals}f} +/- {sd:.{decimals}f}"

        print(
            f"{label:<10} {k_str:>3} "
            f"{_fmt_metric('recall@10', 4):>18} "
            f"{_fmt_metric('ndcg@10', 4):>18} "
            f"{_fmt_metric('train_s', 3):>18} "
            f"{_fmt_metric('rank_s', 3):>18}"
        )


def write_csv(records: list[dict], out_dir: str | Path, split_name: str) -> Path:
    """Xuất kết quả benchmark ra tệp CSV chuẩn hóa 13 cột.

    Parameters
    ----------
    records : list of dict
        Danh sách bản ghi từ ``run_benchmark``.
    out_dir : str or Path
        Thư mục đích lưu tệp CSV.
    split_name : str
        Tên phương pháp chia dữ liệu (dùng làm tiền tố tên tệp).

    Returns
    -------
    pathlib.Path
        Đường dẫn tới tệp CSV vừa tạo.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")
    csv_path = out_path / f"{split_name}_{timestamp}.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for row in records:
            writer.writerow(
                ["" if row.get(col) is None else row.get(col) for col in CSV_COLUMNS]
            )
    return csv_path


def main(argv=None) -> Path:
    """Điểm khởi chạy chính của trình điều phối benchmark.

    Parameters
    ----------
    argv : list of str, optional
        Danh sách tham số dòng lệnh.

    Returns
    -------
    pathlib.Path
        Đường dẫn tới tệp CSV kết quả đã xuất.
    """
    args = parse_args(argv)
    fmt = "UIRT" if args.split == "temporal" else "UIR"
    data = movielens.load_feedback(fmt=fmt)
    records = run_benchmark(
        data=data,
        split_name=args.split,
        models=args.models,
        factors=args.factors,
        seeds=args.seeds,
    )
    print_report(records)
    return write_csv(records, out_dir=args.out, split_name=args.split)


if __name__ == "__main__":
    main()