# Joint screening of inherited SPR placements

December 23, 2026 JST · supplied main snapshot `0dacff59`, 0.1.61-dev · AIOI_SPEC v0.3.0 §§8.3, 12, 13 · M4/M6 experiment · RQ-08–10, RQ-12, RQ-17

**All four arms matched the unfiltered oracle on both complete 502-tip neighborhoods.**
On separate 84,113-position prefixes, exact reconciliation plus the native
sequence filter lowered median paired wall time by 39.5% for DNA and 64.2%
for AA on that family. The joint clade pass lowered it by 15.0% on the
10,000-tip X1 DNA prefix. These are controlled placement scans. The
different results across sources warrant keeping both alternatives
experimental.

[Driver](../../benchmarks/streamed_spr/clade_joint.cpp) and
[partition and ranking helpers](../../benchmarks/streamed_spr/clade_joint.hpp).
The source copy has no Git metadata. The version comes from CMake.
Only the disposable build adds a target. Production code, public interfaces,
defaults and the two supplied headers are unchanged.

## What is ranked

One immutable rooted source, unrestricted `SprCandidates`, zero-based global
ordinals, inherited lengths, all sites, no preceding NNI candidates. Each
run loads only `start.nwk`, `species.nwk`, `mapping.tsv` and `alignment.fa`.
Detection is one, origin uniform with ascertainment, transfer and η zero,
prior zero. There is no MAD, MSC, fitting, rerooting or commit. DNA uses
default GTR+R4 with D = 1.84687 and L = 1.1681. Protein uses default LG+R4
with D = 2.20077 and L = 1.564. Positive loss precludes the disjoint-species
shortcut. The objective is the sum of the sequence and summed reconciliation
log likelihoods.

The first min(4,096, count) legal positions receive both exact scores.
After that, each panel of up to 160,000 positions uses only the three
completed rank prefixes at its entrance. A nonzero offset starts a **new
diagnostic window** with its own exact warmup and 8/4/4 ranking over that
window alone. It imports no scores from earlier positions. Every window
uses the original source incumbent I and protects the full neighborhood's
four indices ⌊kN/4⌋ for k = 0, 1, 2, 3 when present. Every excluded
position still advances both search cursors and counts toward the limit.

* `base` evaluates every position with `UndatedDtl::evaluate(view,0)`
  and unfiltered `SprSequenceLikelihood::score_selected`.
* `group` applies the [reconciliation](clade_rec-20261223.md) and
  [sequence](clade_seq-20261223.md) ceilings to the same pair of source
  node IDs. Each unit covers the target stem and **all** descendant edges.
  A reverse scan takes the largest complete disjoint postorder intervals
  with 3–64 nodes (at most 63 in a binary tree), checking every endpoint.
  A window or panel boundary, hole or oversized clade leaves room for
  smaller complete clades. The cut and its parent are non-root. The target
  and cut subtrees are disjoint. The suppressed sibling, its children and
  the cut parent's sibling are ineligible. Each included subtree and stem
  therefore survive pruning unchanged. Other positions remain available
  for exact scoring. No bound is shared across generations.
* `filter` keeps exact R everywhere and calls the native individual
  `filter` on the current panel. This exercises its positive-loss domain
  directly, independently of production dispatch.
* `hybrid` first applies `group`, then evaluates R and calls `filter`
  only on survivors. A clade abstention by itself never authorizes a drop.

### Gates and ordered readout

With full finite prefixes J, S and R, let K = min(I, J). A clade without
an exploratory item can be omitted only when both absolute bounds are
finite and all three strict tests from the
[screening contract](spr_group_bound-20261223.md) hold.

```text
U_R < R - 1e-6
U_S < S - 1e-5
U_R + U_S < K - 1e-5
```

