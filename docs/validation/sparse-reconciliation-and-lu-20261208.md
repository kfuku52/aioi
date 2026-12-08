# Compact reconciliation rows and batched reference LU

The Shirokane inputs are the existing B GTR+R4 and C LG+R4 simulations,
each with 10,000 gene tips across 1,000 species. B has 768 DNA columns
and C has 256 amino acid columns. Each pair used the same eight bound
physical cores on AMD EPYC 9654 with GCC 13.2 Release. The baseline was
`c2f22ade`, which reports aioi 0.1.50-dev. Wall time includes final
verification and output. Peak RSS is the high-water mark from GNU time.

The optimized scorer stores the exact zero-transfer inside support by depth
along each clade's species root-to-LCA path. Dense operands and the public
inside representation retain their ordinary layout. The independent final
verifier still builds and pivots its dense matrix. Its batched substitution
indexes the nonzero factors when there is little fill and visits them in
the original column order. The per-column residual still uses the original
matrix. Sparse factor indexing is disabled under an explicit memory plan.

## Matched DTLX work

The DTLX CLI pairs use all 10,000 tips with fixed R4, root, branch lengths,
D/L rates, T=0, eta=0.02, unrestricted SPR and 160 evaluations. Every row
reached its evaluation limit with the same tree and branch lengths, fitted
model, log-likelihoods, trace and independent final reconciliation check.
RF is the unrooted split distance to the generating tree on all tips.
The two repetitions in the LU and integrated panels alternate launch order.

| Shirokane job and task | Trial | Panel | Wall s base → trial | Peak RSS MiB base → trial | Native joint log-likelihood | RF |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 134786226.1 | Compact inside rows | B GTR+R4 | 43.81 → 38.26 | 2,166.76 → 2,119.22 | −3,016,942.490 | 120 |
| 134786226.2 | Compact inside rows | C LG+R4 | 45.15 → 41.31 | 3,544.76 → 3,496.38 | −1,305,853.774 | 114 |
| 134786600.1 | Sparse LU substitution | B GTR+R4 | 41.81 → 23.69 | 2,166.79 → 2,166.80 | −3,016,942.490 | 120 |
| 134786600.2 | Sparse LU substitution | C LG+R4 | 47.64 → 28.12 | 3,544.11 → 3,543.63 | −1,305,853.774 | 114 |
| 134786600.3 | Sparse LU substitution | B GTR+R4 | 41.51 → 23.53 | 2,166.64 → 2,166.72 | −3,016,942.490 | 120 |
| 134786600.4 | Sparse LU substitution | C LG+R4 | 47.94 → 28.19 | 3,543.64 → 3,544.27 | −1,305,853.774 | 114 |
| 134787881.1 | Both changes | B GTR+R4 | 49.61 → 21.61 | 2,166.81 → 2,119.16 | −3,016,942.490 | 120 |
| 134787881.2 | Both changes | C LG+R4 | 44.25 → 21.72 | 3,543.60 → 3,497.02 | −1,305,853.774 | 114 |
| 134787881.3 | Both changes | B GTR+R4 | 50.14 → 21.48 | 2,166.57 → 2,119.09 | −3,016,942.490 | 120 |
| 134787881.4 | Both changes | C LG+R4 | 44.91 → 21.63 | 3,543.57 → 3,496.80 | −1,305,853.774 | 114 |

The median paired reductions with both changes were 56.8% for B and
51.4% for C. Peak RSS fell by approximately 47 MiB on both panels.
The sampled timed phases in the LU-only pairs put ordered forward
and backward substitution at 18–20 s before and 0.23–0.28 s after.
The two separately submitted T=0.01 controls in each of 134786600 and
134787881, tasks 5 and 6, rejected the high-duplication parameter
combination as non-subcritical in both arms. Those four pairs have no
fitted endpoint and are excluded from timing summaries. Job 134787851
repeated the positive-transfer control with lower duplication and
completed both pairs with identical endpoints and traces. Whole wall
was 424.32 → 418.98 s for B and 343.73 → 358.31 s for C.
This control uses D=0.19, T=0.01 and L=0.23.

