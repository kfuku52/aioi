# Positive-transfer η profiling at the timed DTLX handoff

25 December 2026 JST · snapshot `50fe0158` · aioi 0.1.62-dev · M1/M4/M6
[AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3–4, 6, 8, 12–13, 15–16 · RQ-04–06, RQ-09–12, RQ-16–18, RQ-20

[Standalone patch](../../benchmarks/streamed_spr/transfer_handoff_eta.patch) · SHA-256
`0a08b8959b9d5085a137c147c7a73fac6ca41f1c68e511b22367c4a1719cc725`

**Profile wall time fell in 8/8 pairs.** Median paired savings were
89.54% wall and 37.78% process CPU. Peak RSS rose by 0.51–0.60 GiB per
pair. All recorded replay results matched. These are local fixed-tree
measurements. Linux timing, a new 0.975 schedule comparison, convergence
and tree accuracy remain open.

J is the log sequence
likelihood plus the log summed reconciliation likelihood, including
ascertainment, with any active parameter prior and MAD weight added.

## Dispatch and invariants

The [hour runs](refine-linux-20261225.md#etahour--3600-s--integrated-probe)
motivated this trial. The [subsequent default change](default-boundary-20261225.md)
sets the fraction to 0.975 for eligible wall-limited searches. This requires
automatic DTLX ML with root η profiling, no conversion selection and at
least 200 evaluations available after guide charges.
The η-zero search must reach its local deadline, with no boundary seed profile
to install and time still available. In `src/cli/analysis.cpp` only
`dtlx_handoff_eta` switches to `detail::profile_handoff_eta`. The input is the
committed rooted `Tree`. The scalar call in `src/search/nni.cpp` had no root
cursor, precomputed screen, seed workers or plan. The prior
[positive-transfer screen](positive-transfer-probes-20261223.md) shares work
across roots. The [zero-transfer plan](zero-transfer-roots-20261223.md)
requires triangular ancestor rows. Neither covers a single dense handoff.
The seed search, root scans, subsequent main refit and final verifier keep
their existing entry points.

* The new path needs constant undated DTLX ML, automatic η, root profiling,
  at least eight requested threads, 4,096–16,384 tips, 257–1,024 species,
  positive transfer, optimized inside reuse, tree elimination, hidden bound
  below 0.95, positive recipient exceptions, round-to-nearest and default
  cache sizes. It declines CPU and memory limits and active root reuse.
  The usual scalar path handles other cases, zero η, a warm positive key
  or retained raw cache entries. The fraction, including explicit values
  and `off`, keeps its existing semantics.
* The first scalar trial prepares the physical tree and rate generation.
  For fresh positive trials, replay the scalar traversal on a private copy
  of the LRU. A mapped clade can hit in reversed child order. Its parent
  still asks for physical grandchildren. Preserve the original hit, visit
  and eviction order, including old leaf hits and dense byte charges.
  Swap in completed entries only after all workers succeed.
* Intern raw B by **ordered** operand IDs and X1 F by the ordered list of
  raw terms. The remaining F operand determines each rotation denominator.
  Precompute the factorial correction for every actual or virtual join
  with ordered compact copy counts. Keep observations, cherries and raw
  joins of constant inputs across trials. Every variable operand gets
  one recipient projection per trial. Each distinct required solve uses
  the original right-hand side, factorized tree elimination, residual
  checks and same-equation fallback. Mixtures keep their term order,
  scaling, origin and ascertainment correction.
* Seven workers and the caller each own a solver. Each dependency level
  finishes before the next starts or raw storage is recycled. The team
  scores one charged η at a time. This leaves the seed, hint, repeated
  endpoints and Brent decisions in the same order and avoids speculative
  work past a deadline. The graph has an 896 MiB admission allowance for
  rows, counts and slots. Process RSS also includes allocator overhead,
  worker contexts, caches, sequence data and other state. Depth above
  256 in the traversal, excess workspace, allocation failure or thread
  launch failure releases the plan and retries the charged value serially.
  No partial graph is published.
* The existing trial callback still polls before each charge. One in-flight
  evaluation may finish after a deadline. It still adds the linear penalty,
  quadratic regularization and MAD contribution to the fixed sequence and
  summed reconciliation scores. Only a complete positive gain over 1e−8
  can trigger the separately charged full-tree check with tolerance 1e−7.
  The checked score must also improve. Interrupted profiles leave the verified
  incumbent intact.

## Matched fixed-tree replays

A is the supplied source. B applies only this patch. Both ran locally on
shared macOS 27.3.1 arm64, AppleClang 21.0.0, CMake 3.31.8 Release, C++20
and pinned CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
The harness requests eight threads in both arms. A profiles serially.
B requires an observed width of eight. No pinning or exclusive CPU time.
These measurements cannot predict Xeon 6966P-C or GCC 13.2 timing.

The four gapped [input cases](complex-inputs-20261225.md) each have 10,000
tips and 1,000 species. DNA has 1,536 sites and patterns with GTR+R4.
AA has 768 with LG+R4. Each replay computes the true sequence likelihood
on `start.nwk` with the library's initial substitution model, complete
detection, uniform origin and at-least-one ascertainment. It fixes the
D/T/L values from the case's 0.975 etahour receipt, starts at η = 0,
has no hint or penalty and allows 99 profile evaluations. The archive
contains starting trees. The fitted hour incumbents are unavailable.
These are new matched workloads. The original hour runs supply rates only.

Each arm had one excluded full warm-up per case. Fresh processes ran
sequentially for two pairs per case, AB then BA on Mosaic and BA then AB
on Skew. Case order was Mosaic DNA, Skew AA, Skew DNA, Mosaic AA.
The timers surround the full profile call including plan creation and
teardown. Wall uses a steady clock. CPU uses process user plus system time.
Peak RSS is for the entire process through the charged improvement check.
Input, initial scoring and that check are outside the profile clocks.

| Case | Pair | Wall s A / B | CPU s A / B | Peak GiB A / B |
| --- | --- | ---: | ---: | ---: |
| Mosaic DNA | AB | 34.731 / 4.102 | 30.449 / 18.922 | 2.724 / 3.310 |
| Mosaic DNA | BA | 32.878 / 3.131 | 30.680 / 18.504 | 2.724 / 3.317 |
| Skew AA | BA | 35.190 / 7.548 | 31.192 / 19.445 | 5.417 / 5.925 |
| Skew AA | AB | 30.198 / 2.734 | 29.831 / 17.322 | 5.407 / 5.914 |
| Skew DNA | BA | 31.105 / 3.232 | 30.370 / 19.817 | 2.722 / 3.248 |
| Skew DNA | AB | 33.159 / 3.495 | 31.789 / 19.331 | 2.720 / 3.235 |
| Mosaic AA | AB | 31.397 / 4.050 | 30.230 / 19.677 | 5.404 / 5.997 |
| Mosaic AA | BA | 38.496 / 3.958 | 31.965 / 19.913 | 5.406 / 6.005 |

All eight measured and four warm-up pairs matched byte for byte on the
replay stdout fields listed below the reproduction command. Each
improvement passed its full-tree check with exactly the profile objective.
That check can reuse the same reconciliation cache, as in the handoff.
The live CLI runs below also exercise the independent final verifier.
Counts below cover the profile only and were stable across repeats.
There were no tree-solver fallbacks, failures, partial profiles or timeouts.

| Case | Trials + check | Best η | Checked J | Raw joins A / B | Recipient projections A / B | Structured solves A / B |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 17 + 1 | 0.046538640970393994 | -6621339.8722089725 | 651,845 / 374,372 | 1,303,690 / 228,617 | 653,107 / 376,293 |
| Skew AA | 18 + 1 | 0.053105949390898854 | -5306814.0250591198 | 675,355 / 367,521 | 1,350,710 / 223,211 | 676,728 / 369,348 |
| Skew DNA | 18 + 1 | 0.05325826246496114 | -6557256.2414130913 | 675,355 / 367,521 | 1,350,710 / 223,211 | 676,728 / 369,348 |
| Mosaic AA | 17 + 1 | 0.046492536643047595 | -5384028.7980068298 | 651,845 / 374,372 | 1,303,690 / 228,617 | 653,107 / 376,293 |

With only two pairs per case, treat the ratios as descriptive. For
example, B on Skew AA took 7.548 and 2.734 s with the same joins.
CPU divided by wall was 2.58 and 6.34 respectively. Effective parallelism
varied substantially. Median paired savings use 100 × (1 − median B/A)
over the eight process pairs.

## Integrated CLI and controls

The [schedule command](refine-linux-20261225.md#build-and-run) for Mosaic
DNA used the explicit policy from the approved plan with three changes.
Set `--max-evaluations 200`, `--dtlx-boundary-wall-fraction 1e-15` and
`--max-wall-seconds` to the values below. Use separate output directories.
The tiny fraction forces the handoff after the initial score. This gives
a reproducible live call with D/T/L = 0.1/0.1/0.2. It does not emulate
a one-hour search.

* A at 300 s and B at 25 s both stopped at 200 evaluations. The boundary
  charged one, the handoff charged 19 trials plus one full-tree check,
  and main charged 179. The fitted η was 0.043887121176445644 and
  handoff J rose from −6624688.201724502 to −6624083.88007971.
  Final J was −6623347.564940075 and the independent reconciliation
  difference was −1.4552 × 10⁻¹¹. Model, scores, search, ledger, handoff
  profile, reconciliation state hash, warnings, trace, Newick and quality
  outputs matched. The model kept D/T/L = 0.1/0.1/0.2. B recorded one
  `root_eta_profile` call, 8.370 s inclusive, and eight runtime threads.
  A also reported eight threads overall. The distinguishing signals
  were eight additional backend setups in B (20 versus 12), 1,474,899
  versus 2,693,848 recipient calls and a single profile in the recorded
  handoff stage. These counters span the run.
* B at 7 s completed the same 19 trials but reached the wall stop before
  the check. An initial audit incorrectly assumed every complete profile
  had been accepted. The revised check verified that all best-trial
  fields matched the complete run and the committed state stayed at η = 0.
* B at 4.5 s stopped after four trials with an improving partial best
  of η = 0.2. Both interruptions charged zero improvement checks, kept
  J = −6624688.201724502, skipped main and had independent differences
  of −7.276 × 10⁻¹². All four Mosaic processes returned feasible exit 6.
  Stop positions depend on scheduling.

The first four CLI checks used different wall ceilings and ran alongside
other checks.
No speed comparison uses their elapsed times. Each emitted 1,005 warnings,
including 1,000 species-specific detection notices. The other five concern
local optimization, traceback scope, shortlists, assumed detection and
unused branch lengths.

Two further controls used the same 200 evaluations, early fraction and
180 s wall ceiling in both arms. Both compare the complete fitted and
verified outputs. Their elapsed times are excluded.

* On Skew DNA set `--mad-rooting --x-penalty 100000 --root-search fixed`
  and `--topology-moves nni --nni-batching off --branch-optimization off`.
  Omit the three SPR options. Both arms accepted η = 0.0003235067209602327
  after 19 trials and one check. A large penalty still allowed an
  improvement of 6.099 in J. The final objective of −6544450.191664462
  includes −32.35067209602327 in penalty and −9.894350685158617 in MAD
  weight. The checks recomputed that sum and matched the baseline
  profile, ledger, fitted model, scores, trace and Newick exactly.
  The run-wide timing width went from four to eight and completed
  backend setups went from 12 to 20, consistent with eight private
  solver instances. An initial scratch reader expected the Mosaic file
  index and a zero optimum. Rechecking the Skew files at index zero
  against A confirmed the positive optimum.
* On Mosaic DNA add `--x-penalty 1000000`. Both arms
  completed 17 trials, chose η = 0, charged no improvement check and
  kept the boundary objective through the handoff. Final J matched at
  −6623951.886584868. A preliminary out-of-range request for 10000000
  was rejected with input exit 2 and did not enter the comparison.
  Both additional pairs returned feasible exit 6 on `max-evaluations`.

## Patch and test audit

The receipt recheck applied the unchanged patch to a fresh scratch copy
with Apple `patch -p1 -F0`. All 28 hunks applied without offsets. The
eight affected files contain 639 additions and 10 removals under `src`,
`include` and `tests`. No patch line has trailing whitespace. SHA-256
inventories of those directories, `cmake`, `CMakeLists.txt` and
`dependencies.lock.json` matched the measured copies in both arms
(236 files in A and 238 in B). Both replay executables rebuilt cleanly.
The baseline, patched native, patched reference and focused sanitizer
builds each emitted the same 100 compiler warnings by file and message,
mainly conversions and shadowing.

**30/30 focused native Release CTests passed** with references disabled
in both runs (150.55 s and 146.06 s). The focused ASan/UBSan Release
CTest for cache failure passed twice (23.98 s and 23.06 s) without
sanitizer diagnostics. ThreadSanitizer and race detection remain untested.

`x1_scope_correctness` sums the forward channel over 945 six-leaf
trees with real DTL scores at seven rate pairs. It checks the inverse
recurrence and compares equal rates with ordinary DTLX. This covers the
small-tree mathematics. The following tests exercise the new size gate.

`inside_reuse_correctness` compares ten ordered values with scalar scoring
on 4,096 tips in 257 species, including reordered mapped copies, endpoint
repeats, LRU state, crown origin and incomplete detection. It also checks
a full regularized fit with a hint and MAD term, a two-trial cap,
a simulated wall stop and lower-width, zero-transfer, CPU, memory and
custom-cache fallbacks. `dtlx_cache_failure` injects a worker allocation
failure after launch and checks scalar recovery and the next score.

**Two of five additional development references passed on both attempts**
with Python 3.12.16 and NumPy 2.3.5. Model transfer and the exact X1
channel through six leaves passed. Both CTest runs exited 8. FreeRate
failed to import `jsonschema`. Local MSC and MSC η failed to import
`scipy.integrate`. Those three checks stopped before numerical comparison.
MSC η also imports DendroPy through `conditions_verify.py`. All three
packages are absent from the supplied offline runtime. Rerun the five
references below in the integration environment with the
[schema](../../reference/requirements-dev.txt) and
[scientific dependencies](../../reference/requirements-coalescent-dev.txt)
available. No checks were disabled or replaced.

A separate diagnostic replay also matched **all 35 ordered trials**
on Mosaic DNA and Skew AA. In scratch copies of both `nni.cpp` files
include `<cstdio>` and immediately before `objective=s.objective` in
`profile_root_eta_impl` add the following line.

```cpp
std::fprintf(stderr, "trace %a %a %a %a\n",value,s.reconciliation,s.ascertainment_correction,s.objective);
```

Compile this translation unit into the corresponding replay command
before the archive with the same Release definitions as
`CMakeFiles/aioi_core.dir/flags.make`, including the per-source
definition for `nni.cpp`. Provide the source search and CMake include
directories and BEAGLE headers. Compare all `trace` lines in order and
stdout with the uninstrumented replay. These four extra process timings
are excluded.

### Replay fingerprints

The receipt recheck used the original records without retiming. It matched
all 24 replay outputs to their case warm-up, checked the work counters
and recomputed the paired ratios and RSS differences from unrounded logs.
It also matched the three completed CLI pairs and checked the two
interrupted incumbents against their boundary scores and ledgers.

For this arm64 build, SHA-256 of one stdout per case concatenated in
table order, including final line feeds, was
`971a0cbf61d7dfdecddf9cdb1fd7afa9e0ed391275d5c5a5c04a9eadaf4a50ca`.
The ordered lines beginning with `trace ` including line feeds gave
the following digests in both arms. Compare A and B locally on each
platform. Compiler and math library differences can change these bytes.

| Case | Trials | SHA-256 |
| --- | ---: | --- |
| Mosaic DNA | 17 | `356826f12e44690d13c21b3ac2eba2a152b2aaf47771134473d52dd164da471e` |
| Skew AA | 18 | `d2092ba5c970b7d198862cd4f9ec53c201b3c056a6ad8e5bf05aece67916369b` |

### Repeat the checks

Use a third clean scratch copy with the same patch. Configure a new
`NATIVE` build as in the reproduction section with reference tests OFF and
no Python setting. Build all targets with `--parallel 4`. For a separate
`SAN` build also enable
`-DAIOI_ENABLE_SANITIZERS=ON` and build `aioi_dtlx_cache_failure_tests`.
Use the CTest executable next to CMake. Run all three groups and retain
the first nonzero exit status.

```sh
(
rc=0
check_group() {
  "$CTEST" --test-dir "$1" --no-tests=error --output-on-failure -R "$2" || {
    result=$?
    if test "$rc" = 0
    then
      rc=$result
    fi
  }
}
check_group "$NATIVE" '^(cpu_budget_correctness|memory_budget_correctness|memory_budget_contract|'\
'x1_scope_correctness|dtlx_cache_failure|recipient_ranges_correctness|'\
'paired_recipients_correctness|parallel_spr_reconciliation|spr_boundary|'\
'progress_correctness|progress_contract|subcritical_certificate_correctness|'\
'positive_recipients_correctness|solver_layout_correctness|'\
'mad_rooting_correctness|inside_reuse_correctness|'\
'directional_root_correctness|recipient_nni_correctness|'\
'tree_transfer_correctness|reconciliation_gradient|rate_reuse_correctness|'\
'timing_correctness|timing_contract|reconciliation_reuse_correctness|'\
'msc_eta_contract|model_correctness|cli_contract|mad_rooting_contract|'\
'analysis_contract|optimizer_workspace_correctness)$'
check_group BB '^(model_transfer_reference|x1_exact_reference|'\
'free_rate_independent_reference|local_msc_independent_reference|'\
'msc_eta_independent_reference)$'
export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
check_group "$SAN" '^dtlx_cache_failure$'
exit "$rc"
)
```

The full suite, Linux comparisons, five-method refresh and implementation
status belong to the integration run. This trial supplies the standalone
patch and evidence only.

## Reproduction

Use fresh scratch copies `A` and `B`, separate build directories `BA` and
`BB`, the supplied CMake and Python executables `CM` and `PY`, the pinned
BEAGLE source `BG`, and the absolute patch path `PATCH`. Run from a
private scratch directory. Set `ARCHIVE` to the approved inputs archive.
The approved etahour plan hash was
`cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`.
All 30 extracted files matched the [input inventories](refine-linux-20261225.json).
The script takes D/T/L from that JSON in A.

```sh
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd A && test -f src/search/nni.cpp)
(cd B && patch -p1 -F0 < "$PATCH")
for arm in A B
do
  "$CM" -S "$arm" -B "B$arm" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY" -DAIOI_BEAGLE_SOURCE_DIR="$BG"
  "$CM" --build "B$arm" --parallel 4 --target aioi
  flag=
  if test "$arm" = A
  then
    flag=-DAIOI_HANDOFF_BASELINE
  fi
  c++ -O3 -DNDEBUG -std=c++20 $flag -I"$arm/include" \
    B/tests/unit/transfer_handoff_replay.cpp "B$arm/libaioi_core.a" \
    -L"B$arm/lib" -lhmsbeagle -Wl,-rpath,"$PWD/B$arm/lib" -o "probe$arm"
done
"$PY" - "$ARCHIVE" <<'PY'
import hashlib, json, pathlib, subprocess, sys, tarfile
archive = pathlib.Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0"
receipt = json.loads(pathlib.Path("A/docs/validation/refine-linux-20261225.json").read_text())
expected = {f"{case}/{name}": sha for case, info in receipt["inputs"].items()
            for name, sha in info["inventory"].items()}
with tarfile.open(archive, "r:gz") as tf:
    assert len(tf.getmembers()) == len(expected) == 30
    assert {m.name for m in tf.getmembers()} == set(expected)
    for member in tf.getmembers():
        path = pathlib.PurePosixPath(member.name)
        assert member.isfile() and not path.is_absolute() and ".." not in path.parts
    tf.extractall("data", filter="data")
for name, sha in expected.items():
    assert hashlib.sha256((pathlib.Path("data") / name).read_bytes()).hexdigest() == sha
cases = ["mosaic-dna", "skew-aa", "skew-dna", "mosaic-aa"]
def run(case, arm, repeat):
    rates = receipt["schedules"]["etahour"]["cases"][case]["policies"]["0.975"]["rates"]
    args = [str(rates[k]) for k in ("duplication", "transfer", "loss")]
    cmd = ["./probe"+arm, "data/"+case, case.split("-")[1], *args]
    label = f"{arm}-{case}-{repeat}"
    with open(label+".out", "wb") as out, open(label+".err", "wb") as err:
        subprocess.run(cmd, stdout=out, stderr=err, check=True)
    return pathlib.Path(label+".out").read_bytes()
warm = {(a,c):run(c,a,0) for a in "AB" for c in cases}
for c in cases:
    assert warm["A",c] == warm["B",c]
    for i, order in enumerate(["AB","BA"] if c.startswith("mosaic") else ["BA","AB"],1):
        for a in order:
            result = run(c,a,i)
            assert result == warm["A",c]
PY
```

Each stderr record gives profile wall seconds, CPU seconds, workers,
joins, recipient calls, structured solves and tree fallbacks, followed
by peak bytes. Stdout records the fixed sequence and initial objective,
trial count, best η, reconciliation, correction, best objective, total
charge, checked objective and acceptance.
