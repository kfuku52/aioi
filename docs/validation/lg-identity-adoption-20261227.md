# Fixed LG+R4 identity screening, 27 December 2026

Adopted exact contradictions and both finite bounds for fixed incumbent
comparisons. Both [trials](lg-review-20261227.md) applied without offsets
or fuzz to copies of the supplied a8defb4b snapshot (no Git metadata).

| Changed file | Difference from `positive_panel_recovery.patch` |
| --- | --- |
| `include/aioi/detail/spr_likelihood.hpp` | Same opt-in overload and no-argument behavior. Document empty results for exact conflicts. |
| `src/search/nni.cpp` | Identical call. Exclude refits, rankings and replay. Keep visit charging and contender verification. |
| `src/sequence/spr_likelihood.cpp` | Use staged conflicts and local indexing from `lg_identity_only.patch`. Retain both finite tests, recheck budgets, honor protected edges and poll by traversal count. |
| `tests/unit/spr_boundary_tests.cpp` | Combine and extend both fixtures with ambiguity, suppression, sibling and root cases, late vetoes, near thresholds, resource denial and interrupted retry. |
| `docs/validation/lg-identity-adoption-20261227.md` | New analysis and checks. |

## Decision and error bounds

Require the wide LG guard, eight workers, no CPU or memory limit, four
positive finite rates, checked full and half matrices including fusion,
and a finite unprotected floor. Index or conflict allocation failure
keeps affected joins open. The coordinator indexes and commits, polling
for expiry. One worker owns each cut until the site-block barrier.
A weak stem vetoes identity targets before pruning. Any failed site
scale protects the whole cut. The trial's immediate `+INFINITY` marker
bypassed that veto.

**Exact.** Find a tip at or below the cut and one in the target's distinct
zero component, possibly via its parent. Require true zero lengths all
the way. The second tip stays behind. Suppression adds nonnegative lengths,
preserving zero paths among remaining nodes. Exclude the fused sibling.
Both target halves and the stem are identities. Disjoint masks at one
positive-weight pattern force zero likelihood in every class. Overlap,
gaps or a miss in the first 64 patterns cannot certify a conflict.

**Finite.** The [path envelope](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection)
P bounds the product of unscaled stored peaks for the stem, off-path
sisters and target children after suppression. W sums weighted residual
likelihoods times within-rate stem peaks. Each pattern needs `W > 2^-190 P`.
Positive rates use `peak`. The trial comment invoking `guarded_peak` was
incorrect. Reversal costs under 0.5 log units and the identity split costs
no mass. Allowing rounding, the reversed value exceeds 2^-192 P.

* With no zero-linked cut tip, require `min * 1e27 >= max` for every
  class and pattern. Scaling up avoids threshold underflow. This retains
  at least 2^-90 of each contributing class, hence over 2^-282 P.
* With a tip stem, one reversed class contributes over 2^-194 P. Require
  positive projections on both target children, the residual sister and
  the incoming parent edge (unit outside at the root). Fusion preserves
  positivity. For the three stored neighbors the contributing class peak
  exceeds 2^-200 of the global row peak, since the other peaks fit P up to
  row sums (<1.03 combined) and frequency sum (<=20). A class peak above
  2^-433 in storage lets the checked 1e-12 minimum and 1.000001 row bound
  apply far from underflow. Each neighbor and the ideal incoming projection
  retain >=2^-40 of their class peak at any allowed tip state. Allowing
  22 bits for frequency leaves over 2^-376 P. Distant zero components
  need no further restriction.

Under binary64 nearest rounding with gradual underflow, a nonzero product
peaks at or above 1e-65 after exact binary scaling. An identity or checked
diagonal of at least 1e-5 gives stored peak >2^-233. Undoing scales costs
at most 233 bits per factor apart from row sums. Include the operation
first producing a zero row. Path products need two factors and joins
at most three (two for a unit tip). Off-path rows are shared. Remaining
sister peaks complete P as errors propagate. Even 2^30 operations over
both directions per pattern, 2^-1074 absolute error each and 2^15 for
propagation and sums give <=2^-330 P (<=2^-563 P for a tip). Relative
rounding along two paths of <=20,000 edges with 20-state dots is below
1e-9, inside the existing summation pad. Conditional deductions use
unchanged contexts, numerator and denominator above 1e-245 and total
above 1e-250. They retain the 1e-7 margin, round down and remove at most
three quarters of a pattern's probability bound. Strict comparisons and
the scorer's usual libm assumptions apply.

## Local evidence

