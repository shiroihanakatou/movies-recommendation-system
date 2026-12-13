"""Sinh bảng LaTeX tổng hợp kết quả thực nghiệm từ results/final_*.csv (B1.2)."""

import csv
from pathlib import Path
from statistics import mean, stdev


ROOT_DIR = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT_DIR / "results"
TABLES_DIR = Path(__file__).resolve().parent

MODEL_LABELS = {
    "mf": "Self MF",
    "popularity": "Popularity",
    "itemknn": "ItemKNN",
    "cornac_mf": "Cornac MF",
}


def _load_grouped_rows(csv_path: Path) -> list[dict]:
    """Đọc CSV benchmark và gom nhóm theo cặp (model, factors)."""
    with csv_path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        key = (row["model"], row["factors"])
        groups.setdefault(key, []).append(row)

    summary = []
    for (model, factors), group in groups.items():
        recall_vals = [float(r["recall@10"]) for r in group]
        ndcg_vals = [float(r["ndcg@10"]) for r in group]
        train_vals = [float(r["train_s"]) for r in group]
        rank_vals = [float(r["rank_s"]) for r in group]
        eval_users = [int(r["evaluated_users"]) for r in group]
        unknown_dropped = [int(r["n_unknown_dropped"]) for r in group]

        summary.append(
            {
                "split": group[0]["split"],
                "model": MODEL_LABELS.get(model, model),
                "factors": factors if factors else "--",
                "recall_mean": mean(recall_vals),
                "recall_sd": stdev(recall_vals) if len(recall_vals) > 1 else 0.0,
                "ndcg_mean": mean(ndcg_vals),
                "ndcg_sd": stdev(ndcg_vals) if len(ndcg_vals) > 1 else 0.0,
                "train_mean": mean(train_vals),
                "rank_mean": mean(rank_vals),
                "eval_users": eval_users,
                "unknown_dropped": unknown_dropped,
            }
        )
    return summary


def _format_int_span(values: list[int]) -> str:
    """Định dạng số nguyên cố định hoặc khoảng min--max khi biến thiên theo seed."""
    low, high = min(values), max(values)
    if low == high:
        return rf"\num{{{low}}}"
    return rf"\num{{{low}}}--\num{{{high}}}"


def _render_table(
    rows: list[dict],
    short_caption: str,
    caption: str,
    label: str,
    footnote: str,
) -> str:
    """Kết xuất mã LaTeX chuẩn booktabs (reportDoCS2025) cho một bảng tổng hợp."""
    lines = [
        r"% Tự động sinh bởi report/tables/gen_tables.py từ results/final_*.csv",
        r"\begin{table}[H]",
        r"\centering",
        r"\footnotesize",
        r"\renewcommand{\arraystretch}{1.05}",
        rf"\caption[{short_caption}]{{{caption}}}",
        rf"\label{{{label}}}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{llccccccc}",
        r"\toprule",
        (
            r"\textbf{Split} & \textbf{Model} & \textbf{Factors} & "
            r"\textbf{Recall@10 $\pm$ SD} & \textbf{NDCG@10 $\pm$ SD} & "
            r"\textbf{\code{train\_s}} & \textbf{\code{rank\_s}} & "
            r"\textbf{\code{eval\_users}} & \textbf{\code{unknown}} \\"
        ),
        r"\midrule",
    ]

    for row in rows:
        recall_str = rf"\num{{{row['recall_mean']:.5f}}} $\pm$ \num{{{row['recall_sd']:.5f}}}"
        ndcg_str = rf"\num{{{row['ndcg_mean']:.5f}}} $\pm$ \num{{{row['ndcg_sd']:.5f}}}"
        train_str = rf"\num{{{row['train_mean']:.3f}}}"
        rank_str = rf"\num{{{row['rank_mean']:.3f}}}"
        eval_str = _format_int_span(row["eval_users"])
        unk_str = _format_int_span(row["unknown_dropped"])

        lines.append(
            f"{row['split']} & {row['model']} & {row['factors']} & "
            f"{recall_str} & {ndcg_str} & {train_str} & {rank_str} & "
            f"{eval_str} & {unk_str} \\\\"
        )

    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\vspace{3pt}",
            rf"\par\raggedright\footnotesize\textit{{Ghi chú:}} {footnote}",
            r"\end{table}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    """Sinh cả hai bảng StratifiedSplit và TemporalSplit."""
    strat_rows = _load_grouped_rows(RESULTS_DIR / "final_stratified.csv")
    strat_tex = _render_table(
        strat_rows,
        short_caption="Kết quả thực nghiệm trên giao thức StratifiedSplit",
        caption=(
            r"Kết quả thực nghiệm trên giao thức \code{StratifiedSplit} "
            r"(trung bình $\pm$ SD mẫu qua 3 seed 1, 42, 3005)."
        ),
        label="tab:phat_stratified",
        footnote=(
            r"Cột \code{train\_s}, \code{rank\_s} là trung bình (giây) qua 3 seed; "
            r"\code{eval\_users} viết tắt cho \code{evaluated\_users} "
            r"(597, 595, 602 ứng với seed 1, 42, 3005); "
            r"\code{unknown} viết tắt cho \code{n\_unknown\_dropped} "
            r"(780, 802, 837 tương ứng)."
        ),
    )
    (TABLES_DIR / "tbl_stratified.tex").write_text(strat_tex, encoding="utf-8")

    temp_rows = _load_grouped_rows(RESULTS_DIR / "final_temporal.csv")
    temp_tex = _render_table(
        temp_rows,
        short_caption="Kết quả thực nghiệm trên giao thức TemporalSplit",
        caption=(
            r"Kết quả thực nghiệm trên giao thức \code{TemporalSplit} "
            r"(trung bình $\pm$ SD mẫu qua 3 seed 1, 42, 3005)."
        ),
        label="tab:phat_temporal",
        footnote=(
            r"Cột \code{train\_s}, \code{rank\_s} là trung bình (giây) qua 3 seed; "
            r"\code{eval\_users} = \code{evaluated\_users} = \num{590} và "
            r"\code{unknown} = \code{n\_unknown\_dropped} = \num{1682} ở cả 3 seed "
            r"do \code{TemporalSplit} tất định."
        ),
    )
    (TABLES_DIR / "tbl_temporal.tex").write_text(temp_tex, encoding="utf-8")


if __name__ == "__main__":
    main()
