# aioi 0.1.62-dev verification · 25 December 2026 JST

The installed macOS arm64 build `0e412dae` and GeneRax 2.1.3
reproduced all 560 trees and Robinson–Foulds (RF) distances from `c9875f02`.
All 336 aioi scores and evaluation counts matched. With equal weight for
20 families, aioi DTLX had the lowest mean normalized unrooted RF (0.0866)
and longest mean wall time (0.6072 s). η hit its upper bound in 10/112
DTLX fits.

The [comparison](../five_method_comparison.md) used held-out JC DNA inputs
from inside-reuse (104) and GeneRax ML (8). Each method finished 112/112
within 60 s per fit. None were missing, partial, failed or timed out.
This suite triggered no timed handoffs. Load and OS changes confound
single-run timings.

Use the [Release recipe](main-delivery-062-20261225.md#hashes-and-reproduction)
with the frozen suite, one worker, seed 0, an empty cache and `--no-import`.
The [audit](handoff-final-20261225.json) records hashes, commands and
independent checks of 560 inventories and 1,120 RF distances.

## Large-case checks

All six 10,000-tip FreeRate fits on Mosaic, Skew and X1 DNA and protein
inputs exhausted their budgets but matched fresh BEAGLE scores within
10⁻⁷. All 12 CLI budget tests returned partial results (exit 6). Mosaic
DNA retained η = 0 at the 4.5 s limit (4.530 s search, 11.622 s total)
and verified η = 0.043887 with 200 evaluations. Neither run shows convergence.

## Safety and verification

All 239 CTest runs passed within 1,500 s each, including 31 focused
ASan/UBSan tests. macOS skipped one GNU time subtest. TSan previously
timed out at 1,500.04 s. This run omitted TSan and leak checks. Arm
allocation risk and prior NumPy protein discrepancies above 10⁻⁷ remain.

The SHA-256 checks passed and confirmed that all 742,639 bytes of the
previous comparison are intact.
