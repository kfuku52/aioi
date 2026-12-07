# Large-tree adaptive SPR and sequence pruning

For adaptive SPR on trees with at least 4,096 gene tips, aioi retains the
radius-four neighborhood while gains remain material. Either two small
local gains or a stall can still trigger a search over all radii. The
previous mandatory expansion after six rounds remains in the smaller
adaptive search. Explicit unrestricted SPR remains available.

For supported x86-64 R4 configurations, the sequence scorer can send the
changed rows from a candidate SPR edit to the existing shared pruning
workspace. The workers each prune a contiguous site range in the original
row order. The root likelihood still accumulates site terms in the original
order. Candidate pruning uses up to four of the requested workers. Long
frontiers must fit the existing scratch and observation limits.

## Ordered sequence-score checks on Shirokane

Job 134648543 used GCC 13.2 Release and the signed Simulation B starting tree
with 10,000 gene tips. The GTR+R4 alignment has 768 DNA patterns and the LG+R4
alignment has 256 amino-acid patterns. Each pair or triplet ran on one set of
eight physical cores on node-e0a17. The DNA and protein tasks occupied different
cores. The timing includes workspace setup, moving the cursor and writing the
scores. Baseline, four-requested and eight-requested candidate arms evaluated
4,096 placements per window, three times with reversed execution order in one
repetition. The score streams matched byte for byte in all windows and runs.

| Model | Radius | Cursor offset | Baseline median s | Four-worker median s | Eight-requested median s |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 0 | 0 | 7.93 | 4.74 | 5.36 |
| GTR+R4 | 0 | 100,000 | 8.15 | 4.94 | 5.39 |
| GTR+R4 | 4 | 0 | 6.99 | 4.27 | 4.92 |
| LG+R4 | 0 | 0 | 13.44 | 4.78 | 4.79 |
| LG+R4 | 0 | 100,000 | 10.51 | 4.91 | 4.87 |
| LG+R4 | 4 | 0 | 6.79 | 4.02 | 3.87 |

The eight-requested LG arm also used four workers. LG baseline times in the
first window ranged from 8.52 to 13.55 seconds on the shared host. The speed
ratios apply to these sequence-only windows. Peak process RSS was
1,337–1,339 MiB for DNA and 1,558–1,560 MiB for protein across the listed arms.

## Adaptive search and auto-X trials

At 930 seconds from progress initialization, the latest sampled committed
objective in the B DNA DTL test was −2,814,781.014980 in round nine for the
adaptive prototype. The version with mandatory expansion was at
−2,815,033.128224 in round seven. These interim samples came from separate
EPYC 9654 nodes in jobs 134648001 and 134648039. The latter returned a
verified tree at the 1,260-second cap with objective −2,815,001.113964.
The reciprocal-arm comparison in job 134648039 also uses the same
allocation for each pair. These clocks measure search time and the short
runs use a cap. Common IQ-TREE sequence refits, DTL rescoring and RF for the
short trials follow in collector 134648766.

Experimental early NNI acceptance (134648001) and 50% and 75% wall shares
for the eta-zero boundary (134648000) are separate trial builds. In C LG+R4
DTLX, the 50% arm entered X search near 750 seconds and returned objective
−1,282,506.774314 at the 1,500-second cap. The 1,260-second control with
mandatory expansion returned −1,269,648.677508. A large gain from rate
fitting in the latter appeared after the 50% trial had already left the
boundary. These runs used different nodes. They motivate preserving the
boundary fitting phase while testing time reservations. The new wall split
and early NNI acceptance are experimental.

The registered six-hour comparison (134649359) pairs `7be4818f` and
`c218012` within each of four allocations. The prespecified panels are B DNA
DTL, A protein DTLX, C DNA DTL and C protein DTLX. Each process has a six-hour
application search ceiling and eight workers. The independent scoring
collector is 134649382.

## Verification and reuse

The combined macOS Release binary passed 101 CTests with the mathematical
reference tests enabled. Its 560 fresh JC searches reproduced the previous
standing tree hashes, RF and quartet metrics, objectives and eta.
The additional fixed-work OG0000042 trial used the 502-tip empirical family,
both alignments, four aioi models and a 120,000-evaluation ceiling.
The earlier composed trial build reproduced all eight trees, fitted models,
scores, ordered traces and stop reasons from the published 0.1.50-dev build.
This test runs below the size threshold of the modified adaptive and
parallel paths.

Source snapshots, signed fixture identities, commands, timings, progress
logs, worker counts and peak memory are stored in
`aioi-adaptive-10k-20261207.Wl8Wlo7D`. See `sequence-node.py` and
`sequence-score.cpp` for the fixed-work sequence probe, and
`measure.py` for the capped joint searches.