## Final combined build

Job 134790774 added the copy-count and shape collection changes to both
previously adopted optimizations. The same fixed inputs and 160-evaluation
settings reproduced every endpoint, including the independent check
and all 10,000 tip labels. The reciprocal repetitions stayed within
one allocation for each model.

| Task | Panel | Wall s base → trial | Peak RSS MiB base → trial | Native joint log-likelihood | RF |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | B GTR+R4 | 41.27 → 11.31 | 2,166.67 → 2,104.16 | −3,016,942.490 | 120 |
| 2 | C LG+R4 | 44.02 → 14.49 | 3,543.62 → 3,480.95 | −1,305,853.774 | 114 |
| 3 | B GTR+R4 | 40.71 → 11.86 | 2,166.67 → 2,104.16 | −3,016,942.490 | 120 |
| 4 | C LG+R4 | 45.32 → 14.94 | 3,544.22 → 3,481.86 | −1,305,853.774 | 114 |

Median wall was 40.99 → 11.58 s on B and 44.67 → 14.71 s on C.
Peak RSS fell by about 63 MiB on both panels. Tasks 5 and 6 repeated
the D=0.19, T=0.01, L=0.23 control on the final binary, with exact
scientific outputs, matching verification residuals and wall of
372.80 → 373.44 s (B) and 355.92 → 354.00 s (C).
The recorded limits are for fixed work and measure startup through
verification and publication.

## Regression coverage

The final macOS arm64 Release/reference build passed 101 CTests.
The complete Shirokane GNU x86-64 Release build passed 78 CTests.
An initial GNU test bundle omitted the example inputs, which caused six
fixture failures. The full-source rerun supplied those inputs. A new LU test
exercises the compact factor index with a pivot, multiple full RHS tiles,
a single-column tail, and captured leaf products. The large inside test
covers eta 0, 0.02 and 1, plus a family confined within a proper species
subtree and interleaved large and small trees on one backend. The fresh
standing comparison used 560 fits and checked 13,440 output hashes.
See the [standing comparison](../five_method_comparison.md) for scope.

## DTL work and the cache follow-up

The first zero-transfer DTL pairs used 800,000 evaluations with branch
optimization enabled. Compact values reduced peak RSS by 47–48 MiB.
Wall rose from 310.79 to 345.03 s on B GTR+R4 and from 245.05 to 264.78 s
on C LG+R4, with identical scientific outputs. The profile attributed
most of the increase to inside preparation. The same 64 MiB cache kept
more clades, crossing the weak shape registry's sweep threshold more
frequently. The reciprocal pairs reproduced the slowdown
(315.43 → 343.87 s on B and 243.53 → 278.19 s on C).

The follow-up batches expired weak-entry collection and merges short
species copy-count rows in ascending species order. Larger count rows
keep a dense representation. The leaf uses its own exact ancestor
path. Three reciprocal-order macOS arm64 Release replays per panel
scored 8,192 unrestricted placements from offsets 100,000 (B) and
1,000,000 (C). The ordered likelihood streams matched exactly.
Median reconciliation replay time dropped from 0.870 to 0.171 s on B
and 1.168 to 0.475 s on C. Before batching and compact counts, the compact
value layout alone took 1.037 and 1.394 s in those replays. Shirokane
jobs 134789850 and 134790270 isolated the sweep change and its combination
with compact counts on full DTL CLI fits. All eight pairs reproduced
the same tree with branches, joint likelihood, fitted state, evaluation
count, trace and independent reconciliation check. The four pairs with
the final reconciliation changes are listed below.

