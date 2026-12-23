# Does recurrent conversion reduce false X1 calls?

Phase 1 development benchmark, 23 December 2026 · [Recorded plan](../../benchmarks/generax/xc_factorial_20261223.json) · [Cell and scope results](xc-factorial-20261223.csv)

**Yes, on average in this synthetic panel.** With one partial conversion and no X, adding C to DTLX reduced false X blocks from **101 to 9** across 128 families. With both events planted, correct X calls increased from **65 to 110 of 128**, even as total X calls fell from 155 to 117. Mean unrooted and rooted Robinson–Foulds (RF) distances both improved. Four true X matches were lost and five unrooted trees got worse in the joint cell.

Some of the effect of conversion remained even with C enabled. On the X-positive backgrounds, DTLXC recovered 115 true X events without a planted tract and 110 with one. Exact rooted trees fell from 112 to 107. This experiment cannot establish preservation of every family or comparable power on real data.

## Paired effects

Each row compares DTLXC minus DTLX on the same 128 backgrounds. X and C in the first two columns indicate **planted** events. RF is raw split or clade symmetric difference to the observable background genealogy G before copying. Intervals are descriptive 95% bootstrap percentiles from 10,000 paired resamples within the two planned tract scopes. Counts give the signs of individual differences. Lower is better except for recall.

| X | C | Outcome | Mean change [interval] | Lower / tied / higher |
|---:|---:|---|---:|---:|
| 0 | 0 | False X per family | −0.016 [−0.039, 0] | 2 / 126 / 0 |
| 0 | 1 | False X per family | −0.719 [−0.813, −0.633] | 88 / 39 / 1 |
| 1 | 0 | X recall | 0 [0, 0] | 0 / 128 / 0 |
| 1 | 1 | X recall | +0.352 [+0.258, +0.445] | 4 / 75 / 49 |
| 1 | 1 | False X per family | −0.648 [−0.734, −0.563] | 82 / 45 / 1 |
| 0 | 1 | Unrooted RF | −1.344 [−1.563, −1.125] | 75 / 51 / 2 |
| 0 | 1 | Rooted RF | −2.125 [−2.438, −1.813] | 91 / 36 / 1 |
| 1 | 1 | Unrooted RF | −1.031 [−1.266, −0.797] | 63 / 60 / 5 |
| 1 | 1 | Rooted RF | −1.922 [−2.234, −1.609] | 86 / 39 / 3 |

Subtracting the paired C-absent effect from the C-present effect gave −0.703 [−0.797, −0.609] false X per X-null family and +0.352 [+0.258, +0.445] recall in X-positive families. The corresponding unrooted / rooted RF differences of differences were −1.328 / −2.094 at X=0 and −1.031 / −1.906 at X=1. No equivalence margin or multiple testing correction was used. A degenerate interval means all observed paired differences were identical.

## Event recovery

The primary X calls come from one representative Viterbi derivation. The decoder partially marginalizes side histories. It gives neither a full-history MAP estimate nor marginal support. A hit requires **all four gene sets** to match the planted block exactly, in order, ignoring order within sets. These are the union, latent joined pair, observable joined pair and remaining observable sister. At most one call can match. A different resolution at the same node gives a false positive and a miss. Precision uses all calls, recall all planted events. A zero denominator gives NA.

| X | C | Arm | Families calling X | TP / FP / FN | Precision | Recall | Mean posterior X |
|---:|---:|---|---:|---:|---:|---:|---:|
| 0 | 0 | DTLX | 8 | 0 / 9 / 0 | 0 | NA | 0.069 |
| 0 | 0 | DTLXC | 6 | 0 / 7 / 0 | 0 | NA | 0.054 |
| 0 | 1 | DTLX | 95 | 0 / 101 / 0 | 0 | NA | 0.792 |
| 0 | 1 | DTLXC | 8 | 0 / 9 / 0 | 0 | NA | 0.069 |
| 1 | 0 | DTLX | 115 | 115 / 4 / 13 | 0.966 | 0.898 | 0.926 |
| 1 | 0 | DTLXC | 115 | 115 / 3 / 13 | 0.975 | 0.898 | 0.923 |
| 1 | 1 | DTLX | 123 | 65 / 90 / 63 | 0.419 | 0.508 | 1.241 |
| 1 | 1 | DTLXC | 114 | 110 / 7 / 18 | 0.940 | 0.859 | 0.911 |

