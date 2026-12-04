# Equal site bands for larger fixed-branch GTR fits

The private x86 GTR+R4 fitter can divide even alignments of 768–1,536 distinct patterns into equal contiguous BEAGLE bands. The existing model, worker, compact-observation and memory eligibility rules apply. The owner keeps the original ordered weighted sum and the unchanged full-tree verification. The established 768-pattern GTR and four/eight-worker LG paths retain their fit behavior. The result buffer has capacity for 768 sites per band.

## Fixed-work Kew DNA fitting

The empirical Kew 4471 D2HGDH alignment has 10,000 sequences, 1,416 columns and 1,414 distinct patterns. In the equal split, both bands have 707 patterns. The weights sum to 707 and 709 from the two repeated columns. Each clean fit used the same starting tree, fixed branch lengths and root, sequence-only GTR+R4, and eight pinned Shirokane physical cores. Both binaries report Aioi 0.1.47-dev. All four processes returned exit 6 at exactly 100 evaluations. The fitted model and Q, sequence score, final tree, search trace and logical work matched. Fresh independent verification reproduced the objective of −1,546,421.1637210264.

| Pair, job 134410761 | Matching status | Process wall s | Process CPU s | GNU peak RSS MiB |
| --- | --- | ---: | ---: | ---: |
| Parent first | Exceeded the co-load difference threshold | 47.22 → 26.34 | 46.87 → 45.67 | 3,822.96 → 3,828.96 |
| Candidate first | Qualified | 47.41 → 26.36 | 47.06 → 45.73 | 3,822.96 → 3,828.97 |

Values read from baseline to candidate. In the qualified pair, search and verification together took 44.40% less wall and 2.83% less process CPU. The model-fit phase fell from 43.914 to 22.884 seconds. Peak RSS rose about 6 MiB. The sampled median fit PSS was 3,820.10 → 3,826.96 MiB, near the initial full-handle RSS in both arms. The standalone band-only probe used less fit memory than a standalone full handle. The actual complete process includes initial and independent full evaluation.

Two numerical scorers processed the admitted fit and the CLI sampled up to three OS tasks, including the progress reporter. Physical matrix counters rose from 2,119,788 to 4,099,590, partial operations from 1,059,894 to 2,049,795 and checked rows from 2,119,894 to 4,099,795. Both returned the same 100 logical evaluations.

## Site values and recovery controls

The native direct replay matched all 1,414 site scores and their original weighted sum across four GTR models with changing Q, rates, frequencies and weights. It also exercised repeated and zero rates and a partial-IUPAC control. Production-source checks compared the original GTR 768, the 1,414 even and 1,413 odd totals, and the earlier four-worker LG route after combining the changes. The six failure controls and three real 12-evaluation owner tests matched the verified baseline at the requested caps, including a resource failure while the peer BEAGLE call completed. Both band handles were finalized on the owner after the join.

The composed native revision passed 78/78 CTests. The integrated macOS Release/reference executable passed 111/111 tests, and all 560 fresh standing fits matched the preceding scientific panel. The independent audit checked the recorded peak RSS for all fits and 1,120 RF values. [Machine-readable receipt](gtr-larger-fixed-fit-site-bands-20261205.json.gz)
