# Independent FreeRate verification on 10,000-tip trees

After fitting, aioi builds a fresh BEAGLE evaluator to check the returned sequence likelihood. On large GTR+R4 and LG+R4 fits it now processes compressed site patterns in blocks and sums their contributions in global pattern order. The independent reconciliation calculation and its numerical checks still run on the returned tree. Search proposals, branch optimization and convergence criteria are the same in both executables.

The automatic choice applies to at least 1,000 gene tips, four FreeRate categories and no invariant class. The block is the largest power of two at or below 512 MiB divided by the product of tip count, states, four categories and eight bytes, with a minimum of one pattern. This targets partial-likelihood storage. For 10,000 tips it selects 256 DNA or 64 protein patterns. Alignments that fit in a single block use the ordinary evaluator. An explicit memory limit continues to select its own block through the existing memory planner.

## Whole-inference measurements

The empirical Kew 4471 family has 10,000 tips and a fixed root under sequence-only ML. The asymmetric family has 1,000 species, 10,000 gene tips and DTL with all-edge rooting. These are single-thread, fixed-evaluation comparisons against the branch-sweep implementation from `01429c19`. Each verified partial returned exit 6 with the evaluation-limit stop reason. The cap of 180,000 on empirical DNA consumed 179,999 evaluations in both arms. The JSON records actual counts in every cell. The fixed-work comparisons establish score and output equivalence for these partials. Final default-search equivalence to IQ-TREE or GeneRax remains open.

| Platform and family | Model | Evaluation ceiling | Verified, baseline / new | CPU s, baseline / new | Wall s, baseline / new | Peak RSS GiB, baseline / new |
|---|---|---:|---:|---:|---:|---:|
| Linux Kew | LG+R4 | 160,000 | 1 / 1 | 159.70 / 159.13 | 159.75 / 159.20 | 6.049 / 4.109 |
| Linux Kew | GTR+R4 | 180,000 | 1 / 1 | 42.86 / 42.21 | 42.91 / 42.26 | 3.837 / 3.019 |
| Linux asymmetric DTL | LG+R4 | 481,325 | 1 / 1 | 269.74 / 270.56 | 269.83 / 270.66 | 3.920 / 2.464 |
| Linux asymmetric DTL | GTR+R4 | 554,103 | 1 / 1 | 243.93 / 243.68 | 243.98 / 243.78 | 2.550 / 1.849 |
| Linux Kew | GTR+R4 | 776,185 | 1 / 1 | 188.51 / 185.28 | 188.57 / 185.37 | 3.837 / 3.023 |
| macOS Kew | LG+R4 | 160,000 | 2 / 2 | 76.55 / 76.84 | 158.81 / 153.46 | 7.627 / 4.623 |
| macOS Kew | GTR+R4 | 180,000 | 2 / 2 | 42.83 / 42.40 | 86.69 / 87.17 | 6.862 / 3.658 |
| macOS asymmetric DTL | LG+R4 | 481,325 | 1 / 1 | 137.94 / 138.29 | 333.13 / 308.60 | 2.745 / 3.563 |
| macOS asymmetric DTL | GTR+R4 | 554,103 | 1 / 1 | 111.83 / 111.04 | 234.02 / 204.49 | 3.315 / 2.819 |

Linux used GCC 13.3 on AArch64, two VM vCPUs and a 6,500 MiB cgroup for this table. The two shorter empirical controls ran fresh in the same panel. The two asymmetric controls and the longer empirical DNA control reused the same-day execution of the exact preceding binary, arguments and input inventory. The JSON records UTC completion times for each. macOS used Apple clang on an M2 Max shared with other jobs. Only complete, paired repetitions enter the timing table. Their entries are arithmetic means. Each process includes initialization, search, independent sequence and reconciliation verification, and output. The Linux and macOS wall ceilings were 1,800 and 2,400 seconds respectively.

The fresh empirical protein comparison lowered peak RSS from 6.049 to 4.109 GiB. Sampled search peaks were 4.109 and 4.110 GiB, while sampled finalization peaks were 5.999 and 1.161 GiB. Child-process peak RSS is from `wait4`. Samples at approximately 250 ms explain which phase holds the memory. On the asymmetric family the change reduced GTR+R4 peak RSS from 2.550 to 1.849 GiB and LG+R4 from 3.920 to 2.464 GiB. CPU times were close in both comparisons.

