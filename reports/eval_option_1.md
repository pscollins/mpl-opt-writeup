# Evaluation Layout — Option 1: Single-Page 3-Subfigure Composites (`Tuple Flattening`)

High-level structure using two single-page 3-subfigure composites (one for **Default**, one for **With Controls**), moving full MPL trellises to an appendix.

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary

#### Full-Page LaTeX Mockup (`figure[p]`, 3 subfigures at `0.78\textwidth`)
![Option 1 — Default Configuration 1-page composite](eval_options/option1_page-2.png)

#### Individual Charts
**(a) MLton / `mlton` (7/45 impacted — run time, compile time, binary size)** ([PDF](../analysis/charts/thesis/tuple_mlton_shared.pdf))
![MLton / mlton default](eval_options/charts/tuple_mlton_shared.png)

**(b) MLton / `parallel-ml-bench` (11/34 impacted — run time + CIs, binary size)** ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mlton_shared.pdf))
![MLton / parallel-ml-bench default](eval_options/charts/tuple_parallel_bench_mlton_shared.png)

**(c) MPL / `parallel-ml-bench` (21/34 impacted — geomean across cores, binary size)** ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mpl_summary.pdf))
![MPL / parallel-ml-bench default summary](eval_options/charts/tuple_parallel_bench_mpl_summary.png)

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

#### Full-Page LaTeX Mockup (`figure[p]`, 3 subfigures at `0.90\textwidth`)
![Option 1 — With Controls 1-page composite](eval_options/option1_page-5.png)

#### Individual Charts
**(a) MLton / `mlton` — default vs. `-chunkify one`** ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_mlton_bench.pdf))
![MLton / mlton default vs chunkify_one](eval_options/charts/mlton_tuple_chunkify_one_mlton_bench.png)

**(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one`** ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_parallel_bench.pdf))
![MLton / parallel-ml-bench default vs chunkify_one](eval_options/charts/mlton_tuple_chunkify_one_parallel_bench.png)

**(c) MPL / `parallel-ml-bench` — geomeans (default vs. baseline fixup vs. `-chunkify one`)** ([PDF](../analysis/charts/thesis/tuple_exp_geomeans.pdf))
![MPL geomeans default vs fixup vs chunkify_one](eval_options/charts/tuple_exp_geomeans.png)

---

### Appendix (Full Per-Benchmark Results)

**Default MPL 21-benchmark trellis** ([PDF](../analysis/charts/thesis/tuple_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
![Default MPL trellis](eval_options/charts/tuple_parallel_bench_run_mpl_vs_mpl_trellis.png)

**Controlled MPL 21-benchmark trellis** ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
![Controlled MPL trellis](eval_options/charts/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png)

**Controlled compile-time & binary-size charts:**
- MLton / `mlton` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_mlton_shared.pdf))
![Controlled MLton / mlton shared](eval_options/charts/tuple_chunkify_one_mlton_shared.png)
- MLton / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mlton_shared.pdf))
![Controlled MLton / parallel-ml-bench shared](eval_options/charts/tuple_chunkify_one_parallel_bench_mlton_shared.png)
- MPL / `parallel-ml-bench` ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mpl_summary.pdf))
![Controlled MPL summary](eval_options/charts/tuple_chunkify_one_parallel_bench_mpl_summary.png)
