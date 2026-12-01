"""Benchmark các mô hình gợi ý trên cùng giao thức chia dữ liệu và đánh giá."""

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
from statistics import mean, stdev
import sys
from time import perf_counter

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import numpy as np

from implement import eval_methods as eval_pkg
from implement import models as models_pkg
from implement.datasets import movielens
from implement.eval_methods import StratifiedSplit, TemporalSplit, ranking_eval
from implement.metrics import NDCG, Recall
from implement.models import MF
from implement.models.popularity import PopularityRecommender


DEFAULT_SEEDS = (1, 42, 3005)
DEFAULT_FACTORS = (10, 20, 50)
DEFAULT_MODELS = ("mf", "cornac_mf")
MAX_ITER = 20
LEARNING_RATE = 0.01
LAMBDA_REG = 0.02
METRICS = (Recall(10), NDCG(10))

FACTOR_MODELS = {"mf", "cornac_mf"}
DISPLAY_NAMES = {
    "mf": "Self MF",
    "cornac_mf": "Cornac MF",
    "popularity": "Popularity",
    "itemknn": "ItemKNN",
}
DIAGNOSTIC_COLUMNS = (
    "test_users",
    "evaluated_users",
    "skipped_unknown_users",
    "skipped_no_positive_users",
    "n_interactions",
    "n_train",
    "n_test_raw",
    "n_test_kept",
    "n_unknown_dropped",
    "unknown_item_interactions",
)

DETAIL_HEADER = (
    f"{'model':<12} {'k':>4} {'seed':>6} {'Recall@10':>10} "
    f"{'NDCG@10':>10} {'train(s)':>10} {'rank(s)':>10}"
)
SUMMARY_HEADER = (
    f"{'model':<12} {'k':>4} {'Recall@10':>18} "
    f"{'NDCG@10':>18} {'train(s)':>18} {'rank(s)':>18}"
)


def _safe_stdev(values: list[float]) -> float:
    """Tính độ lệch chuẩn mẫu, trả về 0.0 nếu có ít hơn 2 phần tử."""
    return stdev(values) if len(values) >= 2 else 0.0


def _parse_int_list(raw: str, flag_name: str) -> tuple[int, ...]:
    """Phân tích chuỗi số nguyên phân tách bởi dấu phẩy."""
    items = [part.strip() for part in raw.split(",") if part.strip()]
    if not items:
        raise ValueError(f"Tham số {flag_name} không được rỗng.")
    try:
        return tuple(int(x) for x in items)
    except ValueError as exc:
        raise ValueError(
            f"Tham số {flag_name} phải là danh sách số nguyên: '{raw}'."
        ) from exc


def _parse_str_list(raw: str, flag_name: str) -> tuple[str, ...]:
    """Phân tích chuỗi tên phân tách bởi dấu phẩy."""
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not items:
        raise ValueError(f"Tham số {flag_name} không được rỗng.")
    return items


class CornacModel:
    """Adapter tối thiểu để Cornac dùng được với bộ đánh giá nội bộ."""

    def __init__(self, seed: int, **params):
        from cornac.models import MF as CornacMF

        self.name = DISPLAY_NAMES["cornac_mf"]
        self.model = CornacMF(
            name=self.name,
            learning_rate=LEARNING_RATE,
            lambda_reg=LAMBDA_REG,
            seed=seed,
            **params,
        )
        self.is_fitted = False

    def fit(self, train_set):
        """Huấn luyện Cornac MF và xác minh tính nhất quán chỉ số nội bộ."""
        from cornac.data import Dataset as CornacDataset

        cornac_ds = CornacDataset.from_uir(
            zip(*train_set.uir_tuple), seed=self.model.seed
        )
        uid_ok = cornac_ds.num_users == train_set.num_users and all(
            cornac_ds.uid_map.get(i) == i for i in range(train_set.num_users)
        )
        iid_ok = cornac_ds.num_items == train_set.num_items and all(
            cornac_ds.iid_map.get(i) == i for i in range(train_set.num_items)
        )
        if not (uid_ok and iid_ok):
            raise RuntimeError(
                "ID mapping giữa Dataset nội bộ và CornacDataset không khớp."
            )

        self.model.fit(cornac_ds)
        self.num_users, self.num_items = train_set.num_users, train_set.num_items
        self.uid_map, self.iid_map = train_set.uid_map, train_set.iid_map
        self.is_fitted = True
        return self

    def transform(self, test_set):
        return self

    def rank(self, user_idx, item_indices=None, k=-1):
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


def _create_split(split_name: str, data, seed: int, fmt: str):
    """Khởi tạo đối tượng chia dữ liệu từ registry hoặc fallback nội bộ."""
    registry = getattr(
        eval_pkg,
        "SPLIT_REGISTRY",
        {"stratified": StratifiedSplit, "temporal": TemporalSplit},
    )
    if split_name not in registry:
        raise ValueError(
            f"Phương pháp chia '{split_name}' không hợp lệ. "
            f"Hỗ trợ: {list(registry.keys())}"
        )
    return registry[split_name](data=data, seed=seed, fmt=fmt)


