# DTLX root and η sharing trial

24 December 2026 JST · supplied feaf16bb · 0.1.61-dev · M4/M6
· AIOI_SPEC v0.3.0 RQ-04/05/08–12/16–18/20

**Keep this experimental.** Every ordered score, η, tie, omission and
charge matched. Full-pass wall changes were +4.2% for 10k DNA and -9.1%
for 10k protein. The fixed-η CLI results were mixed. The reduction
in recipient work does not establish an ordinary ML speedup.

[Isolated patch](../../benchmarks/streamed_spr/root_eta_share.patch) and
[ordered driver](../../benchmarks/streamed_spr/root_eta_share.cpp).
Production stays at the [adopted interval revision](interval-adoption-20261224.md).
The 130-file SHA-256 in the [ordinary inventory convention](ordinary-root-dispatch-20261223.md#build-and-provenance)
was `5857c7e3aedcfaf78a767a9dd69a9848bca7b38841c7484010c1fce003afaa3c` (A)
and `9988a7c04b521d997ebc243eafa8dd80478bb2a242516bc80d4d776e7b854c10` (B).

## What changes

* Positive-transfer directional search reuses the transfer-recipient mean
  of an immutable inside direction within one η column. Every join still
  solves the same equation. Ordered raw B and X1 inside F stay distinct.
  An outer rotation's temporary raw left input has no direction tag.
  On slot collision the left side uses scratch. Contiguous ranges give
  each join lane nearby operands and its own 256 slots. Tags are direction
  indices plus one, independent of released storage. Tables die with the
  column. The 8,191-edge join gate, optimized positive backend and unused
  workspace for one row per slot are required. At 1,999 species nodes
  the doubles occupy at most 4,093,952 bytes per lane. Windows, memory
  plans and CPU-limited callers bypass this reuse.
* The [adaptive grid](adaptive-root-screen-20261223.md), prefix cutoff,
  one-log-unit margin, start order, survivor set rule and Brent trials
  stay intact. A real wall deadline used to disable inner sharing.
  At least 900 s must still remain at the start of each shared refinement
  wave, or the clock must be uncapped. With 1–7 masked columns and eight
  lanes, assign one caller each and give spare lanes to the largest
  estimated work per worker, up to four per column. Earlier columns win
  ties. Work is approximated by edge count plus five times mask size.
  One selected edge needs about 5n joins on n tips, all edges about 33n.
  This estimate only schedules work. Existing expiry checks, joins on
  unwind, serial retry and whole-screen fallback remain.
* For fewer than two survivors per lane after a large positive screen,
  issue singleton fits. Keep the original pairs for longer scans.
  Publication still follows the native cursor and strict 1e−8 rule.
  Skips charge 32 plus distinct starts, survivors 32 plus their actual
  trials. The small screen keeps nine knots. No new omission, numerical
  approximation, model, rate or parameter substitution is introduced.
  The existing floating-point screen margin remains empirical.

## Reproduction

Use fresh scratch copies A and B and separate build directories. Work
offline with CMake 3.31.8, CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`, C++20 Release and eight
requested workers. Local host was shared macOS 27.0.1 arm64, AppleClang
21.0.0, no affinity. Python 3.12.16 handled fixture checks, orchestration
and development tests. Keep TMPDIR under scratch. Verify the supplied
`inputs.tar.gz` SHA-256
`32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8`.
Extract regular files and directories with Python tarfile's data filter.
All 28 extracted files matched the [inventory](spr-root-trials-20261223/inputs.sha256).
Use the original X1 trees and floored OG0000042 starts, retaining labels,
all sites, lengths and mappings. Detection is one. No saved round-entry
tree is used. The [saved high rate](matrix-linux-20261224.md#linux-optimizer-trace)
and T = η = 0 interval path remain untouched.

```sh
(cd "$B" && patch -p1 -F0 < "$P/benchmarks/streamed_spr/root_eta_share.patch")
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
# Repeat for each matching source S and build R.
cmake -S "$S" -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BE"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" --parallel 4 --output-on-failure
# Linux x86-64 with the core's ordered FP flag. On this Mac replace
# -ffp-contract=off with -DAIOI_ORDERED_APPLE_TRANSITION=1.
c++ -O3 -DNDEBUG -std=c++20 -pthread -ffp-contract=off \
  -I"$S/include" -I"$S/src/search" -I"$S/src/sequence" \
  "$P/benchmarks/streamed_spr/root_eta_share.cpp" "$R/libaioi_core.a" \
  -L"$R/lib" -lhmsbeagle -Wl,-rpath,"$R/lib" -o "$R/pass"
"$R/pass" --self-test
"$R/pass" "$DATA/large-x1-b-dna" dna 2400 > "$OUT/dna.tsv"
"$R/pass" "$DATA/large-x1-a-aa" aa 2400 > "$OUT/aa.tsv"
"$R/pass" "$DATA/floored-OG0000042-dna" dna 2400 > "$OUT/og-dna.tsv"
"$R/pass" "$DATA/floored-OG0000042-aa" aa 2400 > "$OUT/og-aa.tsv"
```

Use a distinct OUT per process. Compare TSV with `cmp` across arms and
repeats. Columns are one-based edge, charge, completion, η, sequence,
reconciliation, prior, ascertainment correction, MAD weight and joint
score at 17 significant digits. The driver uses the private production
pool with ordinary dispatch, scalar fallback, 2,000,000 trials, D = T = 0.1,
L = 0.2 and initial η = 0.35 for GTR+R4 or 0.45 for LG+R4. Optional
arguments after the datatype are wall seconds (zero disables), T, η,
edge limit, evaluation cap and D. A prefix can include speculative work.
Pass wall and process CPU cover setup through ordered collection and
teardown. Timing counters are enabled. Initial scoring uses 128-pattern
blocks and releases its workspace before timing. Process peak RSS includes
that scoring. The driver reports edge zero for an unchanged incumbent.

## Fixed-work CLI and Linux follow-up

Use the same original 10k inputs, the [big-fixed arguments](../../benchmarks/streamed_spr/large_freerate_20261219.json)
and a fresh OUT. The substitution arguments matched the two supplied
Linux plan examples exactly. This test isolates a single fixed positive-η
column through `infer`. It includes diagnostic timing and dense verification.
The CLI cap funds the initial score and all 19,997 roots. Expect exit 6
at the evaluation cap on the first NNI attempt. Validate the saved run
and compare scores, search ledger, rate state, search JSONL and tree
bytes. For Linux use the same eight assigned cores and host for a
warm-up pair and repeated alternating AB and BA pairs.

```sh
# Run once per arm and input with F=large-x1-b-dna or large-x1-a-aa.
"$PY" - "$P" "$R" "$DATA" "$F" "$OUT" <<'PY'
import json, pathlib, subprocess, sys
p, r, data, f, out = map(pathlib.Path, sys.argv[1:])
a = json.loads((p/'benchmarks/streamed_spr/large_freerate_20261219.json').read_text())
args = a['profiles']['big-fixed']['arguments'][str(f)]
rates = out/'rates.json'
rates.write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
eta = '.35' if args['--datatype'] == 'dna' else '.45'
cmd = [r/'aioi', 'infer', '--species-tree', data/f/'species.nwk',
       '--gene-tree', data/f/'start.nwk', '--alignment', data/f/'alignment.fa',
       '--mapping', data/f/'mapping.tsv', '--datatype', args['--datatype'],
       '--model', args['--model'], '--reconciliation', 'DTLX', '--threads', '8',
       '--seed', '0', '--root-search', 'all', '--root-support', 'off',
       '--traceback-mode', 'off', '--topology-moves', 'nni', '--nni-batching', 'off',
       '--branch-optimization', 'off', '--max-evaluations', '19998', '--max-rounds', '1',
       '--max-wall-seconds', '2400', '--profile-timing', out/'time.json',
       '--prefix', out/'run', '--parameter-mode', 'fixed', '--x-rate', 'fixed:'+eta,
       '--dtl-parameters', rates]
for k in ('--free-rate-rates','--free-rate-weights','--exchangeabilities','--frequencies'):
    if k in args:
        cmd.extend([k, args[k]])
rc = subprocess.run(cmd).returncode
j = json.loads((out/'run.run.json').read_text())
s = j['search']
assert rc == j['exit_code'] == 6 and s['stop_reason'] == 'max-evaluations'
assert s['evaluations'] == 19998 and s['root_candidates'] == 19997
PY
```

After Linux equivalence and timing checks, the separate ordinary ML test
uses those input, model-name, thread, seed and root options. Drop the DTL
file, fixed η, fitted substitution arguments and fixed-work controls.
Use a new prefix and timing file and the [ordinary settings](matrix-linux-20261224.md#ordinary-ml-in-progress).

```sh
--parameter-mode ml --x-rate auto --root-eta-profile on --sequence-seed off \
--branch-optimization on --topology-moves spr --spr-radius 0 \
--spr-staging radius4-adaptive --spr-batching on --nni-batching positive-start \
--max-rounds 100000 --max-evaluations 1000000000000 --max-wall-seconds 169200
```

Track the η-zero boundary separately from active free-η scans. Confirm
nonzero `root_eta_bound_scores` before attributing an ML difference to
screening. A shared wall ceiling allows unequal work and convergence.

## Paired root-pass timings

Fresh processes ran serially after builds and tests with a 2,400 s wall
budget. A is supplied production and B is the trial. The last two letters
give process order. Δ is 100 × (B/A − 1). Other work could share the host.

| Input | Wall s A / B | CPU s A / B | Screen s A / B | Peak bytes A / B | Wall Δ |
|---|---:|---:|---:|---:|---:|
| B DNA AB | 81.4336267081 / 84.8452723748 | 385.323183 / 395.051624 | 60.3331805 / 59.400955542 | 2767814656 / 3235250176 | +4.2% |
| A AA BA | 104.047737208 / 94.528072 | 395.700484 / 402.975247 | 72.835912083 / 60.269191917 | 3581493248 / 3480764416 | -9.1% |
| OG DNA BA | 6.60271595884 / 6.79264362529 | 22.936797 / 23.260914 | 0.086314417 / 0.07794275 | 423395328 / 350945280 | +2.9% |
| OG AA AB | 6.35750912502 / 6.45184854139 | 22.03939 / 22.191941 | 0.085977833 / 0.072681 | 530202624 / 578486272 | +1.5% |
| OG DNA AB | 6.08322958322 / 6.34622395784 | 21.041641 / 21.804967 | 0.085214125 / 0.114643334 | 334118912 / 285704192 | +4.3% |
| OG AA BA | 7.14946758328 / 5.82679016702 | 21.303976 / 20.91757 | 0.071387583 / 0.073306875 | 584024064 / 523862016 | -18.5% |

On DNA screen time fell 1.5% and the rest of the pass took
21.100 / 25.444 s. On AA screen time fell 17.3% and the remainder took
31.212 / 34.259 s. Process CPU changed +2.5% and +1.8%, peak RSS +16.9%
and -2.8%, respectively. The 502-tip controls keep the original schedule. Their variability and the single clean pair per large input
limit attribution. The column probe isolates direction reuse. The
refinement split and the singleton schedule were timed together.
On Linux compare B with and without just the singleton hunk in
`src/search/nni.cpp` before deciding on integration. In particular,
running eight fits at once can increase memory use and lose locality
between neighboring fits. Skipped large optima were not exhaustively
replayed. No ordinary ML convergence or RF claim follows.

## Fixed-η CLI results

These runs used the [fixed-work command](#fixed-work-cli-and-linux-follow-up)
with the normal fitted substitution controls, on the original starts.
All four returned the requested budget stop (6) with 19,998 evaluations,
19,997 roots, one unfunded topology attempt and one accepted root move.
Scores, search records, model, Q, reconciliation state, final verifier
difference, warnings, tree bytes and trace bytes matched within each pair.
All had empty stderr and the same 1,005 warnings including 1,000 complete
detection notices. An initial fixed-mode attempt with ML-only
`--sequence-seed off` was rejected (3). The corrected command omits it.

| Input | η | Sequence | Reconciliation | Joint | Joins | Recipient calls A / B |
|---|---:|---:|---:|---:|---:|---:|
| DNA | 0.35 | -6953360.083924282 | -37074.726162974825 | -6990434.810087257 | 422789 | 835612 / 506996 |
| AA | 0.45 | -4344173.56106321 | -37067.40391200177 | -4381240.964975212 | 422937 | 835872 / 507535 |

| Input | Process wall s A / B | CPU s A / B | Root scoring s A / B | Verification s A / B | Peak bytes A / B |
|---|---:|---:|---:|---:|---:|
| DNA BA | 37.137704875 / 38.967699500 | 56.635095 / 54.015230 | 9.262672333 / 7.505977375 | 24.446883667 / 24.785433750 | 3473309696 / 3578347520 |
| AA AB | 43.093371958 / 41.151312042 | 60.343283 / 60.057869 | 8.962063918 / 9.076021542 | 29.730334750 / 25.786214542 | 6057951232 / 5490966528 |

One process per arm per input. Python monotonic wall around the subprocess,
child user plus system CPU and Darwin peak RSS, with inclusive CLI phases
from the timing JSON. A sanitizer test ran alongside DNA and part of AA.
DNA root time fell 19.0% while process wall rose 4.9%. AA root time rose
1.3% while process wall fell 4.5%. Verification took longer than scoring.
These mixed results do not establish end-to-end speedup.

## Ordered results

All 43,998 measured row pairs matched byte for byte. Warm-up tables
also matched. A second check recomputed finite
objectives, counted charges, replayed incumbent replacement and compared
the ranking by decreasing joint then original edge ordinal. Ties below
count repeated finite scores after the first occurrence. The 10k
simulations have 1,000 species. The 502-tip controls have 24 species.

| Input | Sites | Workers | Rows | Physical samples | Skips | Finite | Ties | Charges |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| X1 B DNA | 1536 | 8 | 19997 | 326098 | 19986 | 11 | 0 | 739977 |
| X1 A AA | 768 | 8 | 19997 | 320211 | 19988 | 9 | 0 | 739970 |
| OG42 DNA | 1503 | 4 | 1001 | 9009 | 2 | 999 | 159 | 23687 |
| OG42 AA | 501 | 4 | 1001 | 9009 | 0 | 1001 | 160 | 23499 |

| Input | Edge | η | Sequence | Reconciliation | Joint |
|---|---:|---:|---:|---:|---:|
| X1 B DNA | 2 | 0.47348309067933569 | -7061479.9863519231 | -37053.886448105441 | -7098533.8728000289 |
| X1 A AA | 2 | 0.53291591253345316 | -4352976.75241365 | -37058.179293302179 | -4390034.9317069519 |
| OG42 DNA | 424 | 0.30174950721713978 | -166062.88482459102 | -2776.5251272758137 | -168839.40995186684 |
| OG42 AA | 424 | 0.30175019858529772 | -80424.734209328424 | -2776.5251272756605 | -83201.259336604082 |

| TSV | SHA-256 |
|---|---|
| X1 B DNA | `88e035c1c904ab1c0ccb3662f289a32f58ea531072f43e3f3749121cbf1ea78f` |
| X1 A AA | `f2b9c817807a465bd996b9ee0489bc4d4a0fbf61e605d2b85a14d547e5f8ac59` |
| OG42 DNA | `39cc291f01f17755dbbb9b234a7e1e40229c05a69a3bfcc8b55e89fc03c94fa0` |
| OG42 AA | `23892c4e495ed2b31ac5ae23cfad71404e4adafbb28068d70d4dae4c479b9f7b` |

### Warm-ups and controls

The four warm-up pairs overlapped builds or tests with different loads.
They are excluded from performance comparisons. The last two rows are
separate X1 B DNA prefix checks in BA order during sanitizer validation.
Use `dna 2400 0 0 8` for T = 0 and positive loss, or
`dna 899 .1 .35 2` below the screen's wall gate.

| Input | Wall s A / B | CPU s A / B | Screen s A / B | Peak bytes A / B | Wall Δ |
|---|---:|---:|---:|---:|---:|
| B DNA | 114.497999083 / 238.296953541 | 398.686592 / 406.355031 | 83.963722667 / 155.054570709 | 2799960064 / 2917761024 | +108.1% |
| A AA | 109.437742792 / 165.307257584 | 401.598035 / 398.880323 | 75.675415417 / 116.671226583 | 3583623168 / 3291643904 | +51.1% |
| OG DNA | 12.5294134161 / 7.90228079213 | 23.155107 / 22.720728 | 0.201020167 / 0.124412333 | 466321408 / 434913280 | -36.9% |
| OG AA | 9.11312470818 / 8.05273458315 | 22.338483 / 21.76255 | 0.128804834 / 0.093800125 | 501055488 / 482115584 | -11.6% |
| T = 0 | 1.39960754197 / 1.20307945786 | 3.44594 / 3.371442 | 0.003773334 / 0.003205709 | 809828352 / 791904256 | -14.0% |
| 899 s | 52.6311485842 / 48.3844404998 | 256.607829 / 232.96746 | 0 / 0 | 1681440768 / 1812938752 | -8.1% |

No grid samples in either prefix. The eight T = 0 edges charged 96
and chose edge 2, η 0.47234838872041096, R −35717.90714174688,
joint −7097197.89349367. The two positive T edges charged 26 and chose
the same edge, η and scores as the full DNA pass. Each matched exactly
between arms. These short runs include speculative fits and give no
estimate of full boundary performance. At 0.000001 s on OG42 DNA both
drivers rejected a partial pass with status 1 and zero TSV bytes.

### Isolation and discarded work

A scratch probe constructed the X1 B DNA trees, mapping and DTL backend
as above and timed only `search_positive_root_likelihoods(roots,.35,4)`
with the 2,400 s clock and timing counters. All nine full columns matched
byte for byte at 17 digits, one score per line, SHA-256
`0574f543312ceeb0561f3d9fd9ced6b6fe566788669712dfe67576c1b055d41e`.
The single-column test omits sequence work and the η scheduler.

The original column had 329,919 joins and 659,934 recipient calls.
B retained all joins and used 331,318 calls. Against the original, a
1,024-slot ordered raw-pair cache saved just 187 joins, a newest-ready
queue variant 27, a within-batch table 44 and a selective queue variant
122. These exploratory variants also changed projection reuse. I dropped
all four raw caches and retained the original ready order. The earlier
raw-cache CLI pilot gave the same DNA result but root time rose from
6.573442625 to 8.558646958 s during concurrent testing.

| DNA column | Wall s | CPU s | Peak bytes |
|---|---:|---:|---:|
| Original pilot | 12.6433676663 | 24.127581 | 257982464 |
| Raw cache | 11.30075025 | 22.100638 | 299712512 |
| Newest ready | 11.6098092077 | 24.053822 | 294240256 |
| Within batch | 10.5729101249 | 22.002369 | 274923520 |
| Selective queue | 16.5345602911 | 25.368642 | 294387712 |
| B1 | 10.8515963326 | 21.664151 | 275054592 |
| A1 | 12.4967385838 | 20.29935 | 259506176 |
| A2 | 11.5986225419 | 21.176785 | 258736128 |
| B2 | 11.235827792 | 19.661182 | 275431424 |

The two final pairs overlapped one sanitizer test. Both saved wall
time and increased RSS. CPU changed in opposite directions. The pilot
times include differing background loads.

## Verification

* Patch SHA-256 `2a4e26f9d72443781d85b713fcbfdec7d87d91886dcb08bb3ecdfbf196eb305a`.
  Eight zero-fuzz hunks, 78 additions and 23 deletions in four files.
  A separate reverse application restored all three source and test trees byte for byte.
  Driver SHA-256 `1165084de1136e9a17c27188c053b5883608084cb3f876795630bad4dd67cc21`.
  Both self-tests checked 141 synthetic edges against scalar fits with
  132 omissions, 1,410 charges and `violations=0`.
* Native A passed 86/86 in 260.90 s serially and B passed 86/86 in
  162.74 s with four test jobs. These durations serve only as checks.
  Two earlier full B suites each failed one allocation expectation in
  `inside_reuse_correctness`. The first expected the old 3/2/3 division
  for masks 1/1/2. The new loads 9/9/14 yield 2/2/4. A seven-column
  case then exposed a test assumption that only the first caller could
  signal sharing. The test now checks every assigned width, including
  1/1/1/1/1/1/2, and the sharing flag against all lanes. Checks include
  serial retry, double failure, CPU and wall exclusions, memory plans,
  signed zero, direct uncached and four-worker masked tables.
* Installation and version contract passed with one existing CMake
  CMP0054 developer warning. The first standalone invocation wrote its
  version-contract fixture under the project. I moved that directory to
  scratch and reran the contract there. Both initial full builds emitted 102
  compiler warnings each. The incremental production rebuild emitted
  19, all from existing code. Driver builds were clean. All 21 preserved
  manifest entries matched. Reconfigure B after the native check as
  below with the supplied development modules on PYTHONPATH and bytecode
  writes disabled. All 116 benchmark-enabled and reference CTests
  passed in 115.53 s. Cache protocol tests use fixtures. The standing
  comparison, Linux jobs and status updates belong to integration.
* ASan and UBSan passed 3/3 in 487.42 s with no sanitizer reports.
  The 102 compiler warnings matched the baseline count.

```sh
cmake --install "$R" --prefix "$SCRATCH/install"
(cd "$SCRATCH" && cmake -DAIOI_EXECUTABLE="$SCRATCH/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$B/tests/integration/version_contract.cmake")
cmake -S "$B" -B "$R" -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" --parallel 4 --output-on-failure
cmake -S "$B" -B "$U" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
  -DAIOI_BEAGLE_SOURCE_DIR="$BE" -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$U" --parallel 4 --target aioi_inside_reuse_tests \
  aioi_directional_root_tests aioi_root_stream_tests
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  ctest --test-dir "$U" --parallel 3 --output-on-failure \
  -R '^(inside_reuse_correctness|directional_root_correctness|root_stream_correctness)$'
```
