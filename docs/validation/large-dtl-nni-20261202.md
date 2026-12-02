# Rooted NNI reconciliation at 10,000 tips

On two simulated 10,000-tip families, a prototype that shares the original DTL subtree likelihoods among NNI candidates reached exactly the same fixed-work endpoints in all four comparisons. It improved three Mac timings and increased the fourth. Protein peak memory increased by 1.1–1.2 GiB in full inference. The results below cover one paired run per family and model on a shared Apple M2 Max. [Search archives, source and executable digests, numerical checks](large-dtl-nni-20261202.json.gz)

| Family | Model | Evaluations | Candidate topologies | Wall, s | CPU, s | Peak RSS, MiB | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | GTR+R4 | 710,000 | 20,010 | 178.67 → 147.99 | 282 → 287 | 2,246 → 2,433 | 100 |
| A | LG+R4 | 640,000 | 20,005 | 574.76 → 452.75 | 1,024 → 1,000 | 3,073 → 4,155 | 188 |
| C | GTR+R4 | 633,500 | 19,111 | 293.23 → 246.68 | 284 → 289 | 2,228 → 2,438 | 74 |
| C | LG+R4 | 640,000 | 20,011 | 409.86 → 458.00 | 1,199 → 1,217 | 3,139 → 4,409 | 218 |

Both sides used the same experimental improvement to the baseline clade cache, eight requested workers, 1,000 species, 10,000 gene copies and screened starting trees. DNA had 768 sites and protein had 256. The process included parameter fitting, all-edge root search, branch-length optimization, topology search and final verification. Each process entered its first search round and reached its evaluation ceiling before that round ended. The progress traces recorded one round start and zero round ends. All eight wrote verified partial results and returned exit 6. No process reached the stopping rule for convergence, failed, timed out or was missing. Within each pair, the tree with lengths, complete model, reconciliation state, native scores, search trace, candidate counts and branch updates matched.

For zero-eta DTL, a rooted NNI preserves every subtree except the two changed joins and their ancestors. Each worker evaluates that path with the ordinary ordered join and its own rate-dependent solver. Independent scans checked 177,968 proposals, including eight complete 19,996-move neighborhoods on three 10,000-tip inputs and a second root. Every score matched ordinary evaluation bit for bit. On the smaller empirical trees 1,638 dense checks differed by at most 1.96 × 10⁻¹¹.

A second prototype stores one row for each distinct ordered pair of original child rows. In eight short comparisons covering four trees or rootings and two rate sets, both implementations reproduced every score. Peak memory of the standalone scoring and verification process fell from 305–310 MiB to 231–247 MiB. These measurements cover 1,024 proposals per arm. The full-inference memory measurements in the table use the first prototype. The ordered-row implementation also reproduced 960 ordinary and dense comparisons on repeated species mappings, varied detection, two origin priors, and finite and impossible events. On 210 injected allocation failures from the owner or worker threads, retrying the same move recovered the uninterrupted score stream.
