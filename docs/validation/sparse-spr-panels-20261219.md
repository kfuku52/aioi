# Wider batches for sparse SPR placements

## What changes

The [lossless SPR screen](sparse-lossless-spr-20261219.md) often
leaves fewer than one placement per thousand for sequence scoring.
A sparse batch on a tree of at least 8,192 tips can now cover up to
2,097,152 proposals and 128 cuts with survivors. Previously the limits
were 262,144 and 32. Scoring more surviving placements together avoids
rebuilding the same immutable site projections. No buffer is reserved
for eliminated candidates. The existing check every 1,024 placements
still sends dense workloads back to the ordinary scorer.

## Shirokane, December 19, 2026

Use the [transferred endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with `--max-evaluations 16020000 --max-wall-seconds 2700`. Simulation B
has 10,000 tips from 1,000 species with 768 nt or 256 amino acids.
GTR+R4 and LG+R4 parameters, root, branch lengths and DTLX rates were
fixed, including positive η and zero transfer and loss. The search
included NNI followed by an unrestricted SPR scan, with one round
allowed. The 16,000,003 SPR evaluations include every rejected position.
The timing counter for cursor advances also counts the feasibility
probe. It is not the evaluation count.

Build 136512181 used GCC 13.2.0 Release and passed 79/79 native tests.
A is the earlier sparse version from build 136510460, SHA-256 prefix
`355433b88fa01af2`. B changes only the two limits, binary
`b75a7a15cbd78d1a`. Both are aioi 0.1.57-dev. The independent η = 0
changes in the integrated build do not apply to these scans.
Each pair ran serially on the same eight Neoverse-N1 cores. Other
cores estimates competing work on the eight assigned cores. Speed
ratio divides A wall time by B wall time.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Zero-probability moves |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136512182.1 | B DNA | Fixed | AB | 56.56 → 23.55 | 265.51 → 52.96 | 2455.62 → 2469.06 | 0.29 → 0.92 | 2.402× | 15984633 |
| 136512182.2 | B DNA | Fixed | BA | 70.34 → 25.97 | 277.34 → 57.16 | 2455.81 → 2469.06 | 0.43 → 1.47 | 2.709× | 15984633 |
| 136512183.3 | B AA | Fixed | BA | 159.18 → 46.67 | 531.93 → 112.95 | 4606.69 → 4622.44 | 1.28 → 0.93 | 3.411× | 15984641 |
| 136512183.4 | B AA | Fixed | AB | 159.76 → 48.69 | 540.77 → 114.18 | 4606.31 → 4622.69 | 3.07 → 3.31 | 3.281× | 15984641 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,064.761406 | -23,357.087538 | -1,304,421.848944 | 2 | 76 |

All eight arms reached their evaluation ceiling. No run was missing,
failed or timed out. Every pair returned identical component scores,
fitted state, branch lengths, tree and search trace. Pairwise RF was
zero. Repeating each score independently over all sites agreed within
1.17 × 10⁻⁹. The integrated Apple M2 Max Release build repeated both
endpoints at the same evaluation count with identical output.

Midpoint scoring fell from 38.50–51.75 s to 6.05–7.64 s on DNA and
from 130.66–133.01 s to 18.97–20.28 s on protein. Whole-command
speed ratios were 2.40–2.71× and 3.28–3.41×. Peak RSS increased by
at most 16.4 MiB. These are partial searches at fixed parameters.

## Longer checks

Separate runs allow 100,000 rounds, 10¹² evaluations and 28,800 s to
test the ordinary stopping condition at fixed parameters. At 20:24 JST
jobs 136511028.1 and 136511029.2 (A), 136513164.1 and 136513166.2 (B)
were running on separate hosts. They supply no paired timing evidence.
