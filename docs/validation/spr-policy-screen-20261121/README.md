# Sequence-only SPR4 search policies

This experiment compares three changes using the same sequence likelihood
and radius-four SPR search. It uses all eight conditions in the earlier
[batched NNI study](../iqtree-batched-nni-20261121/README.md), including
GTR and LG with Gamma and FreeRate. The alignments, site sets and
terminal-rooted NJ inputs are the same. IQ-TREE 3.1.4 fits ML nucleotide
frequencies with GTR+FO. All programs use one thread, with a 90-second
wall limit per invocation. The two main blocks use a native limit of
one million evaluations and 50 rounds per topology search stage. The
native sensitivity block uses 10,000 evaluations and 10 rounds. The
[protocol](protocol.json) records the complete case and arm list.

The three trial policies are available in the
[research patch](research-spr-policy.patch), with the same compiled
Release binary used for all aioi arms. Both SPR search policies use
an explicit seed-off control. The seed screening policy uses the
ordinary seed-on run as its control.

- **Earlier topology** uses a single all-branch pass on each side of
  the first model estimate. After an accepted move, one pass adjusts
  branches at changed nodes and their neighbors. The ordinary
  all-branch and model refinement can run when topology search stalls.
  A separate fixed-topology branch, model and branch polish gets
  the smaller of one eighth of the total evaluation budget and 10,000
  evaluations. It starts from the returned primary incumbent. The
  result retains the primary budget status when the primary search
  used its allocation.
- **Top-eight NNI** chooses eight eligible NNI moves by inherited-length
  likelihood. It optimizes the five incident branches once on each
  chosen candidate and combines their updated scores with the ordinary
  SPR4 candidate set. The ordinary shortlist and stall rescue can
  still refine other NNI and SPR candidates. The ordinary shortlist
  avoids a second local fit on the eight already refined candidates.
- **Screened seed** generates the ordinary three-round sequence seed.
  When the topology differs from the primary tree, it runs a
  one-round NNI pilot with at most 3,000 evaluations at the fitted
  model. A pilot with a different topology can continue to full SPR4
  search if its likelihood is within 1 nat of the primary solution or
  improves it. The continuation starts at the fitted pilot tree.
  The ordinary seed policy uses a two-round pilot with a 10,000-trial
  cap and can continue from the original seed after a poorer pilot.

The host is an Apple M2 Max running arm64 macOS. Five concurrent
processes run cases in interleaved arm order. The repeat block reverses
the arm order. One standing reconciliation worker overlaps part of the
first block, alongside other work on the shared host. Wall times include
process setup, search, verification and output. The evidence records CPU
time and evaluation counts for interpreting wall-time variation. First-move time uses the initial primary-search trace. Time to
the IQ-TREE likelihood threshold uses committed-state checkpoints on
the launch clock. IQ-TREE log time is observed at 0.1-second polling
intervals. The held-state IQ-TREE replay fixes each exported native
tree, its branches, and its model parameters.

[Measured data, commands and traces](diagnostics.json.gz) ·
[Standing five-method audit](standing-audit.json)

## Results

Each cell reports median wall seconds across the two paired blocks.
The three experimental arms also report final log likelihood minus
their control, in nat. Earlier topology and top-eight NNI use ordinary
radius 4 with the seed disabled as their control. Screened seed uses
ordinary radius 4 with its seed enabled. A partial run exports a
verified result and a wall timeout has no final value.

| Condition | SPR radius 4 | Earlier topology | Top-eight NNI | Ordinary seed | Screened seed | IQ-TREE |
|---|---:|---:|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 10.67 | 11.38 / -0.0000 | 10.73 / +0.0000 | 10.95 | 10.87 / +0.0000 | 3.78 |
| DNA 56 × 766 · GTR+G4 | 4.96 | 7.48 / -0.0000 | 6.46 / +0.0024 | 10.67 | 5.32 / +0.0000 | 14.54 |
| DNA 56 × 766 · GTR+R4 | 5.05 | 5.17 / -0.0001 | 6.64 / +0.0000 | 11.78 | 6.03 / -0.0000 | 32.05 |
| Yeast protein 22 × 654 · LG+G4 | 51.48 | 79.40 / +0.0000 | 39.35 / +0.0000 | 67.07 | 90.05 / — (timeout/timeout) | 35.43 |
| Yeast protein 22 × 654 · LG+R4 | 68.12 | 77.01 / +0.0002 | 59.75 / +0.0000 | 69.70 | 90.01 / — (timeout/timeout) | 37.85 |
| DNA 25 × 2,895 · GTR+R4 | 24.80 | 19.66 / +0.0001 | 21.93 / +0.0000 | 30.28 | 21.64 / +0.0000 | 9.62 |
| Protein 21 × 470 · LG+G4 | 34.90 | 35.69 / +0.0000 | 25.32 / +0.0000 | 42.54 | 39.13 / -0.0000 | 20.09 |
| Protein 21 × 470 · LG+R4 | 35.82 | 51.23 / +0.0000 | 39.85 / +0.0000 | 51.34 | 47.58 / -0.0000 | 22.06 |

