# FreeRate restart and LG+R4 screening, 27 December 2026

aioi 0.1.65-dev through `54aaa39e` · Shirokane `mjobs.q` · GCC 13.2 Release

The integrated LG+R4 screen cut full sequence calls at fixed branches
while preserving the result at each budget. The optional FreeRate restart
changed the fitted solution. It raised the joint objective on both X1
simulations, with opposite effects on tree accuracy.

Each pair used eight pinned physical cores on a shared node. A and B
identify the two arms within each experiment. Arrows run from control to
candidate regardless of execution order. Repeated orders, limits, starts
and models on the same input are paired observations. They do not supply
independent samples for group comparisons. Higher joint objective J is
better. Lower Robinson–Foulds (RF) distance to known truth is better.
The [five-method comparison](../five_method_comparison.md) covers separate
JC DNA runs on Mac.

## Integrated LG+R4 screen at fixed work

Job `137451682` compared A (`a8defb4b`) with B (`54aaa39e`) on Mosaic
and Skew, each simulated with 1,000 species, 10,000 tips and 768 sites.
Both used a fixed root, fixed branches, positive transfer (T > 0), η = 0
and CPU BEAGLE in double precision. With four positive rates, the
[integrated screen](lg-identity-adoption-20261227.md) can reject a placement
when zero-length paths force incompatible tip states or when either of
two finite bounds rules out improvement. Uncertain placements keep their
usual checks. A zero-rate class disables this screen even if some
branches have zero length.

**36/36 runs returned budget-limited partial results (exit 6).**
The two arms matched on objective components, tree, RF, model, trace
and charged work in 18/18 pairs. Full sequence calls count how often
the search recomputed the sequence likelihood within that budget.

At each limit, Mosaic ran in order `ABBAAB` and Skew in order `BAABBA`.
The first pair in each case and limit counted for equivalence only.
Each row below uses the other two pairs. Times are medians in seconds
and peak RSS is the maximum in GiB for each arm.

### 32,021,000 evaluations with positive rates

| Input | RF (both) | Full sequence calls | Wall s | CPU s | Peak RSS GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 190 | 30,342 → 44 | 772.130 → 321.115 | 1685.36 → 829.81 | 11.475 → 11.472 |
| Skew | 446 | 42,354 → 66 | 740.830 → 223.025 | 1477.770 → 581.725 | 11.389 → 11.386 |

Median wall time fell by **58.41% on Mosaic** and **69.90% on Skew**.
Peak RSS differed by just 0.003 GiB in each case.

### Shorter limits and zero-rate controls

| Input | Evaluations | Rate classes | Wall s |
| --- | ---: | --- | ---: |
| Mosaic | 2,581,000 | All positive | 81.315 → 48.070 |
| Skew | 2,581,000 | All positive | 96.390 → 57.185 |
| Mosaic | 1,139,997 | One zero rate | 46.155 → 45.230 |
| Skew | 1,139,997 | One zero rate | 43.885 → 42.960 |

Both zero-rate controls retained **62 full calls per arm**. Their small
timing differences support no speed claim. The positive-rate savings
apply to these fixed-branch prefixes. They do not predict ML performance
with branch refits or time to normal termination.

## Standalone native ML patch

Jobs `137447118` and `137448219` compared `a8defb4b` with the same source
plus [`lg_native_conflicts.patch`](lg-native-conflicts-20261227.md).
This benchmark patch tests native LG+R4 conflict checks during fixed-root
ML with branch optimization, T > 0 and η = 0. It is separate from the
screen shipped in `54aaa39e`.

* At **2,581,000 evaluations**, both inputs used fresh and deep starts
  with plain and adaptive SPR. Results were identical in 8/8 pairs.
  The patch saved 5,524 full sequence calls in total. Only 4/8 pairs
  ran faster.
* At **32,021,000 evaluations**, plain SPR used the same two starts and
  inputs in both AB and BA order. In 8/8 pairs the patch gave identical
  results and ran faster. Median paired speedup was **1.244×**.
  Total wall time fell **20.54%** with 287,706 fewer full sequence calls.

All runs in both jobs stopped at budget (exit 6). The longer pairs
justify testing the patch through normal ML termination. They provide
no estimate of the gain for the production binary.

## FreeRate restart on 10,000-tip simulations

Job `137429325` used the same `a8defb4b` executable with
[`--freerate-restart`](r4-restart-20261227.md) off (A) and on (B).
Each X1 model had two pairs, one AB and one BA. All **8/8 standard runs
finished normally** with all roots, automatic η and adaptive SPR.
ΔJ is the final score with restart minus the score without it. RF is
raw unrooted distance to the true tree. Wall times are means in seconds
and peak RSS values are maxima in GiB.

| Simulation | Model | Sites | ΔJ | RF to truth | Mean wall s | Max RSS GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| X1-B DNA | GTR+R4 | 1,536 | +22988.8395 | 4 → 6 | 1977.405 → 2162.455 | 11.426 → 11.186 |
| X1-A protein | LG+R4 | 768 | +9872.8331 | 16 → 14 | 5038.585 → 5586.725 | 7.325 → 7.319 |

Restart increased mean wall time by 9.36% on DNA and 10.88% on protein.
The higher J coincided with two more split differences on DNA and two
fewer on protein. These two simulations cannot establish a general
accuracy gain.

The same array also tested distinct warm starts. Six runs finished
normally and two hit a six-round limit. They are excluded from the
standard all-root panel above. The separate X1-A warm-start follow-up
used the same `a8defb4b` binary, held the original root and η fixed and
allowed up to 100,000 NNI-only rounds. In `137432664.1` (AB), the control
finished normally in 1,530.95 s and exactly reproduced the final tree
and trace of the capped study’s control. The restart arm timed out at
19,600 s. In `137432664.2` (BA), restart timed out at 19,600 s before
the control could start. Of four expected arms, one finished normally,
two timed out and one was missing, leaving **0/2 complete pairs**.
Safe progress snapshots for the restart arms showed 178 rounds (AB)
and 188 rounds (BA). In the final hour, J rose by only 0.0634 (AB)
and 0.0646 (BA). Both gains came entirely from the sequence term.
Neither snapshot establishes final RF or convergence.

## Triphyophyllum orthogroups

Job `137431961` compared restart off and on in ten matched orthogroups
of 400–600 tips under two models per group. Both arms finished normally
in **18/20 pairs**. Of those, **17/18** agreed on topology.

The exception was DNA orthogroup **OG0000067** with 401 tips, two
represented species and 1,500 sites. Restart raised J by **+31.2115**
and wall time rose from about 1,109 to 1,589 s. Raw unrooted RF **between
the two fitted trees** was 244 and fell to 238 after collapsing
exactly zero-length edges. Truth is unknown, so the higher score cannot
identify the more accurate tree.

The DNA pairs for OG35 and OG38 both reached the 28-round cap with
unchanged scores and trees across arms. They remain outside the normal
denominator. Follow-up runs are separate.

## Practical use

The restart remains off by default. For an eligible fit with a rare,
fast class, compare both settings from the same start with separate
output prefixes. Check `attempted` and `accepted` in `freerate_restart`,
confirm how both searches stopped and compare J and tree splits.
A gain on the current topology can change the subsequent search.
Neither [NNI before global SPR](nni-before-global-20261227.md) nor its
[gain threshold](nni-priority-20261227.md) changes production defaults.
Both remain trial-only.
