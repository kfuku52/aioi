# Routing repeated DTL placements through saved slots

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

The DTL scorer stores the last completed score for each equivalent
target and cut window. It also used to build a hash table of pending
placements for every block of at most 8,192 moves. A 32-bit cut ID
and a 32-bit pending index now share the space of the former cut ID
on 64-bit builds. The workspace row limit bounds the node count.
Larger direct calls and explicit memory budgets keep the old map.

A pending index is only a hint. It must identify an earlier entry in
this block with both the same cut representative and the same target
slot. Another cut may replace the index, even twice in one block.
Committed scores remain readable until the whole block succeeds.
The number and order of distinct DTL scores and the sequence search
are unchanged. Tests exercise colliding slots, already saved hits,
a stale index after cancellation, failed scratch allocation, retry,
a late memory plan and ordered equality to the map implementation.

Mac Release passed 121/121 CTests, Shirokane 92/92 and the Mac
AddressSanitizer and UndefinedBehaviorSanitizer build passed
`spr_dtl_neighborhood`. The [five-method comparison](../five_method_comparison.md)
completed 560/560 fresh fits with the same scientific results.

## Reconciliation alone

The [driver and input settings](graft-vectors-20261229.md#checking-the-dtl-score-stream)
are unchanged. In both arms the complete streams contain 399,507,456
Mosaic and 399,471,516 Skew scores. All 798,978,972 scored values
matched by ordered digest within each platform. The 682 scalar tail
placements on Mosaic are outside the stream. Mac A reuses the
[previous worker trial](dtl-worker-reuse-20261230.md#reconciliation-alone).
B also includes sequence trials that this driver does not call.
On the shared M2 Max with eight workers, CPU fell 1.32% and
instructions fell 1.19%. Wall time rose 6.45%. Sequential runs had
different background load.

| Tree | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 1294.84 / 1153.41 | 2841.30 / 2805.18 | 794.86 / 771.83 | 16157.07 / 16009.21 |
| Skew | 478.85 / 734.71 | 1150.03 / 1133.36 | 691.95 / 705.05 | 6767.92 / 6643.95 |

On Shirokane, A uses tree `6f31ef62` and B `58ff7802`. Only the DTL
scorer and its tests differ. Job 137597895 replayed 16,777,216 moves
per input from offset 301,989,888, on eight pinned Xeon 6966P-C cores.
All eight runs finished, matching the previous Linux digests. Wall
time fell 5.49% in total, with two slower pairs. CPU fell in all four,
by 1.64% in total. Other busy time estimates occupation of those cores
outside the scorer, including the digest process.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 46.66 / 40.68 | 152.69 / 148.65 | 523.91 / 522.41 | 94.27 / 60.73 |
| Skew | BA | 27.49 / 28.01 | 90.58 / 89.26 | 426.30 / 426.30 | 35.03 / 55.07 |
| Mosaic | BA | 41.81 / 41.90 | 150.83 / 149.62 | 522.02 / 521.91 | 40.34 / 64.42 |
| Skew | AB | 26.17 / 23.74 | 90.32 / 88.96 | 425.04 / 425.04 | 29.91 / 15.71 |

Job 137598787 replayed the complete streams on eight pinned Xeon
6966P-C cores. All four runs finished and matched the original Linux
digests. Total wall time fell 14.17% and CPU time fell 4.10%.
The new code had substantially less competing work, especially on
Mosaic, so the wall difference overstates the evidence for a gain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 765.80 / 643.54 | 2243.07 / 2136.95 | 761.42 / 761.42 | 1371.82 / 704.26 |
| Skew | BA | 402.41 / 359.08 | 1231.99 / 1195.63 | 688.05 / 689.55 | 266.51 / 184.15 |

## Search with sequence scoring

The [10k fixed-root protocol](deferred-dtl-moves-20261230.md#effect-on-10k-searches)
uses 1,000 species, 1,536 nucleotides or 768 amino acids, positive
transfer and DTLX with η fixed to zero. Shirokane builds 137596707
and 137597894 used GCC 13.2 Release, local XFS, GNU time and eight
pinned Xeon 6966P-C cores per pair. The time for a round covers
`round_start` through `search_end` for the primary search.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137597980.1 | Mosaic GTR+R4 | BA | 1055.76 / 1070.11 | 3118.16 / 3230.69 | 11.585 / 11.589 | 908.78 / 921.96 | -4897168.248389 | 142 |
| 137597980.2 | Mosaic GTR+R4 | AB | 1002.48 / 985.26 | 2945.80 / 2930.42 | 11.584 / 11.589 | 855.38 / 842.89 | -4897168.248389 | 142 |
| 137597980.3 | Skew GTR+R4 | AB | 751.09 / 735.67 | 2088.18 / 2090.50 | 11.507 / 11.511 | 612.77 / 593.86 | -4839774.681974 | 324 |
| 137597980.4 | Skew GTR+R4 | BA | 749.51 / 727.49 | 2132.31 / 2132.10 | 11.506 / 11.505 | 607.86 / 592.88 | -4839774.681974 | 324 |
| 137597981.1 | Mosaic LG+R4 | AB | 927.49 / 914.32 | 3443.76 / 3429.59 | 7.543 / 7.541 | 792.36 / 784.55 | -4247381.512406 | 186 |
| 137597981.2 | Mosaic LG+R4 | BA | 926.32 / 940.86 | 3331.47 / 3536.13 | 7.545 / 7.543 | 794.26 / 810.99 | -4247381.512406 | 186 |
| 137597981.3 | Skew LG+R4 | BA | 949.16 / 937.34 | 3436.36 / 3423.86 | 7.438 / 7.437 | 800.21 / 785.89 | -4184075.509149 | 446 |
| 137597981.4 | Skew LG+R4 | AB | 953.08 / 952.43 | 3505.71 / 3392.42 | 7.440 / 7.439 | 810.74 / 808.70 | -4184075.509149 | 446 |

All 16 fits stopped at the requested limits (exit 6). None were
missing, failed or timed out. DNA completed one unrestricted round
within 420,000,000 evaluations and 19,000 s per run. Protein reached
84,021,000 evaluations with a safety limit of 6,500 s. Scores,
branch lengths, topology, fitted model, reconciliation, trace and
search record matched within each pair. Mutual RF was zero. The
table reports absolute unrooted RF to simulated truth.

Wall time fell in 3/4 pairs for each model, by 1.13% for GTR+R4
and 0.30% for LG+R4 in aggregate. CPU rose 0.97% and 0.47%.
Exclusive search time, which includes the DTL stream, fell in
all eight pairs, by 3.81% and 2.50% respectively. These small
end-to-end changes on shared hosts do not establish a speedup to
convergence.
