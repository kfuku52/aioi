# Restricted X and recurrent C on three full Triphyophyllum alignments

**23 December 2026.** All 12 searches completed at least one rooted SPR
scan. Nine stopped normally within the common search budget and a tenth
after continuation. **OG35 DTLC and DTLXC remain partial.** The starting
score was additive in X and C on all three inputs. The primary X count
was unchanged from the input in all 12 arms. Adding C had no consistent
effect on the separate root-averaged X expectation.

* **407 tips (OG65).** At either eta, enabling C returned the identical
  rooted Newick including lengths. The guide added 104 candidates over
  the two searches without winning a move. Changing eta changed the
  unrooted topology by RF 6 with and without C.
* **502 tips (OG42).** Both C fits changed the tree by RF 2 against their
  respective controls. Each accepted a guide-only move. Relative to the
  input, the recurrent term rose by 34.8492, offsetting ordinary losses
  of 14.7903 and 14.7327. The root-mixture X expectation was about 0.29
  higher with C in each pair, while the primary X counts stayed at zero
  and four. All four stopped normally.
* **600 tips (OG35).** At the first ceiling, both C fits had one guide-only
  win. The correction rose from 573.1444 to 952.9780 and outweighed about
  362 units of ordinary loss. RF to the corresponding controls was 46 and
  232. This family represents one mapped species (against 24 in OG42 and
  10 in OG65). Of 1,198 input edges, 801 have zero length, including 481
  internal edges. Large RF changes can accompany almost unchanged scores.
  The high all-root X mean here can reflect copy-tree shape. The primary
  representative has zero X even at eta 0.05.

There is no known true tree or event history. These three selected families
cannot establish empirical accuracy, a biological interaction or a preferred
model. Conditional gains do not measure calibration or out-of-sample fit.

## Fixed input and paired effects

Write B, X, C, XC for DTL, DTLX, DTLC, DTLXC in that order. The first four
numbers are selection scores on the **same rooted input with the same
lengths**. The last three columns are C − B, X − B and
I = (XC − X) − (C − B). The difference in differences vanishes by
construction because the LCA-based conversion correction is independent of
eta on a fixed tree. This is a check on matched settings.

| OG | DTL | DTLX | DTLC | DTLXC | ΔC | ΔX | Interaction |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | -20466.3862 | -20461.2920 | -19893.2418 | -19888.1476 | +573.14443 | +5.09416 | 0 |
| 42 | -154285.6622 | -154286.1529 | -153929.4436 | -153929.9343 | +356.21859 | -0.49065 | 0 |
| 65 | -83021.7564 | -83019.8947 | -82815.9954 | -82814.1336 | +205.76104 | +1.86172 | 0 |

The next table shows I on the input, after the first budget, and at
the last retained endpoint. The six pair columns are **last-endpoint RF**.
Differences after search include changes to the selected trees, screening
and unequal progress. Only the input holds topology and lengths matched.

| OG | Start | First | Last | B–X | C–XC | B–C | X–XC | B–XC | X–C |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 0 | -0.20410 | -0.20550 | 304 | 26 | 38 | 280 | 54 | 288 |
| 42 | 0 | +0.05734 | +0.05734 | 8 | 8 | 2 | 2 | 10 | 10 |
| 65 | 0 | +0.00000 | +0.00000 | 6 | 6 | 0 | 0 | 6 | 6 |

For OG35 at the **first budget**, the six RF values in that column order
were 260, 10, 46, 232, 54 and 238. For OG42 and OG65 the first and last
values coincide. The CSV preserves both matrices.

## Last verified endpoints

ΔSeq and ΔRec are changes from each fixed input. C is the additive recurrent
log ratio in the selection objective, zero by restriction in controls.
Compare the common score within a family only. It applies eta 0.05 and
recurrent C to every endpoint, regardless of what selected it.