def _create_model(model_key: str, seed: int, factors: int | None):
    """Khởi tạo thực thể mô hình theo khóa cấu hình."""
    if model_key == "cornac_mf":
        return CornacModel(seed=seed, k=factors, max_iter=MAX_ITER)

    build_fn = getattr(models_pkg, "build_model", None)
    if callable(build_fn):
        if model_key == "mf":
            return build_fn(
                "mf",
                k=factors,
                max_iter=MAX_ITER,
                learning_rate=LEARNING_RATE,
                lambda_reg=LAMBDA_REG,
                seed=seed,
            )
        return build_fn(model_key)

    if model_key == "mf":
        return MF(
            k=factors,
            max_iter=MAX_ITER,
            learning_rate=LEARNING_RATE,
            lambda_reg=LAMBDA_REG,
            seed=seed,
        )
    if model_key == "popularity":
        return PopularityRecommender()
    raise ValueError(
        f"Mô hình '{model_key}' chưa được hỗ trợ hoặc chưa đăng ký."
    )


def evaluate(model, split):
    """Huấn luyện, đánh giá ranking và thu thập diagnostics cho một mô hình.

    Parameters
    ----------
    model : object
        Thực thể mô hình tuân thủ giao diện ``fit``, ``transform``, ``rank``.
    split : BaseMethod
        Đối tượng đã chứa ``train_set``, ``test_set`` và ``diagnostics`` của bước build.

    Returns
    -------
    tuple
        ``(scores, train_seconds, rank_seconds, merged_diagnostics)``.
    """
    start = perf_counter()
    model.fit(split.train_set)
    train_seconds = perf_counter() - start

    model.transform(split.test_set)
    start = perf_counter()
    scores, _, eval_diag = ranking_eval(
        model,
        METRICS,
        split.train_set,
        split.test_set,
        return_diagnostics=True,
    )
    rank_seconds = perf_counter() - start

    merged_diag = dict(getattr(split, "diagnostics", None) or {})
    if eval_diag:
        merged_diag.update(eval_diag)
    return scores, train_seconds, rank_seconds, merged_diag