Timed clade arms test R first and defer sequence-bound construction and
queries until an unprotected group passes R. Both engines can abstain.
A surviving move with finite exact r below R − 10⁻⁶ gets a sequence
floor min(S, K − r) − 10⁻⁵, except for exploration. All other floors are
−∞. These rules protect component-only nominees, near ties, incumbent
contenders and improvements. No threshold uses observed slack or later scores.

Readout follows [production ranking](../../src/search/nni.cpp) and the
[production comparators](../../include/aioi/detail/candidate_selection.hpp).
A midpoint objective at least I − 10⁻⁶ triggers ordinary ordered sequence
and reconciliation rechecks, including the production neutral zero-edge
rule. Invalid exact scores abort. Every improvement over I by more than
10⁻⁸ is recorded. The running winner changes only for a gain above 10⁻⁸
over the current best. It can remain the incumbent. Candidate ordinals
break stable ties. The driver tracks the 10⁻⁶ insertion band for all
inputs. For the small-workspace branch it also rechecks final near ties
and exploration before rebuilding the shortlist. The 502-tip and
10,000-tip sources use the regular branch. The final list is the ordered,
deduplicated union of the 8 joint, 4 sequence, 4 reconciliation and
in-window exploratory entries.

### Independent checks

`verify` first walks a fresh ordinary `next()` cursor, scoring **every**
position via unfiltered `SprSequenceLikelihood::score` and owner-side
`UndatedDtl`. It independently partial-sorts all positions for each
criterion. It then runs all four live arms with fresh inputs, model
instances, cursors and empty ranks. It checks both components of every
complete group, even during warmup, at protected positions, on an R gate
failure and for survivors. Every finite upper must cover the unfiltered
score, including any ordinary contender recheck, with **zero tolerance**.
A run without any jointly finite group fails verification.

Each live position must match its reference endpoints. Every retained
score, correction and ordered recheck must match bit for bit. A proposed
drop must miss all three frozen cutoffs and have no reference exploration,
near-tie, recheck, improvement or winner flag. Individual drops must also
fall below their actual floor. Exact R is compared even on individual
drops. Direct shortlist and winner comparisons supplement two digests.
`digest` includes each ordered prefix, exploration and the final union.
`trace` includes the source, flagged entries in encounter order with raw
and rechecked scores, and any small-workspace tie replay. Records contain
ordinal, both endpoints, flags, S, R, ascertainment correction and joint.
Integers and binary64 bits use little-endian 64-bit words. Each full
64 KiB buffer is replaced with its SHA-256 hex string before appending
more words. The final digest hashes the remaining buffer.

## Measurement design

Use the named arm in its own process for timing. It has **no oracle**
and keeps one panel of rows, worker-local DTL caches and compact ranks.
Only the small-workspace branch keeps the insertion-band list. The
diagnostic `verify` process holds a single array of reference rows
(64 bytes per position on this build). It releases the large workspaces
between arms. Its times include checking, and its RSS is cumulative.

All timed cases request eight workers. Base and group overlap four private
`positive_nni_worker` DTL clones with up to four native sequence lanes,
including the caller. Each clone has a contiguous cursor range and a
share of the default inside-cache byte budget. It skips excluded runs
without materializing them. Filter and hybrid need r first, so they use
two successive phases, up to eight R workers then up to eight native
sequence workers. These arms can devote more workers to sequence at once.
The table compares complete schedules. It cannot isolate a speed change
due purely to the inequalities.

This is a controlled replay of the placement loop. The
[production boundary](../../src/search/spr_boundary.hpp) uses dense
lookahead, can return idle R lanes to sequence at block barriers and
requires a sufficiently large tree and remaining budget. The probe
uses fixed partitions with selected endpoints and joins before ordered
readout. It exercises the same private DTL mechanism on smaller sources
and tails too. No dynamic reclamation occurs. The full production boundary
is eligible on the long X1 window, ineligible on the 502-tip case.
Actual sequence concurrency is limited by the number of cuts. The first
4,096 positions on X1 can touch only one cut.

