# Forty-minute tests of SPR restart and X1 handoff

These paired Shirokane runs used the signed 10,000-tip, 1,000-species
simulations, aioi 0.1.50-dev at source `c2f22ade` as the baseline,
eight bound AMD EPYC 9654 cores and GCC 13.2 Release. DNA has 768
columns and protein has 256. Each arm used a 2,400-second search
ceiling, with process wall measured through verification and output.
All reported endpoints reached that ceiling. RF uses the generating
gene tree with all 10,000 tip labels. Native joint log-likelihoods are
compared within each reconciliation model and input.

## Restart after an improving unrestricted placement

Job 134786868 tested the usual radius-four adaptive search against
checking the best SPR candidate every 65,536 unrestricted placements.
The experiment re-evaluated the current best candidate and fitted the
changed branches when its preliminary gain exceeded 1.0. A restart
required a verified gain above 1.0. Restarting would return to the
local passes without completing or certifying the unrestricted
neighborhood.

| Task | Panel | Native joint log-likelihood base → trial | RF base → trial | Wall s base → trial | Peak RSS MiB base → trial |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | B GTR+R4 DTL | −2,814,511.408 → −2,814,511.408 | 16 → 16 | 2,404.68 → 2,406.80 | 2,026.93 → 2,036.07 |
| 2 | A LG+R4 DTLX | −1,308,056.885 → −1,308,056.885 | 50 → 50 | 2,407.23 → 2,407.23 | 2,550.66 → 2,551.34 |
| 3 | C GTR+R4 DTL | −2,907,753.395 → −2,907,751.022 | 14 → 20 | 2,406.20 → 2,406.60 | 2,082.38 → 2,048.73 |
| 4 | C LG+R4 DTLX | −1,269,463.953 → −1,269,463.953 | 44 → 44 | 2,408.20 → 2,408.30 | 2,579.09 → 2,556.13 |

No trial recorded a restart. In task 3, the common trace prefix lasted
until the baseline reached its wall ceiling at evaluation 16,760,453.
The trial continued to evaluation 19,146,863. It gained 2.373 log units
and increased RF by 6. That difference arose under unequal consumed
work without a restart. This prototype showed no evidence for default
admission.

## Handoff after an eta probe

Job 134788113 tried eta 0.02 and 0.08 when the eta-zero boundary search
entered unrestricted SPR. The first check was after 262,144 unrestricted
placements. A gain above 1.0 at the same tree and rates could trigger
a bounded eta profile and the main X1 search.

| Task | Panel | Native joint log-likelihood base → trial | RF base → trial | Wall s base → trial | Peak RSS MiB base → trial |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | B GTR+R4 DTLX | −2,814,527.127 → −2,814,527.127 | 16 → 16 | 2,405.49 → 2,405.43 | 2,032.61 → 2,032.80 |
| 2 | C LG+R4 DTLX | −1,269,463.953 → −1,269,463.953 | 44 → 44 | 2,407.21 → 2,408.64 | 2,554.80 → 2,554.51 |

Both trial searches ended in the eta-zero stage. The last C trial
progress tick recorded 252,819 unrestricted candidates. The exact
point of the final completed candidate can lie beyond that tick.
A separate re-evaluation on the two trial endpoints fixed the tree and
all fitted rates and tried eta 0, 0.0025, 0.005, 0.01, 0.02, 0.04 and
0.08. Eta zero reproduced the archived reconciliation likelihood.
The largest joint gain on that grid was 0.267 at eta 0.02 for B and
0.100 at eta 0.01 for C, below the trial's handoff threshold.
This experiment remains out of the default search.


The two-hour, six-hour and normal-stop follow-ups were reserved for
promising search changes. Neither prototype met that condition in
these trials. For the exact scoring improvements, see the
[matched fixed-work runs](sparse-reconciliation-and-lu-20261208.md).
