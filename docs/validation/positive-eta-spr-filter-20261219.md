# Stopping sequence scoring early in positive-η SPR

A factored positive-η cut provides the reconciliation log likelihood
before the site pass starts. An eligible unrestricted scan can use
the same [sequence bounds](spr-large-bounds-20261219.md) as a zero-η scan.
Both cursors defer constructing a candidate tree until a score needs
it. A score table stays alive through the final partial panel.

With no shortlist, a candidate must miss the incumbent's recheck
range. With a shortlist, all three score lists must first be full.
The reconciliation score must trail its cutoff by more than 10⁻⁶.
The sequence upper bound must miss both the sequence cutoff and
the lower of the incumbent and the joint cutoff, with an extra
margin of 10⁻⁵. The joint test accounts for the η penalty.
The four designated exploratory ordinals are exempt. A missing
or nonfinite reconciliation leaves the sequence floor open.
Screened placements still count and retain their stream positions.
The path requires at least 640,000 remaining evaluations, 8,192 tips
and the large positive-η cut scorer. The shortlist case requires
the streamed ranking path. There is no change to the radius
schedule or stop rule.

## Paired measurements

On December 19, 2026 we ran aioi 0.1.57-dev on Shirokane, GCC 13.2
Release on eight Neoverse-N1 cores per allocation. Each pair ran
serially in the listed order on the same cores. Other cores estimates
concurrent usage. The ratio divides A wall time by B wall time.
We used the [positive-spr16-2420000 profile](../../benchmarks/streamed_spr/large_freerate_20261219.json)
with 10,000 tips, 1,000 species, fixed substitution parameters and
branches, D = T = 0.1 and L = 0.2. DNA used GTR+R4 and η = 0.35,
protein used LG+R4 and η = 0.45. B has 768 nucleotides or 256 amino
acids, X1 B has 1,536 nucleotides and X1 A has 768 amino acids.

All 20 arms reached 2,420,000 evaluations in the first round,
with a ceiling of 3,100 s per arm. This includes NNI and part of
unrestricted SPR. No timeouts or failures occurred. Both candidate
builds passed 79/79 native tests. These timings do not measure
convergence or the full cost of a ranked neighborhood.

### Initial implementation

Build 136512836 compared the earlier positive-η scorer (A `7df4c8c7901c51c4`)
and the first implementation of the filter (B `6dd9eca58f40b58a`).

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B screened |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136512837.1 | B DNA | Fixed | BA | 828.05 → 800.24 | 5066.52 → 4879.11 | 6063.00 → 8079.00 | 0.37 → 0.34 | 1.035× | 2400002 |
| 136512837.2 | B DNA | Fixed | AB | 834.65 → 795.65 | 5072.21 → 4864.64 | 6063.31 → 8079.38 | 0.73 → 0.74 | 1.049× | 2400002 |
| 136512839.1 | B AA | Fixed | AB | 891.67 → 834.88 | 5412.63 → 4971.55 | 6222.88 → 12573.75 | 0.59 → 0.83 | 1.068× | 2399997 |
| 136512839.2 | B AA | Fixed | BA | 874.35 → 811.12 | 5389.11 → 4965.97 | 6222.50 → 12574.12 | 0.33 → 0.40 | 1.078× | 2399997 |

### With shared NNI and graft scoring

Build 136523906 compared a baseline including
[parallel NNI preparation](parallel-x1-nni-20261219.md)
(A `fb4254d3ddd84cfa`) with screening and deferred tree updates
(B `2ab2d07ad989f2e5`). The speed ratios ranged from 1.16× to 1.55×.
The additional peak RSS was 2,016–8,134 MiB. Large projected
site buffers make this a time and memory tradeoff.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B screened |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136523909.1 | B DNA | Fixed | AB | 226.23 → 195.37 | 805.64 → 619.69 | 6286.75 → 8302.44 | 2.00 → 2.92 | 1.158× | 2400002 |
| 136523909.2 | B DNA | Fixed | BA | 161.94 → 137.05 | 807.51 → 636.28 | 6289.50 → 8343.12 | 0.56 → 0.32 | 1.182× | 2400002 |
| 136523911.1 | B AA | Fixed | BA | 250.34 → 175.97 | 1133.23 → 712.04 | 6421.19 → 12761.62 | 0.73 → 1.02 | 1.423× | 2399997 |
| 136523911.2 | B AA | Fixed | AB | 230.36 → 166.14 | 1103.82 → 699.37 | 6421.69 → 12756.12 | 0.13 → 0.30 | 1.387× | 2399997 |
| 136523912.3 | X1 B DNA | Fixed | BA | 260.76 → 168.20 | 1062.58 → 673.57 | 6536.94 → 12548.31 | 1.20 → 0.95 | 1.550× | 2399996 |
| 136523913.4 | X1 A AA | Fixed | BA | 409.61 → 291.82 | 2085.13 → 1111.61 | 8128.12 → 16262.50 | 0.40 → 0.51 | 1.404× | 2399996 |

All ten pairs matched in tree including lengths, fitted model,
trace and scores. Pair RF was zero throughout. Independent full-site
replay agreed within 4 × 10⁻⁹. Both studies reached the same B states.

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

## Ranked prefix check

An instrumented local build forced the ranking path on the first
800,003 SPR candidates after NNI in a capped 820,000-evaluation run.
It rescored every position across all sites. Each rejected score
fell below its floor and each retained sequence score matched the
full score exactly. An independent unscreened run produced the same
ranked placements, printed scores at 17 significant digits and
exploratory ordinals. The instrumented runs are correctness checks
only.

| Input | SPR positions | Screened | Retained records |
| --- | ---: | ---: | ---: |
| B DNA | 800,003 | 639,929 | 49/49 identical |
| B AA | 800,003 | 639,873 | 49/49 identical |
