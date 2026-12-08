# SHIROKANE six-model comparison

![Wall time, completion, maximum sampled RAM, total reconstructed events and normalized RF by method](report/shirokane-six-model-benchmark-events-ram.png)

[Vector PDF](report/shirokane-six-model-benchmark-events-ram.pdf) · [Per-run event counts and RAM](report/all-runs-events.tsv) · [Machine-readable summary](report/summary.json)

The production array 134532821 began at 12:45:35 JST on December 6, 2026. Its last task ended at 14:28:22 JST. The supplementary scoring array 134533742 ended at 14:28:42 JST, 1 hour and 43 minutes after the first production task started. All 48 scheduler tasks completed normally. All 72 inference commands wrote verified endpoints, including 53 normal stops and 19 wall-budget-limited trees. All 72 endpoints have both fixed-topology sequence profiles and the common all-root DTL score. [Scheduler accounting](accounting/coverage.json) · [Input and execution plan](suite.json) · [Per-run table](report/all-runs.tsv)

The registered run uses 24 allocations on AMD EPYC 9654 nodes in `mjobs.q`, each with eight bound physical cores. The DL and DTL triplets for each input run in separate allocations, with the method order varied across inputs. Each inference has a 40-minute whole-command ceiling. Aioi starts finalization after a 37.5-minute search budget. Actual search times and search work vary by method. [CPU placement](placement.json)

The run used GeneRax 2.1.3 and aioi 0.1.47-dev at source revision `aff12cd58870291140a35bea2df79a0f32aae382`. The two programs shared each input alignment, species tree, mapping, and starting gene tree. Inference used LG+R4 for protein and GTR+R4 for DNA (GTR+FO+R4 in GeneRax). GeneRax used undated DL or DTL and SPR radius 5. Aioi used undated DL, DLX, DTL, or DTLX, ML rates, radius-four-adaptive SPR staging, all-root search, and automatic X rates for DLX and DTLX.

Timing medians use normal stops. The figure marks mean normalized unrooted RF over the verified synthetic endpoints in each regime, including budget-limited trees. The table gives medians across the eight synthetic inputs. Max RAM is the largest sampled process-tree RSS across all 12 runs of a method. Independent fixed-topology sequence refits start from the emitted and equal-length branches. The common joint score sums the better sequence refit and a fixed-rate, all-root DTL score.

| Method | Normal | Verified partial | Timeout without tree | Failed | Missing | Median wall, s | Median CPU, s | Median sampled peak RSS, MiB | Median synthetic nRF | nRF n / planned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 10 | 2 | 0 | 0 | 0 | 215.62 | 1707.50 | 983.94 | 0.1335 | 8/8 |
| GeneRax DTL | 10 | 2 | 0 | 0 | 0 | 159.67 | 1261.90 | 1131.21 | 0.0658 | 8/8 |
| aioi DL | 12 | 0 | 0 | 0 | 0 | 593.77 | 1023.15 | 454.66 | 0.1013 | 8/8 |
| aioi DLX | 7 | 5 | 0 | 0 | 0 | 1454.89 | 1737.39 | 343.79 | 0.1029 | 8/8 |
| aioi DTL | 10 | 2 | 0 | 0 | 0 | 1110.13 | 1114.25 | 449.07 | 0.0640 | 8/8 |
| aioi DTLX | 4 | 8 | 0 | 0 | 0 | 1575.46 | 2630.33 | 692.63 | 0.0640 | 8/8 |

## Paired wall time

Ratios divide aioi wall time by GeneRax wall time from the same allocation. Both commands must end normally.

| Pair | Normal pairs / 12 | Median wall ratio |
| --- | ---: | ---: |
| aioi DL / GeneRax DL | 10/12 | 3.986 |
| aioi DLX / GeneRax DL | 6/12 | 10.143 |
| aioi DTL / GeneRax DTL | 8/12 | 8.065 |
| aioi DTLX / GeneRax DTL | 3/12 | 4.025 |

## Accuracy on the simulated trees

Each delta is aioi normalized RF minus the GeneRax normalized RF for the same input. Verified budget-limited endpoints are eligible. Negative values indicate a closer match to the generating tree.

