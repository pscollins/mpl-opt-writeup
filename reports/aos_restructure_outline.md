# Outline: Restructuring `AoS-ShallowFlatten` in `latex/chapters/evaluation.tex`

This outline rearranges `\section{AoS-\texttt{ShallowFlatten}}` to match the 4-part structure of `\section{\texttt{tuple}-\texttt{PreFlatten}}` and `\section{\texttt{ConApp}-\texttt{PreFlatten}}`:

1. **Section intro** (configuration bullets)
2. **`\subsection{Overview}`** (1-page 3-panel default runtime composite + summary prose)
3. **`\subsection{Deep Dives}`** (MPL-only: `quickhull` vs. `linearrec` — IR changes, merged microarchitectural tables, GC/runtime controls)
4. **`\subsection{Results under \texttt{sync\_gc}}`** (controlled overview chart + takeaway)

Plus corresponding detailed charts in `latex/chapters/appendix_evaluation.tex`.

---

## 1. `\section{AoS-\texttt{ShallowFlatten}}` — Intro

- Short bulleted configuration list matching `tuple-PreFlatten` and `ConApp-PreFlatten`:
  - Runs `ShallowFlatten` in Array-of-Structs (`AoS`) mode.
  - Targets homogeneous containers-of-tuples with at most $N$ elements *(TODO: confirm 3 vs. 4 elements — deprecated draft line 1006)*.
  - Runs before `Flatten` (so downstream `Flatten` / `Simplify` passes can eliminate temporary tuple allocations introduced at array reads/writes).

---

## 2. `\subsection{Overview}`

- **Pointer paragraph** to `fig:aos_default_overview` and the detailed appendix section `\cref{sec:detailed_aos_flatten}`:
  - `\cref{fig:appendix_aos_mlton}` (MLton / `mlton`)
  - `\cref{fig:appendix_aos_parallel_bench}` (MLton / `parallel-ml-bench`)
  - `\cref{fig:appendix:aos_parallel_bench_mpl}` and `\cref{fig:appendix:aos_parallel_bench_mpl_summary}` (MPL / `parallel-ml-bench` trellis + summary/binary size)
- **Full-page 3-panel composite (`figure[p]`, `fig:aos_default_overview`)** — keeping the 1-bar MLton panel for symmetry with `tuple` and `ConApp`:
  - **(a)** `../analysis/charts/thesis/aos_default_mlton_run_vert.pdf` — MLton / `mlton` suite (1/45 impacted: `flat-array`; detailed results in `\cref{fig:appendix_aos_mlton}`)
  - **(b)** `../analysis/charts/thesis/aos_default_pbench_mlton_run_vert.pdf` — MLton / `parallel-ml-bench` (11/34 impacted; detailed results in `\cref{fig:appendix_aos_parallel_bench}`)
  - **(c)** `../analysis/charts/thesis/aos_default_mpl_run_dots.pdf` — MPL / `parallel-ml-bench` (11/34 impacted; detailed results in `\cref{fig:appendix:aos_parallel_bench_mpl,fig:appendix:aos_parallel_bench_mpl_summary}`)
- **Summary prose:**
  - **MLton / `mlton`:** essentially a no-op, modifying only `flat-array` (`-0.3%` run time, `+1.7%` compile time, `0.0%` binary size).
  - **MLton / `parallel-ml-bench`:** strong overall win (`-11.4%` geomean, best `-64.5%` on `linearrec`), with one noisy regression (`linefit-opt`, `+16.1%`, 95% CI `[-0.8, +39.4]`).
  - **MPL / `parallel-ml-bench`:** clear win at low core counts (`-12.5%` geomean at 1c), attenuating to `-3.5%` at 32c as high-core variance dominates (e.g., `linearrec` swinging to `+23.5%` at 160c with 95% CI `[-32.6, +118.0]`).
  - **Compile time & binary size:** brief note summarizing overhead across measured suites, referencing `\cref{sec:detailed_aos_flatten}`.

---

## 3. `\subsection{Deep Dives}`

- **Selection bullet list** (MPL-only, paying off the forward reference to `linearrec` in `ConApp-PreFlatten`, `evaluation.tex` lines 910–912):
  - For MPL, `quickhull` shows a large, consistent performance improvement across core counts.
  - For MPL, `linearrec` shows a large win at low core counts (`-54.1%` at 1c) that turns into a noisy loss at high core counts (`+23.5%` at 160c, CI spanning >150 pp).

### `\subsubsection{\texttt{quickhull} vs.\ \texttt{linearrec} (MPL)}`
*(Mirrors `\subsubsection{\texttt{delaunay} vs \texttt{bfs} (MPL)}` in `tuple-PreFlatten`.)*

