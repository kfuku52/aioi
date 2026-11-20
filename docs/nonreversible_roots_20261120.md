# Root evidence from non-reversible substitutions

This report describes the initial opt-in implementation and its 324-family development benchmark. For the current default in 0.1.37-dev see the [independent 432-family confirmation](circulation_default_20261120.md).

The opt-in implementation offers post-search root weights for constant-rate DNA (JC, HKY or GTR) and constant undated reconciliation. Use `--root-evidence joint` with `infer` or `evaluate` to combine alignment and reconciliation evidence. `--root-evidence sequence` provides an alignment-only comparison, and `reconciliation` was the default in that comparison. The ordinary search supplies the fitted unrooted tree, branch lengths and reversible substitution parameters. The primary gene tree, scores and joint representative history describe that ordinary fit. Inspect `root_support.roots[].weight` for the new edge probabilities. With DTLX, `--event-support dtx` also reports individually supported directed transfers. Sequence evidence with a fixed reporting root, rate categories, a memory limit, or an amino-acid alignment is currently unsupported.

## Calculation

For a fitted generator Q and stationary frequencies π, start with equilibrium flows Fᵢⱼ = πᵢQᵢⱼ. Add the same signed flow to A→C→G→T→A and subtract it on the four reverse directions. The flow equals a fraction of the smallest reversible flow along the cycle, keeping all rates nonnegative. The modification preserves stationarity, the diagonal and the mean rate. Evaluate five fractions (0, ±0.4, ±0.8) with equal prior mass. Marginalise the **whole family's** alignment likelihood over those five alternatives for each root. A family has one latent circulation across all its sites and branches. Each family supplies its own data and reversible fit. The cycle and its grid were specified before scoring. This restricted stationary model covers one direction of non-reversibility in DNA.

Place the root at the midpoint of each edge of the suppressed unrooted tree. Obtain the two conditional partials by passing messages in both directions. Propagate both sides outward from the candidate root and integrate its state against π. With fixed state count and five grid values, this costs linear time in edges × distinct patterns. Conditional on the fitted unrooted tree, the joint edge weight is proportional to the alignment likelihood times the reconciliation likelihood times the selected edge prior (uniform or MAD). Sequence-only root diagnostics also include edges with zero reconciliation likelihood. For event draws, condition those weights on the feasible edge set and report the renormalised values in `event_sampling_weight`. The number of event draws and calling threshold are shared across arms.

## Simulation results

All 324 families completed, with zero partial, failed, missing or timed-out fits. Each of the three sequence conditions used 108 distinct gene-family histories from two generators and six event regimes. The original histories had been used in an earlier study. The 1,000-site alignments and NJ starts were generated afresh. Ordinary JC DTLX search was run once per family, then each arm evaluated exactly that fitted tree and rates. The paired baseline replay reproduced its ordinary-search event calls and vote counts. Recovery requires the true root split, with ties receiving fractional credit. T2 requires the exact donor and recipient gene clades and species branches, in order. These results apply to conditional root inference on an estimated unrooted tree. [Registered design](../benchmarks/nonreversible_roots_20261120/design.md) · [Family-level outcomes](validation/nonreversible-roots-20261120/families.jsonl.gz)

| Sequence generator | Root evidence | Correct root ↑ | Directed T2 F1 ↑ | T2 TP / FP / FN | Negative families with a false T2 ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| Reversible JC | Reconciliation | 67.59% | 33.85% | 22 / 34 / 52 | 2/78 |
| | Sequence | 3.18% | 30.25% | 18 / 27 / 56 | 1/78 |
| | Joint | 67.59% | 33.85% | 22 / 34 / 52 | 2/78 |
| Stationary circulation | Reconciliation | 73.61% | 47.93% | 29 / 27 / 36 | 2/76 |
| | Sequence | 76.85% | 47.33% | 31 / 35 / 34 | 2/76 |
| | Joint | **84.26%** | 48.44% | 31 / 32 / 34 | 2/76 |
| Two GC regimes | Reconciliation | 74.54% | 46.73% | 25 / 28 / 29 | 4/83 |
| | Sequence | 3.30% | 46.30% | 25 / 29 / 29 | 5/83 |
| | Joint | 74.54% | 46.73% | 25 / 28 / 29 | 4/83 |

Under the matched circulation generator, joint minus reconciliation improved root accuracy by 10.65 percentage points (paired 95% interval +2.31 to +19.44). Root credit improved in 21 families and declined in nine. Eleven of the improving families had no observable transfer to recover. Directed T2 F1 changed by +0.50 points (−4.17 to +4.93). The additional two true calls were accompanied by five additional false calls. Negative-family false-call incidence counts families with at least one false directed call among families with zero observable true T2. False calls per 100 families, shown below, include the false events in positive families as well. The prespecified transfer-F1 criterion was missed. These findings motivated a separate test of joint weights specifically for the root report. Real-data accuracy and other circulation directions require independent tests.

![Root accuracy, directed transfer F1, false calls and reporting time](validation/nonreversible-roots-20261120/comparison.png)

Bars use all families and show generator/regime-stratified 95% family bootstrap intervals. The wall-time boxes use linear axes and 1.5-IQR whiskers, with outliers hidden for display. All timings enter the statistics. [PDF figure](validation/nonreversible-roots-20261120/comparison.pdf) · [Metrics and paired intervals](validation/nonreversible-roots-20261120/summary.json)

## Runtime and verification

On one Apple M2 Max core per process, median fixed-state replay took 14.89 ms for reconciliation, 19.42 ms for sequence, and 18.07 ms for joint. Paired joint-minus-reconciliation medians were +3.27 ms wall, +3.14 ms CPU and +32 KiB peak RSS. Replay times include CLI startup, reconstruction of the fitted inputs and event sampling. In a separate counterbalanced full-search timing panel of 36 families, each arm ran twice per family. Median family-mean wall times were 1.316 s and 1.326 s. The median paired relative change was +0.23% (family bootstrap 95% interval −0.13% to +0.61%). The median paired CPU change was +3.20 ms and peak RSS change was +20 KiB. All 144 timed searches completed with matching search scores, fitted states, tree and evaluation counts within every family. Some measurements overlapped other validation processes on the same host. [Timing design](../benchmarks/nonreversible_roots_20261120/timing.md) · [Full measurements](validation/nonreversible-roots-20261120/timing.json)

The all-edge numerical reference uses independent SciPy matrix exponentials and full recursive pruning. It checks unequal GTR frequencies, ambiguous tips, zero and long branches, MAD and equal priors, impossible reconciliation roots, DTL/DTLX and the JSON contract. It passed in Release and ASan/UBSan builds. The standing five-method comparison separately exercised the usual default infer entry point on 112 inputs per method. [Numerical reference](../reference/verify_circulation_roots.py) · [Standing checks](validation/nonreversible-roots-20261120/standing-verification.json)

## Reproduction

With the scientific Python environment used for the manuscript confirmation, the following commands rebuild the outcomes from the archived inputs. Input generation is a separate one-time step using `inputs.py` and the pinned source archive; it checks the source digest and refuses to overwrite inputs.

```sh
study=benchmarks/nonreversible_roots_20261120
python reference/verify_circulation_roots.py /absolute/path/to/aioi
python "$study/compare.py" /absolute/path/to/aioi
python "$study/timing.py" /absolute/path/to/aioi
python "$study/report.py"
```
