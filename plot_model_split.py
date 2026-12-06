"""X3.3: vẽ so sánh model × split từ CSV do compare.py xuất."""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

SPLITS = ('stratified', 'temporal')
COLORS = ('#2166AC', '#D6604D')
NAMES = {'mf': 'Self MF', 'cornac_mf': 'Cornac MF', 'popularity': 'Popularity', 'itemknn': 'ItemKNN'}
METRICS = ('recall@10', 'ndcg@10', 'train_s', 'rank_s')
COUNTS = ('evaluated_users', 'skipped_no_positive_users', 'n_test_raw', 'n_test_kept', 'n_unknown_dropped')


def _load(paths, seeds):
    rows, keys = [], set()
    for expected_split, path in zip(SPLITS, paths):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            required = {'split', 'model', 'factors', 'seed', *METRICS, *COUNTS}
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f'{path}: thiếu cột {sorted(missing)}')
            for line, raw in enumerate(reader, 2):
                try:
                    row = {k: raw[k].strip() for k in required}
                    if row['split'] != expected_split:
                        raise ValueError(f'cần split={expected_split}')
                    row['seed'] = int(row['seed'])
                    factor = row['factors']
                    row['factors'] = None if factor.lower() in ('', 'none', 'nan', '-') else int(factor)
                    if not row['model'] or (row['factors'] is not None and row['factors'] <= 0):
                        raise ValueError('model hoặc factors không hợp lệ')
                    if row['model'] in ('mf', 'cornac_mf') and row['factors'] is None:
                        raise ValueError('MF cần factors; không được gộp các k')
                    for key in METRICS:
                        row[key] = float(row[key])
                        if not math.isfinite(row[key]) or row[key] < 0:
                            raise ValueError(f'{key} phải hữu hạn và không âm')
                    if row['recall@10'] > 1 or row['ndcg@10'] > 1:
                        raise ValueError('metric phải thuộc [0,1]')
                    for key in COUNTS:
                        row[key] = int(row[key])
                        if row[key] < 0:
                            raise ValueError(f'{key} phải không âm')
                    if row['n_test_raw'] <= 0 or row['evaluated_users'] <= 0:
                        raise ValueError('test rỗng hoặc không có user được đánh giá')
                    if row['n_test_raw'] != row['n_test_kept'] + row['n_unknown_dropped']:
                        raise ValueError('n_test_raw != n_test_kept + n_unknown_dropped')
                    key = (row['split'], row['model'], row['factors'], row['seed'])
                    if key in keys:
                        raise ValueError(f'trùng lượt chạy {key}')
                    keys.add(key)
                    rows.append(row)
                except (ValueError, TypeError, AttributeError) as error:
                    raise ValueError(f'{path}, dòng {line}: {error}') from error
    configs = {(r['model'], r['factors']) for r in rows}
    if not configs:
        raise ValueError('CSV không có dữ liệu')
    for split in SPLITS:
        for model, factor in configs:
            actual = {r['seed'] for r in rows if (r['split'], r['model'], r['factors']) == (split, model, factor)}
            if actual != set(seeds):
                raise ValueError(f'{split}/{model}/{factor}: seed={sorted(actual)}, cần {sorted(seeds)}. Hai split phải có cùng cấu hình.')
    # Diagnostics thuộc split/seed, không đếm lặp theo số model hay k.
    diagnostics = {}
    for row in rows:
        key = (row['split'], row['seed'])
        value = tuple(row[c] for c in COUNTS)
        if key in diagnostics and diagnostics[key] != value:
            raise ValueError(f'Diagnostics không nhất quán giữa model tại {key}')
        diagnostics[key] = value
    order = {'popularity': 0, 'itemknn': 1, 'mf': 2, 'cornac_mf': 3}
    configs = sorted(configs, key=lambda c: (order.get(c[0], 9), c[0], c[1] or 0))
    return rows, configs, diagnostics


def _stats(values):
    return mean(values), stdev(values)


def _label(config):
    model, factor = config
    name = NAMES.get(model, model)
    return name if factor is None else f'{name}\nk={factor}'


def _save(fig, directory, name):
    for ext in ('png', 'pdf'):
        fig.savefig(directory / f'{name}.{ext}', bbox_inches='tight', facecolor='white')
    plt.close(fig)


