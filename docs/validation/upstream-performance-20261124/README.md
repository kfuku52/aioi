# IQ-TREE and GeneRax performance trials

The experiments ran in sequence from aioi `de9b22b1`. Each trial used the last accepted implementation as its baseline. The main controls used the full Triphyophyllum orthogroup OG0000042 with 502 gene copies in 24 species. The GTR+R4 DNA alignment has 1,503 columns and the LG+R4 protein alignment has 501. The simulated 10,000-tip controls have 768 DNA or 256 amino-acid columns. Search comparisons used undated DTL and four configured threads unless noted. Runs shared an Apple M2 Max host.

| Trial | Observation | Disposition |
|---|---|---|
| Analytical FreeRate gradients | The fixed-tree LG+R4 gradient took 1.43 s versus 2.58 s. Over 180 search seconds on 10,000 tips, the joint score increased by 0.0021 for DNA and 1.2522 for protein, with the same split distances. The GTR initial fit took 85.37 s versus 85.94 s. The protein initial fit still consumed the full budget. The analytical path was exercised on the 10,000-tip runs. | Kept as a prototype. |
| Staged directional SPR | With batching disabled, the 502-copy Release runs at 125 seconds increased the GTR and LG joint objectives by 861.62 and 27.04. GTR accepted its first SPR by 42 seconds, compared with 125 seconds. The matched 180-second controls with NNI batching enabled ended before the staged SPR path. | `--spr-staging on`. [Evidence](staged-spr.json) |
| Two-pattern SIMD and branch-trial workers | The GTR edge calculations took 0.144 s versus 0.240 s for 502 copies and 0.069 s versus 0.115 s for 10,000 tips with identical numerical results. One reversed-order 10,000-tip fixed-work pair took 27.29 s versus 30.23 s. Shared-host wall times varied between orders. Four-worker dispatch was slower in all four probes. The 20-state packet trial changed low-order derivative bits. | Four-state SIMD enabled on the tested Apple arm64 compiler path. The protein and four-worker prototypes were held. [Evidence](branch-packets.json) |
| Local NNI scan after a batch | The second batch on the 502-copy GTR warm run began after 1,304 fewer evaluations. At 95 seconds the joint objective was 72.47 lower and split distance to IQ-TREE rose from 660 to 662. The other three pairs ended before the changed stage could affect search. | Kept global NNI scanning. |
| Leading NNI branch prefits | With matched warm starts and a 110-second ceiling, the 502-copy Release runs improved GTR and LG joint scores by 510.92 and 39.09. The earlier pilot improved both as well. | `--nni-prefit on`. [Evidence](nni-prefit.json) |
| Disjoint SPR batches | With radius four and NNI batching disabled, the 502-copy Release runs at 108 seconds improved GTR and LG joint scores by 758.78 and 101.31. Their distances to the IQ-TREE splits dropped from 666 to 654 and from 658 to 648. | `--spr-batching on`. [Evidence](spr-batch.json) |
| Root neighborhood | Starting with placements within three edges, with scheduled and stall-time all-edge scans, cut 5,005 to 2,023 GTR and 2,002 to 1,008 LG root score evaluations. Split distances stayed the same. GTR reached the same fourth-round objective at 74.31 s versus 74.41 s. LG's final objective rose by 0.004 at 110 seconds. | Kept the all-edge scan because the observed wall difference was small. |
| Cost-ordered family scheduling | The twelve-job batches took 57.09 to 51.84 s and 59.97 to 51.48 s in the pilots, and 59.60 to 50.73 s with the final runner. All 36 matched pairs preserved scores, model estimates, trees, and evaluation counts. | [Batch runner](../../../benchmarks/cpu_budget_r4/README.md#scheduling-independent-families). [Evidence](family-batch.json) |

[Analytical-gradient, local-NNI and root controls](held-trials.json)

The four native builds each passed all 97 reference-enabled Release tests.
In the final native build the standing comparison returned 112/112 successful
JC runs in each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX. All
560 rows preserved the previous scientific outputs and counted work. The
336 aioi rows were fresh. The 224 GeneRax rows reused exact same-host
November 24 records with verified file inventories. Missing, failed, partial
and timed-out counts were zero. [Five-method audit](spr-batch.json)

The experimental tree searches used elapsed ceilings and report verified
partial states. The synthetic 10,000-tip controls measure early search,
matched work or workload throughput. Converged end points are outside this
set of comparisons.
