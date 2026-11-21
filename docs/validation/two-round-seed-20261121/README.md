# Two-round screening of the additional sequence start

The study uses sequence-only radius-four SPR and the ordinary additional
sequence start in every native arm. The gate keeps the ordinary two-round
NNI probe with its cap of 10,000 evaluations. If a distinct probe finishes
more than 1 nat below the primary fit, the gate rejects its full SPR
continuation. A retained continuation uses the ordinary starting tree,
model and remaining budget. A better probe can still improve the incumbent.
On LG+G4, a factorial comparison switches the gate and the top-eight
five-edge NNI refinement on independently. The refinement applies during
primary SPR and full continuation. Seed generation and the two-round probe
use the ordinary search in all four arms.

The first eight conditions are the preceding SPR4 benchmark. Five further
conditions use four alignments selected before fitting. They comprise both
GTR models on the remaining five-taxon corax DNA alignment, GTR+R4 on
the archived 13-taxon grass-A alignment, and LG+G4 on the other two corax
protein alignments. One protein panel uses 32 evenly spaced taxa from
78 and all 319 sites. The other uses all 21 taxa and 420 sites. Each
method receives the same terminal-rooted NJ and alignment. IQ-TREE 3.1.4
uses ML nucleotide frequencies with GTR. All invocations use one thread.
The two high-budget blocks use the same seeds, reversed dispatch order
and a 90-second wall ceiling, with one million native evaluations and
50 rounds per topology-search stage. A separate 10,000-evaluation,
ten-round native block probes the effect under a tight budget.

The DNA sensitivity experiment resamples aligned columns with replacement
and recomputes the common NJ on each resample. It pairs the ordinary and
gated searches on six resampled alignments, under GTR+G4 and GTR+R4.
These resamples share their two source alignments with the original suite.
Each sensitivity condition runs once. Timing uses a shared Apple M2 Max
and includes startup, final score verification and output. The reported
median for empirical conditions uses the two timed blocks. Different
methods can consume different amounts of their common wall allowance.

After the first ordinary 32-protein run expired during full continuation,
a supplementary run of all four native arms on that alignment was
registered with a common 240-second ceiling. Each arm ran once.

[Main protocol](protocol.json) · [Resampling protocol](resampling-protocol.json) ·
[Extended run protocol](extended-protocol.json) · [Loss confirmation protocol](loss-repeat-protocol.json) · [Experimental source patch](research.patch) ·
[Measurements and input records](diagnostics.json.gz) · [Standing audit](standing-audit.json)

The measurements use the 0.1.39-dev research snapshot. The patch uses the
0.1.41-dev version string in one unchanged context line to apply to the
current worktree. When applying to the measured snapshot, substitute
0.1.39-dev in that context line. The diagnostics include the measured
executable hashes.

## Findings

The two-round gate saved 96,995 evaluations on dna56-g4, 83,268 on dna56-r4
and 69,162 on dna25-r4. The largest final score loss across the 12 empirical
conditions where the ordinary and gated searches both completed, including the
extended aa32-g4 run, was 0.000020 nat. Both yeast models completed in both
90-second blocks. Tightening the primary budget to 10,000 evaluations left
no opportunity to try the extra start on any of the 13 conditions.

In the 12 DNA resampling conditions, the gate skipped eight continuations and
saved 696,866 evaluations. The median paired wall-time ratio was 0.684. One
skipped start on dna25-b402-r4 finished the probe 12.73982 nat behind the
primary and ultimately improved the ordinary score by 0.15869 nat. Repeating
both fits reproduced the scores of -15282.52404 (ordinary, 17.47 s) and
-15282.68273 (gate, 12.61 s). A cutoff of 10 nat would still drop this start.
The cutoff table below replays the same completed runs. Choosing a new cutoff
from these data would require an independent validation set.

The top-eight refinement accelerated both original LG+G4 cases. On aa21b-g4
it increased wall time from 67.36 to 76.48 seconds on its own and to 75.66
seconds with the gate. On aa32-g4 the extended fit took 90.56 seconds with
ordinary SPR4, 59.50 with the gate alone and 99.83 with the refinement alone.
These results support keeping ordinary seeded SPR4 as the accuracy-oriented
reference and retaining the gate as a speed-oriented experimental option.
The original two timing blocks repeat the same search seed. The resampled
columns come from two alignments and cannot estimate the loss rate across
independent families.

Four focused Release CTests passed. IQ-TREE fixed-tree, fixed-parameter
rescoring agreed with all 128 emitted native fits within 0.000064 nat.
The independent IQ-TREE searches are reported separately below.

## Empirical conditions

Wall seconds include startup and output. Each likelihood difference is in nat relative to the ordinary seeded SPR4 fit. A timeout has no exported final score.

