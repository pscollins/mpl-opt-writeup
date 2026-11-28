# Evaluation Layout — Option 1: Single-Page 3-Subfigure Composites (`Tuple Flattening`)

High-level structure using two single-page 3-subfigure composites (one for **Default**, one for **With Controls**), moving full MPL trellises to an appendix.

**Rendered full-page LaTeX mockups (`12pt`, `1in` margins, letterpaper):**
- [Page 1 — Section intro](eval_options/option1_page-1.png)
- [Page 2 — Default Configuration 1-page composite](eval_options/option1_page-2.png)
- [Page 3 — Investigations 0–2](eval_options/option1_page-3.png)
- [Page 4 — Investigation 3 + Controls intro](eval_options/option1_page-4.png)
- [Page 5 — With Controls (`-chunkify one`) 1-page composite](eval_options/option1_page-5.png)

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary
- **Rendered composite page:** [option1_page-2.png](eval_options/option1_page-2.png)
- **Figure (single-page `figure[p]`, 3 subfigures at `0.78\textwidth`):**
  - **(a) MLton / `mlton` (7/45 impacted — run time, compile time, binary size):**
    [tuple_mlton_shared.png](eval_options/charts/tuple_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_mlton_shared.pdf))
  - **(b) MLton / `parallel-ml-bench` (11/34 impacted — run time + CIs, binary size):**
    [tuple_parallel_bench_mlton_shared.png](eval_options/charts/tuple_parallel_bench_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mlton_shared.pdf))
  - **(c) MPL / `parallel-ml-bench` (21/34 impacted — geomean across cores, binary size):**
    [tuple_parallel_bench_mpl_summary.png](eval_options/charts/tuple_parallel_bench_mpl_summary.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mpl_summary.pdf))

---

### 5.3.2 Investigations
- **Rendered pages:** [option1_page-3.png](eval_options/option1_page-3.png), [option1_page-4.png](eval_options/option1_page-4.png)
- **Investigation 0 (`reverb` variance):**
  - [reverb_mlton_parallel_ml_bench_scatter.png](eval_options/charts/reverb_mlton_parallel_ml_bench_scatter.png) ([PDF](../analysis/charts/thesis/reverb_mlton_parallel_ml_bench_scatter.pdf))
- **Investigation 1 (`delaunay` vs. `bfs` — observed IR changes):**
  - Existing `parfor`, `parfor_flat`, and `sumOfOutDegrees` snippets
- **Investigation 2 (`delaunay` vs. `bfs` — microarchitectural effects):**
  - Existing 4 `perf stat` tables (1c / 160c) + branch misprediction breakdown table
- **Investigation 3 (controlling for `Simplify` vs. `Chunkify`):**
  - [tuple_standouts_only.png](eval_options/charts/tuple_standouts_only.png) ([PDF](../analysis/charts/thesis/tuple_standouts_only.pdf))

---

### 5.3.3 With Controls (`-chunkify one`)
- **Rendered composite page:** [option1_page-5.png](eval_options/option1_page-5.png)
- **Figure (single-page `figure[p]`, 3 subfigures at `0.90\textwidth`):**
  - **(a) MLton / `mlton` — default vs. `-chunkify one`:**
    [mlton_tuple_chunkify_one_mlton_bench.png](eval_options/charts/mlton_tuple_chunkify_one_mlton_bench.png) ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_mlton_bench.pdf))
  - **(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one`:**
    [mlton_tuple_chunkify_one_parallel_bench.png](eval_options/charts/mlton_tuple_chunkify_one_parallel_bench.png) ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_parallel_bench.pdf))
  - **(c) MPL / `parallel-ml-bench` — geomeans (default vs. baseline fixup vs. `-chunkify one`):**
    [tuple_exp_geomeans.png](eval_options/charts/tuple_exp_geomeans.png) ([PDF](../analysis/charts/thesis/tuple_exp_geomeans.pdf))

---

### Appendix (Full Per-Benchmark Results)
- Default MPL 21-benchmark trellis: [tuple_parallel_bench_run_mpl_vs_mpl_trellis.png](eval_options/charts/tuple_parallel_bench_run_mpl_vs_mpl_trellis.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
- Controlled MPL 21-benchmark trellis: [tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png](eval_options/charts/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
- Controlled compile-time & binary-size charts:
  - [tuple_chunkify_one_mlton_shared.png](eval_options/charts/tuple_chunkify_one_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_mlton_shared.pdf))
  - [tuple_chunkify_one_parallel_bench_mlton_shared.png](eval_options/charts/tuple_chunkify_one_parallel_bench_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mlton_shared.pdf))
  - [tuple_chunkify_one_parallel_bench_mpl_summary.png](eval_options/charts/tuple_chunkify_one_parallel_bench_mpl_summary.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mpl_summary.pdf))
