# Full-site Linux root passes on aioi 0.1.60-dev

**The combined build (`22b58826`) took less wall time than `9faf7367`
in all 14 measured pairs with byte-identical ordered profiles.** At 10,000
tips, median paired wall time fell 17.3% for DNA and 11.8% for protein.
CPU time fell 2.8% for DNA and rose 2.8% for protein.

## Paired results

Shirokane `mjobs`, 23 December 2026 JST, Linux GCC 13.2 Release. Each task
pinned both arms to the same eight physical cores on a shared Xeon 6966P-C
(DNA) or EPYC 9654 (AA). Both requested eight workers. X1 used eight and
floored OG42 used four. X1 counts both pairs (0 and 1) in opposite orders.
Each OG42 input excludes warm-up pair 0 and counts five alternating pairs.

| Input | Pairs | Median wall s, base / trial | Wall change | CPU change | Max RSS MiB, base / trial |
|---|---:|---:|---:|---:|---:|
| X1 B DNA | 2 | 104.300 / 86.249 | −17.3% | −2.8% | 4574.5 / 4576.7 |
| X1 A AA | 2 | 193.014 / 170.153 | −11.8% | +2.8% | 7357.7 / 7358.3 |
| OG42 DNA | 5 | 7.315 / 6.862 | −5.9% | −5.8% | 244.5 / 243.0 |
| OG42 AA | 5 | 11.023 / 10.656 | −3.9% | −4.3% | 368.1 / 368.3 |

Changes use 100 × (median of paired trial/base ratios − 1). Wall and
process CPU seconds cover engine setup, scanning and teardown, excluding
initial sequence setup and output. The [pairs](combined-linux-20261223.csv)
retain only ratios for CPU. RSS is the largest measured process peak,
including setup (GNU time `%M` in KiB ÷ 1,024). CSV `other` estimates
outside activity on the pinned cores in busy-core equivalents including
setup. Shared load and just two pairs per X1 input limit precision.

## Commands and checks

Build `137034991` used the unmodified, unblocked
[`root_buffers.cpp`](../../benchmarks/streamed_spr/root_buffers.cpp) from
`016ea7d4` in `plain` mode. The two clean binaries came from the same
build directory with a rebuild between arms. Base `runtime/plain` used
`9faf7367`. Trial `runtime/probe` added exactly the `src` and `include`
diff through `22b58826`.

Run each command in a fresh process. Save the first output per task for
all subsequent comparisons. The first DNA pair ran as follows.

```sh
runtime/plain large-x1-b-dna dna 8 2000000 plain > result/0.out
runtime/probe large-x1-b-dna dna 8 2000000 plain result/0.out
```

[Jobs 137034992.1–4](combined-linux-20261223.json) list all commands in
order, hashes, cores, exits and winners. External limits per command were
1,000 s for X1 and 300 s for OG42. All used ordinary gates, a 2,000,000-trial
ledger, no internal deadline, D = T = 0.1, L = 0.2 and initial η = 0.35
(DNA) or 0.45 (AA). [Input hashes](spr-root-trials-20261223/inputs.sha256)
matched the [earlier trials](spr-root-trials-20261223/README.md). Original
X1 used 1,536 DNA sites (GTR+R4) or 768 AA sites (LG+R4). Floored
OG0000042 used 502 tips and 1,503 DNA or 501 AA sites.

The parent run verified archives and all 32 successful exits, recomputed
complete profile counts, finite score sums, skips, charges and winners,
and compared every ordered row byte for byte across arms and repeats,
including warm-ups. The 14 measured pairs matched on 89,998 rows.
X1 matched 79,988 rows (19,997 per pair, winning edge 2) and OG42
matched 10,010 (1,001 per pair, edge 424).

These fixed-tree passes measure the combined changes. OG42 saved wall
and CPU time in all ten measured pairs outside the large-tree η path.
Any internal wall deadline disables [η worker sharing](combined-eta-workers-20261223.md),
even if the screen remains eligible. The [Linux SPR prefixes](parallel-boundary-linux-20261223.md)
tested a separate build. Full ML runtime, convergence and RF accuracy
remain untested by these passes.
