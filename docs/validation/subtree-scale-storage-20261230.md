# Reuse BEAGLE subtree scale storage

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Data flow

The shared incremental four-rate evaluator has stable partial indices
for 500–999 tips. On the non-fixed protein path, write each local log
scale to its existing slot. Add the child totals there in postorder.
Only the total survives until that partial is replaced. This removes
one scale copy per changed node and reduces the requested scale
buffers from 2n − 1 to n. For 500 tips and 513 patterns the 499
removed double arrays account for 1.95 MiB before padding.

The DNA SPR probe can accept a previous ancestor partial when a
lower partial is bit-identical. It can still need the ancestor's local
scale for a new sum. Keep the separate slots on DNA. Outside the
probe, clear the input tags and write directly to the total buffer.
The next probe rebuilds local scales before it can use the shortcut.
Fixed-root layouts, grouped scales at 1,000 tips and above, and
constrained memory paths keep their previous behavior.

## Isolated scorer

An Apple M2 Max driver replaced only the sequence likelihood object
against the same BEAGLE runtime. Seed 631377, uniform observations
with occasional missing tips, positive terminal lengths, internal
branches of 0 or 0.125 and rate categories 0, 0.5, 1 and 2.5 with
equal weights. The balanced 500 × 513 and 999 × 197 inputs used
201 and 257 branch edits then as many SPR probes per pass. The
502 × 65 ladder used 19 of each. Two passes included skipped cursor
positions and full checks at the start and after each pass. Each
case ran with one and eight requested workers in both arm orders.

All 48 runs completed. Every one of 15,336 paired scores including
repeats was bit-identical. The largest absolute deviation from the
independent full-tree evaluator was 1.17 × 10⁻¹⁰ or less. Timed
loops exclude reference checks. RSS covers the entire process.

| Model | Matched scores | Wall s | CPU s | Max MiB | Retired instructions, billions |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 7,668 | 0.7912 → 0.6862 | 0.7054 → 0.6577 | 96.08 → 96.02 | 95.744 → 95.759 |
| LG+R4 | 7,668 | 4.8945 → 5.1292 | 4.5597 → 4.5690 | 360.64 → 358.08 | 667.299 → 666.048 |

## Real Triphyophyllum orthogroups

Snapshots `ea878215` and `ee3f71f0` used one CPU plugin per platform.
Shirokane GCC 13.2 Release builds 137601667 and 137601840 ran on
mjobs 137601859. Apple Clang 21 used the installed Mac binaries.
Both used the same files and starts within each pair, eight threads,
DTLX ML, seed zero, all roots, automatic η, screened sequence seed,
no support, Viterbi derivation, radius-four adaptive SPR staging,
SPR batching on for LG only, NNI batching off, FreeRate scale step
off, stop gain one and a single round capped at 10¹² evaluations.
Shirokane also had an external 1,800 s limit per arm.

Each row combines AB and BA. Time columns are sums and memory
is the maximum RSS. Seq is exclusive sequence evaluation time.
Counts and scores are per run within platform. OG0000065 at 407
tips is the unchanged-path control. All 32 Shirokane and 16 Mac
fits stopped at the round limit. No failures, missing fits, timeouts
or normal stops. Within each pair, tree and trace hashes, counts
and joint, sequence and reconciliation scores agreed. Mutual RF
was zero for all 24 pairs.

