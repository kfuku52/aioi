# Empirical 10,000-species paired coding-locus control

The frozen Kew Tree of Life release 4.0 locus 4471 is D2HGDH. Its published 1,416-nt alignment and gene tree each contained 16,594 angiosperm samples. We required at least 236 unambiguous codons, whole-codon gaps, no explicit stop codon under the standard genetic code, and an unambiguous species/accession suffix in the gene tree. Of 11,526 eligible species, the first 10,000 in SHA-256 order of the deposited FASTA header with a fixed prefix form the sample. Both models use the same specimens, published gene topology and initial numerical branch lengths. Protein has 472 aligned amino acid columns. One gene per species makes this a sequence-only control. The published tree provides a common starting point. [Release](https://sftp.kew.org/pub/treeoflife/releases/4.0/) · [Reproduce inputs and run command](../../../benchmarks/cpu_budget_r4/README.md#empirical-10000-species-sequence-only-control)

## Same search CPU ceiling

Each run used one worker, the ordinary sequence-only radius four and a 120 CPU-second search cap on a shared Apple M2 Max. The second binary changes branch-sweep order only in a separate unlimited-radius path. All four runs exhausted the CPU budget during branch optimization, exported a verified partial and made zero topology proposals. All four unrooted RF distances from the published topology were zero.

| Model | Executable | Evaluations | Branch updates | Final sequence lnL | Process CPU s | Wall s | Peak GiB |
|---|---|---:|---:|---:|---:|---:|---:|
| GTR+R4 | 6d9720bd | 587,894 | 29,725 | -1583880.720252 | 121.9 | 130.4 | 5.50 |
| GTR+R4 | Interleaved prototype | 606,886 | 30,629 | -1583872.590967 | 122.0 | 143.0 | 8.55 |
| LG+R4 | 6d9720bd | 279,615 | 13,526 | -584584.660715 | 126.2 | 133.6 | 8.36 |
| LG+R4 | Interleaved prototype | 255,963 | 12,328 | -585147.163709 | 126.3 | 137.9 | 6.93 |

## Paired evaluation caps

We used the smaller observed work count for each model, removed the CPU cap, and ran each binary afresh. Both binary pairs reproduced the exact serialized tree including branch lengths, the fitted model, the substitution matrix and the independently verified log likelihood. All four returned verified partials at the evaluation limit. A CPU cutoff can interrupt a branch update at a different point from an evaluation cutoff. For GTR, the original slower timed run completed 29,725 updates, and both fixed-work runs completed 29,726. This accounts for the 0.0012 log-unit difference between that timed state and the replay at the same count. A single wall or CPU observation per arm gives no estimate of speedup.

| Model | Executable | Evaluations | Branch updates | Final sequence lnL | Process CPU s | Wall s | Peak GiB |
|---|---|---:|---:|---:|---:|---:|---:|
| GTR+R4 | 6d9720bd | 587,894 | 29,726 | -1583880.719050 | 125.0 | 169.5 | 4.67 |
| GTR+R4 | Interleaved prototype | 587,894 | 29,726 | -1583880.719050 | 124.5 | 130.8 | 5.52 |
| LG+R4 | 6d9720bd | 255,963 | 12,328 | -585147.163709 | 115.1 | 120.4 | 7.20 |
| LG+R4 | Interleaved prototype | 255,963 | 12,328 | -585147.163709 | 124.5 | 170.9 | 6.64 |

There were eight verified partials, zero missing runs, zero failures and zero wall timeouts across these two comparisons. The public-input preparation reproduced all alignment, tree, mapping and label-map checksums in a separate directory. The suite also registers 300-second unlimited-radius runs to exercise the changed scheduling path. [Measurements](measurements.json) · [Registered suite and source hashes](../../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

## Unlimited-radius search and the GTR stopping boundary

With an explicit SPR radius of zero, the experimental schedule moves the second full branch sweep from before the first SPR proposals to immediately after them. On the 10,000-species Kew GTR+R4 alignment, three pairs received 300 search CPU seconds per fit. Every fit retained the published topology. Repeats used opposite execution orders on the same shared host.

| CPU pair | Evaluations, baseline / interleaved | Sequence lnL, baseline / interleaved | Difference |
|---|---:|---:|---:|
| Initial comparison | 776,221 / 776,185 | -1535596.329 / -1541293.158 | -5696.829 |
| Repeat, baseline first | 776,151 / 776,127 | -1541337.613 / -1541545.159 | -207.545 |
| Repeat, prototype first | 776,026 / 776,010 | -1543339.346 / -1543339.346 | +0.000 |

The two evaluation counts from the initial pair were then used as exact ceilings for **both** executables. At 776,185 evaluations, both returned −1,541,293.158067. At 776,221, both returned −1,535,596.328987. At each ceiling the serialized tree including branch lengths, fitted model, substitution matrix and score agreed exactly. The additional 36 parameter trials account for the entire initial 5,696.829 difference in log likelihood. The two ceilings provide deterministic regression cases for model-evaluation changes.

The LG+R4 comparison at the same 300-second ceiling went from -580,955.122 to -580,758.382 (+196.740), with 0 and 3 accepted SPR moves. It has one run per schedule. All twelve fits in this section returned verified partials at the registered limit, with zero failures, missing runs or wall timeouts. [Commands, fitted parameters, work, CPU, wall, peak RSS and hashes](radius0_boundary.json)

To reproduce the schedule comparison, build the baseline from `6d9720bd`, apply the [experimental patch](interleaved-sweeps.patch) to a separate copy and rebuild with the same flags. Use the registered Kew sequence-only command with `--spr-radius 0`. For the deterministic replay, remove the CPU limit and set `--max-evaluations` to 776185 or 776221.
