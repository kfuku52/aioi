# Ordered branch rows for large DNA and protein trees on Linux ARM

During incremental branch optimization, the shared workspace can
propagate four-state or 20-state rows with a fixed dimension. This
keeps each dot product in its original order and avoids clearing
rows before a kernel which fills them. Protein tips retain their
single-column sibling calculation. On eligible internal protein
siblings at least half the sites must be repeats to reuse projected
rows. The leaf profile computes adjacent left-basis projections
together and uses the observed right-basis row only for a one-hot
tip. Ambiguous observations keep the full projection.

Eligibility requires the ordered Linux AArch64 GCC 13 Release build,
default floating-point controls, eight requested workers, at least
4,096 tips and 128 patterns, an unblocked incremental branch workspace
and no explicit memory limit. The production version limits the
protein path to LG. Both alphabets use four FreeRate categories.

## Measurements on Shirokane, December 20, 2026

The [B simulations](../../benchmarks/model_transfer/lossless_spr_20261219.json)
have 10,000 tips across 1,000 species, 768 nt for GTR+R4 and
256 residues for LG+R4. Aioi 0.1.57-dev was built with GCC 13.2 in
Release mode. Both arms ran sequentially on the same eight
Neoverse-N1 cores. Each arm received 10¹² evaluations and a single
round of NNI plus unrestricted SPR. Parameters and root were fixed,
with branch optimization enabled. All arms reached the round cap.
These are partial searches.

Arrows run from control A to candidate B. Order identifies the
execution sequence. Ratios divide A wall time by B wall time.
Other cores estimates simultaneous work on the allocation. Peak
memory is RSS. B removals count candidates screened by the SPR
sequence ceiling. Hashes are SHA-256 prefixes. Each verified pair
agreed on scores, tree with lengths, trace, model and evaluation
count. Paired RF was zero. Distinct endpoints were rescored
independently within 10⁻⁸. Only identical scoring inputs, options
and verifier binaries shared replay scores. All timings were fresh.

### Ordered outside messages and profiles

Build 136539830, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `111a92b2837e2d42`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136539832.1 | B DNA | Fixed | AB | 221.50 → 209.85 | 474.43 → 457.02 | 5961.25 → 5962.50 | 0.48 → 0.65 | 1.056× | 398991835 |
| 136539832.2 | B DNA | Fixed | BA | 217.07 → 203.23 | 471.07 → 454.22 | 5961.56 → 5961.62 | 0.24 → 0.10 | 1.068× | 398991835 |
| 136539833.3 | B AA | Fixed | BA | 663.63 → 606.07 | 955.81 → 924.07 | 9655.38 → 9657.31 | 3.70 → 3.70 | 1.095× | 398991985 |
| 136539833.4 | B AA | Fixed | AB | 359.65 → 340.93 | 945.41 → 911.18 | 9659.19 → 9659.38 | 0.69 → 0.98 | 1.055× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

The `edge_outside` phase includes propagation and edge-profile
construction. The timers below are inclusive and overlap broader
timers. They are part of the runs above.

| Job | Input | Outside s A | Outside s B | A/B |
| --- | --- | ---: | ---: | ---: |
| 136539832.1 | DNA | 40.63 | 24.22 | 1.678× |
| 136539832.2 | DNA | 40.37 | 23.88 | 1.690× |
| 136539833.3 | AA | 154.99 | 99.08 | 1.564× |
| 136539833.4 | AA | 83.80 | 53.49 | 1.567× |

## Coverage

The new 4,096-tip test compares serial and eight-worker branch
optimization in both alphabets with 129 patterns, repeated subtrees,
ambiguous symbols and one zero rate. It requires identical scores,
trees, branch-update counts, evaluations and traces. Apple tests
exercise the portable path. The ARM kernel requires the Linux build.

Shirokane build 136545281 passed 79/79 native tests, including
`large_native_workspace_correctness` (18.95 s).

## Follow-up with the production LG check

All four additional pairs finished their one-round search. The two
DNA wall ratios were 1.09× and 1.32×. Both protein ratios were
about 1.07×. The run with the larger DNA difference had less competing
work in B. CPU use was 1.8% higher in one DNA run and 1.9–3.3% lower in
the other three runs. These measurements use the protocol and
reference checks above.

### Production eligibility check

Build 136545281, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `ad11ee8c69f78b8b`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136545282.1 | B DNA | Fixed | AB | 308.97 → 234.35 | 473.40 → 481.71 | 5964.38 → 5962.19 | 1.34 → 1.17 | 1.318× | 398991835 |
| 136545282.2 | B DNA | Fixed | BA | 227.75 → 208.63 | 469.37 → 454.98 | 5961.88 → 5963.12 | 2.04 → 1.30 | 1.092× | 398991835 |
| 136545283.3 | B AA | Fixed | BA | 402.81 → 374.07 | 961.51 → 930.24 | 9656.25 → 9658.06 | 1.07 → 1.04 | 1.077× | 398991985 |
| 136545283.4 | B AA | Fixed | AB | 370.07 → 346.10 | 946.15 → 928.51 | 9658.75 → 9657.56 | 0.45 → 0.35 | 1.069× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

| Job | Input | Outside s A | Outside s B | A/B |
| --- | --- | ---: | ---: | ---: |
| 136545282.1 | DNA | 40.52 | 25.71 | 1.576× |
| 136545282.2 | DNA | 40.69 | 23.92 | 1.701× |
| 136545283.3 | AA | 85.24 | 55.46 | 1.537× |
| 136545283.4 | AA | 84.23 | 54.79 | 1.537× |
