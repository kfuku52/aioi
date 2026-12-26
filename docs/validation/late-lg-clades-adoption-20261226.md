# Nested LG subtree reuse for positive-loss SPR

26 December 2026 JST · aioi 0.1.62-dev · snapshot `21599d93` · M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 7–8, 12–13, 15–16 · RQ-04–05, 08–12, 16–18, 20

**One fixed LG+R4 round used 42.53% less wall time and 45.14% less CPU**
by median paired ratio. Larger ML pairs remain pending. The
[earlier ML endpoints](handoff-endpoints-20261226.md) used different builds.

In scratch, `/usr/bin/patch -p1 -F0` applied all 14 [trial hunks](../../benchmarks/streamed_spr/late_lg_clades.patch)
over the [integrated LG guards](lg-rescore-integrated-adoption-20261226.md)
with line offsets only. Reconstruction and reversal were byte-exact.

| Adopted file | SHA-256 |
| --- | --- |
| `src/sequence/spr_likelihood.cpp` | `4113dd4a8b91cfd133b1300bc11278366563095f16ab016513531f757ccfbd73` |
| `tests/unit/spr_boundary_tests.cpp` | `7ad7763b92988bf4ff04b3fb58967e17a2fbcf9b7470fa8bb2f511da4af1ff50` |

## Scope and safeguards

[Search](../../src/search/nni.cpp) combines shared activity and LG
certificates only on the unrestricted LG+R4 boundary with ≥960,000
evaluations left. Independent lossless ranking lacks shared activity.
DNA, local scans and isolated zero edges retain their guards.

The [trial](late-lg-clades-20261226.md#source-work-and-guards) splits seed
preparation across eight workers. Each node has one owner. Ancestors
spanning workers wait for the barrier. Dense regions stay disjoint.
Sparse passes reuse completed roots of inactive subtrees within 256 MiB,
preserving both cut children and live paths. Nonnegative penalties allow
early rejection once a partial sum proves a strict loss. Survivor arithmetic,
deadline polls and evaluation charges are unchanged.

## Paired Linux evidence

The integrating run supplied these Shirokane results for merged production
`4001ccfb` (A) and A plus the patch (B), GCC 13.2 Release on eight physical
Xeon 6966P-C cores. Each [fixed round](late-lg-clades-20261226.md#one-complete-fixed-round)
used the 10,000-tip X1-A start, 768 sites and patterns, LG+R4, positive loss
and T = η = 0. Times are seconds in A / B order.

| Job | Order | Wall | CPU |
| --- | --- | --- | --- |
| 137303590.3 | AB | 688.01 / 397.42 | 1971.76 / 1082.59 |
| 137303590.4 | BA | 701.01 / 384.57 | 1956.87 / 1053.40 |
| 137303590.5 | AB | 666.91 / 383.30 | 1955.27 / 1072.74 |

All three pairs completed the round. Median B/A was 0.5747 wall and
0.5486 CPU. Maximum RSS was 6.466 / 6.469 GiB. All six runs charged
399,533,855 evaluations with J = −4368839.401830726 and raw unrooted
RF to truth = 120.

At 6.42 million evaluations LG favored B in 3/3 pairs after one warm-up
(median wall 0.8677, CPU 0.826). DNA showed no gain (wall 1.0456, CPU
0.996). All five tasks matched exactly on objective, scores, rates, model,
final topology, trace and search counters.

## Local verification

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 · C++20 Release ·
CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412` · `--parallel 4`.
Verified the [archive and hour plan](handoff-linux-20261225.md#audit-and-limits)
before safe extraction. All 30 inputs, their ordered digest and 21 preserved
specification files matched. Local checks overlapped.

The baseline passed `spr_boundary` and failed the new eight-worker seed
assertion as expected. Only the scorer changed among 50 core and CLI objects.
Each build repeated the same 100 compiler warnings.

| [Focused checks](late-lg-clades-20261226.md#reproduction) | Passed | CTest seconds |
| --- | --- | --- |
| Native Release | 41/41 | 295.28 |
| Release references including mixture roots | 5/5 | 32.41 |
| ASan and UBSan, `ctest -R spr` at `-O1 -DNDEBUG` | 5/5 | 363.19 |

No skips or sanitizer findings. The [ordered Arm probe](late-lg-clades-20261226.md#focused-sanitizer-check)
ran both LG regressions at `-O3` against instrumented `-O1` cores.
It passed under ASan with UBSan and separately under TSan.

Python 3.12.16 checked 4,280 exact X1 cases. Maximum absolute errors were
1.42 × 10⁻¹⁴ for AA and 1.88 × 10⁻⁹ across 15 fixed FreeRate cases.

* [CLI controls](wide-spr-certificates-20261225.md#bounded-linux-reproduction)
  reached 1,619,997 evaluations for LG and 1,939,997 for high-rate DNA.
  All four returned feasible partial results (exit 6) with zero final reconciliation
  difference. Scores, model, ledger, tree, trace, quality, 78 counters
  and 1,005 warnings matched within pairs.
* Baseline, patched Arm and patched scalar matched the [ranked replay](late-lg-clades-20261226.md#ranked-replay)
  digest over 6,401,024 placements. The last 641,024 moves matched
  unfiltered ranking with 624,802 rejections and six rechecks.
  Both 150,000-placement survivor audits found zero violations.
* An uneven 8,192-tip tree with an isolated zero tested dispatch guards,
  seven allocation failures and deadlines during the seed and between
  passes. Interruptions published no scores. Retries with changed floors
  preserved survivor bits and dropped only scores below their floors.

The integrating run owns the Linux job inventory, full suites, five-method
comparison and implementation status.
