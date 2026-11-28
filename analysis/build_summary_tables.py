#!/usr/bin/env python3
"""Generate summary performance tables from analysis/config.json.

Computes exact benchmark summary metrics directly from the JSONL datasets
referenced in analysis/config.json, matching the filtering, geometric mean,
and bootstrap confidence interval conventions in build_charts_lib.py
(USE_NEW_ANALYSIS_STYLE = True):
  - Filters out benchmarks with identical compiled binary hashes.
  - Deduplicates repeated (bench[, procs], config) rows keeping the last entry.
  - Computes per-benchmark ratio as mean(test) / mean(base).
  - Reports relative change as (ratio - 1) * 100% (< 0% speedup, > 0% regression).
  - Computes 95% non-parametric bootstrap CIs (10,000 resamples) for
    parallel-ml-bench point estimates and per-core-count geometric means.

Supports emitting CSV, Markdown, or LaTeX (booktabs) tables for:
  - impacted:       Count of benchmarks with modified binaries across passes
  - preflatten:     PreFlatten run-time summary (tuple vs con; default vs chunkify_one)
  - shallowflatten: ShallowFlatten run-time summary (aos vs soa; default vs sync_gc)
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import random
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import numpy as np
except ImportError:  # pragma: no cover - stdlib fallback
    np = None  # type: ignore[assignment]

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

CI = Tuple[float, float]


@dataclass(frozen=True)
class RunSummary:
    compiler: str
    suite: str
    mode: str
    configuration: str
    impacted: int
    total: int
    is_multicore: bool
    # Single-core: geomean_best == geomean_worst, core counts are None
    geomean_best_pct: float
    geomean_best_cores: Optional[int]
    geomean_best_ci: Optional[CI]
    geomean_worst_pct: float
    geomean_worst_cores: Optional[int]
    geomean_worst_ci: Optional[CI]
    best_win_pct: float
    best_win_bench: str
    best_win_cores: Optional[int]
    best_win_ci: Optional[CI]
    worst_reg_pct: float
    worst_reg_bench: str
    worst_reg_cores: Optional[int]
    worst_reg_ci: Optional[CI]


@dataclass(frozen=True)
class ImpactedRow:
    compiler: str
    suite: str
    total: int
    tuple_count: int
    con_count: int
    con_has_note: bool
    aos_count: int
    soa_count: int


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


def _percentile_sorted(sorted_vals: Sequence[float], pct: float) -> float:
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    pos = (pct / 100.0) * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _bootstrap_point_ci(
    test_trials: Any,
    base_trials: Any,
    *,
    n_bootstraps: int = 10000,
    ci: float = 0.95,
    seed: int = 42,
) -> Optional[CI]:
    if not isinstance(test_trials, list) or not isinstance(base_trials, list):
        return None
    if len(test_trials) <= 1 or len(base_trials) <= 1:
        return None

    alpha_lo = (1.0 - ci) / 2.0 * 100.0
    alpha_hi = 100.0 - alpha_lo

    if np is not None:
        t = np.asarray(test_trials, dtype=float)
        b = np.asarray(base_trials, dtype=float)
        rng = np.random.default_rng(seed)
        bt = rng.choice(t, size=(n_bootstraps, len(t)), replace=True).mean(axis=1)
        bb = rng.choice(b, size=(n_bootstraps, len(b)), replace=True).mean(axis=1)
        rel = (bt / bb - 1.0) * 100.0
        return float(np.percentile(rel, alpha_lo)), float(np.percentile(rel, alpha_hi))

    t_vals = [float(x) for x in test_trials]
    b_vals = [float(x) for x in base_trials]
    nt, nb = len(t_vals), len(b_vals)
    rng = random.Random(seed)
    rels = []
    for _ in range(n_bootstraps):
        mt = sum(t_vals[rng.randrange(nt)] for _ in range(nt)) / nt
        mb = sum(b_vals[rng.randrange(nb)] for _ in range(nb)) / nb
        rels.append((mt / mb - 1.0) * 100.0)
    rels.sort()
    return _percentile_sorted(rels, alpha_lo), _percentile_sorted(rels, alpha_hi)


def _bootstrap_geomean_ci(
    bench_pairs: Sequence[Tuple[Any, Any]],
    *,
    n_bootstraps: int = 10000,
    ci: float = 0.95,
    seed: int = 42,
) -> Optional[CI]:
    """Within-benchmark trial bootstrap for the geometric mean across benchmarks."""
    if not bench_pairs:
        return None
    for t_trials, b_trials in bench_pairs:
        if (
            not isinstance(t_trials, list)
            or not isinstance(b_trials, list)
            or len(t_trials) <= 1
            or len(b_trials) <= 1
        ):
            return None

    alpha_lo = (1.0 - ci) / 2.0 * 100.0
    alpha_hi = 100.0 - alpha_lo
    n_benches = len(bench_pairs)

    if np is not None:
        rng = np.random.default_rng(seed)
        log_sum = np.zeros(n_bootstraps, dtype=float)
        for t_trials, b_trials in bench_pairs:
            t = np.asarray(t_trials, dtype=float)
            b = np.asarray(b_trials, dtype=float)
            bt = rng.choice(t, size=(n_bootstraps, len(t)), replace=True).mean(axis=1)
            bb = rng.choice(b, size=(n_bootstraps, len(b)), replace=True).mean(axis=1)
            log_sum += np.log(bt / bb)
        gm_rel = (np.exp(log_sum / n_benches) - 1.0) * 100.0
        return (
            float(np.percentile(gm_rel, alpha_lo)),
            float(np.percentile(gm_rel, alpha_hi)),
        )

    rng = random.Random(seed)
    log_sums = [0.0] * n_bootstraps
    for t_trials, b_trials in bench_pairs:
        t_vals = [float(x) for x in t_trials]
        b_vals = [float(x) for x in b_trials]
        nt, nb = len(t_vals), len(b_vals)
        for i in range(n_bootstraps):
            mt = sum(t_vals[rng.randrange(nt)] for _ in range(nt)) / nt
            mb = sum(b_vals[rng.randrange(nb)] for _ in range(nb)) / nb
            log_sums[i] += math.log(mt / mb)
    gm_rels = sorted((math.exp(s / n_benches) - 1.0) * 100.0 for s in log_sums)
    return _percentile_sorted(gm_rels, alpha_lo), _percentile_sorted(gm_rels, alpha_hi)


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


def _count_differing_binaries(data_dir: str, filename: str, suite: str) -> int:
    rows = _load_jsonl(data_dir, filename)
    hash_field = "binaryChecksum" if suite == "mlton" else "binary_md5"
    checksums: Dict[str, set] = defaultdict(set)
    for r in rows:
        checksums[r["bench"]].add(r.get(hash_field))
    return sum(1 for hashes in checksums.values() if len(hashes) > 1)


def summarize_mlton_suite(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    configuration: str,
    compute_ci: bool = True,
    n_bootstraps: int = 10000,
    seed: int = 42,
    abbrevs: Tuple[str, str] = ("MLton0", "MLton1"),
) -> RunSummary:
    del compute_ci, n_bootstraps, seed  # mlton suite has single aggregate run times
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
        configuration=configuration,
        impacted=len(rel_by_bench),
        total=total,
        is_multicore=False,
        geomean_best_pct=gm,
        geomean_best_cores=None,
        geomean_best_ci=None,
        geomean_worst_pct=gm,
        geomean_worst_cores=None,
        geomean_worst_ci=None,
        best_win_pct=rel_by_bench[best_b],
        best_win_bench=best_b,
        best_win_cores=None,
        best_win_ci=None,
        worst_reg_pct=rel_by_bench[worst_b],
        worst_reg_bench=worst_b,
        worst_reg_cores=None,
        worst_reg_ci=None,
    )


def summarize_parallel_bench_singlecore(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    configuration: str,
    compute_ci: bool = True,
    n_bootstraps: int = 10000,
    seed: int = 42,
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
    pairs: List[Tuple[Any, Any]] = []
    rel_by_bench: Dict[str, float] = {}
    for b in sorted(by_bench):
        d = by_bench[b]
        if d.get(base_key) is None or d.get(test_key) is None:
            continue
        ratio = _mean(d[test_key]) / _mean(d[base_key])
        ratios.append(ratio)
        pairs.append((d[test_key], d[base_key]))
        rel_by_bench[b] = (ratio - 1.0) * 100.0

    if not rel_by_bench:
        raise ValueError(f"No impacted benchmarks found in {filename}")

    gm = _geomean_pct(ratios)
    best_b = min(rel_by_bench, key=lambda k: rel_by_bench[k])
    worst_b = max(rel_by_bench, key=lambda k: rel_by_bench[k])
    total = SUITE_TOTAL_BENCHMARKS[suite]

    gm_ci = (
        _bootstrap_geomean_ci(pairs, n_bootstraps=n_bootstraps, seed=seed)
        if compute_ci
        else None
    )
    best_ci = (
        _bootstrap_point_ci(
            by_bench[best_b][test_key],
            by_bench[best_b][base_key],
            n_bootstraps=n_bootstraps,
            seed=seed,
        )
        if compute_ci
        else None
    )
    worst_ci = (
        _bootstrap_point_ci(
            by_bench[worst_b][test_key],
            by_bench[worst_b][base_key],
            n_bootstraps=n_bootstraps,
            seed=seed,
        )
        if compute_ci
        else None
    )

    return RunSummary(
        compiler=compiler,
        suite=SUITE_DISPLAY_NAME[suite],
        mode=mode,
        configuration=configuration,
        impacted=len(rel_by_bench),
        total=total,
        is_multicore=False,
        geomean_best_pct=gm,
        geomean_best_cores=None,
        geomean_best_ci=gm_ci,
        geomean_worst_pct=gm,
        geomean_worst_cores=None,
        geomean_worst_ci=gm_ci,
        best_win_pct=rel_by_bench[best_b],
        best_win_bench=best_b,
        best_win_cores=None,
        best_win_ci=best_ci,
        worst_reg_pct=rel_by_bench[worst_b],
        worst_reg_bench=worst_b,
        worst_reg_cores=None,
        worst_reg_ci=worst_ci,
    )


def summarize_parallel_bench_multicore(
    data_dir: str,
    filename: str,
    *,
    compiler: str,
    suite: str,
    mode: str,
    configuration: str,
    compute_ci: bool = True,
    n_bootstraps: int = 10000,
    seed: int = 42,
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
    pairs_by_proc: Dict[int, List[Tuple[Any, Any]]] = defaultdict(list)
    all_points: List[Tuple[float, str, int, Any, Any]] = []
    impacted_benches: set = set()

    for b, procs in sorted(by_bp):
        d = by_bp[(b, procs)]
        if d.get(base_key) is None or d.get(test_key) is None:
            continue
        ratio = _mean(d[test_key]) / _mean(d[base_key])
        rel = (ratio - 1.0) * 100.0
        ratios_by_proc[procs].append(ratio)
        pairs_by_proc[procs].append((d[test_key], d[base_key]))
        all_points.append((rel, b, procs, d[test_key], d[base_key]))
        impacted_benches.add(b)

    if not all_points:
        raise ValueError(f"No matching benchmark runs found in {filename}")

    gm_by_proc = {p: _geomean_pct(rats) for p, rats in ratios_by_proc.items()}
    best_gm_p = min(gm_by_proc, key=lambda p: gm_by_proc[p])
    worst_gm_p = max(gm_by_proc, key=lambda p: gm_by_proc[p])
    best_pt = min(all_points, key=lambda x: x[0])
    worst_pt = max(all_points, key=lambda x: x[0])
    total = SUITE_TOTAL_BENCHMARKS[suite]

    gm_best_ci = (
        _bootstrap_geomean_ci(
            pairs_by_proc[best_gm_p], n_bootstraps=n_bootstraps, seed=seed
        )
        if compute_ci
        else None
    )
    gm_worst_ci = (
        _bootstrap_geomean_ci(
            pairs_by_proc[worst_gm_p], n_bootstraps=n_bootstraps, seed=seed
        )
        if compute_ci
        else None
    )
    best_ci = (
        _bootstrap_point_ci(
            best_pt[3], best_pt[4], n_bootstraps=n_bootstraps, seed=seed
        )
        if compute_ci
        else None
    )
    worst_ci = (
        _bootstrap_point_ci(
            worst_pt[3], worst_pt[4], n_bootstraps=n_bootstraps, seed=seed
        )
        if compute_ci
        else None
    )

    return RunSummary(
        compiler=compiler,
        suite=SUITE_DISPLAY_NAME[suite],
        mode=mode,
        configuration=configuration,
        impacted=len(impacted_benches),
        total=total,
        is_multicore=True,
        geomean_best_pct=gm_by_proc[best_gm_p],
        geomean_best_cores=best_gm_p,
        geomean_best_ci=gm_best_ci,
        geomean_worst_pct=gm_by_proc[worst_gm_p],
        geomean_worst_cores=worst_gm_p,
        geomean_worst_ci=gm_worst_ci,
        best_win_pct=best_pt[0],
        best_win_bench=best_pt[1],
        best_win_cores=best_pt[2],
        best_win_ci=best_ci,
        worst_reg_pct=worst_pt[0],
        worst_reg_bench=worst_pt[1],
        worst_reg_cores=worst_pt[2],
        worst_reg_ci=worst_ci,
    )


def build_impacted_rows(config: Dict[str, Any], data_dir: str) -> List[ImpactedRow]:
    """Build the 3-row impacted-benchmarks matrix across compiler/suite and pass mode."""
    spec = [
        ("mlton_benchmarks_mlton_vs_mlton", "MLton", "mlton"),
        ("parallel_bench_benchmarks_mlton_vs_mlton", "MLton", "parallel_bench"),
        ("parallel_bench_benchmarks_mpl_vs_mpl", "MPL", "parallel_bench"),
    ]
    rows: List[ImpactedRow] = []
    for section, compiler, suite in spec:
        sec = config[section]
        t_cnt = _count_differing_binaries(data_dir, sec["tuple"], suite)
        c_cnt = _count_differing_binaries(data_dir, sec["con"], suite)
        a_cnt = _count_differing_binaries(data_dir, sec["aos"], suite)
        s_cnt = _count_differing_binaries(data_dir, sec["soa"], suite)
        # Note when chunkify_one has a modified binary without a recorded run time (lexgen)
        con_note = False
        if suite == "mlton" and "con_chunkify_one" in sec:
            c1 = summarize_mlton_suite(
                data_dir,
                sec["con_chunkify_one"],
                compiler=compiler,
                suite=suite,
                mode="con",
                configuration="chunkify_one",
            )
            con_note = c1.impacted < c_cnt
        rows.append(
            ImpactedRow(
                compiler=compiler,
                suite=SUITE_DISPLAY_NAME[suite],
                total=SUITE_TOTAL_BENCHMARKS[suite],
                tuple_count=t_cnt,
                con_count=c_cnt,
                con_has_note=con_note,
                aos_count=a_cnt,
                soa_count=s_cnt,
            )
        )
    return rows


def build_preflatten_rows(
    config: Dict[str, Any],
    data_dir: str,
    *,
    compute_ci: bool = True,
    n_bootstraps: int = 10000,
    seed: int = 42,
) -> List[RunSummary]:
    """Build the 12-row PreFlatten summary table (default vs chunkify_one)."""
    spec = [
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
    for section, key, fn, compiler, suite, mode, configuration in spec:
        fname = config[section][key]
        summaries.append(
            fn(
                data_dir,
                fname,
                compiler=compiler,
                suite=suite,
                mode=mode,
                configuration=configuration,
                compute_ci=compute_ci,
                n_bootstraps=n_bootstraps,
                seed=seed,
            )
        )
    return summaries


def build_shallowflatten_rows(
    config: Dict[str, Any],
    data_dir: str,
    *,
    compute_ci: bool = True,
    n_bootstraps: int = 10000,
    seed: int = 42,
) -> List[RunSummary]:
    """Build the ShallowFlatten summary table (aos vs soa; default vs sync_gc)."""
    spec = [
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
    for section, key, fn, compiler, suite, mode, configuration in spec:
        fname = config[section][key]
        summaries.append(
            fn(
                data_dir,
                fname,
                compiler=compiler,
                suite=suite,
                mode=mode,
                configuration=configuration,
                compute_ci=compute_ci,
                n_bootstraps=n_bootstraps,
                seed=seed,
            )
        )
    return summaries


def _fmt_pct(val: float, precision: int) -> str:
    return f"{val:+.{precision}f}%"


def _fmt_ci_plain(ci: Optional[CI], precision: int) -> str:
    if ci is None:
        return ""
    return f" [{ci[0]:+.{precision}f}, {ci[1]:+.{precision}f}]"


def _fmt_geomean_plain(row: RunSummary, precision: int, show_ci: bool) -> str:
    if not row.is_multicore:
        ci_s = _fmt_ci_plain(row.geomean_best_ci, precision) if show_ci else ""
        return f"{_fmt_pct(row.geomean_best_pct, precision)}{ci_s}"
    b_ci = _fmt_ci_plain(row.geomean_best_ci, precision) if show_ci else ""
    w_ci = _fmt_ci_plain(row.geomean_worst_ci, precision) if show_ci else ""
    return (
        f"{_fmt_pct(row.geomean_best_pct, precision)}{b_ci} (@{row.geomean_best_cores}c)"
        f" to "
        f"{_fmt_pct(row.geomean_worst_pct, precision)}{w_ci} (@{row.geomean_worst_cores}c)"
    )


def _fmt_extremum_plain(
    pct: float,
    bench: str,
    cores: Optional[int],
    ci: Optional[CI],
    precision: int,
    show_ci: bool,
) -> str:
    ci_s = _fmt_ci_plain(ci, precision) if show_ci else ""
    if cores is None:
        return f"{_fmt_pct(pct, precision)}{ci_s} ({bench})"
    return f"{_fmt_pct(pct, precision)}{ci_s} ({bench} @{cores}c)"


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


def _fmt_ci_latex(ci: Optional[CI], precision: int) -> str:
    if ci is None:
        return ""
    return f" {{\\scriptsize[{ci[0]:+.{precision}f}, {ci[1]:+.{precision}f}]}}"


def _stack_latex(line1: str, line2: str) -> str:
    return f"\\begin{{tabular}}[t]{{@{{}}l@{{}}}}{line1}\\\\[-1pt]{line2}\\end{{tabular}}"


def _fmt_geomean_latex(row: RunSummary, precision: int, show_ci: bool) -> str:
    if not row.is_multicore:
        ci_s = _fmt_ci_latex(row.geomean_best_ci, precision) if show_ci else ""
        return f"{_fmt_pct_latex(row.geomean_best_pct, precision)}{ci_s}"
    b_ci = _fmt_ci_latex(row.geomean_best_ci, precision) if show_ci else ""
    w_ci = _fmt_ci_latex(row.geomean_worst_ci, precision) if show_ci else ""
    line1 = f"{_fmt_pct_latex(row.geomean_best_pct, precision)}{b_ci} ({row.geomean_best_cores}c)"
    line2 = f"to {_fmt_pct_latex(row.geomean_worst_pct, precision)}{w_ci} ({row.geomean_worst_cores}c)"
    if show_ci:
        return _stack_latex(line1, line2)
    return (
        f"{_fmt_pct_latex(row.geomean_best_pct, precision)} ({row.geomean_best_cores}c)"
        f" -- "
        f"{_fmt_pct_latex(row.geomean_worst_pct, precision)} ({row.geomean_worst_cores}c)"
    )


def _fmt_extremum_latex(
    pct: float,
    bench: str,
    cores: Optional[int],
    ci: Optional[CI],
    precision: int,
    show_ci: bool,
) -> str:
    b = f"\\texttt{{{_latex_escape(bench)}}}"
    loc = f"({b})" if cores is None else f"({b}, {cores}c)"
    if show_ci and ci is not None:
        return _stack_latex(
            f"{_fmt_pct_latex(pct, precision)}{_fmt_ci_latex(ci, precision)}",
            loc,
        )
    if len(bench) >= 14:
        return _stack_latex(_fmt_pct_latex(pct, precision), loc)
    return f"{_fmt_pct_latex(pct, precision)} {loc}"


# ---------------------------------------------------------------------------
# Renderers for `impacted` table
# ---------------------------------------------------------------------------

def render_impacted_csv(rows: Sequence[ImpactedRow]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "Compiler",
            "Suite",
            "PreFlatten (tuple)",
            "PreFlatten (con)",
            "ShallowFlatten (aos)",
            "ShallowFlatten (soa)",
        ]
    )
    for r in rows:
        con_s = f"{r.con_count}/{r.total}" + ("*" if r.con_has_note else "")
        writer.writerow(
            [
                r.compiler,
                r.suite,
                f"{r.tuple_count}/{r.total}",
                con_s,
                f"{r.aos_count}/{r.total}",
                f"{r.soa_count}/{r.total}",
            ]
        )
    return buf.getvalue()


def render_impacted_markdown(rows: Sequence[ImpactedRow]) -> str:
    lines = [
        "| Compiler / Suite | `PreFlatten` (`tuple`) | `PreFlatten` (`con`) | `ShallowFlatten` (`aos`) | `ShallowFlatten` (`soa`) |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        con_s = f"{r.con_count}/{r.total}" + ("\\*" if r.con_has_note else "")
        lines.append(
            f"| {r.compiler} / `{r.suite}` | {r.tuple_count}/{r.total} | {con_s} "
            f"| {r.aos_count}/{r.total} | {r.soa_count}/{r.total} |"
        )
    return "\n".join(lines) + "\n"


def render_impacted_latex(rows: Sequence[ImpactedRow]) -> str:
    has_note = any(r.con_has_note for r in rows)
    caption = (
        "Number of benchmarks with modified compiled binaries out of total benchmarks per suite "
        "(invariant across \\texttt{default}, \\texttt{chunkify\\_one}, and \\texttt{sync\\_gc} configurations)."
    )
    if has_note:
        caption += (
            " \\textsuperscript{*}Under \\texttt{chunkify\\_one}, \\texttt{lexgen} has a modified binary "
            "but no recorded run time, so the \\texttt{con} + \\texttt{chunkify\\_one} summary averages 22 benchmarks."
        )
    lines = [
        "\\begin{table}[htbp]",
        "  \\centering",
        "  \\small",
        f"  \\caption[Impacted benchmarks per pass and suite]{{{caption}}}",
        "  \\label{tab:impacted_summary}",
        "  \\begin{tabular}{@{}lcccc@{}}",
        "    \\toprule",
        (
            "    & \\multicolumn{2}{c}{\\textbf{\\texttt{PreFlatten}}}"
            " & \\multicolumn{2}{c}{\\textbf{\\texttt{ShallowFlatten}}} \\\\"
        ),
        "    \\cmidrule(lr){2-3} \\cmidrule(lr){4-5}",
        (
            "    \\textbf{Compiler / Suite} & "
            "\\texttt{tuple} & \\texttt{con} & \\texttt{aos} & \\texttt{soa} \\\\"
        ),
        "    \\midrule",
    ]
    for r in rows:
        con_s = (
            f"{r.con_count}/{r.total}\\textsuperscript{{*}}"
            if r.con_has_note
            else f"{r.con_count}/{r.total}"
        )
        lines.append(
            f"    {_latex_escape(r.compiler)} / \\texttt{{{_latex_escape(r.suite)}}} "
            f"& {r.tuple_count}/{r.total} & {con_s} "
            f"& {r.aos_count}/{r.total} & {r.soa_count}/{r.total} \\\\"
        )
    lines.extend(
        [
            "    \\bottomrule",
            "  \\end{tabular}",
            "\\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Renderers for `preflatten` / `shallowflatten` run-time summary tables
# ---------------------------------------------------------------------------

def render_csv(
    rows: Sequence[RunSummary], precision: int = 1, show_ci: bool = True
) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    ci_hdr = " [95% CI]" if show_ci else ""
    writer.writerow(
        [
            "Compiler",
            "Suite",
            "Mode",
            "Configuration",
            f"Geomean (%){ci_hdr}",
            f"Best Win (%){ci_hdr}",
            f"Worst Regression (%){ci_hdr}",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.compiler,
                r.suite,
                r.mode,
                r.configuration,
                _fmt_geomean_plain(r, precision, show_ci),
                _fmt_extremum_plain(
                    r.best_win_pct,
                    r.best_win_bench,
                    r.best_win_cores,
                    r.best_win_ci,
                    precision,
                    show_ci,
                ),
                _fmt_extremum_plain(
                    r.worst_reg_pct,
                    r.worst_reg_bench,
                    r.worst_reg_cores,
                    r.worst_reg_ci,
                    precision,
                    show_ci,
                ),
            ]
        )
    return buf.getvalue()


def render_markdown(
    rows: Sequence[RunSummary], precision: int = 1, show_ci: bool = True
) -> str:
    ci_hdr = " `[95% CI]`" if show_ci else ""
    lines = [
        f"| Compiler | Suite | Mode | Configuration | Geomean $\\Delta\\%${ci_hdr} | Best Win $\\Delta\\%${ci_hdr} | Worst Regression $\\Delta\\%${ci_hdr} |",
        "| :--- | :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        cfg_md = f"`{r.configuration}`"
        if not r.is_multicore:
            gm_ci = (
                f" `[{r.geomean_best_ci[0]:+.{precision}f}, {r.geomean_best_ci[1]:+.{precision}f}]`"
                if show_ci and r.geomean_best_ci is not None
                else ""
            )
            gm_md = f"{_fmt_pct(r.geomean_best_pct, precision)}{gm_ci}"
        else:
            b_ci = (
                f" `[{r.geomean_best_ci[0]:+.{precision}f}, {r.geomean_best_ci[1]:+.{precision}f}]`"
                if show_ci and r.geomean_best_ci is not None
                else ""
            )
            w_ci = (
                f" `[{r.geomean_worst_ci[0]:+.{precision}f}, {r.geomean_worst_ci[1]:+.{precision}f}]`"
                if show_ci and r.geomean_worst_ci is not None
                else ""
            )
            gm_md = (
                f"{_fmt_pct(r.geomean_best_pct, precision)}{b_ci} (@{r.geomean_best_cores}c)"
                f"<br>to "
                f"{_fmt_pct(r.geomean_worst_pct, precision)}{w_ci} (@{r.geomean_worst_cores}c)"
            )

        def _md_ext(pct: float, bench: str, cores: Optional[int], ci: Optional[CI]) -> str:
            ci_s = (
                f" `[{ci[0]:+.{precision}f}, {ci[1]:+.{precision}f}]`"
                if show_ci and ci is not None
                else ""
            )
            loc = f"(`{bench}`)" if cores is None else f"(`{bench}` @ {cores}c)"
            sep = "<br>" if (show_ci and ci is not None and cores is not None) else " "
            return f"{_fmt_pct(pct, precision)}{ci_s}{sep}{loc}"

        lines.append(
            f"| {r.compiler} | `{r.suite}` | `{r.mode}` | {cfg_md} "
            f"| {gm_md} "
            f"| {_md_ext(r.best_win_pct, r.best_win_bench, r.best_win_cores, r.best_win_ci)} "
            f"| {_md_ext(r.worst_reg_pct, r.worst_reg_bench, r.worst_reg_cores, r.worst_reg_ci)} |"
        )
    return "\n".join(lines) + "\n"


def render_latex(
    rows: Sequence[RunSummary],
    *,
    short_caption: str,
    caption: str,
    label: str,
    precision: int = 1,
    show_ci: bool = True,
    n_bootstraps: int = 10000,
) -> str:
    full_caption = caption
    if show_ci:
        full_caption += (
            f" Brackets show 95\\% bootstrap confidence intervals ({n_bootstraps:,} resamples);"
            " the \\texttt{mlton} suite reports single aggregate timings without per-trial CIs."
        )
    sub_hdr = "{\\scriptsize$\\Delta\\%$ [95\\% CI]}" if show_ci else "{\\scriptsize$\\Delta\\%$}"
    lines = [
        "\\begin{table}[htbp]",
        "  \\centering",
        "  \\footnotesize",
        "  \\setlength{\\tabcolsep}{5pt}",
        f"  \\caption[{short_caption}]{{{full_caption}}}",
        f"  \\label{{{label}}}",
        "  \\begin{tabular}{@{}lllll@{}}",
        "    \\toprule",
        (
            "    \\textbf{Mode} & \\textbf{Configuration} & "
            f"\\begin{{tabular}}[b]{{@{{}}l@{{}}}}\\textbf{{Geomean}}\\\\[-2pt]{sub_hdr}\\end{{tabular}} & "
            f"\\begin{{tabular}}[b]{{@{{}}l@{{}}}}\\textbf{{Best Win}}\\\\[-2pt]{sub_hdr}\\end{{tabular}} & "
            f"\\begin{{tabular}}[b]{{@{{}}l@{{}}}}\\textbf{{Worst Regression}}\\\\[-2pt]{sub_hdr}\\end{{tabular}} \\\\"
        ),
        "    \\midrule",
    ]

    prev_group: Optional[Tuple[str, str]] = None
    prev_was_stacked = False
    for r in rows:
        group = (r.compiler, r.suite)
        if group != prev_group:
            if prev_group is not None:
                lines.append("    \\midrule")
            lines.append(
                f"    \\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{_latex_escape(r.compiler)} / \\texttt{{{_latex_escape(r.suite)}}}}}}} \\\\"
            )
            lines.append("    \\addlinespace[2pt]")
            prev_group = group
            prev_was_stacked = False
        elif prev_was_stacked:
            lines.append("    \\addlinespace[3pt]")

        cfg_tex = f"\\texttt{{{_latex_escape(r.configuration)}}}"
        lines.append(
            "    "
            + " & ".join(
                [
                    f"\\hspace{{0.6em}}\\texttt{{{_latex_escape(r.mode)}}}",
                    cfg_tex,
                    _fmt_geomean_latex(r, precision, show_ci),
                    _fmt_extremum_latex(
                        r.best_win_pct,
                        r.best_win_bench,
                        r.best_win_cores,
                        r.best_win_ci,
                        precision,
                        show_ci,
                    ),
                    _fmt_extremum_latex(
                        r.worst_reg_pct,
                        r.worst_reg_bench,
                        r.worst_reg_cores,
                        r.worst_reg_ci,
                        precision,
                        show_ci,
                    ),
                ]
            )
            + " \\\\"
        )
        prev_was_stacked = (
            show_ci
            and (r.is_multicore or r.best_win_ci is not None or r.worst_reg_ci is not None)
        ) or len(r.best_win_bench) >= 14 or len(r.worst_reg_bench) >= 14

    lines.extend(
        [
            "    \\bottomrule",
            "  \\end{tabular}",
            "\\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


PERF_TABLE_BUILDERS: Dict[str, Tuple[Callable[..., List[RunSummary]], str, str, str]] = {
    "preflatten": (
        build_preflatten_rows,
        "Summary of \\texttt{PreFlatten} run-time results",
        "Summary of \\texttt{PreFlatten} run-time results ($(\\text{test}/\\text{base} - 1) \\times 100\\%$; negative is faster). For MPL, Geomean shows the range from best to worst core count across $\\{1, 2, 4, 8, 16, 32, 64, 80, 128, 160\\}$ cores.",
        "tab:pre_flatten_summary",
    ),
    "shallowflatten": (
        build_shallowflatten_rows,
        "Summary of \\texttt{ShallowFlatten} run-time results",
        "Summary of \\texttt{ShallowFlatten} run-time results ($(\\text{test}/\\text{base} - 1) \\times 100\\%$; negative is faster). For MPL, Geomean shows the range from best to worst core count across $\\{1, 2, 4, 8, 16, 32, 64, 80, 128, 160\\}$ cores.",
        "tab:shallow_flatten_summary",
    ),
}

ALL_TABLES = ("impacted", *PERF_TABLE_BUILDERS.keys())


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit summary performance tables from analysis/config.json."
    )
    parser.add_argument(
        "--table",
        choices=ALL_TABLES,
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
        "--ci",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Include inline 95%% bootstrap confidence intervals (default: enabled; use --no-ci to omit).",
    )
    parser.add_argument(
        "--n-bootstraps",
        type=int,
        default=10000,
        help="Number of bootstrap resamples for 95%% CIs (default: 10000).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for bootstrap resampling (default: 42).",
    )
    parser.add_argument(
        "--precision",
        type=int,
        default=None,
        help="Decimal places for percentages (default: 1 with --ci, 2 with --no-ci).",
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

    if args.table == "impacted":
        imp_rows = build_impacted_rows(config, args.data_dir)
        if args.format == "csv":
            out = render_impacted_csv(imp_rows)
        elif args.format == "markdown":
            out = render_impacted_markdown(imp_rows)
        elif args.format == "latex":
            out = render_impacted_latex(imp_rows)
        else:
            raise AssertionError(f"Unhandled format: {args.format}")
    else:
        precision = (
            args.precision if args.precision is not None else (1 if args.ci else 2)
        )
        builder, short_caption, caption, label = PERF_TABLE_BUILDERS[args.table]
        rows = builder(
            config,
            args.data_dir,
            compute_ci=args.ci,
            n_bootstraps=args.n_bootstraps,
            seed=args.seed,
        )
        if args.format == "csv":
            out = render_csv(rows, precision=precision, show_ci=args.ci)
        elif args.format == "markdown":
            out = render_markdown(rows, precision=precision, show_ci=args.ci)
        elif args.format == "latex":
            out = render_latex(
                rows,
                short_caption=short_caption,
                caption=caption,
                label=label,
                precision=precision,
                show_ci=args.ci,
                n_bootstraps=args.n_bootstraps,
            )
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
