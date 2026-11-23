# Sequence scores during IQ-TREE's default 10,000-tip searches

IQ-TREE 3.1.4 and an experimental aioi joint DTL search received the same alignment and displaced starting gene tree for each alphabet. IQ-TREE used four threads, seed 7, the ordinary search stopping rule and the registered GTR+FO+R4 or LG+R4 model. The aioi fits used a 300-second search CPU ceiling. The IQ-TREE checkpoints below were still running. Each comparison uses the sequence component of aioi's result. The two searches optimize different objectives and have different stopping rules.

## GTR+R4, 768 DNA sites

At IQ-TREE iteration 3, the aioi tree, branch lengths and model scored 1,693.53 log units higher than IQ-TREE's best saved candidate. To identify where the difference came from, we crossed each program's model coefficients with both sets of tree splits and branch lengths. Both trees have 10,000 tips and differ by 38 unrooted RF splits. Each differs from the supplied starting tree by 44.

| Tree and branch lengths | IQ-TREE coefficients | Aioi coefficients |
|---|---:|---:|
| IQ-TREE checkpoint | −5,203,752.722 | −5,202,688.040 |
| Aioi joint DTL fit | −5,203,123.876 | −5,202,059.189 |

Changing only the substitution and FreeRate coefficients gained 1,064.68–1,064.69 log units. Changing the tree together with its branch lengths gained 628.85 under either model. These measurements leave the separate contributions of topology and individual branch lengths unresolved. The aioi search consumed 300.07 search CPU seconds and reported 324.35 elapsed seconds through inference. The IQ-TREE result is an intermediate score with a different elapsed time.

The indexed IQ-TREE checkpoint and its published, labelled tree had identical splits. Their largest edge-length difference was below 0.000000000051. Rerooting for the native scorer preserved all 19,997 unrooted edge lengths within 0.000000000001. The four rounded checkpoint frequencies summed to 1.0000000001. Aioi rejected the raw frequencies on both trees, and IQ-TREE scored them. After dividing the four frequencies by their common sum, both engines scored all four crossed states successfully. The maximum absolute cross-engine difference was 0.000049. The archive includes both original rejections. [Frozen checkpoint, returned trees, model vectors, commands and all 12 scoring receipts](iqtree-default-checkpoint-dna.json.gz)

## LG+R4, 256 protein sites

At iteration 10 the IQ-TREE checkpoint and the 300-search-CPU-second aioi joint fit had **identical unrooted topology**. Both had moved 44 RF splits from the starting tree. On either set of individual branch lengths, the aioi FreeRate weights and rates gained 4,184.92–4,184.96 sequence log units. Substituting the aioi branch lengths cost 2.12–2.16. The combined gain was 4,182.80 against the independently replayed checkpoint state.

| Branch lengths on the shared topology | IQ-TREE FreeRate coefficients | Aioi FreeRate coefficients |
|---|---:|---:|
| IQ-TREE checkpoint | −2,912,205.360 | −2,908,020.397 |
| Aioi joint DTL fit | −2,912,207.481 | −2,908,022.560 |

The archive records eight successful fixed-score processes, two for each state, using IQ-TREE 3.1.4 and the current Apple arm64 release build of aioi. Each pair agreed within 0.0001 log units. The external checkpoint's reported best was −2,912,205.35041. Replaying its printed parameters and branches on the shared empirical LG frequencies differed by 0.00991. Aioi used 300.24 search CPU seconds and reported 325.85 elapsed seconds. IQ-TREE's checkpoint still marked the default search as running. [Actual checkpoint, branch lengths, FreeRate vectors and independent fixed-score receipts](iqtree-default-checked-aa.json.gz)

## Ordinary production searches from the shared starting tree

The adopted four-thread aioi executable (`34ff7fd`) ran from the original displaced tree on the complete alignments, with a 300-second aggregate search CPU ceiling. Each alphabet used 10,000 tips from 1,000 species. Both the sequence-only and joint DTL fits passed final verification, and separate aioi and IQ-TREE fixed-state evaluations reproduced all four terminal sequence scores within 0.0001. Positive differences below favor aioi on **sequence** log likelihood. The IQ-TREE checkpoints were saved 9.86 hours after its recorded DNA launch and 26.33 hours after its recorded protein launch on the shared host. Both still marked the search as running.

