# Directional root cache capacity on 10,000-copy DTLX families

The existing `--root-cache-mib` option controls directional root storage. These December 5 measurements used Aioi 0.1.47-dev at `51fe869e`, GCC 13.2 Release and individual Xeon 6966P-C physical cores. Each Simulation A and Simulation C fixture had 10,000 gene copies and 1,000 species from a distinct simulated family. The comparison used fixed eta 0.5, D/T/L rates 0.12/0.04/0.20 and a 64 MiB inside cache. Each direct arm scored all 19,997 roots of the supplied topology. The machine-readable receipt records input hashes, compiler and CPU details, pinning, cache limits and all measured rows.

## Matched direct root-phase comparisons

| Family | Execution order | Root phase 128 → 256 MiB, s | GNU whole 128 → 256 MiB, s | GNU peak RSS increase, MiB |
| --- | --- | ---: | ---: | ---: |
| Simulation A | 128 first | 239.17 → 22.07 | 241.72 → 24.64 | 91.50 |
| Simulation A | 256 first | 239.78 → 22.14 | 242.34 → 24.72 | 91.50 |
| Simulation C | 128 first | 105.14 → 22.53 | 107.70 → 25.09 | 76.34 |
| Simulation C | 256 first | 104.97 → 22.48 | 107.53 → 25.05 | 77.67 |

Both timed orders qualified for both families. Each entire ordered score array and stable rank matched bitwise, including after reversed child-order warmup. The absolute differences from independent DenseLU samples at root indices 0, 9,998 and 19,996 were at most 7.28 × 10⁻¹¹. Directional evictions fell from 2,162,349 to 83,302 on A, and from 911,697 to 81,795 on C. The larger cap lets more directions survive until they are used again. The number of evaluated roots stays at 19,997.

## Intermediate allowance

Simulation A's two independently matched 256→192 MiB orders took 22.01→31.84 and 22.03→31.75 seconds in the root phase. Peak RSS decreased by 58.50 MiB in both. Every score and rank matched the same-history reference. These orders retained about 95.5% of the earlier 128→256 root-phase saving. Simulation C's separate 192 MiB screen ran in 146.37 seconds in the ordinary warm history with a 190.39 MiB process peak. It exceeded the registered 39.05-second gate, so paired 192 MiB timings were omitted. All score bits and both warm-history rankings matched. This screen demonstrates nonmonotonic cache work across the tested capacities, with 2,423,569 joins at 192 MiB versus 1,739,762 in the previous 128 MiB comparison and 313,852 at 256 MiB.

## Normal Aioi command-line comparison

Job 134442485 compared the existing `--root-cache-mib 128` and `--root-cache-mib 256` options on Simulation A with the same native executable, BEAGLE runtime, pinned core, `--threads 1`, supplied GTR+R4 coefficients and fixed branch lengths. Both arms completed the original scoring and 19,997 root placements at the evaluation ceiling of 19,998, then verified the returned tree independently. Their model, final tree, search trace, quality output and fresh joint objective of −2,795,958.3831707723 matched. Both returned exit 6 at the registered evaluation ceiling.

| Root cache, MiB | GNU wall, s | Process CPU, s | GNU peak RSS, MiB | Competing activity |
| ---: | ---: | ---: | ---: | ---: |
| 128 | 264.81 | 262.70 | 2246.82 | 0.797% |
| 256 | 54.41 | 53.94 | 2336.83 | 0.864% |

The 256 MiB run saved 79.45% of whole elapsed time in this qualified baseline-first pair and increased peak RSS by 90.00 MiB. The reporting helper used an obsolete score key, causing the allocation wrapper to exit after both processes and their raw output had been sealed. The comparison was recovered and verified directly from those outputs. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

These measurements support 256 MiB for the tested full fixed-eta root scans when the extra memory fits the run. The 192 MiB setting saved memory on Simulation A and exceeded the timing screen on Simulation C. The default comparison protocol retains 128 MiB.

