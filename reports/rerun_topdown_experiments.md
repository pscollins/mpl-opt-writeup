# Handoff Runbook: Unmultiplexed `perf` Rerun for Thesis Tables 5.4–5.9

This document provides complete, self-contained instructions for re-collecting all microarchitectural (`perf`) counter data for Chapter 5 of the thesis (`latex/chapters/evaluation.tex`, Tables 5.4–5.9) on the remote Chameleon Cloud Ice Lake server (`cc@129.114.108.135`).

---

## 1. Problem Statement & Goals

As identified in `reports/nov_30_review.md` (§1.3, items `#118`, `#133`, `#144`), the current Tables 5.4–5.9 have three data-integrity issues:

1. **Spliced `perf` runs:** The Nov 22 rerun (`analysis/perf_data/*_topdown.txt`) only replaced the 4 `Topdown L1 (%)` rows, leaving `Task Clock`, `Instructions`, `IPC`, and `Miss Rates` from the Sep 2026 heavily multiplexed `perf stat -dd` runs (`14%–57%` PMC active time). This produced direct contradictions inside individual columns (e.g., `delaunay` 1c reports `+13.16%` instructions and `+8.89%` IPC alongside `+0.3 pp` Retiring; `quickhull` 1c reports `+1.26%` IPC alongside `-1.3 pp` Retiring; `bfs` 160c reports `-1.64%` IPC alongside `+0.8 pp` Retiring).
2. **Double-rounded `IPC` $\Delta\%$:** All 12 `IPC` $\Delta\%$ cells were computed from already-rounded 2-decimal-place IPC values (`round(test, 2) / round(base, 2) - 1`) instead of raw `instructions / cycles`, causing up to `1.60 pp` error.
3. **`-D $DELAY` window drift:** Using a hardcoded wall-clock `-D $DELAY` flag to skip `-warmup 5` caused `delaunay_160_tuple_base_topdown.txt` to capture fewer timed trials than `test` (`876.42B` vs. `1072.55B` instructions, `+22.4%`, despite steady IPC `0.84 -> 0.86`), because `-warmup 5` runs until `>= 5.0s` has elapsed and its end time jitters by up to one full trial duration.

### Goal of This Rerun (Option 2 — Gold Standard)
Re-collect **all 12 `(base, test)` benchmark pairs** cleanly with:
- **Zero PMC multiplexing (`100.00%` active time)** across *every* counter — both `Execution Overview` + `Topdown L1` **and** `Miss Rates` — by splitting into **3 small counter groups** (each using $\le 4$ programmable PMCs on Ice Lake with 2-way SMT).
- **Exact timed-region gating** using `perf stat --delay=-1 --control=fifo:...` driven by `Benchmark.sml`'s `==== END WARMUP ====` and `average ` / `end-to-end ` markers over a PTY (eliminating `-D $DELAY` boundary drift completely, so every run measures all 20 timed trials `-repeat 20` and nothing else).
- **Automated table generation** computing all relative $\Delta\%$ from full-precision raw counts before rounding.

---

## 2. Remote Host & Environment Checks

- **Host:** `cc@129.114.108.135` (Chameleon `CHI@TACC`, dual-socket Intel Xeon Platinum 8380 Ice Lake-SP, 80 physical cores / 160 hardware threads with 2-way SMT, Ubuntu 26.04, kernel `7.0.0-29-generic`, `perf 7.0.14`, GCC `15.2.0`).
  - *Lease timing note (see `reports/new_machine_reservation.md`):* Lease A (`compute_icelake_r650`, identical 2× Xeon 8380 CPUs) is active until **2026-12-01 13:28 UTC**. Lease B (`compute_icelake_r750`, exact original 2U chassis) starts **2026-12-01 22:06 UTC**. Either node has identical Xeon 8380 cores/caches; record host/chassis metadata in `run_metadata.json`.
- **Expected paths on the remote server:**
  - Benchmarks: `/home/cc/code/parallel-ml-bench/mpl`
  - MPL compiler: `/home/cc/code/mpl/build/bin/mpl`
  - MLton compiler: `/home/cc/code/mlton/build/bin/mlton`
  - Inputs: `/home/cc/code/parallel-ml-bench/inputs/`
  - Output staging dir (create): `/home/cc/perf_rerun_2026_11_30/`

### Preflight Verification Commands
Run these before starting any benchmarks:

