# Candidate likelihood workers on 10,000-tip trees

The tested native version was aioi 0.1.52-dev. Two changes were
evaluated independently. Commit `c623cac2` keeps the extra branch
workers asleep for four-worker dispatches. Commit `f9505e9c` also uses
the existing site workers for certified large-tree NNI frontiers.
Workers keep the original within-site operation order. Likelihoods
are reduced in the original site order. Root scans keep their existing
evaluation path.

## SPR worker wake-ups

In fixed-work DTL searches with 550,000 evaluations, all 24 runs
completed with verified outputs at the evaluation limit. Each site
worker configuration was measured three times in a same-node
crossover per dataset and CPU. Scores, branch lengths, fitted state,
reconciliation verifier delta and search traces were identical within
each cell.

| Dataset and CPU | Median wall s, before → after | Paired wall changes | Median voluntary switches, before → after | Median peak RSS MiB, before → after |
| --- | ---: | ---: | ---: | ---: |
| B GTR+R4, EPYC 9654 | 108.68 → 104.48 | +4.6%, −3.3%, −6.1% | 643,065 → 479,999 | 1,368.74 → 1,369.24 |
| B GTR+R4, Xeon 6966P-C | 92.73 → 83.67 | +3.1%, +0.3%, −9.8% | 642,600 → 475,838 | 1,367.84 → 1,366.34 |
| C LG+R4, EPYC 9654 | 90.76 → 89.05 | −3.0%, −2.9%, +0.7% | 177,441 → 178,053 | 1,589.75 → 1,590.21 |
| C LG+R4, Xeon 6966P-C | 72.26 → 73.21 | +1.7%, −0.9%, +4.9% | 175,664 → 175,948 | 1,588.43 → 1,588.43 |

The DNA arm starts as many as eight workers during branch
optimization. The same pool later serves up to four workers during
SPR. Separating the wake-ups cut voluntary switches by 24.8–26.9%
in all six DNA pairs. Shared load varied across arms. The paired
whole-run elapsed effects were mixed.

Separate sequence-only replays first used branch optimization to start
all eight workers, then scored 8,192 ordered SPR placements. The
score streams agreed across all variants and repeats. On EPYC, median
SPR wall time went from 6.66 to 6.31 s at offset zero and 5.00 to
4.66 s at offset 100,000. On Xeon it went from 4.86 to 4.27 s and
5.29 to 4.26 s. These medians are from three repetitions per window.
The 8-worker arm had 42–44% fewer voluntary switches measured across
the full replay process. Peak RSS changed by less than 1 MiB in the
median comparisons.

The Kew 4471 real DNA alignment has 10,000 tips, 1,416 nucleotide
columns and 1,414 patterns. At 800,000 GTR+R4 sequence-only
evaluations with radius-four SPR, two crossover pairs gave identical
outputs and a median wall change from 191.14 to 182.87 s. Median peak
RSS changed from 2,493.94 to 2,492.41 MiB. Other CPU activity differed
by more than nine percentage points in both pairs. The direction of
the Kew timing agrees with the shorter replays.

At positive transfer and eta (T=.01, eta=.02), the short DTLX
comparison with branch optimization matched all scientific fields.
B DNA returned after 1,024 evaluations with RF 120 and C protein
returned after 1,023 with RF 114. These tests primarily cover
initialization and final verification.

## NNI candidate scoring

The NNI variant reuses the same ordered changed-row workspace as SPR.
The bound on parallel topology scoring is four workers. The dispatch
keeps its existing scratch, observation-bank, tree-size, site-count
and explicit-memory guards.

In three complete replays of 19,996 candidates per model, sequence
scores and candidate order were byte-identical with the serial
candidate path at four and eight requested threads. Median wall
with eight requested threads fell from 24.75 to 12.10 s on B DNA
Xeon and from 26.91 to 10.45 s on C protein EPYC.

The full fixed-work comparison immediately below uses the worker
wake-up change in both arms and holds all other CLI options constant.
Every available fixed-work NNI comparison matched the scores, tree,
search trace and independent verification.

| Dataset and CPU | Median wall s, before → after | Paired wall reduction range | Median peak RSS MiB, before → after |
| --- | ---: | ---: | ---: |
| B GTR+R4, EPYC 9654 | 106.65 → 91.65 | 7.3–20.4% | 1,369.03 → 1,370.10 |
| B GTR+R4, Xeon 6966P-C | 81.80 → 69.23 | 12.8–17.9% | 1,365.59 → 1,367.11 |
| C LG+R4, EPYC 9654 | 77.61 → 63.10 | 16.0–21.4% | 1,590.42 → 1,590.25 |
| C LG+R4, Xeon 6966P-C | 70.16 → 54.27 | 22.1–23.2% | 1,586.93 → 1,587.68 |

## Profiling and experimental variants

Separate instrumented 550,000-evaluation runs measured about 55 s
in native preparation on B DNA and 41 s on C protein. NNI candidate
preparation accounted for about 22 and 23 s respectively. Partial
likelihood calculations dominated the detailed samples. The
parallel dispatch samples on B DNA included 0.23 s of work on the
calling thread and 0.12 s waiting for the others. Across the native
samples, rebuilding repeat classes took 0.12 s on DNA and 0.14 s on
protein. Detailed scopes sampled one of every 64 calls within each
kind of native prepare. They are diagnostic measurements and exclude
the model-fit stages from the fixed-work runs.

A two-worker option for SPR frontiers shorter than 12 rows gave no
consistent improvement. LG+R4 category assignment with four or eight
workers matched all scores. Eight-worker median times across the
three windows were 3.81, 3.98 and 3.39 s compared with 3.55, 3.65
and 3.21 s using the existing site partition on the same machine.
Both variants remain experimental.

## Test coverage and reproduction

The combined macOS Release build passed all 111 reference-enabled
CTests. The updated large-tree test passed on macOS and on Shirokane
with active NNI workers. The wake-up build passed all 78 Linux
Release tests and its focused macOS ThreadSanitizer check. The
fresh five-method panel reproduced all 560 scientific results and
independently verified 13,440 output hashes.

The Shirokane tests use signed Simulation B (768 DNA columns and
patterns) and C (256 amino-acid columns and patterns) with 10,000
gene copies and 1,000 species. Use GCC 13.2 Release, the pinned
BEAGLE sources and the same eight physical cores within each
crossover. Fixed DTL uses fixed model and reconciliation rates, a
fixed root, unrestricted SPR, disabled batching and branch
optimization enabled. The supplementary positive-eta pairs and
empirical controls have separate registered commands. Ground-truth
RF applies to the signed simulations. Identical final trees also
imply identical RF on the fixed-work paired comparisons.

At 800,000 evaluations on LG+R4 Xeon, median time was 200.13 s
with four requested workers, 194.63 s with eight requested workers
before the wake-up change, and 192.10 s with eight requested
workers after it. Peak RSS was 1,588.44 MiB in all three arms.
The independent fixed-work outputs matched.

At this report's cutoff, the simulated GTR+R4 800,000-evaluation
crossover, the empirical protein control and the ML comparisons
were in progress. The combined 45-minute comparison
(GTR+R4 DTL and LG+R4 DTLX at four and eight requested threads) is
job 134885418. The same pair has a six-hour comparison at eight
requested threads in job 134885422. These are search ceilings.
The reported fixed-work results use evaluation limits and do not
measure convergence time.

[Run receipts, archive hashes, commands and exactness checks](native-candidate-workers-20261209.json.gz)
