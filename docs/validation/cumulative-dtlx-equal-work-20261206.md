# Equal-work cumulative auto-eta DTLX on Simulation A

Shirokane job 134477389 compared the complete native products at `edd254a3` and `48c13c00`, both reporting Aioi 0.1.47-dev. The signed input is 10,000 gene copies from 1,000 species with 768 DNA columns and 768 compressed patterns. Both used GTR+R4, auto eta, all roots, fixed branches, one NNI round and the same D/T/L start. Each requested eight workers and reported four effective workers, with the same eight physical Xeon cores pinned within the allocation. The compiled products each used their own matching bundled BEAGLE libraries with the same CPU-4State-Double backend.

| Order and arm | Status | GNU elapsed, s | Process CPU, s | GNU peak RSS, KiB | Competing activity |
| --- | --- | ---: | ---: | ---: | ---: |
| Baseline first, `edd254a3` | Verified round limit | 332.91 | 1,194.58 | 4,174,836 | 1.81% |
| Baseline first, `48c13c00` | Verified round limit | 315.75 | 1,149.08 | 2,801,556 | 18.50% |
| Current first, `48c13c00` | Omitted at quiet preview | | | | |
| Current first, `edd254a3` | Omitted at quiet preview | | | | |

The two executed arms used 83,388 logical evaluations, 39,994 root placements and 39,992 topology candidates and accepted two moves. The fitted model, Q, reconciliation state, tree with branch lengths, accepted-move trace, reported scores and final work counts matched exactly. The fresh uncached DenseLU8 reconciliation verifier differed by 2.22 × 10⁻¹⁰ in each arm. Both returned the joint objective −2,754,034.1247385642.

At that endpoint the observed GNU peak RSS fell by 1,373,280 KiB (1.31 GiB or 32.9%). The pair exceeded its five-percentage-point competing-activity gap. Its elapsed and process CPU measurements are absolute observations. The reverse order was omitted under the registered admission rule. Two of four planned runs reached the configured round limit, and zero of two orders qualified for an elapsed speedup. This is a one-round fixed-branch comparison under the recorded limits. [Earlier unequal-work study](cumulative-dtlx-auto-cli-20261205.md) · [Machine-readable evidence](cumulative-dtlx-equal-work-20261206.json.gz)
