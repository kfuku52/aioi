# Sharing a fixed-tree observation map across model trials

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

Below 250 tips each ordinary CPU model trial prunes its own tree even
when several trials run together. On eligible Apple arm64 builds each
trial now uses the same read-only pattern classes and local scale
indices. Matrices, numeric rows, scale sums and BEAGLE handles are
private. An unscreened gradient can build the map before the first
scalar trial. A rejected layout keeps ordinary pruning. Resource
failures during team setup can still use serial trials.

The [serial DNA](dna-fit-20270101.md) and [LG](lg-fit-20270101.md)
eligibility checks on compiler, backend, scaling, compression and
budgets still apply. The new path covers multiple requested threads
at 16–249 tips. This does not change the choice of trial count, scoring
order, site partitions on larger trees or the opt-in class algorithm.

## Paired measurements against `0d2cbd8b`

Apple M2 Max, macOS 27.3, Apple Clang 21, Release, pinned CPU plugin.
Inputs and CLI follow the [branch profile recipe](short-protein-branches-20270101.md#reproduction).
Use 128 tips, eight requested threads, `--write-model model.txt`, two
rounds and 200,000 evaluations. Run serially on the shared machine,
discard one AB warmup and alternate BA then AB for four pairs.
Wall time covers launch to exit and CPU includes all child threads.
All medians are in seconds or MiB. Both searches stopped at the round
limit (exit 6). Each improved on both clocks in all four pairs.

| Model | Wall | CPU | Peak RSS | Trials in parallel | Evaluations |
| --- | ---: | ---: | ---: | ---: | ---: |
| LG+R4 | 12.834 → 11.884 | 14.785 → 13.204 | 244.9 → 234.0 | 4 | 114,501 |
| GTR+R4 | 11.610 → 7.334 | 11.500 → 7.248 | 129.5 → 126.8 | 1 | 112,219 |

Wall time fell 7.4% and 36.8% respectively. GTR at this size stays
below the million node-pattern-state threshold for parallel trials.
Every pair matched on tree and exported model bytes, ordered trace,
scores, Q, reconciliation state, budgets and stop. These are partial
searches with the same work per model.

## Fixed-tree probes

Use `aioi_r4_model_fit_probe alignment.fa gene.nwk TYPE 256 THREADS`
on the same generator with floor(tips / 4) species. TYPE is `dna`
for GTR and `aa` for LG. For mixed inputs edit zero-based FASTA lines
1, 9, 17, … from column 1 in steps of 11, using gaps at even columns
and B (protein) or R (DNA) elsewhere. The
[ladder construction](neon-protein-tiles-20270101.md) extends to 128
tips. Six balanced pairs per row after warmup, medians of the probe's
fit clocks and the process peak RSS from wait4.

| Model, tips, threads | Wall | CPU | Peak RSS | Evaluations |
| --- | ---: | ---: | ---: | ---: |
| LG, 128, 8 | 0.589 → 0.409 | 0.974 → 0.669 | 102.8 → 65.6 | 256 |
| LG mixed, 128, 8 | 0.523 → 0.338 | 0.767 → 0.488 | 121.4 → 79.2 | 169 |
| LG ladder, 128, 8 | 0.412 → 0.409 | 0.587 → 0.586 | 112.5 → 103.3 | 175 |
| LG, 249, 8 | 1.029 → 0.654 | 1.955 → 1.228 | 193.5 → 100.9 | 256 |
| LG, 250, 8 | 1.194 → 1.102 | 2.179 → 2.109 | 195.9 → 194.3 | 256 |
| GTR, 128, 8 | 0.471 → 0.149 | 0.457 → 0.143 | 31.3 → 28.5 | 256 |
| GTR mixed, 128, 4 | 0.455 → 0.142 | 0.453 → 0.141 | 37.1 → 24.1 | 256 |
| GTR ladder, 128, 8 | 0.388 → 0.390 | 0.387 → 0.389 | 31.2 → 32.8 | 256 |

All non-clock fields matched, including worker counts and independent
scores. The ladders gained little. The 250-tip row is a control outside
the new range. Host variation affects these short timings. Eight more
pairs at 128 tips and one thread changed median wall time by +0.11% for
LG and +0.36% for GTR. Single-thread LG RSS medians rose from 33.5 to
48.8 MiB, with both builds ranging from about 32 to 50 MiB. The parallel
RSS decrease is workload specific.

Regression tests check exact fits after a root reorder, odd budgets
and a warm restart. A 16-tip, 1,621-pattern LG gradient checks a
single scale-map allocation across four trials. Refusing the first
replica's root storage leaves one worker and the same 17 evaluations,
score, rates and weights. A subsequent four-worker retry agrees.

## Extension to serial pruning at 250–499 tips

A second comparison uses `0794839b` as baseline. The new guard checks
whether the backend partitions sites across an eight-worker team.
Serial pruning can now reuse the map through 499 tips even with multiple
requested threads. The site-partitioned path and trees with cached
subtree scales retain their previous behavior. The regression adds
compressible 250-, 399- and 400-tip layouts with four or eight
requested threads, a reordered root and unscreened refits.

Use the same host, inputs, probe limits and timing method as above with
four alternating measured pairs per row. All pairs matched on every
non-clock field. The 250-tip ladder completed 138 evaluations and the
other probes reached 256. The trial and full builds used byte-identical
objects across all 62 product translation units.

| Model, tips, threads | Wall s | CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: |
| LG, 250, 8 | 1.003 → 0.611 | 1.954 → 1.159 | 213.1 → 105.2 |
| GTR, 250, 8 | 0.367 → 0.114 | 0.863 → 0.266 | 114.0 → 60.8 |
| LG ladder, 250, 8 | 0.771 → 0.768 | 1.032 → 1.032 | 232.7 → 194.5 |
| GTR mixed, 250, 8 | 0.527 → 0.230 | 1.168 → 0.455 | 151.5 → 73.7 |
| LG, 399, 8 | 1.456 → 0.974 | 3.082 → 1.961 | 308.1 → 157.6 |
| LG, 400, 4 | 1.226 → 0.780 | 3.105 → 1.926 | 312.2 → 132.4 |
| LG, 400, 8 | 0.828 → 0.814 | 3.714 → 3.642 | 157.2 → 183.5 |
| LG, 499, 4 | 2.198 → 1.391 | 3.844 → 2.326 | 384.0 → 232.2 |
| GTR, 499, 8 | 0.733 → 0.236 | 1.699 → 0.528 | 223.8 → 90.7 |
| LG, 500, 8 | 3.946 → 4.030 | 3.878 → 3.958 | 142.3 → 142.4 |
| GTR, 500, 8 | 1.803 → 1.771 | 1.763 → 1.725 | 116.1 → 92.9 |

Each newly eligible balanced or mixed case improved in every pair on
both clocks. At 400 tips, eight requested LG workers still divided sites,
and peak RSS rose 16.7%. The 500-tip controls both used one worker.

For the CLI use the same two-round command with 256 tips, 64 species,
eight requested threads, `--write-model model.txt` and a 45,000-evaluation
limit. Both methods reached the evaluation ceiling (exit 6), using four
model trials at once. All four pairs per model agreed on the tree,
scores, Q, model, reconciliation, trace, budget and stop.

| Model | Wall s | CPU s | Peak RSS MiB | Objective |
| --- | ---: | ---: | ---: | ---: |
| LG+R4 | 4.324 → 3.974 | 5.005 → 4.453 | 439.1 → 398.6 | −76752.76381972626 |
| GTR+R4 | 7.996 → 3.882 | 14.072 → 5.840 | 350.2 → 287.7 | −135118.78322551848 |

LG wall time fell 8.1% and GTR 51.45%. GTR model files matched byte for
byte. LG fitted a zero category rate, so both versions reported
`zero_category_rate` and left the export absent. An initial baseline
warmup assumed an export and was discarded. The rerun checked the zero
rate, status, diagnostic and file absence in both arms.

The first 500-tip LG control took 2.1% longer on the newer build.
Six more pairs starting with the newer build gave wall medians of
3.758 → 3.763 s (three faster), CPU 3.742 → 3.753 s and RSS
179.6 → 142.4 MiB, in baseline → new order. Neither build took the
new path. These results leave small timing differences and memory
effects on the controls unresolved.