At 5,500 MiB, both empirical protein fits completed with identical scores and trees. Whole-process peak RSS was 5.352 / 4.108 GiB, and CPU time was 161.34 / 157.58 s. This cgroup allowed swap equal to its RAM capacity. A cumulative cgroup snapshot after the reference finished recorded swap usage during the panel. Under 5,000 MiB with swap disabled, the blocked verifier returned the independently checked tree at the 160,000-evaluation ceiling (exit 6, 4.108 GiB peak RSS, 155.39 CPU seconds). In a fresh container with the same settings the preceding binary was killed during finalization (SIGKILL, child status −9). Its cgroup recorded one OOM kill. Neither container used swap.

## Coverage and numerical checks

Snapshot at 2026-11-22T15:49:22.318912+00:00. Scientific comparisons include input hashes, returned Newick bytes, all log-score components, fitted model and Q, rounds, evaluations, branch updates, topology proposals and accepted moves.

| Panel | Memory setting | Planned | Verified at search cap | OOM | Other failure | Timeout | Pending |
|---|---|---:|---:|---:|---:|---:|---:|
| Linux AArch64 | 6,500 MiB | 7 | 7 | 0 | 0 | 0 | 0 |
| Linux Kew LG | 5,500 MiB | 2 | 2 | 0 | 0 | 0 | 0 |
| Linux Kew LG | 5,000 MiB, swap disabled | 2 | 1 | 1 | 0 | 0 | 0 |
| macOS arm64 | 64 GiB shared host | 12 | 12 | 0 | 0 | 0 | 0 |

The macOS Release suite passed 83/83. The two affected macOS memory tests passed after adding fitted GTR/LG FreeRate checks with ambiguity, repeated sites and block tails. Linux AArch64 passed the native large-workspace test and the fitted FreeRate memory test. All 24 independent fitted-state probes completed. They tested unblocked BEAGLE and three block widths, with a second execution of the unblocked and default sizes. The table gives whole-probe CPU and peak RSS for those pairs. The score matched across all four block widths in each family and model.

| Family | Model | Patterns | Block | Peak GiB, full / blocked | CPU s, full / blocked | Independent score |
|---|---|---:|---:|---:|---:|---:|
| Kew | LG+R4 | 472 | 64 | 4.349 / 2.313 | 6.71 / 6.58 | -585,147.163709 |
| Kew | GTR+R4 | 1,414 | 256 | 4.086 / 1.296 | 1.73 / 1.30 | -1,541,293.158067 |
| asymmetric | LG+R4 | 256 | 64 | 2.954 / 1.334 | 3.63 / 3.43 | -1,289,072.941242 |
| asymmetric | GTR+R4 | 768 | 256 | 2.061 / 0.647 | 0.94 / 0.69 | -2,737,638.073926 |

## Registered five-method comparison

The registered JC suite covers 112 inputs from 20 families. Each method had the same 60-second wall ceiling and nominal SPR radius five. Aioi also had caps of 500,000 evaluations and 100 rounds. All 336 aioi runs used the candidate binary. The audit verified the output inventories and exact execution keys of the 224 GeneRax measurements from November 22, 2026 on the same host. All five methods succeeded on 112/112. The counts of missing, failed, partial and timed-out runs were zero. Tree hashes, estimated parameters, accuracy, objectives and evaluation counts matched the preceding executable on all 560 inputs/methods. The table gives family means under each method’s stopping rule.

| Method | Successful | Normalized RF | Quartet error | Root correct | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.838 | 6.99 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.903 | 7.01 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.595 | 8.78 |

Reproduce the common comparison with the new release executable and verify the resulting inventories.

```sh
python3 benchmarks/generax/fair_compare.py --aioi "$AIOI" --generax "$GENERAX" --suite benchmarks/generax/fair_suite.json --cache "$CACHE" --directory "$OUT" --no-import
python3 benchmarks/generax/fair_compare_verify.py --directory "$OUT" --cache "$CACHE" --output "$OUT/audit.json"
```

- [Measurements, commands, scientific states, hashes and audit](measurements.json)
- [Empirical input registration](../../../benchmarks/cpu_budget_r4/kew_4471_suite.json)
- [Asymmetric input registration](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json)
- [Five-method protocol](../../../benchmarks/generax/README.md)
