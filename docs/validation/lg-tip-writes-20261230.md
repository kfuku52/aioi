# Writing observed LG tips directly into the caller's row

30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20

## Removing copies without losing vectorization

The [stored projection path](lg-source-bank-20261230.md) still
prepares observed protein tip rows for NNI and SPR. A row holds four
sets of 20 doubles and a scale. In a shared Mac profile, 2,010 of
4,332 samples through source preparation included a memory move.
Generated code copied 648 bytes from the stack after projection.
The helper now writes into the destination, initializes its exponent
and keeps the addition to zero for the sign of zero. Ambiguous
observations and unselected midpoints retain their original treatment.

Simply passing a reference let Apple Clang 21 turn 40 two-lane
additions into 80 scalar additions. Restricted references and
pointers also produced scalar code. We used two-wide NEON loads,
addition and stores on the existing ARM path. The GNU x86 path
keeps its ordinary loop.

A standalone Apple M2 Max test projected 2,097,152 observed tips
per arm after warmup. Each size used ten balanced orders of five
variants. All output values, including signed zeros, agreed bitwise
and all exponents agreed. Median process CPU times in seconds follow.

| Output rows | Return by value | Reference | Restricted reference | Restricted pointer | Direct NEON |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 256 | 0.04684 | 0.04632 | 0.04874 | 0.05034 | 0.02871 |
| 65,536 | 0.05065 | 0.05446 | 0.05506 | 0.05404 | 0.03994 |

The initial scalar Mac candidate also ran in the [16,021,000-evaluation
protocol](lg-source-bank-20261230.md#mac). Across four pairs total wall
time fell 0.43%, CPU rose 4.46% and midpoint time rose 10.26%.
We dropped that scalar ARM path. All eight capped fits agreed in
their scientific outputs.

## Shirokane

Using the [paired Linux protocol](lg-source-bank-20261230.md#shirokane)
we compared A `5c2a182f` (build 137597584) and B `a441cc84` (137598954).
The final version `12c0c36b` (137599448) has the ARM fix. Both B builds
had byte-identical Linux executables and runtime libraries. The
executable SHA-256 was `8803ccb5a5d3e6d485abd9d0249d0b0791d024d9f886e5aa910cad5dc1c03c8e`.
The GCC 13.2 Release runs used eight pinned Xeon 6966P-C cores.
The two simulated 10,000-tip families have 1,000 species and 768
amino acid sites. We used positive transfer, fixed root, DTLX η = 0
and LG+R4 ML with a maximum of one round, 84,021,000 evaluations
and 6,500 s per run. Round is the measured portion of the first round.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137598962.1 | Mosaic LG+R4 | AB | 642.00 / 633.07 | 2455.52 / 2411.02 | 13.347 / 13.347 | 509.63 / 497.80 | -4247381.512406 | 186 |
| 137598962.2 | Mosaic LG+R4 | BA | 613.86 / 614.35 | 2304.05 / 2242.67 | 13.349 / 13.348 | 484.82 / 480.59 | -4247381.512406 | 186 |
| 137598962.3 | Skew LG+R4 | BA | 642.49 / 616.52 | 2233.75 / 2134.89 | 13.231 / 13.234 | 499.79 / 480.61 | -4184075.509149 | 446 |
| 137598962.4 | Skew LG+R4 | AB | 627.19 / 611.39 | 2126.75 / 2050.28 | 13.231 / 13.232 | 490.05 / 468.71 | -4184075.509149 | 446 |

All eight fits reached the evaluation limit (partial). None failed,
timed out or went missing. Within each pair the tree with lengths,
RF, component scores, model, evaluation count and trace matched.
Total elapsed time fell 1.99% (three faster pairs) and CPU fell
3.08% (all four). Midpoint time fell 4.60% across four faster pairs.
The slower elapsed pair differed by 0.49 s.

The final Mac Release passed 121/121 CTests. The first isolated
export omitted the archived specification directory, causing
`document_contract_reference` to fail. Restoring that directory
from the unchanged source snapshot and rerunning the full suite
resolved this packaging error. Both Linux B builds passed 92/92.
The [fresh five-method controls](../five_method_comparison.md)
passed 560/560 on the isolated Mac candidate with the matched
plugin. These small JC cases do not use protein projections.

## Follow-up on the ARM tip writer

The paired Mac test finished on 30 December JST. A used the installed
decoded-tree [gap frontier](dtl-gap-frontier-20261230.md) build
`95965a05` and B used the final direct writer `04825c70` (executable
SHA-256 prefixes from the five-method checks). Both ran with the same
CPU plugin. Use the [Mac protocol](lg-source-bank-20261230.md#mac)
with 16,021,000 evaluations, eight workers and 10,000 tips per run.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Instructions A / B (billions) | Midpoint A / B (s) | Joint log L |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 537.16 / 462.25 | 894.34 / 880.43 | 13.195 / 12.640 | 6681.36 / 6641.51 | 132.71 / 108.97 | -4247386.035551 |
| Skew | BA | 253.28 / 402.17 | 717.92 / 778.42 | 13.096 / 12.967 | 6177.90 / 6137.74 | 59.43 / 72.95 | -4184095.242109 |
| Mosaic | BA | 488.91 / 307.29 | 864.95 / 797.69 | 10.437 / 13.245 | 6683.60 / 6635.38 | 128.54 / 81.78 | -4247386.035551 |
| Skew | AB | 511.27 / 417.12 | 810.71 / 753.22 | 8.089 / 11.819 | 6187.10 / 6143.26 | 114.40 / 130.25 | -4184095.242109 |

All eight runs stopped at the evaluation cap with no missing, failed
or timed-out fits. Within each input the scores, tree with lengths,
search record, trace, fitted parameters and reconciliation digest
matched in both orders. Retired instructions fell in every pair,
by 0.67% overall. Elapsed time fell 11.27% in aggregate and process CPU
fell 2.38%. Each improved in three of four pairs. Concurrent jobs
and sanitizer builds overlapped this comparison. Skew BA in particular
went from 253.28 to 402.17 s. Peak process RSS across runs rose from
13.195 to 13.245 GiB. The timing variation is larger than the change
in instruction count. No convergence timing is claimed.
