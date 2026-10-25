# P06 — Skip zero-transfer recipient aggregation

Decision: **defer / do not adopt in this round**. Wasted recipient work exists, but preserving public `join()` behavior requires extra per-operand scans or a larger internal/public split. Neither benefit nor total cost has been measured. No builds, timings, or production edits were performed. The independent candidate patch is unapplied and unmeasured.

Baseline: `/opt/benchmark/user/worktrees/snapshot/aioi`, public HEAD `2814e623f442e142275b6ba9ccd88cc2b7c87614`. The benchmark-performance skill was read. Candidate: `/tmp/aioi-perf12-p06/candidate.patch`.

## Verified opportunity

`UndatedDtl::join()` (`src/reconciliation/undated.cpp:744-769`) unconditionally calls `recipient_pair_means()` and multiplies its result by `pt[i]`, including zero-transfer DL generations. `Impl::triangular` (`:519`) already identifies `optimized && parameter.transfer == 0`. `with_parameters()` (`:713-715`) builds a new Impl and shares only immutable Context, so this predicate cannot go stale across parameter generations. Skipping the recipient sweeps could remove work and avoid paired-aggregation scratch at larger species counts.

## Why unconditional skipping is incompatible

`Inside` and `join()` are public and permit manually supplied vectors. For huge finite input values, recipient products can overflow to infinity, after which zero times infinity becomes NaN. Unconditionally replacing the transfer term by zero changes that behavior. Signed-zero and nonfinite inputs also need the original arithmetic.

A compatible small candidate first admits only expected-size operand arrays whose values lie in `[0,1]` and have no sign bit; internal `normalize()` (`:28-32`) produces these ordinary scaled values. For admitted inputs the recipient products remain finite and nonnegative. Substituting positive-zero means while retaining the exact original source expression preserves the zero transfer contribution, including a `-0.0` transfer propensity. Other public inputs take the existing path.

However, verifying admission requires **two additional linear scans per join**, plus a branch/select in source construction. The shortcut's cost therefore needs measurement and is less compelling for small inputs. A separate internal join path could avoid admission scans but would enlarge this otherwise localized change. The parent requested that this unmeasured complexity be deferred.

## Boundaries a future implementation must preserve

- Do not change independent `join_batched()` / `evaluate_batched()` references.
- **Do not skip recipient means in `evaluate_gradient()` (`:1055+`) at T=0.** The transfer derivative is generally nonzero there (`dpt[1]`), so these sums remain essential. The candidate patch does not modify gradients.
- DTL with positive T remains on the original path. DTLX raw joins can benefit only at zero-transfer generations; X1/eta terms must remain unchanged.
- Constructor `-0.0` transfer, public operand signed zeros/nonfinite/extreme values, model clone transitions `T=0 -> .02 -> 0`, multiple copies/detection settings, and branch weights need explicit controls.
- Likelihood/joins/evaluation counts should stay equal; recipient timing counters can decrease because they represent actual omitted work.

## Measurement plan if revisited

Freeze identical before/after compiler/dependency/flag configurations. Use one warmup and at least seven alternating serial pairs under the shared timing lock. Measure uncached optimized joins/evaluate for balanced and ladder trees over small and representative species/gene sizes, zero transfer with eta 0/.3/1, and positive-transfer DTL/DTLX controls. Compare exact numerical output bits, counts, log scales, final scientific JSON/trees/traces/work counts, plus independent dense correctness. Record wall/CPU/peak RSS and every status. Run affected native/reference/ASan+UBSan tests and the standing all-five-method suite with the actual candidate binary.

The existing `benchmarks/history_speed.cpp` summed mode explicitly selects an independent dense reference and will **not** measure this candidate; use a dedicated optimized harness. No speedup percentage is claimed.
