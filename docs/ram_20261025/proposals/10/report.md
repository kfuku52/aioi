# Proposal 10 — pack dated species/time grids

Decision: **defer full packing**. A large theoretical RAM opportunity exists,
but it changes the time-function representation and requires a dedicated dated
equivalence campaign. No production source, build or timing was changed.

Analyzed published source `2814e623f442e142275b6ba9ccd88cc2b7c87614`, chiefly
`src/reconciliation/dated.cpp` and `include/aioi/dated.hpp`. Repository AGENTS.md
and benchmark-performance SKILL.md were read. This is a static design assessment,
not evidence of measured RSS improvement.

## Current storage and opportunity

Let N be species nodes, Q stored time samples, G gene nodes and
A = sum_epoch(active_branches * (steps + 1)). Each time-function grid stores a
value and Hermite derivative for every species/sample: **16*N*Q bytes**.
`e` and `e_ext` retain two grids (constructor lines 51, 85–86). Every `Inside`
likewise owns one grid (`inside`, lines 129–130). `evaluate` retains all G
completed inside results (line 198), in addition to join/X1 temporary terms.
Thus the main payload is approximately `16*N*Q*(G+2)` bytes, excluding counts,
temporary joins, allocator overhead and integration scratch.

Illustrative calculated payloads with Q=401 (not a predicted grid for every
tree/rate configuration):

| Species / genes | One grid | Both extinction grids | Retained inside grids |
|---|---:|---:|---:|
| 100 / 100 | 1.218 MiB | 2.435 MiB | 242.310 MiB |
| 1000 / 1000 | 12.231 MiB | 24.463 MiB | 24450.629 MiB |

The exact byte arithmetic is saved in `storage-estimates.json`. It illustrates
why tiny dated examples cannot establish large dated acceptance. Time samples
also grow with epoch endpoints and high hazards, so Q is workload dependent.

Active slots alone would need approximately `16*A` bytes per grid. The naive
potential saving `16*(N*Q-A)` is an upper bound: branch-boundary records, index
metadata and public compatibility materialization still consume RAM.

## Why active-only omission is incorrect

- `inside` lines 132–140 reads both younger child endpoints at the **current**
  epoch offset when folding a speciation. Those children may no longer belong
  to the older epoch's active set. Omitting all inactive slots would lose values
  needed by the boundary condition.
- Postorder explicitly folds chains of simultaneous speciations, including
  zero-duration branches. These branches can have no positive-duration active
  samples yet still require a boundary value. A packed layout needs explicit
  endpoint/boundary records and a rule for both sides of each epoch.
- Zero stem retains an additional older-side root endpoint (lines 83–84), used
  for crown origin. It must survive a packed implementation.
- `interpolate` uses both values and derivatives at both adjacent endpoints
  (lines 91–96); retaining just values changes the cubic Hermite model.
- Normalization computes a global maximum over species/time values and scales
  all values **and derivatives** (lines 16–26). The packed representation must
  include each boundary maximum and preserve the same scale semantics.
- Uniform branch-time origin integrates each active branch with the Hermite
  derivative correction (lines 165–176). A new traversal must keep the original
  epoch/branch/sample addition order if bitwise equivalence is intended.
- `leaf`, `join`, `extinction` and `biological_extinction` expose dense vectors;
  `join` validates `2*N*Q` dimensions (lines 181–188). Existing tests construct
  and mutate synthetic dense `Inside` time functions. A packed production path
  must preserve those APIs, for example via a separate internal representation.

## Smaller alternatives

1. **Lazy biological extinction grid.** `e_ext` is computed in every constructor,
   but likelihood/ascertainment use `e`; in the published code the biological
   grid is accessed by its public accessor and tests, not ordinary inference.
   Lazily constructing it could remove one `16*N*Q` grid and one extinction
   integration in ordinary CLI use. Do not silently delete it: its accessor
   returns an owned stable const reference, and deferral changes numerical
   validation/error timing. This is a separate compatibility decision, not an
   immediately safe erase.
2. **Shared immutable species context.** Species, mapping, quality, age/order
   and epoch cut times can be shared across rate trials. However, `limit` is
   `min(max_step, .025 / hazard)` (line 73), so epoch step counts, sample offsets
   and extinction grids depend on the trial rates. Reusing a rate-dependent grid
   as immutable topology would be incorrect. Sharing only topology/metadata
   offers O(N+mapping) savings while numeric grids dominate.
3. **Last-use inside reclamation.** Before packed storage, investigate explicit
   last-consumer counts for the ordinary two-child join and X1 grandchild joins.
   Clearing a child immediately after its parent is computed is insufficient:
   its parent's parent can still use the grandchild F values in X1. A counted
   two-level dependency plan may reduce G live grids without public API changes.

## Required validation before adoption

Freeze dated balanced and ladder workloads at several species/gene sizes;
include simultaneous internal ages, zero-length edges, zero/nonzero stem,
uniform/crown origin, rho=0/interior/1, zero/high hazards, DL/DTL/DTLX eta=0/1,
and multiple gene copies per species. Compare all values/derivatives, scales,
ascertainment and final scores to the published dense implementation. Preserve
raw B versus F semantics and use independent all-latent-H small-tree checks.
Retain current synthetic off-support tests and step-halving convergence tests.
Measure repeated serial paired RSS/wall time; include the finer independent
final verifier and parameter-clone lifetimes. Run native/reference/ASan/UBSan
and the standing five-method report with all missing/failed/timeout rows visible.

Because the standing cohort is undated, passing it alone cannot validate this
dated representation change. Register the new dated cohort explicitly.