| OG | Arm | ΔSeq | ΔRec | Ordinary | C | Selection | Gain | Common |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | DTL | +0.00000 | +0.00396 | -20466.3822 | 0.0000 | -20466.3822 | +0.00396 | -19888.1454 |
| 35 | DTLX | +0.00000 | +0.25316 | -20461.0389 | 0.0000 | -20461.0389 | +0.25316 | -19887.8944 |
| 35 | DTLC | -361.69375 | +0.00396 | -20828.0760 | 952.9780 | -19875.0980 | +18.14373 | -19870.0048 |
| 35 | DTLXC | -361.69375 | +0.04766 | -20822.9381 | 952.9780 | -19869.9602 | +18.18743 | -19869.9602 |
| 42 | DTL | +0.09158 | 0.00000 | -154285.5707 | 0.0000 | -154285.5707 | +0.09158 | -153929.8414 |
| 42 | DTLX | +0.09158 | +0.00022 | -154286.0611 | 0.0000 | -154286.0611 | +0.09180 | -153929.8412 |
| 42 | DTLC | -14.82227 | +0.03202 | -154300.4525 | 391.0678 | -153909.3847 | +20.05898 | -153909.8180 |
| 42 | DTLXC | -14.82227 | +0.08958 | -154300.8856 | 391.0678 | -153909.8177 | +20.11654 | -153909.8177 |
| 65 | DTL | +0.26543 | +2.20537 | -83019.2856 | 0.0000 | -83019.2856 | +2.47081 | -82811.8245 |
| 65 | DTLX | +0.26543 | +2.04510 | -83017.5841 | 0.0000 | -83017.5841 | +2.31053 | -82811.8219 |
| 65 | DTLC | +0.26543 | +2.20537 | -83019.2856 | 205.7622 | -82813.5234 | +2.47198 | -82811.8245 |
| 65 | DTLXC | +0.26543 | +2.04510 | -83017.5841 | 205.7622 | -82811.8219 | +2.31170 | -82811.8219 |

On the common scale, DTLC minus DTL and DTLXC minus DTLX were respectively
+18.1407 and +17.9343 for OG35 (unequal stopping), +20.0234 and +20.0234
for OG42, and zero and zero for OG65. This is a comparison of returned
trees under one conditional scoring rule. The rule itself includes C.
The negative ΔSeq values for the two affected families explain why the
ordinary and recurrent rankings can disagree.

### Tree distances and events

RF compares with the input. Arrows show input to endpoint. X-trace uses
the primary eta. X-mean and its change use the separate root mixture.
Both C columns show the recurrent **profile** even for control trees.
Ancestral counts are from the final MAP path.

| OG | Arm | RF | X-trace | X-mean | ΔX-mean | C-mean | C-MAP | Ancestral |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | DTL | 48 | 0→0 | 241.1283 | -0.20830 | 7.6172→7.6172 | 6→6 | 0 |
| 35 | DTLX | 282 | 0→0 | 241.4985 | +0.16187 | 7.6172→7.6172 | 6→6 | 0 |
| 35 | DTLC | 24 | 0→0 | 241.3367 | +0.00013 | 7.6172→7.2784 | 6→5 | 0 |
| 35 | DTLXC | 6 | 0→0 | 240.9687 | -0.36791 | 7.6172→7.2784 | 6→5 | 0 |
| 42 | DTL | 2 | 0→0 | 1.7189 | -0.00014 | 8.9966→8.9966 | 8→8 | 3 |
| 42 | DTLX | 10 | 4→4 | 1.7248 | +0.00578 | 8.9966→8.9966 | 8→8 | 3 |
| 42 | DTLC | 4 | 0→0 | 2.0042 | +0.28520 | 8.9966→8.9884 | 8→8 | 3 |
| 42 | DTLXC | 12 | 4→4 | 2.0116 | +0.29253 | 8.9966→8.9884 | 8→8 | 3 |
| 65 | DTL | 6 | 0→0 | 164.3850 | -2.26256 | 10.4506→10.4506 | 10→10 | 4 |
| 65 | DTLX | 10 | 1→1 | 164.7206 | -1.92695 | 10.4506→10.4506 | 10→10 | 4 |
| 65 | DTLC | 6 | 0→0 | 164.3850 | -2.26256 | 10.4506→10.4506 | 10→10 | 4 |
| 65 | DTLXC | 10 | 1→1 | 164.7206 | -1.92695 | 10.4506→10.4506 | 10→10 | 4 |

## Stopping and resource accounting

