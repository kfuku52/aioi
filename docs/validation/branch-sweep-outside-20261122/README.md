# Outside likelihood messages in 10,000-tip branch sweeps

During branch-length optimization, the native likelihood visits every ancestor from the root to the edge under test. A sweep now stores the numeric outside messages by path depth. Neighboring edges reuse the common prefix, and diverging edges overwrite its suffix. Storage for those numeric buffers grows with the deepest visited edge. The pre-existing dependency tokens validate each reuse. Public edge queries continue to cache by node, which is important for queries alternating between distant clades.

The change applies during certified branch optimization to the incremental shared native evaluator, with at least 1,000 tips, 64 global patterns, four FreeRate categories and 4 or 20 states. Explicit memory budgets use the existing policy. Search proposals, branch lengths, stopping and evaluation accounting are unchanged. The instructions below reproduce the common comparison and the JSON supplies the exact command for each timed process.

## Whole inference

The empirical Kew locus 4471 subset has 10,000 tips and uses sequence-only ML with a fixed root. On Linux the default radius is four. On macOS the empirical benchmark explicitly sets unlimited radius. The asymmetric simulation has 1,000 species, 10,000 gene tips and DTL with all-edge root search. The comparison executable is ddd32ec4. Linux uses GCC 13.3 on AArch64 with two allocated vCPUs, one search worker and a 6,500 MiB cgroup. The M2 Max macOS runs use Apple clang 21 Release and share the host with other jobs. Each completed fit returned a verified budget-limited result, exit 6. Whole-process measures include setup and final verification.

| System, family, model | Evaluations | Completed or OOM, baseline / candidate | Baseline CPU s / wall s / peak GiB | Candidate CPU s / wall s / peak GiB | CPU change |
|---|---:|---:|---:|---:|---:|
| Linux Kew GTR+R4 | 776,185 | 1 / 1 | OOM | 188.51 / 188.57 / 3.837 | — |
| Linux asymmetric LG+R4 | 481,325 | 1 / 1 | 290.31 / 300.80 / 6.323 | 269.74 / 269.83 / 3.920 | -7.1% |
| Linux asymmetric GTR+R4 | 554,103 | 1 / 1 | 253.33 / 253.56 / 5.276 | 243.93 / 243.98 / 2.550 | -3.7% |
| Linux Kew GTR+R4 | 180,000 | 1 / 1 | 47.62 / 47.72 / 6.001 | 43.75 / 43.80 / 3.837 | -8.1% |
| Linux Kew LG+R4 | 160,000 | 1 / 1 | OOM | 166.27 / 166.34 / 6.050 | — |
| macOS 1T Kew GTR+R4 | 776,185 | 2 / 2 | 224.59 / 351.77 / 4.032 | 221.02 / 452.26 / 3.647 | -1.6% |
| macOS 1T asymmetric LG+R4 | 481,325 | 2 / 2 | 144.19 / 270.98 / 4.633 | 142.08 / 268.64 / 3.180 | -1.5% |
| macOS 1T asymmetric GTR+R4 | 554,103 | 2 / 2 | 112.60 / 196.84 / 5.327 | 112.43 / 199.01 / 3.263 | -0.1% |
| macOS 1T Kew LG+R4 | 255,963 | 1 / 1 | 135.45 / 187.25 / 6.838 | 133.03 / 213.26 / 5.024 | -1.8% |
| macOS 1T held-out LG+R4 | 160,000 | 1 / 1 | 56.39 / 94.73 / 4.186 | 55.57 / 87.65 / 3.099 | -1.5% |
| macOS 1T registered GTR+R4 | 160,000 | 1 / 1 | 38.44 / 65.49 / 3.755 | 37.42 / 62.95 / 2.249 | -2.7% |

Values are arithmetic means over the indicated observations. The Linux baseline used a fresh ddd32ec4 process in the preceding experiment when available, otherwise the earlier same-host November 22 panel. Time-varying host load affects wall time and CPU. OOM denotes a SIGKILL with a recorded cgroup oom_kill increment before a verified result could be written. The capped precursor completed 8/9 Linux runs across both arms, including empirical protein at 160,000 evaluations. Its high-depth public-access slowdown was addressed before the final implementation.

