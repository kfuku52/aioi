# Root uncertainty, family origin and observable losses

The registered study compared averaging over gene-tree roots with the previous fixed-root, 256-draw, 0.35-threshold loss report. The primary target is the pair of observed gene clade and species branch whose descendants were unobserved. Repeated occurrences count separately. All ML rates are specific to each family. [Registered design](../benchmarks/loss_roots_20261120/design.md)

## Independent ordinary search on 600 families

The study initially retained the fixed-root default under its preregistered criterion. The subsequent product decision gives priority to fewer observed false positives with higher pooled F1 and equal pooled recall, and adopts root mixing. Averaging over roots removed 17 false-positive loss calls in aggregate and left the true-positive total at 913. The resulting 0.50 percentage point increase in micro-F1 had a paired 95% interval of −0.06 to +1.08 points. Its lower endpoint missed the preregistered adoption criterion. DTLX itself recovered loss positions more accurately than DTL on these two generators using either method's representative reconciliation or a common support rule.

| Method | Representative loss F1 | Fixed-root loss F1 | Root-mixture loss F1 |
| --- | ---: | ---: | ---: |
| GeneRax DL | 30.29% | — | — |
| GeneRax DTL | 58.75% | — | — |
| aioi DL | 30.19% | 30.15% | 30.09% |
| aioi DLX | 44.55% | 43.61% | 43.06% |
| aioi DTL | 61.91% | 59.07% | 59.51% |
| aioi DTLX | 72.06% | 73.04% | 73.54% |

Each of the six methods searched from the same alignment-derived starting tree for each family. All 3,600 fresh fits and their planned reports completed. Counts of partial, failed, timed-out and missing comparisons were all zero. Each of two simulators contributed 50 families in each of six regimes, with 16 species, 12–24 observed gene copies and 1,000 alignment sites. The 600 generating species trees were distinct, and seeds were disjoint from the earlier study. Search used one thread and a 120 s wall ceiling per fit. Input generation and scoring alone had access to the true histories. [Execution protocol](validation/loss-roots-20261120/protocol.json)

The first column uses the representative reconciliation in each program's own output. The two additional columns apply the same conditional-history reporter to all four aioi models. GeneRax contributed its native representative histories. Both reporters use 256 draws per family and a 0.35 call threshold initially developed on DTLX. The fixed-root reporter conditions on the root returned by search. The mixture holds the inferred unrooted tree and family rates fixed, weights every possible root edge by its reconciliation likelihood under a uniform edge prior, and pools draws before calling losses. Neither method re-estimates the rates at each alternative root. The common-rule DTLX advantage over aioi DTL was +13.97 points (95% interval +11.98 to +15.95) at the estimated root and +14.03 points (+12.08 to +15.99) in the mixture. The representative-history advantage was +10.15 points (+8.08 to +12.18).

| DTLX loss readout | TP / FP / FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Fixed root | 913 / 164 / 510 | 84.77% | 64.16% | 73.04% |
| Root mixture | 913 / 147 / 510 | 86.13% | 64.16% | 73.54% |

Across 1,423 true loss boundaries, the precision difference was +1.36 points (95% interval +0.36 to +2.46) and the recall difference was 0.00 (−0.55 to +0.52). All paired intervals use 4,000 family bootstrap replicates stratified by generator and regime. On the 160 families with an incorrectly estimated root the F1 gain was +1.43 points (+0.47 to +2.51). On the 440 with a correct root the difference was −0.02 points (−0.64 to +0.61). These strata require simulated truth. F1 increased by 0.83 points in the undated generator and decreased by 0.20 points in the finite-time generator. [Full estimates and intervals](validation/loss-roots-20261120/summary.json) · [Family scores and resources](validation/loss-roots-20261120/family-scores.jsonl.gz)

![Six methods on 600 families, paired effect of mixing roots and DTLX reporting time](validation/loss-roots-20261120/comparison.png)

Panels A and B show pooled estimates with 95% bootstrap intervals. Panel C shows the distribution of elapsed time for the reporting step. Its linear axis covers the 1.5-IQR whiskers, and the statistics include all observations. Median DTLX search plus reporting wall time was 1.603 s at the estimated root and 1.612 s with the mixture. Median CPU was 1.408 and 1.409 s. Median pipeline peak RSS was 13.80 MiB for both. Reporting alone took 22.7 and 22.9 ms with median peaks of 2.88 and 3.28 MiB. Pipeline times sum the shared search and each separately measured reporter for each family. Peak memory is their maximum. [Vector figure](validation/loss-roots-20261120/comparison.pdf)