| System | Model | OG | Tips × sites | Wall s | CPU s | Max MiB | Seq s | Evaluations | Joint log likelihood |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| mjobs | GTR+R4 | 35 | 600 × 1752 | 55.51 → 54.23 | 101.19 → 101.05 | 403 → 402 | 18.24 → 16.93 | 162542 | -21924.698171 |
| mjobs | GTR+R4 | 38 | 524 × 2241 | 67.75 → 60.59 | 132.42 → 130.84 | 581 → 578 | 11.75 → 10.69 | 157125 | -167035.266925 |
| mjobs | GTR+R4 | 42 | 502 × 1503 | 50.80 → 41.73 | 90.66 → 88.92 | 411 → 408 | 7.76 → 7.08 | 141581 | -159099.718328 |
| mjobs | GTR+R4 | 65 | 407 × 1803 | 39.41 → 36.21 | 72.52 → 72.24 | 582 → 580 | 8.83 → 8.14 | 100896 | -85156.793416 |
| mjobs | LG+R4 | 35 | 600 × 584 | 110.20 → 115.40 | 260.81 → 263.28 | 812 → 809 | 51.36 → 54.42 | 105510 | -15795.100497 |
| mjobs | LG+R4 | 38 | 524 × 747 | 127.81 → 111.14 | 260.76 → 268.40 | 905 → 902 | 29.38 → 24.26 | 95419 | -124135.669721 |
| mjobs | LG+R4 | 42 | 502 × 501 | 65.82 → 64.79 | 141.52 → 141.45 | 634 → 634 | 17.89 → 17.37 | 93251 | -81424.404382 |
| mjobs | LG+R4 | 65 | 407 × 601 | 64.26 → 62.70 | 157.54 → 157.89 | 1662 → 1664 | 85.21 → 83.36 | 65190 | -61135.821324 |
| M2 Max | GTR+R4 | 42 | 502 × 1503 | 30.41 → 31.67 | 49.94 → 50.13 | 601 → 579 | 8.71 → 8.98 | 141372 | -159099.718328 |
| M2 Max | GTR+R4 | 38 | 524 × 2241 | 49.94 → 49.01 | 78.78 → 75.13 | 880 → 803 | 13.45 → 13.33 | 157326 | -167035.266939 |
| M2 Max | LG+R4 | 35 | 600 × 584 | 185.00 → 195.28 | 158.86 → 163.51 | 1064 → 975 | 114.30 → 123.77 | 105510 | -15795.100498 |
| M2 Max | LG+R4 | 42 | 502 × 501 | 78.27 → 79.99 | 125.05 → 126.76 | 870 → 955 | 37.24 → 38.15 | 93261 | -81424.404382 |

For the three eligible Shirokane DNA families elapsed fell 10.06%,
CPU 1.07% and exclusive sequence time 8.09%. On LG elapsed fell
4.11%, CPU rose 1.51% and exclusive sequence time fell 2.63%.
The unchanged DNA control also ran 8.12% faster by wall time.
Mac elapsed rose 0.41% on DNA and 4.56% on LG. Mac CPU changed
by −2.69% and +2.24%. Shared load can dominate small changes.
The adoption relies on eliminating copies, the smaller protein
allocation and the direct DNA result. It gives no guarantee of
shorter searches or lower process RSS on every input.

Mac CTest passed 121/121 in 365.12 s with references enabled.
Shirokane passed 92/92 in 411.27 s. The independent
[five-method control](../five_method_comparison.md) completed
560 fresh fits with unchanged results.

## Larger alignments and dispatch boundaries

The second Mac panel kept the sequence objects from the isolated
test. Both arms now loaded the same CPU plugin from the build of
snapshot `7d0cc174`. Its library inventory was checked, and arm
order was reversed. Balanced inputs used (tips, sites, edits per
type per pass) of (499, 257, 16), (500, 1,793, 159), (902, 751,
159) and (1,000, 127, 19). A 999-tip ladder used 73 sites and 27
edits per type. The 499 and 1,000 tip fixtures exercise other
dispatch paths. Memory includes initial and final oracle checks.
Timing covers only the two paired edit loops per pass.

The first attempt to parse the ladder exceeded the M0 Newick
depth limit of 512 on both builds. The completed test constructs
the identical topology, parent links, traversal order and lengths
as a Tree in memory. It agreed with the parsed 502-tip ladder on
both models and arms. This exercises scoring below the parser.
The depth limit on input files still applies.

| Model | Tips | Scores | Wall s | CPU s | Max MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 500, 902, 999 | 5,556 | 3.3514 → 2.8403 | 1.8636 → 1.8262 | 277.73 → 277.63 |
| GTR+R4 | 499, 1,000 | 584 | 0.0706 → 0.1005 | 0.0588 → 0.0688 | 56.08 → 56.05 |
| LG+R4 | 500, 902, 999 | 5,556 | 13.0284 → 11.1522 | 10.1131 → 9.7382 | 1170.38 → 1162.47 |
| LG+R4 | 499, 1,000 | 584 | 0.5096 → 0.4721 | 0.3635 → 0.3510 | 192.58 → 192.58 |

All 80 scoring runs completed. All 12,280 paired scores including
repeats were bit-identical. The largest full-reference discrepancy
was below 1 × 10⁻⁹. For eligible inputs the CPU changes were −2.01%
for DNA and −3.71% for protein. The larger wall differences under
concurrent load are poor estimates of the isolated effect.
