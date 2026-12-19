# Paired LG projections in medium FreeRate model fits

## Change and guard

The [two-row Arm kernel](arm-protein-fit-20261220.md) applies to
eligible compact LG+R4 fits from 500 tips. A rooted binary tree of
this size has 999 nodes. The original fitted class layout, log-domain
exceptions, floating-point guard, order of state accumulation and
scalar tail are unchanged. The measurements use eight bound
Neoverse-N1 cores, GCC 13.2 Release, aioi 0.1.57-dev and the
[Triphyophyllum cohort](../../benchmarks/streamed_spr/zero_length_20261219.json)
on Shirokane on December 20, 2026 JST. Only the protein jobs enter
this study. Every pair used a common host and queue allocation.
A is the control and B is the candidate. Other cores estimates
competing load on the allocation. Peak memory is process RSS.

## Pilot

The prototype lowered the 4,096-tip eligibility test to 250.
Only the three families with 500 or more tips used the compact
protein fit. The seven smaller families use the flat-scale backend
in this study. They are controls for timing noise. The adopted
threshold follows the start of the subtree-scale backend. No inference
timings were reused. The builds differ in the projection threshold
and regression coverage.

Each arm had a 2,000,000-evaluation limit, a 2,700 s wall ceiling
and 100,000 rounds. These are partial searches. The 502- and
524-tip cases used nine sequence fits each. Fit time fell from
118.03 to 52.54 s and from 261.77 to 120.97 s respectively. Whole
time fell by 8.1% and 11.7% with slightly higher competing activity
on the candidate in both cases. These gains concern this phase and
evaluation limit. They do not estimate time to convergence.

| Job | OG | Tips | Fits | Sequence fit s | Fit speed ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| 136554261.2 | OG0000042 | 502 | 9 | 118.03 → 52.54 | 2.246× |
| 136554262.4 | OG0000038 | 524 | 9 | 261.77 → 120.97 | 2.164× |
| 136554263.6 | OG0000035 | 600 | 6 | 24.08 → 20.73 | 1.162× |
| 136554265.8 | OG0000067 | 401 | 9 | 104.33 → 103.07 | 1.012× |
| 136554267.10 | OG0000057 | 431 | 9 | 107.68 → 110.84 | 0.971× |
| 136554268.12 | OG0000068 | 400 | 9 | 205.49 → 204.58 | 1.004× |
| 136554269.14 | OG0000065 | 407 | 8 | 98.42 → 102.60 | 0.959× |
| 136554270.16 | OG0000056 | 434 | 12 | 208.55 → 204.33 | 1.021× |
| 136554271.18 | OG0000043 | 493 | 10 | 149.89 → 156.91 | 0.955× |
| 136554272.20 | OG0000050 | 457 | 11 | 411.32 → 420.46 | 0.978× |

