# Parallel NNI stall rescue trial, 28–29 December 2026 (JST)

Both Release builds used 0.1.69-dev (`eeddd769`) with
`benchmarks/streamed_spr/r4_plateau_acceleration.patch`. The trial added
`benchmarks/streamed_spr/parallel_nni_rescue.patch` (`c71e4f5b`). No probe patch
is needed. The [terminal-work report](nni-terminal-work-20261227.md) describes
why all 40 X1-A proposals still need the full sweep. The supplied 806–825 s
at 2.68–2.94 cores motivated this trial.

## X1-A restart at 10,000 tips

Each configuration had one independent run on a shared Mac (M2 Max).
The single simulated X1-A case had 1,000 species, 10,000 tips and 768 amino
acid sites (768 patterns). The fixed-root LG+R4 DTLX restart used the supplied
ML end tree and parameters with eta fixed at 0.5456547078172163.

```text
--freerate-restart --freerate-scale-step off --topology-moves nni
--sequence-seed off --threads 8 --seed 0 --max-evaluations 1000000000000
--max-rounds 6 --root-support off --traceback-mode off
```

Rows follow execution order. The three consecutive runs on 29 December used
the same trial binary. Wall and CPU times cover whole runs without summing
lane timings. Peak RSS is the maximum resident set size from `/usr/bin/time -l`.

| Date | Configuration | Wall (s) | CPU (s) | Peak RSS (GiB) |
| --- | --- | ---: | ---: | ---: |
| 28 Dec | Plateau only | 1609.36 | 4922.09 | 7.21 |
| 29 Dec | Trial, requested 2 | 1254.31 | 4790.17 | 11.73 |
| 29 Dec | Trial, unset (serial) | 1606.55 | 4924.62 | 6.80 |
| 29 Dec | Trial, requested 4 | 1165.66 | 4894.66 | 22.34 |

Parallel lanes consumed 40/40 proposals at each requested width. Relative
to the unset run, wall time fell 21.9% at width 2 and 27.44% at width 4.
Moving from width 2 to 4 saved 88.65 s and increased peak RSS by 10.61 GiB.

All runs (4/4) stopped at `free-rate-small-continuous-gain` after five rounds
with exit 0. There were no failures, partial runs, timeouts or missing rows.
The tree with branch lengths, trace hashes, model, scores, search,
`substitution_Q` and reconciliation state digest matched exactly. Each run
recorded 9,382,241 evaluations, 678,344 updates and `J = -4198557.5557076065`.
Raw unrooted RF was 14 to truth and zero between every pair of runs.

This restart cannot establish convergence from other starts or predict speed
on other platforms, in end-to-end SPR, in transfer-positive cases or in
production. Parallel rescue remains experimental with no default change.
The separate standing JC refresh is in `lg-ml-panels-20261229.md`.

## Admission and accounting

Only the exact strings `AIOI_TRIAL_NNI_RESCUE_WORKERS=2` and `=4` request
parallel work. The default and all other values keep serial rescue and are
silent. A valid request prints one `aioi: nni_rescue` stderr line per rescue
pool. `workers` identifies the outer width used for the consumed parallel
prefix, zero if none. `consumed` and `total` expose partial fallback.

The gate requires streamed fixed-root NNI with branch fitting, no MAD or
local MSC, no CPU, wall, boundary or memory budget, no automatic round
allowance, and enough candidates and scoring threads. The private factory
requires full native double shared LG+R4 with compact native tips, ordered
floating-point controls, at most 10,000 taxa and at most 768 patterns.
Reconciliation is already scored. As in serial branch verification, its
value and the prior stay fixed. No worker calls a reconciliation backend.

For one non-root edge the maximum charge is 12 Newton derivatives, two
boundary probes, two more endpoints in `maximize_bounded`, a possible
midpoint if its initial point is out of bounds, at most `branch_iterations`
interior trials and one full verification. The last charge also covers
the solver's reservation before a probe. With M rescue indices and N nodes
including the skipped root, require remaining evaluations divided first
by M and then by N to be at least 18, then compare the iteration count
with the quotient minus 18. This avoids overflow. At 40 × 19,999 nodes
and 30 iterations the reserve is 38,398,080. A tighter cap takes the
original serial path, including any partial proposal and budget stop.

## Execution

* The owner copies the fitted or lazy tree in selection order before handing
  it to a worker. Each lane owns a sequence workspace built from the current
  substitution, sharing only immutable patterns. The original numeric cache
  is released before the private slabs grow. At the supplied ~6 GiB per
  workspace, plan for roughly 12 or 24 GiB of slabs, plus the rest of the
  process. Actual peak RSS depends on the tree and allocator.
