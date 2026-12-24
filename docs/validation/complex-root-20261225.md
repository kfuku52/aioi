# Zero-transfer X1 root profiles with positive loss

25 December 2026 JST · 2db9fa93 · aioi 0.1.61-dev · M4/M6
AIOI_SPEC v0.3.0 §3.4, §6.3 · RQ-04/05/09/10/12/16–18/20

The [isolated patch](../../benchmarks/streamed_spr/complex_root.patch)
reduced median wall time **5.76× for DNA and 5.80× for protein** on
256-edge prefixes with identical ordered output. No production edits.

## Diagnosis and method

The supplied Shirokane jobs 137094897.2 and .4 took about 1,250–1,400 s
at T = 0, L = 0.2 for 19,997 roots. The roughly 82 s positive-T path
can screen roots. The triangular backend already uses compact ancestor
rows, but neither that screen nor the lossless support test applies
here. Every root gets a full adaptive fit.

On DNA root 1, a single-lane probe at η = 0.5 after 0.35, 0 and 0.2
counted 29,211 raw joins, 35,714 LRU evictions, 17,742 directional
evictions and zero directional hits. The zero endpoint cuts the inside
limit from 39,998 entries to 4,096. Even fresh positive trials churn
through the same count merges, rotations and cache records.

* Build one postorder program per funded root. Index ordered raw B pairs
  separately from mapped F clades. Precompute LCAs and compact factorial
  corrections including virtual pairs. Restore leaf scales and add each
  correction after the two child scales in their original order.
* Above a pair's LCA both supports occupy the same child, so the two
  speciation products vanish. Keep the split at the LCA, triangular solve,
  residual, normalization, ordered X1 mixture, latent-child denominators,
  origin and ascertainment. Reuse constant rows and completed endpoints.
  The DNA probe now takes 24,626 joins at 0.5.
* Only existing large eight-lane profiles with zero transfer, positive
  loss, default caches and nearest rounding qualify. Keep the CPU and
  memory exclusions, 16,383–32,767 gene nodes and 511–2,047 species nodes.
  Budget plan storage against 64 MiB per lane less retained inside
  charges. Rejected plans and construction allocation failures use the
  original evaluator. A cursor advance invalidates the plan.
* Repeated mapped clades can arrive in different orders. Check cache
  turnover and require the positive traversal or the interval between
  reordered copies to fit. Include grandchildren delayed by a cached
  left child. A distant repeat can require a separate scalar zero endpoint.
  Repetitive or deep inputs may retain scalar profiling.
* The original optimizer still polls and charges every start, hint,
  endpoint and Brent trial. Priors, lookahead, ordered consumption,
  tie policy and scalar tails stay intact. A binding deadline can change
  how many roots finish. No new screen or approximation.

## Ordered prefixes

A is the snapshot and B the patch. Both inputs have 10,000 tips and
1,000 species. Use complete detection, D = 0.1, T = 0, L = 0.2, free η,
2,400 s and 2,000,000 trials. Each fresh process uses the unchanged
[driver](../../benchmarks/streamed_spr/root_eta_share.cpp). Discard a
64-edge AB warm-up per input. Times include pool setup, lookahead and
teardown. RSS also includes initial scoring. Other work including
sanitizer tests shared this Mac, so wall ratios are noisy.

| Input | Pair | Wall s A / B | CPU s A / B | Peak RSS MiB A / B |
|---|---|---:|---:|---:|
| DNA | AB | 62.004 / 8.889 | 105.646 / 16.703 | 767 / 736 |
| DNA | BA | 45.209 / 9.713 | 102.342 / 16.898 | 788 / 749 |
| Protein | AB | 33.230 / 6.663 | 101.737 / 17.833 | 1510 / 1598 |
| Protein | BA | 50.098 / 7.714 | 106.964 / 17.232 | 1611 / 1568 |

Median CPU fell 83.8% and 83.2%. RSS moved in both directions.
Warm-ups and measured TSVs matched byte for byte at equal row counts.
All 256 rows were pooled on eight workers, with zero grid samples,
skips or violations. Replaying the strict improvement test chose edge 2
in both prefixes.

* DNA (1,536 sites, GTR+R4, start η = 0.35) charged 3,328 trials, η 0.47234838872041096, joint −7097197.89349367.
  TSV SHA-256 `aacd266e2f0fd166983c6c385ed3d0d8dc541170dc3e0be3f2a128db0a68724a`.
