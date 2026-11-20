# Root-integrated event reporting in aioi 0.1.36-dev

The original sampler rebuilt possible local resolutions and copied the gene-clade and inside-likelihood vectors on each visit to a state. Every draw recomputed the same log rates, log inside probabilities and label combinatorics. In a 65,536-draw profile on a 16-species, 1,000-site DTLX family, 1,203/1,203 main-thread samples were in the support calculation. The top of the stack was `log` in 207 samples, `exp` in 134 and `lgamma_r` in 43. [Profile](../../docs/validation/root-sampler-20261120/profile.json)

The new sampler retains each root's local resolution probabilities and converts its checked inside values to log space once. It releases the construction-only count arrays and join lookup, and shares transition buffers between recursive steps. The conditional choices stay in their original order. Root priors, total draws, seed, call thresholds and event identities are the same. The pre-optimisation implementation is commit `07d94e1`.

## Paired timings

Both binaries ran on an Apple M2 Max with one thread each, sequentially in alternating order after warm-up. Four preselected families per generator and event regime gave 48 families with 16 species, 12–24 gene copies and 1,000 sites. Each fitted-state evaluation ran three times per family and each ordinary search ran once from the same sequence-derived starting tree. Both arms included process startup, model evaluation and output. The time measures below are sums, and memory is the median of per-process peak RSS. Intervals are paired, stratified 95% family bootstrap intervals for the percentage wall reduction. [Design](design.md) · [Paired process records](../../docs/validation/root-sampler-20261120/timing-rows.json.gz)

| Workload | Pairs | Wall before → after (s) | Wall reduction (95% interval) | CPU before → after (s) | Peak RSS before → after (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fitted-state, 256 histories | 144 | 3.58 → 2.37 | 33.8% (+32.9 to +34.8%) | 3.30 → 2.09 | 6.80 → 6.87 |
| Fitted-state, 1,024 histories | 144 | 9.21 → 4.27 | 53.6% (+52.5 to +54.9%) | 8.86 → 3.97 | 6.80 → 6.88 |
| Ordinary DTLX search, 256 histories | 48 | 71.08 → 70.64 | 0.6% (+0.3 to +0.9%) | 70.87 → 70.46 | 13.61 → 13.59 |

## Output equivalence and release

All 600 independent fitted families reproduced the previous scores, estimated state, tree, representative history, loss calls and D/T2/X votes. The primary 256-draw event votes also matched the archived panel independently of the previous binary. The 336 timed pairs reproduced their scientific output, including the 48 ordinary search evaluation counts. Four further paired checks matched at the 65,536-history limit, under MAD with fixed and mixed roots, and for the sampled joint-history decoder. [Control settings](../../docs/validation/root-sampler-20261120/controls.json)

The installed CLI, 81 release tests, 102 reference-enabled tests and 81 ASan/UBSan tests passed. The frozen specification matched all 21 checksums. The standing five-method benchmark completed 560 fresh runs and verified all output inventories, tree metrics and native objectives against the pre-optimisation run. The initial delivery exposed a difference in how older CMake versions interpret quoted comparisons in script mode. Declaring the project's minimum CMake version in the event contract made those comparisons consistent across both tested CMake versions.

Use `measure.py audit BEFORE AFTER OUT` and `measure.py timing BEFORE AFTER OUT` to repeat the comparison with the archived baseline executable on macOS. The driver uses the input archive, fitted states and independent event labels from the [root-support panel](../../docs/native_event_support_20261120.md). The release and safety phases use the repository delivery entrypoint, and `verify.py` compares their receipts to the candidate and the standing inventory. The bootstrap keeps all observations from each resampled family together. [Release evidence](../../docs/validation/root-sampler-20261120/checks.json) · [Five-method table](../../docs/five_method_comparison.md)
