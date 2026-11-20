# Loss-rate recovery and supported loss boundaries in aioi DTLX

Reporting individual observable loss boundaries by conditional support improved their recovery on the independent confirmation panel. Replacing the fitted loss propensity with the generating value recovered a small additional fraction of losses on a diagnostic subset. Correcting the likelihood for family selection increased the error in family-specific loss propensity in the controlled experiment.

![Paired changes in event recovery and distributions of loss propensity estimates](validation/loss-validation-20261119/loss-diagnostics.png)

Panels A and B show candidate minus baseline differences and 95% paired bootstrap intervals in percentage points. Higher values correspond to better event recovery. Panel C shows one independent family per selection rule on each of 128 species trees. The first and second boxes use the ordinary likelihood on nonempty and filtered samples, respectively. The third uses the filter-conditioned likelihood on the same families as the second. The dashed line is the generating loss propensity of 0.35. Whiskers extend to the last observation within 1.5 IQR, points and outliers are hidden, and all observations contribute to the statistics.

## Marginal support for individual losses

The historical 120-family development panel at 1,000 nt supplied a single probability threshold of 0.35. The 1,200 families used in confirmation had independent seeds and provided no threshold selection. All 120 development and 1,200 confirmation runs completed and reproduced their archived representative loss and transfer signatures. Each model is conditional on the fitted rooted tree, origin, detection and family-specific D/T/L/η. The targets are exact pairs of observed gene clade and lost species branch. Repeated signatures use support for the first, second and subsequent occurrence separately. The sampler counts visible S1 and recipient-only T1 boundaries before path-cycle removal and keeps fully extinct subhistories marginalised. These calls can be reported alongside the representative history, since a list of supported boundaries has no requirement to form a joint legal reconciliation.

| Loss readout across 1,200 families | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary DTLX representative | 1,788 | 317 | 1,102 | 84.94% | 61.87% | 71.59% |
| Marginal support, 256 draws | 1,822 | 310 | 1,068 | 85.46% | 63.04% | 72.56% |
| Same threshold, new seed and 1,024 draws | 1,821 | 301 | 1,069 | 85.82% | 63.01% | 72.67% |

The primary improvement in recall was 1.18 percentage points (95% CI 0.52 to 1.83) and in F1 it was 0.97 points (0.36 to 1.60). The observed precision gain of 0.52 points had an interval from −0.43 to 1.55. The prespecified criterion required observed precision at least baseline and a positive lower confidence bound for recall gain. The criterion was met. Directional transfer F1 stayed at 0.3965 because only the loss readout changed. In the DLX generating regime TP rose by 22 with 18 additional FP. In DTL, TP fell by two with 14 fewer FP. The pure S and X controls retained zero reported losses. The complete matched six-method event scores are in [methods.csv](validation/loss-validation-20261119/methods.csv).

## Changing only the loss propensity

All 400 undated confirmation families with positive generating loss (true l = 0.35) were planned. Fixing l at its generating value with the fitted d and t put eight models outside the certified subcritical domain (four DTL and four DTLX generator families). These remain in the inventory. The ensuing paired comparison contains the 392 families for which both parameter combinations define admissible models. Baseline likelihood and boundary signatures were first replayed on the same archived rooted trees. All other parameters remained fixed.

| Fixed-tree readout | Fitted l | Generating l | Change in percentage points (95% CI) |
| --- | ---: | ---: | ---: |
| Loss recall | 57.17% | 58.72% | +1.54 (0.86 to 2.31) |
| Loss precision | 82.71% | 82.22% | −0.49 (−1.51 to 0.54) |
| Loss F1 | 67.61% | 68.51% | +0.90 (0.32 to 1.51) |
| Directed two-sided transfer F1 | 33.78% | 35.06% | +1.28 (0.32 to 2.47) |

The intervention recovered a net 31 true loss boundaries, added 15 false ones and left 829 of 2,008 true boundaries unresolved. The generating l is available only for this diagnostic. The finite-time generator's D/T/L rates have different units and were excluded from this intervention.

