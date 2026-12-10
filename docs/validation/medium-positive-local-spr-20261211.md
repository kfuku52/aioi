# Positive-eta radius-four SPR on 500–999 gene copies

The existing ordered DTLX local SPR reconciliation workers now also run
on eligible 500–999-copy gene trees. A scan needs full sequence-pattern
batching and at least 2,048 remaining placements and evaluations.
Existing adaptive-schedule, memory, inside-cache and worker gates
continue to apply. At eight cores the workers split two for sequence
and six for reconciliation. Candidate publication and evaluation
accounting use the existing cursor and recheck rules.

## Fixed positive eta screening

Shirokane array 135142549 used three empirical Triphyophyllum families,
GTR+R4 and LG+R4, fixed eta 0.2 and a 160,000-evaluation ceiling. The
comparison builds share source base `486674fe`, compiler, BEAGLE and
input digests. Every set of arms used the same eight pinned physical
cores. The fixed eta exercises the code even with a starting state
that an auto-eta search might leave at zero. The table includes only
pairs at the same completed work. Each compared case reproduced the
model, joint and component likelihoods, branch-labelled tree, RF,
trace, and charged evaluations exactly.

| OG | Tips | Model | Baseline wall s | 2 sequence / 6 reconciliation s | 4 sequence / 4 reconciliation s | Wall reduction at 2 / 6 | Peak RSS MiB at 2 / 6 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| OG0000042 | 502 | GTR+R4 | 45.96 | 35.55 | 36.35 | 22.7% | 400 → 423 |
| OG0000042 | 502 | LG+R4 | 130.62 | 112.17 | 120.46 | 14.1% | 633 → 661 |
| OG0000038 | 524 | GTR+R4 | 54.01 | 46.64 | 43.56 | 13.6% | 583 → 612 |
| OG0000038 | 524 | LG+R4 | 116.77 | 105.94 | 106.56 | 9.3% | 904 → 932 |
| OG0000035 | 600 | GTR+R4 | 90.44 | 88.98 | 86.58 | 1.6% | 391 → 412 |
| OG0000035 | 600 | LG+R4 | 399.00 | 393.59 | 390.21 | 1.4% | 803 → 820 |

The first array (135142098) used invalid fixed-eta syntax and produced
18 argument failures. The replacement array uses `--x-rate fixed:0.2`.
All six triplets reached the same counted work within each case.
The 600-copy LG+R4 case also matched in the shorter reverse-order
80,000-evaluation check (135143951.6), taking 202.45 and 188.20 seconds.

In the 502-copy auto-eta LG+R4 comparison, both arms reached ordinary
stopping at 10,829,318 evaluations (135142937.2). The complete scientific
outputs matched, including joint log-likelihood −80,258.4464814963 and
paired unrooted RF 0. Elapsed time was 2,032.55 → 1,937.54 seconds and
peak RSS was 800 → 799 MiB. The reciprocal-order repeat on eight
EPYC 9654 cores (135165190.22) also reached identical normal
endpoints at 10,829,318 evaluations. Its wall time was
1846.65 → 1781.15 seconds, CPU was 3890.80 → 3834.14 seconds,
and peak RSS was 799.70 → 798.98 MiB. Other pinned-core activity
was 2.32 → 2.03 core equivalents. The extended GTR+R4 comparison
135150088.1 also completed normally and matched the full state at
61,245,977 evaluations. Wall time was 11557.61 → 10978.27 seconds,
CPU was 16413.29 → 16177.09 seconds and peak RSS was 598.89 →
601.20 MiB. Paired RF was zero.
[Ordinary-stop comparisons](freerate-ordinary-stop-20261211.md)

## Standing comparison

The macOS reference-enabled Release build passed 111 tests. The actual
candidate executable completed all 336 aioi fits in the standing panel.
The benchmark reused 224 GeneRax records by exact key and verified every
output inventory and 1,120 RF calculations. All 560 scientific rows
reproduce the published `0.1.56-dev` delivery.
[Standing results](../five_method_comparison.md)

Commands, input hashes, CPU masks, process timings, and full output
archives are in `/opt/benchmark/user/local-benchmarks/aioi-next-performance.84rToAEE`
and the corresponding Shirokane study recorded there.