```bash
# 1. Verify hardware, kernel, perf, and compilers
lscpu | grep -E "Model name|CPU\(s\)|Thread|Core|Socket|NUMA"
uname -r
perf --version
cat /proc/sys/kernel/perf_event_paranoid
cat /proc/sys/kernel/nmi_watchdog
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
ls -la ~/code/mpl/build/bin/mpl ~/code/mlton/build/bin/mlton

# 2. Ensure no other heavy processes are running
uptime
ps aux --sort=-%cpu | head -n 10

# 3. Verify all 3 perf event groups run at 100.00% active time with --control=fifo
#    (Run the quick smoke test in Section 5 before launching the full sweep.)
```

> **Important PMC check:** On Intel Ice Lake-SP with 2-way SMT enabled, each logical CPU has **4 fixed counters** (`instructions`, `cpu_clk_unhalted.thread`, `cpu_clk_unhalted.ref_tsc`, `topdown.slots`) and **4 programmable PMCs**.
> - If `perf_event_paranoid > 0`, lower it (`sudo sysctl -w kernel.perf_event_paranoid=-1`) or run `perf` with `sudo` if needed.
> - If `nmi_watchdog == 1` steals a programmable PMC and causes any 4-event group to drop below `100.00%` active time, either disable it (`sudo sysctl -w kernel.nmi_watchdog=0`) or split Pass 2/3 into 2-event groups (see Section 4).

---

## 3. Complete Matrix of 12 Benchmark Pairs (Tables 5.4–5.9)

All binaries are built from `/home/cc/code/parallel-ml-bench/mpl` via `make <bench>.<config>.bin` (which invokes `scripts/compile.py` with `DEFAULT_FLAGS="-default-type int64 -default-type word64 -cc-opt -Wno-error=incompatible-pointer-types -cc-opt -O3 -cc-opt -march=native"` and the flags in `config/<config>.json`).

### 3.1 Binaries to Build (12 unique binaries)

```bash
cd /home/cc/code/parallel-ml-bench/mpl

# Verify existing binaries or rebuild cleanly:
make \
  delaunay.mpl-baseline.bin delaunay.mpl-tuple.bin \
  bfs.mpl-baseline.bin bfs.mpl-tuple.bin \
  quickhull.mpl-baseline.bin quickhull.mpl-aos.bin \
  linearrec.mpl-baseline.bin linearrec.mpl-aos.bin \
  linearrec.mlton-baseline.bin linearrec.mlton-aos.bin linearrec.mlton-soa.bin \
  delaunay.mlton-baseline.bin delaunay.mlton-aos.bin delaunay.mlton-soa.bin

# Sanity check: verify base and test binaries actually differ for every pair!
sha256sum bin/{delaunay,bfs,quickhull,linearrec}.mpl-*.bin \
          bin/{linearrec,delaunay}.mlton-*.bin
```

> **Note:** Check `config/mpl-tuple.json`, `config/mpl-aos.json`, `config/mpl-baseline.json`, `config/mlton-aos.json`, `config/mlton-soa.json`, and `config/mlton-baseline.json` before building to confirm they match the thesis default configurations (`mpl-baseline` / `mlton-baseline` have `-disable-pass (preFlatten.*)|(shallowFlatten.*)`; `mpl-tuple` is late-phase tail-only tuple `CallFlatten`; `*-aos` / `*-soa` have `-shallow-flatten-policy maxWidthSameType:3`). Do **not** use `mpl-tuple-baseline.json` (`baseline_fixup`) for Tables 5.4–5.5—Tables 5.4–5.5 evaluate default `mpl-tuple` vs. `mpl-baseline`.

### 3.2 Benchmark Execution Matrix (All 12 Pairs, 24 Runs per Pass)

All commands run with working directory `/home/cc/code/parallel-ml-bench/mpl` and standard benchmark args `-repeat 20 -warmup 5` (matching `exp.json`):

