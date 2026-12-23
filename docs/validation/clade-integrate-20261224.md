# Stage I · Ranked DNA clade grouping in actual SPR search

24 December 2026 JST · aioi 0.1.61-dev · supplied `aad6ac01` plus isolated zeros

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Keep fixed groups of 64 in production.** On the full-site, 10,000-tip
resumed X1 B DNA search, adding the hierarchy reduced the median paired
SPR interval by **7.21%**. Total search time rose **1.92%** by the same
measure. The integrated trial screened 12,371 additional moves and
reduced survivors by 65.28%. All ten searches, including warm-ups,
returned identical tree, score, trace and stop digests.

There is a plausible local benefit where many reconciliation bounds
leave the rank cutoff open and scoring survivors is expensive. The
number of extra drops alone is a poor predictor of overall speed.
Branch fitting consumed about 80% of search time and occurs before
the dispatch changes. Its variation exceeded the typical SPR saving.
One family and four paired repeats on a shared host give insufficient
evidence to attribute either the whole-search slowdown or a general
speed advantage to grouping.

## Scope and dispatch

A uses the supplied [isolated-zero implementation](clade-zero-20261224.md)
and its fixed groups of up to 64 edges. B adds the
[trial patch](../../benchmarks/streamed_spr/clade_hierarchy.patch) to A
in scratch. The [unchanged header](../../benchmarks/streamed_spr/clade_hierarchy.hpp)
is copied beside `nni.cpp`. The patch touches one include and the clade
panel code. Production files in the project copy are unchanged.

* The [earlier windows](clade-hierarchy-20261224.md) showed mixed returns,
  including little gain late in a scan and regressions on protein.
  I defined long as a **full 320,000-placement panel** before timing.
  This reuses the existing panel width and keeps the 1,024 seed and
  partial tails on their original paths. B requires compact ranking,
  four states and an empty zero-edge mask. Unranked, AA and masked panels keep
  the fixed walk with its original mask. No input name, offset or
  measured score selects the method.
* On complete eligible postorder intervals with one cut, B tries an
  outer bound for 65–255 edges. If the sequence cutoff binds, further
  subdivision cannot raise the floor. Otherwise B keeps that floor and
  revisits the interior at width 64. An open group can use child bounds
  to depth four with the existing per-cut yield guard. Children never
  cover the parent's stem. The guard limits extra work only.
* The boundary, R4, species, tip, cache, arithmetic, finite-score and
  funding gates still apply. A CPU limit or explicit memory plan excludes
  this path. Both arms use the same conditioned log of summed histories,
  copy correction, incumbent and three frozen rank thresholds. The
  10⁻⁶ comparison band and 10⁻⁵ floor padding stay in
  [SprClade](../../src/search/spr_clade.hpp). Both apply the same
  exploration and fitted-ordinal protections **after** grouping, then
  run the native sequence filter. Budget polling, canonical cursor
  accounting, fallbacks, tie handling, ordinary rechecks and acceptance
  are shared. The patch adds no score, cache, test hook or CLI option.