def _export_csv(results: list[dict], split_name: str, out_dir: str) -> str:
    """Ghi toàn bộ kết quả thí nghiệm và diagnostics ra tệp CSV."""
    os.makedirs(out_dir, exist_ok=True)
    timestamp_str = datetime.now().strftime("%Y%m%d-%H%M")
    out_path = os.path.join(out_dir, f"{split_name}_{timestamp_str}.csv")

    extra_diag_keys = []
    for row in results:
        for key in row["diagnostics"]:
            if key not in DIAGNOSTIC_COLUMNS and key not in extra_diag_keys:
                extra_diag_keys.append(key)

    fieldnames = [
        "split",
        "model",
        "factors",
        "seed",
        "recall@10",
        "ndcg@10",
        "train_s",
        "rank_s",
        *DIAGNOSTIC_COLUMNS,
        *extra_diag_keys,
    ]

    with open(out_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in results:
            diag = row["diagnostics"]
            record = {
                "split": row["split"],
                "model": row["model_key"],
                "factors": "" if row["k"] is None else row["k"],
                "seed": row["seed"],
                "recall@10": f"{row['recall']:.6f}",
                "ndcg@10": f"{row['ndcg']:.6f}",
                "train_s": f"{row['train_seconds']:.6f}",
                "rank_s": f"{row['rank_seconds']:.6f}",
            }
            for col in (*DIAGNOSTIC_COLUMNS, *extra_diag_keys):
                record[col] = diag.get(col, "")
            writer.writerow(record)

    return out_path


def run(
    data,
    split_name: str = "stratified",
    model_keys: tuple[str, ...] = DEFAULT_MODELS,
    factors_list: tuple[int, ...] = DEFAULT_FACTORS,
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    out_dir: str = "results",
) -> tuple[list[dict], str]:
    """Chạy lưới thực nghiệm, in bảng DETAILS/SUMMARY và xuất tệp CSV.

    Parameters
    ----------
    data : list
        Dữ liệu tương tác ``UIR`` hoặc ``UIRT``.
    split_name : str, default="stratified"
        Tên phương pháp chia dữ liệu (``"stratified"`` hoặc ``"temporal"``).
    model_keys : tuple of str
        Danh sách khóa mô hình cần đánh giá.
    factors_list : tuple of int
        Danh sách số chiều ẩn áp dụng cho các mô hình latent factor.
    seeds : tuple of int
        Danh sách hạt giống ngẫu nhiên.
    out_dir : str, default="results"
        Thư mục lưu tệp CSV kết quả.

    Returns
    -------
    tuple
        ``(results, csv_path)``.
    """
    fmt = "UIRT" if split_name == "temporal" else "UIR"
    results = []

    for seed in seeds:
        split = _create_split(split_name=split_name, data=data, seed=seed, fmt=fmt)
        for model_key in model_keys:
            display_name = DISPLAY_NAMES.get(model_key, model_key)
            k_candidates = factors_list if model_key in FACTOR_MODELS else (None,)
            for k_val in k_candidates:
                model = _create_model(model_key=model_key, seed=seed, factors=k_val)
                scores, train_seconds, rank_seconds, diagnostics = evaluate(
                    model, split
                )
                results.append(
                    {
                        "split": split_name,
                        "model_key": model_key,
                        "model": display_name,
                        "k": k_val,
                        "seed": seed,
                        "recall": float(scores[0]),
                        "ndcg": float(scores[1]),
                        "train_seconds": train_seconds,
                        "rank_seconds": rank_seconds,
                        "diagnostics": diagnostics,
                    }
                )

    print(f"DETAILS (split={split_name})")
    print(DETAIL_HEADER)
    for row in results:
        k_str = "-" if row["k"] is None else str(row["k"])
        print(
            f"{row['model']:<12} {k_str:>4} {row['seed']:>6} "
            f"{row['recall']:>10.4f} {row['ndcg']:>10.4f} "
            f"{row['train_seconds']:>10.3f} {row['rank_seconds']:>10.3f}"
        )

    print("\nSUMMARY (mean +/- std)")
    print(SUMMARY_HEADER)
    seen_groups = []
    for row in results:
        group = (row["model"], row["k"])
        if group not in seen_groups:
            seen_groups.append(group)

    for model_name, k_val in seen_groups:
        rows = [
            r
            for r in results
            if r["model"] == model_name and r["k"] == k_val
        ]
        k_str = "-" if k_val is None else str(k_val)
        recalls = [r["recall"] for r in rows]
        ndcgs = [r["ndcg"] for r in rows]
        trains = [r["train_seconds"] for r in rows]
        ranks = [r["rank_seconds"] for r in rows]
        summary = (
            f"{mean(recalls):.4f} +/- {_safe_stdev(recalls):.4f}",
            f"{mean(ndcgs):.4f} +/- {_safe_stdev(ndcgs):.4f}",
            f"{mean(trains):.3f} +/- {_safe_stdev(trains):.3f}",
            f"{mean(ranks):.3f} +/- {_safe_stdev(ranks):.3f}",
        )
        print(
            f"{model_name:<12} {k_str:>4} {summary[0]:>18} {summary[1]:>18} "
            f"{summary[2]:>18} {summary[3]:>18}"
        )

    csv_path = _export_csv(results=results, split_name=split_name, out_dir=out_dir)
    print(f"\nSaved benchmark results to: {csv_path}")
    return results, csv_path


def parse_args(argv=None) -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho kịch bản benchmark."""
    parser = argparse.ArgumentParser(
        description="Benchmark đa mô hình / đa phương pháp chia dữ liệu."
    )
    parser.add_argument(
        "--split",
        choices=["stratified", "temporal"],
        default="stratified",
        help="Phương pháp chia tập train/test (mặc định: stratified).",
    )
    parser.add_argument(
        "--models",
        type=str,
        default=",".join(DEFAULT_MODELS),
        help="Danh sách model phân tách bởi dấu phẩy (mặc định: mf,cornac_mf).",
    )
    parser.add_argument(
        "--factors",
        type=str,
        default=",".join(str(x) for x in DEFAULT_FACTORS),
        help="Danh sách số latent factors phân tách bởi dấu phẩy (mặc định: 10,20,50).",
    )
    parser.add_argument(
        "--seeds",
        type=str,
        default=",".join(str(x) for x in DEFAULT_SEEDS),
        help="Danh sách seed phân tách bởi dấu phẩy (mặc định: 1,42,3005).",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="results",
        help="Thư mục lưu file CSV kết quả (mặc định: results/).",
    )

    args = parser.parse_args(argv)
    try:
        args.model_list = _parse_str_list(args.models, "--models")
        args.factor_list = _parse_int_list(args.factors, "--factors")
        args.seed_list = _parse_int_list(args.seeds, "--seeds")
    except ValueError as exc:
        parser.error(str(exc))

    if any(k <= 0 for k in args.factor_list):
        parser.error("Mọi giá trị trong --factors phải là số nguyên dương.")
    return args


def main(argv=None):
    """Điểm khởi chạy chính của kịch bản benchmark."""
    args = parse_args(argv)
    fmt = "UIRT" if args.split == "temporal" else "UIR"
    data = movielens.load_feedback(fmt=fmt)
    return run(
        data=data,
        split_name=args.split,
        model_keys=args.model_list,
        factors_list=args.factor_list,
        seeds=args.seed_list,
        out_dir=args.out,
    )


if __name__ == "__main__":
    main()