# Evaluation Layout — Option 2: Compact Distribution Table + Runtime-Only Charts (`Tuple Flattening`)

High-level structure using a compact distributional summary table (which reports compile time & binary size in two compact columns) + a **runtime-only** MPL summary figure for **Default** (fits heading + table + figure on **1 page** without plotting default MLton bars twice), followed by a mirrored table + 1-page paired runtime composite for **With Controls**.

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary

#### Full-Page LaTeX Mockup (Heading + Table + Runtime-Only MPL Summary on 1 Page)
![Option 2 — Default Configuration 1-page layout](eval_options/option2_page-1.png)

#### Table (Default summary, $\pm 2\%$ Win/Neutral/Loss threshold)

| Compiler / Suite | Imp. | Run GM | W / N / L | Notable Outliers | Comp. | Size |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| MLton / `mlton` | 7/45 | -0.4% | 1 / 5 / 1 | `count-graphs` (-4.4%), `hamlet` (+2.3%) | +2.0% | +1.7% |
| MLton / `parallel-ml-bench` | 11/34 | +4.2% | 0 / 4 / 7 | `reverb` (+18.2%, noisy), `ocaml-lu-decomp` (+14.0%) | — | +1.7% |
| MPL / `parallel-ml-bench` | 21/34 | -0.8% to +0.9% | 4 / 14 / 3 | `bfs` (-3.1%), `msort` (-2.5%); `delaunay` (+5.7%), `dedup` (+2.8%) | — | +2.1% |

#### Figure (MPL geomean across cores + per-benchmark runtime spread)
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

#### Full-Page LaTeX Mockups (Table + 1-Page Paired Runtime Composite)
![Option 2 — Controls table](eval_options/option2_page-3.png)
![Option 2 — With Controls 1-page paired runtime composite](eval_options/option2_page-4.png)

#### Table (Controlled summary, $\pm 2\%$ Win/Neutral/Loss threshold)

| Compiler / Suite | Imp. | Run GM | W / N / L | Notable Outliers | Comp. | Size |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| MLton / `mlton` | 7/45 | +1.0% | 0 / 5 / 2 | `simple` (-0.0%), `model-elimination` (+2.8%) | +2.7% | +2.0% |
| MLton / `parallel-ml-bench` | 11/34 | -0.8% | 3 / 6 / 2 | `range-tree` (-3.8%), `msort` (+2.8%) | — | +2.1% |
| MPL / `parallel-ml-bench` | 21/34 | -1.0% to +0.1% | 2 / 19 / 0 | `msort` (-3.2%), `ocaml-lu-decomp` (-3.1%); `low-d-decomp` (+1.2%) | — | +2.2% |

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
