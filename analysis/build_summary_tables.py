#!/usr/bin/env python3
"""Generate summary performance tables from analysis/config.json.

Computes exact benchmark summary metrics directly from the JSONL datasets
referenced in analysis/config.json, matching the filtering and geometric mean
conventions in build_charts_lib.py (USE_NEW_ANALYSIS_STYLE = True):
  - Filters out benchmarks with identical compiled binary hashes.
  - Deduplicates repeated (bench[, procs], config) rows keeping the last entry.
  - Computes per-benchmark ratio as mean(test) / mean(base).
  - Reports relative change as (ratio - 1) * 100% (< 0% speedup, > 0% regression).

Supports emitting CSV, Markdown, or LaTeX (booktabs) tables.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")
DEFAULT_DATA_DIR = os.path.join(SCRIPT_DIR, "data")

ALLOWABLE_BASELINES = {"mlton-baseline", "mpl-baseline", "mpl-tuple-baseline"}

SUITE_TOTAL_BENCHMARKS = {
    "mlton": 45,
    "parallel_bench": 34,
}

SUITE_DISPLAY_NAME = {
    "mlton": "mlton",
    "parallel_bench": "parallel-ml-bench",
}


@dataclass(frozen=True)
class RunSummary:
    compiler: str
    suite: str
    mode: str
    setting: str
    impacted: int
    total: int
    is_multicore: bool
    # Single-core: geomean_best == geomean_worst, core counts are None
    geomean_best_pct: float
    geomean_best_cores: Optional[int]
    geomean_worst_pct: float
    geomean_worst_cores: Optional[int]
    best_win_pct: float
    best_win_bench: str
    best_win_cores: Optional[int]
    worst_reg_pct: float
    worst_reg_bench: str
    worst_reg_cores: Optional[int]


def _mean(val: Any) -> float:
    if isinstance(val, list):
        if not val:
            raise ValueError("Cannot take mean of empty list")
        return sum(float(x) for x in val) / len(val)
    return float(val)


def _geomean_pct(ratios: Iterable[float]) -> float:
    vals = [r for r in ratios if r is not None and r > 0]
    if not vals:
        raise ValueError("Cannot compute geomean of empty ratio sequence")
    return (math.exp(sum(math.log(r) for r in vals) / len(vals)) - 1.0) * 100.0


def _load_jsonl(data_dir: str, filename: str) -> List[Dict[str, Any]]:
    path = os.path.join(data_dir, filename)
    rows: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _infer_parallel_configs(rows: List[Dict[str, Any]]) -> Tuple[str, str]:
    configs = {r["config"] for r in rows if r.get("config") is not None}
    baselines = [c for c in configs if c in ALLOWABLE_BASELINES]
    if len(baselines) != 1:
        raise ValueError(
            f"Expected 1 baseline in {ALLOWABLE_BASELINES}, found {baselines} among {configs}"
        )
    base_key = baselines[0]
    test_keys = [c for c in configs if c != base_key]
    if len(test_keys) != 1:
        raise ValueError(
            f"Expected 1 test config besides {base_key}, found {test_keys}"
        )
    return base_key, test_keys[0]


def summarize_mlton_suite(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    setting: str,
    abbrevs: Tuple[str, str] = ("MLton0", "MLton1"),
) -> RunSummary:
    rows = _load_jsonl(data_dir, filename)
    checksums: Dict[str, set] = defaultdict(set)
    by_bench: Dict[str, Dict[str, Any]] = defaultdict(dict)
    for r in rows:
        b = r["bench"]
        checksums[b].add(r.get("binaryChecksum"))
        by_bench[b][r["compilerAbbrev"]] = r.get("runTime")

    base_key, test_key = abbrevs
    ratios: List[float] = []
    rel_by_bench: Dict[str, float] = {}
    for b, d in by_bench.items():
        if len(checksums[b]) <= 1:
            continue
        if d.get(base_key) is None or d.get(test_key) is None:
            continue
        ratio = _mean(d[test_key]) / _mean(d[base_key])
        ratios.append(ratio)
        rel_by_bench[b] = (ratio - 1.0) * 100.0

    if not rel_by_bench:
        raise ValueError(f"No impacted benchmarks found in {filename}")

    gm = _geomean_pct(ratios)
    best_b = min(rel_by_bench, key=lambda k: rel_by_bench[k])
    worst_b = max(rel_by_bench, key=lambda k: rel_by_bench[k])
    total = SUITE_TOTAL_BENCHMARKS[suite]

    return RunSummary(
        compiler=compiler,
        suite=SUITE_DISPLAY_NAME[suite],
        mode=mode,
        setting=setting,
        impacted=len(rel_by_bench),
        total=total,
        is_multicore=False,
        geomean_best_pct=gm,
        geomean_best_cores=None,
        geomean_worst_pct=gm,
        geomean_worst_cores=None,
        best_win_pct=rel_by_bench[best_b],
        best_win_bench=best_b,
        best_win_cores=None,
        worst_reg_pct=rel_by_bench[worst_b],
        worst_reg_bench=worst_b,
        worst_reg_cores=None,
    )


def summarize_parallel_bench_singlecore(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    setting: str,
) -> RunSummary:
    rows = _load_jsonl(data_dir, filename)
    base_key, test_key = _infer_parallel_configs(rows)
    rows = [r for r in rows if r.get("config") in (base_key, test_key)]

    checksums: Dict[str, set] = defaultdict(set)
    for r in rows:
        checksums[r["bench"]].add(r.get("binary_md5"))

    # Keep last duplicate per (bench, config)
    by_bench: Dict[str, Dict[str, Any]] = defaultdict(dict)
    for r in rows:
        b = r["bench"]
        if len(checksums[b]) <= 1:
            continue
        by_bench[b][r["config"]] = r.get("test_results_secs")

    ratios: List[float] = []
    rel_by_bench: Dict[str, float] = {}
    for b, d in by_bench.items():
        if d.get(base_key) is None or d.get(test_key) is None:
            continue
        ratio = _mean(d[test_key]) / _mean(d[base_key])
        ratios.append(ratio)
        rel_by_bench[b] = (ratio - 1.0) * 100.0

    if not rel_by_bench:
        raise ValueError(f"No impacted benchmarks found in {filename}")

    gm = _geomean_pct(ratios)
    best_b = min(rel_by_bench, key=lambda k: rel_by_bench[k])
    worst_b = max(rel_by_bench, key=lambda k: rel_by_bench[k])
    total = SUITE_TOTAL_BENCHMARKS[suite]

    return RunSummary(
        compiler=compiler,
        suite=SUITE_DISPLAY_NAME[suite],
        mode=mode,
        setting=setting,
        impacted=len(rel_by_bench),
        total=total,
        is_multicore=False,
        geomean_best_pct=gm,
        geomean_best_cores=None,
        geomean_worst_pct=gm,
        geomean_worst_cores=None,
        best_win_pct=rel_by_bench[best_b],
        best_win_bench=best_b,
        best_win_cores=None,
        worst_reg_pct=rel_by_bench[worst_b],
        worst_reg_bench=worst_b,
        worst_reg_cores=None,
    )


def summarize_parallel_bench_multicore(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    setting: str,
) -> RunSummary:
    rows = _load_jsonl(data_dir, filename)
    checksums: Dict[str, set] = defaultdict(set)
    for r in rows:
        checksums[r["bench"]].add(r.get("binary_md5"))

    filtered = [r for r in rows if len(checksums[r["bench"]]) > 1]
    if not filtered:
        raise ValueError(f"No impacted benchmarks found in {filename}")

    base_key, test_key = _infer_parallel_configs(filtered)
    filtered = [r for r in filtered if r.get("config") in (base_key, test_key)]

    # Keep last duplicate per (bench, procs, config)
    by_bp: Dict[Tuple[str, int], Dict[str, Any]] = defaultdict(dict)
    for r in filtered:
        by_bp[(r["bench"], int(r["procs"]))][r["config"]] = r.get("test_results_secs")

    ratios_by_proc: Dict[int, List[float]] = defaultdict(list)
    all_points: List[Tuple[float, str, int]] = []
    impacted_benches: set = set()

    for (b, procs), d in by_bp.items():
        if d.get(base_key) is None or d.get(test_key) is None:
            continue
        ratio = _mean(d[test_key]) / _mean(d[base_key])
        rel = (ratio - 1.0) * 100.0
        ratios_by_proc[procs].append(ratio)
        all_points.append((rel, b, procs))
        impacted_benches.add(b)

    if not all_points:
        raise ValueError(f"No matching benchmark runs found in {filename}")

    gm_by_proc = {p: _geomean_pct(rats) for p, rats in ratios_by_proc.items()}
    best_gm_p = min(gm_by_proc, key=lambda p: gm_by_proc[p])
    worst_gm_p = max(gm_by_proc, key=lambda p: gm_by_proc[p])
    best_pt = min(all_points, key=lambda x: x[0])
    worst_pt = max(all_points, key=lambda x: x[0])
    total = SUITE_TOTAL_BENCHMARKS[suite]

    return RunSummary(
        compiler=compiler,
        suite=SUITE_DISPLAY_NAME[suite],
        mode=mode,
        setting=setting,
        impacted=len(impacted_benches),
        total=total,
        is_multicore=True,
        geomean_best_pct=gm_by_proc[best_gm_p],
        geomean_best_cores=best_gm_p,
        geomean_worst_pct=gm_by_proc[worst_gm_p],
        geomean_worst_cores=worst_gm_p,
        best_win_pct=best_pt[0],
        best_win_bench=best_pt[1],
        best_win_cores=best_pt[2],
        worst_reg_pct=worst_pt[0],
        worst_reg_bench=worst_pt[1],
        worst_reg_cores=worst_pt[2],
    )


def build_preflatten_rows(
    config: Dict[str, Any], data_dir: str
) -> List[RunSummary]:
    """Build the 12-row PreFlatten summary table (default vs chunkify_one)."""
    spec = [
        # (config_section, config_key, summarizer, compiler, suite, mode, setting)
        ("mlton_benchmarks_mlton_vs_mlton", "tuple", summarize_mlton_suite, "MLton", "mlton", "tuple", "default"),
        ("mlton_benchmarks_mlton_vs_mlton", "tuple_chunkify_one", summarize_mlton_suite, "MLton", "mlton", "tuple", "chunkify_one"),
        ("mlton_benchmarks_mlton_vs_mlton", "con", summarize_mlton_suite, "MLton", "mlton", "con", "default"),
        ("mlton_benchmarks_mlton_vs_mlton", "con_chunkify_one", summarize_mlton_suite, "MLton", "mlton", "con", "chunkify_one"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "tuple", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "tuple", "default"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "tuple_chunkify_one", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "tuple", "chunkify_one"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "con", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "con", "default"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "con_chunkify_one", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "con", "chunkify_one"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "tuple", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "tuple", "default"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "tuple_chunkify_one", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "tuple", "chunkify_one"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "con", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "con", "default"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "con_chunkify_one", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "con", "chunkify_one"),
    ]

    summaries: List[RunSummary] = []
    for section, key, fn, compiler, suite, mode, setting in spec:
        fname = config[section][key]
        summaries.append(
            fn(
                data_dir,
                fname,
                compiler=compiler,
                suite=suite,
                mode=mode,
                setting=setting,
            )
        )
    return summaries


def build_shallowflatten_rows(
    config: Dict[str, Any], data_dir: str
) -> List[RunSummary]:
    """Build the ShallowFlatten summary table (aos vs soa; default vs sync_gc)."""
    spec = [
        # (config_section, config_key, summarizer, compiler, suite, mode, setting)
        ("mlton_benchmarks_mlton_vs_mlton", "aos", summarize_mlton_suite, "MLton", "mlton", "aos", "default"),
        ("mlton_benchmarks_mlton_vs_mlton", "soa", summarize_mlton_suite, "MLton", "mlton", "soa", "default"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "aos", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "aos", "default"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "soa", summarize_parallel_bench_singlecore, "MLton", "parallel_bench", "soa", "default"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "aos", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "aos", "default"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "aos_sync_gc", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "aos", "sync_gc"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "soa", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "soa", "default"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "soa_sync_gc", summarize_parallel_bench_multicore, "MPL", "parallel_bench", "soa", "sync_gc"),
    ]

    summaries: List[RunSummary] = []
    for section, key, fn, compiler, suite, mode, setting in spec:
        fname = config[section][key]
        summaries.append(
            fn(
                data_dir,
                fname,
                compiler=compiler,
                suite=suite,
                mode=mode,
                setting=setting,
            )
        )
    return summaries


def _fmt_pct(val: float, precision: int) -> str:
    return f"{val:+.{precision}f}%"


def _fmt_geomean_plain(row: RunSummary, precision: int) -> str:
    if not row.is_multicore:
        return _fmt_pct(row.geomean_best_pct, precision)
    return (
        f"{_fmt_pct(row.geomean_best_pct, precision)} (@{row.geomean_best_cores}c)"
        f" to "
        f"{_fmt_pct(row.geomean_worst_pct, precision)} (@{row.geomean_worst_cores}c)"
    )


def _fmt_extremum_plain(
    pct: float, bench: str, cores: Optional[int], precision: int
) -> str:
    if cores is None:
        return f"{_fmt_pct(pct, precision)} ({bench})"
    return f"{_fmt_pct(pct, precision)} ({bench} @{cores}c)"


def _latex_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("%", "\\%")
        .replace("&", "\\&")
        .replace("#", "\\#")
    )


def _fmt_pct_latex(val: float, precision: int) -> str:
    return f"{val:+.{precision}f}\\%"


def _fmt_geomean_latex(row: RunSummary, precision: int) -> str:
    if not row.is_multicore:
        return _fmt_pct_latex(row.geomean_best_pct, precision)
    return (
        f"{_fmt_pct_latex(row.geomean_best_pct, precision)} ({row.geomean_best_cores}c)"
        f" -- "
        f"{_fmt_pct_latex(row.geomean_worst_pct, precision)} ({row.geomean_worst_cores}c)"
    )


def _fmt_extremum_latex(
    pct: float, bench: str, cores: Optional[int], precision: int
) -> str:
    b = f"\\texttt{{{_latex_escape(bench)}}}"
    if cores is None:
        return f"{_fmt_pct_latex(pct, precision)} ({b})"
    return f"{_fmt_pct_latex(pct, precision)} ({b}, {cores}c)"


def render_csv(rows: Sequence[RunSummary], precision: int = 2) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "Compiler",
            "Suite",
            "Mode",
            "Setting",
            "Impacted",
            "Geomean (%)",
            "Best Win (%)",
            "Worst Regression (%)",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.compiler,
                r.suite,
                r.mode,
                r.setting,
                f"{r.impacted}/{r.total}",
                _fmt_geomean_plain(r, precision),
                _fmt_extremum_plain(r.best_win_pct, r.best_win_bench, r.best_win_cores, precision),
                _fmt_extremum_plain(r.worst_reg_pct, r.worst_reg_bench, r.worst_reg_cores, precision),
            ]
        )
    return buf.getvalue()


def render_markdown(rows: Sequence[RunSummary], precision: int = 2) -> str:
    lines = [
        "| Compiler | Suite | Mode | Setting | Impacted | Geomean $\\Delta\\%$ | Best Win $\\Delta\\%$ | Worst Regression $\\Delta\\%$ |",
        "| :--- | :--- | :---: | :--- | :---: | :--- | :--- | :--- |",
    ]
    for r in rows:
        setting_md = f"`{r.setting}`" if r.setting != "default" else r.setting
        best_bench = f"`{r.best_win_bench}`"
        worst_bench = f"`{r.worst_reg_bench}`"
        best_str = (
            f"{_fmt_pct(r.best_win_pct, precision)} ({best_bench})"
            if r.best_win_cores is None
            else f"{_fmt_pct(r.best_win_pct, precision)} ({best_bench} @ {r.best_win_cores}c)"
        )
        worst_str = (
            f"{_fmt_pct(r.worst_reg_pct, precision)} ({worst_bench})"
            if r.worst_reg_cores is None
            else f"{_fmt_pct(r.worst_reg_pct, precision)} ({worst_bench} @ {r.worst_reg_cores}c)"
        )
        lines.append(
            f"| {r.compiler} | `{r.suite}` | `{r.mode}` | {setting_md} "
            f"| {r.impacted}/{r.total} | {_fmt_geomean_plain(r, precision)} "
            f"| {best_str} | {worst_str} |"
        )
    return "\n".join(lines) + "\n"


def render_latex(
    rows: Sequence[RunSummary],
    *,
    caption: str,
    label: str,
    precision: int = 2,
) -> str:
    lines = [
        "\\begin{table}[htbp]",
        "  \\centering",
        "  \\footnotesize",
        f"  \\caption{{{caption}}}",
        f"  \\label{{{label}}}",
        "  \\resizebox{\\textwidth}{!}{%",
        "  \\begin{tabular}{llllclll}",
        "    \\toprule",
        "    \\textbf{Compiler} & \\textbf{Suite} & \\textbf{Mode} & \\textbf{Setting} & \\textbf{Impacted} & \\textbf{Geomean $\\Delta\\%$} & \\textbf{Best Win $\\Delta\\%$} & \\textbf{Worst Regression $\\Delta\\%$} \\\\",
        "    \\midrule",
    ]

    prev_group: Optional[Tuple[str, str]] = None
    for r in rows:
        group = (r.compiler, r.suite)
        if prev_group is not None and group != prev_group:
            lines.append("    \\midrule")
        prev_group = group

        setting_tex = (
            f"\\texttt{{{_latex_escape(r.setting)}}}"
            if r.setting != "default"
            else _latex_escape(r.setting)
        )
        lines.append(
            "    "
            + " & ".join(
                [
                    _latex_escape(r.compiler),
                    f"\\texttt{{{_latex_escape(r.suite)}}}",
                    f"\\texttt{{{_latex_escape(r.mode)}}}",
                    setting_tex,
                    f"{r.impacted}/{r.total}",
                    _fmt_geomean_latex(r, precision),
                    _fmt_extremum_latex(
                        r.best_win_pct, r.best_win_bench, r.best_win_cores, precision
                    ),
                    _fmt_extremum_latex(
                        r.worst_reg_pct, r.worst_reg_bench, r.worst_reg_cores, precision
                    ),
                ]
            )
            + " \\\\"
        )

    lines.extend(
        [
            "    \\bottomrule",
            "  \\end{tabular}%",
            "  }",
            "\\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


TABLE_BUILDERS: Dict[str, Tuple[Callable[[Dict[str, Any], str], List[RunSummary]], str, str]] = {
    "preflatten": (
        build_preflatten_rows,
        "Summary of \\texttt{PreFlatten} run-time results ($(\\text{test}/\\text{base} - 1) \\times 100\\%$; negative is faster). For MPL, Geomean shows the range from best to worst core count across $\\{1, 2, 4, 8, 16, 32, 64, 80, 128, 160\\}$ cores.",
        "tab:summary_preflatten",
    ),
    "shallowflatten": (
        build_shallowflatten_rows,
        "Summary of \\texttt{ShallowFlatten} run-time results ($(\\text{test}/\\text{base} - 1) \\times 100\\%$; negative is faster). For MPL, Geomean shows the range from best to worst core count across $\\{1, 2, 4, 8, 16, 32, 64, 80, 128, 160\\}$ cores.",
        "tab:summary_shallowflatten",
    ),
}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit summary performance tables from analysis/config.json."
    )
    parser.add_argument(
        "--table",
        choices=sorted(TABLE_BUILDERS.keys()),
        default="preflatten",
        help="Which summary table to generate (default: preflatten).",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "markdown", "latex"),
        default="csv",
        help="Output format (default: csv).",
    )
    parser.add_argument(
        "--precision",
        type=int,
        default=2,
        help="Number of decimal places for percentages (default: 2).",
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_PATH,
        help=f"Path to config.json (default: {DEFAULT_CONFIG_PATH}).",
    )
    parser.add_argument(
        "--data-dir",
        default=DEFAULT_DATA_DIR,
        help=f"Path to data directory (default: {DEFAULT_DATA_DIR}).",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output file path (defaults to stdout).",
    )
    args = parser.parse_args(argv)

    with open(args.config, "r", encoding="utf-8") as fh:
        config = json.load(fh)

    builder, caption, label = TABLE_BUILDERS[args.table]
    rows = builder(config, args.data_dir)

    if args.format == "csv":
        out = render_csv(rows, precision=args.precision)
    elif args.format == "markdown":
        out = render_markdown(rows, precision=args.precision)
    elif args.format == "latex":
        out = render_latex(rows, caption=caption, label=label, precision=args.precision)
    else:
        raise AssertionError(f"Unhandled format: {args.format}")

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(out)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
