# Sparse SPR outside and midpoint rows, December 19–20, 2026

The [registered inputs](../../benchmarks/model_transfer/lossless_spr_20261219.json)
are simulated family B with 10,000 gene copies in 1,000 species.
The DNA alignment has 768 nt (GTR+R4), the protein alignment 256 aa
(LG+R4). Each run used eight Shirokane ARM workers and a GCC 13.2
Release binary. These are DTLX topology searches at fixed branch
lengths, root and model parameters. They isolate scoring across
unrestricted neighborhoods. They do not time a full model fit.

The arrows give control A and candidate B. Order indicates which ran
first on the assigned host. Speed is A wall time divided by B wall
time. Other cores estimate other CPU activity during the run. Peak
memory is the process maximum resident set. Builds and binary SHA-256
prefixes identify the measured steps. Each timing is a fresh execution.
The two initial long comparisons reuse the short-screen builds.
Only compare within pairs because host load and enabled batching vary.

## Short scans

Four of four pairs stopped at 64,020,000 evaluations with a 2,700 s
wall ceiling per arm. The outside rows sometimes cost more to prepare
than the partial scan saved. The integrated path requires enough
evaluations for the entire unrestricted scan. Wall-clock and CPU limits
remain active throughout a scan.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B midpoint s |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136527333.1 | B DNA | Fixed | AB | 13.70 → 12.91 | 30.03 → 28.42 | 4461.62 → 5457.94 | 0.54 → 0.60 | 1.061× | 2.76 |
| 136527334.2 | B DNA | Fixed | AB | 14.89 → 16.72 | 30.54 → 27.60 | 4461.44 → 5457.56 | 1.39 → 2.52 | 0.891× | 5.123 |
| 136527335.3 | B AA | Fixed | BA | 33.18 → 32.39 | 96.23 → 84.06 | 7787.56 → 9369.12 | 0.75 → 1.06 | 1.024× | 11.477 |
| 136527337.4 | B AA | Fixed | BA | 33.13 → 64.83 | 96.93 → 191.36 | 7787.25 → 9369.06 | 1.79 → 1.18 | 0.511× | 23.158 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,063.953909 | -23,357.103361 | -1,304,421.057271 | 2 | 76 |

## Normal termination

All ten pairs stopped with no improving tested move before 100,000
rounds or one trillion evaluations. The first two comparisons allowed
12,600 s per arm and the last three allowed 10,800 s. The first three
used single moves, the last two enabled grouped NNI. All fourteen pairs
including the short scans matched on score, tree with lengths, fitted
state, evaluation count and search trace, with unrooted pair RF zero.
Each distinct endpoint was replayed with the independent BEAGLE
verifier, with absolute sequence discrepancy below 1e-8.

### Outside rows, first trial

Build 136527332, 2/2 pairs verified. Binaries `d6d61d371f540060` → `0d2ab848632ec0e8`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136528850.1 | B DNA | AB | 4 → 4 | 1,598,235,911 → 1,598,235,911 | 104.00 → 89.86 | 342.01 → 260.96 | 4,462.94 → 5,459.06 | 0.16 → 0.16 | 1.157× |
| 136528851.2 | B AA | AB | 51 → 51 | 20,377,504,937 → 20,377,504,937 | 3,386.82 → 2,624.00 | 17,683.83 → 11,652.12 | 7,791.81 → 9,374.44 | 0.05 → 0.03 | 1.291× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

### Add midpoint projections to both alphabets

Build 136527994, 2/2 pairs verified. Binaries `0d2ab848632ec0e8` → `e54db1bb20491c4e`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136530807.1 | B DNA | AB | 4 → 4 | 1,598,235,911 → 1,598,235,911 | 86.16 → 87.72 | 261.95 → 246.28 | 5,459.12 → 7,451.12 | 0.06 → 0.65 | 0.982× |
| 136530808.2 | B AA | AB | 51 → 51 | 20,377,504,937 → 20,377,504,937 | 4,584.97 → 3,652.71 | 11,769.77 → 7,773.38 | 9,373.44 → 12,537.50 | 3.60 → 3.58 | 1.255× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

### Outside rows with a full-scan guard

Build 136539304, 2/2 pairs verified. Binaries `76064adaee277412` → `0ff399ccf12e4acb`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136539305.1 | B DNA | AB | 4 → 4 | 1,598,235,911 → 1,598,235,911 | 105.21 → 92.83 | 336.24 → 251.45 | 4,463.06 → 5,459.31 | 0.17 → 0.08 | 1.133× |
| 136539306.2 | B AA | AB | 51 → 51 | 20,377,504,937 → 20,377,504,937 | 3,166.21 → 2,419.68 | 17,698.75 → 11,686.38 | 7,790.06 → 9,372.31 | 0.00 → 0.00 | 1.309× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

### Add midpoint projections for protein only, grouped NNI

Build 136541564, 2/2 pairs verified. Binaries `73c57a626d85b803` → `7288a9e51933ce52`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136541565.1 | B DNA | AB | 2 → 2 | 799,117,954 → 799,117,954 | 155.04 → 152.99 | 135.96 → 133.61 | 5,459.00 → 5,458.38 | 5.55 → 5.52 | 1.013× |
| 136541567.2 | B AA | AB | 10 → 10 | 3,995,589,146 → 3,995,589,146 | 532.37 → 418.02 | 2,319.30 → 1,527.11 | 9,373.31 → 12,536.38 | 0.08 → 0.21 | 1.274× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

### Try routing through more ancestors, grouped NNI

Build 136541635, 2/2 pairs verified. Binaries `7288a9e51933ce52` → `f6eb1d9d0974f92e`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136541638.1 | B DNA | AB | 2 → 2 | 799,117,954 → 799,117,954 | 61.56 → 54.02 | 124.05 → 127.98 | 5,460.31 → 5,458.62 | 0.50 → 0.73 | 1.140× |
| 136541640.2 | B AA | AB | 10 → 10 | 3,995,589,146 → 3,995,589,146 | 419.65 → 412.86 | 1,511.24 → 1,494.98 | 12,536.62 → 12,536.69 | 0.36 → 0.15 | 1.016× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

## Selection

Outside rows reduced CPU and wall time in both unrestricted single-move
comparisons. The additional midpoint cache cost about 1,992 MiB for
DNA with no wall improvement on its first trial. It saved about a
third of protein CPU time in both the single-move and grouped trials
at about 3,164 MiB extra. Production therefore admits midpoint rows
for protein only, when the projections, outside rows and midpoint rows
all fit the existing 8 GiB allowance. That allowance covers the cache,
not the entire process. The extra ancestor routing in the last trial
was left out because the CPU changes were small and inconsistent.
