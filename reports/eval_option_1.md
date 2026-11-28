# Evaluation Layout — Option 1: Single-Page Runtime-Only Composites (`Tuple Flattening`)

High-level structure using two single-page, **runtime-only** 3-subfigure composites (one for **Default**, one for **With Controls**). Compile time and binary size are mentioned in one line of prose (or a small overhead table) and archived with the full 21-panel MPL trellises in the Appendix.

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary

#### Full-Page LaTeX Mockup (`figure[p]`, 3 runtime-only subfigures at `0.86\textwidth`)
![Option 1 — Default Configuration 1-page runtime composite](eval_options/option1_page-2.png)

#### Individual Charts
**(a) MLton / `mlton` (7/45 impacted — runtime only)**
![MLton / mlton default runtime](eval_options/charts/tuple_default_mlton_run.png)

**(b) MLton / `parallel-ml-bench` (11/34 impacted — runtime + 95% CIs)**
![MLton / parallel-ml-bench default runtime](eval_options/charts/tuple_default_pbench_mlton_run.png)

**(c) MPL / `parallel-ml-bench` (21/34 impacted — geomean across cores + per-benchmark spread)**
![MPL / parallel-ml-bench default runtime summary](eval_options/charts/tuple_default_mpl_run_summary.png)

---

### 5.3.2 Investigations

- **Investigation 0 (`reverb` variance)** ([PDF](../analysis/charts/thesis/reverb_mlton_parallel_ml_bench_scatter.pdf))
![reverb scatter plot](eval_options/charts/reverb_mlton_parallel_ml_bench_scatter.png)

- **Investigation 1 (`delaunay` vs. `bfs` — observed IR changes):**
  - Existing `parfor`, `parfor_flat`, and `sumOfOutDegrees` snippets

- **Investigation 2 (`delaunay` vs. `bfs` — microarchitectural effects):**
  - Existing 4 `perf stat` tables (1c / 160c) + branch misprediction breakdown table

- **Investigation 3 (controlling for `Simplify` vs. `Chunkify`)** ([PDF](../analysis/charts/thesis/tuple_standouts_only.pdf))
![bfs and delaunay standouts comparison](eval_options/charts/tuple_standouts_only.png)

---

### 5.3.3 With Controls (`-chunkify one`)

#### Full-Page LaTeX Mockup (`figure[p]`, 3 runtime-only subfigures at `0.90\textwidth`)
![Option 1 — With Controls 1-page runtime composite](eval_options/option1_page-5.png)

#### Individual Charts
**(a) MLton / `mlton` — default vs. `-chunkify one`** ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_mlton_bench.pdf))
![MLton / mlton default vs chunkify_one](eval_options/charts/mlton_tuple_chunkify_one_mlton_bench.png)

**(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one`** ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_parallel_bench.pdf))
![MLton / parallel-ml-bench default vs chunkify_one](eval_options/charts/mlton_tuple_chunkify_one_parallel_bench.png)

**(c) MPL / `parallel-ml-bench` — geomeans (default vs. baseline fixup vs. `-chunkify one`)** ([PDF](../analysis/charts/thesis/tuple_exp_geomeans.pdf))
![MPL geomeans default vs fixup vs chunkify_one](eval_options/charts/tuple_exp_geomeans.png)

---

### Appendix (Full Per-Benchmark Trellises + Compile-Time / Binary-Size Data)

**Default MPL 21-benchmark trellis** ([PDF](../analysis/charts/thesis/tuple_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
![Default MPL trellis](eval_options/charts/tuple_parallel_bench_run_mpl_vs_mpl_trellis.png)

**Controlled MPL 21-benchmark trellis** ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
![Controlled MPL trellis](eval_options/charts/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png)

**Compile-time & binary-size charts (default & controlled):**
- Default MLton / `mlton` ([PDF](../analysis/charts/thesis/tuple_mlton_shared.pdf))
![Default MLton / mlton shared](eval_options/charts/tuple_mlton_shared.png)
- Default MLton / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mlton_shared.pdf))
![Default MLton / parallel-ml-bench shared](eval_options/charts/tuple_parallel_bench_mlton_shared.png)
- Default MPL / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mpl_summary.pdf))
![Default MPL summary](eval_options/charts/tuple_parallel_bench_mpl_summary.png)
- Controlled MLton / `mlton` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_mlton_shared.pdf))
![Controlled MLton / mlton shared](eval_options/charts/tuple_chunkify_one_mlton_shared.png)
- Controlled MLton / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mlton_shared.pdf))
![Controlled MLton / parallel-ml-bench shared](eval_options/charts/tuple_chunkify_one_parallel_bench_mlton_shared.png)
- Controlled MPL / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mpl_summary.pdf))
![Controlled MPL summary](eval_options/charts/tuple_chunkify_one_parallel_bench_mpl_summary.png)