- **Brief benchmark intro:**
  - `quickhull`: 2D convex hull via recursive index filtering/partitioning over a `points: (float * float) array`.
  - `linearrec`: first-order linear recurrence via parallel prefix scan over a sequence of 2D points.
  - **Key structural contrast** (from deprecated draft lines 1142–1148): `quickhull` allocates its array-of-tuples only once at startup (outside the timed region), whereas `linearrec` allocates temporary arrays-of-tuples during the timed prefix scan — meaning `quickhull` isolates codegen/memory-layout effects while `linearrec` also exposes interactions with the MPL garbage collector.

- **`\paragraph{Observed IR changes: \texttt{quickhull}}` & `\paragraph{Observed IR changes: \texttt{linearrec}}`** *(or combined `\paragraph{Observed IR changes}`)*:
  - Reuse/adapt the code illustrations from deprecated draft lines 1054–1140 *(TODO when drafting: decide whether to convert Python pseudocode to boxed SML `minted` figures matching `fig:compare_delaunay_parfor` / `fig:wc_input1_code`)*.
  - Explain the AoS transformation on `points` in `quickhull` and inside `parallel_scan` in `linearrec`, noting that downstream passes eliminate the temporary tuples so `ShallowFlatten` introduces no new allocations.
  - State expected microarchitectural impact *(TODO when drafting: resolve `\hl{TODO LINK TO THE MEAT SECTION}` from line 1156 to the appropriate `\cref` in `shallowflatten.tex`)*: shorter dependent load chains (`3 -> 2` for `quickhull`, `2 -> 1` for `linearrec`), full cache-line utilization, plus eliminated per-element tuple allocation & GC work in `linearrec`.

- **`\paragraph{Microarchitectural effects: \texttt{quickhull}}`**:
  - **Table (`tab:uarch_quickhull`):** combine the old 1-core and 160-core tables (deprecated draft lines 1210–1266) into the 6-column side-by-side format of `tab:uarch_delaunay` and `tab:uarch_bfs`.
  - **Prose** (from deprecated draft lines 1163–1179):
    - 1 core: L1 D-cache miss `-1.3 pp`, LLC load miss `-15.1 pp`, backend-bound `-5.9 pp` (`45.8% -> 39.9%`), total instructions `-24.95%`, runtime `-26.00%`.
    - 160 cores: memory contention amplifies the win — backend-bound drops `-14.9 pp` (`67.3% -> 52.4%`), retiring rises `+7.6 pp` (`19.6% -> 27.2%`), IPC jumps `+40.0%` (`0.50 -> 0.70`), runtime `-43.63%`.

- **`\paragraph{Microarchitectural effects: \texttt{linearrec}}`**:
  - **Table (`tab:uarch_linearrec`):** combine the old 1-core and 160-core tables (deprecated draft lines 1270–1326) into the same 6-column side-by-side format.
  - **Prose** (from deprecated draft lines 1181–1206):
    - 1 core: massive `-72.86%` reduction in instructions (eliminating per-element tuple allocation and GC work); remaining work is the memory-bound scan (IPC `3.20 -> 1.75`, retiring `63.8% -> 34.8%`, backend-bound `28.5% -> 54.9%`, L1 miss `+1.1 pp` vs. LLC miss `-4.2 pp`), cutting runtime in half (`-50.44%`).
    - 160 cores: retiring (`+3.3 pp`) and backend-bound (`-3.3 pp`) both improve, yet task clock (`+41.99%`) and instructions (`+46.37%`) jump sharply — indicating a runtime/GC effect rather than a memory-hierarchy regression.
    - *(TODO when drafting: resolve the `\hl{TODO}` notes on lines 1202–1206 regarding GC/IPC/bad-spec and `perf record`.)*