| # | Pair ID | Thesis Table & Panel | Base Binary | Test Binary | Runtime Prefix | Benchmark Args |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `delaunay_1_tuple` | Tab 5.4 (`tab:uarch_delaunay`, 1c) | `bin/delaunay.mpl-baseline.bin` | `bin/delaunay.mpl-tuple.bin` | `@mpl procs 1 set-affinity --` | `-input ../inputs/uniform-circle-1M -repeat 20 -warmup 5` |
| 2 | `delaunay_160_tuple` | Tab 5.4 (`tab:uarch_delaunay`, 160c) | `bin/delaunay.mpl-baseline.bin` | `bin/delaunay.mpl-tuple.bin` | `@mpl procs 160 set-affinity --` | `-input ../inputs/uniform-circle-1M -repeat 20 -warmup 5` |
| 3 | `bfs_1_tuple` | Tab 5.5 (`tab:uarch_bfs`, 1c) | `bin/bfs.mpl-baseline.bin` | `bin/bfs.mpl-tuple.bin` | `@mpl procs 1 set-affinity --` | `../inputs/rmat-10M-symm-bin --no-dir-opt -repeat 20 -warmup 5` |
| 4 | `bfs_160_tuple` | Tab 5.5 (`tab:uarch_bfs`, 160c) | `bin/bfs.mpl-baseline.bin` | `bin/bfs.mpl-tuple.bin` | `@mpl procs 160 set-affinity --` | `../inputs/rmat-10M-symm-bin --no-dir-opt -repeat 20 -warmup 5` |
| 5 | `quickhull_1_aos` | Tab 5.6 (`tab:uarch_quickhull`, 1c) | `bin/quickhull.mpl-baseline.bin` | `bin/quickhull.mpl-aos.bin` | `@mpl procs 1 set-affinity --` | `-infile ../inputs/uniform-circle-20M -repeat 20 -warmup 5` |
| 6 | `quickhull_160_aos` | Tab 5.6 (`tab:uarch_quickhull`, 160c) | `bin/quickhull.mpl-baseline.bin` | `bin/quickhull.mpl-aos.bin` | `@mpl procs 160 set-affinity --` | `-infile ../inputs/uniform-circle-20M -repeat 20 -warmup 5` |
| 7 | `linearrec_1_aos` | Tab 5.7 (`tab:uarch_linearrec`, 1c) | `bin/linearrec.mpl-baseline.bin` | `bin/linearrec.mpl-aos.bin` | `@mpl procs 1 set-affinity --` | `-n 200000000 -repeat 20 -warmup 5` |
| 8 | `linearrec_160_aos` | Tab 5.7 (`tab:uarch_linearrec`, 160c) | `bin/linearrec.mpl-baseline.bin` | `bin/linearrec.mpl-aos.bin` | `@mpl procs 160 set-affinity --` | `-n 200000000 -repeat 20 -warmup 5` |
| 9 | `mlton_linearrec_1_aos` | Tab 5.8 (`tab:uarch_soa_linearrec`, AoS) | `bin/linearrec.mlton-baseline.bin` | `bin/linearrec.mlton-aos.bin` | *(none)* | `-n 200000000 -repeat 20 -warmup 5` |
| 10 | `mlton_linearrec_1_soa` | Tab 5.8 (`tab:uarch_soa_linearrec`, SoA) | `bin/linearrec.mlton-baseline.bin` | `bin/linearrec.mlton-soa.bin` | *(none)* | `-n 200000000 -repeat 20 -warmup 5` |
| 11 | `mlton_delaunay_1_aos` | Tab 5.9 (`tab:uarch_soa_delaunay`, AoS) | `bin/delaunay.mlton-baseline.bin` | `bin/delaunay.mlton-aos.bin` | *(none)* | `-input ../inputs/uniform-circle-1M -repeat 20 -warmup 5` |
| 12 | `mlton_delaunay_1_soa` | Tab 5.9 (`tab:uarch_soa_delaunay`, SoA) | `bin/delaunay.mlton-baseline.bin` | `bin/delaunay.mlton-soa.bin` | *(none)* | `-input ../inputs/uniform-circle-1M -repeat 20 -warmup 5` |

> **Note on MLton AoS vs. SoA baselines (pairs 9–12):** Run `mlton-baseline` separately for AoS and SoA (just as the existing tables do) so both panels have independent paired measurements, or confirm they agree within noise (`< 1%`).

---

## 4. Exact Unmultiplexed `perf stat` Counter Groups & Formulas

### 4.1 Why 3 Passes (and Why NOT `--topdown` / `-dd`)

