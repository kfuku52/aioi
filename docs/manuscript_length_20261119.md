# Six-method manuscript comparisons, 19 November 2026

The alignment-length study follows the [frozen design](../benchmarks/manuscript_length_20261119/design.md). Six methods analysed identical sequences and the same NJ starting tree at each length. The 50- and 100-nt input alignments and starting trees match the original study byte for byte. The 250-, 500-, 750- and 1,000-nt inputs extend the same 120 families. The sequence simulation and event-generation tools are Python benchmark code in the repository. The native executable estimates the trees and events.

At the prespecified 1,000-nt endpoint, mean normalised RF was 0.01289 for aioi DTL and 0.00921 for DTLX. The paired difference was −0.00368 (stratified family-bootstrap 95% interval −0.00653 to −0.00119). Correct root splits increased from 73/120 to 88/120. Directional transfer F1 increased from 0.263 to 0.426. The models returned identical rooted trees at 96 loci, where the corresponding transfer F1 scores were 0.360 and 0.476. This conditional comparison describes the subset on which the estimates agreed. Median wall times at 1,000 nt were 0.71 and 1.76 seconds. All 4,320 ordinary searches completed on the M2 Max, with one timed replicate per input. The original Linux estimates use a different timing design and are reported separately.

The six-method marker inventory contains all 1,698 planned fits on the original ape and bird registries. Ordinary search recovered strict marker-matched X at 22/58 ape and 2/26 bird discordant loci with either X-enabled model. The 1,440-fit coalescent-only comparison had 13 partials. All 672 release-panel searches completed on 112 inputs derived from 20 families. Natural-transfer families, yeast copy labels and held-out protein alignments test different predictions. Evidence of a topology improvement in a simulation does not generalise to every empirical endpoint.

[Family-level outcomes, input alignments, full event records, protocol, summaries and the per-method status inventory](validation/manuscript-length-20261119/).

Detailed benchmark records are listed in the [manuscript archive index](manuscript_benchmark_archives_20261123.md).
