# Positive transfer and X1 on Shirokane Linux

24 December 2026 JST · aioi 0.1.61-dev · `afacfb18` · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Keep the clade bound experimental.** The existing `post` control was
faster in all 27 measured pairs. Across nine cases, median paired
`trial` time was 1.012–1.353× `post` time. The trial avoided 259,793
of 302,020 fast reconciliation requests in those windows, but building
and querying the bound cost more than the savings in the scorer.

## Design and evidence

Build job 137074977 used the [standalone driver](../../benchmarks/streamed_spr/clade_positive.cpp)
in place of `probe.cpp`, with no production patch. Array 137074978 ran
one case per task on eight scheduler-bound physical cores on shared
Intel Xeon 6966P-C hosts in `mjobs.q`. The jobs used a per-study
working directory (`qsub -wd`) and node-local XFS scratch.
GCC 13.2, CMake Release and pinned CPU BEAGLE
`615c8531` followed the [earlier Linux study](clade-linux-next-20261224.md).

The [isolated study](clade-positive-20261224.md#full-site-cases) gives
all 14 IDs, offsets, lengths and rates. The full-site GTR+R4 and LG+R4
fixtures cover OG0000042 (502 tips, 1,503 DNA or 501 protein sites)
and X1 (10,000 tips, 1,536 DNA or 768 protein sites). Roots, inherited
branches and parameters stayed fixed. Timed cases used D = 0.1,
L = 0.2 and T = 0.1. OX and BX used η = 0.35, PX and AX used
η = 0.45 and the other timed cases used η = 0. Control c3 changes
both T and L to 0.3 and 0.5 respectively.

The [sanitized receipt](clade-positive-linux-20261224.json) has SHA-256
`cd8615bbab65f1c4951c7a23e4f7a066a1d9dac8908ab12fbb726f7b99b62e75`.
It records each verification command in the form
`runtime/probe DIR TYPE OFFSET COUNT verify 8 T ETA`. Tasks 1–9 ran
`verify` once, excluded one post/trial warm-up pair, then measured
trial/post, post/trial and trial/post serially by replacing the mode.
Tasks 10–14 (c1–c5) ran verification only. All 14 tasks were archived
and all 86 commands completed. The parent run checked the Linux
`--self-test`, archive and member hashes, plan identity, CPU model,
core binding, exits, scientific fields, per-arm drop counts and digests.
This report recomputes counts and timings from the receipt.

## Paired scoring

`post` computes fast reconciliation scores (R) before the native sequence
filter (S). `trial` supplies clade R ceilings to that filter and requests
R only for survivors. Scoring wall time (`total`) includes cursor setup,
seek, initial scoring, workspaces, filtering and ranked readout through
the digests. It excludes parsing, teardown and printing. The table gives
arm medians and maximum measured process RSS. Each ratio divides trial
by post within the same pair using unrounded seconds.

| ID | Placements | Total s post / trial | Ratios in pair order | Median ratio | Peak GiB post / trial |
|---|---:|---:|---:|---:|---:|
| OD | 24,577 | 0.41099 / 0.47134 | 1.24280 / 1.13730 / 1.19970 | 1.19970 | 0.6757 / 0.6761 |
| OX | 24,577 | 0.47926 / 0.64334 | 1.36238 / 1.35260 / 1.33922 | 1.35260 | 0.6740 / 0.6741 |
| PA | 24,577 | 1.00937 / 1.15491 | 1.13016 / 1.15642 / 1.16061 | 1.15642 | 1.0616 / 1.0628 |
| PX | 24,577 | 0.94187 / 1.06641 | 1.04612 / 1.13085 / 1.30351 | 1.13085 | 1.0649 / 1.0641 |
| BD | 40,064 | 7.42485 / 8.52388 | 1.13635 / 1.12705 / 1.16447 | 1.13635 | 3.1595 / 3.2861 |
| BW | 160,064 | 8.05210 / 10.11002 | 1.22593 / 1.30660 / 1.20891 | 1.22593 | 3.3785 / 3.4983 |
| BX | 2,048 | 13.67590 / 16.51234 | 1.20093 / 1.21191 / 1.19937 | 1.20093 | 4.3459 / 4.4895 |
| AA | 1,024 | 17.81577 / 17.83713 | 1.00013 / 1.01423 / 1.01212 | 1.01212 | 6.4070 / 6.5350 |
| AX | 512 | 33.73988 / 35.01412 | 1.08665 / 1.02731 / 1.16428 | 1.08665 | 7.6155 / 7.7663 |

AA was close to a tie on this shared host. The first pair differed
by 0.013% and the ratio of arm medians was 1.0012, while the median
paired ratio was 1.0121. OX had the largest relative penalty.

## Where the time went

Phase medians are in seconds. Setup here covers only the trial bound
and partition. Query includes grouping. S includes floor construction.
Other setup and readout remain in `total`. Separate medians need not add.

| ID | Drops post / trial | Trial R requests | Bound setup | Query | R post / trial | S post / trial |
|---|---:|---:|---:|---:|---:|---:|
| OD | 21,059 / 12,232 | 12,345 | 0.00087 | 0.01855 | 0.00951 / 0.00897 | 0.24977 / 0.29062 |
| OX | 23,647 / 18,633 | 5,944 | 0.00331 | 0.12377 | 0.06217 / 0.06127 | 0.25215 / 0.29672 |
| PA | 21,072 / 12,242 | 12,335 | 0.00089 | 0.01787 | 0.00980 / 0.00908 | 0.70267 / 0.82816 |
| PX | 23,825 / 19,495 | 5,082 | 0.00331 | 0.12059 | 0.06264 / 0.06186 | 0.57913 / 0.58696 |
| BD | 39,984 / 38,928 | 1,136 | 0.37294 | 0.73133 | 0.26165 / 0.04684 | 4.09562 / 4.17855 |
| BW | 159,902 / 155,685 | 4,379 | 0.36333 | 2.98585 | 1.39858 / 0.04911 | 4.14129 / 4.16189 |
| BX | 1,984 / 1,927 | 121 | 2.38250 | 0.38828 | 3.49301 / 3.48629 | 4.89950 / 4.96115 |
| AA | 359 / 221 | 803 | 0.36166 | 0.03901 | 0.06437 / 0.05269 | 13.30192 / 12.97476 |
| AX | 448 / 430 | 82 | 2.40167 | 0.14041 | 3.51267 / 3.68963 | 19.66612 / 19.76746 |

Post dropped 292,280 positions across the timed cases using tighter
floors. On BW the trial cut median R time by 1.349 s, yet bound setup
and queries took 3.349 s combined. Median process CPU rose from 19.66
to 29.45 s. BX and AX still required a whole graft cut each despite
only 121 and 82 requests. AX spent 0.177 s more in R.

## Agreement and limits

Across overlapping windows, verification found **zero violations**
in 303,429 placements, including 291,212 comparisons against 9,466
group ceilings and 260,088 trial drops. Only c5 added drops (295)
among the controls. The unfiltered and trial scans agreed bitwise on
retained midpoints and preserved ordered ranks, winners and traces.
Timed outputs matched verification. Only trial drops received the
full per-placement audit.

Ordinary R checks and 162 cold tree checks gave maximum absolute
differences of 3.64 × 10⁻¹¹ for R, 8.38 × 10⁻⁹ for S and joint scores,
and zero for the correction. The S difference compares cold pruning
with raw midpoints. Joint differences also include ordinary rechecks.
Linux and macOS agreed on winners and drop counts, although score
digest prefixes differed in all 14 cases and best scores differed
by up to 1.86 × 10⁻⁹. The isolated study
reported seven adjacent rank ties (two each in BD and BW, one each in
BX, c1 and c2). Linux checked stable ordering but the receipt omits
tie counts.

Three pairs on shared hosts and immutable windows covering at most
0.041% of a 10,000-tip stream leave live search performance and ML
convergence unresolved. Test cheaper bound reuse and sparse graft
scoring before considering integration.