Used AppleClang 21 (C++20) on arm64, CMake/CTest 3.31.8 and BEAGLE
source `615c85312953c7febffc0d79b213d060e5302412`. Fresh Release builds
used `BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF`,
`AIOI_BEAGLE_SOURCE_DIR` set locally and at most two build jobs. Release
and sanitizer builds matched the baseline's 100 compiler warnings by file
and message. The final Release CLI digest matched the tested binary.
Serial Release CTest passed **88/88** unfiltered and **1/1** with
`-R '^spr_boundary$'`, no failures or skips. The full suite logged one
existing CMP0054 warning in `version_contract.cmake:40`. With
`AIOI_ENABLE_SANITIZERS=ON` the initial focused run hit CTest's default
1,500 s timeout. The complete updated test passed **1/1** in 3,938.85 s
with `--timeout 21600`, no skips or ASan/UBSan diagnostics.

* Checked 7,168 zero-edge layouts on four shapes against `apply_spr`.
  Of 121,344 nonsibling pairs, 79,374 had witnesses and 3,472 had
  isolated neighborhoods (2,272 at the root). No counterexample.
* Replayed 144,000 ordered placements in panels of 120,000 and 24,000
  split within a cut. Endpoints, ordinary midpoints and floors matched by
  bits. Rejections rose from 47,369 to 47,796 with no reopening. All
  96,204 common survivors matched by bits, including 4,646 mandatory
  scores and 55,601 ties or one-ULP neighbors. Nonfinite returns fell
  from 364 to 48. CPU-Double BEAGLE confirmed **427/427**
  changes (356 then 71), comprising 316 exact zeros, 49 measured stems
  and 62 tip losses. Closest finite loss about one nat.
* A hostile last block kept all 144,000 nonfinite scores, with zero early
  drops. Separate probes passed for denied conflict storage, CPU and
  memory limits, expiry, retry and a duplicate with a mandatory floor.
* Independently enumerated residual paths. With 41, 42 and 43 variable
  tips at the last site, six high floors gave 6, 3 and 0 drops. The
  positive trial gave 6, 4 and 1 (two bypassed vetoes), the exact-only
  trial 1, 0 and 0. At 42, `log2(P/W)` was 190.175 for a tip and 189.175
  for a measured stem. Only the latter passed. All 18 obligatory or
  adjacent floors returned bit-identical scores per version.

One paired CLI check per model used balanced trees with gene i in species
`i//16` (8,192 genes, 512 species). Gene lengths .075 except zeros on
leaves 0, 1, 4, 16, 24, 32 and multiples of 128, cherries starting at
0 or with index 8 or 20 modulo 128, and the right root edge. For
zero-based i and site j, use X if 151 divides i+j, else B if i>32 and
139 divides i+j, else `ARNDCQEGHILKMFPSTWYV[(i//16+j)%20]`.

Used 131 sites, eight threads, fixed undated DTLX (D/T/L .14/.008/.023,
eta zero, detection one), fixed root and branches, SPR, NNI batching off,
one round. Equal-weight rates were (.25,.5,1,2.25) and (0,.25,1,2.75).
Each run returned a feasible verified partial (exit 6) after **1,016,381**
charges, seven panels, one accepted SPR and zero branch updates.

| Snapshot to candidate | Positive | Zero control |
| --- | ---: | ---: |
| Dominated | 992,489 to 993,887 | 992,503 both |
| Early LG drops | 972,390 to 973,413 | 972,390 both |
| Whole-sequence calls | 5,621 to 5,253 | 5,605 both |
| BEAGLE matrices | 75,985 to 75,983 | 75,938 both |
| BEAGLE partials | 112,347 to 104,416 | 111,927 both |
| Reused scale blocks | 0 both | 102 both |
| Joint score, both | -519453.5282726996 | -530777.511664209 |
| Wall s | 171.54 to 250.76 | 139.13 to 161.26 |
| CPU s | 30.69 to 32.35 | 29.28 to 30.55 |
| Peak RSS GiB | 2.860 to 1.604 | 3.172 to 2.457 |

Search, model, objective components, reconciliation state and 515 warnings
matched per pair. Tree, trace and root support matched bytewise. The
coordinator's structured solve counts differed by 511 and 1,066, matching
the respective tree-solve and recipient counter differences. Dynamic
assignment uses separate per-worker models. **Concurrent timings and RSS
are preliminary.** Both pairs showed higher wall and CPU times amid other
builds and tests. CPU-Double BEAGLE ran with zero native preparation calls.
No native ML speed claim. The original Mosaic and Skew inputs were absent.
The supplied pinned Linux measurements cover the trial patch only.