These totals include any continuation. Rounds started and full scans
can differ. Wall is observed process time in seconds, and MiB is peak RSS.

| OG | Arm | Stop | Rounds | Scans | Moves | Extra | Wins | Evaluations | Search/Budget | Wall | MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | DTL | normal | 16 | 16 | 15 | 0 | 0 | 256411 | 150.52/600 | 152.48 | 242.2 |
| 35 | DTLX | normal | 78 | 77 | 76 | 0 | 0 | 1242641 | 830.71/1384 | 834.92 | 198.5 |
| 35 | DTLC | wall | 11 | 10 | 9 | 64 | 1 | 308506 | 1429.14/1384 | 1530.14 | 508.3 |
| 35 | DTLXC | wall | 4 | 4 | 3 | 22 | 1 | 123480 | 605.20/600 | 657.79 | 481.6 |
| 42 | DTL | normal | 2 | 2 | 1 | 0 | 0 | 23073 | 16.41/600 | 18.20 | 367.6 |
| 42 | DTLX | normal | 4 | 4 | 3 | 0 | 0 | 46145 | 37.78/600 | 39.62 | 299.5 |
| 42 | DTLC | normal | 3 | 3 | 2 | 24 | 1 | 69248 | 170.95/600 | 186.16 | 741.3 |
| 42 | DTLXC | normal | 5 | 5 | 4 | 40 | 1 | 115434 | 277.63/600 | 292.39 | 1140.1 |
| 65 | DTL | normal | 5 | 5 | 4 | 0 | 0 | 48523 | 20.48/600 | 21.85 | 267.2 |
| 65 | DTLX | normal | 8 | 8 | 7 | 0 | 0 | 77661 | 38.99/600 | 40.39 | 318.2 |
| 65 | DTLC | normal | 5 | 5 | 4 | 40 | 0 | 97025 | 389.65/600 | 411.42 | 567.9 |
| 65 | DTLXC | normal | 8 | 8 | 7 | 64 | 0 | 155289 | 587.82/600 | 609.56 | 580.2 |

The primary ceiling was **600 search seconds, 100 rounds and 100,000,000
charged evaluations per arm**, with no CPU limit. The 12 first attempts
completed 120 neighborhoods and accepted 110 moves. Their summed search
time was 3,520.61 s against 7,200 s allocated, and summed process wall
was 3,707.75 s. These sums include concurrent work. Equal ceilings do
not equalize consumed wall, candidate counts or likelihood evaluations.

Budget checks are between evaluations or batches. OG35 DTLC and DTLXC
spent 625.17 and 605.20 s in search, respectively. DTLC completed a fourth
decision and entered round five. DTLXC completed four scans but only three
decisions. The native exit was 6 with verified results, distinct from an
external timeout. Verification, profile calculation, traceback and the
root mixture add wall outside search. For example, OG65 DTLXC stopped
normally at 587.82 search seconds and used 609.56 s end to end.

Each process has a monotonic launch-to-reap measurement (50 ms polling)
and its own peak RSS from wait4 in bytes. CSV `seconds` and `rss` sum
the wall and take the maximum peak across attempts for that arm. They
exclude separate fixed-input and cross-evaluation processes. The table
uses MiB. Controls reported one conversion scoring worker, recurrent
searches four. The guide and final rescoring add work.

### Retained intermediate and partial results

All three OG35 first-budget stops are below, including the one without
continuation. `first_*` in the CSV preserves first-budget measurements.

| OG | Arm | Moves/scans | Selection | Ordinary | C | RF | X-mean | Search | Wall | MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | DTLX | 56/56 | -20461.0393 | -20461.0393 | 0.0000 | 234 | 241.3677 | 600.00 | 602.06 | 198.5 |
| 35 | DTLC | 4/4 | -19875.0990 | -20828.0769 | 952.9780 | 8 | 241.3725 | 625.17 | 675.83 | 491.2 |
| 35 | DTLXC | 3/4 | -19869.9602 | -20822.9381 | 952.9780 | 6 | 240.9687 | 605.20 | 657.79 | 481.6 |

The driver launched two fresh processes using the exact canonical rooted
tree and lengths returned at the first ceiling. Both initial scores
reproduced their preceding selection scores exactly. This restarts a
neighborhood scan, without restoring cursor state or caches. It keeps
the original round cap by subtracting rounds **started**, and gives
each restart a separate 784 s search ceiling based on time remaining.