A separate paired analysis scores D, directed T2 and X calls on the same 600 fitted families. [Event-specific F1, false positives and threshold sensitivity](dtx_root_support_20261120.md)

## Production default after the adoption decision

Ordinary constant-rate undated DTLX now uses the root mixture for observable loss support. The decision prioritises the observed reduction of 17 false-positive calls at unchanged aggregate recall and higher pooled F1. The original confidence interval and the outcome of the study's preregistered decision rule are retained above. The production verification uses the same 600 families to check exact implementation equivalence.

By default the fitted unrooted topology and rates are held fixed. With `--mad-rooting`, the same MAD edge weights used for root diagnostics also weight the mixture. The accuracy comparison above used a uniform edge prior. The JSON `conditioning` field records the selected prior or fixed root. `--loss-support-roots fixed` restores the previous rule and `--loss-support-draws 0` disables both. With incomplete detection the call refers to an unobserved side. Inference and the jointly coherent representative history retain their usual semantics. Bounded-memory fits retain the explicit unavailable status.

Root probability calculations are shared with root diagnostics when enabled. The sampler visits one rooted tree at a time and distributes one fixed draw budget across edges. Traversal follows the order in the saved fitted tree, so internal node numbers retained from heuristic search do not change the draw sequence on replay. [Adoption and verification design](../benchmarks/loss_root_default_20261120/design.md)

The production CLI completed 1,200 fresh ordinary searches (600 per mode, zero failed, partial, missing or timed out). For every family and each mode, calls and vote counts matched the respective frozen prototype. The estimated tree, model, scores, fitted reconciliation state, representative H/R and search evaluation count matched the archived ordinary search in every run. The native default reproduced 913 TP, 147 FP and 510 FN. Explicit fixed-root mode reproduced 913 TP, 164 FP and 510 FN.

| Native DTLX, full process | Median wall (s) | Median CPU (s) | Median peak RSS (MiB) | Summed family wall (s) |
| --- | ---: | ---: | ---: | ---: |
| Fixed root | 1.475 | 1.388 | 13.78 | 1,040.19 |
| Mixed roots (default) | 1.468 | 1.393 | 13.79 | 1,047.82 |

Both modes used the same binary, one thread, counterbalanced within-family order, and a warm-up run for each mode. All 600 observations contribute to each statistic. The per-family median elapsed time differed by 7 ms, while total elapsed time across families rose by 0.73%. These standalone process measurements include search, traceback, reporting and file output. [Native results](validation/loss-root-default-20261120/native-summary.json) · [Paired measurements](validation/loss-root-default-20261120/native-families.jsonl.gz) · [Replay driver](../benchmarks/loss_root_default_20261120/validate.py)

The release build with benchmarks and Python mathematical references passed all 102 tests. Targeted ASan/UBSan checks passed 4/4 with macOS leak detection disabled. Tests covered point-mass root distributions, singleton genes, a one-draw budget, nondefault seeds and draw counts, MAD priors, and identical calls with root diagnostics enabled and disabled. The standing suite verified 560/560 results and reproduced every previous tree hash and accuracy metric. Of these, 336 aioi runs were freshly measured and 224 GeneRax fits used exact-key verified same-day results. [Standing results and method timings](five_method_comparison.md) · [Verification and build fingerprints](validation/loss-root-default-20261120/release-verification.json)

## Known-root diagnostic on the earlier panel

Exactly 259 of the earlier 1,200 DTLX fits recovered the unrooted topology but chose the wrong root. Enumerating the edges of each inferred tree identified the true root bipartition. In all 248 feasible rerootings, unrooted splits and path-defining edge lengths matched before and after rerooting. The earlier baseline TP/FP/FN were reproduced for every family. The generating root had zero probability under the fixed fitted parameters for 11 families. The primary comparison assigns no gain to these 11 and retains them in the denominator.

| Readout | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Returned root | 461 | 134 | 552 | 77.48% | 45.51% | 57.34% |
| Known root where feasible | 518 | 182 | 495 | 74.00% | 51.14% | 60.48% |

The gain in micro-F1 was 3.14 percentage points (paired stratified 95% interval 0.81 to 5.52). The feasible-only estimate on 248 families was 3.17 points (0.93 to 5.62). This diagnostic met the registered criterion for testing a root mixture on independent families. [Oracle results](validation/loss-roots-20261120/oracle.json)

## Origin information on recipient-only transfer histories

