# Batched sequence-only NNI experiment

The comparison supplies the same terminal-rooted NJ and alignment to five
arms across eight conditions from five alignments. The declared models are
GTR+G4, GTR+R4, LG+G4 and LG+R4. IQ-TREE additionally takes +FO with GTR
to fit nucleotide frequencies. Every invocation uses one thread and a
90-second external wall limit. All aioi diagnostic arms have one million
evaluations and 50 rounds per invocation. There are two timing blocks with
opposite order within each case and the same seed in each block.

The aioi arms include the public CLI's SPR radius 4, the previous prototype
with one five-edge NNI at a time, a batched local NNI prototype, and the
same batched prototype followed by perturbations. The IQ-TREE 3.1.4
release runs its own search and stopping rule with the supplied starting
tree. The manuscript comparison has a separate default-search protocol.

## Implementation

The IQ-TREE 3.1.4 source served as the reference for batched compatible
moves, reduced NNI scans around recently changed edges, and perturbation
of a candidate tree pool. [Local NNI and model refit](https://github.com/iqtree/iqtree3/blob/v3.1.4/tree/iqtree.cpp#L3210) · [Candidate tree perturbation](https://github.com/iqtree/iqtree3/blob/v3.1.4/tree/iqtree.cpp#L3158) · [Five-edge branch optimization](https://github.com/iqtree/iqtree3/blob/v3.1.4/tree/phylotree.cpp#L4193)

The batched variant uses aioi's existing sequence likelihood and branch
optimizer. It greedily selects improving NNIs on disjoint five-edge
neighborhoods, evaluates their combined tree, and performs a one-pass
branch sweep. When a batch scores below the best single candidate, it
uses the best single candidate followed by a branch sweep. After an
accepted step it scans within two edges of the selected central branches
and scans the remaining edges when that local scan stalls. On a full
stall the primary search polishes branches and refits the substitution
model. It starts a fresh full scan if that increases the log likelihood
by more than 0.01 nat.

The pool variant takes up to 12 perturbed starts from at most five
distinct retained trees. A perturbation applies random NNI moves on about
half of the internal edges. Each local probe uses up to four rounds
under the current model parameters and the shared per-run budgets. The
incumbent changes only for improved likelihood. An improvement above
0.01 nat triggers a substitution refit and a rescore of the pool under
the updated parameters. Smaller improvements receive a final refit
when the shared budget permits.

The separately built prototype is available as an
[experimental patch](research-search.patch). The patch applies to the
current production source state and includes the earlier prototype
needed for the single-move control. The two new values for the
experimental `--research-search` switch are `batched-nni` and
`batched-stochastic`. Both require `--topology-moves nni`,
`--root-search fixed`, `--sequence-seed off`, `--reconciliation none`
and a terminal-rooted DNA or protein tree.

## Measurements

The local host was Mac14,13 running arm64 macOS 27.0.1, build 26A434.
The timed prototype was a native CMake Release build. Three cases ran
concurrently, with one additional worker for the standing reconciliation
benchmark during part of the first block. The durations include process
start, initial fitting, search, final verification and output. Time to
target is the first observed checkpoint within 0.1 nat of that block's
IQ-TREE final value. Native progress and IQ-TREE log records have
different sampling intervals. Two same-seed blocks measure timing
repeatability on this host.

The score-only replay holds the fitted model and tree, including branch
lengths, fixed in IQ-TREE to check the reported native likelihood.
A separate post-run fixed-topology refit uses IQ-TREE's `-te` mode
to estimate continuous parameters on the first block's batched and
IQ-TREE trees. [IQ-TREE command reference](https://iqtree.github.io/doc/Command-Reference)

The [protocol](protocol.json) records the cohort and controls. The
[evidence](sequence-diagnostics.json.gz) contains per-process commands,
results, likelihood observations, and validation counts. The
[standing reconciliation audit](standing-audit.json) records the
five-method run on the prototype binary with the experimental switch
omitted.

## Results

The entries give the median wall time from the two blocks and final log
likelihood minus the IQ-TREE value in nat. A partial run exports a tree at
the native limit. A timeout has no exported tree.

| Case | SPR radius 4 | Previous five-edge NNI | Batched NNI | Batched NNI + pool | IQ-TREE 3.1.4 |
|---|---:|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 10.84 s / +0.0338 | 5.97 s / +0.0338 | 2.98 s / +0.0336 | 11.64 s / +0.0336 (partial/partial) | 3.78 s |
| DNA 56 × 766 · GTR+G4 | 4.92 s / -0.3843 | 4.70 s / -4.6647 | 3.77 s / -4.1319 | 6.66 s / -4.1319 | 14.26 s |
| DNA 56 × 766 · GTR+R4 | 4.99 s / -0.5308 | 5.43 s / -5.3376 | 3.71 s / -4.5962 | 6.83 s / -4.5962 | 32.37 s |
| Yeast protein 22 × 654 · LG+G4 | 50.55 s / +0.0008 | 24.05 s / +0.0008 | 12.13 s / -11.0414 | 72.87 s / -0.0401 (partial/partial) | 30.40 s |
| Yeast protein 22 × 654 · LG+R4 | 61.31 s / +0.0012 | 45.98 s / -0.8306 | 43.67 s / -11.4007 | 90.05 s / — (timeout/timeout) | 31.55 s |
| DNA 25 × 2,895 · GTR+R4 | 20.93 s / +6.2848 | 18.53 s / +2.9008 | 12.42 s / +2.8993 | 24.67 s / +6.2357 (partial/partial) | 9.10 s |
| Protein 21 × 470 · LG+G4 | 33.30 s / +0.0001 | 8.69 s / -3.3296 | 7.24 s / +0.0001 | 57.43 s / +0.0001 (partial/partial) | 21.14 s |
| Protein 21 × 470 · LG+R4 | 37.26 s / +0.1181 | 20.42 s / -2.0761 | 19.91 s / +0.1181 | 67.13 s / +0.1181 (partial/partial) | 22.16 s |

The times below use the first observed checkpoint within 0.1 nat of
IQ-TREE’s final likelihood. A dash indicates that no checkpoint
reached the target in at least one block. A timeout may reach the target
in the progress log.

| Case | SPR radius 4 | Previous five-edge NNI | Batched NNI | Batched NNI + pool | IQ-TREE 3.1.4 |
|---|---:|---:|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | 2.17 | 1.65 | 1.72 | 1.72 | 0.32 |
| DNA 56 × 766 · GTR+G4 | — | — | — | — | 0.96 |
| DNA 56 × 766 · GTR+R4 | — | — | — | — | 1.27 |
| Yeast protein 22 × 654 · LG+G4 | 14.65 | 10.45 | — | 24.67 | 0.74 |
| Yeast protein 22 × 654 · LG+R4 | 31.76 | — | — | 63.29 | 13.92 |
| DNA 25 × 2,895 · GTR+R4 | 4.58 | 7.93 | 2.99 | 2.69 | 2.64 |
| Protein 21 × 470 · LG+G4 | 9.33 | — | 3.70 | 3.65 | 0.38 |
| Protein 21 × 470 · LG+R4 | 25.08 | — | 11.93 | 11.93 | 22.16 |

| Method | Complete | Partial | Timeout | Failed | Missing | Median peak MiB for complete runs |
|---|---:|---:|---:|---:|---:|---:|
| SPR radius 4 | 16 | 0 | 0 | 0 | 0 | 54.84 |
| Previous five-edge NNI | 16 | 0 | 0 | 0 | 0 | 53.05 |
| Batched NNI | 16 | 0 | 0 | 0 | 0 | 50.99 |
| Batched NNI + pool | 4 | 10 | 2 | 0 | 0 | 21.06 |
| IQ-TREE 3.1.4 | 16 | 0 | 0 | 0 | 0 | 16.88 |

The fixed-topology refit restarts continuous optimization under IQ-TREE's
normal initialization. The first two columns show refitted minus original
log likelihood. An independent refit can find a lower local optimum,
especially with FreeRate. The last column compares the resulting refits.
The large gaps on DNA 56 and both yeast conditions persist in these
refits. The batched and IQ-TREE trees in those four conditions have
different unrooted splits. All 62 native exported states passed the
score-only replay, with a maximum absolute difference of 0.000065 nat.

| Case | Batched tree refit change | IQ-TREE tree refit change | Batched tree minus IQ-TREE tree |
|---|---:|---:|---:|
| DNA 17 × 1,998 · GTR+G4 | -0.0311 | +0.0027 | -0.0002 |
| DNA 56 × 766 · GTR+G4 | -0.0613 | -0.0037 | -4.1895 |
| DNA 56 × 766 · GTR+R4 | -0.1939 | -0.0254 | -4.7647 |
| Yeast protein 22 × 654 · LG+G4 | -0.0047 | -0.0043 | -11.0418 |
| Yeast protein 22 × 654 · LG+R4 | -0.0014 | -0.0001 | -11.4020 |
| DNA 25 × 2,895 · GTR+R4 | -6.0012 | -0.0176 | -3.0843 |
| Protein 21 × 470 · LG+G4 | -0.0002 | -0.0001 | +0.0000 |
| Protein 21 × 470 · LG+R4 | -0.1611 | -0.0418 | -0.0012 |
