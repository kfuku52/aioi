# Fixed-root NNI stall work, 27 December 2026

**The final sweeps are on trial trees.** In the supplied round 5, the incumbent
stayed at J = -4198557.555670719 from `branches` to `stop`. The extra 501,131
branch updates (679,539 − 178,408) count verified improvements on proposals
that were discarded. The 3,797,595 additional charges (9,575,782 − 5,778,187)
cover rescoring and rescue. Neither number measures elapsed time.

Scope is the supplied X1-A warm tree and fitted coefficients, 10,000 tips,
768 sites, LG+R4, ML DTLX, fixed eta 0.5456547078172163, fixed root, all
branches, NNI, batching and sequence seed off, FreeRate restart, scale step
off, 8 threads, no wall cap, 10^12 evaluations. Line numbers below refer to
0.1.65-dev (supplied 94dde2b4) **after** `r4_plateau_acceleration.patch`,
before this incremental probe.

## Path through the search

* `src/cli/analysis.cpp` 823–829, 854–857, 1055, 1264. Fixed eta takes
  `run_analysis → tracked_search("primary_search") → search_joint`.
  Restart enables the internal line hook even with scale step off.
  `FreeRateLine::scale` dispatches to `split` (`src/search/parameters.cpp`
  171–173). The separate `--terminal-nni` pass requires free-root,
  constant-rate DNA (analysis.cpp 443–450).
* `src/search/nni.cpp` 1367–1395, 1556–1734, 2620, 2856–2935.
  `scan_nni` stores scored moves in `ranked`. The first deduplicated
  union takes joint top K, sequence and reconciliation top min(K,4)
  each, and up to four evenly spaced indices for K > 0. `materialize`
  makes private trees. `optimize(changed,2)` tries up to two passes on
  changed non-root edges. `retain` copies a leader only above best + 1e-8.
* 1116–1121, 1187, 2937–2994. With no winning proposal, `fit()` then
  `all_branches(8)` update the incumbent. For fitted FreeRate here,
  `continuous_gain > 0.001` starts another round after any plateau
  projection. The supplied +0.760973 jump at charge 4,479,099 belongs
  to round 4. Round 5 tests its own gain. At or below 0.001 the code
  resets best and retests candidates before deciding to stop.
* 3016–3058, 3077–3108. Fixed-root NNI runs `evaluate(view(c),c.score)`
  once per ranked proposal, retaining locally fitted trees and rebuilding
  lazy moves from the round-start copy. Neither inherits the intervening
  incumbent sweep. If best ≤ incumbent + 1e-8, rescue takes the union
  of joint top 32, sequence top 8 and reconciliation top 8 on the new
  scores. Despite the SPR comment this includes NNI.
  Every distinct index gets `optimize(postorder,1)` and `retain`, even
  after a new leader. Only `commit` installs a discrete improvement.
  A gain in (1e-7, 0.001] without a commit stops as
  `free-rate-small-continuous-gain`. No improvement above 1e-8 stops as
  `no-improving-tested-move`. The supplied endpoints alone do not give
  the round-start J. The final CLI score check is separate from the
  search cap (analysis.cpp 1317–1376).
* 929–1092. Each non-root coordinate can charge derivatives, trial
  lengths and a full sequence check at a changed length. Same-topology
  verification reuses reconciliation. The solver reserves a verification
  charge and stops passes without a gain above 1e-7. A verified gain
  above 1e-8 increments `result.branch_updates` even on a private tree.
  Only `all_branches` traces `branches`. The 109 checkpoints sample
  incumbent J and cumulative work on a timer
  (`src/numerics/progress.cpp` 107–110, 183–207).

## Controls and limits

`--candidate-refinements` sets K (default 8). Zero removes local selection but
leaves the 32/8/8 rescue intact. The 8/3/3 alternative requires adaptive
SPR. Batching off leaves both loops active. No independent rescue switch
was found. `--branch-optimization off` conflicts with restart.
`AIOI_DISABLE_R4_PLATEAU` disables projection alone. `--max-rounds`
and `--max-evaluations` limit search.

The code skips rescue after a winning rescore, deduplicates within each
union and reuses scores at unchanged lengths. With no memory plan Brent
can reuse endpoint scores while still charging trials. Rescue's initial
index fill duplicates `candidate_score_prefix`'s fill
(`include/aioi/detail/candidate_selection.hpp` 53–54). Removing it saves
no scores. Even a flat fit can change model parameters. A previous local
fit covers fewer edges. Neither bounds the full sweep. No exact shortcut
for the branch work was established.

## Probe and independent checks

Apply `benchmarks/streamed_spr/nni_terminal_work.patch` second. Set
`AIOI_NNI_TERMINAL_WORK=1` for one stderr line per completed scan on
streamed fixed-root NNI with branch fitting, batching off, no MAD or
local MSC selection. Otherwise silent. `fit_end` and `fit_updates` are
cumulative at the stall sweep, before any projection, or zero if absent.
`local_` and `rescue_` count selected indices, calls, completions, coordinate
visits, verification attempts, charges, updates, candidates improving
their own J, beating the incumbent by >1e-8, and replacing best.
`overlap` counts rescue starts on locally materialized trees. `winner`
identifies the committed source or `none`. `replay_local` means a stored
tree won on rescoring. Times in seconds cover the replay loop and each
pool's trials from materialization through retain. Budget returns include
partial work. Exception unwinding suppresses the line.

For a complete repeat, compare plateau-only, probe unset and probe enabled
with the same inputs and limits. Require identical search trace, final tree,
fitted parameters, score components, stop reason and charges. Check these
identities against the trace, diagnostics and `--profile-timing`.

1. Sum ranked = topology_candidates = 99,980 for five full scans.
   `NniCandidates::size` gives 2 × (10,000 − 2) = 19,996 per scan without
   duplicate labels. Sum rescue_calls = stall_rescue_candidates.
   Both pools' calls plus the number of `branches` actions must equal
   branch_optimization.calls (supplied 128).
2. For complete pools selected = calls = complete, updates ≤ checks ≤
   coords, retained ≤ beats ≤ calls. Round 5 expects 32–48 rescue calls,
   each visiting 19,998 non-root edges (639,936–959,904 visits).
   Checks count changed-length verifications only. If 647,292 denotes
   whole-run branch_coordinate_verify.calls, at least 32,247 updates
   came from outside these checks (679,539 − 647,292). Restart and
   projection count changed lengths in bulk (parameters.cpp 133, 332).
3. For the supplied tail expect budget=0, winner=none, rescue_retained=0,
   fit_end=5,778,187 and fit_updates=178,408. Stop minus fit_end must equal
   rescored + rescue_charges, predicting 19,996 + 3,777,599. Final updates
   minus fit_updates must equal rescue_updates = 501,131.

Offline Release compile database, CMake 3.31.8, pinned BEAGLE, AppleClang
21 C++20. Strict apply and reverse checks passed. Both versions of
`nni.cpp` passed `-fsyntax-only` with the same 13 warnings. An
isolated test of the extracted counters and gate passed 5 flag settings
× 8 synthetic state cases, including discarded trials, partial return and
exception unwinding. No full build, CTest or workload rerun here. Search
counts above are supplied or derived.