## Conditioning on family admission

On each of 128 newly generated species trees we drew two independent undated DTLX families. One was conditioned on at least one detected copy and the other on 12–24 observed copies across at least eight species. Both used uniform origin, complete detection, d = 0.25, t = 0.12, l = 0.35 and η = 0.25. The fitted gene tree was fixed at the true rooted observed tree and nuisance parameters at their true values. Each family's l was estimated separately on the same grid from 0 to 1.20 in increments of 0.05.

| Input and likelihood condition | Mean l | Median l | Mean absolute error | Lower / upper grid endpoint |
| --- | ---: | ---: | ---: | ---: |
| Nonempty sample, ordinary likelihood | 0.752 | 0.900 | 0.510 | 10 / 62 |
| Filtered sample, ordinary likelihood | 0.281 | 0.300 | 0.110 | 6 / 0 |
| Filtered sample, filter-conditioned likelihood | 0.533 | 0.400 | 0.322 | 7 / 20 |

Admission shifted the ordinary mean estimate by −0.471 (paired 95% CI −0.559 to −0.380). The groups intentionally have different copy-number distributions. In particular, 62 of 128 nonempty families had a single observed gene. The ordinary fit in that arm often reached the upper grid limit. Under the correct sampling condition the likelihood of a filtered observation divides its unconditional tree probability by the probability of satisfying both filters on that species tree. This moved the median upwards and substantially increased dispersion. Its mean absolute error rose by 0.212 (paired 95% CI 0.162 to 0.266). The correction failed the prespecified gate for improved single-family rate recovery.

Two independently seeded mixtures of 65,536 complete branching histories per species tree estimated the filter probability over the grid. An additional numerical audit used two mixtures of 196,608 histories, with extra proposals at both endpoints. In that audit the corrected MAE was 0.328 and the increase over ordinary filtered ML was 0.218 (0.170 to 0.272). Across species trees the maximum absolute discrepancy between the pooled numerical and analytic nonempty probability at the true rate was 0.0044 in the primary run and 0.0038 in the audit. Some individual optima are numerically uncertain. The smallest effective sample size at the selected grid point rose from 7 to 56 in the audit, and the two audit estimates differed by more than one grid step on ten trees. One audit tree hit the 200,000-step simulation bound and was replayed with its identical seed and a five-million-step bound, preserving the entire trajectory. All 128 pairs completed. These estimates concern a single generating rate and grid with known nuisance parameters, not an evaluation of joint ordinary-search rate optimisation.

## Default native loss reporting

Ordinary `aioi infer` and fixed-tree `aioi evaluate` report supported observable loss boundaries under constant undated DTLX. Each row of `outputs.observable_loss_support.calls` gives the sorted observed gene labels, the descendant species labels of the missing branch, the occurrence number starting at one, its vote count, and the fraction of sampled histories containing at least that many occurrences. The default uses 256 draws, support at least 0.35 (90 of 256 votes) and seed 0. Each family uses its own returned rooted tree, rates, origin and detection probabilities. The calls can be incompatible with one another as a single event history. Use the separately labelled Viterbi traceback for a joint reconciliation.

The readout counts the unobserved side of a speciation and the unobserved donor side of a recipient-only transfer, including repeated visits during transfer cycles. Incomplete detection allows an undetected lineage on that side. The observed F1 validation used complete detection. The sampler skips draws when the fitted loss rate is zero and detection is complete, in which case the call list is exactly empty. With incomplete detection it samples even at zero loss rate.

Use `--loss-support-draws 0` to disable reporting or `--loss-support-seed N` to reproduce another stream. Sampled support applies to the primary fitted state, including a feasible budget-limited return. Dated and branch-scaled fits, infeasible primary states, and runs using the explicit memory-budget planner have status `unavailable` with a reason. A sampling resource ceiling also marks the readout unavailable and emits no partial counts. Other reconciliation models keep their previous output format.

### Matched native runs