The analysis selected the 96 earlier simulated families with a true transfer for which only the recipient lineage had observed descendants. The diagnostic locates the unobserved donor-side boundary using the observed gene labels and donor species branch. Labels for speciation versus transfer come solely from simulation truth. The supported boundary call itself need not identify the parent mechanism. Under fitted rates all 96 fitted and true gene trees were feasible. Conditioning additionally on the true species origin was possible in 89 families. The table is paired on those 89. In the full 96-family set the ordinary readout recovered 2 of 129 transfer-associated loss boundaries.

| Information available | Transfer-associated boundaries recovered | Speciation-associated boundaries recovered |
| --- | ---: | ---: |
| Estimated rooted gene tree, inferred origin distribution | 2 / 121 | 157 / 374 |
| True rooted gene tree, inferred origin distribution | 1 / 121 | 160 / 374 |
| True rooted gene tree and known species origin | 4 / 121 | 185 / 374 |

The fitted rates, threshold and draw count were held fixed. Knowing the root and origin leaves most donor-side losses unresolved in this experiment. The result does not prove formal non-identifiability. [Family-level mechanism audit](validation/loss-roots-20261120/mechanism-families.jsonl.gz)

## Physical extinction under incomplete detection

Independently masking each extant copy with probability 0.2 retained 1,387 of 1,730 copies in 100 undated DTLX families. Truth reconstruction marked 409 observable boundaries as physically extinct on the hidden side and 198 as having at least one living but undetected copy. Input genealogies were pruned to the retained copies and rates and detection probability were known. No living-copy label was supplied to the reporter.

On a sampled missing branch, physical extinction implies no observation. Under the same branching parameters its conditional probability is the extinction probability with complete detection divided by the probability of no observations with actual detection. The study independently thinned the sampled occurrences with this probability before computing the same 0.35 calling threshold. A two-tip case gave 0.492 versus an exact 0.5. Full detection reproduced identical supported calls and votes in the analytic control.

| Target is physical extinction of the hidden side | TP / FP / FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| All supported observable boundaries | 209 / 244 / 200 | 46.14% | 51.10% | 48.49% |
| Support for physical extinction | 158 / 147 / 251 | 51.80% | 38.63% | 44.26% |

False calls matching a deliberately hidden surviving copy fell from 102 to 86. Physical-loss F1 fell by 4.23 points (95% interval −7.64 to −0.97). This is evidence of a precision–recall tradeoff at the existing boundary threshold. It does not validate empirical species-specific detection probabilities or locate an extinction on one particular branch within the hidden side. [Mask results and uncertainty](validation/loss-roots-20261120/mechanisms.json) · [Paired masks](validation/loss-roots-20261120/mask-families.jsonl.gz)

## Reproduction and verification

The independent CLI replay used the exact production executable from the protocol. Conditional root weights matched for every edge in all 600 DTLX fits and 12 fits per other aioi model (636 fits in total, maximum absolute difference below 1e−14). All 600 fixed-root DTLX reports reproduced the native calls including their vote counts. The scorer also reparsed the representative event histories from both engines and regenerated the truth labels from each input history. Release and ASan/UBSan probe outputs matched on 20 checks spanning all five reporting modes. All 21 original specification file digests matched their manifest. The standing five-method suite separately passed on 560/560 exact-inventory cache hits using the same executable. Those timings come from the earlier 20 November run. [Replay and input hashes](validation/loss-roots-20261120/checks.json) · [Sanitizer comparisons](validation/loss-roots-20261120/probe-checks.json) · [Standing inventory and measurement conditions](validation/loss-validation-20261119/native-standing-checks.json)

To reproduce from the repository root on the recorded macOS build, set `build` to the release build directory and use the Python environment listed in the execution protocol. Use a separate checkout for independent regeneration so the original input and shard receipts are preserved. The archived inputs, family scores and fits can also be verified directly using `verify.py`.

```sh
study=benchmarks/loss_roots_20261120
probe=/tmp/aioi-loss-roots-study
c++ -std=c++20 -O3 -DNDEBUG -Iinclude "$study/probe.cpp" "$build/libaioi_core.a" \
    "$build/lib/libhmsbeagle.1.dylib" -Wl,-rpath,"$build/lib" -o "$probe"
python "$study/oracle.py" "$probe"
python "$study/inputs.py" "$build/aioi"
python "$study/search.py"
python "$study/confirm.py" "$probe"
python "$study/diagnostics.py" "$probe"
python "$study/plot.py"
python "$study/verify.py"
```
