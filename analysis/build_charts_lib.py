import json
import os
from dataclasses import dataclass
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

from latex_templates import (
    DOCUMENT_PREAMBLE,
    DOCUMENT_POSTAMBLE,
    SECTION_TITLES,
    render_mlton_subsection,
    render_parallel_bench_mlton_subsection,
    render_parallel_bench_mpl_subsection,
    render_mlton_tables_subsection,
    render_parallel_bench_mlton_tables_subsection,
    render_parallel_bench_mpl_tables_subsection,
    render_trial_scatter_subsection,
    render_trial_scatter_tables_subsection,
    render_compare_series_subsection,
    render_compare_series_tables_subsection,
    render_compare_geomeans_subsection,
    render_compare_geomeans_tables_subsection,
    render_compare_bar_charts_subsection,
    render_compare_bar_charts_tables_subsection,
)

# Use system latex
plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",
    "font.serif": ["Computer Modern Roman"]
})

DATA_ROOT = 'data' if os.path.exists('data') else (
    os.path.join(os.path.dirname(__file__), 'data')
    if os.path.exists(os.path.join(os.path.dirname(__file__), 'data'))
    else 'data'
)
METADATA_KEYS = {'compiler', 'suite'}
CHECKSUM_FIELD_PARALLEL = 'binary_md5'
COMPILER_NAME_FIELD_PARALLEL = 'config'
ALLOWABLE_BASELINES = {'mlton-baseline', 'mpl-baseline', 'mpl-tuple-baseline'}

USE_NEW_ANALYSIS_STYLE = True


def safe_std(all_abs_ratios):
    arr = np.atleast_1d(all_abs_ratios)
    if len(arr) <= 1:
        return 0.0
    return np.std(arr, ddof=1)


def calculate_error_bars(test_rows, base_rows, n_bootstraps=10000, ci=0.95, random_state=42):
    """
    Calculates % speedup and 95% CI bounds using non-parametric bootstrapping.
    Assumes B is the baseline and A is the new configuration.

    When ``random_state`` is a seed (default ``42``), a fresh RNG is initialized
    per row so that a given ``(bench, procs)`` pair always receives the exact
    same CI regardless of which other rows are plotted alongside it (matching
    ``build_summary_tables._bootstrap_point_ci``).
    """
    alpha = (1.0 - ci) / 2.0 * 100

    def _bootstrap_ci(test_trials, base_trials):
        t = np.atleast_1d(np.asarray(test_trials, dtype=float))
        b = np.atleast_1d(np.asarray(base_trials, dtype=float))
        if len(t) <= 1 or len(b) <= 1 or np.mean(b) == 0:
            return 0.0, 0.0
        rng = random_state if isinstance(random_state, np.random.Generator) else np.random.default_rng(random_state)
        boot_t = rng.choice(t, size=(n_bootstraps, len(t)), replace=True).mean(axis=1)
        boot_b = rng.choice(b, size=(n_bootstraps, len(b)), replace=True).mean(axis=1)
        boot_ratios = boot_t / boot_b
        ci_lower = np.percentile(boot_ratios, alpha)
        ci_upper = np.percentile(boot_ratios, 100 - alpha)
        point_est = np.mean(t) / np.mean(b)
        err_minus = max(0.0, float(point_est - ci_lower))
        err_plus = max(0.0, float(ci_upper - point_est))
        return err_minus, err_plus

    # Single pair of 1D trial arrays / lists
    if isinstance(test_rows, (list, np.ndarray, tuple)) and len(test_rows) > 0:
        if isinstance(test_rows[0], (int, float, np.number)):
            err_minus, err_plus = _bootstrap_ci(test_rows, base_rows)
            return [err_minus, err_plus]

    err_minus_list = []
    err_plus_list = []
    for t_row, b_row in zip(test_rows, base_rows):
        em, ep = _bootstrap_ci(t_row, b_row)
        err_minus_list.append(em)
        err_plus_list.append(ep)

    if isinstance(test_rows, pd.Series):
        err_minus = pd.Series(err_minus_list, index=test_rows.index)
        err_plus = pd.Series(err_plus_list, index=test_rows.index)
    else:
        err_minus = np.array(err_minus_list)
        err_plus = np.array(err_plus_list)

    return [err_minus, err_plus]


def infer_configs(df, abbrevs=None):
    if abbrevs is not None:
        return abbrevs[0], abbrevs[1]
    configs = set(df[COMPILER_NAME_FIELD_PARALLEL].dropna().unique())
    baselines = [c for c in configs if c in ALLOWABLE_BASELINES]
    if len(baselines) == 1:
        base_key = baselines[0]
        test_keys = [c for c in configs if c != base_key]
        if len(test_keys) == 1:
            return base_key, test_keys[0]
        else:
            raise ValueError(f"Expected exactly 1 test configuration after removing '{base_key}', found {len(test_keys)}: {test_keys}")
    else:
        raise ValueError(f"Could not find a unique valid baseline from {ALLOWABLE_BASELINES} in configurations: {configs}")