All 1,200 families completed ordinary tree search both with default sampling and with sampling disabled. Each of 1,200 further fixed-state replays using the original family seed exactly reproduced every reported signature, occurrence and vote count. The production default seed of 0 was fixed before observing outcomes. Scores, fitted state, gene tree and complete representative reconciliation matched between the two search runs in every family.

| Outcome | Representative / sampling off | Supported losses / default |
| --- | ---: | ---: |
| Loss TP / FP / FN | 1,788 / 317 / 1,102 | 1,827 / 311 / 1,063 |
| Precision | 84.94% | 85.45% |
| Recall | 61.87% | 63.22% |
| F1 | 71.59% | 72.67% |
| Whole-command wall, median | 1.381 s | 1.388 s |
| Whole-command CPU, median | 1.341 s | 1.349 s |
| Whole-command peak RSS, median | 13.95 MiB | 14.00 MiB |

The gain in F1 was 1.08 percentage points (paired 95% interval 0.47–1.70). Recall increased by 1.35 points (0.70–2.03) and precision by 0.51 points (−0.46 to 1.47). The preregistered recall and observed precision criterion passed. The distinct seeds used by the earlier standalone reporter explain its slightly different event counts.

The complete commands ran in counterbalanced order on the same M2 Max, one thread each and up to eight families concurrently. Summed task wall and CPU increased by 0.65% and 0.64% respectively. The median within-family changes were +8.85 ms of wall and +0.094 MiB of peak RSS. The integrated sampler records losses directly during traversal and shares the process with search. The previous separate-process peak-memory measurement characterises that earlier implementation. Timings apply to this 12–24-gene panel.

[Native design](../benchmarks/loss_validation_20261119/default-design.md) · [Native measurements and intervals](validation/loss-validation-20261119/native-default.json) · [Per-family runs](validation/loss-validation-20261119/native-default-families.jsonl.gz) · [Standing five-method comparison](five_method_comparison.md)

## Standalone reporter time and peak memory (2026-11-20)

All 1,200 independent families completed a fresh ordinary DTLX search and three repetitions at each support depth. Each search reproduced its archived fitted state and event signatures. All 7,200 support passes reproduced their archived votes and thresholded calls. The measurements use 1,000 nt, 12–24 genes per family, one thread per process and up to eight concurrent families on an Apple M2 Max with 64 GiB RAM.

| Loss readout | Wall per family, median (s) | CPU per family, median (s) | Peak RSS per family, median (MiB) | Sum of task wall relative to search | Loss F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| DTLX representative | 1.371 | 1.341 | 14.20 | 1.0000 | 71.59% |
| Marginal support, 256 draws | 1.393 | 1.365 | 14.20 | 1.0149 | 72.56% |
| Marginal support, 1,024 draws | 1.437 | 1.405 | 14.20 | 1.0422 | 72.67% |

![Search and reporting wall time, additional reporting time by fitted loss propensity, and peak resident memory](validation/loss-validation-20261119/loss-resources.png)

For each family, the two-stage totals combine its measured common search with its median support pass at the stated depth. Wall and CPU add across the sequential processes. The higher of the two process peaks gives the pipeline peak. Measurement includes native input reading and output writing. The benchmark scheduler, fixture preparation and output comparison are outside the timed processes. The aggregate wall ratio divides the sums of family wall times. Each family also has a paired percentage change, with medians of +1.21% and +3.55% for 256 and 1,024 draws. The corresponding increases in aggregate CPU were 1.30% and 4.03%.

The additional wall time had a median of 22.0 ms and a 95th percentile of 55.8 ms at 256 draws. At 1,024 draws these were 62.6 and 189.4 ms. The 705 families with positive fitted loss propensity required median additional times of 30.3 and 92.9 ms. The other 495 families had zero fitted loss propensity, so the reporter skipped sampling and took about 7.9 ms at either depth. The median reporting-stage peak was 3.97 and 4.00 MiB respectively. Ordinary search set the higher peak in every family at both depths. These measurements apply to the standalone reporter on the tested tree sizes.