1. **Do NOT use `perf stat --topdown` or `-M TopdownL1`:** On Ice Lake, the `IA32_PERF_METRICS` MSR suffers from long-interval saturation on multi-second uninterrupted runs, corrupting `Bad Speculation` (e.g., `55%` on 1c `linearrec` vs. true `1.4%`). Always use the 4 explicit non-`PERF_METRICS` TMA L1 hardware counters below.
2. **Do NOT use `perf stat -dd`:** It schedules ~18 hardware counters onto 4 programmable PMCs, causing `14%–57%` duty-cycle multiplexing.
3. **Use 3 unmultiplexed passes per `(pair, side)`:**

| Pass | Output Suffix | `perf stat -e` Event List | PMC Usage | Metrics Produced |
| :--- | :--- | :--- | :--- | :--- |
| **Pass 1** | `_topdown.txt` | `task-clock,instructions,cpu_clk_unhalted.thread,topdown.slots,uops_retired.slots,uops_issued.any,idq_uops_not_delivered.core,int_misc.recovery_cycles` | 1 SW + 3 Fixed + **4 Prog** | `Task Clock (s)`, `Instructions (10^9)`, `IPC`, `Retiring`, `Bad Speculation`, `Frontend Bound`, `Backend Bound` |
| **Pass 2** | `_miss_br_l1d.txt` | `branches,branch-misses,L1-dcache-loads,L1-dcache-load-misses` | **4 Prog** | `Branch Miss (%)`, `L1 D-Cache Miss (%)` |
| **Pass 3** | `_miss_llc_dtlb.txt` | `LLC-loads,LLC-load-misses,dTLB-loads,dTLB-load-misses` | **4 Prog** | `LLC Load Miss (%)`, `dTLB Load Miss (%)` |

> **Critical verification on Pass 2 & Pass 3:** Before launching the full sweep, test Pass 2 and Pass 3 on a short run (`quickhull` 160c and `quickhull` 1c) and verify two things:
> 1. **Every event reports `100.00%` active time** (5th CSV column) and a real numeric count (not `<not supported>` or `<not counted>`). If any event in Pass 2 or Pass 3 multiplexes (`< 99.9%`) due to Ice Lake counter-slot restrictions or NMI watchdog, split that pass into 2-event pairs (`branches,branch-misses`, `L1-dcache-loads,L1-dcache-load-misses`, `LLC-loads,LLC-load-misses`, `dTLB-loads,dTLB-load-misses`).
> 2. **Compare the Pass 2/3 miss rates against the existing Sep `-dd` ballpark** on `quickhull` 1c (`Branch ~1.7%`, `L1D ~3.5%`, `LLC ~63.5%`, `dTLB ~0.1%`). Specifically check that `perf`'s generic `L1-dcache-loads`, `LLC-loads`, `LLC-load-misses`, `dTLB-loads`, `dTLB-load-misses` map to the same underlying Ice Lake hardware events that `perf stat -dd` used. (You can inspect what `-dd` expands to with `perf stat -dd -vv -- true 2>&1 | grep -E "L1-dcache|LLC|dTLB|branch"`.)

### 4.2 Exact Mathematical Formulas (Verified `0.000 pp` Match Against Nov 22 Data)

Compute **all intermediate values in full `float64` precision** from the raw CSV counters:

- **Execution Overview (all from Pass 1):**
  - `Task Clock (s) = task_clock_msec / 1000.0` *(Note: `task-clock` is reported in `msec` in CSV column 0; verify `unit == "msec"`.)*
  - `Instructions (10^9) = instructions / 1e9`
  - `IPC = instructions / cpu_clk_unhalted.thread`
- **Topdown L1 (%) (all from Pass 1 — exact Intel Ice Lake TMA L1 formulas):**
  - `width = topdown.slots / cpu_clk_unhalted.thread` *(evaluates to `~5.0` at 1c and `~2.5–2.7` under 160c 2-way SMT)*
  - `Retiring (%)        = 100.0 * uops_retired.slots / topdown.slots`
  - `Frontend Bound (%)  = 100.0 * idq_uops_not_delivered.core / topdown.slots`
  - `Bad Speculation (%) = 100.0 * (uops_issued.any - uops_retired.slots + width * int_misc.recovery_cycles) / topdown.slots`
  - `Backend Bound (%)   = 100.0 - Retiring - Frontend Bound - Bad Speculation`
- **Miss Rates (%) (from Passes 2 & 3):**
  - `Branch Miss (%)     = 100.0 * branch-misses / branches`
  - `L1 D-Cache Miss (%) = 100.0 * L1-dcache-load-misses / L1-dcache-loads`
  - `LLC Load Miss (%)   = 100.0 * LLC-load-misses / LLC-loads`
  - `dTLB Load Miss (%)  = 100.0 * dTLB-load-misses / dTLB-loads`