Wall `total` and process `cpu_s` start before loading inputs and end after
the search workspaces are destroyed. They include model construction,
compression, the incumbent, initial seek, both bound setups where used,
queries, scoring, readout and digests. They exclude printing and destruction
of the parsed input. `search_s` starts after the initial seek and includes
lazy bound setup. `rec_s` measures time to the last scoring lane, `seq_s`
includes selection and floors, `recheck_s` is part of `readout_s`. Phase
times need not add to total. `peak_mib` is process high-water RSS from
`getrusage`, in MiB. `peak_active` samples concurrent scoring scopes,
excluding setup and ordinary rechecks.

Counts use positions unless indicated. `matched` counts rows checked
against the oracle, zero outside live audits. `exact` counts completed
midpoints, `rec_exact` counts R evaluations before rechecks,
`skipped = group_drop + seq_drop`. A filtered move may already have
consumed some site blocks. `finite_floors` counts individual opportunities
and `r_protected` counts R contenders on that route after warmup.
`groups`, `protected_groups`, `groups_skipped`, `r_pass`, `s_pass` and
`j_pass` count clades. `grouped` counts their positions. `finite` counts
positions where **both queried** bounds were finite. In timed arms
unused bounds are never charged, so coverage can differ from the audit.
The final audit line counts each oracle position and each jointly finite
position only once across arms.

## Audit results

**Zero false drops and zero upper-bound violations.** On the two complete
OG0000042 scans this covers 1,955,544 exact reference positions and
1,818,406 jointly finite comparisons. Each scan has 1,000 cuts, eight
panels including the warmup, and an 8/4/4 ranking with all four
exploratory ordinals. Both protected 264 individual R contenders after
warmup and offered 973,409 finite floors in `filter`. Three complete
clades per alphabet contained exploratory positions. The remaining
exploration index was outside the groups. The smallest DNA sequence slack
was about 0.00002158, with no tolerance deducted. Every real-case arm
matched the oracle's shortlist, improving moves, rechecks, running
winner changes and final winner. The generated DNA case also exercised
396 small-workspace rank rechecks.

* Generated controls have 64 tips in eight species, 201 sites, ambiguous
  observations and two exchanged sequences. They need no external files.
  The self-test includes strict cutoff equalities, open floors and
  nonfinite values. Its final line was
  `AUDIT compared=29240 finite=28050 violations=0`.
* OG denotes floored OG0000042, 502 tips in 24 species. DNA has 1,503 sites
  and 1,500 patterns. AA has 501 sites and patterns. The offset windows
  include global ordinal 244,443 **after** their own warmups. DNA matched
  at one, three and eight workers. The one-worker run is a correctness
  check only.
* X1 B DNA has 10,000 tips in 1,000 species, 1,536 sites and patterns,
  and 399,513,396 unrestricted placements. No site or tip subset was used.
* Resume DNA uses a separate 10,000-tip source at the same fixed default
  substitution and D/L values, with 399,526,802 placements. This window
  illustrates why a joint-only test is insufficient. One clade met the
  joint cutoff, none met the S cutoff, and none were skipped as groups.
  The supplied resumed DNA `start.nwk` had no zero lengths in 19,998
  non-root branches. The neutral zero-edge shortcut was never taken.

The OG prefixes and offset windows are subsets of the full OG scans.
The maximum observed group width was 63. All audit groups returned two
finite bounds. Hybrid extra S drops count only exclusions after the group
pass. In each case the total hybrid skips equalled the filter skips.

