# Memory use during unrestricted SPR ranking

The unrestricted SPR neighborhood on the 10,000-copy Simulation B
contains approximately 399.5 million placements.
The previous implementation appended one 88-byte candidate record
per placement, with approximately 32.7 GiB required for the records
alone before vector growth and likelihood workspaces.

For eligible full scans on trees with at least 4,096 gene copies,
the ranked list now retains the existing joint, sequence and
reconciliation prefixes and the positions used for exploration.
NNI entries remain in order. Greedy batching retains the ordered
improving SPR moves separately. Its memory depends on the number
of such moves. A model update replays all placements in original
order and keeps branch-refined candidates at their original slots.
The same scores and tie breakers determine the refinements.

## Fixed-work check on a real orthogroup

The diagnostic enabled the storage path on Triphyophyllum OG0000042,
which has 502 sequences and 1,503 nucleotide columns. Both GTR+R4
DTLX processes used eight pinned physical cores, fixed η = 0,
the same initial tree and ten unrestricted rounds. Both returned a
verified partial result at the round ceiling. Each pass visited
977,772–977,846 SPR placements and the stream retained 43 rank and
exploration entries. The fitted tree, branch lengths, parameters,
likelihood components and ordered trace matched.

| Shirokane job | Search evaluations | Joint log-likelihood | Wall s | Peak RSS MiB | Other equivalent pinned cores |
| --- | ---: | ---: | ---: | ---: | ---: |
| 135257011.1 | 10,337,498 | −157553.67092021383 | 959.34 → 951.40 | 559.60 → 429.48 | 2.26 → 1.99 |

The reduced peak RSS is the measured gain. The two timing
observations had different background CPU use.

## 10,000-copy searches

The earlier Simulation B GTR+R4 and LG+R4 searches failed with
insufficient memory during unrestricted SPR. They produced no
verified final result. The restarted jobs use the same inputs,
eight pinned cores and a 12-hour safeguard. The rows below are
live checkpoints in the first unrestricted pass. Their objective
is the committed incumbent, which matches the previous
checkpoint for each model.

| Run | Job | State | Elapsed s | Total evaluations | Placements in current pass | Peak RSS GiB |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| GTR+R4 previous | 135250328 | Insufficient memory | 3486.71 | 47,989,327 at last checkpoint | — | 4.62 |
| LG+R4 previous | 135250330 | Insufficient memory | 3100.06 | 43,564,138 at last checkpoint | — | 5.55 |
| GTR+R4 stream | 135257013 | Running at 11:50 JST | 2040.00 | 31,287,821 | 16,832,930 / 399,539,006 | 2.04 |
| LG+R4 stream | 135257014 | Running at 11:50 JST | 1800.00 | 15,465,689 | 5,435,987 / 399,538,988 | 2.81 |

The live rows have different evaluation counts from the previous
runs. They show the current memory footprint and cannot establish
ordinary-stop results.

## Verification

The installed GNU x86 build passed all 78 native CTests. Mac
Release/reference passed 111 CTests, and the focused candidate
ranking and SPR compatibility tests passed under sanitizers.
Twelve tied synthetic FreeRate fixtures, with three refinement
counts and two staging settings per model, reproduced the fitted
model, scores, tree, search work and trace through the normal stop.
The standalone ranking check also streamed 399,539,006 generated
scores and reproduced the expected score prefixes and exploration
positions.

[Standing five-method comparison](../five_method_comparison.md)

The signed command lines, binary and input digests, observations,
and output inventories are stored in the Shirokane study archive
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
