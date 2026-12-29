# Eight-worker verification with cached DNA subtree scales

29–30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · RQ-08–12,
RQ-14 and RQ-20

## Dispatch and checks

The original branch check changes only the partials on the ancestor
path. For sufficiently large cached DNA paths, the existing team of
eight workers can now process that path on disjoint pattern ranges.
Local scaling and the final root reduction keep their original order.
The existing backend gate for cached SPR verification still applies.
The expanded path needs synchronous CPU-4State-Double, the audited
x86 Release configuration, GTR-like FreeRate DNA with four categories,
eight requested fit workers, at least two million tip × pattern × state
entries, at least five dirty operations, and at least ten thousand
operation × pattern pairs in this check. Only the 500–999 tip range
has the relevant subtree cache. Explicit memory plans, CPU limits and
private rescue teams do not use the new check.

The 500-tip test covers uneven partition sizes, compressed repeated
columns, zero rate, an independent pruning reference, the work threshold,
restarted workers, CPU and memory limits and full branch sweeps. The
Release builds passed 121/121 Mac CTests and 92/92 on Shirokane. The
Ubuntu arm64 GCC 13.3 ASan/UBSan test passed the serial fallback.
The [five-method suite](../five_method_comparison.md) completed all
560 fresh fits with identical scientific results.

## Paired runs

A is `79a6694d` (build 137590552). B is `a27449ba` (137590914).
The runtime source differs only in the branch dispatch. The protocol
is the [Triphyophyllum OG panel](normal-search-timing-20261229.md)
with GTR+R4, ML DTLX, automatic η, all roots, adaptive radius-four
SPR, a gain threshold of one, eight workers, seed zero, screened
sequence seeding and no SPR or NNI batching. Use
`--traceback-mode viterbi_derivation --root-support off
--max-evaluations 1000000000000 --freerate-scale-step off`. The
input inventory digest is
`b9403439b6845a2318c6a4f3b56ac9a1df188aeda5277b0d7a85286858f1fb94`.
The three eligible alignments are OG35 (600 tips), OG38 (524) and
OG42 (502). At 407 tips OG65 is an unchanged-path control. All
are empirical. RF here compares A and B because the true tree is
unknown. GCC 13.2 Release builds ran in sequence on the same eight
pinned cores per pair, with GNU time and local scratch. Other jobs
can use the same host.

### Eighteen-round limits

Set `--max-rounds 18` with 3,800 s allowed per arm. Branch check
is the inclusive `branch_coordinate_verify` timer. The common joint log
likelihood is shown once per pair.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Branch check A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137591066.1 | 35-dna | 1106 | AB | 921.04 / 953.51 | 2295.73 / 2291.57 | 0.488 / 0.483 | 20.03 / 6.91 | -20833.034348 |
| 137591066.2 | 35-dna | 1106 | BA | 1028.20 / 1136.99 | 2543.13 / 2599.05 | 0.487 / 0.486 | 21.56 / 8.79 | -20833.034348 |
| 137591066.3 | 38-dna | 2239 | BA | 538.30 / 531.42 | 1363.90 / 1373.76 | 0.842 / 0.840 | 84.91 / 35.57 | -165419.130592 |
| 137591066.4 | 38-dna | 2239 | AB | 523.52 / 468.40 | 1350.86 / 1344.08 | 0.836 / 0.835 | 83.76 / 32.69 | -165419.130592 |
| 137591066.5 | 42-dna | 1500 | AB | 363.67 / 335.90 | 1167.02 / 1156.75 | 0.563 / 0.591 | 39.99 / 16.58 | -156600.381283 |
| 137591066.6 | 42-dna | 1500 | BA | 393.19 / 392.99 | 1179.98 / 1188.37 | 0.587 / 0.565 | 40.91 / 19.82 | -156600.381283 |
| 137591066.7 | 65-dna | 1281 | BA | 216.29 / 227.36 | 513.24 / 526.99 | 0.719 / 0.720 | 19.81 / 21.83 | -84029.453433 |
| 137591066.8 | 65-dna | 1281 | AB | 185.10 / 188.05 | 462.24 / 465.72 | 0.719 / 0.721 | 13.52 / 14.09 | -84029.453433 |

All 16 runs stopped at the round ceiling. No missing, failed or
timed-out runs. Within each pair, the tree including lengths, scores,
model, substitution matrix, reconciliation digest, search record and
search trace matched, with mutual unrooted RF zero.

On the six eligible pairs, the check took 291.16 / 120.36 s (−58.66%)
and full branch optimization took 660.64 / 484.42 s (−26.67%).
Both timers fell in every pair. Total wall was mixed, 3,767.92 /
3,819.21 s (+1.36%). Both orders were faster on OG38 and OG42
while both were slower on OG35. The control took 401.39 / 415.41 s.

### Normal stopping

The same inputs used 100,000 rounds and 30,000 s safety limits per
arm. Both panels ran on Xeon 6966P-C. All eight normal fits completed
with no timeouts or failures and the same checks as the shorter runs.
The two trees in each pair agreed exactly, giving mutual RF zero.
OG42 stopped on small continuous gains. The other three stopped after
two small unrestricted SPR rounds. Both arms used 271, 1,207, 581
and 370 rounds in table order.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Branch check A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137591376.1 | 35-dna | 1106 | AB | 9122.37 / 9189.44 | 21072.56 / 20691.79 | 0.581 / 0.591 | 60.14 / 34.44 | -20449.212904 |
| 137591376.2 | 38-dna | 2239 | BA | 11667.58 / 9749.16 | 29013.07 / 29138.18 | 0.870 / 0.870 | 2378.95 / 846.66 | -159754.560898 |
| 137591376.3 | 42-dna | 1500 | AB | 3805.51 / 3430.28 | 11324.32 / 11261.69 | 1.049 / 1.050 | 586.42 / 224.33 | -154285.662227 |
| 137591376.4 | 65-dna | 1281 | BA | 1081.69 / 1088.19 | 2482.75 / 2493.61 | 0.757 / 0.764 | 122.41 / 124.19 | -83026.126598 |

The three eligible pairs spent 3,025.51 / 1,105.42 s checking branches
(−63.46%) and 6,529.49 / 4,562.80 s optimizing branches (−30.12%).
Both timers fell on all three OGs. Total elapsed time fell from
24,595.46 to 22,368.88 s (−9.05%) and CPU from 61,409.95 to
61,091.66 s (−0.52%). OG38 and OG42 finished faster. OG35 spent
little time verifying branches and took 0.74% longer overall. The
control took 0.60% longer. Including it gives −8.65% elapsed and
−0.48% CPU. The largest wall gain was on OG38, where other work
on the allocated cores averaged 2.73 / 1.91 CPU seconds per wall
second. The change in load makes the overall effect uncertain.
The repeated improvement in the branch check itself supports the
restricted dispatch.