# Plots data from the parallel-ml-bench suite
def plot_parallel_bench(df, values='test_results_secs', title='', out_filename='', abbrevs=None, out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    base_key, test_key = infer_configs(df, abbrevs)

    # Remove columns we don't care about
    filtered = df[['bench', COMPILER_NAME_FIELD_PARALLEL, values, CHECKSUM_FIELD_PARALLEL]]
    filtered = filtered[filtered[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]
    # Remove benchmarks with identical binaries
    filtered = filtered[filtered.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return

    # Drop older duplicate runs before pivoting
    filtered = filtered.drop_duplicates(subset=['bench', COMPILER_NAME_FIELD_PARALLEL], keep='last')

    pivot = filtered.pivot(index='bench', columns=COMPILER_NAME_FIELD_PARALLEL, values=values)
    pivot = pivot.dropna(subset=[base_key, test_key])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
        err_minus, err_plus = calculate_error_bars(pivot[test_key], pivot[base_key])
        err_minus_pct = np.asarray(err_minus) * 100
        err_plus_pct = np.asarray(err_plus) * 100
        relative_pct = (mean_abs_ratios - 1) * 100

        results_df = pd.DataFrame({
            'bench': pivot.index,
            'relative_pct': relative_pct.values,
            'err_minus_pct': err_minus_pct,
            'err_plus_pct': err_plus_pct,
        }).round(3)

        yerr = np.vstack([err_minus_pct, err_plus_pct])
        ax = relative_pct.plot(kind='bar', yerr=yerr)
    else:
        # Calculate the ratio (<1 is good, >1 is bad) between pairs of trials
        all_abs_ratios = pivot.apply(lambda row:
                                  np.array(row[test_key]) / np.array(row[base_key]),
                                  axis=1)
        mean_abs_ratios = all_abs_ratios.apply(np.mean)
        std_abs_ratios = all_abs_ratios.apply(safe_std)
        # Convert to relative_pct (<0% is good, >0% is bad)
        relative_pct = (mean_abs_ratios - 1) * 100
        std_pct = std_abs_ratios * 100

        results_df = pd.DataFrame({
            'bench': pivot.index,
            'relative_pct': relative_pct.values,
            'std_pct': std_pct.values,
        }).round(3)

        ax = relative_pct.plot(kind='bar',
                               yerr=std_abs_ratios)

    # Calculate the absolute geomean (1.0 is neutral)
    abs_geomean = np.exp(np.mean(np.log(mean_abs_ratios.dropna())))
    # Scale to match the metric for relative_pct
    geomean_pct = (abs_geomean - 1) * 100
    # Add a text box
    textstr = fr'Geomean: {geomean_pct:+.1f}\%'
    props = dict(boxstyle='square,pad=0.5', facecolor='white', alpha=0.9, edgecolor='black', linewidth=0.5)
    ax.text(0.95, 0.95, textstr, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right', bbox=props)
    
    ax.set_title(title)
    ax.set_xlabel('Benchmark name')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f'{out_filename}.csv')
    print(f'Saving data to {csv_path}')
    results_df.to_csv(csv_path, index=False)
    path = os.path.join(out_dir, f'{out_filename}.pdf')
    print(f'Saving chart to {path}')
    plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


# Plots run time data across core counts (procs) from the parallel-ml-bench suite
def plot_parallel_bench_cores(df, values='test_results_secs', title='', out_filename='', abbrevs=None, out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    # 1. Find the benchmarks where the compiled binary has a differing hash
    filtered = df[df.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return

    base_key, test_key = infer_configs(filtered, abbrevs)
    filtered = filtered[filtered[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]
    
    # 2. Among benchmarks with a differing hash, collect all runs according to their core-count ("procs")
    filtered = filtered.drop_duplicates(subset=['bench', 'procs', COMPILER_NAME_FIELD_PARALLEL], keep='last')
    pivot = filtered.pivot(index=['bench', 'procs'], columns=COMPILER_NAME_FIELD_PARALLEL, values=values)
    pivot = pivot.dropna(subset=[base_key, test_key])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
        err_minus, err_plus = calculate_error_bars(pivot[test_key], pivot[base_key])
        err_minus_pct = np.asarray(err_minus) * 100
        err_plus_pct = np.asarray(err_plus) * 100
        relative_pct = (mean_abs_ratios.values - 1) * 100

        results_df = pd.DataFrame({
            'bench': [idx[0] for idx in pivot.index],
            'procs': [idx[1] for idx in pivot.index],
            'relative_pct': relative_pct,
            'err_minus_pct': err_minus_pct,
            'err_plus_pct': err_plus_pct,
        }).round(3)
    else:
        # 3. Calculate the base-vs-test ratio for each core-count, plus a stddev
        all_abs_ratios = pivot.apply(
            lambda row: np.array(row[test_key]) / np.array(row[base_key]),
            axis=1
        )
        mean_abs_ratios = all_abs_ratios.apply(np.mean)
        std_abs_ratios = all_abs_ratios.apply(safe_std)

        relative_pct = (mean_abs_ratios.values - 1) * 100
        std_pct = std_abs_ratios.values * 100

        results_df = pd.DataFrame({
            'bench': [idx[0] for idx in pivot.index],
            'procs': [idx[1] for idx in pivot.index],
            'relative_pct': relative_pct,
            'std_pct': std_pct,
        }).round(3)

    # 5. Add an additional series for the geomean speedup at each core count
    df_with_ratios = pd.DataFrame({
        'procs': [idx[1] for idx in pivot.index],
        'mean_ratio': mean_abs_ratios.values,
    })
    geomean_per_proc = df_with_ratios.groupby('procs')['mean_ratio'].apply(
        lambda s: np.exp(np.mean(np.log(s.dropna())))
    )
    geomean_pct = (geomean_per_proc - 1) * 100

    # 4. Plot data as a line chart, with each series corresponding to a benchmark, marking stddev with error bar
    fig, ax = plt.subplots(figsize=(8, 5))
    markers = ['o', 's', '^', 'v', 'D', 'p', 'h', '*', 'X', '<', '>']
    benches = sorted(results_df['bench'].unique())

    for i, bench in enumerate(benches):
        bench_data = results_df[results_df['bench'] == bench].sort_values('procs')
        marker = markers[i % len(markers)]
        if use_new_analysis_style:
            yerr = [bench_data['err_minus_pct'], bench_data['err_plus_pct']]
        else:
            yerr = bench_data['std_pct']
        ax.errorbar(
            bench_data['procs'],
            bench_data['relative_pct'],
            yerr=yerr,
            label=bench,
            marker=marker,
            capsize=3,
            capthick=1,
            linewidth=1.5,
            markersize=5,
            alpha=0.85
        )

    # Dotted line for Geomean series
    ax.plot(
        geomean_per_proc.index,
        geomean_pct.values,
        label='Geomean',
        linestyle=':',
        color='black',
        marker='D',
        linewidth=2.5,
        markersize=6,
        zorder=10
    )

    ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)

    unique_procs = sorted(results_df['procs'].unique())
    if len(unique_procs) > 2 and all(p > 0 for p in unique_procs) and max(unique_procs) / min(unique_procs) >= 8:
        ax.set_xscale('log', base=2)
    ax.set_xticks(unique_procs)
    ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())

    ax.set_xlabel('Core count')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    if title:
        ax.set_title(title)
    ax.grid(True, linestyle=':', alpha=0.5)
    ax.legend(loc='best')

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f'{out_filename}.csv')
    print(f'Saving data to {csv_path}')
    results_df.to_csv(csv_path, index=False)
    path = os.path.join(out_dir, f'{out_filename}.pdf')
    print(f'Saving chart to {path}')
    plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


# Computes geomean run time data across core counts (procs) from the parallel-ml-bench suite
def compute_parallel_bench_geomean(df, values='test_results_secs', abbrevs=None, use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    # 1. Find the benchmarks where the compiled binary has a differing hash
    if CHECKSUM_FIELD_PARALLEL in df.columns:
        filtered = df[df.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    else:
        filtered = df.copy()

    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return pd.Series(dtype=float)

    base_key, test_key = infer_configs(filtered, abbrevs)
    filtered = filtered[filtered[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]

    # 2. Among benchmarks with a differing hash, collect all runs according to their core-count ("procs")
    subset_cols = ['bench', COMPILER_NAME_FIELD_PARALLEL]
    if 'procs' in filtered.columns:
        subset_cols.insert(1, 'procs')
    filtered = filtered.drop_duplicates(subset=subset_cols, keep='last')

    if 'procs' in filtered.columns:
        pivot = filtered.pivot(index=['bench', 'procs'], columns=COMPILER_NAME_FIELD_PARALLEL, values=values)
    else:
        pivot = filtered.pivot(index='bench', columns=COMPILER_NAME_FIELD_PARALLEL, values=values)

    pivot = pivot.dropna(subset=[base_key, test_key])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return pd.Series(dtype=float)

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
    else:
        all_abs_ratios = pivot.apply(
            lambda row: np.array(row[test_key]) / np.array(row[base_key]),
            axis=1
        )
        mean_abs_ratios = all_abs_ratios.apply(np.mean)

    if 'procs' in filtered.columns:
        df_with_ratios = pd.DataFrame({
            'procs': [idx[1] for idx in pivot.index],
            'mean_ratio': mean_abs_ratios.values,
        })
        geomean_per_proc = df_with_ratios.groupby('procs')['mean_ratio'].apply(
            lambda s: np.exp(np.mean(np.log(s.dropna())))
        )
        geomean_pct = (geomean_per_proc - 1) * 100
        return geomean_pct
    else:
        abs_geomean = np.exp(np.mean(np.log(mean_abs_ratios.dropna())))
        geomean_pct = (abs_geomean - 1) * 100
        return pd.Series([geomean_pct], index=[1])


# Computes benchmark run time data across core counts (procs) from the parallel-ml-bench suite
def compute_parallel_bench_benchmark(
    df,
    bench_name,
    values='test_results_secs',
    abbrevs=None,
    use_new_analysis_style=USE_NEW_ANALYSIS_STYLE
):
    if CHECKSUM_FIELD_PARALLEL in df.columns:
        filtered = df[df.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    else:
        filtered = df.copy()

    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return pd.DataFrame()

    if bench_name in filtered['bench'].values:
        bench_df = filtered[filtered['bench'] == bench_name]
    elif bench_name == 'delunay' and 'delaunay' in filtered['bench'].values:
        bench_df = filtered[filtered['bench'] == 'delaunay']
    elif bench_name == 'delaunay' and 'delunay' in filtered['bench'].values:
        bench_df = filtered[filtered['bench'] == 'delunay']
    else:
        matches = [b for b in filtered['bench'].dropna().unique() if b.lower() == bench_name.lower() or b.replace('-', '_') == bench_name.replace('-', '_')]
        if matches:
            bench_df = filtered[filtered['bench'] == matches[0]]
        else:
            bench_df = filtered[filtered['bench'] == bench_name]

    if bench_df.empty:
        print(f"No benchmark data found for '{bench_name}'.")
        return pd.DataFrame()

    base_key, test_key = infer_configs(bench_df, abbrevs)
    bench_df = bench_df[bench_df[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]

    subset_cols = ['bench', COMPILER_NAME_FIELD_PARALLEL]
    if 'procs' in bench_df.columns:
        subset_cols.insert(1, 'procs')
    bench_df = bench_df.drop_duplicates(subset=subset_cols, keep='last')

    if 'procs' in bench_df.columns:
        pivot = bench_df.pivot(index=['bench', 'procs'], columns=COMPILER_NAME_FIELD_PARALLEL, values=values)
    else:
        pivot = bench_df.pivot(index='bench', columns=COMPILER_NAME_FIELD_PARALLEL, values=values)

    pivot = pivot.dropna(subset=[base_key, test_key])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return pd.DataFrame()

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
        err_minus, err_plus = calculate_error_bars(pivot[test_key], pivot[base_key])
        err_minus_pct = np.asarray(err_minus) * 100
        err_plus_pct = np.asarray(err_plus) * 100
        relative_pct = (mean_abs_ratios.values - 1) * 100

        if 'procs' in bench_df.columns:
            procs = [idx[1] for idx in pivot.index]
        else:
            procs = [1]

        res_df = pd.DataFrame({
            'procs': procs,
            'relative_pct': relative_pct,
            'err_minus_pct': err_minus_pct,
            'err_plus_pct': err_plus_pct,
        })
    else:
        all_abs_ratios = pivot.apply(
            lambda row: np.array(row[test_key]) / np.array(row[base_key]),
            axis=1
        )
        mean_abs_ratios = all_abs_ratios.apply(np.mean)
        std_abs_ratios = all_abs_ratios.apply(safe_std)

        relative_pct = (mean_abs_ratios.values - 1) * 100
        std_pct = std_abs_ratios.values * 100

        if 'procs' in bench_df.columns:
            procs = [idx[1] for idx in pivot.index]
        else:
            procs = [1]

        res_df = pd.DataFrame({
            'procs': procs,
            'relative_pct': relative_pct,
            'std_pct': std_pct,
        })

    return res_df.sort_values('procs').reset_index(drop=True)


# Plots geomean run time data across core counts (procs) from the parallel-ml-bench suite
def plot_parallel_bench_geomean(df, values='test_results_secs', title='', out_filename='', abbrevs=None, out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    geomean_pct = compute_parallel_bench_geomean(df, values=values, abbrevs=abbrevs, use_new_analysis_style=use_new_analysis_style)
    if geomean_pct is None or geomean_pct.empty:
        return

    results_df = pd.DataFrame({
        'procs': geomean_pct.index,
        'relative_pct': geomean_pct.values,
    }).round(3)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        geomean_pct.index,
        geomean_pct.values,
        label='Geomean',
        linestyle='-',
        color='black',
        marker='D',
        linewidth=2.5,
        markersize=6,
        zorder=10
    )

    ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)

    unique_procs = sorted(geomean_pct.index)
    if len(unique_procs) > 2 and all(p > 0 for p in unique_procs) and max(unique_procs) / min(unique_procs) >= 8:
        ax.set_xscale('log', base=2)
    ax.set_xticks(unique_procs)
    ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())

    ax.set_xlabel('Core count')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    if title:
        ax.set_title(title)
    ax.grid(True, linestyle=':', alpha=0.5)

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    if out_filename:
        csv_path = os.path.join(out_dir, f'{out_filename}.csv')
        print(f'Saving data to {csv_path}')
        results_df.to_csv(csv_path, index=False)
        path = os.path.join(out_dir, f'{out_filename}.pdf')
        print(f'Saving chart to {path}')
        plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


# Plots binary size comparison (using procs=1 as binary size is independent of core count)
def plot_parallel_bench_size(df, values='binary_bytes', title='', out_filename='', abbrevs=None, out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    # Filter for procs == 1 if procs column exists
    if 'procs' in df.columns:
        df_size = df[df['procs'] == 1].copy()
    else:
        df_size = df.copy()

    plot_parallel_bench(df_size, values=values, title=title, out_filename=out_filename, abbrevs=abbrevs, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)


def load_df(fname):
    df = pd.read_json(os.path.join(DATA_ROOT, fname), lines=True)
    df.set_index('bench')
    return df


# Plots data from the MLton benchmark suite
def plot_mlton(df, values='runTime', title='', out_filename='', abbrevs=('MLton0', 'MLton1'), out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    # Remove columns we don't care about
    filtered = df[['bench', 'compilerAbbrev', values, 'binaryChecksum']]
    # Remove benchmarks with identical binaries
    filtered = df[filtered.groupby('bench')['binaryChecksum'].transform('nunique') > 1]
    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return

    pivot = filtered.pivot(index='bench', columns='compilerAbbrev', values=values)
    pivot = pivot.dropna(subset=[abbrevs[0], abbrevs[1]])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[abbrevs[1]]) / np.mean(row[abbrevs[0]]),
            axis=1
        )
        relative_pct = (mean_abs_ratios - 1) * 100
        pivot['relative_pct'] = relative_pct
        abs_ratio = mean_abs_ratios
    else:
        # Calculate the ratio (<1 is good, >1 is bad)
        abs_ratio = pivot[abbrevs[1]] / pivot[abbrevs[0]]
        # Convert to relative_pct (<0% is good, >0% is bad)
        pivot['relative_pct'] = (abs_ratio - 1) * 100

    results_df = pd.DataFrame({
        'bench': pivot.index,
        abbrevs[0]: pivot[abbrevs[0]].values,
        abbrevs[1]: pivot[abbrevs[1]].values,
        'relative_pct': pivot['relative_pct'].values,
    }).round(3)

    ax = (pivot['relative_pct']).plot(kind='bar')

    # Calculate the absolute geomean (1.0 is neutral)
    abs_geomean = np.exp(np.mean(np.log(abs_ratio.dropna())))
    # Scale to match the metric for relative_pct
    geomean_pct = (abs_geomean - 1) * 100
    # Add a text box
    textstr = fr'Geomean: {geomean_pct:+.1f}\%'
    props = dict(boxstyle='square,pad=0.5', facecolor='white', alpha=0.9, edgecolor='black', linewidth=0.5)
    ax.text(0.95, 0.95, textstr, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right', bbox=props)
    
    ax.set_title(title)
    ax.set_xlabel('Benchmark name')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f'{out_filename}.csv')
    print(f'Saving data to {csv_path}')
    results_df.to_csv(csv_path, index=False)
    path = os.path.join(out_dir, f'{out_filename}.pdf')
    print(f'Saving chart to {path}')
    plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


@dataclass(frozen=True)
class PlotConfig:
    values_column: str
    title: str
    out_filename: str


def plot_mlton_vs_mlton(data, type_name='tuple', out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    print(f'Plotting file for {type_name} flattening (MLton vs MLton): {data}')
    df = load_df(data)
    configs = [
        PlotConfig(values_column='runTime',
                   title='Run time comparison', 
                   out_filename=f'{type_name}_mlton_run_mlton_vs_mlton'),
        PlotConfig(values_column='compileTime',
                   title='Compile time comparison',
                   out_filename=f'{type_name}_mlton_compile_mlton_vs_mlton'),
        PlotConfig(values_column='binarySize',
                   title='Binary size comparison',
                   out_filename=f'{type_name}_mlton_size_mlton_vs_mlton'),
    ]
    for c in configs:
        plot_mlton(df, values=c.values_column, title=c.title, out_filename=c.out_filename, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)


def plot_parallel_bench_vs_mlton(data, type_name='tuple', out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    print(f'Plotting file for {type_name} flattening (MLton vs MLton - Parallel Bench): {data}')
    df = load_df(data)
    configs = [
        PlotConfig(values_column='test_results_secs',
                   title='Run time comparison', 
                   out_filename=f'{type_name}_parallel_bench_run_mlton_vs_mlton'),
        PlotConfig(values_column='binary_bytes',
                   title='Binary size comparison',
                   out_filename=f'{type_name}_parallel_bench_size_mlton_vs_mlton'),
    ]
    for c in configs:
        plot_parallel_bench(df, values=c.values_column, title=c.title, out_filename=c.out_filename, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)


# Plots a trellis chart (small multiples) of run time data across core counts for each benchmark
def plot_parallel_bench_trellis(df, values='test_results_secs', title='', out_filename='', abbrevs=None, ncols=3, out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    # 1. Find the benchmarks where the compiled binary has a differing hash
    filtered = df[df.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    if filtered.empty:
        print("No benchmarks with differing binary hash found.")
        return

    base_key, test_key = infer_configs(filtered, abbrevs)
    filtered = filtered[filtered[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]
    
    # 2. Among benchmarks with a differing hash, collect all runs according to their core-count ("procs")
    filtered = filtered.drop_duplicates(subset=['bench', 'procs', COMPILER_NAME_FIELD_PARALLEL], keep='last')
    pivot = filtered.pivot(index=['bench', 'procs'], columns=COMPILER_NAME_FIELD_PARALLEL, values=values)
    pivot = pivot.dropna(subset=[base_key, test_key])
    if pivot.empty:
        print("No matching benchmark runs found for comparison.")
        return

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
        err_minus, err_plus = calculate_error_bars(pivot[test_key], pivot[base_key])
        err_minus_pct = np.asarray(err_minus) * 100
        err_plus_pct = np.asarray(err_plus) * 100
        relative_pct = (mean_abs_ratios.values - 1) * 100

        results_df = pd.DataFrame({
            'bench': [idx[0] for idx in pivot.index],
            'procs': [idx[1] for idx in pivot.index],
            'relative_pct': relative_pct,
            'err_minus_pct': err_minus_pct,
            'err_plus_pct': err_plus_pct,
        }).round(3)
    else:
        all_abs_ratios = pivot.apply(
            lambda row: np.array(row[test_key]) / np.array(row[base_key]),
            axis=1
        )
        mean_abs_ratios = all_abs_ratios.apply(np.mean)
        std_abs_ratios = all_abs_ratios.apply(safe_std)

        relative_pct = (mean_abs_ratios.values - 1) * 100
        std_pct = std_abs_ratios.values * 100

        results_df = pd.DataFrame({
            'bench': [idx[0] for idx in pivot.index],
            'procs': [idx[1] for idx in pivot.index],
            'relative_pct': relative_pct,
            'std_pct': std_pct,
        }).round(3)

    # 3. Calculate geomean speedup at each core count
    df_with_ratios = pd.DataFrame({
        'procs': [idx[1] for idx in pivot.index],
        'mean_ratio': mean_abs_ratios.values,
    })
    geomean_per_proc = df_with_ratios.groupby('procs')['mean_ratio'].apply(
        lambda s: np.exp(np.mean(np.log(s.dropna())))
    )
    geomean_pct = (geomean_per_proc - 1) * 100

    benches = sorted(results_df['bench'].unique())
    n_benches = len(benches)
    has_geomean = n_benches > 1
    total_panels = n_benches + (1 if has_geomean else 0)
    nrows = int(np.ceil(total_panels / ncols))

    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 3.6, nrows * 2.8), sharex=True, sharey=True)
    axes_flat = np.atleast_1d(axes).flatten()

    markers = ['o', 's', '^', 'v', 'D', 'p', 'h', '*', 'X', '<', '>']
    prop_cycle = plt.rcParams['axes.prop_cycle']
    colors = prop_cycle.by_key()['color'] if 'color' in prop_cycle.by_key() else ['tab:blue']

    unique_procs = sorted(results_df['procs'].unique())
    is_log = len(unique_procs) > 2 and all(p > 0 for p in unique_procs) and max(unique_procs) / min(unique_procs) >= 8

    # Geomean panel first
    if has_geomean:
        ax = axes_flat[0]
        ax.plot(
            geomean_per_proc.index,
            geomean_pct.values,
            label='Geomean',
            linestyle='-',
            color='black',
            marker='D',
            linewidth=2,
            markersize=5,
            zorder=10
        )
        ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)
        if is_log:
            ax.set_xscale('log', base=2)
        ax.set_xticks(unique_procs)
        ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
        ax.yaxis.set_major_formatter(ticker.PercentFormatter())
        ax.tick_params(axis='x', labelbottom=True, rotation=45, labelsize=8)
        ax.set_title('Geomean', fontsize=10, fontweight='bold')
        ax.grid(True, linestyle=':', alpha=0.5)

    offset = 1 if has_geomean else 0
    for i, bench in enumerate(benches):
        ax = axes_flat[i + offset]
        bench_data = results_df[results_df['bench'] == bench].sort_values('procs')
        marker = markers[i % len(markers)]
        color = colors[i % len(colors)]

        if use_new_analysis_style:
            yerr = [bench_data['err_minus_pct'], bench_data['err_plus_pct']]
        else:
            yerr = bench_data['std_pct']

        ax.errorbar(
            bench_data['procs'],
            bench_data['relative_pct'],
            yerr=yerr,
            marker=marker,
            capsize=3,
            capthick=1,
            linewidth=1.5,
            markersize=4.5,
            alpha=0.9,
            color=color,
            label=bench
        )
        ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)
        if is_log:
            ax.set_xscale('log', base=2)
        ax.set_xticks(unique_procs)
        ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
        ax.yaxis.set_major_formatter(ticker.PercentFormatter())
        ax.tick_params(axis='x', labelbottom=True, rotation=45, labelsize=8)
        ax.set_title(bench, fontsize=10)
        ax.grid(True, linestyle=':', alpha=0.5)

    # Hide any remaining unused axes
    for j in range(total_panels, len(axes_flat)):
        fig.delaxes(axes_flat[j])

    # Y-axis labels for leftmost column, X-axis labels for bottom subplots
    if isinstance(axes, np.ndarray) and axes.ndim == 2:
        for row in range(nrows):
            axes[row, 0].set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$', fontsize=9)
        for col in range(ncols):
            axes[-1, col].set_xlabel('Core count', fontsize=9)
    else:
        axes_flat[0].set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$', fontsize=9)
        for ax in axes_flat[:total_panels]:
            ax.set_xlabel('Core count', fontsize=9)

    if title:
        fig.suptitle(title, fontsize=12, y=1.00)

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    if out_filename:
        csv_path = os.path.join(out_dir, f'{out_filename}.csv')
        print(f'Saving data to {csv_path}')
        results_df.to_csv(csv_path, index=False)
        path = os.path.join(out_dir, f'{out_filename}.pdf')
        print(f'Saving chart to {path}')
        plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


def plot_parallel_bench_vs_mpl(data, type_name='tuple', out_dir='charts', use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    print(f'Plotting file for {type_name} (MPL vs MPL): {data}')
    df = load_df(data)
    configs = [
        PlotConfig(values_column='test_results_secs',
                   title=f'{type_name.capitalize()} run time comparison across core counts', 
                   out_filename=f'{type_name}_parallel_bench_run_mpl_vs_mpl'),
        PlotConfig(values_column='binary_bytes',
                   title=f'{type_name.capitalize()} binary size comparison',
                   out_filename=f'{type_name}_parallel_bench_size_mpl_vs_mpl'),
    ]
    for c in configs:
        if c.values_column in ('binary_bytes', 'binarySize'):
            plot_parallel_bench_size(df, values=c.values_column, title=c.title, out_filename=c.out_filename, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)
        else:
            plot_parallel_bench_cores(df, values=c.values_column, title=c.title, out_filename=c.out_filename, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)

    plot_parallel_bench_geomean(
        df,
        values='test_results_secs',
        title=f'{type_name.capitalize()} run time comparison across core counts (geomean)',
        out_filename=f'{type_name}_parallel_bench_run_mpl_vs_mpl_geomean',
        out_dir=out_dir,
        use_new_analysis_style=use_new_analysis_style
    )

    plot_parallel_bench_trellis(
        df,
        values='test_results_secs',
        title=f'{type_name.capitalize()} run time comparison across core counts (trellis)',
        out_filename=f'{type_name}_parallel_bench_run_mpl_vs_mpl_trellis',
        out_dir=out_dir,
        use_new_analysis_style=use_new_analysis_style
    )


# Plots per-trial scatter comparison for each core count side-by-side
def plot_parallel_bench_drilldown(df, bench_name=None, title='', out_filename='', abbrevs=None, out_dir='charts'):
    filtered = df.copy()
    if bench_name is not None:
        if bench_name in filtered['bench'].values:
            filtered = filtered[filtered['bench'] == bench_name]
        elif bench_name == 'delunay' and 'delaunay' in filtered['bench'].values:
            filtered = filtered[filtered['bench'] == 'delaunay']
        else:
            matches = [b for b in filtered['bench'].dropna().unique() if b.lower() == bench_name.lower() or b.replace('-', '_') == bench_name.replace('-', '_')]
            if matches:
                filtered = filtered[filtered['bench'] == matches[0]]
            else:
                filtered = filtered[filtered['bench'] == bench_name]
    if filtered.empty:
        print(f"No benchmark data found for {bench_name}.")
        return

    filtered = filtered[filtered.groupby('bench')[CHECKSUM_FIELD_PARALLEL].transform('nunique') > 1]
    if filtered.empty:
        print(f"No differing binary hash found for {bench_name}.")
        return

    base_key, test_key = infer_configs(filtered, abbrevs)
    filtered = filtered[filtered[COMPILER_NAME_FIELD_PARALLEL].isin([base_key, test_key])]
    if 'procs' in filtered.columns:
        filtered = filtered.drop_duplicates(subset=['bench', 'procs', COMPILER_NAME_FIELD_PARALLEL], keep='last')
        procs = sorted(filtered['procs'].unique())
    else:
        filtered = filtered.drop_duplicates(subset=['bench', COMPILER_NAME_FIELD_PARALLEL], keep='last')
        procs = [1]
    n_procs = len(procs)
    if n_procs == 0:
        return

    bench_display = filtered['bench'].iloc[0] if 'bench' in filtered.columns and not filtered.empty else (bench_name or '')

    fig, axes = plt.subplots(1, n_procs, figsize=(max(8, 2.5 * n_procs), 3.5), sharey=False)
    axes = np.atleast_1d(axes)

    base_color = 'tab:blue'
    test_color = 'tab:orange'
    warmup_marker = 'x'
    test_marker = 'o'

    rows_for_csv = []

    for ax, proc in zip(axes, procs):
        proc_df = filtered[filtered['procs'] == proc] if 'procs' in filtered.columns else filtered
        
        base_row = proc_df[proc_df[COMPILER_NAME_FIELD_PARALLEL] == base_key]
        test_row = proc_df[proc_df[COMPILER_NAME_FIELD_PARALLEL] == test_key]

        # 1. baseline, warmup_result_secs
        # 2. baseline, test_result_secs
        if not base_row.empty:
            warmup = base_row.iloc[0].get('warmup_result_secs', [])
            n_warmup = len(warmup) if warmup is not None and hasattr(warmup, '__len__') else 0
            if n_warmup > 0:
                ax.scatter(
                    range(n_warmup),
                    warmup,
                    color=base_color,
                    marker=warmup_marker,
                    label=f'{base_key} (warmup)',
                    alpha=0.85,
                    s=25
                )
                for idx, val in enumerate(warmup):
                    rows_for_csv.append({'bench': bench_display, 'procs': proc, 'config': base_key, 'phase': 'warmup', 'trial': idx, 'time_secs': round(float(val), 3)})
            test_res = base_row.iloc[0].get('test_results_secs', base_row.iloc[0].get('test_result_secs', []))
            if test_res is not None and len(test_res) > 0:
                ax.scatter(
                    range(n_warmup, n_warmup + len(test_res)),
                    test_res,
                    color=base_color,
                    marker=test_marker,
                    label=f'{base_key} (test)',
                    alpha=0.85,
                    s=25
                )
                for idx, val in enumerate(test_res):
                    rows_for_csv.append({'bench': bench_display, 'procs': proc, 'config': base_key, 'phase': 'test', 'trial': n_warmup + idx, 'time_secs': round(float(val), 3)})

        # 3. test, warmup_result_secs
        # 4. test, test_result_secs
        if not test_row.empty:
            warmup = test_row.iloc[0].get('warmup_result_secs', [])
            n_warmup = len(warmup) if warmup is not None and hasattr(warmup, '__len__') else 0
            if n_warmup > 0:
                ax.scatter(
                    range(n_warmup),
                    warmup,
                    color=test_color,
                    marker=warmup_marker,
                    label=f'{test_key} (warmup)',
                    alpha=0.85,
                    s=25
                )
                for idx, val in enumerate(warmup):
                    rows_for_csv.append({'bench': bench_display, 'procs': proc, 'config': test_key, 'phase': 'warmup', 'trial': idx, 'time_secs': round(float(val), 3)})
            test_res = test_row.iloc[0].get('test_results_secs', test_row.iloc[0].get('test_result_secs', []))
            if test_res is not None and len(test_res) > 0:
                ax.scatter(
                    range(n_warmup, n_warmup + len(test_res)),
                    test_res,
                    color=test_color,
                    marker=test_marker,
                    label=f'{test_key} (test)',
                    alpha=0.85,
                    s=25
                )
                for idx, val in enumerate(test_res):
                    rows_for_csv.append({'bench': bench_display, 'procs': proc, 'config': test_key, 'phase': 'test', 'trial': n_warmup + idx, 'time_secs': round(float(val), 3)})

        ax.set_title(f'{proc} cores', fontsize=10)
        ax.set_xlabel('Trial')
        ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
        ax.grid(True, linestyle=':', alpha=0.5)

    axes[0].set_ylabel('Time (s)')

    # Add shared legend and figure title
    handles, labels = axes[0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.5, 1.08), ncol=4)

    full_title = f'{bench_display} trial times across core counts' if bench_display else title
    if full_title:
        fig.suptitle(full_title, y=1.15, fontsize=12)

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    if out_filename:
        if rows_for_csv:
            csv_path = os.path.join(out_dir, f'{out_filename}.csv')
            print(f'Saving data to {csv_path}')
            pd.DataFrame(rows_for_csv).to_csv(csv_path, index=False)
        path = os.path.join(out_dir, f'{out_filename}.pdf')
        print(f'Saving chart to {path}')
        plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


plot_trial_scatter = plot_parallel_bench_drilldown


def resolve_series_path(config: dict, series_path: str):
    """
    Traverses the config dict using a dot-separated series path, e.g.
    'parallel_bench_benchmarks_mpl_vs_mpl.tuple' -> config['parallel_bench_benchmarks_mpl_vs_mpl']['tuple']
    """
    keys = series_path.split('.')
    cur = config
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            raise KeyError(f"Could not resolve key '{k}' in series path '{series_path}'")
        cur = cur[k]
    if isinstance(cur, dict):
        file_name = cur.get('source') or cur.get('data') or cur.get('file')
        if not file_name:
            raise ValueError(f"Resolved object for '{series_path}' is a dict without a source file: {cur}")
        return file_name
    return cur


def plot_compare_series(
    series_specs,
    series_type='geomeans',
    config=None,
    values='test_results_secs',
    title='',
    out_filename='',
    out_dir='charts',
    use_new_analysis_style=USE_NEW_ANALYSIS_STYLE
):
    is_geomean = series_type in ('geomean', 'geomeans')
    computed_series = []
    for item in series_specs:
        if not isinstance(item, dict):
            continue
        series_name = item.get('series_name', '')
        if 'df' in item:
            df = item['df']
        elif 'geomean_series' in item:
            computed_series.append((series_name, item['geomean_series']))
            continue
        elif 'series_df' in item:
            computed_series.append((series_name, item['series_df']))
            continue
        elif 'series_path' in item:
            if config is None:
                raise ValueError("Config must be provided to resolve 'series_path'")
            file_name = resolve_series_path(config, item['series_path'])
            df = load_df(file_name)
        elif 'source' in item or 'data' in item or 'file' in item:
            file_name = item.get('source') or item.get('data') or item.get('file')
            df = load_df(file_name)
        else:
            raise ValueError(f"Series specification must contain 'series_path', 'df', or 'source': {item}")

        abbrevs = item.get('abbrevs')
        val_col = item.get('values', values)
        item_series_type = item.get('source_series_type') or item.get('series_type') or series_type
        item_is_geomean = item_series_type in ('geomean', 'geomeans')

        if item_is_geomean:
            geomean_s = compute_parallel_bench_geomean(
                df,
                values=val_col,
                abbrevs=abbrevs,
                use_new_analysis_style=use_new_analysis_style
            )
            if geomean_s is not None and not geomean_s.empty:
                computed_series.append((series_name, geomean_s))
        else:
            bench_df = compute_parallel_bench_benchmark(
                df,
                bench_name=item_series_type,
                values=val_col,
                abbrevs=abbrevs,
                use_new_analysis_style=use_new_analysis_style
            )
            if bench_df is not None and not bench_df.empty:
                computed_series.append((series_name, bench_df))

    if not computed_series:
        print(f"No series data found for compare series ({out_filename}).")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    markers = ['o', 's', '^', 'v', 'D', 'p', 'h', '*', 'X', '<', '>']

    all_procs_set = set()
    for _, s in computed_series:
        if isinstance(s, pd.Series):
            all_procs_set.update(s.index)
        elif isinstance(s, pd.DataFrame) and 'procs' in s.columns:
            all_procs_set.update(s['procs'])
    all_procs = sorted(all_procs_set)

    for i, (name, s) in enumerate(computed_series):
        marker = markers[i % len(markers)]
        if isinstance(s, pd.Series):
            ax.plot(
                s.index,
                s.values,
                label=name,
                marker=marker,
                linewidth=2.0,
                markersize=5.5,
                alpha=0.9
            )
        elif isinstance(s, pd.DataFrame):
            s_sorted = s.sort_values('procs')
            if use_new_analysis_style and 'err_minus_pct' in s_sorted.columns and 'err_plus_pct' in s_sorted.columns:
                yerr = [s_sorted['err_minus_pct'], s_sorted['err_plus_pct']]
            elif 'std_pct' in s_sorted.columns:
                yerr = s_sorted['std_pct']
            else:
                yerr = None

            if yerr is not None:
                ax.errorbar(
                    s_sorted['procs'],
                    s_sorted['relative_pct'],
                    yerr=yerr,
                    label=name,
                    marker=marker,
                    capsize=3,
                    capthick=1,
                    linewidth=1.5,
                    markersize=5,
                    alpha=0.85
                )
            else:
                ax.plot(
                    s_sorted['procs'],
                    s_sorted['relative_pct'],
                    label=name,
                    marker=marker,
                    linewidth=2.0,
                    markersize=5.5,
                    alpha=0.9
                )

    ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)

    if len(all_procs) > 2 and all(p > 0 for p in all_procs) and max(all_procs) / min(all_procs) >= 8:
        ax.set_xscale('log', base=2)
    ax.set_xticks(all_procs)
    ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())

    ax.set_xlabel('Core count')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    if title:
        ax.set_title(title)
    ax.grid(True, linestyle=':', alpha=0.5)
    ax.legend(loc='best')

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    if out_filename:
        if is_geomean:
            csv_data = {'procs': all_procs}
            for name, s in computed_series:
                if isinstance(s, pd.Series):
                    csv_data[name] = [s.get(p, np.nan) for p in all_procs]
                elif isinstance(s, pd.DataFrame):
                    s_map = dict(zip(s['procs'], s['relative_pct']))
                    csv_data[name] = [s_map.get(p, np.nan) for p in all_procs]
            results_df = pd.DataFrame(csv_data).round(3)
        else:
            rows = []
            for name, s in computed_series:
                if isinstance(s, pd.DataFrame):
                    for _, row in s.iterrows():
                        r_dict = {'series': name, 'procs': int(row['procs']), 'relative_pct': row['relative_pct']}
                        if 'err_minus_pct' in row:
                            r_dict['err_minus_pct'] = row['err_minus_pct']
                        if 'err_plus_pct' in row:
                            r_dict['err_plus_pct'] = row['err_plus_pct']
                        if 'std_pct' in row:
                            r_dict['std_pct'] = row['std_pct']
                        rows.append(r_dict)
                elif isinstance(s, pd.Series):
                    for p in all_procs:
                        if p in s.index:
                            rows.append({'series': name, 'procs': int(p), 'relative_pct': s[p]})
            results_df = pd.DataFrame(rows).round(3)

        csv_path = os.path.join(out_dir, f'{out_filename}.csv')
        print(f'Saving data to {csv_path}')
        results_df.to_csv(csv_path, index=False)

        path = os.path.join(out_dir, f'{out_filename}.pdf')
        print(f'Saving chart to {path}')
        plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


plot_compare_geomeans = plot_compare_series


def compute_bar_series(item, config=None, values=None, suite=None, use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    series_name = item.get('series_name', '')
    if 'series_df' in item:
        df_res = item['series_df']
        geomean_pct = item.get('geomean_pct', np.nan)
        return series_name, df_res, geomean_pct

    series_suite = item.get('suite', suite)

    if 'df' in item:
        df = item['df']
    elif 'series_path' in item or 'path' in item:
        if config is None:
            raise ValueError("Config must be provided to resolve 'series_path'")
        p = item.get('series_path') or item.get('path')
        if series_suite is None and '.' in p:
            root_section = p.split('.')[0]
            if root_section in config and isinstance(config[root_section], dict):
                series_suite = config[root_section].get('suite')
        file_name = resolve_series_path(config, p)
        df = load_df(file_name)
    elif 'source' in item or 'data' in item or 'file' in item:
        file_name = item.get('source') or item.get('data') or item.get('file')
        df = load_df(file_name)
    else:
        raise ValueError(f"Series specification must contain 'series_path', 'df', or 'source': {item}")

    abbrevs = item.get('abbrevs')

    # If df already contains precomputed benchmark results
    if 'bench' in df.columns and 'relative_pct' in df.columns:
        geomean_pct = item.get('geomean_pct', np.nan)
        return series_name, df, geomean_pct

    if series_suite is not None and series_suite not in ('mlton', 'parallel_bench'):
        raise ValueError(f"Unknown suite: {series_suite}")

    # Determine default metric if not provided
    if values is not None:
        default_val = values
    elif series_suite == 'mlton':
        default_val = 'runTime'
    else:
        default_val = 'test_results_secs'
    val_col = item.get('values', default_val)

    # Determine suite format: parallel_bench or mlton
    is_parallel = series_suite == 'parallel_bench' or (series_suite is None and (COMPILER_NAME_FIELD_PARALLEL in df.columns or 'test_results_secs' in df.columns))
    is_mlton = series_suite == 'mlton' or (series_suite is None and 'compilerAbbrev' in df.columns)

    if is_parallel:
        # parallel_bench format
        base_key, test_key = infer_configs(df, abbrevs)
        config_col = COMPILER_NAME_FIELD_PARALLEL
        checksum_col = CHECKSUM_FIELD_PARALLEL if CHECKSUM_FIELD_PARALLEL in df.columns else 'binaryChecksum'
        if val_col not in df.columns:
            val_col = 'test_results_secs' if 'test_results_secs' in df.columns else 'binary_bytes'

        cols_to_keep = ['bench', config_col, val_col]
        if checksum_col in df.columns:
            cols_to_keep.append(checksum_col)
        if 'procs' in df.columns:
            cols_to_keep.append('procs')

        filtered = df[cols_to_keep].copy()
        if 'procs' in filtered.columns:
            proc_val = item.get('procs', 1)
            if (filtered['procs'] == proc_val).any():
                filtered = filtered[filtered['procs'] == proc_val]

        filtered = filtered[filtered[config_col].isin([base_key, test_key])]
        if checksum_col in filtered.columns:
            filtered = filtered[filtered.groupby('bench')[checksum_col].transform('nunique') > 1]
        if filtered.empty:
            print(f"No benchmarks with differing binary hash found for {series_name}.")
            return series_name, pd.DataFrame(), np.nan

        filtered = filtered.drop_duplicates(subset=['bench', config_col], keep='last')
        pivot = filtered.pivot(index='bench', columns=config_col, values=val_col)
        pivot = pivot.dropna(subset=[base_key, test_key])
        if pivot.empty:
            print(f"No matching benchmark runs found for comparison in {series_name}.")
            return series_name, pd.DataFrame(), np.nan

    elif is_mlton:
        # MLton suite format
        base_key, test_key = abbrevs if abbrevs is not None else ('MLton0', 'MLton1')
        config_col = 'compilerAbbrev'
        checksum_col = 'binaryChecksum'
        if val_col not in df.columns:
            val_col = 'runTime' if 'runTime' in df.columns else ('compileTime' if 'compileTime' in df.columns else 'binarySize')

        cols_to_keep = ['bench', config_col, val_col]
        if checksum_col in df.columns:
            cols_to_keep.append(checksum_col)

        filtered = df[cols_to_keep].copy()
        if checksum_col in filtered.columns:
            filtered = filtered[filtered.groupby('bench')[checksum_col].transform('nunique') > 1]
        if filtered.empty:
            print(f"No benchmarks with differing binary hash found for {series_name}.")
            return series_name, pd.DataFrame(), np.nan

        filtered = filtered.drop_duplicates(subset=['bench', config_col], keep='last')
        pivot = filtered.pivot(index='bench', columns=config_col, values=val_col)
        pivot = pivot.dropna(subset=[base_key, test_key])
        if pivot.empty:
            print(f"No matching benchmark runs found for comparison in {series_name}.")
            return series_name, pd.DataFrame(), np.nan
    else:
        raise ValueError(f"Unrecognized dataframe format with columns: {df.columns}")

    if use_new_analysis_style:
        mean_abs_ratios = pivot.apply(
            lambda row: np.mean(row[test_key]) / np.mean(row[base_key]),
            axis=1
        )
        err_minus, err_plus = calculate_error_bars(pivot[test_key], pivot[base_key])
        err_minus_pct = np.asarray(err_minus) * 100
        err_plus_pct = np.asarray(err_plus) * 100
        relative_pct = (mean_abs_ratios - 1) * 100
        abs_ratio = mean_abs_ratios

        res_df = pd.DataFrame({
            'bench': pivot.index,
            'relative_pct': relative_pct.values,
            'err_minus_pct': err_minus_pct,
            'err_plus_pct': err_plus_pct,
        })
    else:
        first_val = pivot[test_key].iloc[0] if len(pivot) > 0 else None
        if isinstance(first_val, (list, np.ndarray)):
            all_abs_ratios = pivot.apply(
                lambda row: np.array(row[test_key]) / np.array(row[base_key]),
                axis=1
            )
            mean_abs_ratios = all_abs_ratios.apply(np.mean)
            std_abs_ratios = all_abs_ratios.apply(safe_std)
            relative_pct = (mean_abs_ratios - 1) * 100
            std_pct = std_abs_ratios * 100
            abs_ratio = mean_abs_ratios
        else:
            abs_ratio = pivot[test_key] / pivot[base_key]
            relative_pct = (abs_ratio - 1) * 100
            std_pct = np.zeros(len(pivot))

        res_df = pd.DataFrame({
            'bench': pivot.index,
            'relative_pct': relative_pct.values,
            'std_pct': std_pct if isinstance(std_pct, (list, np.ndarray)) else std_pct.values,
        })

    valid_ratios = abs_ratio.dropna()
    if not valid_ratios.empty and (valid_ratios > 0).all():
        abs_geomean = np.exp(np.mean(np.log(valid_ratios)))
        geomean_pct = (abs_geomean - 1) * 100
    else:
        geomean_pct = np.nan

    return series_name, res_df, geomean_pct


def plot_compare_bar_charts(
    series_specs,
    config=None,
    values=None,
    title='',
    out_filename='',
    out_dir='charts',
    suite=None,
    use_new_analysis_style=USE_NEW_ANALYSIS_STYLE
):
    computed_series = []
    for item in series_specs:
        if not isinstance(item, dict):
            continue
        series_name, res_df, geomean_pct = compute_bar_series(
            item,
            config=config,
            values=values,
            suite=suite,
            use_new_analysis_style=use_new_analysis_style
        )
        if res_df is not None and not res_df.empty:
            computed_series.append((series_name, res_df, geomean_pct))

    if not computed_series:
        print(f"No series data found for compare bar charts ({out_filename}).")
        return

    all_benchmarks_set = set()
    for _, res_df, _ in computed_series:
        all_benchmarks_set.update(res_df['bench'])
    benchmarks = sorted(list(all_benchmarks_set))
    N = len(benchmarks)
    M = len(computed_series)

    if N == 0:
        print(f"No benchmarks found for compare bar charts ({out_filename}).")
        return

    fig_width = max(8.0, N * 0.35)
    fig, ax = plt.subplots(figsize=(fig_width, 5.5))
    bar_width = 0.8 / M
    colors = plt.cm.tab10.colors

    for i, (name, res_df, geomean_pct) in enumerate(computed_series):
        df_map = res_df.set_index('bench')
        x_coords = np.arange(N) + (i - (M - 1) / 2.0) * bar_width
        y_vals = []
        em_vals = []
        ep_vals = []
        std_vals = []
        has_error_bars = False

        for b in benchmarks:
            if b in df_map.index:
                row = df_map.loc[b]
                y_vals.append(row['relative_pct'])
                if use_new_analysis_style and 'err_minus_pct' in row and 'err_plus_pct' in row:
                    em_vals.append(row['err_minus_pct'])
                    ep_vals.append(row['err_plus_pct'])
                    if row['err_minus_pct'] > 0 or row['err_plus_pct'] > 0:
                        has_error_bars = True
                elif 'std_pct' in row:
                    std_vals.append(row['std_pct'])
                    if row['std_pct'] > 0:
                        has_error_bars = True
            else:
                y_vals.append(np.nan)
                em_vals.append(0.0)
                ep_vals.append(0.0)
                std_vals.append(0.0)

        label = name
        if pd.notna(geomean_pct):
            label = fr'{name} (geomean: {geomean_pct:+.1f}\%)'

        if has_error_bars:
            yerr = [em_vals, ep_vals] if use_new_analysis_style else std_vals
            ax.bar(
                x_coords,
                y_vals,
                width=bar_width,
                yerr=yerr,
                label=label,
                color=colors[i % len(colors)],
                capsize=2.5,
                error_kw=dict(capthick=0.8, elinewidth=0.8),
                edgecolor='black',
                linewidth=0.5,
                alpha=0.85
            )
        else:
            ax.bar(
                x_coords,
                y_vals,
                width=bar_width,
                label=label,
                color=colors[i % len(colors)],
                edgecolor='black',
                linewidth=0.5,
                alpha=0.85
            )

    ax.axhline(0, color='grey', linestyle='--', linewidth=0.8, alpha=0.7)
    ax.set_xticks(np.arange(N))
    ax.set_xticklabels(benchmarks, rotation=90, ha='center', fontsize=9)
    ax.set_xlabel('Benchmark name')
    ax.set_ylabel(r'Relative \% $\frac{\mathrm{test}}{\mathrm{base}} - 1 \times 100\%$')
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    if title:
        ax.set_title(title)
    ax.grid(True, linestyle=':', alpha=0.5, axis='y')
    ax.legend(loc='best', framealpha=0.9)

    plt.tight_layout()
    os.makedirs(out_dir, exist_ok=True)
    if out_filename:
        rows = []
        for name, res_df, _ in computed_series:
            csv_series_name = name.replace(',', '')
            for _, row in res_df.iterrows():
                r_dict = {'series': csv_series_name, 'bench': row['bench'], 'relative_pct': row['relative_pct']}
                if use_new_analysis_style and 'err_minus_pct' in row and pd.notna(row['err_minus_pct']):
                    r_dict['err_minus_pct'] = row['err_minus_pct']
                if use_new_analysis_style and 'err_plus_pct' in row and pd.notna(row['err_plus_pct']):
                    r_dict['err_plus_pct'] = row['err_plus_pct']
                if 'std_pct' in row and pd.notna(row['std_pct']):
                    r_dict['std_pct'] = row['std_pct']
                rows.append(r_dict)
        results_df = pd.DataFrame(rows).round(3)

        csv_path = os.path.join(out_dir, f'{out_filename}.csv')
        print(f'Saving data to {csv_path}')
        results_df.to_csv(csv_path, index=False)

        path = os.path.join(out_dir, f'{out_filename}.pdf')
        print(f'Saving chart to {path}')
        plt.savefig(path, format='pdf', bbox_inches='tight', metadata={'CreationDate': None})
    plt.close()


plot_compare_bars = plot_compare_bar_charts


def generate_all_charts_tex(config: dict) -> str:
    types_order = ['tuple', 'con', 'aos', 'soa']
    found_types = []
    for sec_k, sec_v in config.items():
        if sec_k in ('output_directory', 'trial_scatter_plots', 'compare_geomeans', 'compare_series', 'compare_bar_charts', 'compare_bars') or not isinstance(sec_v, dict):
            continue
        for t in sec_v:
            if t not in METADATA_KEYS and t not in found_types:
                found_types.append(t)

    ordered_types = [t for t in types_order if t in found_types] + [t for t in found_types if t not in types_order]

    # Collect section entries per type
    type_entries = {}
    for sec_k, sec_v in config.items():
        if sec_k in ('output_directory', 'trial_scatter_plots', 'compare_geomeans', 'compare_series', 'compare_bar_charts', 'compare_bars') or not isinstance(sec_v, dict):
            continue
        suite = sec_v.get('suite', 'mlton')
        compiler = sec_v.get('compiler', 'mlton')
        for t, data_file in sec_v.items():
            if t in METADATA_KEYS:
                continue
            if t not in type_entries:
                type_entries[t] = []
            type_entries[t].append((suite, compiler, data_file))

    def entry_key(e):
        s, c, _ = e
        if s == 'mlton':
            return 0
        if s == 'parallel_bench' and c == 'mlton':
            return 1
        if s == 'parallel_bench' and c == 'mpl':
            return 2
        return 3

    sections_tex = []

    # 1. Figure sections (one per transformation type)
    for idx, t in enumerate(ordered_types):
        sec_parts = []
        if idx > 0:
            sec_parts.append(r'\clearpage')
        title = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
        sec_parts.append(fr'\section{{{title}}}' + '\n')

        entries = type_entries.get(t, [])
        entries.sort(key=entry_key)

        for s, c, data_file in entries:
            if s == 'mlton':
                sec_parts.append(render_mlton_subsection(t, data_file))
            elif s == 'parallel_bench' and c == 'mlton':
                sec_parts.append(render_parallel_bench_mlton_subsection(t, data_file))
            elif s == 'parallel_bench' and c == 'mpl':
                sec_parts.append(render_parallel_bench_mpl_subsection(t, data_file))

        sections_tex.append('\n'.join(sec_parts))

    # 2. Trial Scatter Plots section (if present)
    scatter_plots = config.get('trial_scatter_plots')
    has_scatter = isinstance(scatter_plots, dict) and bool(scatter_plots)
    if has_scatter:
        scatter_sec_parts = []
        if sections_tex:
            scatter_sec_parts.append(r'\clearpage')
        scatter_sec_parts.append(r'\section{Trial Scatter Plots}' + '\n')
        for plot_key, plot_spec in scatter_plots.items():
            if not isinstance(plot_spec, dict):
                continue
            bench = plot_spec.get('benchmark') or plot_spec.get('bench', '')
            data_file = plot_spec.get('source') or plot_spec.get('data', '')
            compiler = plot_spec.get('compiler', 'mlton')
            suite = plot_spec.get('suite', 'parallel_bench')
            exp_type = plot_spec.get('experiment_type', 'tuple')
            scatter_sec_parts.append(render_trial_scatter_subsection(
                out_filename=plot_key,
                bench=bench,
                data_file=data_file,
                compiler=compiler,
                suite=suite,
                exp_type=exp_type,
            ))
        sections_tex.append('\n'.join(scatter_sec_parts))

    # 3. Compare Series / Compare Geomeans section (if present)
    compare_series = config.get('compare_series')
    compare_geomeans = config.get('compare_geomeans')
    compare_dict = compare_series if isinstance(compare_series, dict) else (compare_geomeans if isinstance(compare_geomeans, dict) else None)
    has_compare = bool(compare_dict)
    if has_compare:
        sec_title = "Compare Series" if isinstance(compare_series, dict) else "Compare Geomeans"
        compare_sec_parts = []
        if sections_tex:
            compare_sec_parts.append(r'\clearpage')
        compare_sec_parts.append(fr'\section{{{sec_title}}}' + '\n')
        for name, spec in compare_dict.items():
            if isinstance(spec, dict):
                stype = spec.get('source_series_type') or spec.get('series_type') or spec.get('type', 'geomeans')
                series_list = spec.get('source_series') or spec.get('series') or []
            elif isinstance(spec, list):
                stype = 'geomeans'
                series_list = spec
            else:
                continue

            series_files = []
            for item in series_list:
                if isinstance(item, dict) and 'series_path' in item:
                    try:
                        resolved = resolve_series_path(config, item['series_path'])
                        if isinstance(resolved, str):
                            series_files.append(resolved)
                    except Exception:
                        pass
                elif isinstance(item, dict) and ('source' in item or 'data' in item or 'file' in item):
                    f = item.get('source') or item.get('data') or item.get('file')
                    if isinstance(f, str):
                        series_files.append(f)

            compare_sec_parts.append(render_compare_series_subsection(
                name=name,
                series_paths=series_files,
                series_type=stype,
            ))
        sections_tex.append('\n'.join(compare_sec_parts))

    # Compare Bar Charts section (if present)
    compare_bar_charts = config.get('compare_bar_charts') or config.get('compare_bars')
    has_compare_bars = isinstance(compare_bar_charts, dict) and bool(compare_bar_charts)
    if has_compare_bars:
        compare_bars_parts = []
        if sections_tex:
            compare_bars_parts.append(r'\clearpage')
        compare_bars_parts.append(r'\section{Compare Bar Charts}' + '\n')
        for name, spec in compare_bar_charts.items():
            if isinstance(spec, dict):
                series_list = spec.get('source_series') or spec.get('series') or []
                title = spec.get('title', '')
                suite = spec.get('suite')
            elif isinstance(spec, list):
                series_list = spec
                title = ''
                suite = None
            else:
                continue

            series_files = []
            for item in series_list:
                if isinstance(item, dict) and ('series_path' in item or 'path' in item):
                    p = item.get('series_path') or item.get('path')
                    try:
                        resolved = resolve_series_path(config, p)
                        if isinstance(resolved, str):
                            series_files.append(resolved)
                    except Exception:
                        pass
                elif isinstance(item, dict) and ('source' in item or 'data' in item or 'file' in item):
                    f = item.get('source') or item.get('data') or item.get('file')
                    if isinstance(f, str):
                        series_files.append(f)

            compare_bars_parts.append(render_compare_bar_charts_subsection(
                name=name,
                title=title,
                series_paths=series_files,
                suite=suite,
            ))
        sections_tex.append('\n'.join(compare_bars_parts))

    # Data Tables section at the end of the document
    tables_parts = []
    has_any_tables = False
    for idx, t in enumerate(ordered_types):
        entries = type_entries.get(t, [])
        if not entries:
            continue
        entries.sort(key=entry_key)
        type_tbl_parts = []
        if idx > 0:
            type_tbl_parts.append(r'\clearpage')
        title = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
        type_tbl_parts.append(fr'\subsection{{{title}}}' + '\n')

        for s, c, _ in entries:
            if s == 'mlton':
                type_tbl_parts.append(render_mlton_tables_subsection(t))
            elif s == 'parallel_bench' and c == 'mlton':
                type_tbl_parts.append(render_parallel_bench_mlton_tables_subsection(t))
            elif s == 'parallel_bench' and c == 'mpl':
                type_tbl_parts.append(render_parallel_bench_mpl_tables_subsection(t))

        tables_parts.append('\n'.join(type_tbl_parts))
        has_any_tables = True

    if has_scatter:
        scatter_tbl_parts = []
        if has_any_tables:
            scatter_tbl_parts.append(r'\clearpage')
        scatter_tbl_parts.append(r'\subsection{Trial Scatter Plots}' + '\n')
        for plot_key, plot_spec in scatter_plots.items():
            if not isinstance(plot_spec, dict):
                continue
            bench = plot_spec.get('benchmark') or plot_spec.get('bench', '')
            compiler = plot_spec.get('compiler', 'mlton')
            suite = plot_spec.get('suite', 'parallel_bench')
            exp_type = plot_spec.get('experiment_type', 'tuple')
            scatter_tbl_parts.append(render_trial_scatter_tables_subsection(
                out_filename=plot_key,
                bench=bench,
                compiler=compiler,
                suite=suite,
                exp_type=exp_type,
            ))
        tables_parts.append('\n'.join(scatter_tbl_parts))
        has_any_tables = True

    if has_compare:
        subsec_title = "Compare Series" if isinstance(compare_series, dict) else "Compare Geomeans"
        compare_tbl_parts = []
        if has_any_tables:
            compare_tbl_parts.append(r'\clearpage')
        compare_tbl_parts.append(fr'\subsection{{{subsec_title}}}' + '\n')
        for name in compare_dict:
            compare_tbl_parts.append(render_compare_series_tables_subsection(name=name))
        tables_parts.append('\n'.join(compare_tbl_parts))
        has_any_tables = True

    if has_compare_bars:
        compare_bars_tbl_parts = []
        if has_any_tables:
            compare_bars_tbl_parts.append(r'\clearpage')
        compare_bars_tbl_parts.append(r'\subsection{Compare Bar Charts}' + '\n')
        for name, spec in compare_bar_charts.items():
            title = spec.get('title', '') if isinstance(spec, dict) else ''
            suite = spec.get('suite') if isinstance(spec, dict) else None
            compare_bars_tbl_parts.append(render_compare_bar_charts_tables_subsection(name=name, title=title, suite=suite))
        tables_parts.append('\n'.join(compare_bars_tbl_parts))
        has_any_tables = True

    if has_any_tables:
        sections_tex.append(r'\clearpage' + '\n' + r'\section{Data Tables}' + '\n')
        sections_tex.append('\n'.join(tables_parts))

    body = '\n'.join(sections_tex)
    return f"{DOCUMENT_PREAMBLE}\n{body}\n{DOCUMENT_POSTAMBLE}"


def process_config(config: dict, use_new_analysis_style=USE_NEW_ANALYSIS_STYLE):
    out_dir = config["output_directory"]
    os.makedirs(out_dir, exist_ok=True)

    timestamp = datetime.now()
    chart_info_path = os.path.join(out_dir, "chart_info.md")
    print(f'Saving run info to {chart_info_path}')
    with open(chart_info_path, "w", encoding="utf-8") as f:
        f.write(f"Data generated at {timestamp} using the following config:\n\n{json.dumps(config, indent=2)}\n")

    for section_key, section_val in config.items():
        if section_key in ("output_directory", "trial_scatter_plots", "compare_geomeans", "compare_series", "compare_bar_charts", "compare_bars"):
            continue
        if not isinstance(section_val, dict):
            continue

        suite = section_val.get("suite", "mlton")
        compiler = section_val.get("compiler", "mlton")

        for type_name, data_file in section_val.items():
            if type_name in METADATA_KEYS:
                continue

            if suite == "mlton":
                plot_mlton_vs_mlton(data_file, type_name, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)
            elif suite == "parallel_bench":
                if compiler == "mpl":
                    plot_parallel_bench_vs_mpl(data_file, type_name, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)
                elif compiler == "mlton":
                    plot_parallel_bench_vs_mlton(data_file, type_name, out_dir=out_dir, use_new_analysis_style=use_new_analysis_style)
                else:
                    raise ValueError(f"Unknown compiler for parallel_bench: {compiler}")
            else:
                raise ValueError(f"Unknown suite: {suite}")

    trial_scatter = config.get("trial_scatter_plots")
    if isinstance(trial_scatter, dict):
        for plot_key, plot_spec in trial_scatter.items():
            if not isinstance(plot_spec, dict):
                continue
            source_file = plot_spec.get("source") or plot_spec.get("data")
            if not source_file:
                continue
            bench_name = plot_spec.get("benchmark") or plot_spec.get("bench")
            df = load_df(source_file)
            plot_parallel_bench_drilldown(
                df,
                bench_name=bench_name,
                out_filename=plot_key,
                out_dir=out_dir,
            )

    compare_series = config.get("compare_series")
    compare_geomeans = config.get("compare_geomeans")
    compare_dict = compare_series if isinstance(compare_series, dict) else (compare_geomeans if isinstance(compare_geomeans, dict) else None)
    if isinstance(compare_dict, dict):
        for name, spec in compare_dict.items():
            if isinstance(spec, dict):
                stype = spec.get('source_series_type') or spec.get('series_type') or spec.get('type', 'geomeans')
                series_list = spec.get('source_series') or spec.get('series') or []
            elif isinstance(spec, list):
                stype = 'geomeans'
                series_list = spec
            else:
                continue
            title = name.replace("_", " ").title()
            plot_compare_series(
                series_specs=series_list,
                series_type=stype,
                config=config,
                title=title,
                out_filename=name,
                out_dir=out_dir,
                use_new_analysis_style=use_new_analysis_style,
            )

    compare_bars = config.get("compare_bar_charts") or config.get("compare_bars")
    if isinstance(compare_bars, dict):
        for name, spec in compare_bars.items():
            if isinstance(spec, dict):
                suite = spec.get('suite')
                series_list = spec.get('source_series') or spec.get('series') or []
                title = spec.get('title') or name.replace("_", " ").title()
                val_col = spec.get('values')
                if val_col is None:
                    val_col = 'runTime' if suite == 'mlton' else 'test_results_secs'
            elif isinstance(spec, list):
                series_list = spec
                title = name.replace("_", " ").title()
                suite = None
                val_col = 'test_results_secs'
            else:
                continue
            plot_compare_bar_charts(
                series_specs=series_list,
                config=config,
                values=val_col,
                title=title,
                out_filename=name,
                out_dir=out_dir,
                suite=suite,
                use_new_analysis_style=use_new_analysis_style,
            )

    all_charts_tex_path = os.path.join(out_dir, "all_charts.tex")
    print(f'Saving all_charts TeX file to {all_charts_tex_path}')
    with open(all_charts_tex_path, "w", encoding="utf-8") as f:
        f.write(generate_all_charts_tex(config))




