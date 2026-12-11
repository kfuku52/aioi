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
rows. Native job 135269500 independently verified all 560 standing rows
and all 336 fitted states, diagnostics and ordered search traces. Job
135269499 replays the large Shirokane AArch64 inputs. Jobs 135270572 and
135270573 replay them on x86-64 using streamed report digests.
[Standing five-method comparison](../five_method_comparison.md)

In the installed AArch64 GTR+R4 replay 135269499, the original
240,000-evaluation endpoint and RF 128 matched. Root diagnostics
took 398.47 → 198.54 seconds, whole elapsed 551.20 → 350.67 seconds,
and process CPU 746.10 → 733.73 seconds. Peak RSS was 2730.69 →
2730.62 MiB. Job 135271027 independently streamed the archived
report and verified the same ordered root digest and fitted
diagnostics.

## Reuse recipient means inside the independent join batch

The reference backend can reuse the recipient mean of an immutable join
operand when another join in the same batch uses it. Admission requires
positive transfer, at least 32 joins and at least 1,024 species-tree
nodes. The new numeric arrays are capped at 16 MiB. Explicit-memory runs
retain the existing allocation policy. Every mean uses the reference
backend's original calculation, with the same ordered source terms and
dense solver.

The separate Shirokane comparisons use the parallel root table in both
arms. They use the same X1 inputs and evaluation ceilings as above.
The fitted state, likelihood, tree, RF, search trace and all root weights
match. The complete root report has the same digest as in the preceding
comparison for each input. The original experimental cache and the
installed memory cap admit the same batch sizes on these inputs.

| Job | Input | Root diagnostics s | Total wall s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135268539 | X1 B GTR+R4 | 218.31 → 144.67 | 472.59 → 392.52 | 736.92 → 660.35 | 2730.56 → 2730.62 | 128 |
| 135268540 | X1 A LG+R4 | 196.87 → 153.66 | 536.39 → 492.28 | 1042.12 → 997.88 | 5531.25 → 5531.31 | 122 |

Competing activity on the pinned cores was 2.29 → 1.95 equivalents in
GTR+R4 and 0.93 → 1.73 in LG+R4. The LG pair ran candidate-first. Native
job 135269580 verified all 560 standing rows and all 336 fitted states,
diagnostics and ordered search traces. Jobs 135269578 and 135269579
replay the large inputs with the installed memory cap.

The installed AArch64 LG+R4 replay 135269579 matched all 239,999
evaluations, RF 122 and the root report digest. Root diagnostics
took 192.44 → 134.98 seconds, whole elapsed 421.72 → 350.36 seconds
and process CPU 1023.41 → 954.79 seconds. Peak RSS was 5531.31 MiB
in both arms. Job 135271030 checked the archive and streamed all
root values and fitted diagnostics.

The corresponding installed GTR+R4 replay 135269578 matched all
240,000 evaluations, RF 128 and the root report digest. Root
diagnostics took 352.78 → 236.91 seconds, whole elapsed
630.53 → 501.36 seconds and process CPU 736.24 → 666.69 seconds.
Peak RSS was 2730.69 MiB in both arms. Competing activity was
3.77 → 3.83 core equivalents. Job 135271029 independently checked
the archived member digests, fitted fields and ordered root report.