| Input | Offset | Tested | Cuts | Groups | Finite | Group drops | Filter drops | Hybrid extra S drops | Exact S in hybrid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Generated DNA | 0 | 14,620 | 124 | 563 | 14,025 | 134 | 10,177 | 10,043 | 4,443 |
| Generated AA | 0 | 14,620 | 124 | 563 | 14,025 | 72 | 10,167 | 10,095 | 4,453 |
| OG DNA full | 0 | 977,772 | 1,000 | 41,823 | 909,203 | 116,556 | 967,925 | 851,369 | 9,847 |
| OG AA full | 0 | 977,772 | 1,000 | 41,823 | 909,203 | 217,836 | 970,024 | 752,188 | 7,748 |
| OG DNA prefix | 0 | 84,113 | 85 | 3,560 | 78,216 | 7,277 | 79,900 | 72,623 | 4,213 |
| OG AA prefix | 0 | 84,113 | 85 | 3,560 | 78,216 | 7,945 | 79,953 | 72,008 | 4,160 |
| X1 B DNA | 0 | 84,113 | 5 | 2,225 | 81,885 | 76,781 | 79,974 | 3,193 | 4,139 |
| OG DNA window | 238,000 | 12,289 | 13 | 536 | 11,464 | 24 | 8,173 | 8,149 | 4,116 |
| OG AA window | 238,000 | 12,289 | 13 | 536 | 11,464 | 231 | 8,178 | 7,947 | 4,111 |
| Resume DNA | 453,219 | 20,003 | 2 | 533 | 19,459 | 0 | 14,823 | 14,823 | 5,180 |

The three gate counts below are independent tests on complete clades after
warmup. Actual rejection requires all three and preserves exploration.
Slack is upper minus unfiltered score per position, in log units.

| Input | R / S / joint pass | Clades skipped | Min R | Max R | Min S | Max S | Max joint |
|---|---:|---:|---:|---:|---:|---:|---:|
| Generated DNA | 361 / 402 / 6 | 6 | 6.1704e-11 | 27.015 | 13.344 | 320.19 | 347.21 |
| Generated AA | 361 / 402 / 4 | 4 | 6.8923e-11 | 24.797 | 28.084 | 654.55 | 679.35 |
| OG DNA full | 41,606 / 21,072 / 7,840 | 7,840 | 2.0250e-9 | 301.64 | 0.000021579 | 6680.2 | 6734.3 |
| OG AA full | 41,606 / 23,436 / 11,798 | 11,754 | 2.1491e-9 | 285.78 | 0.018269 | 3749.7 | 3800.4 |
| OG DNA prefix | 3,386 / 886 / 487 | 487 | 2.0264e-9 | 213.63 | 10.365 | 3479.6 | 3552.0 |
| OG AA prefix | 3,386 / 874 / 508 | 495 | 2.1505e-9 | 201.85 | 0.23275 | 2024.9 | 2093.4 |
| X1 B DNA | 2,110 / 2,095 / 2,075 | 2,075 | 5.4719e-8 | 303.93 | 201.04 | 2250.9 | 2417.0 |
| OG DNA window | 355 / 6 / 5 | 4 | 2.0264e-9 | 213.63 | 92.923 | 2208.0 | 2343.6 |
| OG AA window | 355 / 56 / 17 | 15 | 2.1510e-9 | 201.85 | 38.868 | 1490.6 | 1630.6 |
| Resume DNA | 417 / 0 / 1 | 0 | 5.4315e-8 | 247.86 | 494.57 | 3246.4 | 3460.0 |

| Input | Near | Exploration | Rechecks | Improving | Best changes | Retained | Winner | Best joint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Generated DNA | 420 | 4 | 174 | 174 | 9 | 16 | 188 | -5523.228633 |
| Generated AA | 423 | 4 | 167 | 167 | 9 | 16 | 188 | -10519.499922 |
| OG DNA full | 136 | 4 | 5,028 | 5,026 | 5 | 16 | 403,885 | -168587.761560 |
| OG AA full | 147 | 4 | 3,149 | 3,089 | 9 | 18 | 404,757 | -82926.212649 |
| OG DNA prefix | 68 | 1 | 123 | 123 | 3 | 13 | 1,999 | -168612.583107 |
| OG AA prefix | 65 | 1 | 88 | 88 | 3 | 13 | 1,999 | -82988.865946 |
| X1 B DNA | 54 | 1 | 0 | 0 | 0 | 11 | incumbent | -7086489.212694 |
| OG DNA window | 91 | 1 | 136 | 136 | 12 | 14 | 241,842 | -168723.529306 |
| OG AA window | 122 | 1 | 56 | 56 | 13 | 13 | 241,841 | -83036.431981 |
| Resume DNA | 124 | 0 | 0 | 0 | 0 | 11 | incumbent | -6812912.872590 |

