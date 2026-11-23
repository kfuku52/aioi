# Comparing FreeRate candidates after profiling a common branch-length factor

For each of 36 pairs of fitted GTR+R4 or LG+R4 models, two models were scored on the same 10,000-tip tree after optimizing one multiplier shared by all its branches. This preserves relative branch lengths. The 72 states include empirical Kew loci and an independently generated multicopy family B. Each candidate search kept the best fully scored scale, including scale 1. One search started at 1. The other used a pilot of 32 patterns stratified by divergence and coverage before the full-data search. The reference tried a grid spanning 1/16 through the lower of 16 and the scale allowed by the branch limit, incorporated all trial winners, and refined its local maxima. It is a measured reference over that range.

| Cohort | Scale search | States | Full evaluations | Largest shortfall in log L | Largest shortfall per site | Paired choices changed | Median process CPU s |
|---|---|---:|---:|---:|---:|---:|---:|
| Original | Start at 1 | 56 | 7–8 | 17.754956 | 0.09105 | 0/28 | 2.69 |
| Original | 32-pattern pilot | 56 | 7–8 | 6.227306 | 0.01064 | 0/28 | 4.46 |
| Original | Full reference | 56 | 36–56 | 0.000000 | 0.00000 | 0/28 | 11.77 |
| Independent multicopy B | Start at 1 | 16 | 7–8 | 28,174.864332 | 36.68602 | 0/8 | 3.99 |
| Independent multicopy B | 32-pattern pilot | 16 | 7–8 | 0.000000 | 0.00000 | 0/8 | 6.64 |
| Independent multicopy B | Full reference | 16 | 41–55 | 0.000000 | 0.00000 | 0/8 | 20.49 |

Both short searches agreed with the reference on 32 strict pairwise decisions and four ties at tolerance 0.000001. Model choice alone concealed a substantial difference on family B. Even when it selected the same winner, starting at 1 missed the best measured score by up to 28,174.86 log units. The pilot reduced that worst shortfall below 0.000001 on B. Its largest shortfall on the original cohort was 6.23 log units on a Kew GTR tree. Starting at 1 cost less process CPU in both cohorts. Two Kew LG states improved by 4.60 and 4.71 over the previous reference after refining multiple scale intervals.

Aioi and IQ-TREE independently rescored the three returned branch-scaled trees in each state. All 432 scores agreed within 0.0001 log units. A rebuilt executable interrupted the first pass after 41 complete states. The continuation retained the verified runs, reconciled the unfinished state and verified the original unscaled likelihood for the 24 states whose previous native evaluator path had changed. The archive identifies the binary in each execution. These times cover fixed-tree model comparison. The time to reach the same likelihood during topology search requires a separate measurement. [Traces, source, independent scores, per-site differences, commands and resources](common-scale-brackets.json.gz)