### 4.3 Exact Formatting & Rounding Rules (No Double-Rounding!)

- **Execution Overview (`Task Clock`, `Instructions`, `IPC`):**
  - Display `Base` and `Test` rounded to **2 decimal places** (`{:.2f}`).
  - Compute $\Delta\%$ from **unrounded `float64` values**:
    $$\Delta\% = \left(\frac{\text{raw\_test}}{\text{raw\_base}} - 1.0\right) \times 100.0$$
    and format as `{:+.2f}\%`. Never compute `IPC` $\Delta\%$ from the 2-decimal-place displayed strings!
- **Miss Rates & Topdown L1 (`%`):**
  - Display `Base` and `Test` rounded to **1 decimal place** (`{:.1f}`).
  - Compute $\Delta\,\text{pp}$ as `round(test_pct, 1) - round(base_pct, 1)` (formatted `{:+.1f}\,pp`, or `$0.0$\,pp` when `abs(diff) < 0.05`) so that `Test - Base` visually reconciles with the printed `pp` column to the tenth of a percentage point. *(Also record raw unrounded `test_pct - base_pct` in `perf_summary.json` for auditability.)*

---

## 5. Exact Timed-Region Gating via `perf stat --control=fifo` + PTY

### Why This Works Cleanly Without Recompiling Anything
All four benchmarks (`delaunay`, `bfs`, `quickhull`, `linearrec`) perform all input parsing/generation **before** calling `Benchmark.run` (in `parallel-ml-bench/mpl/lib/github.com/mpllang/mpllib/Benchmark.sml`), and `bfs` also runs post-benchmark `numVisited`/`maxHops` reductions **after** `Benchmark.run` returns. Inside `Benchmark.run`, every benchmark prints:
- `==== END WARMUP ====\n` immediately before `val t0 = Time.now ()` (start of the 20 timed trials)
- `average <X>s\n` / `end-to-end <Y>s\n` immediately after `val t1 = Time.now ()` (end of the 20 timed trials)

Using `perf stat --delay=-1 --control=fifo:<ctl>,<ack>` therefore **excludes all three non-benchmark phases** with `< 0.5 ms` gating latency and zero recompilation:
1. **Excluded before `enable`:** input file I/O, parsing, and array/graph initialization (which have completely different microarchitectural profiles from the timed kernel), **plus** the entire `-warmup 5` phase.
2. **Measured (`enable` $\to$ `disable`):** strictly the 20 timed trials (`-repeat 20`) — identical work across `base` and `test`.
3. **Excluded after `disable`:** post-benchmark verification/reductions (e.g., `bfs` `numVisited`/`maxHops`) and runtime teardown.

Because MLton/MPL's SML Basis `TextIO.stdOut` automatically selects **line buffering** when `isatty(stdout) == true` (and 4 KiB block buffering on a pipe), spawning `perf stat --delay=-1 --control=fifo:<ctl>,<ack>` with its `stdout` connected to a Python `pty.openpty()` slave delivers `==== END WARMUP ====` and `average ` in real time (vs. `100–300 ms` drift with `-D $DELAY`).

### Reference Driver Implementation (`run_perf_rerun.py`)

Write a Python driver (e.g., `/home/cc/perf_rerun_2026_11_30/run_perf_rerun.py`) using the helper pattern below:

