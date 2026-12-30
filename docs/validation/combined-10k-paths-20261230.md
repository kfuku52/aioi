# Combined 10k search measurements after the DTL path changes

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

The earlier [published-build comparison](published-10k-20261230.md)
ended at `37cce969`. Here A has that source and B has the source of
`e8abc275`. The archived trees were `09eeb794` and `7d0cc174`.
Shirokane builds 137600096 and 137602032 used GCC 13.2 Release.
The additional optimizations include [complete LG source storage](lg-full-source-20261230.md),
a memory headroom check, DTL and sequence changes. Later DNA
identity-pair and four-site AVX scaling changes are outside this
comparison. Percentages use independent paired totals for these
two builds.

## Positive transfer with fixed root and η = 0

The [Mosaic and Skew protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
uses 10,000 tips with 1,536 DNA or 768 amino acid sites per alignment.
Each task ran both arms sequentially on eight pinned cores. We repeated
each input in reverse order. These DTLX ML runs used seed 0, no support
or traceback, no sequence seed and unrestricted SPR without staging or
batching. The GTR+R4 first round used 401,389,899 evaluations on Mosaic
and 401,384,648 on Skew, with a ceiling of 420,000,000 evaluations and
19,000 s per arm. LG+R4 stopped at 84,021,000 evaluations per arm with
a 7,500 s external limit. All 16 runs reached their intended caps,
with zero ordinary stops, failures, missing fits or timeouts.

The input, runtime, loaded CPU libraries and output inventories were
checked. Scores, substitution parameters, reconciliation state, model,
tree and search trace agreed in all eight pairs. Mutual RF was zero.
Cells give A / B where times or peak RSS differ. RF to truth counts
unrooted split differences.

| Task | Data | Order | Wall s | CPU s | Peak GiB | SPR midpoint s | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137602360.1 | Mosaic GTR+R4 | BA | 537.28 / 517.75 | 1409.32 / 1304.97 | 11.889 / 11.888 | 161.75 / 171.88 | -4897168.248389 | 142 |
| 137602360.2 | Mosaic GTR+R4 | AB | 520.55 / 489.69 | 1494.52 / 1378.10 | 11.888 / 11.888 | 161.56 / 164.40 | -4897168.248389 | 142 |
| 137602360.3 | Skew GTR+R4 | AB | 423.29 / 408.21 | 1249.62 / 1175.39 | 11.804 / 11.803 | 123.04 / 128.53 | -4839774.681974 | 324 |
| 137602360.4 | Skew GTR+R4 | BA | 482.63 / 450.91 | 1303.23 / 1188.12 | 11.804 / 11.806 | 151.92 / 149.12 | -4839774.681974 | 324 |
| 137602359.1 | Mosaic LG+R4 | AB | 440.55 / 355.85 | 1595.23 / 1219.00 | 13.767 / 26.501 | 264.06 / 176.89 | -4247381.512406 | 186 |
| 137602359.2 | Mosaic LG+R4 | BA | 504.45 / 367.83 | 1590.17 / 1234.07 | 13.772 / 26.505 | 302.52 / 183.29 | -4247381.512406 | 186 |
| 137602359.3 | Skew LG+R4 | BA | 423.09 / 322.86 | 1513.92 / 1165.12 | 13.657 / 26.404 | 238.19 / 138.82 | -4184075.509149 | 446 |
| 137602359.4 | Skew LG+R4 | AB | 487.83 / 358.55 | 1479.97 / 1185.68 | 13.658 / 26.403 | 274.94 / 171.24 | -4184075.509149 | 446 |

| Model | Total wall s | Δ wall | Total CPU s | Δ CPU | Peak GiB | Δ SPR midpoint | Δ exclusive search |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1963.75 / 1866.56 | −4.95% | 5456.69 / 5046.58 | −7.52% | 11.889 / 11.888 | +2.62% | −21.37% |
| LG+R4 | 1855.92 / 1405.09 | −24.29% | 6179.29 / 4803.87 | −22.26% | 13.772 / 26.505 | −37.92% | −17.70% |

Every pair saved wall and CPU time. Protein peak memory grew by
12.73 GiB with complete source rows. The DNA midpoint timer grew
from 598.26 to 613.94 s, while exclusive search time fell from
579.89 to 455.94 s. Its remaining cost motivates work on four-state
SPR kernels. Exclusive timers can include simultaneous workers.
These measurements give no time to convergence with full root
search or a fitted X rate. See [the separate X1 fits](normal-x1-replay-20261230.md)
for ordinary stops under a different history and protocol.