### Exact outputs shared by the oracle and all four arms

Each pair gives the ranking digest followed by the trace digest.

```text
Generated DNA
2a6b1dbb0ba26c33a08743671e09e0e0eea6b5999cfcaf8c8ea6f845b3133e37
e4de1711046d2653e9935d4f7940f5c814d6707676b67eb0b6904c536e09c124
Generated AA
0d1b7463bcd4f1415b1e723eb11871fb6399a8f1080e0c60395cbf34ebad4a64
85e1ce97558938b054759944648aee128aec7192fc47eb3b408bf973af3957d8
OG DNA full
d5f86e81b68dff731e1b85974a7d2a58ee54f8b453191e4c5a72e5570e1d66a1
061489a09b31d0da9d978bb2af10c13f6a06e35b62cee447ffcd2b72213bd915
OG AA full
a5054295ebf00899556ba7a57a90462f7d1fcfb97dadc3e09bfd597aeacc3dd0
1fdcd9a2667cfee87ed5343b2107dc0eb61bf8deb9102dd444eeac6ae624c3d8
OG DNA prefix
75d1a5bfb48f1480e6ae1a3fad48ef8834557575c366721a417087103dd23678
5c7550d5e2923c3d306c442c67d038b296153e95beeaaba2ebc5877982922abb
OG AA prefix
b8aac50c62c9d1edae2b9f7f20d31f69d5bd0f207ec03aa7dc0cf15ffae99315
9e284935dacff2750f3da4db1502259b0bbc24540c19009870f5b40e43f71be7
X1 B DNA
39c5e70f92758b94c7a52da7578dbad47c813f9a9b8f83e52e3c3fe36e9fbc42
5637242050d971cd70cb348bc6a8f38e5c150cba58fe0368b0dd8b7507291492
OG DNA window
859f26e8ba7d135a529e07a8a73d8b961898aad7b3a75de44515c50e3c4894ec
d5d64d12ad1e5531e5e37b72884af2543dca09895bb941240f6a92bf9312664f
OG AA window
e6818d3cea51c4876594494bb2dfa51e5744a7cf3b3fcc435bd4da5479f84bfd
3e717fdecdd37c1002d5e468b347263b3ce31e9c39c127ac2859f129d846fb24
Resume DNA
37d7dab9963ebb6d1c7db145e06512da0fe8a11a018487ae9c45a0f15cbfc335
b06406212ed86722268b293ad1332243baa79c96f3255c2de5e765fb08e20ca5
```

## Separate timing trials

Each workload below covers the same 84,113 legal positions at offset 0
in all arms. Each used an excluded `verify` warmup followed by four
balanced rounds in fresh processes. Every arm ran once in each order
slot. Each total includes loading, the first 4,096 exact scores and one
80,017-position panel. The X1 prefix spans only five cuts. All 48 timed rows
matched the corresponding audited counts of exact and skipped positions,
ranking and trace digests, rechecks, improvements and winner.

Times are medians in seconds on a shared machine. Ranges are observed
minima and maxima. Change is the median of 100 × (arm / base − 1)
within each round, calculated before rounding. Faster counts strict
wins over the same round's base. RSS is the maximum fresh process peak
rounded up to MiB. Four rounds measure local variation only.

