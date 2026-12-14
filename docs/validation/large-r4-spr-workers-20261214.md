# Eight workers for large radius-four SPR scans

## Scope

The local SPR sequence scorer previously capped a request for eight
workers at four on large trees. With four FreeRate categories, at
least 4,096 tips and radius four, the scorer can now use all eight
for independent cuts. A full team stays alive across pattern blocks
in a batch. Site preparation uses at most one worker per two patterns.
The order of sites within each cut and the order of candidate scores
are unchanged. An explicit CPU or memory budget keeps the old cap.
Protein scoring requires the existing large-tree vectorized kernel.

The 4,096-tip unit test compares the parallel scores with full serial
likelihood evaluations, including later batches.
It checks eight and 32 workers on DNA, and eight and 16 workers
where the protein path is available.

## Paired measurements on December 14, 2026

The control is Aioi 0.1.57-dev at `4429a289`. The candidate adds
only the scorer and test changes in this commit. The [raw measurements](large-r4-spr-workers-20261214.json)
record the exact arguments, input hashes, build identities and output
digests. Shirokane build 135726662 used GCC 13.2 in Release mode.
Each comparison used eight bound physical cores in a single allocation,
with the control first and the candidate first in successive pairs.
The labels `base` and `skip` in the receipts identify control and candidate.
Each arm ran twice. The table reports the higher peak process RSS and
arithmetic means for the other measurements. The other busy cores column
estimates competing CPU seconds on the allocated cores per elapsed second.
Positive savings mean less elapsed time.

The three empirical Kew 4.0 alignments have 10,000 tips each. Kew4471
has 1,416 nucleotide sites (1,414 patterns) and 472 translated sites.
Kew4757 has 195 amino acid sites. We used the same input files as the
separate published-version comparison, with independent binaries,
timing and stopping rules. Each sequence-only search used seed zero,
a fixed root, radius four, a 100,000 round ceiling and one of two budgets.

* ML fits model parameters and branch lengths, with at most 1,500,000
  evaluations and 2,400 seconds per run.
* Fixed retains the specified rates, weights and branch lengths to
  emphasize topology scoring, with 160,000 evaluations and 1,200 seconds.

All 24 Shirokane runs returned partial results at the evaluation limit
(exit 6). The ML protein searches used 1,499,999 evaluations. No runs
failed, timed out or went missing. All six comparisons matched exactly
on likelihood components, fitted diagnostics, labelled Newick and
ordered search traces. Independent unrooted RF between builds was zero
in every comparison. RF to the start measures tree movement. There is
no known true tree for these inputs.

| Job | Input | Fit | Midpoint s | Saved | Wall s | Saved | CPU s | Peak MiB | Other busy cores | Both log likelihoods | RF to start |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135726665.27 | Kew4471 GTR+R4 | ML | 26.83 → 20.75 | +22.7% | 273.90 → 280.56 | -2.4% | 700.2 → 701.9 | 2,686.5 → 2,686.5 | 4.0 → 4.2 | -1523689.071450 | 8 |
| 135726665.28 | Kew4471 LG+R4 | ML | 50.00 → 32.30 | +35.4% | 471.12 → 444.46 | +5.7% | 1,322.7 → 1,337.4 | 2,826.4 → 2,830.9 | 2.2 → 1.7 | -580682.282369 | 6 |
| 135726665.29 | Kew4757 LG+R4 | ML | 22.36 → 15.83 | +29.2% | 769.50 → 573.58 | +25.5% | 1,347.5 → 1,019.4 | 1,795.1 → 1,800.1 | 4.4 → 4.2 | -216369.946921 | 8 |
| 135780705.27 | Kew4471 GTR+R4 | fixed | 20.65 → 16.10 | +22.1% | 32.70 → 28.24 | +13.6% | 71.7 → 78.9 | 4,022.9 → 4,022.8 | 1.9 → 1.1 | -1586178.804878 | 8 |
| 135780705.28 | Kew4471 LG+R4 | fixed | 79.59 → 78.10 | +1.9% | 124.22 → 119.58 | +3.7% | 377.2 → 371.5 | 6,613.7 → 6,613.7 | 1.7 → 1.4 | -591512.289896 | 4 |
| 135780705.29 | Kew4757 LG+R4 | fixed | 34.84 → 31.55 | +9.4% | 111.92 → 102.85 | +8.1% | 357.3 → 353.7 | 3,300.8 → 3,306.1 | 1.9 → 1.4 | -226768.620383 | 6 |

## Interpretation

