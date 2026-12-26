# Protein transitions adopted for numerical accuracy

26 December 2026 JST · aioi 0.1.65-dev · snapshot `3c809607` · M1/M4/M6 · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · RQ-04–06, 08–12, 16–18

**Both 10,000-tip LG+R4 fits now pass the original 10⁻⁷ nat limit.** The baseline failed both.
Search times varied and six real families changed splits. There is no evidence of a uniform speedup.

Applied the [measured patch](../../benchmarks/streamed_spr/protein_transition_speed.patch) once with `/usr/bin/patch -p1 -F0`.
All 42 hunks applied, with offsets in the likelihood file. Its hash matches the supplied 0.1.64-dev medium trial.
The two-file diff with three context lines matches `supplement.real.patch` (`16c731e0f605…`). Reversing it in scratch restored both originals byte for byte.

| Path | SHA-256 |
| --- | --- |
| `src/sequence/likelihood.cpp` | `09e6c5e38203c98d5f3bab7fcce451b0106e8f01e5d474742982a8efdfd8e749` |
| `tests/unit/aa_tests.cpp` | `1599a2b366e0cf84d2fc81f27e5bf9ebf86368df2cf33554baeb621575c16347` |

## Independent fixed-tree checks

The [trial](protein-transition-speed-20261226.md#what-changed) traced the error to cancellation in rare transitions.
For t max(−λ) ≤ 1 the shared projection transforms `expm1(tλ) − tλ` and restores tQ and identity directly.
Long distances retain the direct exponential, short distances retain uniformization and zero gives the exact identity.
Small signed mixtures trigger recomputation from nonnegative products without flooring probabilities.

The [archive, 30 files and plan](handoff-linux-20261225.md#audit-and-limits) matched their recorded hashes.
[Independent pruning](protein-transition-speed-20261226.md#independent-fixed-tree-checks) used all 768 columns and each fit's Q, frequencies, rates and weights.
Cells give independent minus fitted log likelihood in nats, uniformization first and NumPy `eigh` second.

| Model and charges | Mosaic | Skew |
| --- | ---: | ---: |
| Original LG+R4 18 | −1.531e−6 / −1.539e−6 | −1.205e−6 / −1.213e−6 |
| Adopted LG+R4 18 | +9.313e−9 / +1.863e−9 | −9.313e−10 / −8.382e−9 |
| Adopted LG+R4 24 | +9.313e−10 / −7.451e−9 | +9.313e−10 / −6.519e−9 |
| Adopted WAG+R4 18 | +3.725e−9 / +4.657e−9 | +9.313e−10 / +1.863e−9 |

All 10/10 probes exited 0 with incomplete fits at their caps. LG used eight workers and pattern classes with
`model_fit_probe.cpp` arguments `alignment.fa start.nwk aa LIMIT 8 classes`.
Repeating both adopted 18-charge LG fits reproduced every non-timing field. A scratch WAG driver requested the same settings via the fitting API and used one worker without classes.
Fresh BEAGLE scores agreed within 1.863 × 10⁻⁹. They use the same transition code.

## Local safety checks

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 · CPU BEAGLE `615c8531` · Python 3.12.16 · NumPy 2.5.4

Use the [Release commands and CTest filters](protein-transition-speed-20261226.md#reproduction) with four jobs and a 1,500 s timeout.
Add `parallel_spr`, `dtlx_cache_failure`, `positive_recipients`, `tree_transfer` and `reconciliation_reuse` to the native filter.

* Release passed 53/53 native checks in 212.52 s, 1/1 large workspace repeat with `AIOI_FIT_REUSE=1` and 9/9 reference-enabled checks (six Python oracles and three native tests).
* ASan/UBSan (`-DAIOI_ENABLE_SANITIZERS=ON`) passed the same 53/53 in 791.32 s.
* TSan (`-fsanitize=thread -gline-tables-only -fno-omit-frame-pointer`) passed 7/7 covering AA, exact edges, sequence preparation, specialization, branches, shared roots and 6,120 positive-transfer SPR comparisons.

All 123 focused executions passed without skips, timeouts or sanitizer reports. Each build matched the baseline count of 100 compiler warnings, including 51 signedness conversions and 23 shadowed names.
Release exercised ordered Apple packets. Sanitizer builds omit that dispatch. Race coverage is limited to the macOS paths exercised.

The expanded AA test caught a relative transition error in the original library. Release passed 25,959 AA and 36,240 exact edge checks covering LG and WAG near zero, switching points, ordinary branches, ambiguous tips, rare C→E scores, gradients, curvature and mixed packets.
The independent AA CLI oracle covered DL, DTL and DTLX with maximum error 7.11 × 10⁻¹⁵.

Parallel fills read a prepared basis and write separate rows. Retry storage belongs to one trial.
Packed retry resumes at the suspect lane. Category failure falls back to ordinary scoring.
[Allocation injections](protein-transition-speed-20261226.md#safety-checks) recovered identical scores and derivatives on 12/12 denials.
A 1 GiB budget avoided all retry allocations. Impossible zero-length mismatches retained log likelihood −∞.

### Transfer guards and deadlines

[Fixed controls](lg-matrix-stability-20261226.md#fixed-cli-controls-and-ranking) used eight threads, fixed root and branches, η = 0, one round and 2,400 s.
The positive control used D/T/L = 0.1/0.01/0.2. The wide LG shortcut still requires eligible zero-transfer scoring.
Medium ranking has separate gates. The short high-rate LG cap alone cannot test admission.

| X1 control | Runs | Evaluations each | Early LG targets | Adopted J |
| --- | ---: | ---: | ---: | ---: |
| X1-A LG, T = 0 | 1 original + 2 adopted | 1,619,997 | 1,561,463 | −4368839.401831 |
| X1-A LG, T = 0.01 | 2 original + 2 adopted | 1,619,997 | 0 | −4380627.891936 |
| X1-A LG, three isolated zero edges | 1 | 1,619,997 | 1,560,573 | −4369269.389088 |
| X1-A LG, zero and high rates | 1 | 39,997 | 0 | −4405388.929542 |
| X1-B GTR, high rates | 1 | 1,939,997 | 0 | −6990942.630231 |

At both transfer rates the patch preserved tree bytes, model, ledger and actions. ΔJ was −1.96 × 10⁻⁸ in each case.
Repeat scores and traces matched within each binary. All 78 counters matched at zero transfer.
At positive transfer, tree solves varied within both builds (48,864 and 49,221 original, 49,489 and 49,224 adopted).
Recipient calls moved in step. The other 76 counters matched.
[Dynamic SPR group assignment](../../src/reconciliation/undated.cpp) splits work between the main model and worker copies with [thread-local timing](../../src/numerics/timing.cpp).
These counts depend on scheduling. Raw unrooted Robinson–Foulds distances (RF) to truth/start were 120/2 for all fixed LG returns and 126/2 for GTR.

Two Mosaic [ML searches](protein-transition-speed-20261226.md#linux-comparison-to-run-separately) allowed 10¹² evaluations.
With 4.5 and 15 s limits, in-flight work extended search to 7.13 and 15.39 s for 1 and 19,846 charges.
Final verification added 22.07 and 17.42 s respectively.
All 12 controls returned feasible partials (exit 6), ten on evaluations and two on wall time.
Each passed schema checks and one final verification. Each emitted 1,005 warnings including 1,000 detection notices.
Independent uniformization on returned trees agreed within 2.24 × 10⁻⁸ nat overall and 4.66 × 10⁻⁹ for the adopted build. Long distances used halving and squaring.

Full integrated testing, the five-method comparison and status updates remain separate.

## Linux evidence from 26 December 2026 JST

The [Linux receipt](protein-transition-speed-adoption-20261226.json) matches all 200,853 supplied bytes.
SHA-256 is `90037258d356cbfd97829a84feb5a972c4780df7536519a9f6a4008507a85f94`.
I checked all 72 records, orders, limits, stops, RF entries and deltas. Maximum absolute final reconciliation difference was 7.28 × 10⁻¹¹.
The [handoff](handoff-linux-20261225.md) and [six endpoints](handoff-endpoints-20261226.md) cover earlier 0.1.62-dev snapshots. Revision labels changed separately.

Shirokane scheduled eight cores per job with GCC 13.2 Release and eight aioi threads. All runs used DTLX ML with LG+R4.
Hosts used Xeon 6966P-C except task 2 of `post/stablelg` on EPYC 9654.
A/B gives GNU time wall seconds through exit for baseline/candidate. ΔJ is B minus A in nats.
J adds sequence log likelihood and log summed reconciliation likelihood with zero prior.

### Simulated LG+R4 searches

`next/num26` (137320834, 0.1.62-dev) tested the first correction.
`post/stablelg` (137332584, 0.1.63-dev) tested the fast candidate against its own baseline.
Each array completed 8/8 tasks with one measured pair per row. Timings exclude five warm-up pairs per array, marked in parentheses.
Each had 2/26 normal stops on small continuous gain and 24/26 evaluation-limited partials. None failed, went missing or timed out.

| Task and evaluation cap | Order | First A/B s | Fast A/B s | ΔJ in both | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 X1-A 10¹² | BA | 4780.60/4878.40 | 5020.05/5064.77 | +0.056206 | 16 |
| 2 Mosaic 655,360 | (AB) BA | 163.45/205.35 | 309.89/294.24 | +11.480238 | 600 |
| 3 Skew 655,360 | (BA) AB | 161.54/180.83 | 139.87/145.55 | −9.667526 | 626 |
| 4 Mosaic 2,400,000 | (AB) BA | 461.96/504.59 | 354.15/385.57 | +0.00007031 | 576 |
| 5 Skew 2,400,000 | (BA) AB | 407.36/419.82 | 361.17/370.65 | +0.00000655 | 610 |
| 6 Mosaic 8,500,000 | AB | 1555.18/1697.82 | 1483.71/1499.75 | −0.000304 | 328 |
| 7 Skew 8,500,000 | BA | 1480.76/1466.07 | 1494.23/1458.29 | +0.000303 | 376 |
| 8 X1-A 2,400,000 | (AB) BA | 581.92/559.03 | 445.06/415.20 | −0.284960 | 32 |

All cases had 10,000 tips, 768 patterns and a 100,000-round ceiling.
Replay `runs.*.finished.*.first_commands` with fresh prefixes.
Task 1 allowed 25,400 s externally without an internal wall limit. A/B used 2,816,357,933/2,816,353,812 evaluations.
Tasks 2–8 allowed 7,200 s internal and 7,440 s external. Only task 8 fell one charge short.

Per arm, warm-ups reproduced the measured scores and trees. Across arrays the corresponding scores, tree hashes, models and search summaries agreed while trace hashes differed.
RF to truth stayed fixed and direct unrooted A–B RF was zero in 16/16 measured pairs.
The fast candidate took less wall time in 3/8 pairs. X1-A took 44.72 s longer at its normal stop despite gaining 0.0562 nat.

### Triphyophyllum LG+R4 searches

Array 137345293 (0.1.64-dev) ran 10/10 orthogroups once per condition in BA order without warm-up.
All 20/20 processes stopped normally after two small unrestricted SPR rounds. None were missing, failed, partial or timed out.
Limits were 10¹² evaluations, 100,000 rounds and 26,500 s external without an internal wall limit.
See `supplement.real.finished.*.command` for screened seeding, disabled NNI batching and `--spr-stop-gain 1`.

| OG | Tips | A/B s | ΔJ | A–B RF raw / zero edges collapsed |
| --- | ---: | ---: | ---: | ---: |
| 42 | 502 | 483.74/476.78 | −0.255704 | 2 / 0 |
| 38 | 524 | 2224.56/2350.22 | −5.32e−8 | 0 / 0 |
| 35 | 600 | 907.13/897.01 | +0.241672 | 646 / 10 |
| 67 | 401 | 518.29/509.65 | +0.426548 | 8 / 1 |
| 57 | 431 | 339.69/349.85 | −2.69e−7 | 0 / 0 |
| 68 | 400 | 384.64/385.03 | −0.000541 | 6 / 0 |
| 65 | 407 | 430.45/403.94 | +0.421933 | 20 / 7 |
| 56 | 434 | 834.35/808.12 | +2.69e−6 | 0 / 0 |
| 43 | 493 | 1220.03/1346.18 | +4.634709 | 122 / 75 |
| 50 | 457 | 833.04/801.64 | −0.002303 | 0 / 0 |

B was faster in 6/10 pairs. Median paired saving, 100 × (1 − median B/A), was 1.28% with a range of −10.34% to +6.16%.
Shared load, fixed order, single observations and different search work limit interpretation.
The independent DendroPy force-unrooted comparisons of the exact archived returns in `supplement.rf` found changed splits in 6/10 pairs, still 4/10 after collapsing zero-length internal edges.
On OG35 the distance fell from 646 to 10. With no known truth, RF measures disagreement between returns and cannot establish accuracy. A normal stop does not prove convergence.
