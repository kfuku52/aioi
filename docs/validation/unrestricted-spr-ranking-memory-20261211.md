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

The LG+R4 alignment has 502 sequences and 501 amino-acid columns.
The same setting reduced memory both in a ten-round run and in a
run with automatic η selection that stopped after two unrestricted
rounds with small improvement. Each pair reproduced the fitted
tree, model, trace and all likelihood components. Unrooted RF
between the two final trees was zero in each pair.

| Shirokane job | Stop | Search evaluations | Joint log-likelihood | Wall s | Peak RSS MiB | Other equivalent pinned cores |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135257011.2 | Ten-round cap | 10,238,455 | −80974.0720489859 | 1798.61 → 2016.35 | 796.05 → 664.45 | 2.81 → 2.46 |
| 135257012.2 | Ordinary | 10,829,318 | −80258.4464814963 | 1681.43 → 1713.80 | 800.54 → 694.36 | 1.81 → 2.60 |

The repeatable gain was reduced peak RSS. The pairs had different
background CPU use and the recorded wall times varied.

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
| GTR+R4 stream | 135257013 | Running | 3720.01 | 65,929,562 | 51,474,671 / 399,539,006 | 2.04 |
| LG+R4 stream | 135257014 | Running | 3720.01 | 44,880,168 | 34,850,466 / 399,538,988 | 2.81 |

By 12:22 JST both live runs had exceeded the last recorded evaluation
counts of their previous runs. Neither had completed the current pass.

Two additional 10,000-copy X1 simulations, with 1,536 DNA or 768
protein columns, failed on the old ranking implementation under a
7,200-second safeguard. The last GTR+R4 checkpoint was 85,008,202
evaluations at an incumbent joint log-likelihood of −6648076.625637864
(135253508, peak 5.85 GiB). The last LG+R4 checkpoint was 39,414,490
evaluations at −4209390.709358937 (135253512, peak 9.36 GiB). Jobs
135261661 and 135261662 use the installed streaming implementation,
the same input digests and search settings, and a 12-hour wall safeguard.

### Verified Simulation B endpoints at 12 hours

Both streamed runs returned verified partial trees at the 43,200-second
search ceiling. They used the same 10,000-copy, 1,000-species Simulation B
tree and mapping on eight pinned EPYC 9654 cores. The comparison uses
the `0.1.56-dev` prototype from build 135257010. Both runs fitted DTLX
with automatic eta and all-root search. The GTR+R4 run disabled SPR
batching and the LG+R4 run enabled it. The reported times include final
verification, and RF is the unrooted split distance to the simulated tree.

| Job | Model and alignment | Evaluations | Wall s | CPU s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135257013 | GTR+R4, 768 nt | 842,808,455 | 43,202.94 | 81,182.32 | 2166.75 | −2814525.11769215 | 22 |
| 135257014 | LG+R4, 256 aa | 717,475,316 | 43,205.02 | 107,855.62 | 2881.51 | −1304428.7207536744 | 42 |

Both fitted eta, transfer and loss were zero. The GTR+R4 primary
boundary stage reached its ordinary stop after two small unrestricted
rounds and 817,235,685 evaluations. The optional sequence seed began
at about 41,300 seconds of the 43,200-second search ceiling. Its
39,994-evaluation probe reached no finite joint score under the
fitted boundary rates. The alternate then used 25,522,776 evaluations
without replacing the incumbent, and the positive-eta stage never
started. LG+R4 was still in the primary boundary stage at the ceiling.
It had completed one unrestricted pass and had seen 303,167,973 of
399,538,986 placements in the second pass at the last progress sample.
The recorded SPR midpoint scoring phase used 25,891.90 and 29,681.95
seconds, respectively. These are the largest measured search phases.

Input and output digests and RF distances were independently checked.
The two historical runs establish that this prototype can return trees
within these memory limits. Ordinary-stop times and comparison to
GeneRax remain open for these runs.

### Short replay of the GTR+R4 boundary handoff

