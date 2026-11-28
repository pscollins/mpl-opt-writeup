# Evaluation Layout — Option 1: Single-Page Runtime-Only Composites (`Tuple Flattening`)

High-level structure using two single-page, **runtime-only** 3-subfigure composites (one for **Default**, one for **With Controls**). Compile time and binary size are mentioned in one line of prose (or a small overhead table) and archived with the full 21-panel MPL trellises in the Appendix.

## Proposed Prose Outline

- **5.3 Tuple Flattening (intro)**
  - Configuration bullets: runs after `Flatten` (avoid duplicating what `Flatten` already fixes), tail calls only, caps recursive specialization at 10 iterations (`\cref{fig:preflatten_recurse}`).
- **5.3.1 Default Configuration: Summary**
  - Point to the 1-page runtime composite covering all three compiler/suite pairs (and note full 21-panel MPL trellis + compile-time/binary-size charts in the Appendix).
  - Summarize each panel briefly:
    - MLton / `mlton`: broadly neutral (`-0.4%` geomean, all within $\pm 5\%$).
    - MLton / `parallel-ml-bench`: `+4.2%` geomean regression, driven by noisy `reverb` (`+18.2%`, 40% CI) and sharp regressions like `ocaml-lu-decomp` (`+14.0%`).
    - MPL / `parallel-ml-bench`: near-zero geomean (`-0.8%` to `+0.9%`), but the per-benchmark spread shows consistent opposite-sign outliers (`bfs` win on the left, `delaunay` loss on the right).
  - One-line code-bloat sanity check: compile time (`+2.0%` geomean) and binary size (`+1.7%`–`+2.1%` geomean) remain small despite function cloning.
  - Motivate the investigations below: check `reverb` noise first, then dissect `delaunay` vs. `bfs`.
- **5.3.2 Investigations**
  - **Investigation 0 (`reverb` variance):** Per-trial scatter plot shows $>2\times$ bimodal run-to-run variance on *both* baseline and test sides — noise is inherent to the benchmark, not introduced by `PreFlatten`.
  - **Investigation 1 (`delaunay` vs. `bfs` — observed IR changes):** Summarize modified functions (`parfor` right-branch specialization in both; `parVisitMany` + `sumOfOutDegrees` in `bfs`). Note why `bfs` win is plausible, while `delaunay`'s consistent low-core regression is hard to explain from the IR diff alone.
  - **Investigation 2 (`delaunay` vs. `bfs` — microarchitectural effects):** Walk through `perf stat` (1c and 160c): both workloads are predominantly backend-bound; `delaunay` 1c loses because `+13.2%` instruction bloat outweighs `+8.9%` IPC; `bfs` 1c wins because `+8.1%` IPC and `-2.5 pp` backend-bound reduction outweigh `+2.0%` instructions. Branch misprediction breakdown confirms $>95\%$ conditional (algorithmic), not indirect jump-table overhead.
  - **Investigation 3 (controlling for `Simplify` vs. `Chunkify`):** Separate the three effects (actual flattening, extra `Simplify` pass via baseline fixup, and `Chunkify` boundary shifts via `-chunkify one`). Show via `bfs` and `delaunay` that baseline fixup tracks default, while `-chunkify one` makes both virtually neutral — proving chunk-boundary perturbation was the primary driver.
- **5.3.3 With Controls (`-chunkify one`)**
  - Present the 1-page paired `default` vs. `-chunkify one` composite across all three suites (pointing to the full `-chunkify one` MPL trellis and compile/size charts in the Appendix).
  - Walk through how controlling for `Chunkify` resolves the anomalies:
    - MLton / `mlton`: remains near-neutral (`+1.0%` geomean, all $<3\%$).
    - MLton / `parallel-ml-bench`: `+4.2%` regression flips to a `-0.8%` geomean win; `ocaml-lu-decomp` drops from `+14.0%` to `0.0%`, and `reverb` / `msort-strings` turn slightly positive.
    - MPL / `parallel-ml-bench`: geomean stabilizes to `-1.0%` to `+0.1%`, with almost all benchmarks within $\pm 2\%$ (zero cross-core geomean losses $>2\%$).
  - One-sentence takeaway (plus optional footnote on `-chunkify func`): once chunk-boundary noise is removed, `tuple`-`PreFlatten` is neutral-to-slightly-positive (`~0%`–`1%`), showing that MLton's default `Chunkify` heuristic is the main obstacle.

---

## 5.3 Tuple Flattening

### 5.3.1 Default Configuration: Summary

#### Full-Page LaTeX Mockup (`figure[p]`, 3 rotated runtime-only subfigures at `0.88\textwidth`)
![Option 1 — Default Configuration 1-page runtime composite](eval_options/option1_page-2.png)

#### Individual Charts
**(a) MLton / `mlton` (7/45 impacted — runtime only, rotated)**
![MLton / mlton default runtime](eval_options/charts/tuple_default_mlton_run_vert.png)

**(b) MLton / `parallel-ml-bench` (11/34 impacted — runtime + 95% CIs, rotated)**
![MLton / parallel-ml-bench default runtime](eval_options/charts/tuple_default_pbench_mlton_run_vert.png)

**(c) MPL / `parallel-ml-bench` (21/34 impacted — geomean across cores + per-benchmark spread)**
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

#### Full-Page LaTeX Mockup (`figure[p]`, 3 rotated runtime-only subfigures at `0.92\textwidth`)
![Option 1 — With Controls 1-page runtime composite](eval_options/option1_page-5.png)

#### Individual Charts
**(a) MLton / `mlton` — default vs. `-chunkify one` (rotated)**
![MLton / mlton default vs chunkify_one](eval_options/charts/tuple_controls_mlton_run_vert.png)

**(b) MLton / `parallel-ml-bench` — default vs. `-chunkify one` (rotated)**
![MLton / parallel-ml-bench default vs chunkify_one](eval_options/charts/tuple_controls_pbench_mlton_run_vert.png)

**(c) MPL / `parallel-ml-bench` — geomeans (default vs. baseline fixup vs. `-chunkify one`)** ([PDF](../analysis/charts/thesis/tuple_exp_geomeans.pdf))
![MPL geomeans default vs fixup vs chunkify_one](eval_options/charts/tuple_exp_geomeans.png)

---

### Scalability Check: Same 1-Page Layout on `ConApp` (23 / 34 / 34 Benchmarks)

Because vertical bars keep figure height constant regardless of benchmark count, the exact same 1-page composite layout fits `ConApp` cleanly too:

![ConApp stress test — Default 1-page composite](eval_options/conapp_stress_page-1.png)
![ConApp stress test — With Controls 1-page composite](eval_options/conapp_stress_page-2.png)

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
