# Six starting-parameter procedures on 10,000-tip R4 searches

Two 15-second GTR+R4 fits returned a higher verified score than the historical 120-second search on matched inputs. On one asymmetric family the improvement was 2,450.16 joint log units using 72.77 whole-process CPU seconds, compared with 187.29 seconds for the historical fit. On Kew 4757 it was 29,395.02 sequence log units using 15.56 versus 120.93 seconds. The two LG+R4 comparisons with a verified 120-second reference fell short of that reference.

Each run used a single worker in a Linux AArch64 container with a two-CPU quota, 6,500 MiB memory limit, and no additional swap allowance. The six procedures ran serially in rotating order on November 23 JST. The asymmetric family has 1,000 species and 10,000 gene tips and uses undated DTL with all-edge root search. The three Kew families each have 10,000 species and use sequence-only inference with the supplied root and SPR radius four. RF compares simulated trees with the planted tree and empirical trees with their supplied start.

## Which changes improved the score at the same budget?

The first two numeric columns after the budget give absolute verified scores. The remaining columns give the change from the sister-pair initialization alone (Q). Q estimates GTR exchangeabilities and frequencies from disjoint sister-tip pairs. LG retains its usual substitution model. All four prototype arms share a binary based on 7970c0b3. Early 64 selects patterns by sister-tip observations, early 32 groups patterns by differences in root log likelihood across rate categories, and delayed 32 schedules the same 32-pattern screen after one branch pass. Each row contains one process per procedure. Search CPU ceilings allow different amounts of work.

| Family | Model | Search CPU s | Historical 899a80c8 | Q alone | 7970c0b3 minus Q | Early 64 minus Q | Early 32 minus Q | Delayed 32 minus Q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Kew TL17 | LG+R4 | 15 | −211,533.39 | −211,536.44 | +4.48 | −183.87 | +385.65 | −0.44 |
| Asymmetric DTL | GTR+R4 | 15 | −2,930,608.68 | −2,807,959.28 | −120,188.10 | +36,434.58 | +36,512.53 | +562.84 |
| Kew 4757 | GTR+R4 | 15 | −788,157.94 | −759,085.62 | −29,059.22 | +2,021.08 | +2,454.66 | +2.09 |
| Kew 4757 | LG+R4 | 15 | −225,768.58 | −225,768.52 | +0.21 | −62.01 | +135.72 | −0.45 |
| Asymmetric DTL | LG+R4 | 15 | −1,352,755.63 | −1,352,567.62 | −1.38 | +17,608.93 | +17,671.16 | +0.00 |
| Kew 4471 | GTR+R4 | 15 | −1,585,964.73 | −1,530,418.70 | −55,551.86 | +2,069.36 | +2,084.07 | −4.90 |
| Asymmetric DTL | GTR+R4 | 120 | −2,773,896.91 | −2,752,800.72 | −119,244.84 | −637.10 | −611.36 | −6,326.68 |
| Kew TL17 | LG+R4 | 120 | −204,535.78 | −204,427.62 | +142.85 | −48.75 | +437.59 | +15.59 |
| Kew 4471 | LG+R4 | 120 | OOM | −588,120.13 | +35.08 | −118.27 | −59.54 | +15.84 |
| Kew 4757 | GTR+R4 | 120 | −786,025.98 | −753,805.67 | −3,876.32 | −44.82 | −91.11 | −69.52 |
| Kew 4757 | LG+R4 | 120 | −222,727.52 | −222,791.37 | +74.07 | +35.86 | +267.20 | +81.82 |
| Asymmetric DTL | LG+R4 | 120 | OOM | −1,333,381.27 | −20.99 | +8,528.64 | +8,534.30 | +1,693.05 |

The early 32-pattern screen gained over Q in all six primary 15-second cases and in three of six 120-second cases. The short TL17 comparison repeated in reverse order gave +384.62 log units (primary +385.65). The fixed-work controls also favored early 32 over Q, by +458.64 on TL17 LG at 1,200 evaluations and +37,204.80 on asymmetric GTR at 1,500 evaluations. Timing noise, case selection and the single primary fit per cell limit generalization.

## Can a 15-second fit match the historical 120-second fit?

Scores below use separately finished and verified fits with identical inputs and search options except the CPU ceiling. Total process CPU and wall include loading, search, verification and output. The candidate is early 32. A positive difference favors the candidate.

| Family and model | Score difference | Whole CPU s, candidate / historical | Wall s, candidate / historical | Peak RSS GiB, candidate / historical | RF, candidate / historical |
|---|---:|---:|---:|---:|---:|
| Asymmetric GTR+R4 | +2,450.16 | 72.77 / 187.29 | 72.89 / 187.43 | 1.55 / 5.14 | 106 / 106 |
| Kew 4757 GTR+R4 | +29,395.02 | 15.56 / 120.93 | 15.64 / 121.07 | 1.10 / 3.87 | 0 / 0 |
| Kew TL17 LG+R4 | −6,615.01 | 17.50 / 123.03 | 17.54 / 123.13 | 1.49 / 4.52 | 0 / 0 |
| Kew 4757 LG+R4 | −2,905.27 | 17.43 / 123.02 | 17.52 / 123.06 | 1.56 / 3.35 | 0 / 0 |

Two of the six primary 15-second conditions lack a usable historical 120-second target. Linux killed the asymmetric LG reference during the run. The Kew 4471 GTR 120-second condition was outside the registered panel. The asymmetric GTR 15-second candidate reached its score with zero topology candidates. With a 120-second allowance it accepted its first SPR at 90.86 search CPU seconds, reached RF 66, and finished 20,484.83 joint log units ahead of the 120-second historical reference. Five of the 84 verified runs accepted any NNI or SPR, all in that 120-second asymmetric GTR condition. The true topology of the empirical families is unknown.

## Completeness and reproduction

All 86 planned processes started. There were 76 verified CPU-limited fits and eight verified evaluation-limited fits (all exit 6), with 4,848 scored primary-search snapshots across those 84 fits. Two historical 120-second LG runs were killed by the Linux OOM killer, on Kew 4471 at 5.37 GiB peak RSS and on the asymmetric family at 6.23 GiB. Each kill incremented the recorded cgroup OOM-kill counter. The cgroup maximum and local OOM event counters stayed at zero. The shared guest had other workloads. These two processes returned no terminal score. There were zero wall timeouts or missing runs. The three Linux workspace, edge and shared-root CTests passed before the panel. Comparisons with completed default IQ-TREE or GeneRax searches require separate runs.

The archive contains per-process command lines, binary and input hashes, environment selections, status, timestamps, CPU and elapsed time, peak RSS, score components, model state, verification count, output inventory, and scored snapshots for the verified fits. It also contains all 42 short-to-long lookups including the repeat. Historical results use the original 899a80c8 and 7970c0b3 executables. To rebuild the shared experimental executable, apply the decompressed source patch to 7970c0b3 and configure a Release build. The regression check reapplied the patch to a fresh export and compared the source, public headers, CMake inputs and dependency lock byte for byte. [Run archive](linux-six-arm.json.gz) · [Experimental source patch](linux-six-arm-source.patch.gz) · [Registered inputs and CPU-budget runner](../../../benchmarks/cpu_budget_r4/README.md)
