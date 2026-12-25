# Adopting synchronization for the positive-transfer η workers

25 December 2026 JST · aioi 0.1.62-dev · `cbf803fd` with `transfer_handoff_eta`

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§6, 8, 12–13, 15–16 · RQ-04–06, RQ-09–12, RQ-16–18, RQ-20

The [trial patch](../../benchmarks/streamed_spr/handoff_worker_sync.patch)
applied with `/usr/bin/patch -p1 -F0`. The two-file diff reproduced all
ten hunks byte for byte. Both final SHA-256 values matched.

| File | SHA-256 |
| --- | --- |
| `src/reconciliation/undated.cpp` | `d6b18d0384c8ebe4d84a8028af9668088abb663d01f1e2be95e56a05a3d4026a` |
| `tests/unit/dtlx_cache_failure_tests.cpp` | `4bd3942ded7a21974cb50c95f770084de2f64a8ee8ff9c3019cda2d03566d213` |

## Worker safety

The [earlier reports](transfer-handoff-eta-adoption-20261225.md#worker-safety)
included 442 warnings in an unfinished run, 151 in a stopped probe and
693 on repeat. The [Mac TSan trial](handoff-worker-sync-20261225.md#what-the-warnings-mean)
reproduced 694 on the old barrier, 693 involving row operations and one
involving an exception slot. The standalone barrier also triggered reports
while the latch passed. This suggests a libc++ instrumentation gap.

Each lane owns its solver and exception slot. On each nonempty level,
eight acquire-release increments carry all row writes to the last arrival.
It resets the cursor and arrival count, then publishes the next generation
with a release store. Waiters acquire it before reading rows or reusing slots.
A failed or unlaunched lane cannot arrive, so cancellation remains visible
to current and late waiters. Partial launches drain all started helpers.
After launch the caller joins before inspecting errors or committing the
cache. Allocation and system failures retry the same charge serially.
Other exceptions propagate.

The [existing focused Mac TSan runs](handoff-worker-sync-20261225.md#focused-verification)
reported zero diagnostics without suppressions across four regression runs,
`dtlx_cache_failure`, three profile runs and 11 failure cases. The trial
also audited 5,322 levels without finding conflicting accesses or premature
slot reuse. This closes the focused reports for the adopted code.
The earlier TSan run of `inside_reuse_correctness` timed out at 1,500 s.
TSan was not rerun here. The independent Linux GCC 13 control failed allocator
initialization under scheduler limits before the workload. Linux race
coverage remains open.

## Adoption checks

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 · pinned CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Both scratch builds used
the [trial commands](handoff-worker-sync-20261225.md#reproduce-in-private-scratch)
with Release, references off, `--parallel 4` and focused CTest filters.

| CTest | Release | Release with ASan and UBSan |
| --- | --- | --- |
| `dtlx_cache_failure` | Passed in 3.25 s | Passed in 22.81 s |
| `inside_reuse_correctness` | Passed in 47.58 s | Passed in 320.80 s |

CTest skipped no tests. ASan and UBSan reported no errors. Both builds emitted
the same 100 compiler warnings, mainly conversions and shadowing. All six
in `undated.cpp` matched the original file.

Each cache run recovered 1,131/1,131 allocation faults plus fresh and warm
worker faults. A Release probe injected allocation failures at each of
seven helper launches and on two workers in one trial. All 24 cases over
three runs matched scalar scores, work and LRU accounting through the next
trial. The probe distinguished launch and scalar allocations by call site
after size alone counted both.

Both inside-reuse runs passed 92,602 checks, including the two-charge
deadline stop and scalar controls for resource limits. The caller polls
before each trial and improvement check. In-flight work can overrun.
A partial profile cannot replace the incumbent. The charged `score_tree`
check can reuse the cache. Independent verification comes later on fresh
backends.

The archive and plan hashes matched before use. All 30 extracted files
matched the inventory. Four before-and-after Release [replays](../../tests/unit/transfer_handoff_replay.cpp)
on the 10,000-tip Mosaic and Skew DNA and AA starts reproduced the
[trial fingerprint and work counts](handoff-worker-sync-20261225.md#fixed-work-replay)
with eight lanes, 70 trials and four charged checks per arm and zero solver
fallbacks. Local timings overlapped sanitizer work and were excluded.
The trial's 32 pairs showed median changes of −0.69% wall and −0.43% CPU
with no reliable speedup.

The earlier [Linux hour study](refine-linux-20261225.md#etahour--3600-s--integrated-probe)
compared schedules at equal wall limits. At 0.975, RF improved, tied and
worsened twice each. It did not measure this patch. Linux comparisons,
the full suite, five-method refresh and status remain with integration.
