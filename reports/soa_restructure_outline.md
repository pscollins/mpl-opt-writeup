# Outline: Restructuring `SoA-\texttt{ShallowFlatten}`

Restructures the existing `SoA Flattening` prose and tables in [`latex/chapters/evaluation.tex`](../latex/chapters/evaluation.tex#L1853-L2066) into the template established by `AoS-\texttt{ShallowFlatten}` ([`latex/chapters/evaluation.tex`](../latex/chapters/evaluation.tex#L997-L1846)) and the preceding `PreFlatten` evaluation sections, sticking to the existing SoA content and figures.

---

## `\section{SoA-\texttt{ShallowFlatten}}`

- **Intro bullets** (mirroring AoS lines 998–1010, expanding lines 1855–1856):
  - `ShallowFlatten` runs in the struct-of-arrays (SoA) configuration.
  - Runs before `Flatten` (so that `Flatten` can eliminate unnecessary temporary `tuple` objects).
  - Applies to all containers-of-`tuple` with homogeneous types and at most three elements.

### `\subsection{Overview}`

- **Pointer to detailed results** in Appendix `\cref{sec:detailed_soa_flatten}` ([`latex/chapters/appendix_evaluation.tex`](../latex/chapters/appendix_evaluation.tex)).
- **1-page 3-subfigure runtime composite (`figure[p]`)** using existing charts:
  - `(a)` [`soa_default_mlton_run_vert.pdf`](../analysis/charts/thesis/soa_default_mlton_run_vert.pdf) — MLton / `mlton` suite (1/45 impacted)
  - `(b)` [`soa_default_pbench_mlton_run_vert.pdf`](../analysis/charts/thesis/soa_default_pbench_mlton_run_vert.pdf) — MLton / `parallel-ml-bench` (11/34 impacted)
  - `(c)` [`soa_default_mpl_run_dots.pdf`](../analysis/charts/thesis/soa_default_mpl_run_dots.pdf) — MPL / `parallel-ml-bench` (11/34 impacted)
- **Summary prose** (consolidating existing lines 1860–1863, 1878–1882, and 2054–2057):
  - MLton / `mlton`: only modifies `flat-array` with negligible impact (`-0.3%` run time, `+3.3%` compile time, `+0.2%` binary size).
  - MLton and MPL on `parallel-ml-bench`: aggregate geomean impact is broadly the same as AoS (including [`soa_vs_aos_geomean.pdf`](../analysis/charts/thesis/soa_vs_aos_geomean.pdf) for MPL), with negligible binary-size impact.
  - Per-benchmark results diverge directionally in some cases — most notably `delaunay`.

### `\subsection{Deep Dives}`

- **Selection bullets + comparison chart** (from existing lines 1878–1891):
  - [`mlton_aos_vs_soa_parallel_bench.pdf`](../analysis/charts/thesis/mlton_aos_vs_soa_parallel_bench.pdf) contrasting AoS vs. SoA on MLton / `parallel-ml-bench`.
  - Select the two benchmarks already analyzed in the draft:
    - `linearrec` (consistent win under both AoS and SoA)
    - `delaunay` (small win under AoS vs. significant loss under SoA)

#### `\subsubsection{\texttt{linearrec} vs.\ \texttt{delaunay} (MLton)}`

- **`\paragraph{Microarchitectural effects: \texttt{linearrec}}`**
  - Existing prose (lines 1893–1903).
  - Single 6-column `booktabs` table (`AoS` vs. `SoA`, matching `tab:uarch_quickhull` / `tab:uarch_linearrec` formatting) combining existing `tab:perf_comparison_aos_linearrec_1core` and `tab:perf_comparison_soa_linearrec_1core`.
- **`\paragraph{Microarchitectural effects: \texttt{delaunay}}`**
  - Existing prose (lines 1905–1923: sharp IPC drop, `+9.0 pp` backend-bound jump, L1D/dTLB miss surge, and the separate-allocation locality explanation).
  - Single 6-column `booktabs` table (`AoS` vs. `SoA`) combining existing `tab:perf_comparison_aos_delaunay_1core` and `tab:perf_comparison_soa_delaunay_1core`.

### `\subsection{Results under \texttt{sync\_gc}}`

- Matches AoS's closing subsection ([`latex/chapters/evaluation.tex`](../latex/chapters/evaluation.tex#L1816-L1846)) and backs up the `soa` / `sync_gc` row already in `tab:shallow_flatten_summary` ([`latex/chapters/evaluation.tex`](../latex/chapters/evaluation.tex#L257)).
- **Figure:** [`soa_sync_gc_mpl_run_dots.pdf`](../analysis/charts/thesis/soa_sync_gc_mpl_run_dots.pdf), pointing to Appendix `\cref{sec:detailed_soa_sync_gc}`.
- **Summary prose:** One brief paragraph noting that, as with AoS, controlling for GC pauses eliminates the high-core slowdown and yields consistent scaling wins (`-8.3%` at 1 core up to `-48.4%` at 128 cores).

---

## Companion Appendix Section ([`latex/chapters/appendix_evaluation.tex`](../latex/chapters/appendix_evaluation.tex))

- `\section{SoA-\texttt{ShallowFlatten}} \label{sec:detailed_soa_flatten}`
  - `\subsection{Default Configuration}`:
    - [`soa_mlton_shared.pdf`](../analysis/charts/thesis/soa_mlton_shared.pdf)
    - [`soa_parallel_bench_mlton_shared.pdf`](../analysis/charts/thesis/soa_parallel_bench_mlton_shared.pdf)
    - [`soa_parallel_bench_run_mpl_vs_mpl_trellis.pdf`](../analysis/charts/thesis/soa_parallel_bench_run_mpl_vs_mpl_trellis.pdf)
    - [`soa_parallel_bench_mpl_summary.pdf`](../analysis/charts/thesis/soa_parallel_bench_mpl_summary.pdf)
  - `\subsection{\texttt{sync\_gc} Configuration} \label{sec:detailed_soa_sync_gc}`:
    - [`soa_sync_gc_parallel_bench_run_mpl_vs_mpl_trellis.pdf`](../analysis/charts/thesis/soa_sync_gc_parallel_bench_run_mpl_vs_mpl_trellis.pdf)
    - [`soa_sync_gc_parallel_bench_mpl_summary.pdf`](../analysis/charts/thesis/soa_sync_gc_parallel_bench_mpl_summary.pdf)