```python
#!/usr/bin/env python3
"""
Exact timed-region perf stat runner using --delay=-1 --control=fifo + PTY.
Enables perf counters immediately upon seeing '==== END WARMUP ====' and
disables them immediately upon seeing 'average ' (end of the 20 timed trials).
"""
import errno, os, pty, re, select, subprocess, tempfile, time

def run_gated_perf(cmd, events, out_csv, log_path, cwd):
    """Run `perf stat` gated strictly to the timed region of Benchmark.sml."""
    with tempfile.TemporaryDirectory(prefix="perf_ctl_") as tmpdir:
        ctl_fifo = os.path.join(tmpdir, "ctl.fifo")
        ack_fifo = os.path.join(tmpdir, "ack.fifo")
        os.mkfifo(ctl_fifo)
        os.mkfifo(ack_fifo)

        # Open both FIFOs with O_RDWR BEFORE spawning perf:
        # On Linux, O_RDWR on a FIFO never blocks and avoids deadlocking if perf exits early.
        ctl_fd = os.open(ctl_fifo, os.O_RDWR)
        ack_fd = os.open(ack_fifo, os.O_RDWR)

        perf_cmd = [
            "perf", "stat",
            "--delay=-1",
            f"--control=fifo:{ctl_fifo},{ack_fifo}",
            "-x", ",",
            "-o", out_csv,
            "-e", events,
            "--",
        ] + cmd

        master_fd, slave_fd = pty.openpty()
        proc = subprocess.Popen(
            perf_cmd,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=slave_fd,
            stderr=subprocess.PIPE,
            close_fds=True,
        )
        os.close(slave_fd)

        def send_ctl(command: str):
            os.write(ctl_fd, (command + "\n").encode("ascii"))
            # Wait for perf's "ack\n" with a timeout so we never hang
            resp = b""
            while not resp.endswith(b"\n"):
                r, _, _ = select.select([ack_fd], [], [], 5.0)
                if not r:
                    raise TimeoutError(f"Timed out waiting for perf ack to {command!r}")
                chunk = os.read(ack_fd, 64)
                if not chunk:
                    break
                resp += chunk
            return resp.decode("ascii", errors="replace").strip()

        enabled_at = None
        disabled_at = None
        buf = ""
        captured_lines = []

        try:
            while True:
                rlist, _, _ = select.select([master_fd], [], [], 1.0)
                if not rlist:
                    if proc.poll() is not None:
                        break
                    continue
                try:
                    data = os.read(master_fd, 4096)
                except OSError as e:
                    if e.errno == errno.EIO:  # PTY EOF when child closes slave
                        break
                    raise
                if not data:
                    break
                text = data.decode("utf-8", errors="replace")
                buf += text
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    line = line.rstrip("\r")
                    captured_lines.append(line)
                    if enabled_at is None and "==== END WARMUP ====" in line:
                        ack = send_ctl("enable")
                        enabled_at = time.monotonic()
                        assert ack == "ack", f"Unexpected enable ack: {ack!r}"
                    elif enabled_at is not None and disabled_at is None and line.startswith("average "):
                        ack = send_ctl("disable")
                        disabled_at = time.monotonic()
                        assert ack == "ack", f"Unexpected disable ack: {ack!r}"
        finally:
            os.close(master_fd)
            os.close(ctl_fd)
            os.close(ack_fd)

        stderr_text = proc.stderr.read().decode("utf-8", errors="replace")
        rc = proc.wait()

        with open(log_path, "w") as lf:
            lf.write("\n".join(captured_lines) + "\n")
            if stderr_text:
                lf.write("\n--- STDERR ---\n" + stderr_text)

        assert rc == 0, f"Command failed (rc={rc}): {' '.join(perf_cmd)}\n{stderr_text}"
        assert enabled_at is not None, f"Never saw '==== END WARMUP ====' in {log_path}"
        assert disabled_at is not None, f"Never saw 'average ' in {log_path}"

        # Extract printed 'end-to-end <X>s' for cross-checking gated duration
        m = re.search(r"end-to-end\s+([0-9.]+)s", "\n".join(captured_lines))
        e2e_s = float(m.group(1)) if m else None
        gated_wall_s = disabled_at - enabled_at
        return {"e2e_s": e2e_s, "gated_wall_s": gated_wall_s}
```

### Mandatory Smoke Test Before Full Sweep
Test `run_gated_perf` on **1 core `quickhull` (`base`)** and **160 core `quickhull` (`base`)** across all 3 passes first:
1. Check `abs(gated_wall_s - e2e_s) / e2e_s < 0.02` (for 1c, also check Pass 1 `task-clock / 1000` is within `±2%` of `e2e_s`).
2. Check every single line in `_topdown.txt`, `_miss_br_l1d.txt`, and `_miss_llc_dtlb.txt` has `100.00` in column 5 (`active_pct`).
3. Check the stderr log confirms `Events disabled` → `Events enabled` → `Events disabled`.
4. **Fallback (only if PTY line-buffering fails):** Keep `--delay=-1 --control=fifo:<ctl>,<ack>` and `-warmup 5` (never drop warmup or include initialization!), and instead check why `==== END WARMUP ====` buffered — e.g. add an explicit `TextIO.flushOut TextIO.stdOut` right after `==== END WARMUP ====` and `average` in `Benchmark.sml`, or have `Benchmark.sml` write `"enable\n"` / `"disable\n"` directly to the control FIFO via an env var. With Linux kernel `7.0.0` and `perf 7.0.14`, the PTY driver above should work out of the box without touching `Benchmark.sml`.

