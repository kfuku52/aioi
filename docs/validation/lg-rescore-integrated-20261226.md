# Independent LG+R4 SPR screening after DNA panel reuse

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `b83bdcee` · M4/M6
· [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§6–8, 12–13, 15–16 · RQ-04–05, 08–12, 16–18, 20

[Integrated patch](../../benchmarks/streamed_spr/lg_rescore_integrated.patch) ·
[Original LG trial and drivers](lg-rescore-work-20261226.md) ·
[DNA adoption](dna-rescore-work-adoption-20261226.md) ·
[Linux endpoint](handoff-endpoints-20261226.md)

**A is the supplied snapshot with DNA reuse. B adds only the integrated patch.**
On the returned X1-A tree, both arms matched the unfiltered ranking and
ordered trace through 1,600,000 placements. B rejected 1,404,786 targets
early and returned 936 more ordinary scores than A. Every rejection was
strictly below its own floor.
At that length B used **37.81% less wall time and 39.65% less CPU**
by median paired comparison. At 280,000 placements it took **9.97%
more wall time and 1.98% more CPU**. These are local fixed-source
measurements. No full-search gain is inferred.

## What changes

The [Linux production run](handoff-linux-20261225.md#searches-without-an-internal-wall-limit)
at `0e412dae` spent 18,728.30 s in midpoint scoring across multiple
scans. Its [returned tree](handoff-endpoints-20261226.md) had two
internal zero edges and one terminal zero edge. All three were isolated.
The mask marked 13 edges incident to their endpoints.
The archive lacks the entry state of each scan. This local comparison
starts from the returned tree, branches and mixture. It uses 10,000
genes, 1,000 species and 768 sites with 768 distinct patterns.
D = 0.8182634200606472, T = L = 0 and η = 0.5456547078172163.

* The existing [search](../../src/search/nni.cpp) requests certificates
  on a clade scan or an eligible independent ranked scan. The latter
  uses `check_sequence`, an unrestricted compact ranking with branch
  fitting and candidate refinements. It requires a finite starting score
  and no competing parallel reconciliation, large graft or X1 graft
  workspace. Lossless eligibility needs the optimized zero-transfer backend,
  inside reuse, zero loss, complete detection and zero observed
  extinction. η can be positive. A move with impossible reconciliation
  can still win a sequence slot.
  An initial ranked pass must fund the entire neighborhood. Rescoring
  can reuse its enumeration and gets a fresh workspace.
* The existing LG request requires finite preceding midpoints, at least
  960,000 remaining evaluations and clade admission or the supported
  model and tree checks. Production uses full-pattern LG+R4, 8,192–10,000
  tips, at least 128 patterns, rates at most 100, nearest rounding and
  gradual underflow. Root identities, adjacent zeros and zero sisters
  fail admission. The new independent guard requires eight requested
  workspace workers and no CPU or memory cap. A wall deadline can apply.
* A already checks zero edges with shared clade activity. Without that
  activity an identity blocked the LG table and saved subtrees. B shares
  the incident mask through `ZeroLengthSpr`. At first use with finite
  floors, the independent scorer checks stored full and half matrices on
  positive edges and polls every 256 postorder entries. It protects cuts
  and targets incident to either endpoint, including cuts that would
  suppress or fuse a zero edge.
  A bad source projection or missing mask or scale storage opens the
  whole panel. A bad fused projection or uncertain scale on any pattern
  protects the cut. A nonfinite midpoint can still reach the ordinary
  recheck.
* A finite floor, no existing projection bank and at least 120,000
  selected moves allow first use of saved LG rows. Short tails can
  reuse them. The existing limits are 256 MiB for disjoint subtree
  roots with scales. Target codes have limits of 128 MiB and 8,192
  patterns.
  The [conditional bound](wide-spr-certificates-20261225.md) reduces
  one rate's ceiling at an unchanged target. All four weighted rates
  enter every actual likelihood. Matrix slack, conservative rounding,
  stable ties, ordered block sums and the [path-scale checks](clade-zero-20261224.md)
  are unchanged.
* The old patch collided with DNA's padded reserve. Both focused paths
  now reserve padded sums before dispatch. On Arm, 16,383 nodes need
  16,384 slots. A worker could otherwise need a second allocation outside
  the optional table setup. DNA keeps its positive-edge high-rate guard,
  interval and selected-panel logic.
  Only independent guarded LG recovers locally from a failure to allocate
  the optional schedule or subtree traversal buffers. It drops partial
  partitions and saved regions and walks the full source in postorder.
  Required allocation failures can still propagate. Boundary, DNA and
  radius-four failure handling stays in place.

The patch leaves the projection and likelihood kernels, summed X1
recurrence, search, evaluation ledger and benchmark sources unchanged.
Only ordered readout charges evaluations. It polls at runs of at most
1,024, preserves exploration and fitted positions and rechecks contenders
against the actual objective. Only verified candidates can replace the incumbent.

## Matched endpoint replay

The [prefix driver](lg-rescore-work-20261226.md#endpoint-replay) scores
the frozen source, then walks both cursors in order. Its 8/4/4 lists
use a 19,996-position NNI offset, a 160,000-position open seed and three
480,000-position panels. This prefix contains no exploratory ordinal or
branch refit. The source has 399,516,060 legal placements. S =
−4184356.0251965215 and R = −24075.155191961287 give J =
−4208431.1803884832, within 9.32 × 10⁻¹⁰ of the archived J.

For each prefix a separate process opened all floors on A. Each
filtered driver compared every survivor bitwise against that binary64
file and checked the strict inequality for each drop. The shorter
replay ends at the first eligible 120,000-position tail.

| Placements | Finite R | Early A / B | Total drops A / B | Returned A / B | Distinct nominees | Violations |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 280,000 | 252 | 0 / 119,674 | 119,998 / 119,920 | 160,002 / 160,080 | 11 | 0 |
| 1,600,000 | 1,130 | 0 / 1,404,786 | 1,439,974 / 1,439,038 | 160,026 / 160,962 | 12 | 0 |

All six processes exited 0. Within each prefix all three source scores,
ordered nominations and flagged traces matched. No contender reached
the recheck band or improved J. Short and long midpoint, rank and trace
SHA-256 prefixes were `2adff443009627b3 / 912ab366e8ab2c09 / 15734bbe0b9b5acc`
and `2aca3a5fb2d98ce3 / 63ef5262325c002a / 687922fbc8b14731`.
The short midpoint file matched the beginning of the long file.
Two more open runs, one per arm, also matched the first 4,096 scores
of both files byte for byte. Early targets overlap total drops.
A separate cursor walk after the seed counted 78 marked targets in
the short window and 936 in the long one, with no marked cuts.
These counts match the extra ordinary scores.

### Process measurements

macOS 27.3.1 arm64, AppleClang 21.0.0, default CMake Release, eight
requested workers, one OpenMP and OpenBLAS thread each, no affinity.
Fresh processes ran sequentially on a shared machine in a separate
timing session with no overlapping builds or tests from this run.
Timings exclude audit file I/O. Wall covers fork through exit, CPU is
user plus system time, and peak is Darwin child RSS in bytes divided
by 2³⁰. Midpoint is inclusive `spr_midpoint_scoring` wall time inside
`fill`. Source matrix validation runs before that timer starts and
contributes to process time.

Each cell gives A / B in that order. The pair column gives execution
order. One warm-up pair per length counts for equivalence only.
All 16 processes exited 0 and matched the corresponding audited source,
panel counts, nominations and trace. No missing, partial or timed-out
runs. The three measured pairs include every observation.

| Prefix | Pair | Wall s | CPU s | Peak GiB | Midpoint s |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1.60M | Warm BA | 38.600 / 25.076 | 145.813 / 87.229 | 14.404 / 6.738 | 34.394 / 21.233 |
| 1.60M | 1 AB | 40.465 / 25.167 | 142.054 / 86.904 | 14.377 / 6.773 | 36.604 / 21.620 |
| 1.60M | 2 BA | 43.274 / 21.474 | 145.761 / 86.431 | 14.687 / 6.768 | 39.230 / 18.307 |
| 1.60M | 3 AB | 33.722 / 23.660 | 145.565 / 87.852 | 14.751 / 6.768 | 30.325 / 20.002 |
| 0.28M | Warm AB | 22.330 / 19.829 | 81.324 / 82.524 | 14.356 / 6.681 | 18.038 / 16.597 |
| 0.28M | 1 BA | 21.969 / 24.158 | 76.903 / 80.924 | 14.440 / 6.683 | 18.730 / 20.968 |
| 0.28M | 2 AB | 25.278 / 23.535 | 79.725 / 79.173 | 14.445 / 6.689 | 21.764 / 20.526 |
| 0.28M | 3 BA | 21.572 / 29.612 | 78.570 / 80.125 | 14.440 / 6.681 | 18.476 / 25.438 |

Savings are 100 × (1 − median of within-pair B/A), computed before
rounding. Each comparison holds the prefix fixed.

| Placements | B wall wins | Wall saved | CPU saved | Peak RSS saved | Midpoint saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,600,000 | 3/3 | 37.81% | 39.65% | 53.92% | 40.93% |
| 280,000 | 1/3 | −9.97% | −1.98% | 53.72% | −11.95% |

At 1.6M, the last two filtered panels together took median midpoint
time of 15.549 / 1.564 s, subtracting cumulative midpoint seconds at
640,000 within each run. The short replay ends before any later panel.
Its single filtered panel cost 5.739 / 7.565 s by arm median in the
midpoint timer, including table construction on B. Even the open seed
varied from 11.546 to 17.873 s on the short runs. The small CPU increase
and mixed wall results give no reliable short-prefix advantage. The
saved regions also avoid the larger partial projection bank used by A.

### Native stop and independent controls

One native search per arm optimized branches with a limit of
500 million evaluations, one round and the unstaged 32/8/8 lists. A
simulated wall clock stopped the next fetch after 3,200,000 cursor
visits. Both drivers returned 0 with the expected partial search
`max-wall-seconds`, 3,200,001 visits, 1,600,000 charged SPR placements,
1,619,997 topology proposals, 1,971,932 total evaluations, eight workers,
78 branch updates, three zeros and no accepted move. Each returned
J = −4208431.1803874532, identical to its separate cold rescore.
The tree with lengths and trace matched (`0653a7a1fd8fd7ba` and
`5959a963c7ffd138`). The stop precedes final shortlist selection.

| Arm | Wall s | CPU s | Peak GiB | Midpoint s | Dominated | Early LG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 67.057 | 189.100 | 15.226 | 37.128 | 1,439,907 | 0 |
| B | 113.087 | 128.102 | 11.973 | 42.846 | 1,438,971 | 1,388,994 |

These correctness runs overlapped different build and test loads.
B used more wall time and less CPU. There was no warm-up or
paired timing estimate for this search.

The [fixed boundary CLI controls](wide-spr-certificates-20261225.md#matched-production-prefixes)
used the original starts, T = η = 0 and positive loss. All four returned
feasible exit 6 at the requested evaluation cap with zero final
reconciliation difference. Within each pair, stdout matched the run
record and both arms matched on scores, fitted model, search and ledger,
numerical reconciliation, all 1,005 warnings, ordered trace, tree with
lengths, quality and all 78 timing counters. Warnings covered bounded search,
traceback, refinement, assumed detection and species tree. These single
AB checks include overlap with other tests and have no timing comparison.

| Case | Evaluations | J | Dominated | Early LG | Reused DNA blocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| X1-A LG+R4 | 1,619,997 | −4368839.401830725 | 1,599,090 | 1,561,463 | 0 |
| X1-B GTR+R4 | 1,939,997 | −6990942.630230608 | 1,916,006 | 0 | 480 |

Six 120,000-move direct controls also matched A and B on ordered
drop markers and survivor bits. Only positive-edge LG reported early
activity (118,384). The other cases used no certificate request, seven
workers, a CPU cap, a memory plan or WAG+R4. All recorded zero. Each
control also checked its decisions against unfiltered scoring.

## Verification

One [original hunk](../../benchmarks/streamed_spr/lg_rescore_work.patch)
failed to apply to the scorer on this snapshot. The integrated patch
has SHA-256 `777ab806be70957c7f38bb0c924785fba14f6934f52468142f2ca56e7e45f0b1`.
All 13 hunks applied at the declared lines and reversed with
`patch -p1 -F0` and `patch -R -p1 -F0`. An initial packaging check
caught context rejected by Apple patch. Regenerating the affected
hunks restored exact forward and reverse application. Independent line
reconstruction and byte comparison across all 229 files in `src`,
`include` and `tests` matched. All four DNA adoption hashes matched A
and all 21 preserved specification hashes verified.

| Patched file | SHA-256 prefix |
| --- | --- |
| `include/aioi/detail/zero_length_spr.hpp` | `25599c623c57c8ca` |
| `src/search/spr_clade.hpp` | `b42b102136727594` |
| `src/sequence/spr_likelihood.cpp` | `c417b30a7243d54a` |
| `tests/unit/spr_boundary_tests.cpp` | `0f92b9ca14ce5742` |

| Check | Passed | Elapsed s |
| --- | ---: | ---: |
| A original `spr_boundary` | 1/1 | 21.05 |
| B native Release | 41/41 | 249.22 |
| B reference-enabled Release, same native selection | 41/41 | 250.54 |
| B Python reference selection | 4/4 | 34.75 |

The 41 tests cover the union of the LG and DNA selections. There were
zero failures and zero skips. Test jobs overlapped. The progress log
failure was an intentional fault test. All 49 B core objects, the CLI
object and the boundary test object matched between builds. The baseline and
clean reference build each emitted 100 compiler warnings, including
51 signedness and 23 shadowing diagnostics. No new warnings appeared.
The complete B boundary test also passed with a separately linked
scalar scorer at `-O3 -DNDEBUG -ffp-contract=off`.

* The updated test linked against A failed as expected with
  `Inactive lossless zero-edge LG screen`. B required early activity
  in each of two 120,000-move panels with different cuts, η = 0.54,
  ambiguity, protected placements, exact and one-ULP ties and retry
  after interrupted measurement. A third 120,000-move panel tested a
  conflicting final pattern, interruption before scoring during matrix
  validation, retry and protection of the entire uncertain cut.
* Two isolated tips conflict only at the last pattern. The test preserved
  true −∞ and six more incident scores, dropping the unmarked control.
  Run alone against A it failed with `Changed LG zero-edge placement`.
  A short positive edge with an unsafe transition then kept all eight
  open. Separate scratch runs interrupted scoring after measurement
  and checked the retry. On three materialized moves, a drop, a marked
  survivor and an ordinary survivor, independent scaled pruning differed
  from the midpoint by at most 7.28 × 10⁻¹² log units.
* Two focused ASan/UBSan runs of `lg_certificates(Fixture(8192))` passed
  without findings. Both used a fully instrumented core. One used
  the generic scorer and one the ordered Apple scorer. No suppressions.
* The four reference checks all ran with Python 3.12.16,
  NumPy 2.5.4, SciPy 1.18.1 and jsonschema 4.26.0. The AA oracle covered
  six inferences, six fixed replays and two history restorations, with
  maximum error 1.42 × 10⁻¹⁴. FreeRate tested 15 fixed cases,
  nine invalid cases and two ML fits. The largest fixed discrepancy was
  1.88 × 10⁻⁹. Exact X1 checked 4,280 topology and parameter
  combinations. Model transfer also passed.

### Allocation and retry checks

In scratch I intercepted a single allocation in the calling thread on
the 8,192-tip, 19-pattern fixture. Each 120,000-position panel used
the maximum ordinary score minus 10⁻⁵, exact ties at multiples of 251,
one-ULP ties at multiples of 257, open positions at multiples of 1,021
and a high floor on remaining marked edges. Every return and retry
checked all scores and drops against ordinary scoring.

| Request denied | Trials | Drops on failure / retry | Early on failure / retry |
| --- | ---: | ---: | ---: |
| Mask or path scales | 2 | 0 / 118,283 | 0 / 117,783 |
| Region scales or rows | 2 | 118,283 / 118,283 | 0 / 117,783 |
| Chosen rates, codes, context, costs or padded sums | 5 | 118,283 / 118,283 | 0 / 0 |

Once saved rows are sparse, a missing hint table stays disabled.
I armed the padded-sum fault after the 311,296-byte hint allocation.
A size-only test for the sparse traversal initially hit a required
score buffer of the same size. That exception propagated and retry
succeeded. I isolated the optional allocations by recording a successful
call's allocation order and matching the surrounding sizes.

Before the buffer fix, the integration propagated **10/10** targeted failures of the
schedule, costs, live marks, sparse order or a partially built upper
order. The independent caller has no clade fallback. With the fix, all
ten completed and matched the no-fault results both immediately and
on retry. The first 160,000 moves gave 158,557 drops and 158,120 early
targets. On a primed workspace the next 160,000 gave 157,931 and
157,339. The allocation sequence after the three-block order was two
80-byte arrays (88 on the second panel), 16,383 and 131,064 bytes, then
8, 24 and 48 bytes. Denying the 48-byte growth tested an incomplete
upper traversal. Across the two fault groups, 5,360,000 decisions
including retries had zero violations. No allocation hooks ship.

## Reproduction

Use the approved inputs and [inventory](handoff-linux-20261225.json).
I checked compressed SHA-256 before reading members. In fresh private
scratch I rejected absolute paths, traversal, duplicate names, links,
special files and members over 32 MiB, checked the Python 3.12 data
filter and copied only expected regular files with exclusive creation.

| File | SHA-256 |
| --- | --- |
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `137205737.2.tar.gz` | `e77717acf19ed2fb119c6e1195d86585031d2fea6fbb3ca07e25661f8bd2ddb9` |
| `ml/aioi.gene_tree.nwk` | `0dd3af4f2bab6186a2636f788b639672b397629606811df55b8ec5e9c9bee2a9` |
| `etahour/plan.json` | `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` |

All 30 inputs matched, including the ordered inventory digest. The five
X1-A originals also matched the supplied directory. Its two replay
files matched the replay hashes. The result archive and all ten outputs
matched the job companion. The fitted D/T/L, η, rates and weights
matched the driver. The timed plan establishes provenance only.

<details>
<summary>Release builds, CTest selections and paired driver commands</summary>

Use two clean scratch copies A and B and an empty working directory W.
Set PATCH to the integrated patch, DIR to the extracted `large-x1-a-aa`
and TREE to the returned Newick above. CM is the CMake 3.31.8 binary
directory and BG is CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
PY is the supplied Python interpreter. DTLX_PY and COMMON_PY are the
approved `dtlx-python` and `python` dependency directories. Use absolute
paths. Run on macOS 27.3.1 arm64 with AppleClang 21.0.0.

```sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DTLX_PY:$COMMON_PY"
export DIR TREE
cd "$W"
patch -d "$B" -p1 -F0 < "$PATCH"
native='spr|candidate|sequence|memory_budget|cpu_budget|streaming_allocation|progress|timing|aa_correctness|model_correctness|dtl_graft|reconciliation_reuse|tree_workspace|inside_reuse|root_stream|native_workspace|shared_root|optimizer_workspace|native_leaf_projection|recipient_nni|budget_|ml_bounds|analysis_contract|x1_scope|rate_reuse'
refs='^(model_transfer_reference|x1_exact_reference|aa_cli_independent_reference|free_rate_independent_reference)$'
configure_lg_build() {
  source_dir=$1
  build_dir=$2
  references=$3
  shift 3
  "$CM/cmake" -S "$source_dir" -B "$build_dir" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_BEAGLE_SOURCE_DIR="$BG" \
    -DAIOI_ENABLE_REFERENCE_TESTS="$references" "$@"
}
configure_lg_build "$A" build-A OFF
configure_lg_build "$B" build-B OFF
configure_lg_build "$B" build-ref ON -DPython3_EXECUTABLE="$PY"
"$CM/cmake" --build build-A --parallel 4 --target aioi aioi_spr_boundary_tests
"$CM/ctest" --test-dir build-A --no-tests=error --output-on-failure -R '^spr_boundary$'
for d in build-B build-ref
do
  "$CM/cmake" --build "$d" --parallel 4
  "$CM/ctest" --test-dir "$d" --parallel 2 --no-tests=error --output-on-failure -R "$native"
done
"$CM/ctest" --test-dir build-ref --no-tests=error --output-on-failure -R "$refs"
```

Extract the two [original drivers](lg-rescore-work-20261226.md#reproduction-on-linux)
in W. Run the commands below in the same shell as the builds.
The extra access flag is confined to the standalone ranking reader.
An initial RSS measurement with `time -l` exited 1 after a denied
kernel query. The repeat with `wait4` exited 0 and reproduced the full
midpoint file byte for byte. All process measurements here use `wait4`.

```sh
"$PY" - "$A/docs/validation/lg-rescore-work-20261226.md" <<'PY'
import pathlib, sys
text = pathlib.Path(sys.argv[1]).read_text()
fence = '\n' + '`' * 3
prefix, tail = [part.split(fence, 1)[0] + '\n'
                for part in text.split(fence + 'cpp\n')[1:]]
pathlib.Path('prefix.cpp').write_text(prefix)
native = prefix.split('    const auto initial=')[0]
native = native[:native.index('    const bool exact=')] + \
         '    const bool exact=argc>4;\n' + native[native.index('    SubstitutionParameters p;'):]
pathlib.Path('native.cpp').write_text(native.replace('#include <fstream>\n', '') + tail)
PY
for arm in A B
do
  src=$A
  if test "$arm" = B
  then
    src=$B
  fi
  for name in prefix native
  do
    extra=
    if test "$name" = prefix
    then
      extra=-fno-access-control
    fi
    clang++ -std=c++20 -O3 -DNDEBUG -ffp-contract=off $extra \
      -I"$src/include" -I"$src/src/search" -I"$src/benchmarks/streamed_spr" \
      "$name.cpp" "build-$arm/libaioi_core.a" -L"build-$arm/lib" -lhmsbeagle \
      -Wl,-rpath,"$W/build-$arm/lib" -ldl -pthread -o "$name-$arm"
  done
done
"$PY" - <<'PY'
import os, time
from pathlib import Path
root = Path.cwd()
def run(tag, tool, n, *mode):
    exe = str(root / tool)
    args = [exe, os.environ['DIR'], os.environ['TREE'], str(n), *mode]
    with open(tag + '.log', 'xb') as log, open(tag + '.err', 'xb') as err:
        start = time.monotonic()
        pid = os.fork()
        if not pid:
            os.dup2(log.fileno(), 1)
            os.dup2(err.fileno(), 2)
            os.execv(exe, args)
        _, status, usage = os.wait4(pid, 0)
        wall = time.monotonic() - start
    print(tag, status, wall, usage.ru_utime + usage.ru_stime, usage.ru_maxrss / 2**30)
    assert status == 0 and not Path(tag + '.err').stat().st_size
    return Path(tag + '.log').read_text().splitlines()

for arm in 'AB':
    out = root / ('seed-' + arm)
    out.mkdir()
    os.chdir(out)
    run('open', 'prefix-' + arm, 4096, 'write')
seed = (root / 'seed-A/midpoints.bin').read_bytes()
assert len(seed) == 4096*8 and seed == (root / 'seed-B/midpoints.bin').read_bytes()
for n in (1600000, 280000):
    out = root / str(n)
    out.mkdir()
    os.chdir(out)
    exact = run('exact', 'prefix-A', n, 'write')
    data = Path('midpoints.bin').read_bytes()
    assert len(data) == 8*n and data.startswith(seed)
    native = []
    for arm in 'AB':
        rows = run(arm, 'prefix-' + arm, n, 'read')
        assert (rows[0], rows[-1]) == (exact[0], exact[-1])
        assert (int(rows[-2].split()[6]) > 0) == (arm == 'B')
        if n == 1600000:
            counts, score = run('native-' + arm, 'native-' + arm, n)
            native.append((counts.split(' drops ')[0], score))
            assert (int(counts.split(' early ')[1].split()[0]) > 0) == (arm == 'B')
    if native:
        assert native[0] == native[1]
for n, orders in [(1600000, ['BA','AB','BA','AB']), (280000, ['AB','BA','AB','BA'])]:
    os.chdir(root / str(n))
    for i, order in enumerate(orders):
        for arm in order:
            rows = run(str(i)+arm, 'prefix-' + arm, n)
            audit = Path(arm + '.log').read_text().splitlines()
            assert [x.split(' midpoint ')[0] for x in rows] == [
                x.split(' midpoint ')[0] for x in audit]
PY
```

Compare the two native logs on stop, charges, scores, cold rescore and
both digests. For the fixed boundary checks use the [two control commands](wide-spr-certificates-20261225.md#bounded-linux-reproduction)
with these binaries, one AB pair per input and the local timing method.

</details>

<details>
<summary>Focused ASan and UBSan commands</summary>

To reproduce the two short sanitizer runs in the same shell, include
the test fixture from B in a separate scratch driver. Keep the same
container instrumentation in the caller and the core. Only the second
link supplies a separately instrumented ordered scorer.

```sh
configure_lg_build "$B" build-san OFF -DAIOI_ENABLE_SANITIZERS=ON \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
"$CM/cmake" --build build-san --parallel 4 --target aioi_core
cat > focused.cpp <<'CPP'
#define main boundary_main
#include "spr_boundary_tests.cpp"
#undef main
int main() {
    Fixture x(8192);
    lg_certificates(x);
}
CPP
compile_lg_probe() {
  target=$1
  shift
  clang++ -std=gnu++20 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I"$B/include" -I"$B/src/search" -I"$B/tests/unit" "$@" \
    build-san/libaioi_core.a -Lbuild-san/lib -lhmsbeagle \
    -Wl,-rpath,"$W/build-san/lib" -o "$target"
  ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "./$target"
}
compile_lg_probe generic -O1 focused.cpp
compile_lg_probe ordered -O3 -DAIOI_ORDERED_APPLE_TRANSITION=1 \
  -DAIOI_NATIVE_AVX20_ENABLED=0 focused.cpp "$B/src/sequence/spr_likelihood.cpp"
```

</details>

## Limits and handoff

These checks cover the supplied Apple arm64 snapshot and bounded
work. Short panels can pay for setup without enough reuse. The tests
provide numerical evidence on these inputs and leave cross-platform
rounding and timing open. The integrating run owns Linux and x86 AVX
comparisons, full suites, the standing five-method refresh and
implementation status. Full ML behavior and RF changes remain unmeasured
here. A normal search stop would not establish convergence.
