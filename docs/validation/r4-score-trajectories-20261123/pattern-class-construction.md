# Constructing subtree site classes on 10,000-tip trees

The fixed-tree model fitter groups patterns that have identical observations throughout a subtree. The current constructor assigns identifiers on the first occurrence of each tip mask or pair of child identifiers using a hash map. Four prototypes changed how an existing identifier is found. All preserved the first-encounter order, both members of every child pair, tip masks, the root map, traversal order and buffer slots.

The table gives median constructor process CPU in milliseconds. Each dataset and alphabet had two separate processes per executable in forward and reversed order, with three timed constructions after a warm-up in each process. The timing includes creating the temporary lookup tables. Input parsing, global pattern compression and the independent output checks are outside the timed component.

| Dataset and alignment | Stock | Bounded child-pair table | Direct tip masks | Both | Both plus unique-child rule | Stock / last |
|---|---:|---:|---:|---:|---:|---:|
| Multicopy B, protein | 122.98 | 146.27 | 87.82 | 81.61 | 79.19 | 1.55× |
| Multicopy B, DNA | 248.95 | 215.16 | 183.85 | 132.40 | 129.44 | 1.92× |
| Kew 4757, protein | 99.11 | 93.01 | 61.53 | 61.38 | 57.39 | 1.73× |
| Kew 4757, DNA | 249.57 | 211.72 | 136.69 | 105.03 | 104.92 | 2.38× |
| Multicopy A, protein | 155.54 | 155.63 | 89.23 | 87.94 | 89.36 | 1.74× |
| Multicopy A, DNA | 249.54 | 215.78 | 168.50 | 131.56 | 131.49 | 1.90× |
| TL17, protein | 90.28 | 80.79 | 63.80 | 57.76 | 58.93 | 1.53× |
| TL17, DNA | 222.69 | 211.82 | 120.89 | 98.10 | 97.00 | 2.30× |

The pair table uses at most 4,096 labels, and only uses direct indexing when the Cartesian product of the two child classes fits. The direct tip table covers small masks and singleton observations, with the hash-map path for other masks. When one child already has a distinct identifier for every global pattern, every pair at its parent is distinct and can be assigned directly in site order.

All 100 measured processes produced the same complete array fingerprint as their corresponding stock input. The four 16-tip fixtures exercised one, 128, 256 and 4,104 patterns, ambiguous and mostly missing observations, duplicated tips and reversed child order. Their class labels were independently checked at every node. All five probes also reproduced the input parser's rejection of a wholly missing taxon on the original fixture. The initial interruption and all 40 large successful measurements before it are identified in the archive. On the small ambiguous protein fixture the last prototype took 0.247 versus 0.182 ms. The four 10,000-tip protein inputs had zero joins eligible for the original bounded dense pair table. Whole-search timing and likelihood require separate runs of the actual inference executable. [Sources, inputs, construction and end-to-end process timing, memory and hashes](pattern-class-construction.json.gz)

## Using bounded arrays for sparse child pairs

A second 100-process comparison repeated the stock and combined lookup executables. It also widened the direct table to four entries per pattern (at most 4,096 labels), used linear probing to look up sparse child pairs, and combined those two changes. Linear probing compares the complete pair on collision, uses at most 8,192 labels for up to 4,096 global patterns, and leaves the existing hash map available for larger inputs. Each process independently reconstructed the same full class representation. The table gives median constructor CPU in milliseconds under the same rotation and repetition protocol.

| Dataset and alignment | Stock | Prior combined lookup | Wider direct table | Sparse pairs | Wide and sparse |
|---|---:|---:|---:|---:|---:|
| Multicopy B, protein | 157.91 | 93.66 | 71.64 | 50.52 | 51.40 |
| Multicopy B, DNA | 264.09 | 130.07 | 128.27 | 101.39 | 87.01 |
| Kew 4757, protein | 108.96 | 62.57 | 56.19 | 48.12 | 45.55 |
| Kew 4757, DNA | 251.97 | 123.82 | 101.55 | 100.61 | 100.73 |
| Multicopy A, protein | 163.27 | 88.74 | 77.00 | 51.49 | 47.30 |
| Multicopy A, DNA | 264.49 | 142.83 | 127.37 | 98.63 | 93.14 |
| TL17, protein | 91.18 | 56.02 | 49.73 | 38.80 | 40.79 |
| TL17, DNA | 229.60 | 98.71 | 89.80 | 96.13 | 86.08 |

