# DTLX SPR reconciliation on the 502-copy plant family

Reusing recipient means reduced the median time of the full eight-core DTLX search from 1,661 to 1,392 seconds on DNA and from 2,180 to 1,889 seconds on protein. The tree, fitted coefficients, native sequence and reconciliation likelihoods, evaluation counts and full accepted search trace agreed in all five pairs. Independent endpoint profiles agreed in every pair. [Run inventory, executable hashes, scores and five-method verification](dtlx-spr-production-20261203.json.gz)

| Model | Paired repetitions | Wall, s | CPU, s | Peak process RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 3 | 1,661.09 → 1,391.85 | 2,184 → 1,920 | 572.5 → 572.8 |
| LG+R4 | 2 | 2,180.08 → 1,889.09 | 3,270 → 2,918 | 808.5 → 808.0 |

Each repetition ran both executables sequentially in the same eight-physical-core Shirokane allocation. Order alternated. The family was Triphyophyllum OG0000042, with 502 gene copies from 24 species, 1,503 nucleotide positions and 501 amino-acid positions. Each alphabet used its IQ-TREE starting topology and the same adaptive SPR and search stopping settings in both programs. All ten searches reached their stopping rule and all ten independent profiles finished. Zero runs were missing, failed, partial or timed out.

The optimized DTLX calculation retains up to 256 recent per-species recipient-mean vectors. The key identifies an immutable inside likelihood within the current model parameter generation. The optimization applies to positive-eta transfer scoring on eligible families with 31–62 species-tree nodes and sufficient cache capacity. The reserved slots and their storage count against the configured inside-cache allowance. Fitting a new parameter generation creates a fresh table. The timed executables isolate the cache change. The integrated build includes the subsequent allocation-recovery and lower-worker zero-eta changes and passed 108 macOS reference tests. [Standing five-method comparison](../five_method_comparison.md)

## Compact cache lookup

An unordered index for pairs of immutable subtree identifiers and a direct link from each entry to its eviction record shortened the median GTR+R4 DTLX search from 1,423.23 to 1,233.99 seconds (13.3%). Median process CPU fell from 1,954.54 to 1,770.14 seconds and median peak RSS from 572.42 to 571.91 MiB. Each of three paired eight-physical-core allocations ran the recipient-mean baseline, indexed version and an experimental parallel scorer. The three indexed searches reproduced every baseline score, fitted tree, work count, accepted move and independently profiled endpoint. All nine DNA runs and all four protein runs completed and were independently profiled. Protein compared the baseline and parallel prototype, so the isolated index effect on LG+R4 remains unmeasured.

The indexed production source incorporates the allocation-recovery changes. It passed all 108 macOS reference tests, 84 Release ASan/UBSan tests and 75 native Linux tests. The preceding recipient-mean production source also passed all 84 Release sanitizer and 75 native Linux tests. The common five-method suite verified all 560 outputs for each production build. [Verification and individual measurements](dtlx-spr-production-20261203.json.gz)

## Independent SPR reconciliation workers

For eligible unrestricted SPR scans on 500–999 gene copies, eight available workers can score positive-η DTLX placements in six contiguous chunks while two workers score sequence data. The reconciliation workers share the configured cache-byte allowance. Results reach the search in the original candidate order. Contending moves still receive an ordinary full-objective check.

On the 502-copy DNA family, the indexed single-cursor scorer took a median 1,233.99 seconds and the parallel prototype took 673.10 seconds in the same three allocations. CPU was 1,770.14 versus 1,778.08 seconds, and peak RSS was 571.91 versus 570.88 MiB. On protein, the earlier recipient-mean baseline took 1,896.80 seconds and the indexed parallel prototype took 1,075.75 seconds in two paired allocations. This protein comparison includes both the indexing and parallel changes. All 13 timed fits reached the configured stopping rule, with identical fitted likelihoods, complete traces, work counts and independent profiles within each allocation.

The integrated workers now resume at the first unpublished proposal after a worker or scheduling allocation failure. In nine fault cases the prototype recovered once and the repaired implementation recovered all nine times. The repaired and prototype workers produced identical score and move streams on all 3,903,674 placements across four real gene trees and rootings. All 487 sampled ordinary rescoring checks matched exactly. The integrated executable passed 109 macOS reference tests, 85 Release ASan/UBSan tests, 76 native Linux tests and the five-method suite. The worker repair independently passed all 85 sanitizer tests before integration with large-clade retention.

At registration, two paired study names omitted the worker’s DTLX selector. Their eight arms retain their actual zero-η DTL designation. Eight separately registered DTLX arms cover the repaired worker in both alphabets and both allocation orders. All eight were pending at this snapshot. [Search, recovery and build records](dtlx-spr-production-20261203.json.gz)