Median first accepted topology change on the primary SPR search. The
entries show wall seconds and the evaluation count at the accepted move.

| Condition | SPR radius 4 | Earlier topology | Top-eight NNI | Final polish evaluations |
|---|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | — / — | — / — | — / — | 421 |
| DNA 56 × 766 · GTR+G4 | 0.34 / 8451 | 0.31 / 6805 | 0.36 / 8664 | 1035 |
| DNA 56 × 766 · GTR+R4 | 0.81 / 9926 | 0.40 / 7115 | 0.82 / 10185 | 3140 |
| Yeast protein 22 × 654 · LG+G4 | 2.95 / 3265 | 2.25 / 2550 | 2.67 / 3302 | 344 |
| Yeast protein 22 × 654 · LG+R4 | 7.11 / 3550 | 8.05 / 3133 | 6.07 / 3580 | 1270 |
| DNA 25 × 2,895 · GTR+R4 | 1.38 / 6586 | 0.73 / 4567 | 1.38 / 7014 | 3371 |
| Protein 21 × 470 · LG+G4 | 2.70 / 3458 | 2.36 / 2561 | 2.75 / 3447 | 406 |
| Protein 21 × 470 · LG+R4 | 4.68 / 3591 | 5.61 / 2971 | 5.71 / 3560 | 1092 |

Time in seconds to the first observed score at least as high as the
paired IQ-TREE final score minus 0.1 nat. A dash indicates no such
checkpoint in at least one block.

| Condition | SPR radius 4 | Earlier topology | Top-eight NNI | Ordinary seed | Screened seed | IQ-TREE |
|---|---:|---:|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 1.93 | 1.82 | 1.91 | 1.79 | 1.77 | 0.37 |
| DNA 56 × 766 · GTR+G4 | — | — | — | — | — | 1.00 |
| DNA 56 × 766 · GTR+R4 | — | — | — | — | — | 1.32 |
| Yeast protein 22 × 654 · LG+G4 | 15.16 | 14.79 | 13.57 | 15.13 | 15.11 | 0.79 |
| Yeast protein 22 × 654 · LG+R4 | 35.66 | 38.38 | 30.53 | 31.06 | 34.56 | 15.41 |
| DNA 25 × 2,895 · GTR+R4 | 5.39 | 2.98 | 4.98 | 4.38 | 4.43 | 2.76 |
| Protein 21 × 470 · LG+G4 | 10.00 | 11.03 | 10.43 | 10.42 | 9.29 | 0.37 |
| Protein 21 × 470 · LG+R4 | 23.96 | 31.61 | 14.16 | 27.61 | 26.86 | 22.06 |

The additional seed trials below are from the first block. The counts
include generation, pilot and full continuation in that order.
The pilot deficit is primary score minus pilot score. A dash indicates
an unavailable saved state or a pilot that was not run.

| Condition | Ordinary seed trials | Screened seed trials | Screened deficit in nat | Screened outcome |
|---|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 10000 / 0 / 0 | 10000 / 0 / 0 | — | no distinct seed |
| DNA 56 × 766 · GTR+G4 | 10000 / 7377 / 96995 | 10000 / 3000 / 0 | 6.76 | rejected |
| DNA 56 × 766 · GTR+R4 | 10000 / 6855 / 83268 | 10000 / 2999 / 0 | 7.24 | rejected |
| Yeast protein 22 × 654 · LG+G4 | 9149 / 5120 / 0 | — | — | timeout |
| Yeast protein 22 × 654 · LG+R4 | 9169 / 5021 / 0 | — | — | timeout |
| DNA 25 × 2,895 · GTR+R4 | 10000 / 9625 / 69162 | 10000 / 3000 / 0 | 29.70 | rejected |
| Protein 21 × 470 · LG+G4 | 9366 / 4303 / 0 | 9366 / 2679 / 0 | 0.00 | same primary topology |
| Protein 21 × 470 · LG+R4 | 9589 / 5088 / 0 | 9589 / 2999 / 0 | 0.00 | same primary topology |

### Retrospective screen on the two-round pilot

The ordinary seed run already records the final two-round pilot state.
The table applies the 1-nat gate to that saved state and shows
the ordinary continuation evaluations that it would reject.

| Condition | Two-round deficit in nat | Recorded topology or log gate | Ordinary continuation evaluations |
|---|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | — | no saved probe | 0 |
| DNA 56 × 766 · GTR+G4 | 5.44 | reject | 96995 |
| DNA 56 × 766 · GTR+R4 | 7.24 | reject | 83268 |
| Yeast protein 22 × 654 · LG+G4 | 0.00 | same-primary | 0 |
| Yeast protein 22 × 654 · LG+R4 | 0.00 | same-primary | 0 |
| DNA 25 × 2,895 · GTR+R4 | 18.14 | reject | 69162 |
| Protein 21 × 470 · LG+G4 | -0.00 | same-primary | 0 |
| Protein 21 × 470 · LG+R4 | -0.00 | same-primary | 0 |

