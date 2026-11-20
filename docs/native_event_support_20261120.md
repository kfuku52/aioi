# Root-integrated event support in aioi DTLX

Constant-rate undated DTLX reports individually supported gene duplications (D) and local discordance blocks (X) in `outputs.observable_event_support.calls`. Setting `--event-support dtx` also reports directed transfers (T2) with sampled descendants on both sides. The primary gene tree, fitted rates and representative history are still available for analyses that require a jointly consistent history. The individual calls can refer to different compatible roots or histories.

## Independent results

All 600 independent families completed both ordinary searches and both fitted-state comparisons. Failed, partial, missing and timed-out families numbered zero. The previous and new default binaries returned identical gene trees, individual loss calls and votes, estimated rates, scores, evaluation counts and joint representative reconstructions on every family. The new event calls are an additional output.

| Event | Representative F1 | Fixed-root support F1 | Mixed-root support F1 | Paired F1 gain in points (95% interval) | TP fixed → mixed | FP fixed → mixed | FN fixed → mixed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Duplication | 76.94% | 77.64% | 78.36% | +0.72 (+0.32 to +1.10) | 1,118 → 1,117 | 307 → 279 | 337 → 338 |
| Directed transfer (opt-in T2) | 40.41% | 42.94% | 44.38% | +1.44 (−0.37 to +3.31) | 149 → 148 | 178 → 152 | 218 → 219 |
| Local discordance | 68.64% | 68.78% | 69.43% | +0.65 (−0.28 to +1.58) | 434 → 435 | 132 → 122 | 262 → 261 |

Both D and X met the stated product rationale on the new families, improving observed F1 while reducing false positives. For D, precision rose from 78.46% to 80.01% and recall moved from 76.84% to 76.77%. X precision rose from 76.68% to 78.10% and recall from 62.36% to 62.50%. The X interval includes zero. For D, the aggregate benefit came from the undated generator (+0.99 points), while the finite-time generator gave identical totals. The point estimate for X increased in both generators (+0.69 and +0.53 points). T2 precision rose from 45.57% to 49.33% and recall fell from 40.60% to 40.33%. At the secondary 50% threshold, T2 F1 changed by only +0.18 points (−1.80 to +1.97) in the new families and −0.69 in the earlier panel. T2 remains opt-in.

![Paired changes in event F1 and native full-process wall time](validation/native-event-support-20261120/performance.png)

The figure shows separate 95% family-bootstrap intervals per event. The timing panel uses a linear axis extending to the 1.5-IQR whiskers, with individual points and outliers hidden. All 600 observations are retained in the metrics. [Vector figure](validation/native-event-support-20261120/performance.pdf) · [Independent scores and intervals](validation/native-event-support-20261120/independent.json) · [Family-level evidence and votes](validation/native-event-support-20261120/independent-families.jsonl.gz)

| Full ordinary search, 600 families | Median wall (s) | Summed family wall (s) | Median CPU (s) | Median peak RSS (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Previous binary, mixed-root loss only | 1.487 | 1,032.66 | 1.398 | 13.91 |
| New binary, mixed-root loss plus D/X | 1.475 | 1,032.91 | 1.396 | 13.97 |

Summed wall increased 0.024%. The two modes shared the same workstation, with the family order randomised, and the first family warmed both binaries. Part of the batch overlapped a reference-test run. The small median timing difference is within the variability expected from this setup. The sampler tallies loss and event votes from the same histories and constructs an X signature only when that alternative is selected.

## Using the readout

The default is `--event-support dx --support-roots mixed --support-draws 256 --support-seed 0`. Roots share a single budget of 256 histories in proportion to their reconciliation likelihood on the inferred unrooted gene tree. The active MAD prior also enters these weights when requested. An event is reported if its frequency reaches 0.35. With the default budget this requires at least 90 votes. Both `infer` and `evaluate` support this output. Use `--support-roots fixed` for the returned or supplied root. The previous `--loss-support-*` spellings are aliases for these shared controls. `--event-support off` keeps the loss readout alone, while `--support-draws 0` disables both reports. Explicit memory-budget runs expose the unavailable status.

Each call supplies an integer vote count, the support fraction and a feature whose entries are clades of tip names. D uses an unordered pair of daughter gene clades and the species branch. T2 uses ordered donor and recipient gene clades followed by the donor and recipient species branches. X uses the outer source gene clade, the joined source clade, the joined target clade and the remaining target genes. T2 excludes transfers from which only the recipient is observed. X represents the model's local discordance event. The older experimental `--event-inference` decoder remains a separate way to select a joint history.

## Validation design

The production CLI was replayed on the 600 fitted families used in the previous D/T2/X experiment. The fixed-root and mixed-root arms reproduced every accepted D/T2/X signature and integer vote count of the standalone prototype. Both arms also reproduced the archived loss calls. These 1,200 replays check implementation equivalence. [Replay evidence](validation/native-event-support-20261120/replay.json) · [Original experiment](dtx_root_support_20261120.md)

Independent validation used 600 newly simulated families. The two generators contributed 50 families for each of six event regimes, each with 16 species, 12–24 gene copies and 1,000 DNA sites. The 600 seeds and 600 species trees were checked for uniqueness and for overlap with the earlier input archives. Each family was fitted twice from the same sequence-derived NJ tree, once using the previous loss-only binary and once using the new default. The order was counterbalanced within families. Each run had one thread, a 120-second wall limit and the original ten-million search evaluation ceiling. Fitted-state CLI replays then measured the effect of root mixing at matched rates, topology, draws and support threshold. The opt-in mixed run was checked against every D/X call from ordinary default search. Intervals use 4,000 paired family bootstrap draws stratified by generator and regime, with a separate interval for each event. [Frozen design](../benchmarks/native_event_support_20261120/design.md) · [Input provenance](validation/native-event-support-20261120/protocol.json)

## Verification and reproduction

The native release and mathematical reference suite passed 102/102 checks. Four target tests passed under ASan/UBSan, covering event signatures, the inference CLI, DLX and bounded-memory behavior. macOS leak detection was disabled for these four tests. A second audit replayed the likelihoods and representative-event signatures of all 600 archived families, checked the fixed and mixed reports at seed 17 and depth 1,024 in 12 families, and independently recounted held-out D/T2/X predictions against the simulation histories at both cutoffs. All 21 original specification files matched their manifest. [Verification and source fingerprints](validation/native-event-support-20261120/verification.json)

The standing five-method suite completed 560/560 fits across 112 inputs from 20 families. All 336 aioi fits used the new executable. The 224 GeneRax fits matched same-day cache keys and inventories. All 560 trees and accuracy metrics and all 336 native objectives matched the previous release. The independent verifier checked every inventory and peak RSS observation, 1,120 rooted/unrooted RF distances and 336 native schema, budget and trace records. [Five-method results](five_method_comparison.md) · [Inventory and schema audit](validation/native-event-support-20261120/standing-verification.json)

The supplied input archive records alignments, starting trees and truth. For a new reproduction in a separate checkout with the baseline binary available, run the two panels of the [validation driver](../benchmarks/native_event_support_20261120/validate.py) with `replay NEW_BINARY PREVIOUS_BINARY` and `independent NEW_BINARY PREVIOUS_BINARY`. The driver checks the design, inputs and baseline executable before inference. The [plot script](../benchmarks/native_event_support_20261120/figure.py) reads the paired outputs. The [audit script](../benchmarks/native_event_support_20261120/audit.py) checks the votes, standing runs and file fingerprints.