The combined prototype reduced construction CPU by 13–47% over the previous combined lookup on the eight large inputs. The wider table covered 4,703–6,241 of the 9,999 protein joins. The sparse array covered 3,747–5,185 more. An untimed diagnostic counted actual eligible joins and reproduced the same full representation. Five joins on the 4,104-pattern fixture exercised the hash-map fallback. Fresh matched-work and search-CPU inference measurements were registered on macOS and Linux. Their cost includes branch optimization, reconciliation and tree search. [All second-panel runs, scope limits, diagnostic coverage and candidate source](pattern-class-joins.json.gz)

## Whole-inference GNU/Linux calibration of the first combined lookup

The first combined candidate used the direct tip lookup, a dense child-pair table bounded by the pattern count and direct labels for a unique child. On GNU/Linux arm64, all 28 fixed-tree model-probe processes reproduced the parent's fitted scores, trial scores and derivatives. All 24 ordinary 10,000-tip inference processes returned verified endpoints. The 18 matched-evaluation runs covered seven conditions. Within each condition, all compared binaries produced the same tree, parameters, likelihood, reconciliation and counted work. Native and IQ-TREE independently verified the returned sequence scores on all 24 rows.

| Fixed work | Workers | Production whole CPU s | Candidate whole CPU s |
|---|---:|---:|---:|
| A DNA, 554,103 evaluations | 4 | 301.05 | 296.87 |
| B DNA, 180,000 evaluations, two runs each | 4 | 70.49 / 69.50 | 70.32 / 70.95 |
| Kew 4757 DNA, 693,674 evaluations | 1 | 94.90 | 96.25 |
| B protein, 1,200 evaluations | 4 | 63.10 | 61.51 |

Under 120 search CPU seconds, joint score on B DNA and sequence score on Kew DNA agreed between binaries. TL17 DNA gained 1.46 sequence units. The input-construction microbenchmark showed a consistent reduction, while whole-inference CPU changes on these GNU/Linux conditions were small and mixed. At 25 Kew DNA evaluations under a 6 GiB explicit limit, where the optimized workspace is disabled, the processes took 2.42 and 3.54 CPU seconds. This separate control also shows the variance of short shared-host timings. The wider dense/sparse candidate has its own registered suite. [All 28 probes, 24 inferences, exact inputs, independent scorer receipts, memory and timings](pattern-class-gnu-inference.json.gz)

## Whole Linux searches with the wider and sparse pair tables

On the same GNU/Linux arm64 setup, the 10,000-tip A GTR run at 554,103 evaluations used 296.61 CPU seconds with the original constructor and 296.41 with the wider dense and bounded sparse tables. On B GTR at 180,000 evaluations, two pairs averaged 69.13 versus 70.05 seconds. Kew 4757 GTR at 693,674 evaluations used 94.93 versus 93.74. A short 100,000-evaluation Kew comparison in both orders averaged 13.03 versus 12.87. The constructor gains above produced small or mixed changes in complete inferences.

All 18 fixed-work ordinary outputs matched the reference. The six CPU-limited runs had different realized evaluation counts. At a 120-second search ceiling the candidate's score relative to its control changed by −11.76 on B GTR, +0.11 on Kew 4757 GTR and −3.68 on TL17 GTR. All 24 completed fits passed independent native and IQ-TREE rescoring. All 28 fixed-tree probes reproduced the reference fingerprints. The contemporaneous parent timings used the exact GNU executable whose tests had passed in the preceding study. [Inventories, executable hashes, RF, CPU and memory for every run](pattern-pair-gnu-inference.json.gz)
