# Ordered four-state root fold for GTR+R4 branch verification

The native shared-root verifier specializes the four-state, four-category fold for eligible GNU x86 Linux GTR+R4 branch edits. It keeps the four log weights on the stack and retains the original state, category and pattern accumulation order. A finite log-likelihood combine needs one exponential because the larger term's difference from itself is zero. For sufficiently small normal exponential terms, addition to one rounds to one under round-to-nearest. The specialized fold applies this shortcut with normal x86 floating-point controls and the inexact flag already raised. Other layouts and floating-point environments use the ordinary scorer.

## Exact root replay

The measured input came from 890 sampled branch-coordinate verifications in the registered 10,000-taxon Kew4471 GTR+R4 first round. Both orders of native replay 134463456 reproduced every ordered root score and all 1,258,460 weighted site contributions bit for bit. Floating-point flags and `errno` matched in the replay and the direct controls. The fixed-layout fold with the small-term shortcut saved 75.53 and 76.54 µs per call. The corresponding projection over 56,938 branch verifications is 4.301 and 4.358 seconds. Fixed layout alone saved 12.13 and 9.84 µs per call. The earlier runtime-layout shortcut and its per-call timing screen are recorded separately. [Sampling and earlier variants](cumulative-kew-integrated-20261205.md)

## Qualified native first-round pair

Job 134464587 used the registered Kew4471 DNA alignment with 1,416 columns and 1,414 distinct patterns, the same starting tree, fixed root, eight requested workers, normal branch optimization and adaptive radius-four sequence-only search. Both executables report Aioi 0.1.47-dev. They used GCC 13.2 and one common BEAGLE runtime on the same eight pinned physical cores.

| Metric | Ordinary fold | Specialized fold |
| --- | ---: | ---: |
| GNU whole wall, s | 211.99 | 207.49 |
| Process CPU, s | 552.08 | 543.27 |
| Coordinate-verification wall, s | 67.7105 | 63.1441 |
| GNU peak RSS, KiB | 2,731,036 | 2,732,412 |
| Competing activity | 24.69% | 27.66% |

Both arms reached the round limit at 1,318,709 evaluations and 56,938 coordinate verifications. Fitted coefficients and Q, tree, branch lengths, trace, diagnostics and physical work counts matched. Each arm independently reproduced the cached sequence log likelihood of −1,523,428.9719694522. The native build passed 78 CTests. The fold extracted from the scored source also passed the sealed root replay, 30,000 direct numeric controls and 312 complete helper and fallback controls.

One whole order qualified. The candidate-first order in the first allocation and its separately placed recovery, 134465342, both exhausted quiet admission before a timed arm. Two earlier setup launches ended before scoring due to required test-source packaging and an unsupported disassembly option. The completed pair measures the first round under the registered limits. [Kew input registration](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](gtr-branch-root-arithmetic-20261205.json.gz)
