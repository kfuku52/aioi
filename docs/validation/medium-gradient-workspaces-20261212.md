# Model gradients on 400–499-tip FreeRate trees

After [parallel branch verification](medium-branch-verification-20261212.md),
the model gradient still took about 4.4 s in an 11.3 s 493-tip GTR+R4
run. The previous four workers needed seven batches for a 28-point
gradient. Six workers take five batches. The 12 points for LG+R4 fit
in two equal batches. Both models keep the order of the finite
differences, scores and accepted parameters. Single evaluations such
as line searches still use the existing eight-way site partition.

The primary evaluator keeps all its partials. Each of five private
evaluators uses its own buffers and the same immutable tree schedule.
Once the parent has read both child partials, the evaluator can reuse
their slots. Scale indices and root reductions stay in their original
order. This requires synchronous execution.

The change uses the existing AppleClang 21 arm64 Release path with
compact tips, ordered transitions, standard floating-point settings
and a synchronous double CPU backend. It requires eight requested
threads, shared pruning enabled, a rooted GTR+R4 or LG+R4 fit, 400–499
tips, at least 256 patterns and two million tip × pattern × state
entries. Pattern blocking and explicit CPU or memory budgets exclude
this path.

## Choosing the batch size

We screened one run per setting on OG0000068 with 18,400 evaluations
allowed. At four, six and eight simultaneous trials with slot reuse,
GTR+R4 took 5.90, 5.35 and 5.15 s and peaked at 831, 985 and 1,126 MiB.
LG+R4 took 8.58, 7.79 and 7.73 s and peaked at 1,309, 1,579 and
1,851 MiB. Six trials saved 141–272 MiB over eight with similar
elapsed times in this screen. The main comparison below uses the
selected implementation and includes a third family held out of tuning.

## Paired DTLX runs

We compared `7cc994df` with the candidate on an Apple M2 Max using
the same BEAGLE 4.1.0 pre-release libraries. Both versions used eight
threads. Each condition ran twice per binary, sequentially with reversed
order in the second pair. The Triphyophyllum / Ancistrocladus inputs
were OG0000043 (493 tips, 1,569 nt or 523 aa), OG0000068 (400 tips,
1,389 nt or 463 aa) and OG0000067 (401 tips, 1,500 nt or 500 aa).
Each has 24 species. The same initial tree, mapping and species tree
were used in each pair. ML used a screened sequence seed, automatic
η, all roots, adaptive radius-four SPR staging and a stop gain of one.
SPR batching was enabled only on protein. NNI batching, root support
and traceback were off.

Values are parent → candidate. Times are means in seconds. Peak RSS
is the largest per-process reading from macOS `/usr/bin/time -l` per
binary. Gradient time is included in wall time. Dispatches count
batches. Other CPU estimates the average number of busy cores across
the host outside the timed process, using the change in system-wide
active CPU time less the process CPU time, divided by wall time.
Processes were unpinned. RF is unrooted distance from the initial tree.

| Tips | Model | Wall s | Saved | CPU s | Peak MiB | Gradient s | Dispatches | Other CPU | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 493 | GTR+R4 | 11.31 → 10.54 | 6.8% | 33.28 → 33.59 | 1,500 → 1,463 | 4.44 → 3.50 | 294 → 210 | 3.0 → 3.9 | 2 |
| 493 | LG+R4 | 30.74 → 28.41 | 7.6% | 87.49 → 87.35 | 3,249 → 2,328 | 8.18 → 5.70 | 114 → 76 | 3.7 → 3.3 | 8 |
| 400 | GTR+R4 | 10.12 → 9.53 | 5.8% | 33.30 → 33.28 | 1,285 → 1,234 | 4.60 → 3.80 | 441 → 315 | 3.9 → 4.3 | 4 |
| 400 | LG+R4 | 18.64 → 16.88 | 9.5% | 58.16 → 58.21 | 2,382 → 1,953 | 5.99 → 4.18 | 114 → 76 | 3.3 → 3.4 | 78 |
| 401 | GTR+R4 | 14.04 → 12.21 | 13.1% | 47.30 → 46.36 | 1,521 → 1,408 | 6.66 → 4.88 | 553 → 395 | 3.4 → 3.1 | 6 |
| 401 | LG+R4 | 26.09 → 23.72 | 9.1% | 76.23 → 76.12 | 2,442 → 2,015 | 7.57 → 5.35 | 129 → 86 | 4.3 → 4.2 | 84 |

The candidate finished sooner in both orders for all six conditions.
Mean gradient time fell by 17.5–30.4% and mean elapsed time by
5.8–13.1%. Mean CPU time changed by −2.0% to +0.9%. The largest
observed peak per condition fell by 2.5–28.4%, with substantial
run-to-run variation. In one 401-tip LG+R4 pair the candidate used
2,015 MiB against 1,964 MiB. Only two pairs were measured per condition,
and other CPU activity varied. These measurements do not establish
a guaranteed memory reduction.

All 24 runs stopped at the evaluation limit with 44,999 or 45,000
evaluations. Each condition had equal counts. The 950 s wall ceiling
never bound. These runs include topology moves and branch updates.
They cover the early search only. We have no ordinary-stop or
Shirokane measurement of this implementation.

Each pair had identical sequence, reconciliation and joint likelihoods,
fitted parameters, work counts for partials and matrices, ordered search
traces and branch-labelled tree files. Paired RF was zero in all 12
comparisons. The [measurements](medium-gradient-workspaces-20261212.json)
include version, binary and input fingerprints, scores, counts and
individual timings. We compared run records after replacing paths with
basenames and input digests and excluding elapsed time, peak RSS and
wall-budget accounting. The four overlapping conditions also matched
the [earlier branch experiment](medium-branch-verification-20261212.json)
on normalized run records, trees and traces.

The Mac Release build passed all 111 reference-enabled tests. The
400-tip regression checks a 71-evaluation limit, exact agreement with
serial fits for both alphabets and reuse of the primary tree evaluator.
The installed binary passed all 560 [standing comparisons](../five_method_comparison.md).
