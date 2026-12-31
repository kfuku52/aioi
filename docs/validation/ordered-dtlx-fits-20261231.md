# Ordered DTLX scoring and compact FreeRate fitting

31 December 2026 JST · aioi 0.1.77-dev through `927aff86` · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## What the comparisons measure

The 10,000-tip trials use [Mosaic and Skew](combined-10k-paths-20261230.md),
two simulated histories on 1,000 species. Each has DNA with 1,536 columns
under GTR+R4 and protein with 768 columns under LG+R4. They start from
the saved deep trees and parameters. The normal stops below use
[Triphyophyllum orthogroups](triphy-first-round-20261230.md) instead.
Each pair runs in sequence on eight pinned Shirokane cores, GCC 13.2
Release. Times are sums over matched pairs. Peak RSS is the largest
individual process peak. Other jobs can run on the same node. Each row has
its own baseline. Percent changes cannot be compounded across tables.

For each search pair we checked the output archive and recorded member
hashes, compared scores, trees, trace and evaluation counts, and checked
the fitted parameters for CLI pairs. Every pair below agreed, with RF
between outputs zero. These comparisons test preservation of the fitted
result. They do not establish the true history. All denominators below
are complete with zero unexpected failures, timeouts or missing arms.

## Placement scores

`19fa04e1` limits radius-four scratch to affected paths. `991b9fd9`
checks compact x86 forward graft solutions against the original residual.
`953b8a80` reuses outside messages after a matching pair rejoins the
reference subtree. `fe13473c` guards the LG sequence screen.
`9ad21ee2` permits a shared shift only inside the paired log-ratio
bounds. All have fallback paths.

The first two rows compare source trees `0ee097b31cc` and `3ce03c27ea0`.
The last two isolate the shift change on the latter tree against
`728b4ee6d9a`. They measure the reconciliation kernel, excluding setup.
Shirokane jobs 137667378, 137669002 and 137669636 used the same target
order and two repetitions per input.

| Change and scope | Scores per arm | Kernel seconds A → B | Largest absolute log-score difference |
| --- | ---: | ---: | ---: |
| First four changes, radius four | 416,000 | 42.888 → 31.108 | 7.28e-12 |
| First four, unrestricted | 7,680,000 | 290.009 → 125.987 | 1.46e-11 |
| Shift, unrestricted | 7,680,000 | 125.818 → 95.434 | 9.83e-11 |
| Shift, late unrestricted | 9,876,536 | 135.031 → 55.502 | 1.02e-10 |

The radius-four window covered the first 52,000 scores at η = 0.2.
Unrestricted windows took 320,000 each at offsets 0, 123,456,789 and
301,989,888 with η = 0.2, 0.02 and 0.83 respectively. The late window
took 1,234,567 scores beginning at 391,900,000 and η = 0.83.
The table rounds differences up. The shift test constrains the local
projection. It does not impose a universal bound on the final log score.

## Full root enumeration followed by NNI

This driver used the search library for one round, 19,997 root positions,
automatic η and NNI without branch fitting. All arms reached the round
limit. The initial η and penalty pairs were (0.2, 0), (0.02, 1.75)
and (0.83, 0.625). The first row pools all three. The second uses the
first two. The third uses the last one.

| Comparison | Pairs | Wall seconds A → B | CPU seconds A → B | Max GiB A → B | Job IDs |
| --- | ---: | ---: | ---: | ---: | --- |
| Positive X1 NNI reuse, `f0aade5e` | 12 | 3,819.46 → 1,582.58 | 10,355.4 → 8,138.0 | 7.220 → 7.218 | 137668148, 137668525, 137668837 |
| Shared Brent probes on top, `2d670147` | 8 | 1,028.07 → 494.07 | 5,370.0 → 2,712.3 | 7.219 → 7.219 | 137671901, 137672102 |
| `fe13473c` to integrated `6e493f0e` | 4 | 1,251.32 → 255.58 | 3,451.8 → 1,384.2 | 7.218 → 7.218 | 137673056 |

The last row saved 79.6% of elapsed time in this phase. It excludes SPR,
model fitting and event output. The root trials share work on eligible
directions and retain the original order and evaluation charges.

## Evaluation-limited CLI fits at 10,000 tips