| Aioi model and objective | Whole elapsed s | Process CPU s | Peak MiB | Final sequence log L | Difference to IQ checkpoint | First observed reach of IQ score, elapsed s | RF to IQ / generating tree |
|---|---:|---:|---:|---:|---:|---:|---:|
| GTR+R4, sequence only | 281.44 | 300.64 | 1,542 | −5,203,327.884 | +424.84 | 61.59 | 44 / 44 |
| GTR+R4, joint DTL | 255.04 | 318.23 | 1,692 | −5,202,034.167 | +1,718.56 | 38.00 | 38 / 0 |
| LG+R4, sequence only | 264.76 | 302.77 | 2,753 | −2,909,236.134 | +2,969.22 | 121.57 | 44 / 44 |
| LG+R4, joint DTL | 211.65 | 319.56 | 2,139 | −2,908,022.560 | +4,182.79 | 85.80 | 0 / 0 |

The initial topology differed from the generating tree by 44 unrooted RF splits. Both joint searches recovered the generating topology. Sequence-only GTR accepted its first SPR at 280.36 elapsed seconds and ended eight RF splits from the start. Sequence-only LG retained the supplied topology through the CPU stop. The first joint SPRs were recorded at 37.60 seconds for GTR and 83.55 for LG. The time of first reaching an external score uses committed progress records, which can precede or follow an accepted topology move. Whole-process CPU includes the final independent joint verification. All four native results are budget-limited. Deterministic aioi used seed 0, IQ-TREE used seed 7. The archive retains the three initial unsupported native seed-7 exits available at capture. [Full native search commands, input and output hashes, both scoring receipts, actual trees and elapsed score trajectories](full-ordinary-iq-current.json.gz)

### Original and current aioi at the same elapsed times

The original release (`899a80c8`, one worker) and the current release (`34ff7fdb`, four requested workers) each ran all four full-length conditions under the same 300-second aggregate search CPU ceiling. The original release kept the supplied 10,000-tip topology in all four. The current joint fits recovered the generating topology for both alphabets. The table compares **the inference objective** within each row. This includes reconciliation for joint DTL. The comparison combines the accumulated algorithm changes with the different worker counts.

| Case | Original → current whole elapsed s | Current minus original final objective | First observed reach of original terminal objective, current elapsed s | Current minus original incumbent at 120 elapsed s |
|---|---:|---:|---:|---:|
| GTR+R4 sequence | 538.14 → 281.44 | +9.87 | 130.24 | +1,059.08 |
| GTR+R4 joint DTL | 539.13 → 255.04 | +8,577.55 | 38.00 | +9,644.07 |
| LG+R4 sequence | 479.66 → 264.76 | +228.07 | 261.79 | +9.57 |
| LG+R4 joint DTL | 615.11 → 211.65 | +8,718.11 | 85.80 | +12,331.54 |

At 30 and 60 elapsed seconds the current sequence-only protein fit trailed the original by 1,240.54 and 1,136.69 log units, respectively. A terminal advantage does not imply dominance throughout a run. Each terminal sequence likelihood was checked using both aioi and IQ-TREE. The 15–600 s comparisons use committed primary-search incumbents and the verified return after a process finishes. Each version has one run per condition on the shared physical host. [Eight search trajectories and model, tree, scoring and resource receipts for the original comparison](full-ordinary-iq-original.json.gz)

### Comparing topologies after a common branch-length fit

For each alphabet, we fixed the substitution and FreeRate parameters to the current joint fit and started every one of the 19,997 individual unrooted branch lengths at 0.1. IQ-TREE 3.1.4 fitted only those lengths on each candidate topology using the same four threads and a 600 s wall ceiling. We checked the number of free parameters, unchanged unrooted splits, preservation of every printed branch on rerooting, and the resulting sequence likelihood in both programs.

| Source of the fixed DNA topology | Sequence log L after refitting | Unrooted RF to joint tree | Elapsed s |
|---|---:|---:|---:|
| Aioi joint DTL | −5,202,034.166 | 0 | 295.54 |
| IQ-TREE ordinary-search checkpoint | −5,202,687.989 | 38 | 429.93 |
| GeneRax ordinary-search checkpoint | −5,203,317.346 | 44 | 422.54 |
| Aioi sequence only | −5,203,325.484 | 44 | 312.86 |

With coefficients, initial lengths and branch optimizer held fixed, the joint DNA topology scored 653.82 higher than the saved IQ-TREE topology, 1,283.18 higher than the saved GeneRax topology and 1,291.32 higher than the native sequence-only topology. The branch fits are conditional local estimates on one simulated alignment.

The current joint and IQ protein trees had identical unrooted splits and byte-identical canonical inputs, hence the same conditional problem. The joint and sequence-only protein fits each reached the 600 s ceiling; the IQ row reuses the identical joint timeout. The GeneRax protein topology completed in 407.10 s at −2,909,218.981. Across eight registered rows there were five successful independent fits, two timeouts and one identical-input timeout reuse. All eight initial scores and all five returned scores were independently reproduced. [Sources, canonical hashes, both scorers, full RF matrix, per-fit limits and resource receipts](common-start-conditional-branches.json.gz)