- **`\paragraph{Controlling for GC and runtime effects: \texttt{quickhull}, \texttt{linearrec}}`** *(mirrors `\paragraph{Downstream interactions: \texttt{delaunay}, \texttt{bfs}}`)*:
  - **Per-trial scatter plot (`fig:quickhull_linearrec_aos_scatter_plot`):**
    - (a) `../analysis/charts/thesis/quickhull_default_aos_mpl_parallel_ml_bench_scatter.pdf`
    - (b) `../analysis/charts/thesis/linearrec_default_aos_mpl_parallel_ml_bench_scatter_nolegend.pdf`
    - Observation: `quickhull` is stable trial-to-trial across core counts; `linearrec` is strongly bimodal on both baseline and test sides.
  - **Hypothesized mechanism** (from deprecated draft lines 1335–1350):
    - MPL GC pauses a worker thread; in a uniformly balanced fork-join tree like `linearrec`, a pause higher in the tree lands on the critical path and stalls child task fanout *(TODO when drafting: decide on `\hl{TODO: need a diagram here}` from line 1349)*.
    - *(Note: drop the `fixed_iters` / fixed-trial discussion and plots from the deprecated draft, as that data is suspect.)*
  - **Two control experiments** (keeping only the 3-panel focus plots inline here; full trellises move to the Appendix):
    1. **Synchronous GC (`sync_gc`):**
       - Setup: runtime flags `max-cc-depth 0 min-collection-depth 1` + timed `MLton.GC.Collect` call at the start of each benchmark iteration (controls pause placement without excluding GC cost from timing; note caveat that it removes MPL's async GC heuristics).
       - Figure: `../analysis/charts/thesis/aos_sync_gc_focus.pdf` (`fig:quickhull_linearrec_aos_sync_gc`).
       - Completely eliminates high-core degradation and noise: both `quickhull` and `linearrec` (and the suite geomean) improve monotonically with core count.
    2. **Methodology sanity check (`-chunkify one`):**
       - Figure: `../analysis/charts/thesis/aos_chunkify_one_focus.pdf` (`fig:quickhull_linearrec_aos_chunkify_one`).
       - Because `ShallowFlatten` does not introduce new functions/chunk boundaries, `-chunkify one` should be neutral — confirmed across focus benchmarks and geomean, validating the control used in the `PreFlatten` sections. Pointer to full appendix trellis.

---

## 4. `\subsection{Results under \texttt{sync\_gc}}`
*(Mirrors `\subsection{Results under \texttt{-chunkify one}}` in `tuple-PreFlatten` and `ConApp-PreFlatten`.)*

- **Opening argument:** based on the deep dive, measuring MPL under `sync_gc` isolates the algorithmic/memory-layout impact of AoS-`ShallowFlatten` from high-core GC-pause placement noise (while acknowledging that it disables MPL's asynchronous GC heuristics). Point to detailed appendix results in `\cref{sec:detailed_aos_sync_gc}` (`\cref{fig:appendix:aos_sync_gc_parallel_bench_mpl,fig:appendix:aos_sync_gc_parallel_bench_mpl_summary}`).
- **Figure (`fig:aos_sync_gc_overview`):**
  - `../analysis/charts/thesis/aos_sync_gc_mpl_run_dots.pdf` — MPL / `parallel-ml-bench` (`11/34` impacted; single figure since `sync_gc` is MPL-only).
- **Summary & takeaway:**
  - Eliminating GC-pause placement variance turns AoS-`ShallowFlatten` into a large, consistent win across the suite that scales strongly with core count: geomean improves from `-10.2%` at 1 core to `-49.3%` at 160 cores (up to `-97.0%` on `quickhull` at 128 cores).
  - Note the sole meaningful regression (`ocaml-game-of-life`, `+13.3%` at 1c).

---

## 5. Matching Appendix Additions (`latex/chapters/appendix_evaluation.tex`)

Add `\section{AoS-\texttt{ShallowFlatten}} \label{sec:detailed_aos_flatten}` following the exact structure of `tuple` and `ConApp`:

- **`\subsection{Default Configuration}`**
  - `aos_mlton_shared.pdf` (`fig:appendix_aos_mlton`)
  - `aos_parallel_bench_mlton_shared.pdf` (`fig:appendix_aos_parallel_bench`)
  - `aos_parallel_bench_run_mpl_vs_mpl_trellis.pdf` (`fig:appendix:aos_parallel_bench_mpl`)
  - `aos_parallel_bench_mpl_summary.pdf` (`fig:appendix:aos_parallel_bench_mpl_summary`)
- **`\subsection{\texttt{sync\_gc} Configuration} \label{sec:detailed_aos_sync_gc}`**
  - `aos_sync_gc_parallel_bench_run_mpl_vs_mpl_trellis.pdf` (`fig:appendix:aos_sync_gc_parallel_bench_mpl`)
  - `aos_sync_gc_parallel_bench_mpl_summary.pdf` (`fig:appendix:aos_sync_gc_parallel_bench_mpl_summary`)
- **`\subsection{\texttt{-chunkify one} Configuration} \label{sec:detailed_aos_chunkify_one}`** *(archiving the `-chunkify one` sanity-check trellis moved out of the main text; `fixed_iters` dropped)*
  - `aos_chunkify_one_parallel_bench_run_mpl_vs_mpl_trellis.pdf` (`fig:appendix:aos_chunkify_one_parallel_bench_mpl`)
  - `aos_chunkify_one_parallel_bench_mpl_summary.pdf` (`fig:appendix:aos_chunkify_one_parallel_bench_mpl_summary`)

---

## Open TODOs to Resolve When Drafting

1. Confirm AoS max tuple arity (**3 vs. 4 elements**, old `evaluation.tex` line 1006).
2. Add the proper `\cref` back to the `ShallowFlatten` motivation/mechanism section (old line 1156).
3. Decide whether to convert the `quickhull` / `linearrec` Python pseudocode snippets into boxed SML `minted` figures to match `tuple` and `ConApp`.
4. Resolve the `linearrec` GC/IPC/bad-spec `\hl{TODO}` notes (old lines 1202–1206).
5. Decide whether to add a fork-join GC pause diagram (old line 1349) or explain it purely in prose.
6. Check exact compile-time / binary-size geomeans for AoS to include in the Overview summary paragraph.