On held-out Simulation B, job 134470761 reproduced the signed 128 MiB baseline in 104.573 seconds of root-phase elapsed and 169,072 KiB GNU peak RSS on one pinned core. All 19,997 scores and ranks matched and three fresh DenseLU checks agreed within 4.37 × 10⁻¹¹. The 256 MiB arm was omitted after six same-core previews exceeded the load gate. Both conditional reverse arms were also omitted. This allocation supplies one exact baseline and no capacity comparison on B. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

The placement retry, job 134471550, ran the same byte-identical executable on one quiet pinned HC018 physical core and completed both orders. Simulation B had 19,997 ordered scores and ranks identical across stock and expanded FIFO, and three fresh DenseLU values exactly matched the archived independent witness. Directional evictions fell from 884,929 to 75,350, and joins from 1,685,828 to 300,994. The external activity range was 0.740–0.781%.

| Execution order | Root phase 128 → 256 MiB, s | GNU whole 128 → 256 MiB, s | GNU peak RSS increase, MiB |
| --- | ---: | ---: | ---: |
| 128 first | 102.221 → 21.8458 | 104.72 → 24.33 | 84.49 |
| 256 first | 101.746 → 21.8238 | 104.24 → 24.31 | 84.93 |

The root-phase savings were 78.63% and 78.55%. This direct phase comparison holds the tree, rates, eta and inside-cache allowance fixed. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

### Simulation B through the CLI

Job 134473092 then compared the same options through ordinary `aioi infer` on that physical core. The runs used the signed 768-column GTR+R4 alignment and coefficients, fixed branches, DTL rates 0.12/0.04/0.20 and eta 0.5. Each stopped at 19,998 charges with 19,997 root placements and completed independent final verification. Competing activity was 0.720–0.929%.

| Execution order | GNU whole 128 → 256 MiB, s | GNU CPU 128 → 256 MiB, s | GNU peak RSS 128 → 256 MiB, KiB |
| --- | ---: | ---: | ---: |
| 128 first | 132.46 → 55.50 | 131.24 → 55.09 | 2,300,752 → 2,388,304 |
| 256 first | 133.41 → 55.33 | 132.47 → 54.95 | 2,300,752 → 2,388,300 |

Elapsed fell 58.10% and 58.53% while peak RSS rose about 85.50 MiB (3.81%). The model, Q, tree, search trace and final objective of −2,844,296.2355803153 matched exactly. The independent reconciliation difference was 4.37 × 10⁻¹¹. Inside-cache settings stayed at 64 MiB and 4,096 entries. Two setup attempts ended at zero charged evaluations. Fixed parameter mode rejected the extra seed flag in job 134472559, and job 134472748 encountered the scheduler memory limit in initialization. The completed job used the same sealed executable under a verified 5 GiB scheduler allocation. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

## Inside cache during active eta profiling

Job 134450144 tested a different option on Simulation A GTR+R4 using source `43322251`. It kept the directional cache at 128 MiB and compared 64 and 128 MiB inside caches, with 4,096 and 8,192 entry limits. Both arms completed two active root profiles, with 28 profile trials and one initial evaluation. They used one physical Xeon 6966P-C core and the same frozen coefficients. Ordered trial scores, the optimum, the returned tree and fresh DenseLU checks matched under both warm histories.

| Order | Profile wall 64 → 128 MiB, s | GNU process wall, s | GNU peak RSS increase, MiB |
| --- | ---: | ---: | ---: |
| 64 MiB first | 62.846 → 62.888 | 67.00 → 67.06 | 46.50 |
| 128 MiB first | 62.591 → 62.921 | 66.68 → 67.05 | 46.50 |

The higher inside allowance missed the performance gate. It changes both capacities and enables eta-independent cherry keys, so the measurements quantify the option as a whole. The tested prefix used frozen coefficients and excludes the earlier CLI fitting stages. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

## Directional hit promotion at the 128 MiB limit

Jobs 134464291 and 134465015 compared established FIFO ordering with a scratch LRU policy at the same 128 MiB directional and 64 MiB inside allowances. The new ordering promotes a direction after the canonical inside cache misses and the current shape matches the value actually returned. All arms scored 19,997 roots under fixed eta 0.5 on one quiet physical core. Each pair agreed bit for bit on ordered log likelihoods, ranks and the returned best root. Fresh DenseLU samples agreed within 7.28 × 10⁻¹¹.

