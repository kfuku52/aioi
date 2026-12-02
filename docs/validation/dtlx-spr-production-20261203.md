# DTLX SPR reconciliation on the 502-copy plant family

Reusing recipient means reduced the median time of the full eight-core DTLX search from 1,661 to 1,392 seconds on DNA and from 2,180 to 1,889 seconds on protein. The tree, fitted coefficients, native sequence and reconciliation likelihoods, evaluation counts and full accepted search trace agreed in all five pairs. Independent endpoint profiles agreed in every pair. [Run inventory, executable hashes, scores and five-method verification](dtlx-spr-production-20261203.json.gz)

| Model | Paired repetitions | Wall, s | CPU, s | Peak process RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 3 | 1,661.09 → 1,391.85 | 2,184 → 1,920 | 572.5 → 572.8 |
| LG+R4 | 2 | 2,180.08 → 1,889.09 | 3,270 → 2,918 | 808.5 → 808.0 |

Each repetition ran both executables sequentially in the same eight-physical-core Shirokane allocation. Order alternated. The family was Triphyophyllum OG0000042, with 502 gene copies from 24 species, 1,503 nucleotide positions and 501 amino-acid positions. Each alphabet used its IQ-TREE starting topology and the same adaptive SPR and search stopping settings in both programs. All ten searches reached their stopping rule and all ten independent profiles finished. Zero runs were missing, failed, partial or timed out.

The optimized DTLX calculation retains up to 256 recent per-species recipient-mean vectors. The key identifies an immutable inside likelihood within the current model parameter generation. The optimization applies to positive-eta transfer scoring on eligible families with 31–62 species-tree nodes and sufficient cache capacity. The reserved slots and their storage count against the configured inside-cache allowance. Fitting a new parameter generation creates a fresh table. The timed executables isolate the cache change. The integrated build includes the subsequent allocation-recovery and lower-worker zero-eta changes and passed 108 macOS reference tests. [Standing five-method comparison](../five_method_comparison.md)