The last column averages sampled history counts from 1,024 draws per fit conditional on the returned rooted tree and fixed parameters. Secondary observable X calls at the native 0.35 support threshold gave the same counts here except for DTLX with both events (66 TP, 90 FP, 62 FN). Sampling error matters near the threshold. DTL and DTLC had zero X blocks, sampled calls and posterior counts throughout by construction. Both missed every planted X. C affects X indirectly through the selected tree.

Among the 64 terminal backgrounds with X absent, false X fell from 40 to 4. Among the 64 inherited backgrounds it fell from 61 to 5. With X present, terminal X matches rose from 37 to 58 and inherited matches from 28 to 52. These comparisons all use C-present data.

### Conversion calls and coordinates

A recurrent call is a tract in the single MAP path. Localization requires the correct scope, directed donor and recipient gene sets, and interval intersection over union (IoU) ≥0.5 using one-based inclusive sites. At most one TP per family. DTLC and DTLXC **each** localized 128/128 tracts at each X state, with no extra calls, and made zero calls on each of the two 128-family C-null cells. Precision and recall were both 1 on the positive cells and both NA on the nulls. Exact endpoints were much harder. Each arm placed both boundaries exactly for only **12/256** positive fits (10 terminal, 2 inherited).

| Arm | X | Mean IoU terminal / inherited | Posterior mean tracts C=0 / C=1 | Mean P(no C) on C=0 |
|---|---:|---:|---:|---:|
| DTLC | 0 | 0.961 / 0.928 | 0.239 / 1.136 | 0.782 |
| DTLC | 1 | 0.961 / 0.921 | 0.254 / 1.157 | 0.770 |
| DTLXC | 0 | 0.961 / 0.928 | 0.237 / 1.134 | 0.783 |
| DTLXC | 1 | 0.962 / 0.923 | 0.280 / 1.155 | 0.748 |

Each IoU mean uses 64 backgrounds. Posterior quantities average across all paths conditional on the fitted tree, then across 128 families. Control searches had the same final diagnostic profile enabled for checking scores. C was disabled for their selection and event calls, so their C call counts are structural zeros and their reported C posterior fields are NA.

## Tree accuracy and objectives

Each row contains 128 fits. Exact counts and mean RF are shown as unrooted / rooted. The start always had RF 2 / 2. In all cells the reference is G, including when a tract has a different local genealogy.

| X | C | Arm | Exact trees | Mean RF | Mean selection | Mean common |
|---:|---:|---|---:|---:|---:|---:|
| 0 | 0 | DTL | 128 / 128 | 0.000 / 0.000 | -1840.97 | -1842.51 |
| 0 | 0 | DTLX | 121 / 120 | 0.109 / 0.141 | -1842.05 | -1842.49 |
| 0 | 0 | DTLC | 128 / 128 | 0.000 / 0.000 | -1841.40 | -1842.51 |
| 0 | 0 | DTLXC | 122 / 122 | 0.094 / 0.109 | -1842.49 | -1842.49 |
| 0 | 1 | DTL | 68 / 53 | 1.062 / 1.953 | -1891.86 | -1839.18 |
| 0 | 1 | DTLX | 50 / 33 | 1.453 / 2.266 | -1889.28 | -1841.34 |
| 0 | 1 | DTLC | 128 / 128 | 0.000 / 0.000 | -1828.23 | -1829.34 |
| 0 | 1 | DTLXC | 121 / 120 | 0.109 / 0.141 | -1829.29 | -1829.29 |
| 1 | 0 | DTL | 74 / 74 | 0.844 / 0.844 | -1847.75 | -1845.41 |
| 1 | 0 | DTLX | 112 / 111 | 0.250 / 0.266 | -1843.94 | -1844.30 |
| 1 | 0 | DTLC | 75 / 74 | 0.828 / 0.844 | -1848.15 | -1845.38 |
| 1 | 0 | DTLXC | 112 / 112 | 0.250 / 0.250 | -1844.30 | -1844.30 |
| 1 | 1 | DTL | 44 / 25 | 1.422 / 2.469 | -1893.36 | -1842.56 |
| 1 | 1 | DTLX | 52 / 36 | 1.344 / 2.250 | -1889.36 | -1842.49 |
| 1 | 1 | DTLC | 66 / 64 | 0.969 / 1.000 | -1834.34 | -1832.05 |
| 1 | 1 | DTLXC | 108 / 107 | 0.312 / 0.328 | -1830.88 | -1830.88 |