| Task 134790270 | Panel | Wall s base → trial | Peak RSS MiB base → trial | Native joint log-likelihood | RF |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | B GTR+R4 | 308.42 → 282.72 | 1,429.70 → 1,369.65 | −3,002,355.648 | 118 |
| 2 | C LG+R4 | 258.75 → 233.59 | 1,647.96 → 1,589.64 | −1,294,516.580 | 112 |
| 3 | B GTR+R4 | 340.73 → 259.93 | 1,428.96 → 1,369.37 | −3,002,355.648 | 118 |
| 4 | C LG+R4 | 268.50 → 218.74 | 1,648.45 → 1,590.69 | −1,294,516.580 | 112 |

Median wall was 324.57 → 271.33 s on B and 263.63 → 226.16 s on C,
and peak RSS fell by 58–60 MiB. In the recorded B profile on task 1,
inside preparation took 16.7 → 4.8 s and the inside recurrence
22.1 → 5.4 s. Phase accounting can include work on overlapping threads.

As a real-data regression check, the existing Triphyophyllum project
OG0000042 alignments, with 502 tips, were scored in 1,024-evaluation
fixed-rate DTLX runs beginning at the stored IQ-TREE trees. The baseline
and integrated intermediate binary reproduced the same model, scores,
search history, final trees, and independent verification residual for
GTR+R4 and LG+R4. Both pairs reached their evaluation cap.


## Sequence and pipeline trials

Job 134786660 tested denser integer packing in the site-pattern pair table.
All four fixed-work CLI pairs were exact, with wall changes from about
0.7% faster to 1.8% slower. Job 134788943 tested a bounded cache of
previous child partition pairs. All 18 ordered score stream comparisons
matched, and the six median times differed by approximately 1% or less.
Both changes remain experimental.

Job 134787669 streamed reconciliation blocks concurrently with sequence
scoring using a single additional worker. Its first two matched CLI pairs
reproduced all numerical outputs and traces. Wall increased from 308.46
to 339.57 s on B and from 237.79 to 271.42 s on C. The reciprocal
repetitions took 294.38 → 329.28 s on B and 239.04 → 265.76 s on C,
with matching scientific output. This pipeline remains experimental.

The packed ranked-move experiment in job 134792262 forced retention in
both arms of the 800,000-evaluation replay. It narrowed the recorded
node indices from native size to 32 bits in the trial. Both arms kept
identical output and trace on both datasets. B's peak RSS was
1,478.59 → 1,473.43 MiB and C's was 1,690.31 → 1,689.55 MiB.
Wall differed by at most 1.24 s in these two pairs. The packed move
layout remains experimental.

## Reproduction settings

The fixed-work commands use the corresponding signed B DNA or C amino
acid inputs, the supplied gene tree, and the rates file
`{"duplication":0.8372800868004222,"transfer":0,"loss":0.022207158338049683}`.
Each archive contains the exact executable hashes, arguments, allocation
and process measurements. The fixed DTLX command has the following form.

```sh
/usr/bin/time -v aioi infer \
  --species-tree "$species" --gene-tree "$gene" \
  --alignment "$alignment" --mapping "$mapping" --datatype "$datatype" \
  --model "$model" --reconciliation DTLX --parameter-mode fixed \
  --dtl-parameters rates.json --x-rate fixed:0.02 \
  --free-rate-rates 0.25,0.75,1.25,1.75 \
  --free-rate-weights 0.25,0.25,0.25,0.25 \
  --threads 8 --seed 0 --root-search fixed --root-support off \
  --traceback-mode off --branch-optimization off --topology-moves spr \
  --spr-radius 0 --spr-staging off --spr-batching off --nni-batching off \
  --max-evaluations 160 --max-rounds 100000 --max-wall-seconds 420 \
  --prefix "$prefix" --profile-timing "$profile" \
  --progress-log "$progress" --progress-interval 15
```

The DTL runs selected DTL, omitted `--x-rate`, enabled branch
optimization and used 800,000 evaluations and a 900-second ceiling.
The wall ceilings are safeguards. The reported fixed-work comparisons
require both processes to reach the same evaluation count.
