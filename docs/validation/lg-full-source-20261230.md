# Retaining complete LG source blocks across SPR refills

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Why keep the tips too?

The smaller bank stores full projections for internal nodes and
some midpoint rows. Even on a hit, preparation must inspect the
live subtree and project missing tips. Retaining both projections
of every node turns a warm block into two direct array lookups.
The index uses the original block number, independent of the
scoring permutation. The owning tree, branch lengths, model and
patterns stay fixed. Each block becomes readable only after every
preparation worker has joined.

Keep the existing guards for repeated LG+R4 positive-transfer
refills, including eight workers, saved roots, target hints and at
least 120,000 selected moves. The new layout requires at least
16,383 tree nodes and 512 patterns. It includes both arrays plus
one readiness byte per block, up to 20 GiB. Require a headroom
estimate of at least 125% of this request. Use the same estimate
as parallel rescue, including Linux address-space headroom.
These are limits on one optional allocation. Total process RSS can
be higher. Insufficient headroom or a failed allocation leaves the
existing 6 GiB internal bank and ordinary fallback available. An
explicit memory plan still disables both banks.

## Screening alternatives

Each Shirokane mjobs prototype used two orders each on Mosaic and
Skew (10,000 tips, 1,000 species, 768 aligned amino acids). Use the
[paired protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with eight pinned workers, LG+R4, DTLX ML, positive transfer, a fixed
root, η zero, unrestricted SPR, no event traceback and an external
ceiling of 6,500 s per fit. All 56 fits were partial at 84,021,000
evaluations. No failed, timed-out, missing or normal fits. The 28
pairs all had identical scores, tree hashes and search traces
with zero mutual RF. Compare each prototype with its own run of
tree 6d030e14. Timing sums both directions on both inputs. RSS
is the maximum, and CPU models and shared load varied across jobs.

| Prototype | Job | Wall s | CPU s | Peak GiB | Midpoint s | Faster pairs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Larger internal half-row pool | 137599541 | 2356.27 → 2279.83 | 7697.25 → 7532.07 | 13.46 → 16.80 | 1095.86 → 1029.51 | 4/4 |
| Retain rows for gaps | 137599855 | 2902.97 → 2823.59 | 8603.33 → 8730.24 | 13.47 → 13.48 | 1329.22 → 1256.57 | 3/4 |
| Skip repeated root restores | 137600492 | 2936.63 → 2790.11 | 8417.24 → 8244.10 | 13.47 → 13.47 | 1354.27 → 1237.32 | 4/4 |
| Published internal rows | 137600503 | 3277.98 → 2977.61 | 9118.46 → 8981.06 | 13.47 → 13.47 | 1432.42 → 1318.47 | 3/4 |
| Add lazy full tip rows | 137600136 | 2341.36 → 2253.73 | 8401.14 → 7901.95 | 13.46 → 18.09 | 1100.13 → 987.47 | 3/4 |
| Add lazy full and half tip rows | 137600135 | 2501.10 → 2166.79 | 8032.14 → 7187.15 | 13.46 → 26.07 | 1187.13 → 868.10 | 4/4 |
| Complete blocks, before memory checks | 137600598 | 2190.58 → 1840.13 | 7815.11 → 6746.40 | 13.46 → 26.19 | 1018.16 → 685.23 | 4/4 |

The complete layout (9983301f) saved 16.00% wall, 13.67% CPU and
32.70% midpoint time. On the Mac, the independent 10,000-tip
515-pattern fixture used 160,000 moves spanning nine cuts per
pass. Over passes 3–20 in both orders it took 19.55 → 13.70 s,
with peak RSS 5.38 → 14.00 GiB. The lazy tip layout took 13.99 s
and the complete internal layout took 16.50 s. Each retained score
matched exhaustive scoring bitwise. Every rejection was strictly
below its floor.

## Guarded implementation

Shirokane compared 09eeb794 and f6fe7fa6 on the same inputs with
the admission check in place. The baseline includes subsequent
DTL changes. Both sides used the same CPU libraries.

All four pairs of 137600909 reached 84,021,000 evaluations. All
eight fits were partial. No failed, timed-out, missing or normal
fits. Three tasks ran on Xeon 6966P-C and one on EPYC 9654.
Wall fell from 2,100.31 to 1,821.47 s (−13.28%) and CPU from
6,700.68 to 5,558.44 s (−17.05%). Time in midpoint scoring fell
from 1,217.92 to 922.06 s (−24.29%). Peak RSS rose from 13.78
to 26.51 GiB. Every pair matched scores, trees and search traces
with zero mutual RF. This measures a search prefix.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137600909.1 | Mosaic LG+R4 | AB | 717.54 / 582.41 | 2042.89 / 1645.29 | 13.776 / 26.510 | 495.62 / 347.50 | -4247381.512406 | 186 |
| 137600909.2 | Mosaic LG+R4 | BA | 502.27 / 440.15 | 1515.63 / 1297.42 | 13.772 / 26.506 | 339.67 / 270.18 | -4247381.512406 | 186 |
| 137600909.3 | Skew LG+R4 | BA | 480.02 / 438.58 | 1682.97 / 1353.84 | 13.660 / 26.401 | 325.23 / 291.94 | -4184075.509149 | 446 |
| 137600909.4 | Skew LG+R4 | AB | 400.48 / 360.33 | 1459.19 / 1261.89 | 13.659 / 26.400 | 257.77 / 219.13 | -4184075.509149 | 446 |

## Checks

The 131-pattern regression exercises the partial final block, an
interruption after one published block, reuse on retry, an intervening
explicit plan, allocation failure and missing headroom. Release
CTest passed 121/121 on Mac and 92/92 on Shirokane (137600838).
The [five-method control](../five_method_comparison.md) completed
560/560 fresh fits on small DNA inputs. Those runs check the
unaffected path. None of the measured prefixes tests convergence.