* Waves reuse those workspaces. Each team, including its candidate thread,
  gets at most `floor(min(8, scoring_threads) / width)` active threads.
  Native pruning and outside dispatch keep their original site slices
  and distribute them across the smaller team. The raw model thread request
  still selects the same kernels and packed branch trials.
* The common optimizer uses the original stop and evaluation closures in
  serial. Trial threads have private trees, scores, charges and timing.
  The owner consumes futures in union order, calls the same strict
  `retain` (> best + 1e-8), sums evaluations and updates even for losers,
  and merges timing once. The incumbent stays unchanged until `commit`.
  Progress reports consumed candidates and polls while waiting. Overlapping
  timing sums can exceed elapsed time. Cold caches can change row counts.
* Allocation or thread failure joins outstanding jobs before destroying
  lanes. Only the successfully retained or rejected prefix counts. The
  original serial loop starts at the first unconsumed index. Numerical
  errors propagate. No winner shortens the union.

## Verification

Disposable offline builds used CMake 3.31.8, AppleClang 21, the supplied
BEAGLE source at `615c85312953c7febffc0d79b213d060e5302412`, and C++20.

```sh
cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
cmake --build "$build" --parallel 4
ctest --test-dir "$build" --parallel 6 --output-on-failure
AIOI_TRIAL_NNI_RESCUE_WORKERS=4 ctest --test-dir "$build" --parallel 6 --output-on-failure
```

CTest passed 88/88 on the plateau-only build, 88/88 on the trial with
`AIOI_TRIAL_NNI_RESCUE_WORKERS` unset and 88/88 on the trial with width 4
requested. Neither trial run had skips or failures. The 100 compiler
warnings matched the plateau-only build by file and message. The detailed test logs
include the existing CMP0054 developer warning in `version_contract.cmake`
and expected validation fixture warnings. Strict forward and reverse apply,
file comparison with the built sources and whitespace checks passed.

### Numerical controls

A temporary C++ driver compared `search_joint` with the plateau-only build.
Both widths matched the trace, tree and branch bits, score components, stop,
charges, updates, moves, and branch/edge timing call counts. Separate
instrumented copies also matched every rescue index, score, branch length,
running best objective and cumulative count in order. All three searches
stopped at `no-improving-tested-move`.

| Patterns | Rescue count | Rescue evaluations | Rescue updates | Total evaluations | Total updates |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 34 | 313,386 | 30,615 | 391,516 | 34,938 |
| 10 | 40 | 203,040 | 0 | 289,479 | 3,189 |
| 2 | 33 | 150,876 | 0 | 212,597 | 2,085 |

The 35-pattern case used X1-A's fixed eta 0.5456547078172163 and D/T/L
0.1/0.05/0.2. Thirty proposals made verified updates and none won.
A balanced tree paired consecutive tips 0–1023, mapped by halves to
`(A,B)` with detection 0.9. Tip lengths started at zero and internal edges
at 0.015. After 55 constant A sites, each level j = 1…9 contributed one
column per distinct `(tip >> j) % 4` value, C for the matching group and
A elsewhere. The smaller controls used lengths 0.01, T = 1e-12, eta = 1e-10
and ten constant A sites plus either nine bit columns (j = 1…9, A for
set bits, C otherwise) or one column with C for tips whose index
modulo four is below two and A elsewhere. All used fixed LG+R4 inputs
(rates 0.04/0.25/1/2, equal weights), eight threads, batching off, K = 4,
eight Brent iterations, six rounds maximum and a 10^12 evaluation cap.

* A one-species control with the first NNI applied to the starting tree,
  K = 0, T = 0, eta = 1e-14 and C only on the first pair in the variable
  column exercised a winning rescue. Both widths matched the commit at
  evaluation 208,890, the following branch sweep and a second rescue,
  64 proposals in total.
* In the two-pattern control the admission threshold was 1,818,047.
  One fewer forced serial execution. A cap of 90,000 stopped identically
  in candidate seven at 89,999. CPU, wall, boundary, memory, one scoring
  thread and a maximum-size iteration count all stayed serial. Six invalid
  flag values stayed silent. Injected worker allocation and launch failures
  after five and four consumed proposals reproduced every serial row.
  A progress run had monotone counts and the committed incumbent throughout
  rescue, ending at the exact search totals.
* A separate 4,096-tip, 768-pattern LG+R4 test compared a warm eight-thread
  workspace with cold private teams of four, two and one. All 896 double
  values matched bitwise across two NNI trees and 128 sampled coordinates,
  including packed derivatives, endpoints, interior trials and native root
  verification. Reported team sizes matched the caps.
