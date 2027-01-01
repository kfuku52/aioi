# Smaller branch workspaces for flat-scaled FreeRate searches

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

A tip observation does not vary by rate category. In an incremental
workspace with root sharing requested, 32–499 tips, four or twenty
states and four FreeRate categories, store one row of observation
masks per tip and one shared zero-scale row. Above 64 tips with at
least 64 patterns the existing 64-slot observation cache can serve
these rows. For at least 64 patterns reuse the outside-message
buffers by depth during a private branch sweep. Each message still
needs an exact dependency match. A public tree that exchanges a tip
and internal node triggers a layout rebuild. The change leaves
blocked sites, explicit memory budgets and BEAGLE's scale order alone.

## Branch searches against `b1531132`

M2 Max, Apple Clang 21 Release, macOS 27.3, one thread. Compare
standalone processes sequentially on a shared host after a discarded
AB pair and six alternating BA, AB pairs. Median wall and process CPU
cover the search call. Requested MiB sum the sizes passed to ordinary
C++ new and new[] during the call. They exclude C allocation, aligned
allocation and any memory held before the call. Peak RSS comes from
getrusage(RUSAGE_SELF) immediately after the search, including setup.
Times in milliseconds, memory in MiB. The first column gives
model, tips, sites and evaluation limit. Rates use +R4 throughout.

| Workload | Wall ms | CPU ms | Requested | Peak RSS | Evaluations / updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| LG, 31, 67, 800 | 10.35 → 10.26 | 10.34 → 10.25 | 6.99 → 6.99 | 21.26 → 21.29 | 800 / 36 |
| LG, 32, 64, 800 | 9.74 → 9.39 | 9.73 → 9.39 | 6.82 → 3.90 | 21.20 → 17.88 | 800 / 33 |
| GTR, 32, 63, 800 | 1.64 → 1.61 | 1.64 → 1.61 | 1.32 → 1.08 | 13.67 → 13.43 | 800 / 32 |
| GTR, 64, 255, 1600, comb | 37.32 → 36.75 | 37.29 → 36.74 | 12.67 → 8.24 | 29.21 → 24.68 | 1600 / 148 |
| LG, 64, 127, 1600, comb | 159.47 → 158.91 | 159.46 → 158.81 | 29.67 → 20.58 | 52.40 → 43.25 | 1600 / 137 |
| GTR, 65, 129, 2100 | 7.99 → 7.59 | 7.98 → 7.59 | 5.82 → 2.02 | 20.70 → 16.02 | 2100 / 81 |
| LG, 128, 256, 3000 | 142.54 → 138.71 | 142.40 → 138.39 | 83.35 → 32.87 | 117.46 → 66.88 | 2999 / 133 |
| GTR, 128, 768, 3000 | 63.13 → 59.82 | 63.12 → 59.78 | 51.19 → 18.73 | 78.95 → 46.16 | 3000 / 92 |
| LG, 250, 256, 4000 | 214.69 → 206.11 | 214.68 → 205.62 | 138.16 → 58.81 | 193.73 → 114.34 | 4000 / 167 |
| GTR, 499, 513, 4800 | 99.37 → 92.30 | 99.36 → 92.30 | 105.05 → 42.83 | 173.95 → 105.24 | 4799 / 165 |
| LG, 500, 255, 3000 | 238.29 → 238.39 | 238.27 → 238.28 | 110.04 → 110.04 | 210.77 → 210.84 | 3000 / 130 |

All launches agreed on the evaluation and update counts, likelihood
bits, trace and final Newick. Peak RSS and requested bytes fell in
all six pairs of every eligible row. The 31- and 500-tip controls
retained identical allocation volumes. On 128 tips the GTR and LG
wall times fell by 5.2% and 2.7%, with six wins each. Longer paths
still need more live rows. On the two combs the new version made
one extra outside message and reused one fewer. The 0.3% elapsed
difference on the LG comb was inconclusive.

For an ablation, run the same 128-tip inputs with only one change
at a time, in shuffled order (seed 422). With just the depth cache,
requests fell to 32.20 MiB (GTR) and 51.36 MiB (LG). With just
compact observations, requests fell to 37.71 and 64.86 MiB. Using
both brought these to 18.73 and 32.87 MiB. Retaining every compact
observation instead of the 64-slot cache used 20.23 and 35.37 MiB.

## Reproduction

Use the data generation and `search_joint` call from
`check_medium_branch_sweep` in
[sequence_branch_tests.cpp](../../tests/unit/sequence_branch_tests.cpp).
Set the indicated site count and evaluation limit. Use one round,
balanced splits except on the two combs, 0.07 branch lengths and
seed 41. The combs add bit zero to every seventh mask starting at
site zero. Use one fresh sequence owner with incremental caching
and sharing enabled, and an active timing session. Record the
score, evaluations, updates, trace and canonical Newick after the
call. The regression additionally checks profiles against a separate
owner after swapping the root and first tip IDs and swapping back.

## Two-round CLI searches

Use the [128-tip GTR+R4 and LG+R4 commands](short-protein-branches-20270101.md#reproduction)
with one worker. Four alternating process pairs after a discarded
warmup pair. Peak RSS is the value in each CLI run report.

| Model | Wall s | CPU s | Peak RSS MiB | Evaluations |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 6.507 → 6.469 | 6.487 → 6.443 | 135.75 → 56.46 | 112,219 |
| LG+R4 | 12.684 → 12.610 | 12.639 → 12.561 | 185.12 → 74.02 | 114,501 |

Peak RSS fell in every pair. Even the largest new peak was below
the smallest baseline peak (60.2 vs 126.2 MiB for GTR and 89.6
vs 154.7 MiB for LG). Wall time fell in three of four GTR pairs
and two of four LG pairs. Median changes below 1% leave speed
on these searches unresolved. Both reached the round cap, exit 6,
with matching tree bytes, model, scores, Q, ordered trace, budgets
and reconciliation state.
