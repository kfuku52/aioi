# An NNI threshold of 0.1 nats before unrestricted SPR

27 December 2026 · aioi 0.1.65-dev · bedaff30

- `benchmarks/streamed_spr/nni_before_global.patch`
- `docs/validation/nni-before-global-20261227.md`
- `benchmarks/streamed_spr/nni_gain_guard.patch`
- `docs/validation/nni-priority-20261227.md`

**Keep experimental.** A is the clean control, B the [first trial](nni-before-global-20261227.md) and C the guarded trial. C matched A’s endpoint and saved no scans. Production is unchanged.

C defers only for a freshly verified NNI gain ≥ 0.1 in joint log likelihood J. The 16 reported NNI gains of 0.15349–1.44055 and one SPR gain of 2.67943 on four historical inputs were measured **after** wide scans. They provide no pre-scan labels. A hit permits one radius-four round before mandatory wide SPR. A miss or interruption restores the entry winner with its lengths, score and η. Refining copies preserves the NNI prefix and replay. All work stays charged. The trace records `nni_probe_gain` (zero for no winner). Count evaluations from probe start to decision.

## 4,096-tip searches through normal stop

Seed 1 reached `free-rate-small-continuous-gain` in round 22. Both completed six wide scans, tested 403,681,229 topology candidates and made nine SPR moves.

| Arm | Evaluations | Final J | Wall s |
|---|---:|---:|---:|
| A | 471,539,999 | −10731.867803326131 | 224.88 |
| C | 471,541,474 | −10731.867803326131 | 148.41 |

Concurrent timings are preliminary (one pair). All six probes missed. Gains in order were 0.000899055, 0.000071681, 0.000005659, 4.259e−7, 3.282e−8 and 0. Charges were 299, 283, 223, 221, 228 and 221, totaling **1,475 extra** (+0.00031%). Branch updates rose by 51. A’s first wide SPR gained 0.00247932. Tree bytes matched. Removing probe events and charges made traces identical. Rooted and unrooted RF were 0, counting zero-length resolutions. B had lost 0.00101678 in J with RF 2/2 on two zero-length edges.

Normal stop requires an exhaustive unrestricted SPR pass. Final replay and rescue cost each arm 67,157,161 evaluations after fitting. This certifies coverage. Refinement stays selective. Deferred and partial scans earn no credit.

## Controls and trigger

- With one A base per tip and zero lengths (5 rounds, 300 million evaluations, 420 s), A/C stopped normally with identical trees at J −8561.01054556 and one wide scan. The zero-gain miss cost 99 extra (134,225,873/134,225,972).
- At the 1,300,000 cap (300 s) C bypassed probing with identical tree, trace and J. At two million SPR visits C missed at 0.000899055 with fixed root and 0.028735818 with all roots, costing 299 and 131,320 extra. Both matched A at J −10732.99275310 and RF 0/0. Mid-probe stops after 7 and 227 extra charges retained A’s tree.
- Uniform seed 4 rejected 0.009759676. Stopping at the first wide cursor advance retained A’s 0.008046804 NNI gain and tree for 174 extra charges. Interrupting uniform seed 3 during refinement retained A’s 0.047369057 gain and tree for 233 extra.
- Uniform seed 3 deferred at 0.102504608 for 283 charges. One improving local SPR preceded forced broadening. At two million visits A/C spent 1,260,225/1,366,975 evaluations (+106,750) with J −8654.78980636/−8652.56507549 and RF 2/2. Both differing edges had length 10. Neither finished a wide scan. These partials cannot establish net savings.

On the original background, other misses used seeds 2, 3, 5, 8 and 14 (zero), seed 4 (4.241e−6) and 128 copies of seed 1’s sites (4.140e−6, 24 rounds allowed, 3.2 million visits).

## Reproduction and scope

Apply B then the guard once each with `patch -p1 -F0` in a clean copy. Use the [native procedure](nni-before-global-20261227.md#native-comparison) with Release C++20, CMake 3.31.8, pinned CPU BEAGLE, testing on, reference tests off and three build workers. C passed focused CTest 3/3 and native CTest 86/86 (≤2 parallel).

Use `adaptive_nni` with eight DNA sites, fixed GTR+R4 and DTL rates, η zero, four workers, K = 8 and fixed root unless specified. Normal limits were 48 rounds, two billion evaluations and 900 s. Partials use 14 rounds, 500 million evaluations and the patch clocks unless stated. Seed 1 interruptions use [clock reads](nni-before-global-20261227.md#miss-and-interruption-checks) 13 and 300. Uniform cases selected to test rollback and deferral use A outside the first eight genes and zero lengths except 0.01 on those eight tips. Fresh scores matched both likelihood terms exactly.

By inspection, 10,000-tip binary full-pattern R4 all-root ML DTLX with eight workers, 100,000 explicit rounds and 10¹² explicit evaluations can qualify. Use radius 0, `radius4-adaptive`, SPR batching, streaming, branch fitting and K 1–8. A winning root, MAD, local MSC, a memory plan, a restart guard or a practical gain stop disables probing. It needs ≥3 rounds and ≥799,920,002 evaluations left. Deadlines still apply. No 10k timing, positive η or truth-based accuracy claim.
