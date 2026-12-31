# Ordered accumulation of manual log scales

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

An Apple M2 Max sample of a two-round GTR+R4 search showed the
pinned CPU plugin reading the running sum once for every row of
local log factors. The whole-buffer accumulator now streams four
sources per write. A pair of child totals can use one write too.
For each site the first operand is the previous sum and every
addition follows the caller's order, including duplicate indices.
The original loop handles any group reading its own destination
and all subsequent sources. It also handles a single remaining
source or fewer than 16 sites. Automatic scaling, linear scalers
and partition calls retain their own paths.

## Plugin results

Compare the Release plugin at `fcae2df9` and the grouped variant on
macOS 27.3, Apple Clang 21, no CPU pinning. Discard an AB warmup
and alternate BA and AB for eight measured process pairs. Check the
loaded plugin path in both warmups. The table gives median CPU and
elapsed nanoseconds per source-site add. Every eligible row improved
on both clocks in eight of eight pairs. The 15-site control split
four and four.

| Sites | Sources | CPU ns | Wall ns |
| ---: | ---: | ---: | ---: |
| 15 | 127 | 0.33155 → 0.33174 | 0.33195 → 0.33188 |
| 16 | 31 | 0.28699 → 0.12526 | 0.28754 → 0.12533 |
| 64 | 15 | 0.13743 → 0.08779 | 0.13759 → 0.08779 |
| 256 | 127 | 0.18436 → 0.12642 | 0.18450 → 0.12649 |
| 767 | 127 | 0.17403 → 0.12072 | 0.17441 → 0.12074 |
| 768 | 127 | 0.17049 → 0.12017 | 0.17052 → 0.12029 |
| 768 | 255 | 0.17891 → 0.12080 | 0.17897 → 0.12082 |
| 768 | 499 | 0.18545 → 0.12279 | 0.18554 → 0.12286 |
| 1024 | 64 | 0.17027 → 0.11987 | 0.17047 → 0.11997 |
| 4096 | 64 | 0.15707 → 0.13657 | 0.15718 → 0.13681 |
| 8192 | 64 | 0.18304 → 0.13177 | 0.18314 → 0.13180 |
| 32768 | 64 | 0.22543 → 0.14646 | 0.22583 → 0.14678 |
| 131072 | 64 | 0.22404 → 0.16230 | 0.22429 → 0.16234 |
| 768 | 2 | 0.11794 → 0.08499 | 0.11803 → 0.08504 |

The direct driver used the public BEAGLE API, CPU-4State-Double,
manual log scalers, no vector or thread flag beyond VECTOR_NONE and
THREADING_NONE, one rate class and one identity matrix. For each row
in table order initialize two tips, one internal partial, one scale
buffer per source and one target. Shuffle the source IDs once with
C++20 libc++ `std::mt19937_64(422)` continued across rows. For each
source ID in that order, fill all four states at each site with the
same positive value, using two generator draws in
`ldexp((rng()%1000000+1)*1e-6,-int(rng()%100))`. Prune against a
unit tip to write the local scale. Reset the target and call
`beagleAccumulateScaleFactors` once. Read the site logs at the unit
tip with frequency one in state zero and compare every word to
ordered scalar log addition. Time only the next
`max(5, floor(80000000 / (sites * sources)))` calls on that target.
All total likelihoods and site-log checksums agreed between arms.
The regression test also covers aliasing, a nonzero initial sum,
subnormal inputs and tails on generic and four-state CPU instances.

A first version handled groups of four only. The two-source
control then cost 1.98% more CPU over six pairs. Handling pairs
as well cut CPU by 27.94% in the eight-pair comparison.

## Whole searches and branches

Six alternating process pairs per workload after warmup, one thread
on the same host. The [128-tip GTR+R4 two-round command](short-protein-branches-20270101.md#reproduction)
took 6.940 → 6.833 s wall and 6.912 → 6.803 s CPU. All six pairs
improved on both clocks. Median process peak RSS was 133.3 → 132.7
MiB with three wins. The partial searches all stopped at the round
limit (exit 6, 112,219 evaluations). Tree bytes, ordered trace,
model, Q, reconciliation, scores and budgets matched.

The [branch coordinate workload](transfer-leaves-20270101.md#reproduction)
gave 90.84 → 90.06 ms per sample and 0.379 → 0.378 s CPU per process,
with identical checksums and error diagnostics. The time difference
is inconclusive with three wins on each clock.