def _plot(rows, configs, diagnostics, output, seeds):
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'savefig.dpi': 300, 'pdf.fonttype': 42})
    groups = defaultdict(list)
    for row in rows:
        groups[(row['split'], row['model'], row['factors'])].append(row)
    x = np.arange(len(configs))
    width = max(12, 1.65 * len(configs))
    summary = []
    for split in SPLITS:
        for model, factor in configs:
            record = {'split': split, 'model': model, 'factors': factor, 'n_seeds': len(seeds)}
            for metric in METRICS:
                avg, sd = _stats([r[metric] for r in groups[(split, model, factor)]])
                record[metric + '_mean'], record[metric + '_sd'] = avg, sd
            summary.append(record)

    for filename, metrics, titles in (
        ('model_split_quality', METRICS[:2], ('Recall@10', 'NDCG@10')),
        ('model_split_runtime', METRICS[2:], ('Fit time', 'Evaluation time')),
    ):
        fig, axes = plt.subplots(1, 2, figsize=(width, 4.8), layout='constrained')
        for ax, metric, title in zip(axes, metrics, titles):
            all_stats = [_stats([r[metric] for r in groups[(s, *c)]]) for s in SPLITS for c in configs]
            use_log = metric == 'train_s' and all(avg - sd > 0 for avg, sd in all_stats)
            for split, color, offset in zip(SPLITS, COLORS, (-0.19, 0.19)):
                values = [_stats([r[metric] for r in groups[(split, *c)]]) for c in configs]
                avgs, sds = zip(*values)
                bars = ax.bar(x + offset, avgs, width=.36, yerr=sds, capsize=3, color=color, label=split.title(), error_kw={'linewidth': .9})
                for bar, avg, sd in zip(bars, avgs, sds):
                    text = f'{avg:.4f}' if metric in METRICS[:2] else f'{avg:.3g}'
                    ax.annotate(text, (bar.get_x() + bar.get_width()/2, avg + sd), xytext=(0, 4), textcoords='offset points', ha='center', fontsize=7, rotation=90)
            maximum = max(avg + sd for avg, sd in all_stats)
            if use_log:
                ax.set_yscale('log')
                ax.set_ylim(min(avg - sd for avg, sd in all_stats) / 2, maximum * 8)
                title += ' — log scale'
            else:
                ax.set_ylim(0, max(maximum * 1.33, .01))
                if metric == 'train_s':
                    print('Lưu ý: dùng fit time tuyến tính vì có mean − SD <= 0.')
            ax.set_title(title)
            ax.set_ylabel('Score (mean ± sample SD)' if metric in METRICS[:2] else 'Seconds (mean ± sample SD)')
            ax.set_xticks(x, [_label(c) for c in configs], rotation=35, ha='right', fontsize=8)
            ax.grid(axis='y', alpha=.22)
            ax.set_axisbelow(True)
            ax.legend(frameon=False, fontsize=9)
        fig.supxlabel(f'{len(seeds)} seeds; error bars = sample SD, not confidence intervals', fontsize=9)
        _save(fig, output, filename)

    # Mỗi split/seed chỉ xuất hiện một lần trong bảng và biểu đồ diagnostics.
    records = []
    for split in SPLITS:
        for seed in seeds:
            row = dict(zip(COUNTS, diagnostics[(split, seed)]))
            records.append({'split': split, 'seed': seed, **row,
                            'unknown_percent': 100 * row['n_unknown_dropped'] / row['n_test_raw']})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout='constrained')
    for ax, key, title, unit in zip(axes, ('unknown_percent', 'evaluated_users'), ('Unknown interactions removed', 'Evaluated users'), ('Percent of raw test interactions', 'Number of users')):
        for i, (split, color) in enumerate(zip(SPLITS, COLORS)):
            values = [r[key] for r in records if r['split'] == split]
            avg, sd = _stats(values)
            ax.bar(i, avg, yerr=sd, capsize=5, width=.52, color=color)
            ax.scatter(np.linspace(i-.12, i+.12, len(values)), values, s=22, color='#333333', zorder=3)
            ax.annotate(f'{avg:.2f}', (i, avg+sd), xytext=(0, 8), textcoords='offset points', ha='center')
        ax.set_xticks([0, 1], ['Stratified', 'Temporal'])
        ax.set(title=title, ylabel=unit)
        upper = max(mean([r[key] for r in records if r['split'] == split]) + stdev([r[key] for r in records if r['split'] == split]) for split in SPLITS)
        ax.set_ylim(0, max(upper * 1.25, max(r[key] for r in records) * 1.18, 1.0))
        ax.grid(axis='y', alpha=.22)
        ax.set_axisbelow(True)
    fig.supxlabel('Bars: mean ± sample SD; dots: individual seeds (not repeated per model)', fontsize=9)
    _save(fig, output, 'model_split_diagnostics')
    for name, data in (('model_split_summary.csv', summary), ('split_diagnostics.csv', records)):
        with (output / name).open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)


def main(argv=None):
    """Đọc hai CSV chi tiết và xuất hình cho report.

    Parameters
    ----------
    argv : list of str, optional
        Tham số dòng lệnh; mặc định đọc sys.argv.

    Returns
    -------
    None
        Ghi ba hình PNG/PDF và hai bảng tổng hợp vào thư mục output.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stratified', type=Path, required=True)
    parser.add_argument('--temporal', type=Path, required=True)
    parser.add_argument('--seeds', nargs='+', type=int, default=[1, 42, 3005])
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'report' / 'experiment_report' / 'figures' / 'v2')
    args = parser.parse_args(argv)
    if len(set(args.seeds)) != len(args.seeds) or len(args.seeds) < 2:
        parser.error('Cần ít nhất hai seed khác nhau để tính sample SD.')
    paths = [args.stratified, args.temporal]
    try:
        rows, configs, diagnostics = _load(paths, args.seeds)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    args.output.mkdir(parents=True, exist_ok=True)
    _plot(rows, configs, diagnostics, args.output, args.seeds)
    manifest = {'inputs': [{'path': str(p.resolve()), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths],
                'seeds': args.seeds, 'sd': 'sample standard deviation (ddof=1)',
                'notes': ['CSV không chứng minh các lượt chạy có cùng máy và hyperparameter. Người chạy cần xác nhận.',
                          'factors rỗng của ItemKNN không biểu thị số láng giềng; đối chiếu cấu hình thực nghiệm.',
                          'rank_s đo ranking_eval, gồm ranking và tính metric.']}
    (args.output / 'plot_inputs.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Đã xuất 3 hình PNG/PDF, summary CSV, diagnostics CSV và manifest tại:', args.output.resolve())


if __name__ == '__main__':
    main()