| Case | Ordinary s | Gate s / Δℓ | Top-eight s / Δℓ | Combined s / Δℓ | IQ-TREE s | Gate decision | Saved evaluations |
|---|---:|---:|---:|---:|---:|---|---:|
| example-g4 | 10.77 | 10.97 / +0.00000 | — | — | 3.80 | no continuation | 0 |
| dna56-g4 | 9.89 | 5.39 / +0.00000 | — | — | 14.49 | reject | 96995 |
| dna56-r4 | 9.75 | 5.44 / -0.00002 | — | — | 31.90 | reject | 83268 |
| yeast-g4 | 57.88 | 57.78 / +0.00000 | 49.58 / +0.00000 | 49.43 / +0.00000 | 29.75 | same primary | 0 |
| yeast-r4 | 69.94 | 70.70 / +0.00000 | — | — | 31.45 | same primary | 0 |
| dna25-r4 | 30.07 | 21.83 / +0.00000 | — | — | 9.20 | reject | 69162 |
| aa21-g4 | 39.85 | 39.93 / +0.00000 | 30.78 / +0.00000 | 31.26 / +0.00000 | 20.05 | same primary | 0 |
| aa21-r4 | 45.32 | 44.75 / +0.00000 | — | — | 22.01 | same primary | 0 |
| dna5-g4 | 0.33 | 0.64 / +0.00000 | — | — | 0.11 | no continuation | 0 |
| dna5-r4 | 1.59 (partial, partial) | 1.59 / +0.00000 (partial, partial) | — | — | 0.19 | primary cap | 0 |
| grass-r4 | 2.13 | 2.13 / +0.00000 | — | — | 2.88 | no continuation | 0 |
| aa21b-g4 | 67.36 | 67.26 / +0.00000 | 76.48 / -0.00000 | 75.66 / -0.00000 | 19.03 | continue | 0 |
| aa32-g4 | 90.04 (timeout, timeout) | 61.21 / — | 90.05 / — (timeout, timeout) | 61.33 / — | 32.58 | — | — |

## Column resampling sensitivity

Wall seconds include startup and output. Each likelihood difference is in nat relative to the ordinary seeded SPR4 fit. A timeout has no exported final score.

| Case | Ordinary s | Gate s / Δℓ | Top-eight s / Δℓ | Combined s / Δℓ | IQ-TREE s | Gate decision | Saved evaluations |
|---|---:|---:|---:|---:|---:|---|---:|
| dna56-b401-g4 | 6.83 | 3.90 / -0.00000 | — | — | — | reject | 88794 |
| dna56-b401-r4 | 7.59 | 7.57 / +0.00000 | — | — | — | continue | 0 |
| dna56-b402-g4 | 5.41 | 3.73 / +0.00000 | — | — | — | reject | 58122 |
| dna56-b402-r4 | 3.86 | 3.86 / +0.00000 | — | — | — | continue | 0 |
| dna56-b403-g4 | 5.91 | 5.87 / +0.00000 | — | — | — | continue | 0 |
| dna56-b403-r4 | 5.67 | 5.69 / +0.00000 | — | — | — | continue | 0 |
| dna25-b401-g4 | 15.40 | 8.71 / +0.00000 | — | — | — | reject | 95011 |
| dna25-b401-r4 | 19.70 | 13.36 / +0.00000 | — | — | — | reject | 75191 |
| dna25-b402-g4 | 10.76 | 6.31 / +0.00000 | — | — | — | reject | 63598 |
| dna25-b402-r4 | 17.72 | 12.69 / -0.15869 | — | — | — | reject | 66581 |
| dna25-b403-g4 | 24.75 | 12.92 / +0.00000 | — | — | — | reject | 160753 |
| dna25-b403-r4 | 19.40 | 11.77 / +0.00000 | — | — | — | reject | 88816 |

## Native 10,000-evaluation block

All likelihood differences are relative to ordinary seeded SPR4.

| Case | Ordinary status | Gate Δℓ | Combined Δℓ |
|---|---|---:|---:|
| example-g4 | partial | +0.00000 (partial) | — |
| dna56-g4 | partial | +0.00000 (partial) | — |
| dna56-r4 | partial | +0.00000 (partial) | — |
| yeast-g4 | partial | +0.00000 (partial) | +0.00101 (partial) |
| yeast-r4 | partial | +0.00000 (partial) | — |
| dna25-r4 | partial | +0.00000 (partial) | — |
| aa21-g4 | partial | +0.00000 (partial) | +0.00163 (partial) |
| aa21-r4 | partial | +0.00000 (partial) | — |
| dna5-g4 | partial | +0.00000 (partial) | — |
| dna5-r4 | partial | +0.00000 (partial) | — |
| grass-r4 | partial | +0.00000 (partial) | — |
| aa21b-g4 | partial | +0.00000 (partial) | +0.00295 (partial) |
| aa32-g4 | partial | +0.00000 (partial) | -0.00001 (partial) |


## Independent IQ-TREE searches

The score difference is gated aioi minus IQ-TREE in nat. The table gives the first timed block. IQ-TREE search scores are reported to four decimal places, so differences near the final digit have limited resolution.