`score` in results.csv is `conversion_search.selection_joint`. The ordinary objective is JC log sequence likelihood plus the summed, ascertainment-corrected log reconciliation likelihood. The control uses this directly. Recurrent selection adds the log marginal sequence ratio over all allowed tract paths, including no tract. We checked the correction against the returned profile, the ordinary score against its components, and the selection score against its initial value. A fixed-tree DTLXC `evaluate` replay on **every** endpoint supplied the common score. Sequence likelihoods, C ratios and applicable same-model objectives had to agree within 1e−7. The two score columns serve different purposes. Compare common scores within a cell to compare selected trees on one scale. These are in-sample scores and favor the criterion used by DTLXC.

With T enabled and X disabled, DTLC minus DTL changed unrooted / rooted RF by −1.063 / −1.953 at X=0,C=1 and −0.453 / −1.469 at X=1,C=1. Even after accounting for C, suppressing X hurt recovery when X was present. In the joint cell DTLC recovered 64 rooted trees versus 107 for DTLXC. With C alone the corresponding counts were 128 and 120.

## How the factorial was built

* Each of 128 independent backgrounds shares one duplication template. Both copies of the species tree `(((A,B),E),F);` survive in full. Latent H is `((((a,b),c),d),(((e,f),g),h));`, with species mapping `ABEFABEF`. Branch lengths are independently uniform in the [plan's ranges](../../benchmarks/generax/xc_factorial_20261223.json), including short 0.005–0.04 internal edges. This is conditional simulation with no true transfer or loss.
* For X=0, G=H. For X=1, apply one [§6.2](../../AIOI_SPEC.md) X1 block at a random copy root. For example `(((a,b),c),d)` becomes `(((a,b),d),c)` or `((c,d),(a,b))` with equal probability. Consume the root of that copy and its internal child once, leaving the three boundary subtrees intact. The driver recovers the changed join from H and G and checks the unchanged boundaries and both RF distances. The unused resolution starts **all 16 fits** of that background one NNI from either G. The root split starts correct.
* Simulate 384 JC DNA columns with shared random numbers by edge across X states. Independently draw one tract design per background. Even indices use a terminal same-species pair, odd indices use inherited edges above (a,b) and (e,f). Direction is randomized. The interval starts uniformly among interior placements of either 96 or 160 columns (56 and 72 backgrounds). C=0 leaves the alignment untouched. C=1 replaces just the recipient sites. Terminal sites evolve from the donor tip over distance 0.01. Inherited sites evolve from the realized donor edge midpoint over 0.01 plus half the recipient edge, then down both descendant branches. Both scopes have a matched C-null alignment.
* `truth.jsonl` retains H, G, the duplication, X signature or null, directed C coordinates or null and the perturbed start. Only the start, alignment, ordinary mapping, species tree and fixed rates go into the CLI. Background 126 had identical DNA across X states at each C level. Its distinct G truths were retained. There were 510 distinct alignments in 512 cells.

### Native settings

All four study labels invoke `infer --reconciliation DTLX` with fixed undated D/T/L propensities 0.1/0.01/0.03 and one thread. **DTLC keeps transfer enabled.** The named arms encode the following two switches.

| Study arm | `--x-rate` | `--conversion-search` |
|---|---|---|
| DTL | fixed:0 | control |
| DTLX | fixed:0.2 | control |
| DTLC | fixed:0 | recurrent |
| DTLXC | fixed:0.2 | recurrent |

We fixed model parameters, root search mode and inherited lengths, and disabled branch fitting and the guide. Every round screens and rescores all 12 rooted nearest-neighbor interchanges (NNIs). There is no independent root scan. The [recurrent model](recurrent-conversion-20261223.md) uses LCA eligibility, distance 0.01 and mean duration 100. The fixed nonzero η is a search setting. No planted indicator, tract length, location or X count is supplied. The CLI uses the same support seed per background. Methods and settings were fixed before observing panel performance.

## Costs, checks and reproduction

Each of two serial runs reached `no-improving-conversion-nni` on **2,048/2,048** fits and completed 2,048/2,048 separate common evaluations. Missing, failed, partial, timeout and other stops were each 0. Each infer had ceilings of 100 rounds and 10,000 evaluations. Each process had a 60 s external guard. Actual rounds ranged from 1 to 6, with 1 + 24 × rounds evaluations. These limits matched across arms. Work consumed varied.

| Arm | Fits per run | Evaluations per run | Max rounds | Median wall ms, first / repeat | Peak RSS MiB, first / repeat |
|---|---:|---:|---:|---:|---:|
| DTL | 512 | 29,912 | 6 | 11.22 / 11.24 | 5.22 / 5.27 |
| DTLX | 512 | 30,296 | 6 | 12.77 / 12.83 | 5.48 / 5.47 |
| DTLC | 512 | 25,208 | 3 | 28.14 / 28.20 | 5.34 / 5.38 |
| DTLXC | 512 | 25,376 | 4 | 29.07 / 29.26 | 5.61 / 5.61 |

Wall time wraps the whole infer process including startup, traceback, draws and profile. RSS is the maximum native `runtime.peak_rss_bytes` within the arm. Separate evaluation and Python generation are excluded. A two-background smoke run preceded measurement. Cell and arm order was shuffled within each background. DTLXC took about 2.28× the DTLX median on the first run. Short processes, host load and shared diagnostics limit cost extrapolation.

The repeat matched every row outside time and RSS. The [CSV](xc-factorial-20261223.csv) summarizes the first run only. Scope rows partition the C-positive totals. The repeat adds no independent backgrounds. The verifier regenerated the alignments and starts and checked hashes, all arm keys, event counts, scores and RF. Separate direct JC pruning across 2,048 returned trees agreed within 3.2 × 10⁻¹² log units. Eight study tests passed, including the 32-fit interface, η=0 versus native DTL, negative score and null checks, plus six existing event tests and the tree self-test. One preliminary CLI probe used infer-only limits with evaluate and exited 3 before the study. No pilot contributes to the panel.

Environment was macOS 27.0.1 arm64, Python 3.12.16, NumPy 2.3.5, aioi 0.1.59-dev, adaptive CPU double with BEAGLE 4.1.0 CPU verification. Source label da99e8cb was supplied. This copy has no Git metadata and the executable reports an unversioned commit. The driver requires executable SHA-256 `ff7735624c6c412325cb7a3826aecce7c9cdf1dd7f45942a2cba5e7ef16c5656`. The shared truth file SHA-256 was `0fae482bbfaeaeee88357eae44b34cc49a8e2b5d278acde8df251d0311df47c2`.

From the checkout root, use new output paths. The [driver](../../benchmarks/generax/xc_factorial.py) writes results.csv, JSONL records, the plan and a manifest. The [summary](../../benchmarks/generax/xc_factorial_summary.py) refuses an incomplete panel. Use `--replicates 2` for the smaller check.

```sh
# Set AIOI to the executable whose SHA-256 matches the plan's binary_sha256 exactly.
# The driver rejects any other build, even if it reports the same version.
exe="${AIOI:?set AIOI to the recorded baseline executable}"
# Set PYTHON if the default python3 lacks NumPy.
py="${PYTHON:-python3}"
b=benchmarks/generax
work=$(mktemp -d)
"$py" -B "$b/xc_factorial_tests.py" --aioi "$exe"
"$py" -B "$b/event_accuracy_tests.py"
"$py" -B "$b/trees.py"
for run in first repeat
do
  "$py" -B "$b/xc_factorial.py" --aioi "$exe" --directory "$work/$run" --replicates 128
done
"$py" -B "$b/xc_factorial_summary.py" "$work/first" "$work/cells.csv" --repeat "$work/repeat"
```

## Limits

This tests selection under favorable, deliberately matched JC and conversion emissions on one eight-tip duplication shape. Tracts cover 25% or 42% of the alignment. One planted tract never tests recurrence or overlap. Starts know the unaffected splits and inherit simulated lengths. Short edges can carry little information. No independent root estimation, branch fitting, rate learning, family ascertainment variation, real transfers or missing copies were tested. The balanced design fixes event prevalence artificially. Real X:C ratios and predictive values are unknown. X1 denotes local topological discordance without identifying its cause. This panel supports a development result for these conditions only. It leaves empirical accuracy, short-tract power and robustness to model mismatch open.