Each row uses unrestricted SPR, no staging, no traceback and no SPR or NNI
batching. All 44 pairs returned partial fits at the intended evaluation
limits. The 1.45M and 13.2M runs had external limits of 2,800 s and
4,500 s per fit, respectively. The supplied FreeRate parameters were refitted in ML mode.

| Change | Pairs faster / total | Wall seconds A → B | CPU reduction | Max GiB A → B | Job IDs |
| --- | ---: | ---: | ---: | ---: | --- |
| First four changes | 4/4 | 345.54 → 187.33 | 59.28% | 20.471 → 32.281 | 137667379 |
| Shift alone | 18/20 | 2,353.72 → 2,200.07 | 9.82% | 32.350 → 32.317 | 137669084, 137669085, 137669289, 137669590, 137669254 |
| Profiled η-zero screen, `7acaaff7` | 8/8 | 3,797.07 → 2,616.51 | 47.10% | 26.270 → 26.272 | 137669167, 137669736 |
| Paired warm fits, `26a3920e` | 8/8 | 2,509.50 → 2,341.03 | −0.40% | 26.223 → 26.221 | 137671365, 137671847 |
| Four-worker DNA projection, `927aff86` | 4/4 | 904.86 → 804.72 | 20.32% | 11.572 → 11.573 | 137673438, 137673685 |

The first row held the root and parameters fixed at η = 0.2 for 1.2M
evaluations. Shift tests added repeats at 6.6M with η = 0.02 and ML
at 2.8M with η = 0.83. Automatic profiling used all roots with 13.2M
and 22.5M evaluations, the latter with X penalty 1.75. The last two
rows used ML at 1.45M with fixed root and η = 0.2 and at 13.2M with
all roots and automatic η. Only the last row is DNA-only.

The respective source tree pairs after the first row were
`3ce03c27ea0` → `728b4ee6d9a`, `3ce03c27ea0` → `b6de3de1d28`,
`cbfaaf6a250` → `a174fa0de36` and `e8f013b0fc7` → `73bbfd626d1`.
The paired fit runs independent four-worker trials side by side.
It reduced elapsed time while consuming slightly more CPU.
The final row extends the ordered projection to a full postorder on
a single band.

## Empirical ML fits

The DNA panel covers OG numbers 35, 38, 43, 42, 65, 50, 67, 56, 57 and
68 with 400–600 tips. The zero-transfer subset is 35, 43, 67 and 57.
These use the original starts, seed zero, all roots, radius-four adaptive
staging followed by unrestricted SPR, batching and Viterbi traceback.
At fixed η = 0.2 and eight rounds, both run orders retained the same
fit. The positive-transfer change `0a851f67` took 1,250.57 → 1,139.43 s
over 20 pairs (17 faster, jobs 137669800 and 137670113). Six families
activated the new guard. The zero-transfer extension `6e493f0e`
took 592.78 → 546.29 s over eight subset pairs (six faster, jobs
137671881 and 137672010). All 28 pairs were partial at the round limit.

For normal stops we used screened sequence seeds, automatic η,
SPR stop gain 1, a 100,000-round ceiling, a 10¹² evaluation ceiling
and a 30,000 s external wall limit per arm. All 23 pairs reached
a native stopping condition. The rows use different baselines.

| Isolated change and families | Faster / pairs | Wall seconds A → B | Max GiB A → B | Job |
| --- | ---: | ---: | ---: | ---: |
| Paired fits `62c84492`, DNA and LG, 35, 42, 68 | 4/6 | 5,000.10 → 4,847.90 | 1.870 → 1.870 | 137668190 |
| Same change, LG, 35, 38, 42 | 2/3 | 3,291.98 → 3,316.75 | 1.883 → 1.886 | 137670518 |
| Positive-transfer guard, DNA panel | 6/10 | 5,529.30 → 5,474.39 | 2.119 → 2.119 | 137670186 |
| Zero-transfer extension, DNA subset | 3/4 | 1,932.10 → 1,919.38 | 1.636 → 1.567 | 137672338 |

The paired-fit baseline was `0ee097b31cc` against `7e100df6ae7`.
The guard comparisons used `3ce03c27ea0` → `6e99249b759` and then
`6e99249b759` → `8429a9c576c`. The normal-stop guard comparisons
reduced CPU by 5.03% and 9.09% respectively. The corresponding wall
changes were just 0.99% and 0.66%. Short trials overstate the benefit
for these families. Some LG fits took longer.
