# One-state SPR reconciliation with zero transfer and loss

## Scoring

The [sparse scan](sparse-spr-cursor-20261219.md) only needs a
reconciliation score for placements that survived the zero test.
For zero loss, no transfer, complete detection and an exactly zero
extinction vector, a nonempty inside row can be supported only at
the species LCA of the observed descendants. The same-species
duplication has weight 2 × pD, including both orientations. A
speciation requires sister states and contributes pS at their
parent. Every other combination gives zero.

This also holds after either X1 rotation since regrouping children
preserves their union. The scorer sums up to five terms in log space.
The label multiplicities telescope to one log-factorial adjustment
per species at the root. The origin prior and ascertainment
correction also enter once. A cursor can update just the changed
nodes. A different cursor or gap between revisions forces a rebuild.
The usual full recheck still applies to proposals within 10⁻⁶ of
the incumbent or better.

Tests compare with ordinary evaluation at η of 0, 0.2 and 1, including
all-duplication trees, infeasible placements, successive views, skipped
revisions, repeated reads, and a model that allows transfer.

## Shirokane, December 19, 2026

Use [Simulation B](../../benchmarks/model_transfer/lossless_spr_20261219.json),
10,000 tips and 1,000 species. DNA uses 768 nt and GTR+R4, protein
uses 256 residues and LG+R4. Set the evaluation ceiling to 64,020,000
and wall limit to 2,700 s with one round. Branches, root, substitution
and DTLX parameters are fixed. Both arms run on the same eight
physical Neoverse-N1 cores, one after the other. Other cores estimates
competing work on those cores.

A used the bulk cursor (SHA-256 prefix `75513e66e8ffe1a6`). B added the one-state
scorer (`d6d61d371f540060`). Build 136518276 used aioi 0.1.57-dev and GCC
13.2.0 Release. The candidate passed 79/79 native tests.
The speed ratio divides A wall time by B wall time.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B skipped sequence scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136518277.1 | B DNA | Fixed | AB | 18.23 → 13.66 | 33.07 → 28.56 | 4463.75 → 4461.69 | 0.55 → 0.97 | 1.335× | 63940204 |
| 136518277.2 | B DNA | Fixed | BA | 22.20 → 15.36 | 33.46 → 28.77 | 4463.69 → 4461.50 | 1.17 → 0.76 | 1.445× | 63940204 |
| 136518278.3 | B AA | Fixed | BA | 37.24 → 31.89 | 95.44 → 90.47 | 7788.50 → 7786.31 | 0.52 → 0.13 | 1.168× | 63940212 |
| 136518278.4 | B AA | Fixed | AB | 34.70 → 29.99 | 95.67 → 90.74 | 7788.19 → 7787.62 | 0.18 → 0.27 | 1.157× | 63940212 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,063.953909 | -23,357.103361 | -1,304,421.057271 | 2 | 76 |

The paired speed ratios were 1.33–1.45× for DNA and 1.16–1.17× for protein. In all four pairs, the fitted state, scores, ordered traces
and output trees including branch lengths matched (RF 0). Independent
full-site replays agreed within 4 × 10⁻⁹. All eight runs stopped at
the evaluation ceiling. None failed, timed out or went missing.

[Ordinary stopping results](sparse-spr-cursor-20261219.md#longer-checks)
are separate runs with the same fixed models and longer limits.

## Numerical check

On Apple M2 Max, the same two inputs were scanned for 1,600,003
placements each at offsets 0, 189,000,000 and 397,000,000. We compared
every compatible ancestor pair and every 300,001st position against
the ordinary evaluator. Of 28,486 checks, 9,476 were
finite. Support, ascertainment correction and the best sampled position
agreed in every window. The largest absolute log-likelihood difference
was 7.28 × 10⁻¹² with 4,566 values differing in the last digits.
The 64,020,000-evaluation Mac endpoints also matched in both cases.
