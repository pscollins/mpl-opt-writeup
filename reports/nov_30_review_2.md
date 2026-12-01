# Final-Draft Thesis Review (Pass 2 — November 30, 2026)

This report presents a comprehensive second-pass audit of the thesis (`latex/solution.tex`, `latex/defs.tex`, `latex/abstract.tex`, `latex/chapters/*.tex`, `latex/references.bib`, and `latex/solution.pdf`), cross-checked against:
- **Compiler & benchmark repositories:** `/home/patrick/code/mpl` (`d3fd963e4`), `/home/patrick/code/mlton` (`55fdc6c2b`), and `/home/patrick/code/parallel-ml-bench` (`b043c5ca5`).
- **Quantitative data & plotting scripts:** `/home/patrick/code/mpl-opt-writeup/analysis/` (all 20 JSONL datasets in `config.json`, `perf_summary.json`, `o1_instability_sweep.jsonl`, `o1_codegen_permute_sweep.jsonl`, `build_summary_tables.py`, `build_thesis_charts.py`, `build_charts_lib.py`, and `plot_o1_instability.py`).
- **External cited literature:** All 39 bibliography entries in `solution.bbl`.

Per `reports/prompts.md`, **no thesis source, bibliography, or analysis files were modified**, and all suggestions explicitly rejected or intentionally skipped in `reports/nov_30_review.md` have been excluded.

---

## Overall Assessment & Top Priorities

