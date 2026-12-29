# Supplying SPR endpoints to the sequence screen

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Cursor ownership

In a large screened DTL scan, the cursor looking ahead only needs
the next pairs of cut and target nodes. The DTL stream reconstructs
the neighborhoods independently and verifies the requested pair.
The readout cursor charges the actual evaluations.

Append up to 256 deferred endpoints within the existing panel. Use the
number of completed floors as the ordinal. This keeps the remaining
allowance, budget check, fitted and exploratory positions, sequence
floor and DTL request tied to the candidate being scored. An interrupted
panel has no effect on the readout cursor. The sequence-only support
path can still require a live view and retains its existing behavior.
The boundary test checks the charge, first partial panel, exact ranking
and a bound on the number of generation calls.

## Matched comparisons

Use the [paired 10k protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
on Mosaic and Skew. Each has 1,000 species and 10,000 gene tips with
1,536 nucleotides or 768 amino acids. The Shirokane builds used GCC
13.2 Release on eight pinned cores and local XFS. A was `ee91b7a6`
(build 137599263), B was `35eef106` (137599319). Both include the
wider DTL refills. Neither includes the later LG source bank.
137599418.2 and .4 used EPYC 9654. The rest used Xeon 6966P-C.

All 16 runs returned partial results (exit 6). GTR+R4 used one whole
round, 401,389,899 evaluations on Mosaic and 401,384,648 on Skew,
below the 420 million and 19,000 s ceilings. LG+R4 reached 84,021,000
evaluations before the 6,500 s ceiling. No failed, timed-out,
missing or converged runs. Fixed root, η fixed to zero, fitted
positive-transfer DTL parameters. All eight pairs agreed on scores,
tree with lengths, trace, evaluations, fitted model and reconciliation
digest. Mutual RF was zero. RF to truth counts unrooted split
differences. Total times include setup and fitting.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599417.1 | Mosaic GTR+R4 | BA | 721.28 / 689.90 | 2131.21 / 2106.68 | 11.895 / 11.880 | 574.39 / 541.59 | -4897168.248389 | 142 |
| 137599417.2 | Mosaic GTR+R4 | AB | 736.88 / 723.30 | 2139.36 / 2113.13 | 11.887 / 11.870 | 587.16 / 566.45 | -4897168.248389 | 142 |
| 137599417.3 | Skew GTR+R4 | AB | 558.91 / 518.77 | 1396.79 / 1367.39 | 11.818 / 11.793 | 407.49 / 376.27 | -4839774.681974 | 324 |
| 137599417.4 | Skew GTR+R4 | BA | 538.12 / 513.16 | 1397.02 / 1375.10 | 11.817 / 11.797 | 395.65 / 370.36 | -4839774.681974 | 324 |
| 137599418.1 | Mosaic LG+R4 | AB | 1090.61 / 896.78 | 4081.74 / 3333.50 | 7.838 / 7.838 | 945.40 / 753.43 | -4247381.512406 | 186 |
| 137599418.2 | Mosaic LG+R4 | BA | 1295.39 / 1280.34 | 4064.61 / 4106.09 | 7.854 / 7.852 | 1084.57 / 1066.64 | -4247381.512406 | 186 |
| 137599418.3 | Skew LG+R4 | BA | 987.42 / 995.93 | 3146.07 / 3267.74 | 7.751 / 7.747 | 828.77 / 832.71 | -4184075.509149 | 446 |
| 137599418.4 | Skew LG+R4 | AB | 1247.38 / 1223.86 | 3756.89 / 3769.93 | 7.755 / 7.751 | 1021.52 / 998.92 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −4.31% | 4/4 | −1.44% | −5.60% | −4.85% | 11.895 / 11.880 |
| LG+R4 | −4.85% | 3/4 | −3.80% | −5.89% | −6.43% | 7.854 / 7.852 |

The inclusive `spr_generation` timer dropped in all eight pairs.
Its sum fell from 78.815 to 35.460 s on DNA and from 18.456 to
8.746 s on protein. Mosaic DNA went from 402,017,286 to 4,073,465
calls and Skew from 402,371,246 to 4,459,606. For protein the
corresponding counts were 84,375,022 to 1,666,230 and 84,471,047
to 1,789,725. These are timer calls, including the cost of starting
and stopping the timer. Candidate counts did not fall.

Shared-node variation dominated part of the protein measurements.
Only one LG pair used less whole-process CPU. Without 137599418.1
the other three combined saved 0.85% elapsed and used 1.61% more CPU.
Exclusive search time fell in all eight pairs. The direct measurements
support reducing cursor overhead. They do not establish a speedup
of this size at normal termination.

Mac Release passed 121/121 CTests. Shirokane Release passed 92/92.
All 560 [fresh five-method fits](../five_method_comparison.md)
matched the decoded-input reference records.
