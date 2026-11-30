# mpl-opt-writeup

LaTeX source, benchmark data, and chart/table analysis scripts for the Master's thesis *Cache-efficient Memory Layouts in Standard ML*.

## Implementation Repositories & Commits

> **Naming note:** The `CallFlatten` pass described in the thesis was originally named `PreFlatten` during development. In the compiler implementations, CLI flags (e.g., `-disable-pass '(preFlatten.*)'`), raw benchmark logs, and internal filenames/identifiers in this repository (e.g., `latex/chapters/preflatten.tex`, `--table preflatten`), it still appears under the name `preFlatten` / `PreFlatten`.

- **MLton fork ([`pscollins/mlton`](https://github.com/pscollins/mlton))**
  - Main implementation and benchmark data (`debug-experiments-2`): [`c79c6d35d9`](https://github.com/pscollins/mlton/tree/c79c6d35d911db3f276029f0be4a5418a5a4cbba)
    - `CallFlatten` (`preFlatten`): [`mlton/ssa/pre-flatten.fun`](https://github.com/pscollins/mlton/blob/c79c6d35d911db3f276029f0be4a5418a5a4cbba/mlton/ssa/pre-flatten.fun)
    - `ShallowFlatten`: [`mlton/ssa/shallow-flatten.fun`](https://github.com/pscollins/mlton/blob/c79c6d35d911db3f276029f0be4a5418a5a4cbba/mlton/ssa/shallow-flatten.fun)
  - `-O1` C-codegen block-permutation noise experiment (`no-op-experiment`, adds `-c-codegen-permute-entries`): [`fb79b96074`](https://github.com/pscollins/mlton/commit/fb79b960749ed5fcd73dd439314bdc74d848f352)

- **MPL fork ([`pscollins/mpl`](https://github.com/pscollins/mpl))**
  - Main implementation and control modes (`add-post-only`): [`3d172684c3`](https://github.com/pscollins/mpl/tree/3d172684c3b1bb071be1914b163409ba8c6d9a27)
    - `CallFlatten` (`preFlatten`): [`mlton/ssa/pre-flatten.fun`](https://github.com/pscollins/mpl/blob/3d172684c3b1bb071be1914b163409ba8c6d9a27/mlton/ssa/pre-flatten.fun)
    - `ShallowFlatten`: [`mlton/ssa/shallow-flatten.fun`](https://github.com/pscollins/mpl/blob/3d172684c3b1bb071be1914b163409ba8c6d9a27/mlton/ssa/shallow-flatten.fun)

- **Parallel benchmark suite ([`pscollins/parallel-ml-bench`](https://github.com/pscollins/parallel-ml-bench))**
  - Main benchmark harness and collected results (`debug-experiments-2`): [`083e1d1358`](https://github.com/pscollins/parallel-ml-bench/tree/083e1d13583a2cfd8cc74f0bf5174abfe7fec10f)
  - Synchronous-GC control configuration (`sync-gc`): [`185e4446d7`](https://github.com/pscollins/parallel-ml-bench/tree/185e4446d7b4a80bf8551dd17a04445692d5f960)
  - Fixed-iteration control configuration (`fixed-iters`): [`4481defd1e`](https://github.com/pscollins/parallel-ml-bench/tree/4481defd1ee3e38114a9bb75eb652accccacb9fe)

## Building

```bash
# Regenerate thesis charts
cd analysis && SOURCE_DATE_EPOCH=0 ./env/bin/python ./build_thesis_charts.py --config config.json

# Build thesis PDF (latex/solution.pdf)
make -C latex solution
```