Both run orders shortened midpoint scoring on all three ML inputs.
The reductions in mean phase time range from 22.7% to 35.4%.
Fixed-parameter tests reduced elapsed time in all six run orders.
The overall ML effect depends on time spent in other phases.

* Kew4471 DNA took 2.4% longer overall with ML. Branch optimization
  grew from 175.09 to 201.20 seconds in the first pair. Its second
  pair saved 0.7% overall. With fixed parameters both pairs were faster
  despite using more CPU seconds.
* Kew4471 protein saved 5.1% and 6.2% overall with ML. The candidate
  encountered less competing work on average.
* Kew4757 protein had a slow first ML control, with 499.18 seconds in
  branch optimization compared with 317.89 seconds on its repeat.
  Overall savings were +43.3% and −5.8%. The mean overstates the
  evidence for a repeatable gain.

An independent Apple M2 Max run of the same fixed DNA workload
used the two installed Release binaries, eight threads and both orders.
All four runs reached 160,000 evaluations with identical scores, trees,
diagnostics and traces, and RF zero within the comparison. Midpoint
time fell from 13.225 to 11.916 seconds and elapsed time from 19.635 to
18.345 seconds. CPU time rose from 46.595 to 56.840 seconds and peak RSS
from 5,212.6 to 5,338.5 MiB. Cores were unpinned and competing load
was unmeasured on this host.

These trials establish a phase improvement under bounded search.
The effect on elapsed time through ordinary stopping at 10,000 tips
remains open. The [five-method comparison](../five_method_comparison.md)
checks downstream results on the standing single-worker suite.

## December 15 follow-up at 10,000 tips

Eight additional comparisons on Shirokane returned all 32 scheduled
processes. Each ran in control, candidate, candidate, control order on
the same eight physical cores per task. All 32 were partial, with exit
6 at the evaluation cap. No timeouts, failures or missing records.
Each arm allowed 1,500,000 evaluations, 100,000 rounds and 2,400 s.
The DNA fits charged the full evaluation allowance. Protein fits
stopped one evaluation short. All four runs per task matched in
scores, fitted diagnostic fields, ordered traces and trees including
lengths. All paired RF distances were zero. The [checked table](large-r4-followup-20261215.tsv)
lists mean CPU and wall seconds, competing core equivalents and
the larger process RSS of two runs per arm. The columns headed
`base` and `skip` are control and candidate respectively.

Simulation B used joint DTL ML at a fixed root with radius-four SPR,
768 nucleotides or 256 amino acids. The Kew inputs used sequence-only
ML with 472 or 195 protein patterns. The 10,000-tip generating tree
is known only for Simulation B. Neither group estimates the time to
a normal stop.

| Study | Input | Change | Wall s | Peak MiB | Other cores |
| --- | --- | --- | --- | --- | --- |
| sim12 | Simulation B GTR+R4 | Eight cut workers | 141.82 → 130.06 | 1880 → 1880 | 2.62 → 2.00 |
| sim12 | Simulation B LG+R4 | Eight cut workers | 267.21 → 252.46 | 2540 → 2542 | 2.13 → 2.03 |
| bands12 | Kew4471 | Wider branch teams | 320.92 → 334.58 | 2825 → 2823 | 2.05 → 2.15 |
| bands12 | Kew4757 | Wider branch teams | 271.54 → 264.07 | 1796 → 1794 | 1.75 → 1.75 |
| lgcache12 | Kew4757 | Reuse unchanged-child projections | 270.50 → 266.25 | 1795 → 1797 | 2.19 → 2.38 |
| combo12 | Kew4471 | Both branch changes | 333.89 → 341.55 | 2829 → 2831 | 0.86 → 0.83 |
| combo12 | Kew4757 | Both branch changes | 293.97 → 283.96 | 1794 → 1794 | 3.68 → 3.33 |
| combo12 | Simulation B LG+R4 | Both branch changes | 208.63 → 200.65 | 2536 → 2535 | 3.26 → 3.12 |

The simulation comparison of `4429a289` and `811b8114` reduced SPR
midpoint time from 5.50 to 3.42 s on DNA and 35.80 to 22.35 s on
protein. Both had RF 112 to truth. On DNA the concurrent load fell
by 0.62 cores and CPU seconds rose slightly. The whole-process
difference cannot be attributed entirely to this change.
The other three studies were experimental variants of `811b8114`.
Wider branch teams slowed Kew4471 in both tests. With projection reuse
alone, Kew4757 branch work fell from 153.39 to 143.92 s and total CPU
fell from 701.31 to 672.35 s. The small wall change warrants a repeat
on more than one input. These additional branch changes remain experimental.