* DTLX used 21 of 43 remaining rounds (20 moves), gained 0.00043427 and
  stopped normally. Its extra process used 232.86 s wall.
* DTLC started 6 of 95 remaining rounds, completed 6 scans and accepted
  5 moves for another 0.00096807. It reached the wall limit during
  rescoring (803.97 s search, 854.31 s wall). No further move was committed.
* DTLXC kept its first endpoint. In the predefined order the next
  worker became available with less than 600 s plus the 110 s reporting
  reserve left in the batch. It did not launch another search.

**Next run.** Both OG35 recurrent arms remain partial. To pursue normal
stopping, continue from their last verified rooted outputs under a
separately recorded extension. The current 100-round allowance has 89
rounds left for DTLC and 96 for DTLXC. Check the saved tree hashes and
initial scores before combining attempts. If scratch is unavailable,
reproduce the primary run and record any different wall-limited endpoints.

## What was held fixed

The [frozen plan](../../benchmarks/generax/xc_empirical_20261223.json) identifies the
[three full Triphyophyllum families](recurrent-search-20261223.md#triphyophyllum-dna-gtrr4).
These rooted starts were previously selected by single-tract NNI. The comparison
is conditional on that choice, the supplied GTR+R4 frequencies, exchangeabilities,
four rates and weights, and each family's D/T/L values. No columns were removed.

| OG suffix | Tips × columns | Tree SHA-256 prefix | Alignment prefix | Mapping prefix |
|---|---:|---|---|---|
| 35 | 600 × 1752 | a9b629ab54ff | f639cee31401 | 6137d17cd7e8 |
| 42 | 502 × 1503 | 8f8ca311f683 | 457e0c225ba4 | 0b4e85bd05a7 |
| 65 | 407 × 1803 | cda826b4473d | b588b9544474 | 43bc08c562a9 |

The four names denote **conditional restricted contrasts**. Every command used
native undated DTLX with constant species branches, uniform origin and
at-least-one ascertainment. No new native models were fitted.

| Arm | Primary eta | Conversion search | Screening |
|---|---:|---|---|
| DTL | 0 | control | ordinary top 8 |
| DTLX | 0.05 | control | ordinary top 8 |
| DTLC | 0 | recurrent | ordinary top 8 plus masked top 8 |
| DTLXC | 0.05 | recurrent | ordinary top 8 plus masked top 8 |

Rooted SPR radius 4, fixed root search, fixed parameters, no branch sweeps or
rate refits. SPR inherits lengths, summing at suppressed nodes and splitting
the target edge in half. The root node stays in place but its descendant
partition can change. For C the native guide masks MAP recipients to propose
additional candidates. The union is deduplicated and judged on all columns.
Default LCA eligibility, 100-column mean and residual distance 0.01 apply.
There are no direct local NNIs. Thus a C contrast includes a screening change.
Normal stopping means no improving shortlisted move under these rules.

### Reading the measurements

* The [CSV](xc-empirical-20261223.csv) gives unrounded log scores.
  `ordinary = seq + rec` includes ascertainment once. `score = ordinary + c_ratio`
  is the actual selection objective. The control term is zero. `gain` is relative
  to the same arm's input `initial`. Compare endpoints at the same settings with
  `common`, the eta 0.05 ordinary score plus the recurrent profile log ratio.
  Each fixed input was evaluated at both eta values. A single recurrent profile
  suffices per tree since LCA eligibility and the sequence model do not depend
  on eta. `other_ordinary` uses the other primary eta on the exact endpoint.
* `x_trace` counts X1 blocks in a verified representative Viterbi derivation
  on the selected root at the primary fixed eta. Side histories are integrated.
  `x_mean` is the **secondary** `--x-root-mixture on` expectation across all root
  edges and eta values (prior mass 0.5 at zero and 0.05 at each tenth through 1).
  Even an eta-zero control can have a positive diagnostic. Root support is
  off and support draws are zero. No diagnostic enters selection.
* `c_mean` and `c_map` count expected tracts and intervals on the MAP path
  for recurrent arms. Blank control cells indicate C was disabled.
  `profile_*` includes the auxiliary recurrent readout on control endpoints.
  `ancestral` is the ancestral subset of that MAP count. `rf` and `rf_ARM`
  are raw unrooted symmetric differences of nontrivial splits against the
  input and each named endpoint, including zero-length resolved edges.
* `scans` counts completed neighborhoods. `completed` counts rounds with a
  selection decision. `rounds` includes interrupted rounds. `extra` and
  `guided_moves` count unique guide additions and accepted additions.
  `endpoint_sha256` hashes canonical rooted Newick including branch lengths
  and one trailing newline.

### Reproduction

The supplied baseline is `da99e8cb`. The installed aioi 0.1.59-dev reports
`commit=unversioned`, so the executable pin is SHA-256
`ff7735624c6c412325cb7a3826aecce7c9cdf1dd7f45942a2cba5e7ef16c5656`.
The plan hash is `dfee2bae453e232c0993d4705d82c17efbdbd0f26b7869ba807a1c91e9b4b6ce`.
The [driver](../../benchmarks/generax/xc_empirical.py) verifies these pins,
the three JSON argv arrays and all referenced input hashes. It reconstructs
arguments from whitelisted fields, ignoring archived executable and fit options.
Set PY to the specified Python, BIN to the pinned binary, DATA to the command
directory and RUN to a new directory in private temporary storage. From the
project root, with a new output filename, run

```sh
driver=benchmarks/generax/xc_empirical.py
"$PY" -B "$driver" run --aioi "$BIN" --data "$DATA" --scratch "$RUN"
"$PY" -B "$driver" verify --aioi "$BIN" --data "$DATA" --scratch "$RUN"
"$PY" -B "$driver" report --aioi "$BIN" --data "$DATA" --scratch "$RUN" --csv "$RUN/results.csv"
```

Execution used Darwin 27.0.0 arm64, 12 logical CPUs, Python 3.12.16,
NumPy 2.3.5 and BEAGLE 4.1.0 CPU double. The searches request four threads
each with at most two native processes at once. Fixed-tree `evaluate`
is single-threaded. No warmups, repeats or reused timings. Concurrent load,
different work per round and wall-dependent stopping preclude speed rankings
and can affect the returned trees. Raw output, progress, stderr, arguments
and per-process timing records stay in private scratch.

### Execution record and checks

The plan was frozen at 06:28:15 UTC before execution at 06:28:59 UTC.
The main batch took 3,029.33 s against its 3,070 s guard. It ran controls,
then six input evaluations (45.81 summed wall seconds), recurrent arms
and two continuations. The primary groups used OG35, OG65, OG42, eta
zero first. The restarts were OG35 DTLX and DTLC in parallel. The
reporting reserve left no slots for cross-evaluation
at the end of the batch. The separate `verify` step ran the 12 unattempted
fixed-tree checks in 42.62 s (120 s guard, 83.35 summed wall seconds).
It finished at 07:20:11 UTC. **Elapsed time including checks was 3,072.10 s**
against 3,400 s. The 32 processes summed to 4,924.08 wall seconds with
at most two concurrent. The maximum individual RSS was 1,195,524,096 bytes.

* Of 14 search attempts, 10 stopped normally and four returned verified
  budget stops. After continuation **10/12** endpoints are normal and
  **2/12** partial. There were zero missing, failed or externally timed-out
  searches. All 18 fixed-tree evaluations succeeded. No run was discarded.
* Native verification rechecked the ordinary and selection scores and
  replayed each representative history. The driver checked file hashes,
  model parameters, unchanged tip sets and total branch length, score
  identities, nondecreasing selection, restart continuity, and cross-score
  tree identity. Against the fixed input evaluations, the largest absolute
  initial score discrepancy was below 1e-11. For selection minus ordinary
  minus C at the last endpoints it was below 5e-12 (tolerance 1e-7).
* A separate calculation using bit sets for bipartitions reproduced the
  endpoint RF values. Checks also matched X blocks to representative
  counts, checked MAP interval spacing, and verified all three zero
  input interactions. Precision in the CSV is retained for reproduction.
  Small differences near numerical tolerance should be interpreted cautiously.
