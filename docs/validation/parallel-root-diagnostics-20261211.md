# Parallel independent conditional root diagnostics

The independent root table uses the same dense-solver worker policy as
final score verification. The worker scope covers the directional score
table. Normalization, root order and output retain the same values and
ordering. Explicit-memory and unqualified runs retain their existing
worker limits.

## Shirokane fixed-work comparison

Both pairs pinned eight physical cores on pca15 and requested conditional
root support. Each X1 simulation has 10,000 gene copies and 1,000 species.
X1 B used GTR+R4 and 1,536 nucleotides, and X1 A used LG+R4 and 768 amino
acids. The comparison used the same starting tree and an evaluation
ceiling per pair. The fitted likelihoods, models, returned trees and RF
matched. The full ordered root-support JSON objects matched byte for byte
within each pair, including the tree text and conditional weights.

| Job | Input | Root diagnostics s | Total wall s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135268501 | X1 B GTR+R4, 240,000 evaluations | 430.54 → 199.39 | 692.24 → 457.05 | 791.06 → 757.04 | 2730.62 → 2730.56 | 128 |
| 135268502 | X1 A LG+R4, 239,999 evaluations | 417.68 → 218.10 | 741.64 → 573.44 | 1088.13 → 1081.85 | 5531.31 → 5531.31 | 122 |

Mean competing activity on the pinned cores was 1.98 → 1.01 equivalents
in GTR+R4 and 1.53 → 1.27 in LG+R4. The LG pair ran candidate-first.
These are verified evaluation-limited endpoints. The independent
streaming check read both original run files while the archives were
being assembled. Each run file was about 2.2 GB. The root report SHA-256
was `c760cc52f23e2e61823c717d8a12b6b17d0d65f32233628af2032b1c2cc60046`
for GTR and `554c1e3e374fe41481b85bee5e7d7ae6452f18e0831f10cc7d8d319705286ac4`
for LG. The same check compared the parameter diagnostics and fitted
state fields. The streaming check logs are jobs 135269653 and 135269654.

The local Release/reference build passed 111 CTests and all 560 standing
rows. Jobs 135269499, 135269502 and 135269503 compare the current build
on Shirokane AArch64 and x86-64.
[Standing five-method comparison](../five_method_comparison.md)