| Case | aioi status | Gated aioi log likelihood | IQ-TREE log likelihood | Difference |
|---|---|---:|---:|---:|
| example-g4 | complete | -21150.1674 | -21150.2012 | +0.0338 |
| dna56-g4 | complete | -2841.2197 | -2840.8354 | -0.3843 |
| dna56-r4 | complete | -2840.1563 | -2839.6255 | -0.5308 |
| yeast-g4 | complete | -17471.1290 | -17471.1298 | +0.0008 |
| yeast-r4 | complete | -17456.0846 | -17456.0858 | +0.0012 |
| dna25-r4 | complete | -15590.3537 | -15596.6385 | +6.2848 |
| aa21-g4 | complete | -9425.3128 | -9425.3129 | +0.0001 |
| aa21-r4 | complete | -9418.4369 | -9418.5550 | +0.1181 |
| dna5-g4 | complete | -5836.4920 | -5836.4945 | +0.0025 |
| dna5-r4 | partial | -5834.5325 | -5836.1556 | +1.6231 |
| grass-r4 | complete | -7189.4154 | -7189.7557 | +0.3403 |
| aa21b-g4 | complete | -8615.8022 | -8615.8022 | +0.0000 |
| aa32-g4 | complete | -13013.7064 | -13013.1484 | -0.5580 |

## Extended 32-protein comparison

One timed fit per arm under a 240-second wall limit.

| Arm | Status | Wall s | CPU s | Peak MiB | Final log likelihood | Gate decision |
|---|---|---:|---:|---:|---:|---|
| combined | complete | 61.32 | 61.22 | 74.88 | -13013.70640 | reject |
| gate | complete | 59.50 | 59.46 | 75.08 | -13013.70640 | reject |
| ordinary | complete | 90.56 | 90.43 | 75.08 | -13013.70640 | — |
| top8 | complete | 99.83 | 99.77 | 74.92 | -13013.70640 | — |

## Output inventory

The high-budget empirical block includes both repeats. A partial result is an exported fit at the native limit.

| Study | Arm | Complete | Partial | Timeout | Failed | Missing |
|---|---|---:|---:|---:|---:|---:|
| empirical | ordinary | 22 | 2 | 2 | 0 | 0 |
| empirical | gate | 24 | 2 | 0 | 0 | 0 |
| empirical | top8 | 6 | 0 | 2 | 0 | 0 |
| empirical | combined | 8 | 0 | 0 | 0 | 0 |
| empirical | iqtree | 26 | 0 | 0 | 0 | 0 |
| 10,000 evaluations | ordinary | 0 | 13 | 0 | 0 | 0 |
| 10,000 evaluations | gate | 0 | 13 | 0 | 0 | 0 |
| 10,000 evaluations | top8 | 0 | 4 | 0 | 0 | 0 |
| 10,000 evaluations | combined | 0 | 4 | 0 | 0 | 0 |
| resampling | ordinary | 12 | 0 | 0 | 0 | 0 |
| resampling | gate | 12 | 0 | 0 | 0 | 0 |
| extended | ordinary | 1 | 0 | 0 | 0 | 0 |
| extended | gate | 1 | 0 | 0 | 0 | 0 |
| extended | top8 | 1 | 0 | 0 | 0 | 0 |
| extended | combined | 1 | 0 | 0 | 0 | 0 |
| loss_repeat | ordinary | 1 | 0 | 0 | 0 | 0 |
| loss_repeat | gate | 1 | 0 | 0 | 0 | 0 |

## Sensitivity to the likelihood cutoff

Retrospective replay on completed ordinary high-budget runs, using one run per condition. The 32-protein result uses the longer follow-up if complete. Saved evaluations are the actual full-continuation evaluations in those rejected starts. A material loss exceeds 0.1 nat.

| Set | Available complete ordinary fits | Cutoff in nat | Continuations skipped | Evaluations saved | Cases losing >0.1 nat | Largest loss in nat |
|---|---:|---:|---:|---:|---:|---:|
| empirical | 12 | 0.5 | 4 | 291741 | 0 | 0.00002 |
| empirical | 12 | 1 | 4 | 291741 | 0 | 0.00002 |
| empirical | 12 | 2 | 3 | 249425 | 0 | 0.00002 |
| empirical | 12 | 5 | 3 | 249425 | 0 | 0.00002 |
| empirical | 12 | 10 | 1 | 69162 | 0 | 0.00000 |
| empirical | 12 | 15 | 1 | 69162 | 0 | 0.00000 |
| resampling | 12 | 0.5 | 9 | 764909 | 1 | 0.15869 |
| resampling | 12 | 1 | 8 | 696866 | 1 | 0.15869 |
| resampling | 12 | 2 | 7 | 608072 | 1 | 0.15869 |
| resampling | 12 | 5 | 6 | 549950 | 1 | 0.15869 |
| resampling | 12 | 10 | 6 | 549950 | 1 | 0.15869 |
| resampling | 12 | 15 | 4 | 419771 | 0 | 0.00000 |