* Protein (768 sites, LG+R4, start η = 0.45) charged 3,743 trials, η 0.53233859477851919, joint −4388697.3004508996.
  TSV SHA-256 `4332d45682ded35138168d5d3c0c1424de47eddc1ce10523362dce2888da6b9d`.

## Additional checks

* A separate probe requested the first 256 roots, every 2,000th and
  the last. Both inputs admitted 266/266. At every 32nd prefix row
  starting at 1 and the ten later roots, 198/198 trials per input matched
  scalar unconditional, correction and corrected scores exactly.
* For a local stress case, swap DNA tips at zero-based traversal positions
  i and i + 5,000 for i = 0, 31, … below 5,000. Recursively split off
  ceil(n/7) tips above ten tips and floor(n/2) otherwise, lengths 0.075.
  Counting accesses between repeats raised admission from 0 to 257/266.
  All 99 sampled accelerated trials matched. One 64-edge pair matched
  with 1,152 charges, wall 17.34/2.59 s, CPU 39.59/6.16 s and peak RSS
  695/751 MiB. This synthetic stress case differs from the cluster trees.
* DNA with a 256-trial cap gave eight pooled and eight scalar rows, 208 charges.
  Signed −0 transfer, initial η = 0 and uncapped wall gave 16 pooled rows,
  192 charges. Both TSVs matched. Both arms returned exit 1, `Partial pass`
  and empty TSVs at 100 trials for 16 rows and at 0.01 s for 64 rows.
* The extra DNA positive control hit its 100 s cap on A under load.
  Repeating both at the same cap and T = 0.1 matched all four rows
  and 52 charges with the grid disabled by the short wall budget.
* Release passed 86/86 in 216.78 s, including 92,506 inside reuse checks.
  Both self-tests matched at 141 roots. The independent development
  `x1_exact_reference` passed 4,280 rational checks through six leaves.
* ASan and UBSan passed 3/3 in 613.95 s. Use a separate Release build
  with `AIOI_ENABLE_SANITIZERS=ON` and `CMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`.
  Run CTest with `-R '^(inside_reuse|root_stream|directional_root)_correctness$'`
  and three test workers. No skips or sanitizer reports.
* No new compiler warnings. Clean builds emitted 102 existing warnings
  and the final core rebuild repeated six. Restoring the omitted snapshot
  THIRD_PARTY_NOTICES in scratch fixed the first install attempt.
  Installation and installed `aioi resources` passed.

## Reproduction

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, CMake/CTest 3.31.8,
Python 3.12.16, CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412.
In a fresh copy apply `patch -p1 -F0 < "$P/benchmarks/streamed_spr/complex_root.patch"`.
All 226 files under src, include and tests matched the trial copy,
with five changed paths. All 21 preserved hashes matched.
Patch SHA-256 `24f7e6a3ce56aaaedc45bdbf782f3f05c6ae2fcb9dc22530625a9db74dbf89d8`.

Archive SHA-256 `32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8`.
Extract only regular alignment.fa, species.nwk, mapping.tsv and start.nwk
files from the two directories below. All eight matched the
[inventory](spr-root-trials-20261223/inputs.sha256). Use snapshot P,
matched source S and build R, pinned BEAGLE path BE and separate output O.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
cmake -S "$S" -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BE"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" --parallel 4 --output-on-failure --no-tests=error
c++ -O3 -DNDEBUG -std=c++20 -pthread -DAIOI_ORDERED_APPLE_TRANSITION=1 \
  -I"$S/include" -I"$S/src/search" -I"$S/src/sequence" \
  "$P/benchmarks/streamed_spr/root_eta_share.cpp" "$R/libaioi_core.a" \
  -L"$R/lib" -lhmsbeagle -Wl,-rpath,"$R/lib" -o "$R/pass"
"$R/pass" --self-test
"$R/pass" "$DATA/large-x1-b-dna" dna 2400 0 .35 256 >"$O/dna.tsv"
"$R/pass" "$DATA/large-x1-a-aa" aa 2400 0 .45 256 >"$O/aa.tsv"
```

Parent follow-up covers the new cluster inputs, complete scans, integration,
the standing five-method comparison and implementation status. These
local prefixes do not establish full-pass or end-to-end inference speed.
