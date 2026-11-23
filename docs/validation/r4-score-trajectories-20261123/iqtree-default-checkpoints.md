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