### Native 10,000-evaluation sensitivity check

This block runs once, with ten rounds per topology search. Cells
use the same wall time, score delta and exit convention as above.

| Condition | SPR radius 4 | Earlier topology | Top-eight NNI | Ordinary seed | Screened seed |
|---|---:|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 1.65 (partial) | 1.63 / -0.0548 (partial) | 1.64 / +0.0003 (partial) | 1.66 (partial) | 1.66 / +0.0000 (partial) |
| DNA 56 × 766 · GTR+G4 | 0.40 (partial) | 0.43 / -0.0340 (partial) | 0.41 / -0.0000 (partial) | 0.41 (partial) | 0.41 / +0.0000 (partial) |
| DNA 56 × 766 · GTR+R4 | 0.82 (partial) | 0.53 / +5.1968 (partial) | 0.84 / -0.0000 (partial) | 0.83 (partial) | 0.84 / +0.0000 (partial) |
| Yeast protein 22 × 654 · LG+G4 | 8.01 (partial) | 9.53 / +0.7190 (partial) | 8.09 / +0.0010 (partial) | 8.12 (partial) | 8.11 / +0.0000 (partial) |
| Yeast protein 22 × 654 · LG+R4 | 11.44 (partial) | 13.74 / -3.0605 (partial) | 11.26 / +0.0010 (partial) | 11.31 (partial) | 11.42 / +0.0000 (partial) |
| DNA 25 × 2,895 · GTR+R4 | 1.54 (partial) | 1.26 / -5.1016 (partial) | 1.53 / -3.0353 (partial) | 1.55 (partial) | 1.55 / +0.0000 (partial) |
| Protein 21 × 470 · LG+G4 | 7.17 (partial) | 8.87 / +0.9842 (partial) | 7.16 / +0.0016 (partial) | 7.11 (partial) | 7.17 / +0.0000 (partial) |
| Protein 21 × 470 · LG+R4 | 9.04 (partial) | 13.66 / +0.1191 (partial) | 9.04 / -0.6508 (partial) | 9.03 (partial) | 9.03 / +0.0000 (partial) |

### Completion and memory

| Block | Method | Complete | Partial | Timeout | Failed | Missing | Median peak MiB (complete) |
|---|---:|---:|---:|---:|---:|---:|---:|
| High budget | SPR radius 4 | 16 | 0 | 0 | 0 | 0 | 55.14 |
| High budget | Earlier topology | 16 | 0 | 0 | 0 | 0 | 55.02 |
| High budget | Top-eight NNI | 16 | 0 | 0 | 0 | 0 | 55.42 |
| High budget | Ordinary seed | 16 | 0 | 0 | 0 | 0 | 52.23 |
| High budget | Screened seed | 12 | 0 | 4 | 0 | 0 | 43.05 |
| High budget | IQ-TREE | 16 | 0 | 0 | 0 | 0 | 17.05 |
| 10,000 evaluations | SPR radius 4 | 0 | 8 | 0 | 0 | 0 | — |
| 10,000 evaluations | Earlier topology | 0 | 8 | 0 | 0 | 0 | — |
| 10,000 evaluations | Top-eight NNI | 0 | 8 | 0 | 0 | 0 | — |
| 10,000 evaluations | Ordinary seed | 0 | 8 | 0 | 0 | 0 | — |
| 10,000 evaluations | Screened seed | 0 | 8 | 0 | 0 | 0 | — |

## Interpretation

The earlier-topology prototype reduced the evaluation count at the first
accepted move in all seven cases with a topology change. Its median
first-move wall ratio was 0.876 and its median completion ratio was
1.099. DNA 25 with GTR+R4 was the only faster completed case. The
reserved final fit used 1,249 or 1,250 evaluations per run in the
10,000-evaluation block. The final likelihood changes in that block
ranged from −5.10 to +5.20 nat relative to ordinary SPR4.

Top-eight NNI was faster in both blocks for four of eight cases. The two
protein LG+G4 cases retained their final likelihood and reduced median
wall time by 24% and 27%. The 56-sequence GTR cases needed more wall time.
The largest absolute final difference across all high-budget cases was
0.00237 nat. The 10,000-evaluation block lost 3.04 nat on the 25-sequence
GTR+R4 input and 0.65 nat on the 21-sequence LG+R4 input.

The short screening pilot passed two yeast seeds into full continuation.
Both conditions timed out in both blocks. The ordinary two-round pilot
returned the primary topology in those same cases and skipped
continuation. The 56-sequence GTR+G4 case reduced seed-related work
from 114,372 to 13,000 evaluations and preserved its final likelihood.
The retrospective two-round gate rejects three recorded DNA probes
and would have avoided their continuation. Those results are decisions
replayed from complete ordinary runs. The tight cap was exhausted by
primary search for every seed-on and screened-seed run.

The 116 exported native fits reproduced their score in independent
fixed-state IQ-TREE replay within 0.000064 nat. All 46 high-budget
case-arm pairs with two saved trees matched final likelihood and
unrooted topology across the repetitions.