| Source | Arm | Search s | Total s [range] | Paired change [range] | Faster / 4 | CPU s | Peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|
| OG DNA | base | 1.264 | 1.322 [1.290, 1.422] | — | — | 6.393 | 305 |
| OG DNA | group | 1.340 | 1.399 [1.338, 1.565] | +5.9% [+3.6%, +10.1%] | 0 | 6.324 | 320 |
| OG DNA | filter | 0.762 | 0.827 [0.716, 0.884] | -39.5% [-44.5%, -33.6%] | 4 | 4.437 | 775 |
| OG DNA | hybrid | 0.779 | 0.843 [0.820, 0.882] | -35.9% [-41.2%, -33.8%] | 4 | 4.750 | 778 |
| OG AA | base | 4.011 | 4.157 [3.917, 4.519] | — | — | 15.400 | 460 |
| OG AA | group | 3.943 | 4.103 [3.726, 4.483] | -0.7% [-17.5%, +14.5%] | 2 | 15.244 | 513 |
| OG AA | filter | 1.311 | 1.451 [1.199, 2.053] | -64.2% [-70.6%, -54.6%] | 4 | 7.084 | 1178 |
| OG AA | hybrid | 1.840 | 2.011 [1.712, 2.428] | -53.3% [-59.1%, -38.3%] | 4 | 8.291 | 1192 |
| X1 DNA | base | 4.069 | 5.243 [4.778, 5.573] | — | — | 12.275 | 3002 |
| X1 DNA | group | 3.177 | 4.379 [4.248, 4.690] | -15.0% [-21.8%, -7.2%] | 4 | 11.161 | 3255 |
| X1 DNA | filter | 3.811 | 5.038 [4.762, 5.441] | -1.2% [-14.5%, +8.7%] | 2 | 11.023 | 3112 |
| X1 DNA | hybrid | 3.972 | 5.165 [4.813, 5.940] | +4.2% [-12.4%, +9.4%] | 1 | 13.760 | 3314 |

### Where time went

Component medians in seconds. Prep includes input, initialization and
seek. Clade construction is separate and included in search. R time
runs through the last scoring lane. Active counts give the observed
range over the four processes.

| Source | Arm | Prep | Bound R / S setup | Group query | R time | Sequence | Recheck | S workers | Peak active |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OG DNA | base | 0.053 | — | — | 0.485 | 1.228 | 0.033 | 4 | 8 |
| OG DNA | group | 0.054 | 0.0003 / 0.047 | 0.035 | 0.480 | 1.222 | 0.033 | 4 | 8 |
| OG DNA | filter | 0.053 | — | — | 0.309 | 0.408 | 0.034 | 8 | 8 |
| OG DNA | hybrid | 0.053 | 0.0003 / 0.044 | 0.034 | 0.274 | 0.389 | 0.034 | 8 | 8 |
| OG AA | base | 0.143 | — | — | 0.610 | 3.912 | 0.097 | 4 | 8 |
| OG AA | group | 0.145 | 0.0003 / 0.232 | 0.017 | 0.479 | 3.542 | 0.102 | 4 | 8 |
| OG AA | filter | 0.133 | — | — | 0.303 | 0.910 | 0.094 | 8 | 8 |
| OG AA | hybrid | 0.147 | 0.0003 / 0.293 | 0.018 | 0.297 | 1.126 | 0.101 | 8 | 8 |
| X1 DNA | base | 1.136 | — | — | 0.624 | 4.065 | 0.000 | 4 | 8 |
| X1 DNA | group | 1.189 | 0.0074 / 0.933 | 0.031 | 0.077 | 2.208 | 0.000 | 4 | 6–8 |
| X1 DNA | filter | 1.183 | — | — | 0.298 | 3.470 | 0.000 | 5 | 8 |
| X1 DNA | hybrid | 1.151 | 0.0070 / 1.115 | 0.031 | 0.078 | 2.810 | 0.000 | 5 | 8 |

The 502-tip DNA group pass saved only 7,277 of 84,113 placements.
Sequence time stayed almost flat, so paying for both clade tables and
queries made it slower in every pair. On protein the 0.232 s sequence
table and variable batch time left the sign of the change uncertain.
The native filter retained exact R for every position and omitted most
complete sequence scores. On these OG windows it lowered both wall
and process CPU in all four rounds per alphabet, at the cost of roughly
2.5 times the base peak RSS. The filtered scorer can retain site projections
across cuts.