---

## 6. Execution Order & Runtime Estimate

Run all 12 pairs **sequentially** (never in parallel, so CPU/caches/DRAM bandwidth are completely uncontended). Interleave `base` and `test` back-to-back within each pair (e.g., for each pair: Pass 1 base, Pass 1 test, Pass 2 base, Pass 2 test, Pass 3 base, Pass 3 test) so thermal/turbo conditions match between `base` and `test`.

Estimated wall-clock time:
- 1c benchmarks (`delaunay`, `bfs`, `quickhull`, `linearrec`, 4× MLton): ~30–170 s per run × 3 passes × 2 sides ≈ **~35–45 minutes** total.
- 160c benchmarks (`delaunay`, `bfs`, `quickhull`, `linearrec`): ~6–15 s per run × 3 passes × 2 sides ≈ **~5 minutes** total.
- **Total wall-clock time:** ~40–50 minutes unattended. Run inside `tmux` or `screen` (or backgrounded with log capture) so SSH disconnects cannot interrupt the sweep.

---

## 7. Required Output Artifacts & Automated Validation

Save all outputs in `/home/cc/perf_rerun_2026_11_30/` using the exact naming scheme below so they drop cleanly into `mpl-opt-writeup/analysis/perf_data/`:

```text
/home/cc/perf_rerun_2026_11_30/
├── run_metadata.json                   # host, lscpu, kernel, gcc, perf, mpl/mlton git HEADs, binary sha256s, timestamp
├── perf_summary.json                   # full-precision parsed metrics + deltas for all 12 pairs
├── tables_evaluation.tex               # generated LaTeX for Tables 5.4–5.9 (matching evaluation.tex 6-column layout)
├── tables.tex                          # updated single-panel tables (matching analysis/perf_data/tables.tex)
├── logs/                               # stdout/stderr + gated_wall_s vs e2e_s per run
└── raw/                                # 72 CSV files (12 pairs × 2 sides × 3 passes):
    ├── <pair_id>_base_topdown.txt
    ├── <pair_id>_test_topdown.txt
    ├── <pair_id>_base_miss_br_l1d.txt
    ├── <pair_id>_test_miss_br_l1d.txt
    ├── <pair_id>_base_miss_llc_dtlb.txt
    └── <pair_id>_test_miss_llc_dtlb.txt
```

### Mandatory Automated Validation Assertions (Fail Loudly If Any Violated)

Include a verification script (`validate_and_generate.py`) that checks ALL of the following before generating `tables_evaluation.tex`:

1. **Completeness:** All 72 raw CSV files exist and parse cleanly.
2. **Zero multiplexing:** For every counter in every CSV file, `active_pct >= 99.9` (expected `100.00%`) and no `<not counted>` / `<not supported>` values appear.
3. **Gating accuracy:** For every run, `gated_wall_s` matches printed `end-to-end` within `max(0.05s, 2%)`, and for all 1-core runs Pass 1 `task-clock / 1000` is within `2%` of `end-to-end`.
4. **Topdown L1 physical bounds:** For all 24 runs, all 4 TMA L1 percentages (`Retiring`, `Bad Speculation`, `Frontend Bound`, `Backend Bound`) lie in `[0.0, 100.0]` and sum to `100.0% ± 0.1%`, and `width = topdown.slots / cpu_clk_unhalted.thread` is `~5.0` at 1c and `~2.4–2.9` at 160c.
5. **Internal consistency (`IPC` vs. `Retiring`):** Verify that every previously contradictory pair now aligns cleanly:
   - `delaunay_1_tuple`: `Instructions` $\Delta\%$ is small (~`+4%`, NOT `+13%`), `IPC` $\Delta\%$ matches `Retiring` $\Delta\,\text{pp}$.
   - `delaunay_160_tuple`: `Instructions` $\Delta\%$ is small (NOT `+22%`!), confirming the trial-count bug is gone.
   - `bfs_160_tuple`: `IPC` $\Delta\%$ and `Retiring` $\Delta\,\text{pp}$ have the same sign.
   - `quickhull_1_aos`: `IPC` $\Delta\%$ and `Retiring` $\Delta\,\text{pp}$ have the same sign (both slightly negative, while `Instructions` drops ~`25%`).
   - `linearrec_160_aos`: `IPC` $\Delta\%$ and `Retiring` $\Delta\,\text{pp}$ both clearly positive.