| Simulation and order | Root phase FIFO → LRU, s | GNU peak RSS FIFO → LRU, KiB | Root-phase reduction |
| --- | ---: | ---: | ---: |
| A, FIFO first | 229.092 → 184.818 | 167,316 → 159,480 | 19.33% |
| A, LRU first | 230.403 → 185.664 | 167,312 → 158,896 | 19.42% |
| C, FIFO first | 103.726 → 103.433 | 165,796 → 158,208 | 0.28% |

The phase pairs met the activity and memory gates. Both policies reached 134,201,384 bytes of accounted directional storage. The scratch policy avoided 763,363 joins on A and 6,208 on C. C fell short of the per-family 10% time screen, so its registered reversed-history arm was omitted. The generalized candidate is held at this screen. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

### Reversed C and prospective Sim B

A separate registration tested noninferiority with the same 128 MiB charge, fixed eta and DTL coefficients. At most 2% root-phase regression was allowed in each new pair. The equal-family geometric mean of the matched phase ratios had to improve by at least 5%. The two discovery orders on A and the discovery order on C were carried forward. C used its reserved reversed warm history in the new run. Sim B was enrolled from the signed 10,000-copy suite as a prospective holdout.

| Simulation and order | Root phase FIFO → LRU, s | LRU phase change |
| --- | ---: | ---: |
| C reversed warm history, LRU first | 106.114 → 105.161 | −0.90% |
| B original warm history, FIFO first | 103.202 → 214.893 | +108.23% |
| B original warm history, LRU first | 103.053 → 228.621 | +121.85% |

All three pairs qualified on activity, memory and exact science. Each ordered score and rank matched, and fresh DenseLU samples agreed within 4.37 × 10⁻¹¹. On B, LRU caused 1,862,114 additional joins and 1,079,594 additional directional stores and evictions in each order. The equal-family geometric mean root-phase time rose 19.88%. The default proposal remains on hold. A setup-only launch ended before any scored arm. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

### Resident directions after their last possible root

Job 134467621 observed the stock 128 MiB FIFO over Simulation A's 19,997 actual root candidates. A direction can be requested only when the root lies in its excluded component or on the cut between components. The observer computed the latest possible root ordinal from the actual candidate order and checked that every directional lookup obeyed that bound. All scores, ranks and work counters matched the signed stock run.

The stock cache held an average 13.19 MiB of expired directions at root boundaries, with a sampled 95th percentile of 44.24 MiB and a pre-final maximum of 57.42 MiB. There were 285,544 evictions of still-eligible directions while expired directions remained resident. These measurements identify stored values that a later root cannot use. A separate scoring comparison is needed to measure what retaining the other directions would save. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)

### Purging expired directions

Jobs 134468399 and 134469655 tested removing resident directions after their last possible root while preserving FIFO order among surviving entries. All timed arms scored 19,997 roots at the same 128 MiB directional and 64 MiB inside limits, DTL rates 0.12/0.04/0.20, and fixed eta 0.5 on a quiet physical core. Every ordered score and rank matched, and fresh DenseLU samples agreed within 7.28 × 10⁻¹¹. The phase includes geometry, setup and teardown.

| Simulation and order | Stock → expiry root phase, s | Stock → expiry GNU peak RSS, KiB | Stock → expiry joins |
| --- | ---: | ---: | ---: |
| A, stock first | 235.064 → 194.647 | 165,780 → 131,984 | 3,865,955 → 3,206,416 |
| A, expiry first | 234.695 → 194.043 | 165,776 → 131,988 | 3,865,955 → 3,206,416 |
| B, stock first | 101.921 → 211.952 | 167,860 → 135,060 | 1,685,828 → 3,540,225 |

Simulation A improved 17.19% and 17.32% in the two orders. The held-out Simulation B regressed 107.96% despite using 32.03 MiB less peak RSS. Its directional hits fell from 65,909 to 61,805 while joins more than doubled. The result failed the 2% noninferiority gate, so the conditional reversed B warmup and Simulation C were omitted. The policy remains experimental. [Machine-readable evidence](dtlx-root-cache-capacity-20261205.json.gz)