On X1 DNA the group pass saved 76,781 of 84,113 placements. The change
in sequence time alone exceeded the median 0.933 s sequence-bound setup.
The hybrid excluded another 3,193 complete sequence scores, but needed
a separate filter pass. Its median sequence phase took 2.810 s against
2.208 s for group, and the paired wall changes straddled zero. The
individual filter also had mixed wall results. Midpoint count alone
does not capture projection work, site-block passes, setup or overlap.

### Paired total seconds in execution-round order

```text
OG DNA base 1.42169 1.31288 1.33097 1.28997
OG DNA group 1.56505 1.41808 1.37924 1.33796
OG DNA filter 0.84584 0.80876 0.88403 0.71597
OG DNA hybrid 0.83557 0.84965 0.88158 0.81961
OG AA base 4.37544 4.51930 3.91697 3.93760
OG AA group 3.86727 3.72626 4.48304 4.33779
OG AA filter 1.28461 2.05316 1.19867 1.61716
OG AA hybrid 2.17479 1.84632 1.71183 2.42827
X1 DNA base 5.05633 5.43040 4.77780 5.57303
X1 DNA group 4.68993 4.24812 4.26868 4.48955
X1 DNA filter 5.44056 4.88239 5.19399 4.76244
X1 DNA hybrid 5.44688 5.93993 4.81330 4.88224
```

## Reproduction

Local arm64 macOS, AppleClang 21.0.0.21000334, CMake 3.31.8, Release
`-O3 -DNDEBUG`, CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`, three build jobs. In a
disposable copy use the specified CMake bin on PATH, BEAGLE pointing to
the pinned source and DATA to the supplied positive-transfer fixtures.
Set REVISIT to the supplied revisit root. Use a fresh output directory.

```sh
set -eu
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/clade_joint.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --target probe aioi_sequence_candidate_tests \
    aioi_parallel_spr_reconciliation_tests aioi_spr_boundary_tests \
    aioi_spr_dtl_neighborhood_tests aioi_spr_stream_tests \
    aioi_spr_compatibility_tests aioi_candidate_selection_tests -j3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
ctest --test-dir build --output-on-failure \
    -R '^(sequence_candidate_correctness|parallel_spr_reconciliation|spr_boundary|spr_dtl_neighborhood|spr_stream_correctness|spr_public_compatibility|candidate_selection_correctness)$'
build/probe --self-test
for dt in dna aa; do
    build/probe "$DATA/floored-OG0000042-$dt" "$dt" 0 977772 verify
    build/probe "$DATA/floored-OG0000042-$dt" "$dt" 238000 12289 verify
done
for workers in 1 3; do
    build/probe "$DATA/floored-OG0000042-dna" dna 238000 12289 verify "$workers"
