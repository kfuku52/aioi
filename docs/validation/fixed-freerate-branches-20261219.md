# Branch fitting with a fixed FreeRate substitution model

## Eligibility

An SPR scan scores rearrangements against the source tree with its
current branch lengths. Fitting branches before or after that scan
does not change the lengths used within the batch. The earlier gate
required fitted FreeRate parameters or disabled branch optimization.
It sent fixed FreeRate models with branch fitting back to individual
placement scoring.

With 4,096–10,000 tips, the same four-category FreeRate eligibility
checks apply whether branches are fitted or fixed. The full alignment
must fit in the pattern workspace, the tree must be binary and no
explicit memory budget can be active. All downstream restrictions
on the model, number of workers, radius, rechecking and ranking still
apply. A native test at 4,096 tips compares one and eight workers
with and without a branch fit. It checks branch updates, both scores,
evaluations, topology proposal count and the stopping reason.

## Shirokane, December 19, 2026

The [Simulation B endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
use 10,000 tips and 1,000 species, 768 nt with GTR+R4 or 256 amino
acids with LG+R4. Override `--branch-optimization on`,
`--max-evaluations 500000` and `--max-wall-seconds 4400`.
The root, substitution parameters, DTL rates and positive η are
fixed. The run includes branch optimization, NNI and the beginning
of an unrestricted SPR pass. Zero transfer and loss allow the
[lossless screen](sparse-lossless-spr-20261219.md).

Build 136513472 used GCC 13.2.0 Release, aioi 0.1.57-dev and passed
79/79 native tests. A was `3a046f6f` (binary `5973e23faf7589d1`).
B changed only the eligibility gate (`e1482c67ae0789a0`). Each pair ran
serially on the same eight physical Neoverse-N1 cores. Other cores
estimates competing work on the assigned cores. Speed ratio divides
A wall time by B wall time.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B sequence scores avoided |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136513473.1 | B DNA | Fixed | AB | 596.38 → 34.41 | 615.30 → 39.87 | 1394.56 → 1711.94 | 0.97 → 1.82 | 17.332× | 174231 |
| 136513473.2 | B DNA | Fixed | BA | 596.39 → 37.21 | 619.48 → 42.92 | 1394.31 → 1710.56 | 2.14 → 2.09 | 16.028× | 174231 |
| 136513474.3 | B AA | Fixed | BA | 2291.66 → 56.00 | 2372.97 → 78.10 | 2046.56 → 3138.25 | 2.99 → 1.34 | 40.922× | 252931 |
| 136513474.4 | B AA | Fixed | AB | 4240.13 → 102.67 | 2370.88 → 77.63 | 2046.56 → 3137.06 | 3.69 → 3.76 | 41.299× | 252931 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160993 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832204 | 2 | 76 |

All eight arms stopped at the evaluation cap. No run timed out,
failed or was missing. Trees including lengths, fitted states, scores
and search traces were identical within pairs. Each had RF 0. All
independent full-site replays agreed to within 4 × 10⁻⁹.

Wall speed ratios were 16.03–17.33× for DNA and 40.92–41.30× for protein.
Inclusive `native_prepare` time fell from 523.07–524.47 to
1.13–1.16 s on DNA and from 2211.41–4109.69 to 4.18–8.00 s
on protein. These ratios apply to this capped test. Fitting all model
parameters already enabled batching, and complete searches can spend
more time in candidate refinement and later rounds.

The integrated Apple M2 Max Release build also includes the
[sparse site cache](sparse-projections-20261219.md). At the same
500,000 evaluations, branch lengths, tree, scores, model and ordered
search trace matched both the old build and the candidate on the two
inputs. Other work was active on this host.
