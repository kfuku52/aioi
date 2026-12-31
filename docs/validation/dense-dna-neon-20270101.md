# Ordered dense DNA pairs on Apple arm64

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

The CPU4 partial-pair kernel appeared at the top of 738 sample
stacks on a 128-tip GTR+R4 search. The optimized compiler loop
deinterleaved adjacent sites and spilled matrix entries to the
stack. Transpose each 4×5 matrix once per category, skipping
its padding column, and project onto adjacent parent states.
Retain the four terms of CPU4's dot product in the original
expression and multiply the two finished projections.

The gate requires Apple Clang 21, optimization and NDEBUG without
fast math, Arm NEON enabled, doubles, the original strides, at
least eight sites and an output disjoint from both inputs.
The [identity shortcut](dna-identity-neon-20261230.md) still
runs first. An identity refusal can use the full dense projection.
Short ranges keep the original CPU4 loop.

## Numerical checks

Against `6b36fd65`, the direct CPU-4State-Double plugin comparison
matched all 7,688,448 output doubles byte for byte. It used seed
781273, four categories, full and seven-partition calls where
possible, 24 trials per configuration and 3, 7, 8, 9, 11, 16, 17,
35, 81, 131, 584 and 768 sites. Cases included general matrices,
one or two identities, alternating identity categories, a near
identity, negative entries, signed zero and subnormal partials.
The test also checked which plugin the loader opened.

With C++11 and `-O3 -DNDEBUG`, direct header checks matched a
scalar CPU4 reference for 12,800 cases with `-ffp-contract=on`
and another 12,800 with `-ffp-contract=off`. Seed 78789, all
four rounding modes with and without flush-to-zero, 80 trials
per size, 8–768 sites, shared or distinct children, unaligned
starts, NaN padding and untouched sentinels. The permanent
regression compares a 35-site call to seven short ranges
and checks overlap refusal on both inputs.

## Timing

Apple M2 Max, macOS 27.3, Apple Clang 21 Release. One worker on
a shared machine. Exclude one AB warmup pair, then alternate BA
and AB. Each row uses eight pairs of CPU plugin processes.
Time `floor(1000000 / sites)` partial updates with four categories,
manual log scalers, no scale reads or writes, two dense matrices
and no partitioning or eight consecutive partitions. As in the
[identity benchmark](dna-identity-neon-20261230.md#direct-measurements),
check output digests in every process. Times below are median
nanoseconds per category and site, including the API call.

| Sites | Partitions | CPU ns | Wall ns |
| ---: | ---: | ---: | ---: |
| 8 | 1 | 3.3281 → 2.0355 | 3.3311 → 2.0358 |
| 17 | 1 | 2.8975 → 1.6958 | 2.9003 → 1.6968 |
| 81 | 1 | 2.4559 → 1.4766 | 2.4584 → 1.4830 |
| 81 | 8 | 3.0928 → 1.8402 | 3.1013 → 1.8416 |
| 256 | 1 | 2.3814 → 1.4470 | 2.3838 → 1.4476 |
| 256 | 8 | 2.5423 → 1.5684 | 2.5455 → 1.5695 |
| 584 | 1 | 2.3942 → 1.4708 | 2.3959 → 1.4714 |
| 584 | 8 | 2.5520 → 1.5393 | 2.5557 → 1.5405 |
| 768 | 1 | 2.3875 → 1.4416 | 2.3971 → 1.4422 |
| 768 | 8 | 2.4480 → 1.5175 | 2.4504 → 1.5180 |
| 4096 | 1 | 2.3610 → 1.4233 | 2.3650 → 1.4240 |
| 4096 | 8 | 2.4517 → 1.4892 | 2.4530 → 1.4911 |

All dense rows improved on both clocks in all eight pairs. The
one-identity controls varied from −2.5% to +0.5% on CPU. In an
earlier version the compiled code loaded each input twice, once
per output pair. Loading each four-state operand once into two
registers reduced dense CPU time by a further 10–15% in a
six-repeat screen. Neither changing only the pointer increments
nor adding a destination alias hint matched that improvement.

## Search comparison

Use the [two-round GTR+R4 recipe](short-protein-branches-20270101.md#reproduction)
and [coordinate benchmark](transfer-leaves-20270101.md#reproduction),
one worker, six alternating pairs after warmup. The 128-tip search
took 7.006 → 6.675 s wall (−4.72%) and 6.963 → 6.644 s CPU (−4.58%).
The coordinate benchmark took 90.94 → 87.96 ms per timed sample and
0.381 → 0.369 s CPU per process. Both improved on both clocks in
every pair. Search peak RSS medians rose from 122.8 to 125.0 MiB,
with ranges of 116.0–132.3 and 115.2–129.0 MiB.

All searches stopped at the round limit, exit 6, 112,219 evaluations.
All tree bytes, scores, ordered traces, model parameters, Q,
reconciliation states and budgets agreed. The fixed-work checksums
and maximum branch errors also matched. Whole-search results cover
this partial workload on the measured Mac.
