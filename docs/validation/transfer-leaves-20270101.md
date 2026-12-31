# Leaf elimination and normalization in undated DTL

1 January 2027 JST · M4/M6 · parts of RQ-05–06, RQ-09–12, RQ-17 and RQ-20

On Apple arm64 the upward solve visits each leaf at its parent, just
before the first use of its quotient. A singleton still solves its own
leaf equation. Each division and the order of operations within each
equation stay the same. The x86 symmetric-leaf optimization retains its
own gates. The independent residual check now reduces leaf and internal
maxima separately, then compares the larger with the same threshold.
The inside recurrence uses four running maxima, checks each original
value for excessive negativity and clamps small negative values to zero
before scaling. It retains direct division by the maximum.

## Paired comparisons against `c99652db`

Apple M2 Max, Apple Clang 21, macOS 27.3, CMake 3.31.8, Release with
benchmarks and reference tests. One thread, shared host, no CPU affinity.
Each case discarded one AB warmup and alternated BA, AB. The table gives
medians of each process's median timed sample in milliseconds and
whole-process CPU in seconds, including startup and warmup. Reuse sums
the four case medians per process. CPU is child user plus system time.
Wins count faster candidate sample medians.

| Case | Pairs | Wall ms | CPU s | Wins |
| --- | ---: | ---: | ---: | ---: |
| Root profile | 6 | 524.70 → 412.00 | 1.577 → 1.233 | 6 |
| NNI | 6 | 14.47 → 11.04 | 0.125 → 0.097 | 6 |
| Ladder SPR | 6 | 140.07 → 132.42 | 0.565 → 0.536 | 6 |
| Reuse | 10 | 35.09 → 28.87 | 0.222 → 0.184 | 10 |
| Rate fit | 10 | 183.88 → 142.63 | 0.755 → 0.583 | 10 |
| Rate changes | 10 | 2.92 → 2.27 | 0.024 → 0.021 | 10 |
| Branch coordinate | 10 | 92.68 → 92.82 | 0.389 → 0.388 | 5 |
| Summed history | 10 | 4.75 → 4.66 | 0.031 → 0.031 | 8 |
| History | 10 | 4.44 → 4.40 | 0.079 → 0.078 | 7 |

All non-timing fields other than peak RSS matched across both builds
and all launches. This includes candidate scores, checksums, work
counts, rate diagnostics and history digests. Median RSS for the root
profile was 14.09 → 14.16 MiB and for the rate fit 27.95 → 28.07 MiB.
The six-pair screen of individual changes on 16 root candidates showed
a 14% reduction from deferring leaves, 10% from normalization, 22% with
both and 26% after splitting the residual maximum. The smaller SPR
effect on a ladder is consistent with fewer sibling leaves.

The [32-tip normal-stop controls](short-protein-branches-20270101.md#reproduction)
use only eight species. Four alternating pairs per model showed little
change in total search time. GTR+R4 took 10.918 → 10.915 s (294,888
evaluations) and LG+R4 23.880 → 23.936 s (287,044 evaluations).
Both had two wins in four, with the same no-improving-tested-move stop,
scores, model, reconciliation, ordered trace and tree. The isolated
solver timings do not establish a comparable whole-search speedup.

The solver passed 92,855 checks including a dense oracle. An archived
implementation comparison passed 7,182 checks including 665 residual
failures with exact rollback. The new join tests move the sole nonzero
entry across every position of several row lengths. They check tiny
positive maxima, positive zero after roundoff clipping and rejection
of materially negative input. A prototype that deferred even a singleton
failed the oracle. The explicit leaf-only case fixes it.

## Reproduction

Use the [Release build](../../tests/unit/dtlx_solve_performance.md#reproduce)
with `-DAIOI_BUILD_BENCHMARKS=ON` in each revision. From the binary
directories create the same two inputs once, then repeat the remaining
commands using the same absolute input paths in both builds.

```sh
./aioi_timing_benchmark generate 64 128 512 balanced GTR+G4 1 off 20270101 "$BAL"
./aioi_timing_benchmark generate 32 64 256 ladder JC 1 off 20270101 "$LAD"
./aioi_candidate_dp_benchmark "$BAL" roots 64 2 profile 64 64 0
./aioi_candidate_dp_benchmark "$BAL" nni 128 7 0.3 64 64 0
./aioi_candidate_dp_benchmark "$LAD" spr 256 3 0.3 0 0 0
./aioi_dtlx_reuse_benchmark
for mode in rate-fit rates coordinate
do
  ./aioi_timing_benchmark "$mode" 64 128 512 balanced GTR+G4 3 off 20270101
done
for mode in summed history
do
  ./aioi_history_speed_benchmark "$mode" 64 128 balanced DTLX 5
done
```
