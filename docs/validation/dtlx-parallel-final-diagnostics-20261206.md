# Parallel changed-rate diagnostics for large eta-zero DTLX fits

Large constant-undated DTLX inference can use four workers for the changed DTL rates in the final diagnostic report when the fitted eta is exactly zero. The path requires at least 8,192 gene copies, at least 1,999 species-tree nodes, four or more requested workers and the default memory policy. Each changed-rate point has a fresh backend. Fitted-rate and eta slice points use the active incumbent in their established order. The diagnostics preserve the original output order, logical counts, and the first diagnostic error. Numerical inference and independent final verification use the established paths.

## Isolated diagnostics

Native job 134473097 reconstructed the signed Simulation A 10,000-copy and 1,000-species fitted endpoint. The 26 diagnostic coordinates and scores matched the archived ordinary CLI, including 11 finite and seven null changed-rate points. The reconstruction contains no optimizer history, so its trial counters reflect the diagnostic-only invocation. In the serial diagnostic, the 18 changed-rate points accounted for 7.61 seconds, with the longest taking 1.47 seconds.

| Order, job 134473368 | Serial → four-worker diagnostic elapsed, s | Serial → four-worker GNU CPU, s | Serial → four-worker GNU peak RSS, KiB |
| --- | ---: | ---: | ---: |
| Serial first | 17.4242 → 11.8997 | 18.63 → 18.77 | 1,394,072 → 1,660,976 |
| Four workers first | 17.4236 → 11.8953 | 18.63 → 18.76 | 1,394,072 → 1,660,976 |

The two quiet orders each saved about 5.53 seconds. The complete diagnostic objects matched between arms. The isolated process peaked 260.65 MiB higher with four workers. [Machine-readable evidence](dtlx-parallel-final-diagnostics-20261206.json.gz)

## Full native CLI

Job 134474106 ran the baseline and candidate on the same eight pinned HC014 cores with the same inputs, bundled BEAGLE libraries and requested workers. Both fixed-branch, auto-eta, all-root GTR+R4/DTLX arms reached the configured round limit, with 83,388 charges, 39,994 root placements and 39,992 NNI proposals. The model, Q, complete parameter diagnostics, trace, gene tree, objective and fresh DenseLU8 verification matched. The pre-diagnostics structured-solve counts were 106,464 and 107,866. The run records those physical counters before invoking the changed diagnostics.

| CLI metric | Baseline | Four-worker diagnostics |
| --- | ---: | ---: |
| Diagnostic elapsed, s | 17.4811 | 11.8683 |
| GNU process wall, s | 299.49 | 298.99 |
| GNU process CPU, s | 1,074.70 | 1,094.52 |
| GNU peak RSS, KiB | 2,795,028 | 2,795,672 |
| Competing core activity | 19.316% | 25.367% |

The diagnostic interval was 5.61 seconds shorter, consistent with the paired isolated measurements. Whole-process wall differed by 0.50 seconds in this one pair. Peak RSS rose by 644 KiB. Focused native controls verified positive-eta and explicit-memory serial dispatch, worker cache budget and timing inheritance, invalid-input null output and logical error precedence. Two earlier setups were omitted before any timed arm because of a cluster Git library failure and an unchanged binary detected after an overlay build. [Machine-readable evidence](dtlx-parallel-final-diagnostics-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-parallel-final-diagnostics-20261206.json.gz)