| Pair | Simulation regime | Verified pairs / planned | Median normalized RF delta | Lower / tied / higher RF |
| --- | --- | ---: | ---: | ---: |
| aioi DL / GeneRax DL | dtl | 4/4 | -0.0120 | 4 / 0 / 0 |
| aioi DL / GeneRax DL | dtl-ils | 4/4 | -0.0145 | 4 / 0 / 0 |
| aioi DLX / GeneRax DL | dtl | 4/4 | -0.0162 | 4 / 0 / 0 |
| aioi DLX / GeneRax DL | dtl-ils | 4/4 | -0.0161 | 4 / 0 / 0 |
| aioi DTL / GeneRax DTL | dtl | 4/4 | 0.0000 | 2 / 0 / 2 |
| aioi DTL / GeneRax DTL | dtl-ils | 4/4 | -0.0088 | 4 / 0 / 0 |
| aioi DTLX / GeneRax DTL | dtl | 4/4 | 0.0009 | 2 / 0 / 2 |
| aioi DTLX / GeneRax DTL | dtl-ils | 4/4 | -0.0068 | 4 / 0 / 0 |

Among the eight simulated inputs, Aioi DTLX tied Aioi DTL on six and had a higher RF on two. In the four inputs simulated with ILS, both models had lower RF than the matched GeneRax DTL output on all four inputs.

## Empirical output trees

Differences compare the two output trees under the common independently fitted sequence and fixed-rate DTL score. Positive values favor the aioi output tree under this scoring protocol.

| Input | Pair | Common joint log-likelihood difference | Both normal |
| --- | --- | ---: | --- |
| og0000041-aa | aioi DLX / GeneRax DL | 1403.7740 | — |
| og0000041-aa | aioi DL / GeneRax DL | 1386.5398 | — |
| og0000041-aa | aioi DTLX / GeneRax DTL | 1362.9184 | — |
| og0000041-aa | aioi DTL / GeneRax DTL | 1347.3926 | — |
| og0000042-aa | aioi DLX / GeneRax DL | 88.6577 | yes |
| og0000042-aa | aioi DL / GeneRax DL | 64.4147 | yes |
| og0000042-aa | aioi DTLX / GeneRax DTL | 27.6810 | yes |
| og0000042-aa | aioi DTL / GeneRax DTL | 27.6790 | yes |
| og0000042-dna | aioi DLX / GeneRax DL | 43.7879 | yes |
| og0000042-dna | aioi DL / GeneRax DL | 54.0645 | yes |
| og0000042-dna | aioi DTLX / GeneRax DTL | 4.2088 | yes |
| og0000042-dna | aioi DTL / GeneRax DTL | 3.6678 | yes |
| og0000040-aa | aioi DL / GeneRax DL | 247.2047 | — |
| og0000040-aa | aioi DLX / GeneRax DL | 247.5187 | — |
| og0000040-aa | aioi DTL / GeneRax DTL | 230.6944 | — |
| og0000040-aa | aioi DTLX / GeneRax DTL | 234.7877 | — |

## Verification

The verifier checks archive and member hashes, receipt identity, label multiplicity, RF to the starting and generating trees, and common-score arithmetic for each available final archive.

The [supplementary IQ-TREE run](equal-addendum.json) corrected tip identifiers for the equal-length refits while preserving the original output topologies and inference timings.

The synthetic families share their generating topology across DNA and AA. The plan uses single executions for each input and method. The locus-tree coalescent is an ILS model for this simulation. The empirical families have no reference gene topology.

## Reconstructed events

The event column totals duplication, transfer, observed loss markers, and X1 blocks over the 12 saved trees per method. Histories were recovered after timing, at the saved tree and fitted reconciliation parameters. For aioi, observed losses are unary events in the representative history. For GeneRax, transfers count `T + TL` and observed losses count `SL + TL + L` in fixed-root evaluation at the logged rates. Two aioi histories on OG0000041 AA required a separate fixed-state numerical replay certificate after the original decoder failed its replay check. The event table preserves both decoder statuses. [Replay verification records](report/recovered-events.json)

## Reproduce the figure

Run `python3 benchmarks/shirokane_six_20261206/plot.py` from the repository root with Python 3.10+ and Matplotlib. The renderer was verified with Matplotlib 3.11.2. The published suite records the input checksums, seeded simulation settings, and allocation order. The original alignments and scheduler output archives are retained with the run data.
