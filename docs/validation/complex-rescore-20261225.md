# Exact candidate root scans at η = 0 and positive transfer

25 December 2026 JST · 38265562 · aioi 0.1.61-dev · M4/M6
AIOI_SPEC v0.3.0 §§8, 12–13 · RQ-04/05/09–12/16–18/20

The [isolated patch](../../benchmarks/streamed_spr/complex_rescore.patch)
sped up four full scans including rechecks **1.94× on mosaic and 2.32×
on skew** by median wall time. All 959,856 measured scores per build
matched bytewise. Peak RSS rose by 253–270 MiB. Production is unchanged.

## Diagnosis and change

The one-hour Xeon jobs 137130645.1–4 spent 669.71 and 708.45 s on DNA
root scoring and 142.00 and 125.44 s on AA. Despite zero root moves,
the DNA counts imply about 485 and 547 scans over 44 and 45 rounds.

During the ML DTLX boundary stage, `profile_root_eta` is off.
After the incumbent scan, `search_joint` can select eight joint, four
sequence, four reconciliation and four exploratory indices. Each distinct
selection gets its own `candidate_root_refinement` before two local branch
sweeps. These trees can differ even when none wins. The separate
`candidate_rescoring` pass follows parameter updates.

* Keep all 19,997 root joins. A fresh table also computes 29,994 internal
  directions. Each can feed two joins and a root. Compute its recipient
  means once in the existing scalar order.
* Share normalized rows, scales, copy counts and projections within one
  fixed-rate shortlist. Keys start at mapped species and preserve child
  order. Missing tokens block reuse above uncached children. Release
  transient rows at last use. Count the 384 MiB retained-row target
  within the 1 GiB table allowance.
* Batch 256 joins on up to eight lanes, previously 32 on four. Require
  full eligible default-cache tables, eight requested threads, nearest
  rounding, 511–2,047 species nodes, at least 8,191 edges and no CPU or
  memory limit. Keep cursor order, charges, ordinary rechecks at or above
  leader minus 1e-6, the 1e-8 improvement rule, fallback and commit.
  Discard interrupted tables. Incumbent scans, positive η, zero transfer,
  fitting and branch kernels retain their paths.

## Fixed work

A includes the first root change. B adds only this trial. The four folders
share two sets of trees and mappings across DNA and AA. Archive SHA-256
matched `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.

A scratch C++20 driver used zero-based `SprCandidates(start,4)` positions
0, 49157, 98314 and 147471 on 10,000 tips and 1,000 species. Use complete
detection, uniform origin, ascertainment on, D = 0.1, L = 0.2 and the
reported DNA transfer values. Initialize leaders by ordinary evaluation
and omit the constant sequence term. A calls `search_root_likelihoods(roots,8,{},aa)`.
B calls `refinement_root_likelihoods(roots,8)` on one new
`positive_nni_worker()` per process. Include setup, cursor and teardown.

After a two-placement warmup per arm and folder, alternate AB and BA
for three pairs per folder. Times are medians over six processes per arm
and shape. Other tests and searches shared the host.

| Shape and T | Loop wall s A / B | Table s A / B | CPU s A / B | Max RSS MiB A / B |
|---|---|---|---|---|
| Mosaic 0.0088 | 20.18 / 10.41 | 15.99 / 6.29 | 22.90 / 14.79 | 345 / 615 |
| Skew 0.0000831 | 15.64 / 6.74 | 14.99 / 6.24 | 20.40 / 12.52 | 331 / 584 |

Paired wall ratios ranged from 1.89 to 2.11× and 2.05 to 3.09×.
All rechecks (84 and 52 per process) and winners matched with zero moves.
Over four tables, 199,964 joins fell to 166,443 and 167,575.
Recipient calls fell from 400,216 to 87,623 and 88,755.

## Verification

* One `search_joint` NNI round on 4,097 tips, 256 species, eight random
  DNA sites, fixed GTR+R4 and T = 0.0088 took 6.51 → 4.06 s wall,
  6.54 → 3.85 CPU s and 175 → 436 MiB peak RSS after an AB warmup and
  ABBA BAAB repeats. Both charged 475,074 evaluations, visited 81,910
  roots and accepted the same NNI. Trees with lengths, traces, scores
  and counts matched at caps 280849, 280850, 300000, 346814 and 2000000.
  The first two straddle the first fully funded refinement table.
* The eight-thread `long/complex/plan.json` commands changed only binary
  and output paths. All eight reported exit 6 at 655,360 evaluations before
  any root scan. GTR+R4 (1,536 patterns) and LG+R4 (768) pairs matched
  trees, traces, models, scores, budgets, counters, phase calls and 1,005
  advisories per run. Baseline `time -l` exited 1 on a sandboxed clock
  query. CLI stdout matched each saved report. Benchmarks used independent
  native clocks and resource usage.
* Another 65,592 scores matched bitwise under varied detection and rates,
  including 16,398 impossible placements and 12 leader improvements.
  Twelve cold and warm allocation faults gave empty tables and exact retries.

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8 and BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Apply only to B in fresh copies.

```sh
patch -d "$S" -p1 -F0 -i "$PATCH"
cmake -S "$S" -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$R" --parallel 4
ctest --test-dir "$R" --output-on-failure
```

Both passed 86/86 native tests with 102 identical compiler warnings.
Zero-fuzz reapplication reproduced B exactly. All 21 specification hashes
matched. A separate Python 3.12.16 reference build passed model transfer
and 4,280 exact X1 checks. ASan and UBSan passed inside reuse, root stream
and directional root tests, including 10,000 move and rollback sequences.

Binding deadlines can change completed work. Hour-long ML speed remains
unmeasured locally. The parent handles matched runs, cluster integration,
the five-method comparison and implementation status.
