# Independent confirmation of the aioi six-method comparison

The primary comparison used 1,200 new families across 12 equally sized strata. A separate replacement-transfer experiment used 400 eight-species MSC genealogies. All inputs contained 1,000 nt. Each method received the same NJ tree and sequences for a given family. The design and random seeds were fixed before generation. The original 120-family length series remains a distinct study. These runs used the 0.1.35-dev aioi release build and GeneRax 2.1.3 on one M2 Max. The earlier length series used aioi 0.1.24-dev. Both whole-command wall limits were 120 s. Timings come from one fresh run per input, one thread and up to eight simultaneous families.

Scientific inventory: 9600 scheduled fits, success 9600. The analysis checked key and file hashes, sample and event identities, independent unrooted RF calculations, resource measurements and native event replay. Common successes were 1200/1,200 in the main and 400/400 in the MSC panel.

## Main result

Mean normalised RF was 0.01105 under aioi DTL and 0.00807 under DTLX. The family-paired difference was -0.00298, with a stratified 95% bootstrap interval from -0.00387 to -0.00211. DTLX had lower RF in 48 families, equal RF in 1150 and higher RF in 2. The truth inventory contained 776 two-sided transfers in 319 families.

The following estimates use the fixed six-arm order. Transfer counts are TP/FP/FN. Wall, CPU and peak resident memory are per-family medians.

- GeneRax DL. RF 0.01549, correct root 0.689, T2 F1 0.000 (0/0/776), duplication F1 0.568, observable-loss F1 0.321, wall 0.541 s, CPU 0.520 s, RSS 12.2 MiB.
- GeneRax DTL. RF 0.01119, correct root 0.655, T2 F1 0.252 (342/1596/434), duplication F1 0.789, observable-loss F1 0.579, wall 0.549 s, CPU 0.530 s, RSS 12.2 MiB.
- aioi DL. RF 0.01479, correct root 0.693, T2 F1 0.000 (0/0/776), duplication F1 0.568, observable-loss F1 0.320, wall 0.540 s, CPU 0.510 s, RSS 11.7 MiB.
- aioi DLX. RF 0.01013, correct root 0.690, T2 F1 0.000 (0/0/776), duplication F1 0.659, observable-loss F1 0.465, wall 1.168 s, CPU 1.115 s, RSS 13.6 MiB.
- aioi DTL. RF 0.01105, correct root 0.666, T2 F1 0.294 (339/1193/437), duplication F1 0.790, observable-loss F1 0.616, wall 0.618 s, CPU 0.580 s, RSS 11.7 MiB.
- aioi DTLX. RF 0.00807, correct root 0.754, T2 F1 0.397 (319/514/457), duplication F1 0.796, observable-loss F1 0.716, wall 1.404 s, CPU 1.340 s, RSS 14.2 MiB.

Each generator includes 600 families.
- undated_forward. RF difference -0.00014 (-0.00042 to +0.00000), improved/tied/worse 1/599/0.
- finite_time_asymmetree. RF difference -0.00581 (-0.00758 to -0.00410), improved/tied/worse 47/551/2.

The DTLX minus DTL difference in directional transfer micro-F1 was +0.103 (paired stratified 95% interval +0.078 to +0.128). The two models produced identical rooted topologies in 999 families. In this subset, strict transfer micro-F1 was 0.345 for DTL and 0.416 for DTLX.

![Primary confirmation](validation/manuscript-confirmation-20261119/figures/figure6.png)

## Coalescent and replacement-transfer results

Transfer-free families: 200 common successes. Imposed donor–recipient pairs: 200 common successes. Among transfer-free families, 134 had rooted genealogies discordant with the species tree. Each positive contains a documented single-locus replacement between opposite root clades. The experiment has no biological X-event truth.

- GeneRax DL. Any transfer in 0/200 vertical families (0/134 discordant). Correct/reverse donor pair recovered in 0/0 of 200 positives. At least one incorrect donor pair in 0 positives. Any X in 0 vertical families.
- GeneRax DTL. Any transfer in 97/200 vertical families (97/134 discordant). Correct/reverse donor pair recovered in 135/28 of 200 positives. At least one incorrect donor pair in 106 positives. Any X in 0 vertical families.
- aioi DL. Any transfer in 0/200 vertical families (0/134 discordant). Correct/reverse donor pair recovered in 0/0 of 200 positives. At least one incorrect donor pair in 0 positives. Any X in 0 vertical families.
- aioi DLX. Any transfer in 0/200 vertical families (0/134 discordant). Correct/reverse donor pair recovered in 0/0 of 200 positives. At least one incorrect donor pair in 0 positives. Any X in 89 vertical families.
- aioi DTL. Any transfer in 101/200 vertical families (101/134 discordant). Correct/reverse donor pair recovered in 142/9 of 200 positives. At least one incorrect donor pair in 103 positives. Any X in 0 vertical families.
- aioi DTLX. Any transfer in 64/200 vertical families (64/134 discordant). Correct/reverse donor pair recovered in 121/10 of 200 positives. At least one incorrect donor pair in 91 positives. Any X in 95 vertical families.

Family-paired DTLX minus DTL differences with 95% bootstrap intervals were -0.185 (-0.235 to -0.135) for false transfer calls on vertical controls and -0.105 (-0.160 to -0.050) for correct direction on implanted transfers. The bootstrap resamples within each population-size stratum. The rate in a model lacking T is structurally zero. The panel uses one sampled allele per species, a balanced eight-tip topology and fixed terminal replacement. It tests the direction recorded for that mechanism.

![Coalescent confirmation](validation/manuscript-confirmation-20261119/figures/figure7.png)

![Twelve independent strata](validation/manuscript-confirmation-20261119/figures/figureS8.png)

[Preregistration and scripts](../benchmarks/manuscript_confirmation_20261119/) · [Family-level data and exact execution evidence](validation/manuscript-confirmation-20261119/).

## Additional software for a subsequent comparison

- AleRax addresses uncertainty in gene-tree topology by combining clades from per-family samples of sequence trees under an undated DTL model. Supply the same fixed species tree; estimate rates independently per family, preregister how sampled event histories become direction calls, and include the tree sampler in the wall and CPU budget. [Morel et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC10990685/)
- IQ-TREE 3 provides a sequence-only reference for unrooted RF and elapsed time. Its sequence likelihood under JC supplies no root or reconciliation events. [IQ-TREE 3](https://doi.org/10.1093/molbev/msag117)
- TreeFix-DTL with RANGER-DTL provides a parsimony-based alternative for directional events. Freeze rooting and tie handling, and charge estimation of the sequence tree, correction and reconciliation to the pipeline. [Bansal et al.](https://doi.org/10.1093/bioinformatics/btu806)
- Notung provides a targeted ILS control through multifurcations in the species tree. A fixed-tree experiment should give every method the same inferred gene tree, and the branch-collapse rule needs an independent definition. [Stolzer et al.](https://doi.org/10.1093/bioinformatics/bts386)

These prospective comparisons have no performance observations in this study.

Detailed benchmark records are listed in the [manuscript archive index](manuscript_benchmark_archives_20261123.md).
