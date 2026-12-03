"""Hệ thống gợi ý items theo user."""

import argparse
import sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

from implement import eval_methods as eval_pkg
from implement import models as models_pkg
from implement.datasets import movielens
from implement.eval_methods import StratifiedSplit, TemporalSplit
from implement.metrics import NDCG, Recall
from implement.models import MF
from implement.models.popularity import PopularityRecommender
from implement.serving.app import App


def _create_split(split_name: str, data, seed: int, test_size: float, fmt: str):
    """Khởi tạo phương pháp chia dữ liệu từ registry hoặc fallback nội bộ.

    Parameters
    ----------
    split_name : str
        Tên phương pháp chia (``"stratified"`` hoặc ``"temporal"``).
    data : list
        Danh sách tương tác đã đọc từ ``movielens.load_feedback``.
    seed : int
        Hạt giống ngẫu nhiên.
    test_size : float
        Tỷ lệ tập kiểm tra mục tiêu theo từng người dùng.
    fmt : str
        Định dạng dữ liệu (``"UIR"`` hoặc ``"UIRT"``).

    Returns
    -------
    BaseMethod
        Đối tượng phương pháp đánh giá đã sẵn sàng.
    """
    registry = getattr(
        eval_pkg,
        "SPLIT_REGISTRY",
        {"stratified": StratifiedSplit, "temporal": TemporalSplit},
    )
    if split_name not in registry:
        raise ValueError(
            f"Phương pháp chia '{split_name}' không hợp lệ. "
            f"Chọn một trong: {list(registry.keys())}"
        )
    split_cls = registry[split_name]
    return split_cls(data=data, seed=seed, test_size=test_size, fmt=fmt)


def _create_model(model_name: str, factors: int, seed: int):
    """Khởi tạo mô hình gợi ý từ registry hoặc fallback nội bộ.

    Parameters
    ----------
    model_name : str
        Tên mô hình (``"mf"``, ``"popularity"``, hoặc ``"itemknn"``).
    factors : int
        Số chiều ẩn (chỉ áp dụng cho ``"mf"``).
    seed : int
        Hạt giống ngẫu nhiên (chỉ áp dụng cho ``"mf"``).

    Returns
    -------
    Recommender
        Thực thể mô hình gợi ý.
    """
    build_fn = getattr(models_pkg, "build_model", None)
    if callable(build_fn):
        if model_name == "mf":
            return build_fn(model_name, k=factors, seed=seed)
        return build_fn(model_name)

    if model_name == "mf":
        return MF(k=factors, seed=seed)
    if model_name == "popularity":
        return PopularityRecommender()
    raise ValueError(
        f"Mô hình '{model_name}' chưa được hỗ trợ hoặc chưa đăng ký."
    )


def parse_args(argv=None) -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho hệ thống gợi ý.

    Parameters
    ----------
    argv : list of str, optional
        Danh sách tham số dòng lệnh. Mặc định ``None`` (đọc từ ``sys.argv``).

    Returns
    -------
    argparse.Namespace
        Đối tượng chứa các tham số đã xác thực.
    """
    parser = argparse.ArgumentParser(
        description="Hệ thống gợi ý phim MovieLens (v2)."
    )
    parser.add_argument(
        "--split",
        choices=["stratified", "temporal"],
        default="stratified",
        help="Phương pháp chia tập train/test (mặc định: stratified).",
    )
    parser.add_argument(
        "--model",
        choices=["mf", "popularity", "itemknn"],
        default="mf",
        help="Thuật toán gợi ý sử dụng (mặc định: mf).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=3005,
        help="Hạt giống ngẫu nhiên (mặc định: 3005).",
    )
    parser.add_argument(
        "--factors",
        type=int,
        default=10,
        help="Số latent factors cho MF (mặc định: 10).",
    )
    parser.add_argument(
        "--test-size",
        type=float,
        default=0.2,
        help="Tỷ lệ tập test mục tiêu theo user (mặc định: 0.2).",
    )

    args = parser.parse_args(argv)
    if args.factors <= 0:
        parser.error("--factors phải là số nguyên dương.")
    if not (0.0 < args.test_size < 1.0):
        parser.error("--test-size phải nằm trong khoảng (0, 1).")
    return args


def main(argv=None) -> None:
    """Điểm khởi chạy chính của ứng dụng gợi ý phim.

    Parameters
    ----------
    argv : list of str, optional
        Danh sách tham số dòng lệnh truyền vào (phục vụ CLI và kiểm thử).
    """
    args = parse_args(argv)
    fmt = "UIRT" if args.split == "temporal" else "UIR"

    data = movielens.load_feedback(fmt=fmt)
    item_metadata = movielens.load_movies()

    model = _create_model(
        model_name=args.model,
        factors=args.factors,
        seed=args.seed,
    )
    eval_method = _create_split(
        split_name=args.split,
        data=data,
        seed=args.seed,
        test_size=args.test_size,
        fmt=fmt,
    )

    metrics = [
        Recall(10),
        NDCG(10),
    ]

    App(
        data=data,
        model=model,
        metrics=metrics,
        eval_method=eval_method,
        item_metadata=item_metadata,
    ).run()


if __name__ == "__main__":
    main()