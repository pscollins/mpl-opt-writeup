# Evaluation Layout — Option 2: Compact Distribution Table + Runtime-Only Charts (`Tuple Flattening`)

High-level structure using a compact distributional summary table (which reports compile time & binary size in two compact columns) + a **runtime-only** MPL summary figure for **Default** (fits heading + table + figure on **1 page** without plotting default MLton bars twice), followed by a mirrored table + 1-page paired runtime composite for **With Controls**.

## Proposed Prose Outline

- **5.3 Tuple Flattening (intro)**
  - Configuration bullets: runs after `Flatten` (avoid duplicating what `Flatten` already fixes), tail calls only, caps recursive specialization at 10 iterations (`\cref{fig:preflatten_recurse}`).
- **5.3.1 Default Configuration: Summary**
  - Walk through the compact summary table across all three compiler/suite pairs (pointing to full per-benchmark MLton charts and MPL trellis in the Appendix):
    - MLton / `mlton`: neutral (`-0.4%` geomean, `1 / 5 / 1` at $\pm 2\%$).
    - MLton / `parallel-ml-bench`: `+4.2%` geomean regression (`0 / 4 / 7`), led by noisy `reverb` (`+18.2%`) and sharp `ocaml-lu-decomp` (`+14.0%`).
    - MPL / `parallel-ml-bench`: near-zero geomean (`-0.8%` to `+0.9%`, `4 / 14 / 3`), with modest compile-time (`+2.0%`) and binary-size (`+1.7%`–`+2.1%`) overhead across all suites.
  - Use the MPL runtime figure right below the table to highlight that flat geomeans hide consistent opposite-sign benchmarks (`bfs` on the left, `delaunay` on the right), motivating the investigations below.
- **5.3.2 Investigations**
  - **Investigation 0 (`reverb` variance):** Per-trial scatter plot shows $>2\times$ bimodal run-to-run variance on *both* baseline and test sides — noise is inherent to the benchmark, not introduced by `PreFlatten`.
  - **Investigation 1 (`delaunay` vs. `bfs` — observed IR changes):** Summarize modified functions (`parfor` right-branch specialization in both; `parVisitMany` + `sumOfOutDegrees` in `bfs`). Note why `bfs` win is plausible, while `delaunay`'s consistent low-core regression is hard to explain from the IR diff alone.
  - **Investigation 2 (`delaunay` vs. `bfs` — microarchitectural effects):** Walk through `perf stat` (1c and 160c): both workloads are predominantly backend-bound; `delaunay` 1c loses because `+13.2%` instruction bloat outweighs `+8.9%` IPC; `bfs` 1c wins because `+8.1%` IPC and `-2.5 pp` backend-bound reduction outweigh `+2.0%` instructions. Branch misprediction breakdown confirms $>95\%$ conditional (algorithmic), not indirect jump-table overhead.
  - **Investigation 3 (controlling for `Simplify` vs. `Chunkify`):** Separate the three effects (actual flattening, extra `Simplify` pass via baseline fixup, and `Chunkify` boundary shifts via `-chunkify one`). Show via `bfs` and `delaunay` that baseline fixup tracks default, while `-chunkify one` makes both virtually neutral — proving chunk-boundary perturbation was the primary driver.
- **5.3.3 With Controls (`-chunkify one`)**
  - Compare the mirrored `-chunkify one` table directly against the Default table, backed visually by the 1-page paired `default` vs. `-chunkify one` figure (full `-chunkify one` MPL trellis in the Appendix):
    - MLton / `mlton`: remains near-neutral (`+1.0%`, `0 / 5 / 2`, all $<3\%$).
    - MLton / `parallel-ml-bench`: flips from `+4.2%` (`0 / 4 / 7`) to `-0.8%` (`3 / 6 / 2`); paired bars show `ocaml-lu-decomp` collapsing from `+14.0%` to `0.0%` and `reverb` / `msort-strings` turning slightly positive.
    - MPL / `parallel-ml-bench`: geomean tightens to `-1.0%` to `+0.1%`, shifting from `4 / 14 / 3` to `2 / 19 / 0` (zero cross-core geomean regressions $>2\%$).
  - One-sentence takeaway (plus optional footnote on `-chunkify func`): once chunk-boundary noise is controlled, `tuple`-`PreFlatten` is neutral-to-slightly-positive (`~0%`–`1%`), confirming that `Chunkify` sensitivity dominates default results.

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
> **Reading the per-benchmark spread plot:** Each benchmark is measured across 10 core counts (`1, 2, 4, 8, 16, 32, 64, 80, 128, 160`). The **dot** is its geometric mean across all 10 core counts, the **shaded box** is the **interquartile range (IQR)** — the middle 50% of core counts (25th to 75th percentile, filtering out extreme single-core-count spikes) — and the **whiskers** span the full min–max range across core counts. A box sitting cleanly off zero (`bfs`, `delaunay`) signals a consistent cross-core shift, whereas a box near zero with long whiskers (`tokens`, `msort-strings`) signals an isolated spike on 1–2 core counts.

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
**(a) MLton / `mlton` — default vs. `-chunkify one` (rotated)**
![MLton / mlton default vs chunkify_one](eval_options/charts/tuple_controls_mlton_run_vert.png)

**(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one` (rotated)**
![MLton / parallel-ml-bench default vs chunkify_one](eval_options/charts/tuple_controls_pbench_mlton_run_vert.png)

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
