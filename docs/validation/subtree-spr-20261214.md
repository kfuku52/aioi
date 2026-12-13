# SPR likelihood checks with cached subtree scales

## Where time went

Instrumented build 135579928 counted streamed SPR placements during
four DTLX searches, each limited to 120,000 evaluations and 1,200 s.
The probe timed the ordinary sequence likelihood recheck of a contender,
excluding the subsequent reconciliation. Nonfinite batch proposals
already take the direct path. None of these cases repeated a direct
sequence calculation during a recheck. Each probe reproduced the fitted
diagnostics, labelled tree and ordered trace of the corresponding
135531238 control. Probe times describe workload within a run.

| Job | Tips | Model | Placements | Rechecks | Nonfinite proposals | Recheck s | Wall s | Share |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135579929.3 | 524 | GTR+R4 | 19,961 | 849 | 0 | 1.20 | 35.72 | 3.4% |
| 135579929.4 | 524 | LG+R4 | 45,718 | 679 | 0 | 2.88 | 88.74 | 3.2% |
| 135579929.5 | 600 | GTR+R4 | 17,737 | 10,539 | 764 | 16.59 | 45.22 | 36.7% |
| 135579929.6 | 600 | LG+R4 | 35,678 | 21,076 | 2,053 | 153.29 | 230.13 | 66.6% |

## Pilot

Starting at `f449cb68`, build 135579420 compared ordinary pruning,
eight site ranges, eight ranges with partitioned scale summation and
four workers with partitioned scale summation. The 600-tip OG0000035
cases used 120,000 evaluations, 1,200 s per arm, each order once.
The simpler eight-worker variant reduced mean elapsed seconds from
44.47 to 30.52 on DNA and from 295.03 to 213.40 on protein. CPU time
increased and competing activity fell. The four-worker protein trial
was slower under heavy load. The subsequent DNA pairs compared only
the simpler variant at 562,001 evaluations and an 850 s safety limit.
Wall time changed by −0.3%, −10.1% and −31.2% at 502, 524 and 600
tips respectively. These are partial searches. All 28 records
matched their respective controls on scientific outputs and history.

## Implementation

Build 135623162 compares `7a34f08e` with the added SPR path. Eight
site workers update independent partials. The serial reduction order
for local scale factors and the root, the set of candidates and all
stopping rules stay unchanged. This requires the ordered Linux x86-64
GCC 13 Release path, a synchronous scalar DNA or AVX20 protein backend,
500–999 tips, four FreeRate classes, full pattern storage, at least
256 patterns and at least five partial updates. Explicit CPU and
memory budgets retain their previous behavior. A 500-tip regression
compares score bits to the serial cache across skipped SPR placements
while switching between eight and four workers.

The [records](subtree-spr-20261214.json) include per-run measurements,
arguments and input, build, archive, tree and trace digests. All trials
used Aioi 0.1.57-dev on empirical Triphyophyllum OGs with eight pinned physical cores,
seed 0, ML DTLX, automatic η, screened initialization, all roots and
adaptive radius-four SPR staging. Only protein used SPR batching.
The source archive was `1f14109e` with the listed prerequisite patches.
Within each product trial, scores, fitted state, labelled Newick and
ordered traces were identical. Independent unrooted RF was zero.
Distance to the starting tree measures movement on empirical data.

Each arrow compares control to candidate. Wall, inclusive branch
time, process CPU seconds and competing core estimates are means.
Peak MiB is maximum process RSS over the respective runs. Each short
implementation comparison used control, candidate, candidate, control in one allocation.
Competing load can affect both orders. All trials used a 100,000-round
safety limit. No timeouts or failures were observed at this check.

### Partial searches

On OG0000035 both orders favored the candidate. Mean sequence
evaluation time fell from 30.70 to 22.48 s on DNA and from 189.72
to 93.07 s on protein. CPU time rose by 23.4% and 42.5% respectively.
Both candidates had lighter competing load on average, particularly
for protein. The second DNA pair was faster even with slightly heavier
competing load. At 502 and 524 tips some differences were small and
individual timings overlapped. The measurements do not establish a
uniform improvement or predict the time to normal termination.

6/6 pairs reached 120,000 evaluations below 1,200 s per run.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135623164.1 | 502 | GTR+R4 | 27.69 → 27.45 | 0.8% | 10.49 → 10.64 | 48.8 → 50.0 | 396.6 → 396.7 | 2.5 → 2.7 | 20 |
| 135623164.2 | 502 | LG+R4 | 48.87 → 48.25 | 1.3% | 14.81 → 15.56 | 95.9 → 102.3 | 628.0 → 631.0 | 1.8 → 1.7 | 192 |
| 135623164.3 | 524 | GTR+R4 | 35.96 → 35.65 | 0.9% | 16.64 → 17.15 | 62.3 → 63.6 | 581.5 → 581.7 | 2.0 → 2.1 | 14 |
| 135623164.4 | 524 | LG+R4 | 75.78 → 72.18 | 4.8% | 24.04 → 24.21 | 140.2 → 139.4 | 900.2 → 899.5 | 2.7 → 2.5 | 166 |
| 135623164.5 | 600 | GTR+R4 | 43.48 → 34.37 | 21.0% | 9.12 → 9.09 | 54.9 → 67.7 | 387.8 → 387.0 | 3.3 → 2.9 | 10 |
| 135623164.6 | 600 | LG+R4 | 226.57 → 128.05 | 43.5% | 17.94 → 17.99 | 262.7 → 374.4 | 800.5 → 802.2 | 3.3 → 1.9 | 146 |

In the longer screen, 3/6 pairs reached 562,001 DNA or 479,001
protein evaluations below 2,400 s per run. Three pairs are pending.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135623167.1 | 502 | GTR+R4 | 69.73 → 64.89 | 6.9% | 29.62 → 29.51 | 111.2 → 113.3 | 421.7 → 423.6 | 3.9 → 3.5 | 52 |
| 135623167.2 | 502 | LG+R4 | 137.15 → 124.69 | 9.1% | 44.97 → 44.33 | 262.3 → 271.0 | 666.7 → 666.4 | 2.9 → 2.4 | 410 |
| 135623167.3 | 524 | GTR+R4 | 104.28 → 99.44 | 4.6% | 49.14 → 49.17 | 166.2 → 169.2 | 614.9 → 615.6 | 4.0 → 3.6 | 66 |

### Ordinary stops

As of 02:59 JST on December 14, none of the six pairs had finished
both arms. The ceilings are 21,600 s per arm at 502 and 524 tips
and 50,400 s at 600 tips, with 10¹² evaluations per run.
Outstanding trials are excluded from ratios.
