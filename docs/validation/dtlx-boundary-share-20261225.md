# DTLX boundary handoff · 25 December 2026 JST

aioi 0.1.61-dev · snapshot `08c625a9` · prior production `fc6f4930`

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3, 6, 8, 10–13, 16 · RQ-06, RQ-09–12, RQ-16–18, RQ-20

**Keep the [patch](../../benchmarks/streamed_spr/dtlx_boundary_share.patch)
experimental.** The `.4` share reached main search in 1/2 measured 90 s runs.
Both measured trials returned lower likelihoods than the default. No joint
refit began in the main stage. The [Linux hour controls](complex-linux-20261225.md#one-hour-ml-controls)
stayed at η = 0 on all four inputs. Their 10¹² evaluation cap allowed
750 billion trials at the boundary.

## Usage

Add `--max-wall-seconds 3600 --dtlx-boundary-wall-fraction .4` to
`infer --reconciliation DTLX --parameter-mode ml --x-rate auto`.
The target is 1,440 s from analysis entry, including setup. Use `.7` for
2,520 s. The fraction must be finite and strictly between zero and one.
The trial requires root η profiling, ≥200 search evaluations after guide
work and no conversion search. The `auto-copy` alias works.

* The first score establishes a checkpoint. Existing polls cover warmup,
  fits, root and SPR scans and boundary seeds. The `dtlx-boundary-wall-fraction`
  stop ends only the boundary. CPU, wall and work limits stay shared.
  Global clocks take priority. Progress shows global time left. In-flight work can overrun.
* On a timed handoff, `dtlx_handoff_eta` profiles the committed root
  before another warmup, preserving the likelihood, D/T/L, lengths, penalties
  and MSC guidance. A winning screened-seed profile takes precedence.
  An incomplete handoff profile never replaces the incumbent. A positive
  gain above 10⁻⁸ requires a charged full-tree check. Independent final
  verification remains outside search.
* Read `dtlx_boundary_wall` for the deadline, elapsed seconds, `reached`,
  boundary work and score, and `main_started`. Its optional `profile`
  separates positive η trials, completion, best score and acceptance.
  `main_fits_started` and `main_fits_completed` count joint optimizer
  calls in `dtlx_main`. If time runs out earlier, `dtlx_initialization`
  can be null. A completed profile can set `x1_diagnostics.eta_estimated`.
  It does not establish joint convergence. Check `search.stop_reason`
  and the exit code.

## Local measurements

A is pristine and B includes the patch. Fresh sequential processes ran on shared
macOS 27.0.1 arm64 with 12 logical CPUs. One-minute load fell from 224
to 19 during the series. Wall spans launch through exit. Python used a monotonic clock
and `wait4` for user plus system CPU and peak MiB. J is verified joint
log likelihood. RF counts differing nontrivial unrooted splits against truth.
Warmups enter checks only. Percentage changes use median paired wall ratios.

### Mosaic DNA · 10,000 tips · GTR+R4 · eight threads

All runs hit the wall with a 10¹² evaluation ceiling and returned exit 6
with RF 602. A stayed at η = 0. B used `.4` for the 90 s pairs. The
35 s `.7` interruption check ran once separately. The work columns give
boundary, profile including check, and main evaluations.

| Run | Wall s | CPU s | MiB | Boundary | Profile | Main | Returned η | J |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B .7 | 51.26 | 26.20 | 3343 | 55,709 | 3 | 0 | 0 | -6,422,870.113 |
| warm A | 104.18 | 70.80 | 2680 | 422,274 | 0 | 0 | 0 | -5,063,679.906 |
| warm B | 111.62 | 65.95 | 3360 | 155,617 | 15 | 0 | 0 | -6,059,874.115 |
| 1A | 102.55 | 98.43 | 3159 | 423,544 | 0 | 0 | 0 | -5,040,431.188 |
| 1B | 146.36 | 132.28 | 3349 | 200,757 | 20 | 39,334 | 0.043887 | -5,876,800.115 |
| 2B | 109.29 | 68.53 | 2802 | 211,580 | 15 | 0 | 0 | -5,842,662.443 |
| 2A | 95.46 | 200.39 | 3434 | 776,245 | 0 | 0 | 0 | -4,941,320.528 |

Both measured B runs handed off at 36.001 s. T stayed at 0.1.
In 1B, 19 η trials and one check gained 604.322 on the boundary tree.
Main search reached branch optimization. A gained much more on sequence
likelihood, finishing 836,369 and 901,342 log units ahead on J. Load
varied sharply across arms. In 1B independent verification added 37.76 s.
In 2B the last trial took search to 95.098 s. The partial profile
found a higher score near η = .04467 but kept the boundary state.
Median paired process wall rose 28.61%. Equal search ceilings left
consumed time and work unequal. Warm B and the `.7` check both
tested positive η and retained zero on interruption. The `.7` check handed
off at 24.562 s and kept J despite a higher unconfirmed score at η = .2.

### Fixed work and completed controls

Skew AA used 10,000 tips, LG+R4, eight threads, 20,000 evaluations,
1,300 s and no fraction. Order was AB warmup then AB and BA.
The 16-tip JC control ran ABNE warmup then ABNE, ENBA and BANE. B omitted
the flag, N used a nonbinding `.7` and E forced handoff with `1e-15`.
Entries give measured medians and largest measured peak.

| Case | Wall s | CPU s | MiB | Change vs A | Evaluations | J |
|---|---:|---:|---:|---:|---:|---:|
| AA A | 16.702 | 31.502 | 5569.88 | — | 20,000 | -5,276,957.595891 |
| AA B | 16.330 | 30.483 | 5561.97 | -2.23% | 20,000 | -5,276,957.595891 |
| JC A | 0.317 | 0.099 | 7.78 | — | 25,953 | -335.305887 |
| JC B | 0.392 | 0.110 | 7.81 | +23.65% | 25,953 | -335.305887 |
| JC N | 0.258 | 0.097 | 7.83 | -18.80% | 25,953 | -335.305887 |
| JC E | 0.644 | 0.182 | 8.22 | +98.77% | 37,874 | -335.624297 |

All six AA runs charged 14,999 boundary and 5,001 main evaluations,
stopping at the evaluation limit with RF 626.
All 16 JC runs finished terminal NNI and exited 0. Within each fixture
A and B matched exactly on scores, fitted model, tree with lengths, trace,
ledger and verification. N also matched A. E accepted η = 1, completed
two main fits, ran the positive restart and returned η = 0 on a different
tree. Its J was 0.3184 lower than A at η ≈ .07009. Short timings on a
busy host cannot resolve overhead.

Across all 29 runs stdout matched the receipts. Score sums checked out.
Progress and stage charges matched the totals including terminal work.
Each tree passed one independent final verification. The largest absolute
reconciliation discrepancy was 1.82 × 10⁻¹¹.
Receipts contained 13,189 warnings, mostly complete detection notices.

A separate replay used pristine `evaluate --parameter-mode fixed` on the
returned Newick, D/T/L, fixed η and reported substitution parameters.
Sequence, reconciliation and J matched exactly for 1B and warmup JC A
and E. The .7 interruption differed by 9.32 × 10⁻¹⁰ or less.

## Verification and remaining work

* SHA-256 `a11356cff4ebec2fd06e88a41a89f1cfa83ec26c7a5401158c36b49b50910f0d`.
  Checked both coordinates of all 38 zero-context hunks across seven files.
  Applying with zero fuzz reproduced all 227 scratch files in the three source trees.
  All 21 specification bundle hashes passed.
* Each native Release build passed **86/86** CTests with the same 102
  compiler warnings, mostly conversions and shadowing. Trial install,
  resources and installed version checks passed with one existing CMP0054
  developer warning. Binary SHA-256 prefixes were `92ed1381e8fe` and
  `58f93538ae1c`.
* Fake clocks covered simultaneous limits, branch and SPR interruption
  and expiry after a fit. CLI tests covered parsing, gain, penalized
  rejection, billing and terminal NNI. A CMake variable initially collided
  with the literal `complete`. Renaming it fixed the assertion.
  Extra checks included MAD, MSC, memory, dated scoring, CPU and round
  limits and an unscored stop. MSC guidance rejected two species and
  worked on the four-species fixture.
* Reconfiguring B with `AIOI_ENABLE_REFERENCE_TESTS=ON` preserved its
  binary. All 20 additional `_reference$` CTests ran with Python 3.12.16
  and NumPy 2.3.5. **7 passed**, including exact X1. **13 failed** on
  missing imports, nine on `jsonschema` and four on SciPy. One Linux
  collector subtest skipped on macOS. Rerun with the offline
  [CI dependencies](../../reference/requirements-ci.txt).
* No sanitizer, cluster or production integration run here. Remaining
  work includes matched GCC 13 Linux hour runs at default, `.4`
  and `.7`, likelihood and RF checks, the standing five-method comparison
  and integrated documentation.

## Replay

Use fresh A and B copies and a separate `BUILD` for each `SRC`. Set `PATCH` to the
absolute patch path. Apply only to B. Set `BEAGLE` to the offline source at
`615c85312953c7febffc0d79b213d060e5302412`. Use AppleClang 21.0.0,
CMake 3.31.8 and native arm64 Release dispatch.

```sh
patch -p1 -F0 -d "$B" -i "$PATCH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure --no-tests=error
```

Use the [newhour command](complex-linux-20261225.md#reproduction) in fresh
directories, changing only the binary, input paths, limits and stated option.
[Input archive](complex-inputs-20261225.md) SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Only the five named regular files per complex case were extracted. Gap counts
matched all four inputs. The small control uses the following command with
`D=tests/fixtures/seed_eta` and the indicated optional fraction.

```sh
"$BIN" infer --species-tree "$D/species.nwk" --gene-tree "$D/start.nwk" \
  --mapping "$D/mapping.tsv" --alignment "$D/gain.fa" --model JC --datatype dna \
  --reconciliation DTLX --parameter-mode ml --x-rate auto --root-support off \
  --root-search all --sequence-seed off --max-wall-seconds 60 --max-rounds 100 \
  --max-evaluations 2000000 --prefix ml/aioi --progress-log ml/progress.jsonl \
  --profile-timing ml/timing.json
```
