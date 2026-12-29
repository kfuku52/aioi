# Rechecking single DNA SPR moves inside a zero-length component

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-08–12, RQ-14 and RQ-20

The [earlier timing breakdown](normal-search-timing-20261229.md)
identified OG0000035 as the largest source of extra sequence evaluations.
Among the 600 tips in this 1,752 nt Triphyophyllum alignment, many
connect through zero-length branches. A cut with a positive stem can
also move along a connected path of zero edges without changing the
stem length. This reorders products of partials. The sequence likelihood
is mathematically unchanged, though roundoff can reorder tied proposals.

## When the current value can be used

Apply this only to adaptive, unbatched full-pattern DNA FreeRate
four-category SPR with 400–999 tips, eight workers, at least a quarter
of edges exactly zero, ordinary floating-point rounding and preserved
subnormals. CPU limits, memory plans, MAD rooting and local MSC
disable this shortcut. The existing screen must prove membership of
the same zero-length component. A tiny positive length separates
components. Failure to allocate the optional index falls back to
the ordinary check.

The proposal and the rechecked reconciliation combined with either
sequence value must stay at most 5e-9 above the original objective.
The sequence difference must be below 5e-9. A possible improvement
near the 1e-8 acceptance threshold keeps its ordinary evaluation.
Reconciliation is rechecked as before. The tests cover positive stems,
a positive separating edge, nonzero η, failure to qualify under
GTR+G4, a sparse set of exact zeros and an independent candidate count.

## Matched searches

Shirokane used GCC 13.2 Release A `0dc45c6b` and B `6c496665`
(builds 137592332 and 137597167). These are the four real DNA inputs
from the [matched protocol](normal-search-timing-20261229.md#conditions)
with DTLX, all roots, automatic η, ML GTR+R4, eight pinned workers,
adaptive SPR and no batching. Both arms used a trillion evaluations
as the safety limit. The ordering is within task on shared hardware.
Sequence is inclusive time. Mutual RF compares fitted trees without
a claim about the unknown true tree.

### Two short starts

All 16/16 fits reached the seven-round limit per start (14 in
total) before 3,200 s. They are partial by design. Scores, trees
with lengths, η, event counts, evaluation counts and search traces
agreed within every pair. Mutual unrooted RF was zero. Summed wall
time fell 19.62% and CPU time fell 19.75%. Only OG35 used the shortcut.
It saved 422,689 ordinary calls per run (904,746 to 482,057), with
27.92% less wall time in aggregate. The other three are controls.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Sequence A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137597180.1 | 35-dna | 1106 | AB | 1124.71 / 768.20 | 2225.61 / 1518.82 | 0.492 / 0.489 | 881.47 / 532.68 | -20901.347950 |
| 137597180.2 | 35-dna | 1106 | BA | 1156.45 / 875.97 | 2369.93 / 1570.27 | 0.490 / 0.490 | 879.89 / 604.66 | -20901.347950 |
| 137597180.3 | 38-dna | 2239 | BA | 240.48 / 251.42 | 687.03 / 687.00 | 0.833 / 0.836 | 68.20 / 76.00 | -165698.659162 |
| 137597180.4 | 38-dna | 2239 | AB | 287.17 / 263.01 | 701.07 / 694.36 | 0.832 / 0.832 | 95.57 / 81.21 | -165698.659162 |
| 137597180.5 | 42-dna | 1500 | AB | 195.33 / 169.57 | 550.57 / 534.64 | 0.589 / 0.564 | 47.31 / 35.00 | -157476.791711 |
| 137597180.6 | 42-dna | 1500 | BA | 166.87 / 176.37 | 526.23 / 522.56 | 0.588 / 0.592 | 35.92 / 34.08 | -157476.791711 |
| 137597180.7 | 65-dna | 1281 | BA | 199.12 / 188.51 | 468.74 / 463.67 | 0.730 / 0.730 | 55.62 / 51.97 | -84193.701381 |
| 137597180.8 | 65-dna | 1281 | AB | 114.71 / 107.91 | 274.91 / 271.75 | 0.728 / 0.727 | 32.81 / 29.34 | -84193.701381 |

A separate shared Apple M2 Max ABBA check on OG35 saved 422,690
ordinary calls per run (905,206 to 482,516). The four partial fits
gave the same tree and objective after 3,456,302 evaluations. Wall
time totaled 2,204.68 / 1,341.28 s and CPU 1,786.63 / 1,316.90 s.

### Normal stop

At 06:37 JST three of four pairs had finished. Task 137597185.2
(OG38) was running in its first arm. The second arm had yet to start.
None failed or timed out. Limits were 100,000 rounds and 30,000 s
per fit. Across the six finished fits each pair matched exactly in
tree and lengths, joint and component scores, η, events, rounds and
stop reason. Mutual RF was zero.

| Task | OG | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Sequence A / B (s) | Joint log L |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 137597185.1 | 35-dna | AB | 7724.65 / 3647.43 | 18871.52 / 9086.98 | 0.652 / 0.583 | 4640.50 / 1204.35 | -20449.212904 |
| 137597185.3 | 42-dna | AB | 3846.91 / 3940.95 | 11269.07 / 11424.17 | 1.051 / 1.048 | 1101.25 / 1125.93 | -154285.662227 |
| 137597185.4 | 65-dna | BA | 1061.96 / 1052.70 | 2501.23 / 2496.14 | 0.765 / 0.756 | 344.74 / 340.19 | -83026.126598 |

OG35 used 11,745,918 neutral evaluations. Ordinary sequence calls
fell from 17,955,927 to 6,210,009. Its wall time fell 52.78% and
CPU time 51.85%. The two runs stopped after 271 rounds. Of the
718 trace records, 107 differed only in the evaluation index. The
final counts were 118,963,910 and 118,963,844. The change can affect
the result under a tight evaluation limit. Neither OG42 nor OG65
used neutral reuse and both retained identical traces.

Mac Release passed 121/121 CTests, Shirokane 92/92, and the Mac
AddressSanitizer and UndefinedBehaviorSanitizer build passed
`sequence_candidate_correctness`. The [five-method comparison](../five_method_comparison.md)
completed 560/560 fresh fits matching its reference results.
