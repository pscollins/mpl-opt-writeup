# Evaluation Layout — Option 2: Compact Distribution Table + 1-Page Paired Controls (`Tuple Flattening`)

High-level structure using a compact distributional summary table + MPL summary plot for **Default** (fits heading + table + figure on **1 page**, without plotting default MLton bars twice), followed by a mirrored table + 1-page paired comparison composite for **With Controls**.

**Rendered full-page LaTeX mockups (`12pt`, `1in` margins, letterpaper):**
- [Page 1 — Section intro + Default summary table + MPL summary](eval_options/option2_page-1.png)
- [Page 2 — Investigations 0–2](eval_options/option2_page-2.png)
- [Page 3 — Investigation 3 + Controls summary table](eval_options/option2_page-3.png)
- [Page 4 — With Controls (`-chunkify one`) 1-page paired composite](eval_options/option2_page-4.png)

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary
- **Rendered 1-page layout:** [option2_page-1.png](eval_options/option2_page-1.png)
- **Table (Default summary, $\pm 2\%$ Win/Neutral/Loss threshold):**

| Compiler / Suite | Imp. | Run GM | W / N / L | Notable Outliers | Comp. | Size |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| MLton / `mlton` | 7/45 | -0.4% | 1 / 5 / 1 | `count-graphs` (-4.4%), `hamlet` (+2.3%) | +2.0% | +1.7% |
| MLton / `parallel-ml-bench` | 11/34 | +4.2% | 0 / 4 / 7 | `reverb` (+18.2%, noisy), `ocaml-lu-decomp` (+14.0%) | — | +1.7% |
| MPL / `parallel-ml-bench` | 21/34 | -0.8% to +0.9% | 4 / 14 / 3 | `bfs` (-3.1%), `msort` (-2.5%); `delaunay` (+5.7%), `dedup` (+2.8%) | — | +2.1% |

- **Figure (MPL geomean across cores + binary size):**
  - [tuple_parallel_bench_mpl_summary.png](eval_options/charts/tuple_parallel_bench_mpl_summary.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mpl_summary.pdf))

---

### 5.3.2 Investigations
- **Rendered pages:** [option2_page-2.png](eval_options/option2_page-2.png), [option2_page-3.png](eval_options/option2_page-3.png)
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
- **Rendered pages:** [option2_page-3.png](eval_options/option2_page-3.png) (table), [option2_page-4.png](eval_options/option2_page-4.png) (1-page paired composite)
- **Table (Controlled summary, $\pm 2\%$ Win/Neutral/Loss threshold):**

| Compiler / Suite | Imp. | Run GM | W / N / L | Notable Outliers | Comp. | Size |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| MLton / `mlton` | 7/45 | +1.0% | 0 / 5 / 2 | `simple` (-0.0%), `model-elimination` (+2.8%) | +2.7% | +2.0% |
| MLton / `parallel-ml-bench` | 11/34 | -0.8% | 3 / 6 / 2 | `range-tree` (-3.8%), `msort` (+2.8%) | — | +2.1% |
| MPL / `parallel-ml-bench` | 21/34 | -1.0% to +0.1% | 2 / 19 / 0 | `msort` (-3.2%), `ocaml-lu-decomp` (-3.1%); `low-d-decomp` (+1.2%) | — | +2.2% |

- **Figure (single-page `figure[p]`, 3 subfigures at `0.90\textwidth`):**
  - **(a) MLton / `mlton` — default vs. `-chunkify one`:**
    [mlton_tuple_chunkify_one_mlton_bench.png](eval_options/charts/mlton_tuple_chunkify_one_mlton_bench.png) ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_mlton_bench.pdf))
  - **(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one`:**
    [mlton_tuple_chunkify_one_parallel_bench.png](eval_options/charts/mlton_tuple_chunkify_one_parallel_bench.png) ([PDF](../analysis/charts/thesis/mlton_tuple_chunkify_one_parallel_bench.pdf))
  - **(c) MPL / `parallel-ml-bench` — geomeans (default vs. baseline fixup vs. `-chunkify one`):**
    [tuple_exp_geomeans.png](eval_options/charts/tuple_exp_geomeans.png) ([PDF](../analysis/charts/thesis/tuple_exp_geomeans.pdf))

---

### Appendix (Full Per-Benchmark Results)
- Default MLton per-benchmark charts (compile time + size + runtime):
  - [tuple_mlton_shared.png](eval_options/charts/tuple_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_mlton_shared.pdf))
  - [tuple_parallel_bench_mlton_shared.png](eval_options/charts/tuple_parallel_bench_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_mlton_shared.pdf))
- Default MPL 21-benchmark trellis:
  - [tuple_parallel_bench_run_mpl_vs_mpl_trellis.png](eval_options/charts/tuple_parallel_bench_run_mpl_vs_mpl_trellis.png) ([PDF](../analysis/charts/thesis/tuple_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
- Controlled MPL 21-benchmark trellis & compile/size charts:
  - [tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png](eval_options/charts/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.pdf))
  - [tuple_chunkify_one_mlton_shared.png](eval_options/charts/tuple_chunkify_one_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_mlton_shared.pdf))
  - [tuple_chunkify_one_parallel_bench_mlton_shared.png](eval_options/charts/tuple_chunkify_one_parallel_bench_mlton_shared.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mlton_shared.pdf))
  - [tuple_chunkify_one_parallel_bench_mpl_summary.png](eval_options/charts/tuple_chunkify_one_parallel_bench_mpl_summary.png) ([PDF](../analysis/charts/thesis/tuple_chunkify_one_parallel_bench_mpl_summary.pdf))
