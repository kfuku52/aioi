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

The indexed production source incorporates the allocation-recovery changes. It passed all 108 macOS reference and 75 native Linux tests. The preceding recipient-mean production source also passed all 84 Release sanitizer and 75 native Linux tests. The common five-method suite verified all 560 outputs for each production build. [Verification and individual measurements](dtlx-spr-production-20261203.json.gz)