Two additional fixed-tree diagnostics were measured separately, with three counterbalanced repetitions per condition. Substituting the known generating loss rate for the fitted rate took a median 4.36 ms versus 4.29 ms for the native fixed-state calculation, with median peak RSS 2.88 versus 2.84 MiB. Both parameter combinations were admissible in 392 of the 400 planned families. On 128 filtered families, adding two mixtures of 65,536 complete histories each to estimate the admission probability increased median native wall time from 12.6 to 43.7 ms and peak RSS from 2.62 to 4.96 MiB. These diagnostic measurements exclude the Python reductions and the gene-tree search. The admission correction also increased loss-rate error in the accuracy experiment above.

[Timing design](../benchmarks/loss_validation_20261119/resource-design.md) · [Measured environment and input digests](validation/loss-validation-20261119/resource-protocol.json) · [Paired resource summaries](validation/loss-validation-20261119/resource-summary.json) · [Fixed-tree measurements](validation/loss-validation-20261119/resource-diagnostics.json) · [Resource figure as PDF](validation/loss-validation-20261119/loss-resources.pdf)

## Reproduction and checks

The original validation used a standalone research probe linked to the release core of the 1,200-family archive. The native implementation uses the same conditional sampler. The sampler's inside likelihood is verified against the native summed likelihood. The representative's weight is independently replayed. A two-tip, one-copy analytic check gave boundary support 0.1809 from 8,192 draws versus 2/11 exactly. A marked generating function with transfer cycles separately checked the first and second copies of the same loss signature (0.24066 and 0.00250 sampled versus 0.24356 and 0.00221 exact). Across 1,200 families the representative TP/FP/FN for losses and directed transfers were independently checked against the archived score table. Directional T2 requires sampled descendants at both donor and recipient. Intervals use 4,000 within-stratum paired family bootstrap samples or paired species-tree resampling in the new admission test. The event recovery estimates above concern simulated families.

[Registered design](../benchmarks/loss_validation_20261119/design.md) · [Numerical sensitivity protocol](../benchmarks/loss_validation_20261119/numeric-audit.md) · [Summary and per-regime results](validation/loss-validation-20261119/summary.json) · [Source and inventory checks](validation/loss-validation-20261119/verification.json) · [PDF figure](validation/loss-validation-20261119/loss-diagnostics.pdf)

From the repository root, use the same release build and Python environment as the independent confirmation. The scripts use the original AsymmeTree and tralda versions for generation and NumPy, SciPy and Matplotlib for analysis.

```sh
study=benchmarks/loss_validation_20261119
build="$HOME/.cache/aioi/natural-hgt-breadth-20261119/build"
py="$HOME/.cache/aioi/manuscript-confirmation-20261119/env/bin/python"
probe="$(mktemp -d)/loss-probe"
c++ -std=c++20 -O3 -DNDEBUG -Iinclude "$study/probe.cpp" "$build/libaioi_core.a" "$build/lib/libhmsbeagle.1.dylib" -Wl,-rpath,"$build/lib" -o "$probe"
"$py" "$study/histories.py" "$probe"
"$py" "$study/selection.py" "$probe"
"$py" "$study/histories.py" --audit "$probe"
"$py" "$study/selection.py" --audit "$probe"
"$py" "$study/verify.py" "$probe"
"$py" "$study/readout.py"
```

To reproduce the resource measurements after the scientific checks above, run these commands in the same shell.

```sh
reporter="$(dirname "$probe")/loss-support-reporter"
c++ -std=c++20 -O3 -DNDEBUG -Iinclude "$study/resource_support.cpp" "$build/libaioi_core.a" "$build/lib/libhmsbeagle.1.dylib" -Wl,-rpath,"$build/lib" -o "$reporter"
"$py" "$study/resources.py" "$reporter"
"$py" "$study/resource_summary.py"
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "$py" "$study/resource_diagnostics.py" "$probe"
```

To check the integrated readout, run the following in the same benchmark environment, supplying an actual release binary built from this implementation. The command replays the ordinary search with and without loss reporting, followed by a fixed-state evaluation with the original family seed.

```sh
"$py" "$study/native_default.py" /absolute/path/to/build/aioi
```