The scoped candidate completed the Linux empirical DNA run at 188.51 CPU seconds and 3.837 GiB, with log likelihood -1,544,251.302609. Both ddd32ec4 and 1c16f13a exceeded this memory limit on the same input and search budget. The empirical protein fit also reached its cap of 160,000 evaluations at 166.27 CPU seconds and 6.050 GiB. Its sequence log likelihood was -587,316.305791. The immediate reference exceeded the same memory limit. Both empirical outputs matched the corresponding precursor execution at the same cap. For completed matched runs we compared input hashes, Newick bytes, all log-score components, the fitted model including Q, evaluations, rounds, accepted and proposed moves, and branch updates. Linux and macOS are compared within each platform and search configuration. These fixed-work results measure execution cost and the returned partial. They do not establish convergence or final equivalence to IQ-TREE or GeneRax.

## Coverage

Snapshot recorded 2026-11-22T15:06:17.803423+00:00. Pending includes scheduled and running jobs. The limits are 1,800 wall seconds on Linux and 2,400 wall seconds on macOS.

| Workload | Scheduled | Verified at work limit | OOM | Other failure / timeout | Unsupported / skipped | Pending |
|---|---:|---:|---:|---:|---:|---:|
| Earlier Linux reference panel | 10 | 8 | 2 | 0 | 0 | 0 |
| Linux experimental depth-limit panel | 9 | 8 | 1 | 0 | 0 | 0 |
| Linux implementation in this commit | 5 | 5 | 0 | 0 | 0 | 0 |
| macOS one thread, both implementations | 18 | 18 | 0 | 0 | 0 | 0 |
| macOS four-thread interface | 10 | 0 | 0 | 0 | 1 / 9 | 0 |

The macOS Release suite passed 83/83. The affected Linux AArch64 test passed 1/1 and the macOS Release ASan/UBSan test passed 1/1 with leak detection disabled. Release and sanitized comparisons each matched the immediate baseline bit for bit on all 240 edge-profile records, including coefficients, derivatives, rates with zero and tied classes, branch changes, label swaps, topology edits and workspace release at depths up to 138. Maximum absolute log-likelihood difference from independent BEAGLE was below 9 × 10⁻¹¹. Public profile stress passed 8/8 processes, including repeated and alternating distant edges at depth 480. The production CLI accepts one thread. A four-thread preflight returned exit 3, and the nine remaining four-thread attempts were skipped. Earlier macOS multiworker measurements used a separate experimental executable. The previously scheduled 18 single-worker macOS runs of the first depth-limited prototype were superseded before measurement and replaced by the 18 scoped runs above.

## Standing five-method comparison

The registered JC suite covers 112 datasets from 20 families. Every method had a common 60-second wall ceiling. The nominal SPR radius was five. Aioi also used 500,000 evaluations and 100 rounds. The audit verified the inventories for 336 fresh candidate runs and 224 GeneRax executions reused from the same host on 2026-11-22. All 560 succeeded, with no failed, missing, partial or timed-out rows. Scientific outputs and stop reasons agreed with ddd32ec4 in every row. Figures are family means under each method's own stopping rule.

| Method | Completed | Mean normalized RF | Quartet error | Root correct | Mean wall s | Mean peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.652 | 6.97 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.681 | 7.00 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.094 | 8.84 |

Run the registered comparison with the candidate release executable and verify its output inventory.

```sh
python3 benchmarks/generax/fair_compare.py --aioi "$AIOI" --generax "$GENERAX" --suite benchmarks/generax/fair_suite.json --cache "$CACHE" --directory "$OUT" --no-import
python3 benchmarks/generax/fair_compare_verify.py --directory "$OUT" --cache "$CACHE" --output "$OUT/audit.json"
```

- [Raw timing, scientific state, binary hashes, exact commands and audits](measurements.json)
- [Empirical input registration](../../../benchmarks/cpu_budget_r4/kew_4471_suite.json)
- [Asymmetric simulation registration](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json)
- [Five-method protocol](../../../benchmarks/generax/README.md)

[Search quality relative to 899a80c8 at 120 CPU seconds on the 10,000-tip families](cpu-budget-quality.md)