A macOS experiment restored the verified GTR+R4 boundary tree and
fitted parameters from 135257013, recomputed the initial objective, and
gave each arm a 180-second search ceiling and eight requested threads.
All three probes tested the same 39,994 placements and found no finite
score under the fitted boundary rates. The first arm then entered the
alternate seed search. The two experimental arms entered the main DTLX
search first, with the third arm profiling eta on the incumbent before
starting that search. All three returned verified partial outputs.

| Search after the probe | Wall s | Joint log-likelihood | Fitted eta | RF to truth |
| --- | ---: | ---: | ---: | ---: |
| Alternate seed first | 181.67 | −2814525.11769215 | 0 | 22 |
| Main DTLX first | 183.67 | −2814523.5302791754 | 0.0146944721 | 32 |
| Profile eta, then main DTLX | 182.86 | −2814522.4824705236 | 0.0146924197 | 32 |

The two experiments gained 1.59 and 2.64 joint log-likelihood units
and each returned a tree 10 unrooted splits from the ordinary result.
The RF regression in this replay leaves the default search order in
place. The replay isolates the handoff on one saved state and supplies
no new estimate of full inference time.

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

With a 256 MiB memory limit the same path retained the rank prefixes
and replayed candidates through the memory-planned scorer. A second
diagnostic used both substitution models, three refinement counts
and two staging settings with sequence likelihood alone and with
DTLX at fixed η = 0.2. All 24 pairs reached their ordinary stops
with identical fitted parameters, scores, trees, traces and search
counts. The logs recorded candidate rescoring in all 12 DTLX pairs.
The installed GNU build passed 78 CTests. Mac passed 111 reference
CTests and three focused sanitizer CTests. The explicit 2 GiB
fitted-tree replays on Shirokane are queued as job 135260435.

[Standing five-method comparison](../five_method_comparison.md)

The signed command lines, binary and input digests, observations,
and output inventories are stored in the Shirokane study archive
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.

## Common scoring of the historical Simulation B endpoints

Shirokane job 135288373 rescored the two 12-hour aioi DTLX trees
and the two ordinary-stop GeneRax DTL trees on the same signed
Simulation B inputs. Each alignment contains 10,000 gene copies.
IQ-TREE 3.1.4 refitted the branch lengths and substitution model
on each fixed topology from the emitted and equal-length starts.
The common joint score adds the better of those two sequence
likelihoods to the best of all 19,997 root scores under the
registered fixed-rate DTL model. RF is unrooted distance to the
simulated tree. The common scores use this same procedure on
all four trees.

| Alignment and model | Inference program | Version | Original stop | Original wall s | RF | Common sequence log-likelihood | Common DTL log-likelihood | Common joint log-likelihood |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 768 nt GTR+R4 | GeneRax DTL | 2.1.3 | Ordinary | 49724.39 | 44 | −2791141.7372 | −36392.92525 | −2827534.66245 |
| 768 nt GTR+R4 | aioi DTLX | 0.1.56-dev | 12-hour search ceiling | 43202.94 | 22 | −2791147.3737 | −36392.92522 | −2827540.29892 |
| 256 aa LG+R4 | GeneRax DTL | 2.1.3 | Ordinary | 156933.51 | 156 | −1281023.7668 | −36392.92569 | −1317416.69249 |
| 256 aa LG+R4 | aioi DTLX | 0.1.56-dev | 12-hour search ceiling | 43205.02 | 42 | −1281063.1297 | −36392.92536 | −1317456.05506 |

The final trees differed by RF 26 for DNA and 114 for protein.
GeneRax trees scored 5.63647 and 39.36257 log-likelihood units higher
under the common objective. The two fixed-rate DTL contributions
within each alphabet differed by less than 0.00034 log units.
The original runtime values reflect the stopping rules shown in
the table. The separate rescoring job verified the original tree
identities and input hashes. Its archive inventory has 68 verified
members, including both sequence refits and the all-root DTL output
for each endpoint. [Common scoring protocol](../../benchmarks/shirokane_six_20261206/README.md)