The manuscript is in very strong shape following the first review pass:
- **Build & Cross-References:** Zero LaTeX errors, zero `Overfull \hbox` warnings, zero Biber warnings, zero Pygments lexer errors across all `minted` blocks, zero active `TODO`/`\hl` markers, and all 293 `\label`s / 242 cross-references resolve cleanly.
- **Quantitative Tables:** Every cell of Summary Tables 5.1–5.3, Microarchitectural `perf` Tables 5.4–5.9 (396 cells), `-O1` Instability Tables 5.10–5.13 (128 cells), and the GC race-window arithmetic in Figure 5.20 was recomputed from the raw JSONL/JSON data and verified **100% exact**.
- **Captions:** Figure caption verbosity has been cleaned up across the entire thesis (every figure caption is $\le 44$ words, apart from Figure 4.9's intentional 55-word symbol legend and the self-contained Table 5.2/5.3 captions).

If triaging before final submission, the **highest-priority items** are:

1. **Rebuild `latex/solution.pdf` & fix the CLI `--` en-dash ligature (`evaluation.tex:108`):**
   - `latex/chapters/conclusion.tex` (`18:56`) is newer than `latex/solution.pdf` (`18:48`), so page 105 of `solution.pdf` still shows pre-edit text (`"monotonically"`, etc.).
   - Switching `\ttdefault` to `lmtt` (`defs.tex:50`) enabled T1 typewriter ligatures, causing `\texttt{--delay=-1 --control=fifo}` at [evaluation.tex:108](../latex/chapters/evaluation.tex#L108) (`solution.pdf` p. 65 / numbered p. 53) to render with single en-dashes (`–delay=-1 –control=fifo`) instead of double hyphens `--`.
2. **Align `-O1` noise swing summary numbers across Abstract, Introduction, and §5.7 (`abstract.tex:33`, `introduction.tex:91-92`, `evaluation.tex:2114-2116`):**
   - Experiment 1 (GCC `-fpatchable-function-entry` NOP padding) peaks at **`56.04%`** (`O1`, `57.03%` under `O1_align`), while Experiment 2 (permuting MLton backend entry blocks) peaks at **`41.57%`** CPU cycles (`40.33%` wall time). Currently [introduction.tex:91-92](../latex/chapters/introduction.tex#L91-L92) attributes **`50%`** swings to *"no-op changes to end-stage MLton IR"*, and [evaluation.tex:2115](../latex/chapters/evaluation.tex#L2115) writes **`50%`** for Experiment 1 before citing **`56%`** at lines `2166, 2171, 2193, 2316`.
3. **Fix two formal rewrite issues (`preflatten.tex` Fig. 3.11 & `shallowflatten.tex` Fig. 4.7) and three SSA single-assignment slips (`shallowflatten.tex` Fig. 4.11b/c, `background.tex` Fig. 2.24b):**
   - In `CallFlatten` ([preflatten.tex:916-918, 969-983](../latex/chapters/preflatten.tex#L916-L983)), $`[\![\, F_j \,]\!]_\sigma^{\vec{d}}`$ emits unrewritten blocks $`B_0 \cdots B_k`$ (so hitting `"limit reached"` returns specialized functions with unrewritten bodies), while on step 2 $`\mathcal{D}(F') = \emptyset`$ unconditionally because $`f_{j,\vec{d}} \notin \operatorname{dom}(\sigma)`$.
   - In `ShallowFlatten` ([shallowflatten.tex:842-848](../latex/chapters/shallowflatten.tex#L842-L848)), $`[\![\, \tau \,]\!]_\Phi`$ omits recursive descent into `\tau_0 ref` (unlike `shallow-flatten.fun:135, 216-217`), leaving types like `((int * int) array) ref` unflattened.
   - In [shallowflatten.tex:1147-1151, 1186-1191](../latex/chapters/shallowflatten.tex#L1147-L1191) (`fig:soa_eq_orig` and `fig:soa_eq_bad`), `eq: bool` is bound in `bb0` and re-bound in dominated `block join(eq: bool):` (already fixed via `eq0`/`eq1` in `fig:soa_eq_good`).
4. **Correct compiler/benchmark factual slips uncovered against `mpl`, `mlton`, and `parallel-ml-bench`:**
   - **Checked-out `mpl` compiler bug (`mpl/mlton/ssa/flatten.fun:323-324`):** Commit `78555d580eb` accidentally added a reverse `Rep.coerce (r2, r1)` in `Flatten`'s `Cases.Con` arm in `mpl` (unlike stock `mlton`), turning `Con` $\to$ `Case` into an **undirected** constraint edge in MPL (see §1.1).
   - **`SXML` description ([background.tex:2308-2311](../latex/chapters/background.tex#L2308-L2311)):** Claims *"all that has been removed are the `module` constructs"*, contradicting [background.tex:63](../latex/chapters/background.tex#L63) (polymorphism, nested patterns, records, and exceptions are all removed before `Polyvariance`).
   - **`DeepFlatten` poisoning example ([background.tex:2251-2255](../latex/chapters/background.tex#L2251-L2255)):** Copying tuples between two flattenable containers does **not** poison `DeepFlatten` in `deep-flatten.fun`; passing elements across basic-block/function formals does.
   - **`KnownCase` vs. `Shrink` ([preflatten.tex:279-282, 345-394](../latex/chapters/preflatten.tex#L279-L282)):** `knownCase1` is disabled and `knownCase2` runs 19 passes *after* `Flatten`; `Shrink` (`preFlattenPostSteps = [Shrink]`) is what eliminates same-function `ConApp` + `Case` before `Flatten`.
   - **`delaunay` `makeTreeBounded` ([evaluation.tex:389-390](../latex/chapters/evaluation.tex#L389-L390)):** `DT.triangulate` builds and rebuilds the quadtree *inside* the timed region (up to `numDone <= n / 10`), not outside it.
   - **`sync_gc` ([evaluation.tex:1751-1753, 1802](../latex/chapters/evaluation.tex#L1751-L1753)):** Says *"automatic GC is disabled"*, whereas `max-cc-depth 0 min-collection-depth 1` disables **concurrent** GC (matching [evaluation.tex:154](../latex/chapters/evaluation.tex#L154)); automatic local GC still runs on heap overflow.
5. **Fix the remaining visual/typo glitches (`preflatten.tex:13` `slighly`, `preflatten.tex:825` standalone `\cref` fragment, `related_work.tex:29` `an parallel`, 5-column Appendix trellis `64`/`80` tick overlap, and p. 104 1-line widow page).**

---

## Part 1: Compiler, Runtime, Benchmark, & Quantitative Findings

### 1.1 Compiler & Runtime Claims Cross-Checked Against `mpl` and `mlton`

1. **Important Repository Finding — Accidental Undirected `Cases.Con` Edge in Checked-Out `MPL`'s `Flatten` Pass (`/home/patrick/code/mpl/mlton/ssa/flatten.fun:308-325` vs. [background.tex:10-15, 1632-1633](../latex/chapters/background.tex#L1632-L1633)):**
   - **Thesis claim:** [background.tex:10-15](../latex/chapters/background.tex#L10-L15) states MLton and MPL are interchangeable unless noted, and [background.tex:1632-1633](../latex/chapters/background.tex#L1632-L1633) states that in `Flatten`, a `datatype` constructor payload $\to$ `case` target `block` formal parameter is a **directed** edge.
   - **Stock MLton (`mlton/mlton/ssa/flatten.fun:182-185`):** Matches the thesis (`Rep.coerces (conArgs con, labelArgs label)`).
   - **Checked-out MPL (`mpl/mlton/ssa/flatten.fun:323-324`):** Diagnostic commit `78555d580eb` (*"better diag explinations"*) wrote two-way `Rep.coerce (r1, r2); Rep.coerce (r2, r1)` in `Case {cases = Cases.Con cases, ...}`! In that `mpl` checkout, an unflattenable `case` branch parameter propagates `Top` *backwards* to the `datatype` constructor itself (making the `Rep.isFlat r` $`\land \neg\text{Rep.isFlat}\; r'`$ coercion-block path in `doitCaseCon` at `mpl/mlton/ssa/flatten.fun:461-476` unreachable).
   - **Recommendation:** No thesis prose change is needed if stock MLton/MPL semantics are intended (the thesis accurately describes stock MLton/MPL prior to `78555d580eb`), or add a brief footnote if the `mpl` benchmark binary included `78555d580eb`. (Worth fixing in `mpl` regardless!)

2. **`CoreML`, `XML`, `SSA`, and `SSA2` Pipeline Descriptions ([background.tex:59-68](../latex/chapters/background.tex#L59-L68)):**
   - **[background.tex:59-62](../latex/chapters/background.tex#L59-L62):** States `XML` *"adds explicit typing to `CoreML` (but retains polymorphism)"*. In `mlton/core-ml/core-ml.sig:52, 122, 160-181`, `Elaborate` (`AST -> CoreML`) *already* performs full Hindley–Milner type inference and attaches an explicit `Type.t` to every `CoreML.Exp.t` and `CoreML.Pat.t`; what `Defunctorize` (`CoreML -> XML`) adds is explicit System-F-style type abstractions/applications (`tyvars`/`targs`) alongside pattern-match compilation and record desugaring. Consider changing *"adds explicit typing to `CoreML`"* to *"makes polymorphic type abstractions and applications explicit (and compiles nested pattern matching)"*.
   - **[background.tex:65](../latex/chapters/background.tex#L65):** Expands `SSA` as *"Single Static Assignment"* instead of standard *"Static Single Assignment"* (compare `\citet{ssa-paper}`, *"Efficiently computing static single assignment form..."*).
   - **[background.tex:67](../latex/chapters/background.tex#L67):** Describes `SSA2` by its passes (*"optimizes representations of `ref`s and container types"*) rather than what changes in the IR (unlike every other bullet in the list). In `ssa-tree2.sig`, `SSA2` generalizes tuples, constructors, `ref`s, and sequences into unified `Object` types with mutable fields and generalized `Base` (`Object` / `SequenceSub`) `Select`/`Update` statements (to enable `RefFlatten` and `DeepFlatten`).

3. **Self-Contradiction on What `SXML` Removes ([background.tex:2308-2311](../latex/chapters/background.tex#L2308-L2311) vs. [background.tex:63-64](../latex/chapters/background.tex#L63-L64)):**
   - Lines `2309-2311` state that in `SXML`, *"all that has been removed are the `module` constructs, which are irrelevant from the perspective of performance."*
   - By the time `Polyvariance` runs (`mlton/xml/sxml-simplify.fun:39`), `Monomorphise` (`XML -> SXML`) has **removed all parametric polymorphism** (as stated on line `63`), `Defunctorize` (`CoreML -> XML`) has compiled nested pattern matching and records, and `ImplementExceptions` (`sxml-simplify.fun:35`) has **eliminated exceptions**.
   - **Suggested fix:** Change the parenthetical to *"(polymorphism, modules, and exceptions have already been eliminated, so we can represent `SXML` snippets as monomorphic SML)."*
   - *(Note: We verified [background.tex:2589-2592](../latex/chapters/background.tex#L2589-L2592) against `mlton/xml/polyvariance.fun:254-264, 313-318, 398-417` — your claim that `Polyvariance` emits a fresh clone per callsite even when two calls pass the identical higher-order function argument is **100% accurate**.)*

4. **`DeepFlatten` Poisoning Example ([background.tex:2251-2255](../latex/chapters/background.tex#L2251-L2255)):**
   - Lines `2251-2255` give *"copying `tuple` objects between two containers, or capturing a `tuple` in a closure environment"* as examples of constructs that poison `DeepFlatten`.
   - In `mlton/mlton/ssa/deep-flatten.fun:691-701, 735-754, 968-993, 1077-1103`, **copying tuple elements between two flattenable containers does NOT poison `DeepFlatten`**: both element-wise `t = Array_sub(a1, i); Array_update(a2, j, t)` (lowered in `SSA2` to `Select`/`Update` on `SequenceSub`, linked via `Value.coerce`) and bulk `Array_copyArray` (`unifySequences`) keep both containers `Flat` and expand the copy into direct field-by-field scalar loads/stores.
   - What *actually* poisons `DeepFlatten` (aside from closure/constructor capture, which *is* accurate) is **passing a container element across any basic-block or function formal parameter** (`dontFlattenFormals`, `deep-flatten.fun:787-800`, which unconditionally marks all block and function arguments `NotFlat` — matching [shallowflatten.tex:22-24](../latex/chapters/shallowflatten.tex#L22-L24)!), or passing it to an opaque primitive (`MLton_eq`, `MLton_equal`, `MLton_size`, `Weak_new`).
   - **Suggested fix:** Replace *"copying `tuple` objects between two containers"* at [background.tex:2253](../latex/chapters/background.tex#L2253) with *"passing a `tuple` element as a basic-block or function argument"*.

5. **`KnownCase` vs. `Shrink` After `ConApp`-`CallFlatten` ([preflatten.tex:279-282, 345-394](../latex/chapters/preflatten.tex#L279-L282)):**
   - Prose (`lines 279-282`) and Figure 3.5 (`fig:simplify_known_case`) state that `KnownCase` eliminates the pushed-together `e: Env = con Env1(t)` + `case e of Env1(t0) => goto bb1(t0)` sequence so that `Flatten` can subsequently flatten `t: a * b` in Figure 3.6.
   - In `mlton/mlton/ssa/simplify.fun:98, 109-110, 129`, `knownCase1` is disabled (`execute = false`) and `knownCase2` runs **19 passes after `flatten`** (`line 110`). Instead, **`Shrink`** (`shrink.fun:939-942`), which `PreFlatten` invokes immediately in `preFlattenPostSteps = [Shrink]` (`pre-flatten.fun:1477, 1503, 1532`) *before* `Flatten`, folds same-function known `ConApp` + `Case` into a direct `goto` and deletes the dead `con Env1(t)`! (`KnownCase` handles non-trivial control-flow join/diamond cases later in the pipeline.)
   - **Suggested fix:** Attribute the immediate post-`CallFlatten` `ConApp` + `case` folding in [preflatten.tex:279-282](../latex/chapters/preflatten.tex#L279-L282) and Figure 3.5 to `Shrink` (optionally noting that `KnownCase` handles multi-block diamond/loop cases later in `SSA`).

6. **`CallFlatten` Iteration-Limit Behavior vs. `pre-flatten.fun` ([preflatten.tex:841-844, 980](../latex/chapters/preflatten.tex#L841-L844), [evaluation.tex:297-298, 749-750](../latex/chapters/evaluation.tex#L297-L298)):**
   - [preflatten.tex:841-844](../latex/chapters/preflatten.tex#L841-L844) says that if the iteration limit is reached, `CallFlatten` terminates and returns the newly created functions. In `pre-flatten.fun:1418`, reaching `recursiveFlattenSteps 0` with non-empty `cur` actually calls `Error.bug "Failed to converge"` (aborting compilation).
   - In addition, in `pre-flatten.fun:1406-1452`, `doExtractFunctions` (`recursiveFlattenSteps 10`) always converges in 1 step because `vm`/`vc` are fixed across the pass; multi-hop cascades across newly synthesized `bbBind` blocks are instead controlled by the outer `-pre-flatten-max-iters` flag (`1` in all benchmark configs). See §2.1 below for the corresponding formal rewrite fix in Figure 3.11.

7. **Unsupported `ShallowFlatten` Primitives Crash with `Option.valOf NONE` ([shallowflatten.tex:972-976](../latex/chapters/shallowflatten.tex#L972-L976)):**
   - Lines `973-976` state that the prototype *"emits an error"* if it encounters `Array_array`, `Array_cas`, `Array_copyArray`, `Array_copyVector`, or `Vector_vector` on a flattened container (and in Figure 4.7, `lines 849-860`, excluding them from $`\mathcal{P}_{\text{flat}}`$ causes $`[\![\, s \,]\!]_\Phi`$ to fall through to `otherwise`, rewriting their type argument without rewriting the primitive).
   - In `shallow-flatten.fun:1157-1170, 1200-1203`, `doesPolicyFlattenStatement` returns `true` for all 15 container prims while `doMaybeFlatten` returns `NONE` for those 5, so `valOf (doMaybeFlatten ...)` raises an uncaught SML `Option` exception (`Internal compiler error`) rather than emitting a clean diagnostic. Consider saying *"aborts compilation (raising an unhandled internal exception in our prototype)"* and adding a brief precondition to Figure 4.7's caption assuming input programs contain no unsupported container primitives on flattenable types.

8. **Heterogeneous vs. Homogeneous AoS Qualification ([shallowflatten.tex:1241-1242](../latex/chapters/shallowflatten.tex#L1241-L1242)):**
   - Lines `1241-1242` state: *"the `SSA` IR today is insufficiently expressive to implement the AoS transformation."* Since homogeneous AoS *is* implemented in `SSA` in this chapter, insert *"general"* or *"heterogeneous"* (*"implement the **general** AoS transformation"*).

9. **Max Flattened Tuple Width `W = 3` vs. `W = 4` on MLton Suite ([evaluation.tex:1001, 1837](../latex/chapters/evaluation.tex#L1001)):**
   - Prose states `ShallowFlatten` flattens homogeneous/arbitrary tuples of **at most three elements** (`maxWidthSameType:3`). While all `parallel-ml-bench` configs (`mpl-{aos,soa}.json`, `mlton-{aos,soa}.json`) used `maxWidthSameType:3`, the MLton sequential suite datasets in [analysis/config.json:10-11](../analysis/config.json#L10-L11) (`test_{aos,soa}_flatten_test_o3`) were run with `maxWidthSameType:4` (verified against `test_{aos,soa}_flatten_set_width_3` in `analysis/data/` to impact only `flat-array`, a 2-tuple benchmark, producing identical binaries). A 5-word parenthetical (*"(`maxWidthSameType:4` on the MLton suite, which yields identical binaries)"*) makes the provenance airtight.

10. **`sync_gc` Runtime Flag Description: `"automatic GC"` vs. `"concurrent GC"` ([evaluation.tex:1751-1753, 1802](../latex/chapters/evaluation.tex#L1751-L1753)):**
    - [evaluation.tex:154-155](../latex/chapters/evaluation.tex#L154-L155) accurately states `sync_gc` *"disables **concurrent** GC"*. However, [evaluation.tex:1751-1753](../latex/chapters/evaluation.tex#L1751-L1753) (*"we disable **automatic** GC by passing runtime flags `max-cc-depth 0 min-collection-depth 1`"* ) and [evaluation.tex:1802](../latex/chapters/evaluation.tex#L1802) (*"where **automatic** GC is disabled"*) say *"automatic GC"*.
    - In `mpl/runtime/gc/init.c:465-485` and `hierarchical-heap-collection.c:210, 254-268`, `max-cc-depth 0` disables **concurrent GC** on public ancestor heaps and `min-collection-depth 1` enables root-depth (`1`) local collection so `MLton.GC.collect ()` is not a no-op; **automatic local GC (`HM_HHC_collectLocal`) remains enabled** if any worker's local heap overflows during an iteration. Change *"automatic GC"* to *"concurrent GC"* at lines `1751` and `1802`.

11. **Minor Backend Ordering Detail in §5.7 ([evaluation.tex:2231-2251](../latex/chapters/evaluation.tex#L2231-L2251)):**
    - Lines `2246-2249` describe `Chunkify` and entry-block list construction as part of `Machine -> C`, whereas `Chunkify.chunkify` (`mlton/backend/backend.fun:164`) and per-chunk block list construction (`backend.fun:100-101, 1229`) happen during `RSSA -> Machine` (matching line `2232`!), and because `Chunk.newBlock` prepends onto a list ref without reversing, `Machine` blocks within each chunk appear in reverse `RSSA` DFS function order before C codegen iterates over entry blocks. None of this affects the experiment's validity; smoothing line `2246` keeps lines `2232` and `2246` consistent.

---

### 1.2 Benchmark Code Claims Cross-Checked Against `parallel-ml-bench`

1. **`delaunay`: `makeTreeBounded` Runs *Inside* the Timed Benchmark Region ([evaluation.tex:389-390](../latex/chapters/evaluation.tex#L389-L390)):**
   - **Thesis (`lines 389-390`):** Claims `makeTreeBounded` is *"one-time initialization logic, not included in the benchmarked region."*
   - **Actual (`parallel-ml-bench/mpl/bench/delaunay/main.sml:51`, `DelaunayTriangulation.sml:216-243, 261, 311, 325`):** `Benchmark.run "running delaunay" (fn _ => DT.triangulate input)` calls `DT.triangulate`, which builds and **repeatedly rebuilds** the nearest-neighbor quadtree via `NN.makeTree 16 pts` $\to$ `makeTreeBounded` *inside* the timed region (under `delaunay`'s internal `"nn-rebuild"` sub-timer). It accounts for only a small share of runtime because `shouldRebuild` (`line 222`) stops rebuilding once `numDone > n / 10`, not because it runs outside `Benchmark.run`.
   - **Suggested fix:** Replace *"is one-time initialization logic, not included in the benchmarked region"* with *"runs only during periodic nearest-neighbor quadtree rebuilds in the early rounds of triangulation ($\le n/10$ vertices), accounting for a negligible fraction of total benchmark time."*

2. **`delaunay` and `bfs`: Work Distribution vs. CAS Conflict Resolution ([evaluation.tex:379-381, 444-447](../latex/chapters/evaluation.tex#L379-L381)):**
   - **[evaluation.tex:379-381](../latex/chapters/evaluation.tex#L379-L381):** States both benchmarks *"achieve parallelism by allowing worker threads to opportunistically `claim` vertices from a shared pool via compare-and-swap primitives."* In `DelaunayTriangulation.sml:70-82, 171-208` and `NondetBFS.sml:99-139`, both distribute parallel tasks via standard **fork-join divide-and-conquer** (`ForkJoin.parfor` / `ForkJoin.par`) and use `Concurrency.casArray` to resolve conflicts on *target* vertices (`writeMax` priority reservation on mesh cavities in `delaunay`; `claim` on unvisited out-neighbors `parent[u]` in `bfs`), rather than pulling work items from a shared pool.
   - **[evaluation.tex:445-446](../latex/chapters/evaluation.tex#L445-L446):** Calls `parVisitMany` in `bfs` *"identical to `parfor`, with an identical flattening decision."* In `NondetBFS.sml:126-139`, `parVisitMany (offlo, offhi) (lo, hi)` takes **two** `(int * int)` range tuples rather than one; changing *"identical to `parfor`"* to *"analogous to `parfor`"* fixes the overstatement cleanly.

3. **`quickhull`: Flattened Intermediate `(int * int) array` Scan Buffers ([evaluation.tex:1082-1088](../latex/chapters/evaluation.tex#L1082-L1088) vs. [evaluation.tex:1205-1208](../latex/chapters/evaluation.tex#L1205-L1208)):**
   - Lines `1082-1088` state that in `quickhull`, `ShallowFlatten` flattens *only* the global `points : (real * real) array` allocated at startup. Later, lines `1205-1208` correctly note that `parSplit` (`MkPurishSplit.sml:31` $\to$ `OldDelayedSeq.sml:688-699`) dynamically allocates temporary `(int * int) array` prefix-scan buffers (`blockSums` and `partials`). Because `(int * int)` is a homogeneous 2-tuple within `maxWidthSameType:3`, `ShallowFlatten` **also flattens those `(int * int) array` scan buffers** on every recursive `parHull` call! Briefly mentioning them at `lines 1082-1088` (or noting that `points` is the primary flattened array, alongside small per-round `(int * int) array` scan buffers in `parSplit`) makes both passages completely consistent.

---

### 1.3 Quantitative & Prose-vs-Table Discrepancies

1. **`-O1` Instability Swing Inconsistency (`50%` vs. `56%` vs. `41.6%`) ([abstract.tex:32-33](../latex/abstract.tex#L32-L33), [introduction.tex:91-92](../latex/chapters/introduction.tex#L91-L92), [evaluation.tex:2113-2116](../latex/chapters/evaluation.tex#L2113-L2116)):**
   - **Exact values in Tables 5.10 & 5.12:**
     - **Experiment 1** (`-fpatchable-function-entry=N,0`, GCC `NOP` padding — a C compiler flag, not an MLton IR edit): max `O1` CPU cycle spread is **`56.04%`** on `imp-for` (`57.03%` under `O1_align`; wall-time spread `53.91%`).
     - **Experiment 2** (random permutation of per-chunk entry blocks — the actual no-op perturbation to MLton's backend IR / C codegen): max `O1` CPU cycle spread is **`41.57%`** on `wc-input1` (wall-time spread `40.33%`).
   - **Mismatches:**
     - ~~[introduction.tex:91-92](../latex/chapters/introduction.tex#L91-L92) states *"no-op changes to **end-stage MLton IR** can result in performance swings as large as **50\%**"* (conflating Experiment 2's scope with a rounded-down number from Experiment 1).~~ *(Resolved via `#2`.)*
     - [evaluation.tex:2114-2115](../latex/chapters/evaluation.tex#L2114-L2115) states *"code alignment alone ... can drive changes in observed CPU cycles by as much as **50\%**"*, whereas lines `2166, 2171, 2193, 2316` and [abstract.tex:33](../latex/abstract.tex#L33) all cite **`56%`** (`56.04%`).
   - **Suggested fix:** Change `50\%` at [evaluation.tex:2115](../latex/chapters/evaluation.tex#L2115) to `56\%` (and optionally `40\%` at line `2116` to `42\%` / `41.6\%`), and update [introduction.tex:91-92](../latex/chapters/introduction.tex#L91-L92) to *"no-op perturbations to code alignment and end-stage MLton IR can result in performance swings of up to 56\% (and 41.6\% from IR block-order permutations alone)."*

2. **Double-Rounding in §5.7 Entry-Block Permutation Prose ([evaluation.tex:2319, 2322](../latex/chapters/evaluation.tex#L2319) vs. Table 5.12 at `lines 2356-2357`):**
   - [evaluation.tex:2319](../latex/chapters/evaluation.tex#L2319) writes *"a **7.3\%** spike on `\texttt{dense-matmul}` at seed~7"*; the exact `max/min - 1` value in `o1_codegen_permute_sweep.jsonl` is **`7.2480%`** (`7.25%` in Table 5.12, which rounds to **`7.2%`** at 1 decimal place, not `7.3%`).
   - [evaluation.tex:2322](../latex/chapters/evaluation.tex#L2322) writes *"showing worst-case swings of 5\% and **7.5\%**, respectively"*; the exact `wc-input1` `O3` value is **`7.4458%`** (`7.45%` in Table 5.12, which rounds to **`7.4%`** at 1 decimal place, not `7.5%`).

3. **Leftover `"full-suite geomean impact"` on Impacted-Only AoS Chart ([evaluation.tex:1783-1784, 1790](../latex/chapters/evaluation.tex#L1783-L1790)):**
   - Line `1783` says `-chunkify one` *"is roughly neutral in both **full-suite geomean impact** and ``deep dive benchmark'' impact"*, referencing `fig:aos_chunkify_one_focus` (`aos_chunkify_one_focus.pdf`).
   - Panel `(a)` of `aos_chunkify_one_focus.pdf` plots the geometric mean over only the **11/34 impacted benchmarks** (`-12.50%` default vs. `-13.50%` `-chunkify one` at 1 core), and unlike Figures 5.24 and 5.28, the caption at `line 1790` does not state `(11/34 impacted)`. Change `"full-suite geomean impact"` to `"impacted-benchmark geomean"` and optionally add `(11/34 impacted)` to the caption at `line 1790`.

4. **Binary-Size Geomean Bound (`< 10%`) & `logic` Outlier Scope ([preflatten.tex:455-459](../latex/chapters/preflatten.tex#L455-L459)):**
   - Lines `457-459` state *"with geomean binary-size increases below $`10\%`$ across both `tuple`- and `ConApp`-`CallFlatten`, driven largely by a single pathological outlier (`logic` under `ConApp`-`CallFlatten`)."*
   - Two small nuances: (a) while all default-config geomeans are `< 10%` (max `+9.24%`), under `-chunkify one` (`Fig. A.13c`) `MLton / mlton` `ConApp` reaches **`+10.2%`** (`+10.17%`); (b) `logic` exists only in the `MLton` suite (`+565%` default, `+0.63%` without `logic`), whereas on `MPL / parallel-ml-bench` (`Fig. A.12`, cited on line `456`), `logic` is absent yet the geomean binary-size increase is still **`+8.54%`** due to broad specialization across 34 benchmarks (up to `+36.7%` on `tinykaboom`). Consider qualifying *"under default settings"* and *"on the MLton suite, driven almost entirely by `logic`."*

5. **Minor Quantitative Wording Polish (`evaluation.tex:173, 2102-2105`):**
   - **[evaluation.tex:173](../latex/chapters/evaluation.tex#L173):** Summarizes `-chunkify one` on `ConApp`-`CallFlatten` as *"a small win (on the order of 1%)"*, whereas Table 5.2 shows `+0.4%` on `MLton / mlton`, `-2.9%` on `MLton / pbench`, and `[-1.0%, +0.9%]` across core counts on `MPL` (mean `-0.27%`). Consider matching [introduction.tex:51-53](../latex/chapters/introduction.tex#L51-L53) (*"broadly neutral, within $`[-1.0\%, +1.0\%]`$ aside from $`-2.9\%`$ on MLton `parallel-ml-bench`"*).
   - **[evaluation.tex:2102-2105](../latex/chapters/evaluation.tex#L2102-L2105):** Notes *"AoS wins on `delaunay` ($`-20.2\%`$ at 1 core) that do not reproduce on SoA ($`+1.1\%`$ at 1 core)"* under `sync_gc`; since SoA `delaunay` under `sync_gc` *does* achieve `-17.6%` to `-19.0%` wins at `80–160` cores (`Fig. A.29`), adding *"at low core counts"* avoids any tension with Appendix A.
   - **Legacy standalone CSVs in `analysis/charts/*.csv`:** Not used by the thesis (`build_summary_tables.py` and `build_thesis_charts.py` read JSONL directly), but `analysis/charts/con_chunkify_one_mlton_run_mlton_vs_mlton.csv` dates from `2026-10-14` (`+0.33%` vs. `2026-11-22` `+0.42%`) if anyone inspects `analysis/charts/*.csv` in the repo.

---

## Part 2: Formalisms, `SSA` Grammar Compliance, & Code Snippets

### 2.1 Formal Rewrite Systems (`preflatten.tex` Fig. 3.11 & `shallowflatten.tex` Figs. 4.7–4.9)

1. **`CallFlatten` Formalization (`preflatten.tex:915-918, 969-983`, Figures 3.11b & 3.11e):**
   - **Bug 1 — Unrewritten function bodies when `"limit reached"` triggers:** In Figure 3.11b ([preflatten.tex:917](../latex/chapters/preflatten.tex#L917)), $`[\![\, F_j \,]\!]_\sigma^{\vec{d}}`$ ($`\vec{d} \neq \mathtt{Preserve}^n`$) emits **unrewritten** blocks $`\mathtt{bbBind}_{\vec{d}}\; B_0 \cdots B_k`$ (unlike $`[\![\, F_j \,]\!]_\sigma^{\mathtt{Preserve}^n}`$ on line `914`, which emits $`[\![\, B_0 \,]\!]_\sigma \cdots [\![\, B_k \,]\!]_\sigma`$). Whenever the `"or limit reached"` branch on line `980` is taken with $`\mathcal{N} \neq \emptyset`$, $`[\![\, \mathcal{F} \,]\!]_\sigma`$ returns $`\mathcal{N}`$ directly without ever applying $`[\![\, \cdot \,]\!]_\sigma`$ to $`B_0 \cdots B_k`$, leaving all calls inside those newly specialized functions (including recursive calls!) unredirected.
   - **Bug 2 — Degenerate recursion $`[\![\, \mathcal{N} \,]\!]_\sigma`$ on step 2:** Every function $`F' \in \mathcal{N}`$ emitted in step 1 has specialized name $`f_{j,\vec{d}}`$ (`line 916`). When $`[\![\, \mathcal{N} \,]\!]_\sigma`$ recurses on line `981`, line `970` computes $`\mathcal{D}(F') = \{\, \sigma(f_{j,\vec{d}}, \mathtt{callN}) \mid \dots \,\} \setminus \{\mathtt{Preserve}^{n'}\}`$. Because $`\sigma = \Sigma(P)`$ was computed once on the initial program $`P`$ (`line 891`), whose functions are named $`f_1, \dots, f_m`$, $`f_{j,\vec{d}} \notin \operatorname{dom}(\sigma)`$ and $`\mathcal{D}(F') = \emptyset`$ for every $`F' \in \mathcal{N}`$! Thus on step 2 the next specialization set is *always* $`\emptyset`$ (step 2 only runs $`[\![\, F' \,]\!]_\sigma^{\mathtt{Preserve}^{n'}}`$ on line `976` to finally rewrite $`B_0 \cdots B_k`$).
   - **Clean fix:** Since $`\sigma = \Sigma(P)`$ already records the specialization decision for every `# callN` in $`P`$ (including recursive calls inside $`F_j`$), rewriting line `917` to emit $`\mathtt{bbBind}_{\vec{d}}\; [\![\, B_0 \,]\!]_\sigma \cdots [\![\, B_k \,]\!]_\sigma`$ directly allows $`[\![\, \mathcal{F} \,]\!]_\sigma = \bigcup_{F_j \in \mathcal{F}} \big(\{[\![\, F_j \,]\!]_\sigma^{\mathtt{Preserve}^{n_j}}\} \cup \{[\![\, F_j \,]\!]_\sigma^{\vec{d}} \mid \vec{d} \in \mathcal{D}(F_j)\}\big)`$ in a single closed-form step, while prose can note that multi-round `CallFlatten` iterates the full pass (interleaved with `Shrink`) up to the iteration limit!
   - **Minor notation nit ([preflatten.tex:922](../latex/chapters/preflatten.tex#L922)):** Writes `where C [of \tau_1, ..., \tau_k] in T (k >= 0)`, double-encoding optionality with both brackets `[of ...]` and `k >= 0`.

2. **`ShallowFlatten` Formalization (`shallowflatten.tex:836-848, 869`, Figure 4.7):**
   - **Missing `\tau_0 ref` clause in $`[\![\, \tau \,]\!]_\Phi`$ (`lines 842-848, 869`):** `fig:ssa_grammar` (`background.tex:236`) includes `\tau ref`, and `shallow-flatten.fun:135, 216-217` recurses into `Type.Ref`. However, Figure 4.7 restricts $`\kappa \in \{\mathtt{array}, \mathtt{vector}\}`$ and has no clause for $`\tau = \tau_0\;\mathtt{ref}`$, so a type like `((int * int) array) ref` falls into `otherwise` (`line 847`) and leaves its inner array type unflattened while `Ref_deref`/`Ref_assign` rewrite their type arguments, producing ill-typed SSA. Adding `\sembrack{\tau_0}_\Phi\;\mathtt{ref} \quad \text{if } \tau = \tau_0\;\mathtt{ref}` (or adding `\mathtt{ref}` to $`\kappa`$ in the non-flattenable recursive descent clause on line `845`) fixes this cleanly.
   - **Multi-return function signatures in $`[\![\, F \,]\!]_\Phi`$ (`lines 836-838`):** Unlike `CallFlatten` (which runs before `Flatten` or leaves return types unchanged and explicitly disclaims single-return `-> \tau` at `preflatten.tex:869`), `ShallowFlatten` runs *after* `Flatten` (which produces multi-return functions `-> \tau'_1, ..., \tau'_k`, `background.tex:219`) and rewrites return types (`shallow-flatten.fun:1087`). Since line `869` already defines elementwise $`[\![\, \vec{\tau} \,]\!]_\Phi`$, writing `\mathrel{\texttt{->}} \vec{\tau}'` $\mapsto$ `\mathrel{\texttt{->}} \sembrack{\vec{\tau}'}_\Phi` on lines `837-838` handles 0-, 1-, and multi-return functions automatically.

---

### 2.2 `SSA` Grammar (`fig:ssa_grammar`) & Code Snippet Compliance

1. **SSA Single-Assignment & Dominator-Scoping Violations in `fig:soa_eq_orig` and `fig:soa_eq_bad` ([shallowflatten.tex:1147-1151, 1186-1191](../latex/chapters/shallowflatten.tex#L1147-L1191)):**
   - In both Figure 4.11b (`lines 1147-1151`) and Figure 4.11c (`lines 1186-1191`), `bb0` binds `eq: bool = prim MLton_eq[...](a, b)`, jumps via `goto join(eq)`, and dominated `block join(eq: bool):` **re-binds `eq`**, violating SSA single-assignment and dominator scoping (`background.tex:166-170`). Rename `bb0`'s local variable to `eq0` (matching Figure 4.11d at `lines 1208, 1223`).

2. **Duplicate Variable Binder Between `case` Pattern and Target Block Parameter ([background.tex:2486, 2488](../latex/chapters/background.tex#L2486-L2488)):**
   - In `fig:hofo_env_example_ssa`, `| xEnv_AddBias(bias) => goto bb3(bias)` binds pattern variable `bias` in `bb0` and `block bb3(bias: int):` re-binds `bias` in the same function `doOp`. Rename the pattern binder to `bias0` (matching `Env1(t0) => goto bb1(t0)` / `block bb1(t1: a * b)` at `preflatten.tex:359, 362`).

3. **Uncommented Prose Placeholder Inside `{python}` Block ([background.tex:146](../latex/chapters/background.tex#L146)):**
   - In `fig:fact_ssa` (`block bb1(factResult: int):`), `...call print and exit...` lacks a leading `#`, causing Pygments to syntax-highlight `print` and `and` as Python keywords mid-sentence (and violating `fig:ssa_grammar`, unlike `# ...other blocks...` elsewhere). Change to `# ...call print and exit...`.

4. **`fig:ssa_grammar` Type Precedence & Grouping Parentheses ([background.tex:219-220, 235-238](../latex/chapters/background.tex#L235-L238)):**
   - Adding a short note to Figure 2.4's caption that postfix type constructors (`array`, `vector`, `ref`) bind tighter than `*` and that `(τ)` denotes concrete grouping parentheses (rather than a distinct AST node) simultaneously disambiguates `int array * int array` (`shallowflatten.tex:446, 889`) and ensures $`w_t^\Phi`$, $`w_c^\Phi`$, and $`[\![\, \tau \,]\!]_\Phi`$ apply cleanly to parenthesized types such as `((int * int) array) array` (`shallowflatten.tex:1137`). Optionally also note that a function's entry block $`B_1`$ takes no parameters ($`n = 0`$).

5. **Nonexistent `SSA` Type `float` in C Layout Comments ([background.tex:960, 1118, 1207](../latex/chapters/background.tex#L960)):**
   - Three C comments write ``// C struct corresponding to SSA `(int * float)` `` (and nested/array variants), whereas `fig:ssa_grammar` (`line 235`) has `int`, `word`, `real`, `bool`, `unit` (no `float`; MLton's 32-bit float is `real32`). Since Figures 2.11, 2.13, and 2.14 depict two 4-byte fields (`+0`, `+4`), either write `int * word` / `int * int` or note 32-bit `real32` (`float`).

6. **Unqualified `tabulate` in SML Snippet ([evaluation.tex:1297](../latex/chapters/evaluation.tex#L1297), `fig:linearrec_after`):**
   - Every other array operation in `fig:linearrec_after` (`lines 1273, 1279, 1281, 1296, 1298`) writes `Array.*`, whereas line `1297` writes bare `tabulate (n, fn i => Array.sub (scanned, i * 2 + 1))` (uncurried `Array.tabulate` signature, not top-level SML). Change `tabulate` to `Array.tabulate`.

7. **Minor C++ `vector` vs. `std::vector` Qualification ([background.tex:1992-1993, 2139-2140](../latex/chapters/background.tex#L1992-L1993)):**
   - Uses bare `vector<Point*>` / `vector<Point>`, whereas `shallowflatten.tex:68, 112-113, 188` consistently writes `std::vector<...>`.

---

## Part 3: Citation Fact-Checking & Bibliography (`references.bib` / `solution.bbl`)

All 39 cited references in `solution.bbl` were checked against the primary literature for technical accuracy, attribution, pronoun/verb agreement, and bibliographic metadata:

1. **`Flatten` Authorship/Chronology Contradiction (`\citet{flat-paper}`, [background.tex:1400](../latex/chapters/background.tex#L1400) & [related_work.tex:4-5](../latex/chapters/related_work.tex#L4-L5) vs. [introduction.tex:15-16](../latex/chapters/introduction.tex#L15-L16) & [background.tex:873-874](../latex/chapters/background.tex#L873-L874)):**
   - [introduction.tex:15-16](../latex/chapters/introduction.tex#L15-L16) and [background.tex:873-874](../latex/chapters/background.tex#L873-L874) accurately explain that MLton's `Flatten` pass was implemented prior to publication and *formalized and generalized* by Ziarek, Weeks, and Jagannathan (`\citet{flat-paper}`).
   - However, [background.tex:1400](../latex/chapters/background.tex#L1400) still says *"`Flatten`, introduced by `\citet{flat-paper}`"*, and [related_work.tex:4-5](../latex/chapters/related_work.tex#L4-L5) says *"the original `Flatten` transformation of `\citet{flat-paper}`."* Change *"introduced by"* at `background.tex:1400` to *"formalized by"* (and *"of `\citet{flat-paper}`"* at `related_work.tex:4-5` to *"formalized by `\citet{flat-paper}`"*).

2. **`\citep{nesl-paper}` Benchmark Attribution Precision ([related_work.tex:246-248](../latex/chapters/related_work.tex#L246-L248)):**
   - Lines `246-248` write: *"first introduced by way of the NESL programming language `\citep{nesl-paper}` (which also proposed the `quickhull` and `linearrec` benchmarks that appear in this work)"*.
   - Neither NESL nor Blelloch et al. (1994, `\citep{nesl-paper}`, whose evaluation benchmarks are least-squares line-fitting, median finding, and sparse-matrix vector multiplication) *proposed* Quickhull (Eddy 1977; Preparata & Shamos 1985) or linear recurrence via parallel prefix scan (Kogge & Stone 1973; Blelloch 1990, already cited as `\citet{prefix-scan-paper}`); rather, the NESL / Scandal / PBBS benchmark tradition *popularized* them as parallel functional benchmarks. Changing *"proposed"* to *"popularized"* (or *"whose benchmark suite popularized"*) makes the historical claim exact.

3. **Singular-Verb / Plural-Pronoun Clashes on Single-Author `\citet` Citations ([related_work.tex:42-45, 99-100, 106-108, 218-223](../latex/chapters/related_work.tex#L42-L45)):**
   - **[related_work.tex:218-223](../latex/chapters/related_work.tex#L218-L223) (`virgil-paper`, Ben L. Titzer):** Starts with singular verb *"`\citet{virgil-paper}` **explores** ... in **their** compilation pipeline ... **they choose** ... **they remark**"* (shifts from singular `explores` to plural `they choose` / `they remark` in the same paragraph).
   - **[related_work.tex:42-45](../latex/chapters/related_work.tex#L42-L45) (`compiling-with-types`, Greg Morrisett):** *"`\citet{compiling-with-types}` **addresses** ... **Their** solution is..."*
   - **[related_work.tex:99-100](../latex/chapters/related_work.tex#L99-L100) (`adt4hpc-paper`, Thaïs Baudon):** *"`\citet{adt4hpc-paper}`, likewise, **aims** ... **their** approach..."*
   - **[related_work.tex:106-108](../latex/chapters/related_work.tex#L106-L108) (`double-steal-paper`, Martin Elsman):** *"`\citet{double-steal-paper}` **makes** ... **Their** contribution..."*
   -*(Every technical summary of `compiling-with-types` [Morrisett 1995 §5.2.4, §8.5.4], `haskell-fc-unbox`, `haskell-callspec`, `closure-sharing-paper`, `manticore-arity-paper`, `higher-order-flattening`, `local-paper`, `adt4hpc-paper`, `double-steal-paper`, `bbv-paper`, `partial-escape-thesis`, `dataonly-paper`, `layout-poly-paper`, `realtime-sml-paper`, `virgil-paper`, `automating-adhoc-paper`, `object-inlining`, `java-scicomp`, `data-parallel-haskell`, `intel-simd-journal`, `jep401-valhalla`, `bootstrap-paper`, and `topdown-paper` was verified accurate against the cited works.)*

4. **Unused BibTeX Entries & Minor `references.bib` Metadata Polish ([latex/references.bib](../latex/references.bib)):**
   - **Uncited entries:** `mpl-sched-paper` (`references.bib:264`) and `futhark-flatten` (`references.bib:314`) are no longer cited anywhere in the active thesis (after commenting out `related_work.tex:203-208`).
   - **Missing conference series acronyms (rendered `solution.pdf` pp. 142–145):** While most conference entries include series acronyms (`ESOP 2000`, `IFL '09`, `PPoPP '13`, `ICFP '98`, `FPCA '91`, `ICFP '07`, `PLDI '00`, `DAMP '07`), four entries omit them: `blocked-prefix-scan` (`references.bib:919`, `PPoPP '22`), `local-paper` (`line 449`, `PLDI 2019`), `virgil-paper` (`line 152`, `PLDI '13`), and `automating-adhoc-paper` (`line 734`, `OOPSLA 2015`).
   - **Minor entry-format inconsistencies in rendered bibliography:**
     - `flat-paper` (`references.bib:66`): `journal = "High.-order Symb. Comput."` renders lowercase `-o` (`High.-order` vs. `Higher-Order`).
     - `mpl-orig` (`references.bib:24`): specifies `type = {Doctoral dissertation}`, whereas `compiling-with-types` (`line 654`), `adt4hpc-paper` (`line 436`), and `partial-escape-thesis` (`line 720`) omit `type` and render `PhD thesis` (also `adt4hpc-paper` omits `address = {Lyon, France}`).
     - `bbv-paper` (`references.bib:354, 358`): is the sole bibliography entry that prints `Ed. by Jonathan Aldrich and Guido Salvaneschi` and `isbn: 978-3-95977-341-6`.

---

## Part 4: Build State, Charts, Visual Layout, Captions, & LOF/LOT

1. **Stale `latex/solution.pdf` vs. `latex/chapters/conclusion.tex`:**
   - `latex/chapters/conclusion.tex` (`2026-11-30 18:56`) was modified 8 minutes after `latex/solution.pdf` (`18:48`) was last built, so page 105 (`solution.pdf` p. 117) still shows pre-edit text (`"grows monotonically"`, `"in order to enable"`, and the earlier opening paragraph). Re-run `make` in `latex/` before submission.

2. **En-Dash Ligature Bug on CLI Flags (`\texttt{--delay=-1 --control=fifo}`, [evaluation.tex:108](../latex/chapters/evaluation.tex#L108)):**
   - On `solution.pdf` p. 65 (numbered p. 53), `\texttt{--delay=-1 --control=fifo}` renders as **`–delay=-1 –control=fifo`** (single en-dashes) because `lmtt` (`defs.tex:50`) applies TeX `--` ligatures in `T1` encoding. (Verified via `grep` to be the only `\texttt{...--...}` in `latex/`.)
   - **Fix:** Write `\texttt{-{}-delay=-1 -{}-control=fifo}`.

3. **`64`/`80` X-Tick Label Overlap on 5-Column Appendix Trellis Plots (`solution.pdf` pp. 120, 123, 127, 131 — Figures A.3, A.7, A.11, A.15):**
   - While all 4-column `AoS`/`SoA` trellises (Figures A.19, A.21, A.23, A.27, A.29) and all Chapter 5 plots are collision-free, the narrower **5-column** `tuple` and `ConApp` trellises ([analysis/build_thesis_charts.py:725-729, 763](../analysis/build_thesis_charts.py#L725-L763)) place `64` and `80` only $`\log_2(80/64) = 0.322`$ octaves apart ($`\approx 2.9\text{ pt}`$ center-to-center horizontally per subplot) with `rotation=90` at `xtick_fs = 4.5`, causing `64` and `80` to visibly collide (`6480`) along the bottom row of each 5-column trellis.
   - **Fix:** Either omit `80` from `set_xticks` on 5-column trellises (`[1, 2, 4, 8, 16, 32, 64, 128, 160]`, keeping the `80`-core data marker on the line!) or switch `ncols = 5` trellises to slightly smaller `xtick_fs` / staggered labels.

4. **Misleading Rounded Y-Axis Ticks on `aos_chunkify_one_focus.pdf` (Fig. 5.23a) and `o1_instability_sweep.pdf` (Fig. 5.29):**
   - In `aos_chunkify_one_focus.pdf` panel `(a)` ([analysis/build_thesis_charts.py:1370](../analysis/build_thesis_charts.py#L1370), `solution.pdf` p. 88 / numbered p. 76), gridlines sit every `2.5%` (`0, -2.5, -5.0, -7.5, -10.0, -12.5`), and `PercentFormatter(decimals=0)` round-to-even labels them **`0%`, `−2%`, `−5%`, `−8%`, `−10%`, `−12%`** (uneven steps `2, 3, 3, 2, 2`, making the `-12.5%` 1-core geomean point on the `-12.5%` line read visually as `-12%`).
   - Similarly, in `o1_instability_sweep.pdf` (`matrix-multiply` panel, [analysis/plot_o1_instability.py:197-198](../analysis/plot_o1_instability.py#L197-L198), `solution.pdf` p. 97 / numbered p. 85), gridlines at `-0.50, -0.25, 0.00, 0.25` are labeled **`−0.5%`, `−0.2%`, `0.0%`, `0.2%`**.
   - **Fix:** Pair `decimals=0` with `MaxNLocator(integer=True)` (or use `decimals=1` whenever tick spacing has `.5` / `decimals=2` whenever spacing has `.25`).

5. **Minor Chart Formatting Polish (`build_charts_lib.py` / `build_thesis_charts.py`):**
   - **ASCII hyphen `-` vs. mathematical minus `−` (`\u2212`):** Charts using custom string formatting (`Figs. 5.2, 5.7, 5.8, 5.10, 5.11, 5.14, 5.15, 5.24, 5.25, 5.28` and `"Geomean: -1.0%"` badges) render ASCII hyphens `-`, whereas charts using Matplotlib's `PercentFormatter` render mathematical minus `−`.
   - **Signed `-0.0%`:** Appears in Table 5.2 row 2 (`simple`, `-0.0%` at [evaluation.tex:225](../latex/chapters/evaluation.tex#L225)) and three Appendix binary-size geomean badges (`Figs. A.18b, A.22b, A.24b`).

6. **Single-Line Widow Page at End of Chapter 6 (`solution.pdf` p. 116 / numbered p. 104, [related_work.tex:260-261](../latex/chapters/related_work.tex#L260-L261)):**
   - Numbered page 104 contains only 7 words (`investigation in this area for both MPL and MLton.`). Tightening a paragraph in Chapter 6 by ~1 line (or adding `\looseness=-1` on one of the multi-line paragraphs on page 103) pulls Chapter 6 cleanly onto page 103 and eliminates the near-blank page.

7. **TikZ Cache-Line Diagram Label Consistency ([background.tex:2035, 2069](../latex/chapters/background.tex#L2035)):**
   - In Figure 2.20b (`fig:pointer_chasing_bad_mem`), the 1-slot trailing gaps in Cache Line 0 (`line 2035`) and Cache Line 3 (`line 2069`) are labeled `8B`, whereas all wider gaps in the same figure say `16B unused`, `40B unused`, `48B unused`, `32B unused`. If space is too tight for `8B unused`, noting in the caption or using hatching/consistent styling avoids misreading `8B` as an occupied metadata slot.

8. **Captions & List of Figures (`solution.lof`) Polish:**
   - **Stale chart-legend name in caption ([evaluation.tex:643](../latex/chapters/evaluation.tex#L643), `fig:tuple_standouts_only`):** Reads `default (\texttt{tuple}-vs-\texttt{tuple})`, whereas the legend in `tuple_standouts_only.pdf` was renamed to `Default`. Drop `(\texttt{tuple}-vs-\texttt{tuple})`.
   - **Missing `[Short title]` on math-heavy captions ([shallowflatten.tex:869, 894](../latex/chapters/shallowflatten.tex#L869)):** Figure 4.7 (`line 869`) dumps 23 words + $`[\![\, P \,]\!]_\Phi^*`$, $`\kappa \in \{\mathtt{array}, \mathtt{vector}\}`$, $`[\![\, \vec{\tau} \,]\!]_\Phi`$ across 3 lines in `solution.lof` (`solution.pdf` p. viii); Figure 4.8 (`line 894`) also lacks a `[Short title]`.
   - **Missing hyphen in caption ([shallowflatten.tex:1230](../latex/chapters/shallowflatten.tex#L1230)):** Writes `SoA \texttt{ShallowFlatten}` instead of `SoA-\texttt{ShallowFlatten}` (unlike `lines 98, 240, 1829, 1941, 2025`).
   - **LOF trailing-period & nested-`\cref` consistency:** In `solution.lof`, 30/32 Chapter 5 entries omit trailing periods, except [evaluation.tex:370](../latex/chapters/evaluation.tex#L370) (Fig. 5.3) and [evaluation.tex:837](../latex/chapters/evaluation.tex#L837) (Fig. 5.9), which lack `[Short title]`s and inherit `.` (while Chapters 2–4 end with `.` and Chapter 5 / Appendix A / `solution.lot` omit `.`). Also, captions at `background.tex:411, 442, 485, 526, 1444` and `preflatten.tex:1156` put `\cref{...}` into `solution.lof`, creating nested hyperlinks in the List of Figures.

---

## Part 5: Prose Style, Consistency, & Line-Level Typos

1. **Concrete Spelling, Grammar, & Punctuation Bugs:**
   - **[preflatten.tex:13](../latex/chapters/preflatten.tex#L13):** Typo `slighly` $\to$ `slightly` (and `; with examples` inside the parenthetical reads cleaner as `, with examples`).
   - **[preflatten.tex:824-825](../latex/chapters/preflatten.tex#L824-L825):** Standalone sentence fragment `\cref{fig:preflatten_fix_call}.` (`"...at most a single argument). \cref{fig:preflatten_fix_call}."` renders as `"Figure 3.11d."`; compare `, \cref{...}.` on lines `800, 807, 814`).
   - **[related_work.tex:29](../latex/chapters/related_work.tex#L29):** Article typo `an parallel dialect of SML` $\to$ `a parallel dialect of SML`.
   - ~~**[introduction.tex:23-24](../latex/chapters/introduction.tex#L23-L24):** Missing closing comma after appositive parenthetical: `The second, \texttt{ShallowFlatten} (building on top of \texttt{DeepFlatten}) transforms...` $\to$ add `,` after `)` to match lines `20-21` (`the first, \texttt{CallFlatten} (building on top of \texttt{Flatten}), specializes...`).~~ *(Resolved via `#1`.)*
   - **[background.tex:1011-1013, 1097-1099](../latex/chapters/background.tex#L1011-L1013):** Comma splices in captions of Figures 2.11 and 2.12 (`"...payload, fields/metadata are accessed..."` and `"...element, elements/metadata are accessed..."` $\to$ replace `,` with `;`).
   - **[background.tex:2320](../latex/chapters/background.tex#L2320):** Extraneous `the` in `lowering from the \texttt{SXML} to \texttt{SSA}` $\to$ `lowering from \texttt{SXML} to \texttt{SSA}`.
   - **[preflatten.tex:281](../latex/chapters/preflatten.tex#L281):** `\texttt{jump}` is formatted as an `SSA` keyword (`fig:ssa_grammar` uses `goto`); write plain `static jump` or `direct \texttt{goto}`.
   - **[preflatten.tex:780](../latex/chapters/preflatten.tex#L780):** `flattening a \texttt{ConApp} yields a single argument` $\to$ `flattening such a \texttt{ConApp}` (since line `778` restricts to non-nullary constructors; nullary constructors yield 0 arguments, as noted on line `824`).
   - **[evaluation.tex:2332](../latex/chapters/evaluation.tex#L2332):** `(up to $\sim$1.5x)` uses text `x` instead of math `(up to $\sim 1.5\times$)` (compare `$1.5\times$` on line `2120`).
   - **[conclusion.tex:28-30](../latex/chapters/conclusion.tex#L28-L30):** Missing conjunction `or` between parallel clauses: `(perhaps moving \texttt{Flatten} ..., perhaps expanding \texttt{SSA})` $\to$ `, or perhaps expanding \texttt{SSA})`.

2. **Document-Wide Style & Formatting Consistency:**
   - **`higher order functions` vs. `higher-order functions`:** Unhyphenated at [background.tex:2309, 2314](../latex/chapters/background.tex#L2309); hyphenated everywhere else (`background.tex:64, 2316, 2365, 2376, 2441`, `related_work.tex:21, 28, 74`).
   - **`vs` vs. `vs.`:** Undotted `vs` at `background.tex:303`, `shallowflatten.tex:41`, `evaluation.tex:40, 41, 985, 1735, 1909, 1929, 2316` vs. dotted `vs.` at `evaluation.tex:1981-1985, 2097-2099` and throughout `appendix_evaluation.tex`.
   - **`cacheline(s)` vs. `cache line(s)`:** One word at `background.tex:2089, 2099, 2111, 2118`, `evaluation.tex:2068, 2136` vs. two words at `background.tex:2024, 2079, 2183`, `shallowflatten.tex:90`.
   - **Hyphens after `-ly` adverbs:** `newly-created` (`preflatten.tex:844`), `newly-emitted`, `newly-allocated` vs. unhyphenated `newly specialized` / `newly flattened` elsewhere.
   - **Section heading case:** Almost all `\section` headings use Title Case, except [background.tex:871](../latex/chapters/background.tex#L871) (`\section{Flattening optimizations}`) and [evaluation.tex:2109](../latex/chapters/evaluation.tex#L2109) (`\section{Benchmark noise under \texttt{-O1}}`).

---

## Front-to-Back Reading-Order Checklist

The checklist below orders every actionable item above sequentially from front matter to back matter so you can step through the repository in a single pass.

### Front Matter & Chapter 1 (`introduction.tex`)
- [x] **[#1]** ~~[introduction.tex:23-24](../latex/chapters/introduction.tex#L23-L24) — Add missing closing comma after parenthetical: `\texttt{ShallowFlatten} (building on top of \texttt{DeepFlatten}), transforms...`~~ *(Added closing comma after `\texttt{DeepFlatten})` at `introduction.tex:24`.)*
- [x] **[#2]** ~~[introduction.tex:91-92](../latex/chapters/introduction.tex#L91-L92) (with [abstract.tex:32-33](../latex/abstract.tex#L32-L33)) — Reconcile `"no-op changes to end-stage MLton IR ... as large as 50%"` with §5.7 (`56%` from `-fpatchable-function-entry` NOP padding; `41.6%` cycles / `40.3%` wall time from MLton IR entry-block permutations).~~ *(Updated `introduction.tex:91-92` to `"no-op perturbations to code layout can result in performance swings of up to 56\%"`; verified `abstract.tex:32-33` already states `"no-op code-layout experiments yielding per-benchmark swings of up to 56\%"`.)*

### Chapter 2 (`background.tex`)
- [ ] **[#3]** [background.tex:61-67](../latex/chapters/background.tex#L61-L67) — Clarify `XML` (`CoreML` is already explicitly typed; `XML` makes polymorphic type abstractions/applications explicit and compiles nested patterns), fix `"Single Static Assignment"` $\to$ `"Static Single Assignment"` (`line 65`), and optionally phrase `SSA2` (`line 67`) in terms of unified mutable-field `Object` / sequence element projections rather than passes.
- [ ] **[#4]** [background.tex:146](../latex/chapters/background.tex#L146) — Prefix `# ` to `...call print and exit...` inside `fig:fact_ssa` (`{python}` block).
- [ ] **[#5]** [background.tex:219-220, 235-238](../latex/chapters/background.tex#L235-L238) — Note in `fig:ssa_grammar` caption that postfix `array`/`vector`/`ref` bind tighter than `*` and `(τ)` denotes concrete grouping parentheses (plus optional note that entry block $`B_1`$ has 0 parameters).
- [ ] **[#6]** [background.tex:303](../latex/chapters/background.tex#L303) — Standardize `vs` $\to$ `vs.` (or `versus`; see also [#24], [#36]).
- [ ] **[#7]** [background.tex:411, 442, 485, 526, 1444](../latex/chapters/background.tex#L411) — Add `[Short title]`s without `\cref{...}` so `solution.lof` has no nested hyperlinks.
- [ ] **[#8]** [background.tex:871](../latex/chapters/background.tex#L871) — Optional Title Case on `\section{Flattening Optimizations}` to match other `\section` headings.
- [ ] **[#9]** [background.tex:960, 1118, 1207](../latex/chapters/background.tex#L960) — Replace nonexistent `SSA` type `float` in C comments (`(int * float)`) with `int`/`word` or note 32-bit `real32`.
- [ ] **[#10]** [background.tex:1011-1013, 1097-1099](../latex/chapters/background.tex#L1011-L1013) — Fix comma splices after `payload,` and `element,` in Figures 2.11 and 2.12 captions (and optionally add `[Short title]`s).
- [ ] **[#11]** [background.tex:1400](../latex/chapters/background.tex#L1400) — Change `\texttt{Flatten}, introduced by \citet{flat-paper}` $\to$ `formalized by \citet{flat-paper}` to match `introduction.tex:15-16` and `background.tex:873-874`.
- [ ] **[#12]** [background.tex:1632-1633](../latex/chapters/background.tex#L1632-L1633) & `/home/patrick/code/mpl/mlton/ssa/flatten.fun:323-324` — Verify whether `mpl` benchmark builds included commit `78555d580eb`'s accidental reverse `Rep.coerce (r2, r1)` on `Cases.Con` (making `Con` $\leftrightarrow$ `Case` undirected in `mpl` unlike stock `mlton`).
- [ ] **[#13]** [background.tex:1992-1993, 2139-2140](../latex/chapters/background.tex#L1992-L1993) — Qualify `std::vector` in C++ snippets to match `shallowflatten.tex`.
- [ ] **[#14]** [background.tex:2024, 2035, 2069, 2089](../latex/chapters/background.tex#L2035) — Clarify `8B` unused gap labels in Figure 2.20b (`lines 2035, 2069`) and standardize `cacheline` vs. `cache line`.
- [ ] **[#15]** [background.tex:2251-2255](../latex/chapters/background.tex#L2251-L2255) — Replace *"copying `tuple` objects between two containers"* (which `DeepFlatten` actually flattens cleanly!) with *"passing a `tuple` element as a basic-block or function argument"*.
- [ ] **[#16]** [background.tex:2308-2320](../latex/chapters/background.tex#L2308-L2320) — Fix false `SXML` parenthetical (*"all that has been removed are the `module` constructs"* — polymorphism, pattern matching, and exceptions are also gone), hyphenate `higher-order functions` (`lines 2309, 2314`), and drop `the` in `from the \texttt{SXML} to \texttt{SSA}` (`line 2320`).
- [ ] **[#17]** [background.tex:2486, 2488](../latex/chapters/background.tex#L2486-L2488) — Rename `xEnv_AddBias(bias)` pattern binder to `bias0` (`| xEnv_AddBias(bias0) => goto bb3(bias0)`) so `bias` is not bound twice in `doOp`.

### Chapter 3 (`preflatten.tex`)
- [ ] **[#18]** [preflatten.tex:13](../latex/chapters/preflatten.tex#L13) — Fix typo `slighly` $\to$ `slightly` (and `; with` $\to$ `, with`).
- [ ] **[#19]** [preflatten.tex:279-282, 345-394](../latex/chapters/preflatten.tex#L279-L282) — Attribute same-function post-`CallFlatten` `ConApp` + `case` simplification to `Shrink` (`preFlattenPostSteps = [Shrink]`) rather than `KnownCase` (which runs 19 passes *after* `Flatten`), and change `\texttt{jump}` (`line 281`) to plain `jump` or `\texttt{goto}`.
- [ ] **[#20]** [preflatten.tex:455-459](../latex/chapters/preflatten.tex#L455-L459) — Qualify binary-size `< 10%` as default settings (`con_chunkify_one` on MLton is `+10.2%`) and note that `logic` accounts for the MLton-suite geomean whereas `parallel-ml-bench` (`+8.5%`) has no `logic` benchmark.
- [ ] **[#21]** [preflatten.tex:780, 824-825, 844](../latex/chapters/preflatten.tex#L780) — Clarify `flattening such a \texttt{ConApp}` (`line 780`), fix standalone sentence fragment `\cref{fig:preflatten_fix_call}.` (`line 825`), and drop hyphen in `newly-created` (`line 844`).
- [ ] **[#22]** [preflatten.tex:841-844, 916-922, 969-983](../latex/chapters/preflatten.tex#L916-L983) — Fix `CallFlatten` Figure 3.11b/e: rewrite `B_0 \cdots B_k` to `\flatsem{B_0} \cdots \flatsem{B_k}` in $`[\![\, F_j \,]\!]_\sigma^{\vec{d}}`$ (`line 917`), simplify or fix the degenerate $`[\![\, \mathcal{N} \,]\!]_\sigma`$ recursion (`f_{j,\vec{d}} \notin \operatorname{dom}(\sigma)`), align iteration-limit prose with `pre-flatten.fun` (`Error.bug` vs. outer `-pre-flatten-max-iters`), and tidy `[of ...] (k >= 0)` (`line 922`).
- [ ] **[#23]** [preflatten.tex:1156](../latex/chapters/preflatten.tex#L1156) — Remove `\cref{...}` from the `[Short title]` of Figure 3.12 so `solution.lof` has no nested link.

### Chapter 4 (`shallowflatten.tex`)
- [ ] **[#24]** [shallowflatten.tex:41](../latex/chapters/shallowflatten.tex#L41) — Standardize `vs` $\to$ `vs.`.
- [ ] **[#25]** [shallowflatten.tex:836-848, 869, 894](../latex/chapters/shallowflatten.tex#L836-L894) — Add `\tau_0\;\mathtt{ref}` recursive descent to $`[\![\, \tau \,]\!]_\Phi`$ in Figure 4.7, generalize function return type `-> \tau` to `-> \vec{\tau}'`, and add concise `[Short title]`s to Figures 4.7 (`line 869`) and 4.8 (`line 894`) for `solution.lof`.
- [ ] **[#26]** [shallowflatten.tex:972-976](../latex/chapters/shallowflatten.tex#L972-L976) — Clarify that unsupported container `prim`s abort compilation (`Option` exception in prototype) and state in Figure 4.7's caption that input programs are assumed free of unsupported container `prim`s on flattenable types.
- [ ] **[#27]** [shallowflatten.tex:1147-1151, 1186-1191](../latex/chapters/shallowflatten.tex#L1147-L1191) — Rename `eq: bool` in `bb0` of Figures 4.11b (`fig:soa_eq_orig`) and 4.11c (`fig:soa_eq_bad`) to `eq0` so dominated `block join(eq: bool):` does not re-bind `eq`.
- [ ] **[#28]** [shallowflatten.tex:1230, 1241-1242](../latex/chapters/shallowflatten.tex#L1230) — Hyphenate `SoA-\texttt{ShallowFlatten}` in Figure 4.11's caption (`line 1230`), and qualify *"implement the **general** (or **heterogeneous**) AoS transformation"* at `lines 1241-1242`.

### Chapter 5 (`evaluation.tex`)
- [ ] **[#29]** [evaluation.tex:108](../latex/chapters/evaluation.tex#L108) — Break `--` ligature in `\texttt{-{}-delay=-1 -{}-control=fifo}` so PDF page 53 renders `--` instead of en-dashes `–`.
- [ ] **[#30]** [evaluation.tex:173](../latex/chapters/evaluation.tex#L173) — Refine `-chunkify one` `ConApp` summary (*"a small win (on the order of 1%)"* $\to$ *"broadly neutral, with a small 2.9% win on MLton `parallel-ml-bench`"*).
- [ ] **[#31]** [evaluation.tex:370, 837](../latex/chapters/evaluation.tex#L370) — Add `[Short title]`s without trailing periods to Figures 5.3 and 5.9 to match the other 30 Chapter 5 LOF entries.
- [ ] **[#32]** [evaluation.tex:379-390, 445-446](../latex/chapters/evaluation.tex#L379-L390) — Clarify that `delaunay` and `bfs` parallelize via fork-join divide-and-conquer and use CAS to resolve target-vertex conflicts; fix `makeTreeBounded` description (`lines 389-390`: runs inside the timed region during early quadtree rebuilds $\le n/10$, not outside it); change *"identical to `parfor`"* (`line 445`) to *"analogous to `parfor`"*.
- [ ] **[#33]** [evaluation.tex:643](../latex/chapters/evaluation.tex#L643) — Remove stale `(\texttt{tuple}-vs-\texttt{tuple})` from `fig:tuple_standouts_only` caption to match the chart's `Default` legend.
- [ ] **[#34]** [evaluation.tex:1001, 1837](../latex/chapters/evaluation.tex#L1001) — Note that MLton sequential benchmark runs in `analysis/config.json` used `maxWidthSameType:4` (yielding identical binaries to `3`).
- [ ] **[#35]** [evaluation.tex:1082-1088](../latex/chapters/evaluation.tex#L1082-L1088) — Mention that `quickhull`'s `parSplit` also allocates temporary `(int * int) array` scan buffers flattened by `ShallowFlatten` (matching `lines 1205-1208`).
- [ ] **[#36]** [evaluation.tex:1297](../latex/chapters/evaluation.tex#L1297) — Qualify `Array.tabulate` in `fig:linearrec_after` (and optionally standardize undotted `vs` at `evaluation.tex:40, 41, 985, 1735, 1909, 1929, 2316`).
- [ ] **[#37]** [evaluation.tex:1751-1753, 1783-1790, 1802](../latex/chapters/evaluation.tex#L1751-L1802) — Change *"automatic GC"* to *"concurrent GC"* (`lines 1751, 1802`, matching `line 154`), and change *"full-suite geomean impact"* (`line 1783`) to *"impacted-benchmark geomean"* (optionally adding `(11/34 impacted)` to `line 1790`).
- [ ] **[#38]** [evaluation.tex:2102-2105, 2109](../latex/chapters/evaluation.tex#L2102-L2109) — Add *"at low core counts"* to the `sync_gc` `delaunay` AoS-vs-SoA remark (`line 2103`), and optionally Title Case `\section{Benchmark Noise Under \texttt{-O1}}` (`line 2109`).
- [ ] **[#39]** [evaluation.tex:2115, 2246, 2319, 2322, 2332](../latex/chapters/evaluation.tex#L2115) — Change `50\%` $\to$ `56\%` (`line 2115`), align `Chunkify` stage wording (`line 2246` with `line 2232`), fix double-rounding `7.3\%` $\to$ `7.2\%` (`line 2319`, exact `7.248%`) and `7.5\%` $\to$ `7.4\%` (`line 2322`, exact `7.446%`), and typeset `(up to $\sim 1.5\times$)` (`line 2332`).

### Chapter 6 (`related_work.tex`), Chapter 7 (`conclusion.tex`), Bibliography, Charts, & Build
- [ ] **[#40]** [related_work.tex:4-5](../latex/chapters/related_work.tex#L4-L5) — Change `"the original Flatten transformation of \citet{flat-paper}"` $\to$ `"formalized by \citet{flat-paper}"`.
- [ ] **[#41]** [related_work.tex:29](../latex/chapters/related_work.tex#L29) — Fix typo `an parallel dialect` $\to$ `a parallel dialect`.
- [ ] **[#42]** [related_work.tex:42-45, 99-100, 106-108, 218-223](../latex/chapters/related_work.tex#L218-L223) — Resolve singular-verb / plural-pronoun shifts on single-author `\citet` citations (especially `Titzer [33] explores ... they choose ... they remark` at `lines 218-223`).
- [ ] **[#43]** [related_work.tex:246-248, 260-261](../latex/chapters/related_work.tex#L246-L261) — Change `"proposed"` $\to$ `"popularized"` for `\citep{nesl-paper}` on `quickhull`/`linearrec` (`line 247`), and tighten Chapter 6 by ~1 line to eliminate the 7-word widow page 104 (`solution.pdf` p. 116).
- [ ] **[#44]** [conclusion.tex:28-30](../latex/chapters/conclusion.tex#L28-L30) — Insert `or` before `perhaps expanding \texttt{SSA})`.
- [ ] **[#45]** [references.bib:66, 152, 264, 314, 354, 436, 449, 734, 919](../latex/references.bib#L264) — Remove uncited `mpl-sched-paper` and `futhark-flatten` (or leave intentionally if desired), and optionally standardize conference acronyms (`PLDI '13`, `OOPSLA 2015`, `PLDI '19`, `PPoPP '22`), `High.-Order`, `PhD thesis` vs. `Doctoral dissertation`, and `bbv-paper`'s `editor`/`ISBN`.
- [ ] **[#46]** [analysis/build_thesis_charts.py:725-763, 1370](../analysis/build_thesis_charts.py#L725-L763) & [analysis/plot_o1_instability.py:197-198](../analysis/plot_o1_instability.py#L197-L198) — Fix `64`/`80` x-tick label overlap on 5-column Appendix trellises (Figs. A.3, A.7, A.11, A.15) and uneven rounded y-axis ticks on Fig. 5.23a (`0, -2, -5, -8, -10, -12%`) and Fig. 5.29 (`matrix-multiply`: `-0.5, -0.2, 0.0, 0.2%`).
- [ ] **[#47]** `latex/Makefile` — Run `make` in `latex/` so `latex/solution.pdf` incorporates the latest `conclusion.tex` edits and any fixes above.