done
build/probe "$REVISIT/resume-large-x1-b-dna" dna 453219 20003 verify 8
for family in floored-OG0000042-dna floored-OG0000042-aa large-x1-b-dna; do
    dt=${family##*-}
    build/probe "$DATA/$family" "$dt" 0 84113 verify 8 > "$family.audit"
    tail -1 "$family.audit"
    for order in "base group hybrid filter" "group filter base hybrid" \
                 "filter hybrid group base" "hybrid base filter group"; do
        for arm in $order; do
            build/probe "$DATA/$family" "$dt" 0 84113 "$arm" 8
        done
    done > "$family.times"
    wc -l "$family.times"
    awk '
      /^arm=/ {
        for (i=1; i<=NF; ++i) {
          split($i, f, "=")
          value[f[1]]=f[2]
        }
        arm=value["arm"]
        key=value["digest"] "/" value["trace"] "/" value["winner"] "/" value["tested"]
        work=value["group_drop"] "/" value["seq_drop"] "/" value["exact"] "/" value["rec_exact"]
        if (arm=="oracle") control=key
        if (key!=control || value["tested"]!=84113) exit 1
        if (FNR==NR) expected[arm]=work
        else if (expected[arm]!=work || value["audited"]!=0) exit 1
        else seen[arm]++
      }
      END { if (seen["base"]!=4 || seen["group"]!=4 || seen["filter"]!=4 || seen["hybrid"]!=4) exit 1 }
    ' "$family.audit" "$family.times"
done
```

Run the commands in a POSIX shell. The interface is
`probe DIR dna|aa OFFSET COUNT verify|base|group|filter|hybrid [WORKERS]`
with 1–8 workers, default 8, or `probe --self-test`. Count is an exact
positive window size. A short read, an overrun or a failed check exits
nonzero. Check the exit status and the single final
`AUDIT compared=N finite=M violations=0` line for successful audits.

## Checks and next run

The seven targeted native CTests passed in 34.06 s. They cover sequence
candidates, parallel SPR reconciliation, the boundary, DTL neighborhoods,
stream order, public compatibility and candidate selection. The probe
also passed a standalone C++20 syntax check with
`-Wall -Wextra -Wpedantic -Wconversion -Wshadow`. Standalone hybrid at count 4,096 and group at
4,097 kept every position with no clade setup. The second case had a
one-position tail. The driver rejected a zero count, negative offset,
unknown arm, unsupported alphabet, zero or nine workers, two out-of-range
windows and a one-position audit without any complete group.

The same generated audit passed under AddressSanitizer and
UndefinedBehaviorSanitizer, with no sanitizer diagnostics.

```sh
cmake -S . -B sanitized -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON
cmake --build sanitized --target probe -j3
UBSAN_OPTIONS=halt_on_error=1 sanitized/probe --self-test
```

**Compare digests within a build.** DNA matched across builds too. On
generated AA the sanitized executable's score bits differed from Release.
A second Release build with `-DCMAKE_CXX_FLAGS_RELEASE="-O3 -DNDEBUG -g0"`
reproduced the original digests even without the Release-specific Apple
transition definition. A temporary diagnostic compared the two original
builds' oracle rows and model values. The LG eigenvalues and eigenvectors
matched. Already at `model.transition(0.038)`, 213 of 400 entries differed
by up to 1.18 × 10⁻¹⁶. The largest absolute sequence differences were
7.28 × 10⁻¹² at the midpoint and 1.10 × 10⁻¹¹ including rechecks. All
14,620 move identities, flags and R values, all 16 retained ordinals
in order, and winner 188 matched. The source of the different rounding
inside the transition calculation was not isolated further. No cross-build
tolerance enters the driver. The uninstrumented Release self-test passed
again after the diagnostic.

No inference, RF, convergence or end-to-end optimizer conclusion follows
from these fixed-state rankings. The complete OG neighborhoods are still
only a single inherited scan of each source. The two 10,000-tip windows
cover very few cuts. These results do not cover a new parameter generation
or any fitted placement. For a later replay, rebuild both workspaces from
the current source and model, split at fitted ordinals, evaluate every
replacement exactly and protect its original ordinal. Restart the rank
state and audit the whole new trace. No changed-rate or cache-reuse
trial was run.

The full native and reference suites were outside this benchmark run.
Linux, the full-site 10,000-tip protein case, independent integration
comparisons, the standing five methods, common status and a production
decision remain with the parent experiment. On Linux, budget for ordinary
root partials, batch and worker scratch, both clade tables, and the
native scorer's optional projection cache (up to 8 GiB alone on repeated
large filtered or sparse panels). Allow another 64 bytes per position
for `verify`. Use the same CLI on the full AA start with `aa 0 84113`
and extend the large windows past 164,096 positions to exercise a
second post-warmup panel. Keep the supplied headers' numeric and compiler
guards. Verify every new workload before timing it.