Build 136554260, 10/10 pairs verified. Binaries `e197d79e6cf81949` → `10b126409bf2c3ba`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136554261.2 | OG0000042 | 502 | AA | AB | 789.33 → 725.44 | 1934.60 → 1739.83 | 1318.56 → 1320.06 | 1.51 → 1.63 | 1.088× |
| 136554262.4 | OG0000038 | 524 | AA | BA | 1259.35 → 1112.58 | 3376.68 → 2939.30 | 1975.50 → 1977.50 | 1.19 → 1.28 | 1.132× |
| 136554263.6 | OG0000035 | 600 | AA | AB | 1534.69 → 1541.76 | 3160.31 → 3156.80 | 836.94 → 836.88 | 1.66 → 2.02 | 0.995× |
| 136554265.8 | OG0000067 | 401 | AA | BA | 589.39 → 588.15 | 2154.63 → 2153.38 | 1958.50 → 1958.06 | 0.49 → 0.51 | 1.002× |
| 136554267.10 | OG0000057 | 431 | AA | AB | 603.34 → 611.05 | 1871.25 → 1873.96 | 2025.44 → 2021.88 | 0.66 → 0.59 | 0.987× |
| 136554268.12 | OG0000068 | 400 | AA | BA | 940.69 → 936.12 | 1836.21 → 1834.28 | 1624.25 → 1623.81 | 3.12 → 3.08 | 1.005× |
| 136554269.14 | OG0000065 | 407 | AA | AB | 587.63 → 602.99 | 1983.43 → 1955.94 | 1720.31 → 1927.44 | 1.45 → 2.13 | 0.975× |
| 136554270.16 | OG0000056 | 434 | AA | BA | 1140.45 → 1142.38 | 3268.02 → 3277.63 | 3100.56 → 3742.88 | 1.16 → 1.13 | 0.998× |
| 136554271.18 | OG0000043 | 493 | AA | AB | 1174.26 → 1170.10 | 2857.81 → 2763.97 | 2551.19 → 2552.31 | 0.72 → 0.76 | 1.004× |
| 136554272.20 | OG0000050 | 457 | AA | BA | 2445.65 → 2471.03 | 4042.62 → 4052.66 | 3735.56 → 4152.50 | 3.61 → 3.67 | 0.990× |

| OG | Data | Evaluations | Sequence log L | Reconciliation log L | Objective | RF to start | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| OG0000042 | AA | 2,000,000 | -78,069.422490 | -2,279.419370 | -80,348.841860 | 500 | Budget |
| OG0000038 | AA | 2,000,000 | -119,042.538469 | -2,976.198336 | -122,018.736805 | 622 | Budget |
| OG0000035 | AA | 2,000,000 | -11,201.973285 | -3,651.659973 | -14,853.633258 | 542 | Budget |
| OG0000067 | AA | 2,000,000 | -190,423.680441 | -2,282.904011 | -192,706.584451 | 274 | Budget |
| OG0000057 | AA | 2,000,000 | -48,375.062043 | -1,482.157815 | -49,857.219858 | 182 | Budget |
| OG0000068 | AA | 2,000,000 | -42,556.493810 | -1,509.232595 | -44,065.726404 | 300 | Budget |
| OG0000065 | AA | 2,000,000 | -57,810.803864 | -2,278.658357 | -60,089.462221 | 420 | Budget |
| OG0000056 | AA | 2,000,000 | -126,992.767330 | -1,940.847540 | -128,933.614870 | 386 | Budget |
| OG0000043 | AA | 2,000,000 | -60,239.101817 | -2,902.926672 | -63,142.028489 | 602 | Budget |
| OG0000050 | AA | 2,000,000 | -197,168.545796 | -2,028.394998 | -199,196.940794 | 384 | Budget |


## Integrated check

The integrated control is `e16992a7`. The 502- and 600-tip pairs
have a 4,900 s ceiling per arm with up to 10¹² evaluations and
100,000 rounds. The 524-tip family exceeded 10,800 s on the
[earlier panel](midsize-spr-bounds-20261220.md), so its independent
repeat uses the pilot limits again.

Build 136558242, 0/3 pairs verified. The candidate passed 79 GNU native tests.

Awaiting a verified pair

- 136558243.2 (og). B running.
- 136558245.4 (og). A partial (1,286.12 s, 1,975 MiB), B running.
- 136558246.6 (og). B running.


## Checks

For the verified pairs above, both likelihood terms, model, tree with
lengths, ordered trace and evaluation count agreed. Pairwise unrooted
RF was zero. RF to start measures distance to the supplied tree.
The true trees are unknown. A separate CPU BEAGLE evaluation checked
each distinct endpoint to within 10⁻⁸. Sharing a replay score required
matching verifier, input, output and evaluation arguments.

The pilot passed all 79 native Linux tests. Release with Python
references passed 113 tests on Apple silicon, including the
added 499- and 500-tip cases. The [five-method
comparison](../five_method_comparison.md) covers a separate suite.