6. **Zero double-rounding:** Assert that every formatted `IPC` $\Delta\%$ equals `(raw_test_ipc / raw_base_ipc - 1.0) * 100.0` to `0.005%` (and print a side-by-side diff comparing old table values vs. new values so prose updates are trivial).

---

## 8. Updating the Thesis (`mpl-opt-writeup`)

Once validation passes:

1. **Copy outputs into `analysis/perf_data/`** in the `mpl-opt-writeup` repository (replacing the old Sep `-dd` `.txt` and Nov 22 `_topdown.txt` files so there is a single authoritative unmultiplexed dataset):
   - Copy `raw/*.txt` + `perf_summary.json`, `run_metadata.json`, `tables.tex`, and `tables_evaluation.tex` into `analysis/perf_data/`.
   - Remove or archive any obsolete Sep `-dd` `.txt` files in `analysis/perf_data/`.

2. **Update `latex/chapters/evaluation.tex`:**
   - **TODO — Update Methodology (§5.1, `evaluation.tex:96-105`):** Currently `evaluation.tex:101-104` still describes collecting `perf` data via `-D $DELAY` (*"invoked using the `\texttt{-D \$DELAY}` flag using a manually selected `\texttt{\$DELAY}` value in order to exclude the (untimed) benchmark initialization phase"*). **Remember to replace this paragraph** so the thesis accurately documents the new methodology:
     1. Exact timed-region gating via `perf stat --delay=-1 --control=fifo` (triggered externally by the harness on `==== END WARMUP ====` and `average ` over a PTY), excluding benchmark initialization, the 5 s warmup phase, and post-benchmark teardown.
     2. Three separate unmultiplexed passes (`100%` PMU active time on Ice Lake's 4 programmable PMCs per SMT thread): Pass 1 for `Execution Overview` + `Topdown L1` (using Intel's explicit non-`PERF_METRICS` hardware counters to avoid Ice Lake's `IA32_PERF_METRICS` MSR saturation on multi-second runs), and Passes 2–3 for branch, L1d, LLC, and dTLB miss rates.
     3. Relative $\Delta\%$ computed from unrounded raw counter ratios prior to table rounding.
   - **Replace Tables 5.4–5.9** directly from `tables_evaluation.tex`:
     - Table 5.4 (`tab:uarch_delaunay`): `evaluation.tex:459-488`
     - Table 5.5 (`tab:uarch_bfs`): `evaluation.tex:527-556`
     - Table 5.6 (`tab:uarch_quickhull`): `evaluation.tex:1338-1367`
     - Table 5.7 (`tab:uarch_linearrec`): `evaluation.tex:1384-1413`
     - Table 5.8 (`tab:uarch_soa_linearrec`): `evaluation.tex:1969-1998`
     - Table 5.9 (`tab:uarch_soa_delaunay`): `evaluation.tex:2053-2082`
   - **Reconcile every prose citation of table numbers** against `perf_summary.json`:
     - `delaunay` 1c (`evaluation.tex:507-515, 608-610`) — update `13%` instructions / `8.9%` IPC to the new unmultiplexed numbers.
     - `bfs` 1c (`evaluation.tex:558-561`) — update `8%` IPC / `2%` instructions / `2.5 pp` bound.
     - `quickhull` 1c & 160c (`evaluation.tex:1369-1376`) — update `LLC` pp, `Backend Bound` pp, `IPC` %, and `Instructions` % (especially 1c IPC sign/value).
     - `linearrec` 1c & 160c (`evaluation.tex:1415-1424`) — update `Instructions` %, `IPC` %, `Backend Bound` pp, `Task Clock` %, and `LLC` pp.
     - MLton `linearrec` & `delaunay` (`evaluation.tex:2000-2024, 2084-2097`) — update `Instructions` %, `IPC` %, `Task Clock` %, `L1D`/`LLC`/`dTLB` pp, and `Backend Bound` pp.
3. **Rebuild PDF & check checklist:** Run `make` in `latex/` (if TeX Live is installed on the host, or after committing/pulling) to confirm zero LaTeX errors/warnings, and mark items `#118`, `#133`, and `#144` resolved in `reports/nov_30_review.md`.