* The [standalone probe](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
  has no endpoint mask in either arm. It now declines **every zero
  branch** before constructing a bound, including isolated zeros that
  production safely admits. A root annotation has no parent edge.
  Its diagnostic positive-tree windows remain separate from the
  production dispatch rules.

## Matched workload

The [approved CLI receipt](clade-linux-20261224.json) matched the external
receipt byte for byte. The fresh start from `inputs/resume-large-x1-b-dna`
carried no optimizer state. It retained the supplied ordering, branch lengths,
10,000 distinct gene labels, mapping to 1,000 species and **all 1,536
DNA sites**, each a distinct pattern. The X1 family uses the receipt's
fixed GTR+R4 vector in `Input::prepare`. D = 1.84687, L = 1.1681,
T = η = 0, complete detection, uniform origin including the stem and
at-least-one conditioning. The joint score is S + R with unit weights
and zero prior. All sites feed the ordinary branch and topology search.

Both C++20 drivers call the Release core directly with the same
`search_nni` options. One round, fixed root, branch optimization **on**,
eight requested workers, unrestricted streamed SPR, K = 8, default caches,
no staging, no batching, no CPU or explicit memory limit. The initial
two branch passes run normally. All fitted edges remained positive.
The allowance of 500,000,000 evaluations funds the 399,526,802 legal
placements, enabling the ordinary 32/8/8 joint, sequence and R heaps.
A small evaluation cap or turning off branch optimization would remove
the behavior under test.

A deterministic wall clock returns zero until the SPR proposal counter
exceeds 641,024, then 3,601 against a 3,600 s limit. A separate steady
clock measures real time. This matches **work through two complete
panels** with persistent heaps. It does not match consumed seconds.
Proposal 641,025 triggers `max-wall-seconds` before charging. A real
time limit may change the reached prefix. These are intentional partial
searches covering 0.1604% of the neighborhood. No final restoration,
refinement, fitted replay or exploratory SPR quarter point is reached.

## Timing method

Shared macOS 27.0.1 arm64, macOS 27 SDK, AppleClang 21.0.0.21000334,
CMake 3.31.8 Release `-O3 -DNDEBUG`, CPU double BEAGLE 4.1.0 at
`615c85312953c7febffc0d79b213d060e5302412`. Both binaries reported
`0.1.61-dev commit=unversioned`. No affinity or exclusive allocation.
The sandbox denied the hardware identity query. Both arms enabled native
timing. Each process loaded its own input and constructed fresh state.
The same driver object linked separately to the two cores. No build,
instrumented audit or other test from this run overlapped the paired series.

Use one excluded BA warm-up, then AB, BA, AB, BA serially. The primary
comparison is wall time inside `search_nni`, including branch fitting.
The SPR interval runs from the first wall poll with a positive SPR
counter through search return, including cleanup. The midpoint metric
is the inclusive native phase. Phases can overlap. Process wall spans
fork through wait4, CPU is child user plus system time, and RSS is
Darwin `ru_maxrss` in bytes. Paired change is 100 × (median of the
four B/A ratios − 1). Arm medians and the median ratio can disagree.

## Paired measurements

All 10/10 processes exited successfully at the intended partial stop.
No failed, missing, early or late prefixes. Times are seconds except
where indicated. Rows use the same runs throughout, including pair 1.
The SPR interval less midpoint time includes grouping, readout, other
overhead and cleanup. It cannot isolate grouping time.

| Metric | A median | B median | Paired B/A | Change | B lower |
|---|---:|---:|---:|---:|---:|
| Search | 43.700485 | 44.708212 | 1.01923 | +1.92% | 1/4 |
| SPR interval | 7.476460 | 6.880019 | 0.92787 | -7.21% | 3/4 |
| Midpoint | 6.841058 | 6.629873 | 0.97526 | -2.47% | 3/4 |
| SPR less midpoint | 0.624901 | 0.250146 | 0.40796 | -59.20% | 3/4 |
| Branch fitting | 34.694331 | 35.895758 | 1.02529 | +2.53% | 1/4 |
| Process wall | 44.040360 | 45.051620 | 1.01912 | +1.91% | 1/4 |
| Process CPU | 116.949410 | 117.637855 | 1.00592 | +0.59% | 2/4 |
| Search CPU | 116.613822 | 117.249343 | 1.00549 | +0.55% | 2/4 |
| RSS GiB | 11.242874 | 11.241074 | 0.99979 | -0.02% | 4/4 |

Exact observations in run order follow. Pair 0 is the excluded warm-up.
Times of day are JST. CPU columns outside the search use microseconds.

```csv
pair,arm,start,end,process_ns,user_us,system_us,peak_bytes,search_ns,spr_ns,branch_ns,midpoint_ns,search_cpu_s
0,B,07:35:32,07:36:16,43862386750,101265254,14520279,12079988736,43280749916,6818969916,34944188042,6541965041,115.43701299999999
0,A,07:36:16,07:37:03,46781256958,109097853,12820576,12072747008,46221049042,7442230625,37200653458,6804415792,121.58234200000001
1,A,07:37:03,07:37:47,44239581667,102669694,14431455,12066963456,43898381542,7481760875,34803343083,6818232417,116.765148
1,B,07:37:47,07:38:34,46180869542,101520172,13037618,10032201728,45720667125,8461360666,35698025541,7737378791,114.11210199999999
2,B,07:38:34,07:39:19,44996697917,105232889,16053396,12071223296,44651165916,7048436833,36093489958,6804236293,120.948581
2,A,07:39:19,07:40:02,43777732208,100985212,15174822,12073648128,43436726375,7623748083,34355311833,6981221958,115.827006
3,A,07:40:02,07:40:47,44642851334,102523848,14273822,12072452096,44300028708,7207415583,35619940500,6615060168,116.462495
3,B,07:40:47,07:41:32,45106541750,105817563,14900356,12071469056,44765257584,6711601750,36505838750,6455509417,120.386585
4,B,07:41:32,07:42:14,41482497375,95713329,15750466,12068798464,41155205958,6670139542,33061295250,6437197708,111.14007699999999
4,A,07:42:14,07:42:57,43841138708,102446635,16137064,12071436288,43502588416,7471158291,34585318542,6863883375,118.24968000000001
```

* In measured order, B/A for the SPR interval was 1.131, 0.925,
  0.931 and 0.893. In the slower first pair the midpoint phase grew
  by 0.919 s of the 0.980 s difference. Process CPU fell.
  B's 9.34 GiB RSS was also unusually low in that pair. The cause is
  unresolved. Each arm reproduced its own worker count, drops and results.
* The maximum measured process peaks were 12,073,648,128 bytes (A)
  and 12,071,469,056 (B), just 2.08 MiB apart. Both arms can use
  the same [large projection cache](../../src/sequence/spr_likelihood.cpp)
  on panel two. There is no demonstrated memory advantage.
* An earlier A-only eligibility check used `./fixed inputs/resume-large-x1-b-dna dna 321024`.
  It finished in 40.098882000 search seconds with 310,503 drops,
  919,299 evaluations and 3,663,806,464 peak bytes. This shorter
  check overlapped development work and is excluded from the pairs.

## Search equivalence

The common result includes 39,689 branch updates, zero accepted topology
moves and zero completed neighborhoods. Total evaluations were 1,239,299
including 578,279 before topology scoring, 19,996 NNI and 641,024 SPR.
The 661,021 topology proposals include the uncharged stop. Both arms
used eight SPR workers. The starting objective was −6726911.6835882794.

| S | Conditioned R | Correction already in R | Final joint |
|---:|---:|---:|---:|
| −6701542.7502920208 | −24982.77768232489 | 0.46576210216630382 | −6726525.5279743457 |

The ordered-result SHA-256 was
`b12806f96624b3bc04b225d810f2a6b2149801cff0a0181a551a111c60fec5bb`.
It includes hexadecimal floating-point scores, the node array with
ordered children, labels, parents and unrounded lengths, logical
counters, stop state and every trace line. The canonical Newick hash
was `3ebaa844e90b560b71bc7627c5683de855b8afd1d9de604b72bf1a548d802e77`.
Worker and physical work counters are outside the digest. There is no
separate CLI history reconstruction in this search driver.

### Evidence from inside search

A separate instrumented run of each arm logged the actual clade dispatch,
cutoffs, survivors and copies of the heaps. Both reported compact ranking
active, four states, zero masked edges and identical frozen cutoffs.
B reported `hierarchy 1` twice. Counts below are per panel.
Broad counts queries over 64 edges. Opened counts positions with a finite
child floor before protection. Guard stops and sequence-capped outer
intervals were zero. The seed used open floors.

| First ordinal | Count | B broad | B child probes | B opened | A drops | B drops | Extra drops |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1,024 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1,024 | 320,000 | 1,856 | 26 | 159 | 310,503 | 316,634 | 6,131 |
| 321,024 | 320,000 | 1,856 | 0 | 0 | 311,569 | 317,809 | 6,240 |
| Total | 641,024 | 3,712 | 26 | 159 | 622,072 | 634,443 | 12,371 |

The second panel gained 6,240 drops without a single child probe.
The broad intervals alone explain that panel's difference. This test
gives little separate evidence for the value of recursive descent.

* B's 6,581 survivors were a subset of A's 18,952. Every shared ordinal,
  cut, target, native midpoint, final sequence, R, correction, prior and
  joint agreed exactly in hexadecimal output. No SPR contender entered
  the ordinary recheck band in this prefix.
* A scored every extra rejection. For all 12,371 the midpoint equalled
  the final sequence score. Each joint score fell below the incumbent
  by more than 10⁻⁶. Joint, S and R also fell below their respective
  frozen cutoffs by more than 10⁻⁶. Minimum deficits were 552.6064003836364 to incumbent,
  8.128798555582762 to joint, 448.14733953680843 to sequence and
  0.010479890337592224 to R. This comparison leaves the 622,072 shared
  rejections unaudited on the fitted search tree.
* All 144 ordered heap entries matched across the three snapshots,
  including ordinals, endpoints and component scores. Successive stable
  sorts of the fixed survivors in original order independently reproduced
  all 32/8/8 lists. The common rank transcript SHA-256 was
  `fe6e00459a473731aad53aafe626615e5b8ef50fbf77b4304eaf45e768451103`.
  The instrumented runs matched the timed results. They took
  49.871958125 / 56.907351500 search seconds with peak RSS
  12,071,895,040 / 12,066,668,544 bytes while other checks ran.
  These observations are excluded from the speed comparison.

## Checks

* The patch applied and reversed at strip level one with zero fuzz.
  The reversed file matched the supplied source byte for byte. The Release
  `aioi` and `aioi_core` targets built in both configurations. The fixed
  build emitted 102 warnings. Recompiling the trial search emitted the
  same 13 warnings as the corresponding fixed translation unit. The
  standalone target compiled without warnings. All 21 preserved bundle
  files matched their SHA-256 manifest.
* The new generated 10,000-tip test first verifies admission on a
  positive tree. It then sets a single tip to zero and requires both
  production eligibility and a nonempty production mask. With the
  original standalone admission it failed with
  `Unmasked large replay admitted a zero edge`. The first test fixture failed
  with `Invalid family` because its recursion lost the odd remainder.
  The generator now assigns that remainder to the right subtree.
* After the fix, Release `spr_boundary` and `clade_hierarchy_self`
  passed 2/2 in 10.79 s. The direct self-test checked 6,007 placements,
  4,884 trial drops, three stored fits and three exploratory placements,
  plus 2,784 sparse moves and 11,722 overlapping bound checks. It
  includes binding ties, nonfinite cutoffs, a deadline and CPU exclusion.
  The existing boundary test exercises masked and unmasked paths,
  rate changes, failed panels, fitted replay and proposal accounting.
* Five additional native tests passed 5/5 in 19.69 s. They cover stream
  ranking, allocation recovery, parallel reconciliation, candidate
  sequence scoring and candidate DP. These checks and the subsequent
  sanitizer work overlapped the separate instrumented runs. Their times
  are validation durations only.
* ASan and UBSan passed `clade_hierarchy_self` in 2.32 s and
  `spr_boundary` in 81.06 s. The timed full-site search used Release
  binaries without sanitizers. The full native and reference suites,
  ThreadSanitizer and a separate leak audit were outside this trial.

### Standalone checks against unfiltered placements

All **343,095 placements per arm** passed the unfiltered midpoint and
conditioned R comparison with zero violations. These fresh windows use
8/4/4 heaps and the supplied trees before the two search fitting passes.
They can group short positive windows. Their counts do not measure
production dispatch. Oracle / A / B are scoring seconds as emitted by
`verify`, including audit work, excluded from the paired series.

| Directory | Sites | Offset | Count | Gate | A / B drops | Overlapping R checks | Oracle / A / B s | Peak bytes |
|---|---:|---:|---:|---|---:|---:|---|---:|
| resume-large-x1-a-aa | 144 | 0 | 2,048 | off | 0 / 0 | 0 | 2.52485375013 / 2.7041059169 / 2.7248853338 | 2124742656 |
| large-x1-b-dna | 120 | 199710000 | 321,047 | large | 301203 / 312788 | 721999 | 5.09252008377 / 1.066191833 / 0.822599666659 | 728989696 |
| resume-large-x1-b-dna | 1,536 | 0 | 20,000 | large | 18469 / 18835 | 54939 | 4.73309358396 / 2.79129833309 / 2.61239054101 | 3124576256 |

The resumed AA tree with four isolated zeros produced **zero finite
floors, broad queries, child probes or drops**. The reduced DNA window
retained one exploratory placement and two rechecked improvements.
Its minimum rank gap was 0.000197869732801. The full-site DNA check
had a minimum gap of 18.769229579. The reduced alignments take the
first 144 AA or 120 DNA columns without changing any labels. AA uses
the receipt's LG+R4 model with D = 2.20077 and L = 1.564, T = η = 0.

## Limits and next run

Keep the existing numerical qualifications for binary64, gradual
underflow and libm. The checks are empirical. They do not establish
a universal bound, convergence, a full neighborhood, a winning SPR
change in this prefix, or platform-independent timing. Longer scans
can retain the existing projection cache of up to 8 GiB in addition to
other allocations. An otherwise eligible fit that creates one isolated
zero takes the fixed masked path. This trial did not time integrated
AA or masked ranked searches.

Before considering adoption, repeat matched integrated prefixes on
bound cores across independent families, including later panels with
persistent ranks and unfavorable cutoffs. Measure both the time spent
scoring survivors and the extra grouping cost. Compare broad intervals alone
with the full hierarchy to isolate the value of child queries. Check completion through
shortlist restoration and fitted rescoring as well as fixed-work stops.
The parent owns Linux jobs, the implementation status entry and the
standing five-method comparison on the eventual integrated executable.
None ran here. No transfer or replay-cache experiment was started.

## Build identities

SHA-256 values identify this run. Mach-O binaries can encode the
temporary library location. Compare source hashes when rebuilding
elsewhere.

| Item | SHA-256 |
|---|---|
| Supplied `nni.cpp` | `3886069a6f86d25a6b5dd2a3905a38277162b89c9234d2f8627aa961be97d8ae` |
| Patched `nni.cpp` | `7686cd4f20fd033a56ac1d947a2b260e7d2a0394ce68fab80554e8f05191189a` |
| Trial diff | `ae1e725bdb566d822d1820a5fc74bc48a69d0feff42d5916d8b20fbd6a6255ba` |
| Hierarchy header | `1bd956cc792b50d838931f7d7a000006e58d79cf3cf9bcb34c9e172fa3956d54` |
| Standalone source | `05c86a379a74b6d2b4016985fbdca3b7dc32be3274515320db48f6d82c7c40af` |
| Common driver source | `c554bd5a57917a156e9ffd8ad3ae3dcf32af731bc831638424fdf09882779961` |
| A timed driver | `87a569b06f597df1c8553a36d7eee104de5511a7ed8a451184f3b9d9aef156de` |
| B timed driver | `d01a792220b17f1a8137a1890eaec99f8c72e787ec1c3653a56e2f8db0d6a266` |
| A CLI | `f5c04b0d8e517e7dbb5a05823fb34a1a874a873b7f24b77d3d66982f42dd2cd7` |
| B CLI | `91b74eee5631c1fefd5703cbd206cab8f820729cd0ce085db0df7d3c84d329f2` |
| Standalone executable | `a280995a2e65217d2a5af583bbfd00c03cf5dbc62cfe9dc8f7cb398753b67ef1` |

## Reproduction

Use the supplied project as `SRC`, an empty private temporary directory as
`W`, and the approved read-only fixture directory as `FIX`. Set `CMAKE` to
the supplied CMake 3.31.8 executable, `BEAGLE` to the pinned source and
`PY` to the supplied Python 3.12.16. Python only prepares and checks
development data and launches processes. All builds and test files stay
inside W. Use the same shell throughout.

<details>
<summary>Build the fixed core, apply the trial and run native checks</summary>

```sh
set -e
export SRC W FIX CMAKE BEAGLE PY
export TMPDIR="$W" CLANG_MODULE_CACHE_PATH="$W/clang-cache" PYTHONDONTWRITEBYTECODE=1
cd "$SRC"
mkdir "$W/src"
cp -R CMakeLists.txt cmake include src benchmarks tests examples assets schemas \
  licenses README.md LICENSE dependencies.lock.json THIRD_PARTY_NOTICES "$W/src/"
cd "$W"
cat >> src/CMakeLists.txt <<'CMAKE'

add_executable(clade_hierarchy benchmarks/streamed_spr/clade_hierarchy.cpp)
target_link_libraries(clade_hierarchy PRIVATE aioi_core)
set_target_properties(clade_hierarchy PROPERTIES CXX_EXTENSIONS OFF)
target_compile_options(clade_hierarchy PRIVATE -Wall -Wextra -Wpedantic -Wshadow)
add_test(NAME clade_hierarchy_self COMMAND clade_hierarchy --self-test)
CMAKE
"$CMAKE" -S src -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CMAKE" --build build --target aioi aioi_spr_boundary_tests --parallel 4
cp build/libaioi_core.a fixed.a
cp build/aioi build/aioi-fixed
cd "$W/src"
cp benchmarks/streamed_spr/clade_hierarchy.hpp src/search/
patch -F 0 -p1 < benchmarks/streamed_spr/clade_hierarchy.patch
cd "$W"
"$CMAKE" --build build --target aioi aioi_spr_boundary_tests clade_hierarchy --parallel 4
cp build/libaioi_core.a trial.a
build/aioi-fixed --version
build/aioi --version
"${CMAKE%/*}/ctest" --test-dir build --output-on-failure \
  -R '^(clade_hierarchy_self|spr_boundary)$' --parallel 2
build/clade_hierarchy --self-test
```

</details>

<details>
<summary>Verify and extract fixtures in scratch</summary>

```sh
cd "$W"
cmp "$FIX/linux.json" "$SRC/docs/validation/clade-linux-20261224.json"
"$PY" -B - "$FIX/inputs.tar.gz" <<'PY'
import hashlib, pathlib, sys, tarfile
a = pathlib.Path(sys.argv[1])
assert hashlib.sha256(a.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(a) as t:
    for m in t:
        p = pathlib.PurePosixPath(m.name)
        assert m.isfile() and not p.is_absolute() and ".." not in p.parts
    assert len(t.getmembers()) == 28
    t.extractall("inputs", filter="data")
for d in pathlib.Path("inputs").glob("*large-x1-*"):
    out = pathlib.Path("reduced") / d.name
    out.mkdir(parents=True)
    for f in ("start.nwk", "mapping.tsv", "species.nwk"):
        (out/f).write_bytes((d/f).read_bytes())
    k = 120 if d.name.endswith("dna") else 144
    rows = (d/"alignment.fa").read_text().splitlines()
    assert len(rows)==20000 and all(rows[i].startswith(">") and not rows[i+1].startswith(">") and
               len(rows[i+1]) == (1536 if k==120 else 768) for i in range(0, len(rows), 2))
    (out/"alignment.fa").write_text("".join((r if r.startswith(">") else r[:k])+"\n" for r in rows))
PY
```

</details>

<details>
<summary>Compile the common search driver and run the serial pairs</summary>

The driver reuses the probe's input reader and model constants. Its only
inference call is the core's `search_nni`. The scratch clock follows the
[production prefix test](clade-screen-production-20261223.md#real-compact-ranking).
Run from W.

```cpp
#define main hierarchy_main
#include "clade_hierarchy.cpp"
#undef main
#include <sstream>
#include <chrono>
using Clock=std::chrono::steady_clock;
std::size_t cap;
Clock::time_point spr;
double stop() {
    auto n=TimingSession::current()->counters()[size_t(TimingCounter::spr_candidates)];
    if(n && spr==Clock::time_point{}) spr=Clock::now();
    return n>cap ? 3601. : 0.;
}
int main(int argc,char** argv) try {
    check(argc==4,"Usage DIR dna|aa count");
    const auto x=load(argv[1],argv[2]);
    cap=number(argv[3]);
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood seq(x.data,x.model,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    check(seq.site_block_patterns()==seq.pattern_count(),"Incomplete patterns");
    SearchOptions o;
    o.topology_moves="spr";
    o.max_rounds=1;
    o.max_evaluations=500000000;
    o.nni_batching=false;
    o.spr_scoring_workers=8;
    const auto legal=SprCandidates(x.gene).unrestricted_size().value();
    const auto nni=NniCandidates(x.gene).size().value();
    TimingSession t(true);
    CpuBudget b({},process_cpu_seconds,3600.,stop);
    const auto cpu=process_cpu_seconds();
    const auto start=Clock::now();
    const auto r=search_nni(x.gene,seq,&dtl,0.,o);
    const auto end=Clock::now();
    const auto used=process_cpu_seconds()-cpu;
    b.finish_search();
    const auto count=[&](TimingCounter c){return t.counters()[size_t(c)];};
    const auto phase=[&](TimingPhase p){return t.phases()[size_t(p)].inclusive_ns;};
    const auto ns=[&](auto from){return std::chrono::duration_cast<std::chrono::nanoseconds>(end-from).count();};
    std::ostringstream out;
    out<<std::hexfloat<<r.starting_objective<<' '<<r.score.objective<<' '<<r.score.sequence
       <<' '<<r.score.reconciliation<<' '<<r.score.ascertainment_correction<<' '<<r.score.parameter_prior
       <<' '<<r.score.log_mad_root_weight<<' '<<r.evaluations<<' '<<r.topology_candidates<<' '
       <<r.accepted_moves<<' '<<r.spr_moves<<' '<<r.rounds<<' '<<r.completed_rounds<<' '
       <<r.completed_neighborhoods<<' '<<r.stop_reason<<' '<<r.budget_exhausted<<' '<<r.evaluation_allowance
       <<' '<<r.branch_updates<<' '<<r.root_candidates<<' '<<r.root_moves<<' '<<r.root_eta_evaluations
       <<' '<<r.rescue_candidates<<' '<<r.local_msc_selected<<' '<<r.local_msc_selection_rounds<<' '<<r.tree.root<<'\n';
    for(const auto& node:r.tree.nodes) {
        out<<std::quoted(node.label)<<' '<<node.length.value_or(-1.)<<' '<<node.parent.value_or(-1);
        for(auto child:node.children) out<<' '<<child;
        out<<'\n';
    }
    for(const auto& line:r.trace) out<<line<<'\n';
    std::cout<<std::setprecision(17)<<"sites="<<x.data.sites<<" patterns="<<seq.pattern_count()
       <<" legal="<<legal<<" eval="<<r.evaluations<<" topology="<<r.topology_candidates
       <<" branches="<<r.branch_updates<<" accepted="<<r.accepted_moves<<" spr_moves="<<r.spr_moves
       <<" zeros="<<std::ranges::count_if(r.tree.nodes,[](auto& n){return n.parent && n.length==0.;})
       <<" nni="<<count(TimingCounter::nni_candidates)<<" spr="<<count(TimingCounter::spr_candidates)
       <<" drops="<<count(TimingCounter::spr_dominated_bounds)<<" workers="<<r.spr_scoring_workers_used
       <<" stop="<<r.stop_reason<<" start="<<r.starting_objective<<" joint="<<r.score.objective
       <<" seq="<<r.score.sequence<<" rec="<<r.score.reconciliation<<" asc="<<r.score.ascertainment_correction
       <<" digest="<<sha256(out.str())<<" tree="<<sha256(canonical_newick(r.tree,false))
       <<" ns="<<ns(start)<<" spr_ns="<<ns(spr)<<" branch_ns="<<phase(TimingPhase::branch_optimization)
       <<" mid_ns="<<phase(TimingPhase::spr_midpoint_scoring)<<" cpu="<<used<<" peak="<<process_peak_bytes()<<std::endl;
    check(r.budget_exhausted && r.stop_reason=="max-wall-seconds" && !r.completed_neighborhoods &&
          std::isfinite(r.score.objective) && count(TimingCounter::spr_candidates)==cap+1 &&
          r.topology_candidates==nni+cap+1 && r.spr_scoring_workers_used<=8,"Wrong stop");
} catch(const std::exception& e) {std::cerr<<e.what()<<std::endl;return 1;}
```

Save this as `driver.cpp` and run the following commands.

```sh
c++ -std=c++20 -O3 -DNDEBUG -Isrc/include -Isrc/benchmarks/streamed_spr -c driver.cpp -o driver.o
for arm in fixed trial
do
  c++ -std=c++20 -O3 -DNDEBUG -Wl,-rpath,"$PWD/build/lib" driver.o "$arm.a" \
    build/lib/libhmsbeagle.1.dylib -o "$arm"
done
cat > pairs.py <<'PY'
import os,time,sys,pathlib,json
p=pathlib.Path
ref=None
for i,order in enumerate(['BA','AB','BA','AB','BA']):
    for arm in order:
        exe={'A':'fixed','B':'trial'}[arm]
        args=['./'+exe,'inputs/resume-large-x1-b-dna','dna','641024']
        with open(f'out{i}{arm}','x') as out,open(f'err{i}{arm}','x') as err:
            stamp=time.strftime("%H:%M:%S")
            a=time.monotonic_ns()
            pid=os.fork()
            if pid==0:
                os.dup2(out.fileno(),1)
                os.dup2(err.fileno(),2)
                os.execv(args[0],args)
            _,status,u=os.wait4(pid,0)
            elapsed=time.monotonic_ns()-a
        line=p(f'out{i}{arm}').read_text().strip()
        print(i,arm,stamp,time.strftime('%H:%M:%S'),elapsed,round(u.ru_utime*1e6),round(u.ru_stime*1e6),u.ru_maxrss,line,flush=True)
        assert status==0 and not p(f'err{i}{arm}').stat().st_size
        d=dict(s.split('=') for s in line.split())
        assert int(d['drops'])>0 and int(d['zeros'])==0 and d['workers']=='8' and d['branches']=='39689'
        if ref is None: ref=(d['tree'],d['digest'])
        assert (d['tree'],d['digest'])==ref
PY
"$PY" -B pairs.py > pairs.log
```

</details>

<details>
<summary>Reproduce the separate instrumented checks</summary>

The following builds use the corresponding archive with its search object
supplied separately. Each scratch translation unit adds observation only.
The counters and rank exports are absent from the patch and timed cores.

```sh
cd "$W"
cat > instrument.py <<'PY'
from pathlib import Path
import os
for name,root in [('fixed',Path(os.environ['SRC'])),('trial',Path('src'))]:
    s=(root/'src/search/nni.cpp').read_text()
    def sub(a,b):
        global s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    s='#include <iostream>\n'+s
    at='if(track_work&&!size) work.observe(candidates.completed_prune_entries());'
    sub(at,at+"""
                if(clade && compact_ranked && ordinal && readout==panel.size()) {
                    std::cerr<<"end "<<ordinal<<" drops "<<TimingSession::current()->counters()[std::size_t(TimingCounter::spr_dominated_bounds)]<<'\\n';
                    for(unsigned k=0;k<3;++k) {
                        auto h=spr_prefixes[k];
                        std::sort(h.begin(),h.end(),[k](auto& a,auto& b){
                            return detail::candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
                        });
                        for(const auto& e:h)
                            std::cerr<<"rank "<<ordinal<<' '<<k<<' '<<e.ordinal<<' '<<e.move.pruned<<' '<<e.move.target
                                     <<std::hexfloat<<' '<<e.score.objective<<' '<<e.score.sequence<<' '<<e.score.reconciliation
                                     <<' '<<e.score.ascertainment_correction<<' '<<e.score.parameter_prior<<'\\n';
                    }
                }""")
    at='if((sequence_score||reconciled)&&score.objective>=original_score-1e-6 && contender) {'
    sub(at,at+'\n                if(placement) std::cerr<<"recheck "<<placement->pruned<<" "<<placement->target<<"\\n";')
    at='if(seed) floors.assign(limit,-INFINITY);'
    sub(at,'std::cerr<<"start "<<ordinal<<" n "<<limit<<" ranked "<<compact_ranked<<" states "<<seq.current_substitution().states<<" mask "<<std::count(clade_protected.begin(),clade_protected.end(),1)<<"\\n";\n                    '+at)
    at='ranks[k]=detail::candidate_component(spr_prefixes[k].front().score,k);'
    sub(at,at+"""
                            std::cerr<<"cut "<<ordinal<<std::hexfloat<<' '<<screen.incumbent
                                     <<' '<<ranks[0]<<' '<<ranks[1]<<' '<<ranks[2]<<'\\n';""")
    at='Candidate candidate{score,model.eta,"spr",move};'
    sub(at,at+"""
                if(clade && compact_ranked)
                    std::cerr<<"row "<<ordinal<<' '<<move.pruned<<' '<<move.target<<std::hexfloat
                             <<' '<<score.objective<<' '<<score.sequence<<' '<<score.reconciliation
                             <<' '<<score.ascertainment_correction<<' '<<score.parameter_prior
                             <<' '<<screened[readout-1].value()<<'\\n';""")
    if name=='trial':
        sub('const bool complete=hierarchical','detail::CladeHierarchy stats;\n                        const bool complete=hierarchical')
        sub('detail::CladeHierarchy{}.floors','stats.floors')
        at='if(!complete) {stop_cpu();return false;}'
        sub(at,at+"""
                        std::cerr<<"hierarchy "<<hierarchical<<" broad "<<stats.broad<<" probes "<<stats.probes
                                 <<" opened "<<stats.opened<<" stopped "<<stats.stopped<<" capped "<<stats.capped<<'\\n';""")
    Path(name+'_audit.cpp').write_text(s)
PY
cat > validate.py <<'PY'
from pathlib import Path
import math
def read(arm):
    rows,cut,ranks={},{},{}
    for line in Path(arm+'.counters').read_text().splitlines():
        v=line.split()
        if v[0]=='row':
            i=int(v[1])
            assert i not in rows and all(math.isfinite(float.fromhex(t)) for t in v[4:])
            rows[i]=v[2:]
        if v[0]=='cut':
            cut[int(v[1])]=list(map(float.fromhex,v[2:]))
        if v[0]=='rank':
            ranks.setdefault((int(v[1]),int(v[2])),[]).append((int(v[3]),v[4:]))
    assert sorted(cut)==[1024,321024] and len(ranks)==9
    return rows,cut,ranks
a,c,h=read('fixed')
b,d,g=read('trial')
assert (c,h)==(d,g) and len(a)==641024-622072 and len(b)==641024-634443
assert b.keys()<=a.keys() and all(b[i]==a[i] for i in b)
def score(i):
    return list(map(float.fromhex,a[i][2:5]))
for end in (1024,321024,641024):
    order=sorted(i for i in a if i<end)
    for k,n in enumerate((32,8,8)):
        order.sort(key=lambda i:score(i)[k],reverse=True)
        assert h[end,k]==[(i,a[i][:-1]) for i in order[:n]]
        if end in c: assert score(order[n-1])[k]==c[end][k+1]
gaps=[]
for i in a.keys()-b.keys():
    assert i>=1024 and a[i][3]==a[i][-1]
    v=score(i)
    f=c[1024 if i<321024 else 321024]
    gaps.append([x-y for x,y in zip(f,[v[0]]+v)])
    assert all(y<x-1e-6 for x,y in zip(f,[v[0]]+v))
print('matched',len(b),'extra',len(gaps),'min gaps',list(map(min,zip(*gaps))))
for arm in ('fixed','trial'):
    ref=Path('out0'+('A' if arm=='fixed' else 'B')).read_text()
    assert ref.split(' ns=')[0]==Path(arm+'.audit').read_text().split(' ns=')[0]
PY
"$PY" -B instrument.py
for arm in fixed trial
do
  c++ -std=c++20 -O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1 \
      -DAIOI_ENABLE_COMPACT_TIPS=1 -DAIOI_NATIVE_AVX20_ENABLED=0 \
      -Isrc/include -Isrc/src/search -Isrc/cmake -I"$BEAGLE" -Wl,-rpath,"$PWD/build/lib" \
      "${arm}_audit.cpp" driver.o "$arm.a" build/lib/libhmsbeagle.1.dylib -o "${arm}_audit"
  "./${arm}_audit" inputs/resume-large-x1-b-dna dna 641024 > "$arm.audit" 2> "$arm.counters"
  grep -Ev '^(rank|row) ' "$arm.counters"
  grep -E '^(rank|recheck) ' "$arm.counters" > "$arm.ranks"
  wc -l "$arm.ranks"
  cat "$arm.audit"
done
cmp fixed.ranks trial.ranks
shasum -a 256 *.ranks
"$PY" -B validate.py

build/clade_hierarchy reduced/resume-large-x1-a-aa aa 0 2048 verify 8
build/clade_hierarchy reduced/large-x1-b-dna dna 199710000 321047 verify 8
build/clade_hierarchy inputs/resume-large-x1-b-dna dna 0 20000 verify 8
```

</details>

<details>
<summary>Additional native tests and sanitizer checks</summary>

```sh
cd "$W"
"$CMAKE" --build build --parallel 3 --target aioi_spr_stream_tests \
  aioi_streaming_allocation_tests aioi_parallel_spr_reconciliation_tests \
  aioi_sequence_candidate_tests aioi_candidate_dp_tests
"${CMAKE%/*}/ctest" --test-dir build --parallel 2 --output-on-failure \
  -R '^(spr_stream_correctness|streaming_allocation_recovery|parallel_spr_reconciliation|sequence_candidate_correctness|candidate_dp_correctness)$'
"$CMAKE" -S src -B san -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON
"$CMAKE" --build san --target clade_hierarchy --parallel 3
UBSAN_OPTIONS=halt_on_error=1 "${CMAKE%/*}/ctest" --test-dir san --output-on-failure \
  -R '^clade_hierarchy_self$'
"$CMAKE" --build san --target aioi_spr_boundary_tests --parallel 3
UBSAN_OPTIONS=halt_on_error=1 "${CMAKE%/*}/ctest" --test-dir san --output-on-failure -R '^spr_boundary$'
```

</details>
