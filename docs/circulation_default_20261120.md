# Default gene-root reporting with non-reversible DNA evidence

In 0.1.37-dev, `--root-evidence auto` combines the sequence and reconciliation likelihoods to report support across candidate root edges. It applies to mixed-root, constant-rate DNA (JC, HKY or GTR) with constant undated DTLX when root diagnostics are enabled and no memory limit is requested. Each gene family supplies its own alignment and fitted parameters. The usual likelihood search supplies the unrooted topology, branch lengths and primary rooted gene tree. Read `root_support.roots[].weight` for the conditional probability of each midpoint rooting. All other supported configurations use the existing reconciliation evidence under `auto`.

The transfer results motivated a distinction between two questions. The most strongly supported root identifies an orientation for the gene tree. A directed transfer also requires the correct donor and recipient gene clades and species branches. A better root can strengthen support for a wrong transfer history. The automatic mode therefore uses the existing reconciliation root weights, reported in `event_sampling_weight`, to sample histories for duplication, transfer, loss and local discordance. To use joint weights for both questions, specify `--root-evidence joint`. Use `--root-evidence reconciliation` to restore the previous root report. With `--root-support off` the default skips the non-reversible calculation entirely. [Likelihood definition and first benchmark](nonreversible_roots_20261120.md)

## Independent simulation

We generated 432 new gene-family histories and species trees with seeds disjoint from the development study. Each of four alignment conditions contributed 108 families, stratified over two event generators and six regimes. The matched model had a stationary A→C→G→T→A circulation, forward or reversed. An alternative circulation exchanged the G and T states. The GC-shift condition placed opposite equilibrium compositions on the two sides of the generating root. Each family had 1,000 new DNA sites. All methods for a family shared the alignment, starting tree and fitted DTLX state from ordinary search. Event calls used 256 draws and the published 35% threshold. [Registered decision and resource limits](../benchmarks/circulation_default_20261120/design.md) · [Input and binary receipts](validation/circulation-default-20261120/run.json)

| Sequence condition | Reconciliation root accuracy ↑ | New default root accuracy ↑ | Directed T2 F1, both defaults ↑ | False T2 calls, both defaults ↓ |
| --- | ---: | ---: | ---: | ---: |
| Reversible JC | 71.30% | 71.30% | 38.57% | 35 |
| Matched circulation | 75.93% | **92.59%** | 45.71% | 19 |
| Alternative circulation | 75.00% | 75.00% | 38.98% | 25 |
| Opposing GC shifts | 71.30% | 71.30% | 39.66% | 24 |

The matched gain was +16.67 percentage points (paired 95% family bootstrap interval +8.33 to +25.00). The positive result is specific to the modelled circulation. Root credit, including fractional credit for ties, matched the control in the other three conditions. Every default D/T2/X and loss call and vote count matched the previous reporting rule across 432 families. When joint weights were explicitly applied to event calls as well, the matched panel gained two true transfers (24 to 26) and five false transfers (19 to 24), giving 46.43% F1. That reproduced the trade-off observed during development. All families completed. Failed, partial, missing and timed-out counts were zero. The measurements concern post-search reporting on simulations. Performance on naturally occurring substitutions remains to be established. [Per-family results](validation/circulation-default-20261120/families.jsonl.gz)

![Conditional root recovery and reporting time](validation/circulation-default-20261120/comparison.png)

The timing boxes show the previously implemented and optimised joint-reporting passes on the same fitted states. Whiskers use 1.5 IQR. Statistics retain every family. [Vector figure](validation/circulation-default-20261120/comparison.pdf)

## Computation

The reversible component of the five-point circulation model has the same likelihood at every root on the fixed tree. The reporter reuses the final verified sequence log likelihood for that component. Each of the four remaining components precomputes a joint distribution of endpoint states per edge from the half-edge transition matrix H and stationary frequencies π. Each site's contribution is a bilinear product with Hᵀ diag(π) H. This integrates over the midpoint state once per branch and generator. The reporter borrows the fitted likelihood's global compressed patterns, including ambiguity masks and multiplicities, after the numerical search workspace has been released. [Independent pruning oracle](../reference/verify_circulation_roots.py) · [Pattern reuse check](../benchmarks/circulation_default_20261120/pattern-reuse.md)

## Time and memory

The isolated all-edge calculation used 26.4% less wall time than the first implementation (95% paired reduction interval 26.1% to 26.8%). Every edge was compared with the original implementation. The largest absolute difference in sequence log likelihood across the 432 fitted families was 8.2e-12; the largest change in root probability was 6.3e-13. All explicit joint loss and D/T2/X calls and their votes matched the earlier binary. Pre- and post-pattern-reuse endpoints also agreed on every family. [Kernel measurements](validation/circulation-default-20261120/kernel.json) · [Reproduction checks](validation/circulation-default-20261120/checks.json)

On 48 prespecified families, the summed fixed-state process wall time with explicit joint evidence changed by -4.42% (paired 95% interval -5.18% to -3.49%). This includes startup, reconciliation, event sampling and output. For full ordinary DTLX search the previous reconciliation default and the new automatic default used 77.06 and 77.07 family-seconds, respectively (+0.02%, paired interval -0.48% to +0.53%). Median peak RSS was 13.45 and 13.80 MiB. Family pairs used identical inputs and one core per process on an Apple M2 Max. The scientific comparison used six concurrent families and the isolated kernel timings ran serially. [Family-level timing and resource use](validation/circulation-default-20261120/summary.json)

Large fixed-tree evaluations spend a larger fraction of their time on root reporting. The following timings are averages of two measured whole processes per setting after warm-up, eight species, constant JC, and no event draws. They describe these fixtures only. The old joint and new auto columns evaluate the same sequence-informed root weights. [Raw scale checks](validation/circulation-default-20261120/scale.json)

| Tips | Sites | Reconciliation (s) ↓ | Old joint (s) ↓ | New auto (s) ↓ | Peak RSS, reconciliation / old joint / auto (MiB) ↓ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 64 | 1,000 | 0.034 | 0.060 | 0.054 | 9.7 / 10.2 / 10.0 |
| 64 | 4,000 | 0.046 | 0.145 | 0.123 | 28.8 / 26.8 / 27.0 |
| 256 | 1,000 | 0.399 | 0.516 | 0.489 | 32.0 / 30.2 / 31.9 |
| 256 | 4,000 | 0.433 | 0.903 | 0.802 | 83.5 / 85.5 / 84.9 |

## Reproduction

Build the original opt-in binary from b1e6187. With the development scientific Python environment, run `confirm.py PREVIOUS FINAL`, `scale.py PREVIOUS FINAL` and `readout.py` under `benchmarks/circulation_default_20261120/`. The archived inputs can also be regenerated with `panel.py` in an empty output directory. `kernel.cpp` links against the respective static core and BEAGLE library; compile the baseline with `AIOI_PREVIOUS_CIRCULATION`, then run `kernel.py OLD_PROBE NEW_PROBE`. Each probe uses one warm-up and seven measured calls on the same tree. Release, installed CLI, ASan/UBSan, the independent SciPy reference and the standing five-method checks are recorded in the [delivery evidence](validation/circulation-default-20261120/checks.json).
