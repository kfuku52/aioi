# Reusing the DTL source for repeated inside rows within a cut

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

A target whose outside weights change needs a new dot product.
For a fixed cut the vector encoding duplication, speciation and transfer
can still be identical. A worker now keeps eight source vectors keyed
by the target's unchanged inside row ID. The whole ID must match.
Tags expire on every new group, including a retry. A changed inside
row always uses ordinary assembly. Original dot order, normalization
and log scales are unchanged. The new `spr_dtl_source_hits` counter
counts reuse after the existing dot lookup.

The table requires at least eight repeated IDs in the unrestricted
dot index, at least 127 species states and room for eight vectors
within 256 KiB per worker. It is optional. An explicit memory plan
disables and releases the table, even during block readout. The dot
budget is unchanged on the tested 64-bit systems. Tests cover
different outside weights, changed paths, collisions, partial
allocation, repeated blocks, cancellation, retry, restricted streams
and a late memory plan. Mac Release passed 121/121 CTests and
Shirokane 92/92. The Mac AddressSanitizer and UndefinedBehaviorSanitizer
run passed `spr_dtl_neighborhood`. All [560 fresh five-method fits](../five_method_comparison.md)
matched the scientific controls.

## Score streams

Use the [saved-slot protocol](dtl-slot-routing-20261230.md#reconciliation-alone).
Mac A reuses B from that comparison. Each input and arm was run
once on the shared M2 Max with eight workers. All 798,978,972
ordered scores agreed with their corresponding controls by hash.
CPU time fell 4.31% and retired instructions fell 6.25%. Wall time
fell 32.59%, with substantial concurrent load differences.

| Tree | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 1153.41 / 858.87 | 2805.18 / 2711.19 | 771.83 / 785.58 | 16009.21 / 15534.63 |
| Skew | 734.71 / 413.98 | 1133.36 / 1057.60 | 705.05 / 733.95 | 6643.95 / 5702.54 |

Shirokane A uses tree `58ff7802` and B `c47f2742`. Both replay jobs
ran on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
Job 137598464 used the late interval of 16,777,216 moves per input
from offset 301,989,888. Job 137598788 covered the complete streams.
All 12 runs finished, with both digests matching the Linux controls
for each interval and input. Other busy time includes the digest
process and concurrent work on the same cores.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 36.34 / 37.94 | 144.88 / 142.55 | 522.41 / 523.91 | 16.30 / 36.92 |
| Skew | BA | 27.22 / 23.67 | 89.60 / 79.34 | 425.04 / 425.04 | 48.55 / 26.21 |
| Mosaic | BA | 43.26 / 41.65 | 149.81 / 146.66 | 520.91 / 523.91 | 79.16 / 65.66 |
| Skew | AB | 24.61 / 24.53 | 88.17 / 79.95 | 425.04 / 426.54 | 29.49 / 37.71 |

The late interval took 2.77% less elapsed time and 5.07% less CPU.
The complete streams below took 0.79% less elapsed time and 3.89%
less CPU. CPU fell in all six pairs. In the full comparison, Mosaic
was 2.73 s slower and Skew 10.55 s faster.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 625.79 / 628.52 | 2140.24 / 2109.34 | 759.92 / 762.91 | 323.63 / 378.38 |
| Skew | BA | 364.05 / 353.50 | 1191.32 / 1092.67 | 686.55 / 688.05 | 235.58 / 278.46 |

## Effect on 10k searches

Use the [same fixed-root searches](dtl-slot-routing-20261230.md#search-with-sequence-scoring)
with builds 137597894 and 137598463. Task 137598522.2 ran on EPYC
9654 and the others on Xeon 6966P-C. All used eight pinned cores,
GNU time and local XFS. All 16 runs returned partial fits (exit 6).
There were no missing, failed or timed-out runs. DNA completed
one unrestricted round within 420,000,000 evaluations and 19,000 s.
Protein stopped at 84,021,000 evaluations within 6,500 s.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137598520.1 | Mosaic GTR+R4 | BA | 1097.73 / 1063.47 | 3124.94 / 3093.92 | 11.592 / 11.589 | 947.67 / 914.94 | -4897168.248389 | 142 |
| 137598520.2 | Mosaic GTR+R4 | AB | 1058.26 / 1083.53 | 3092.34 / 3082.15 | 11.587 / 11.588 | 903.12 / 936.50 | -4897168.248389 | 142 |
| 137598520.3 | Skew GTR+R4 | AB | 741.90 / 741.42 | 2105.39 / 2030.04 | 11.509 / 11.508 | 600.14 / 608.60 | -4839774.681974 | 324 |
| 137598520.4 | Skew GTR+R4 | BA | 692.14 / 696.46 | 2057.31 / 1960.70 | 11.509 / 11.511 | 549.18 / 556.15 | -4839774.681974 | 324 |
| 137598522.1 | Mosaic LG+R4 | AB | 986.66 / 1001.98 | 3815.37 / 3804.10 | 7.544 / 7.540 | 855.36 / 864.01 | -4247381.512406 | 186 |
| 137598522.2 | Mosaic LG+R4 | BA | 1479.57 / 1386.85 | 4561.08 / 4454.81 | 7.549 / 7.550 | 1286.36 / 1199.92 | -4247381.512406 | 186 |
| 137598522.3 | Skew LG+R4 | BA | 873.22 / 925.37 | 3264.08 / 3300.18 | 7.439 / 7.436 | 727.17 / 787.51 | -4184075.509149 | 446 |
| 137598522.4 | Skew LG+R4 | AB | 880.69 / 856.61 | 3314.97 / 3270.78 | 7.431 / 7.439 | 736.82 / 720.58 | -4184075.509149 | 446 |

All eight pairs agreed on both likelihood components, joint score,
model, reconciliation state, tree with lengths, trace and search record.
RF is absolute unrooted RF to simulated truth. Pairwise RF was zero.
Mosaic reused 13,296,734 sources on DNA and 4,802,013 on protein.
Skew reused 30,801,087 and 13,044,021 respectively. The counts of
reused dots were unchanged.

Total elapsed time fell 0.14% for DNA and 1.17% for protein. Each
had two faster and two slower pairs. CPU fell in 7/8 pairs, by 2.05%
and 0.84% respectively. The clearest gain is the reduced CPU cost of
scoring repeated targets. Neither search measures time to convergence.
