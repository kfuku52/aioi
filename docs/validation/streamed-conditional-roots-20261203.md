# Conditional-root output on 10,000 tips

Aioi writes the Newick for each root to the requested output streams. It shares the short, escaped subtree strings that recur across roots and retains the edge and numeric fields of each row. This bounds the working storage for the serialized trees by the size of one rendered tree and the orientation index. The emitted report still contains one complete Newick per root. [Arguments, hashes, measured runs and test inventories](streamed-conditional-roots-20261203.json.gz)

## Ten-thousand-tip evaluation

Simulated family C has 10,000 gene copies across 1,000 species and 768 aligned DNA columns. All evaluations used fixed GTR+R4 and DTL parameters, one worker, and all 19,997 roots. The complete JSON was 2.20 GB. The scalar fields, order, Newicks and all component likelihoods agreed. The dense implementation separately checked the original and midpoint roots. On the other 19,995 roots the comparison used the previously validated directional report.

| Implementation | Shared M2 Max wall, s | Process CPU, s | Peak RSS, GiB | Root candidate visits |
| --- | ---: | ---: | ---: | ---: |
| Dense report | 431.73 | 88.76 | 7.57 | 39,994 |
| First stream prototype | 333.19 | 63.45 | 2.69 | 59,991 |
| Stream with indexed orientation | 346.85 | 59.22 | 3.09 | 39,994 |

The Mac elapsed times include sending JSON through a pipe to the validator on a shared machine. Each of the three rows is one run. The final implementation and the dense report each performed 61,990 dense solves.

## Matched Shirokane allocations

Each allocation runs the two executables in the registered order on one physical core. Prefix runs write identical JSON to standard output and both requested files. Validation reads and hashes the complete files after measuring the native process. The two allocation sizes below have independent receipts. An interrupted pair leaves the later arm unrun.

| Memory ceiling | Output | Host | Order | Dense wall, s / peak GiB | Stream wall, s / peak GiB | Pair status |
| --- | --- | --- | --- | --- | --- | --- |
| 16 GiB | stdout | node-2fdb1 | dense → stream | 223.68 / 10.31 (exit 5) | — | failed |
| 16 GiB | prefix + stdout | node-2fdb1 | stream → dense | 222.28 / 10.31 (exit 5) | 197.99 / 2.11 | failed |
| 16 GiB | stdout | node-08c0c | stream → dense | 216.66 / 10.31 (exit 5) | 196.18 / 2.11 | failed |
| 16 GiB | prefix + stdout | node-2fdb1 | dense → stream | 222.59 / 10.31 (exit 5) | — | failed |
| 32 GiB | stdout | — | dense → stream | — | — | pending |
| 32 GiB | prefix + stdout | — | stream → dense | — | — | pending |
| 32 GiB | stdout | — | stream → dense | — | — | pending |
| 32 GiB | prefix + stdout | — | dense → stream | — | — | pending |

## Output compatibility

All tested root positions generated exactly the canonical JSON in both endpoint orders. The tests included label prefix collisions, embedded quotes, control characters, a caterpillar, randomized tree shapes and interrupted publication. A failure while writing the second member preserved the previous complete generation. Fixed 502-copy GTR+R4 and LG+R4 runs covered DTL, positive-η DLX, MAD weighting, and disabled root support. The exported trees and scientific records matched in all five pairs. Five additional small default-CLI controls exercised explicit memory limits, dated and branch-scaled DTL, positive-η DTLX and MAD weights.

Across 13 additional paired evaluations, UNREST, circulation, NQ.PFAM and the synonymous-cycle model each reproduced the sequence, joint and automatic root weights. A thirteenth pair used the weights for event sampling with diagnostics disabled. Every reported branch, conditional score, fitted directional rate and observable event or loss record matched.

## Verification

5516 root positions, both edge orders, exact escaped JSON and atomic publication.
macOS reference Release recorded 100% tests passed, 0 tests failed out of 110.
macOS ASan/UBSan recorded 100% tests passed, 0 tests failed out of 86.
Shirokane GCC Release recorded 100% tests passed, 0 tests failed out of 77.

The standing five-method suite used 112 inputs from 20 families, one worker per fit, 60 wall seconds and up to 500,000 Aioi evaluations. All 560 runs succeeded. GeneRax reused 224 verified December 2 inventories. All 336 Aioi fits were fresh. Every return code, tree hash, objective, accuracy metric and η matched the preceding dense build. The verifier checked 1,120 RF values. The separate full-output tests exercise conditional root support, which is disabled in this standing suite.
