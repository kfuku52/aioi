# Sequential adaptive η screens, 23 December 2026

Standalone [probe](../../benchmarks/streamed_spr/sequential_eta.cpp) on
aioi 0.1.60-dev, snapshot `df8d76bd`. No source patch or dispatch change.

**Keep the two-table approach experimental.** On the controlled 204-tip
walk, two of eight screens could reuse scores. Median screen time fell
22.6%, or 19.7% including serial survivor profiles. One of those two
opportunities was a deliberate rescan. Tables saved nothing on five changed
layouts. Only one of 53 post-fit ML replays reused score columns.

## What runs

The [earlier experiment](incremental_eta-20261223.md) processed six
known trees for each knot. Here the next tree is only materialized after
the previous screen and all its surviving fits finish. Each pass computes
a feasible incumbent afresh. Both arms call the integrated
[`RootEtaScreen::compute`](../../include/aioi/detail/root_eta_screen.hpp)
with its original 32-point grid, stride four, adaptive refinement,
prior maxima, strict margin and ordered cutoff from earlier starts.
The degree uses the cherry count from the suppressed adjacency, just
as in `RootProfileWorkers::prepare_screen`.

* **cold** calls `RootEtaScreen::sample` on every request. This includes
  the η = 0 path and native masked positive columns.
* **hot** keeps the most recent two different layouts. A hit replaces
  only the sampler's score vector. A page contains just the previous
  pass's columns for that layout, at most 32 knots and six starts.
  Every pass recalculates starts and bounds and replaces its page.
* **hybrid** adds two persistent `positive_nni_worker` objects for
  unmasked misses at grid indices 0 and 4. Each calls
  `candidate_root_likelihoods` with one join lane. Its native directional
  cache keys the mapped species and recursively ordered child tokens.
  All root joins still run on such misses. Other misses use cold sampling.
  A matching start runs in a later wave.

For each native edge in ordinal order the key records **both** directed
outputs, smaller node index first. A terminal records its exact mapped
species. Internal records give both incoming directions in adjacency
order, excluding the recipient. Equality of this whole vector fixes
the ordered dependencies down to the leaves,
including the grandchildren for X1. Swapping equivalent tips can leave
this vector identical. A changed operand order can force a miss even
when the resulting scores happen to agree. Gene lengths do not enter
constant undated DTLX. Neither a hash nor a topology identifier authorizes
a hit. Each generation owns a single immutable backend and mapping.
Replacing rates, species, observation probabilities, mapping, origin,
conditioning or solver requires a new generation, including both windows.

Within a page the η must compare equal and the requested positions must
match exactly. Unrequested entries must be NaNs. A changed mask triggers
a fresh native request, with no speculative filling. Column writers own
separate lanes and read only the preceding page. A missing column, wrong
length, nonfinite requested score, non-NaN unused entry, cancellation or
expired deadline fails the pass. Futures join before unwind,
and failure drops both pages and windows. A production implementation
would need the existing ordinary fallback and ordered deadline handling.
No new omission is inferred on uncertainty.

Survivors run the actual `profile_root_eta_impl` with the returned seeds,
in native cursor order on one backend. The incumbent wins ties under
the existing strict 1e-8 improvement rule. Omitted roots charge 32 plus
the distinct starts, survivors 32 plus their actual profile trials.
Each pass receives exactly 64 trials per root in timed runs. The
production scheduler's `root_eta_bound_scores` counts requested samples
even on callback hits. The probe separately counts newly evaluated
root × η cells. Production counters and logical charges are unchanged.

## Reproduce

Use a disposable copy, a local BEAGLE source tree in `BEAGLE`, and
`DATA` containing the two fixture directories. The three files per
fixture (`species.nwk`, `mapping.tsv`, `start.nwk`) matched the six
[reference hashes](ordered-dtlx-roots-inputs-20261220.json). No original
alignment is needed. Build from the project root.

```sh
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/sequential_eta.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --target probe aioi_inside_reuse_tests aioi_directional_root_tests -j3
ctest --test-dir build --output-on-failure -R '^(inside_reuse_correctness|directional_root_correctness)$'
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
build/probe --self-test
```

Arguments are `scaled|DATA_DIR T workers walk|neighbors mode repeats warmups [tips]`.
T must be positive and the native positive-transfer solver eligible with
contraction bound below .8. D = .1, L = .2, uniform origin, detection
one, ascertainment on. Start at η = .35. Set nonroot lengths to .075
and use a deterministic 12-site JC alignment for the common sequence
term. These are reconciliation experiments, with no GTR or LG fit.
`scaled` has 204 genes in 68 triplets and 256 species. Triplet k maps
to floor(256 j / 68), where j exchanges residues 1 and 2 modulo eight
in the balanced tree. For external inputs, optional `tips` (121–10000)
retains sorted labels at zero-based floor(10000 i / tips), suppresses
unary nodes and keeps all 1,000 species.

* `neighbors` screens the input, independent native NNI moves 1, 60,
  119, 178, 237 and the first radius-four SPR of the input. Each
  uses the initial η. This is a serial control against the previous
  move list.
* `walk` applies the same move ordinals to each preceding tree and
  carries the winning η forward. Pass 7 repeats the last tree.
  Scripted moves preserve the input orientation for the next edit.
* Single modes are `cold`, `hot`, `hybrid`. Paired modes are
  `cold-hot`, `hot-cold`, `cold-hybrid`, `hybrid-cold`. The first
  measured pair follows the mode name and subsequent pairs alternate.
  Each arm starts empty. Repeats range from 1–100, warm-ups 0–100
  with nonpositive repetition numbers.

For full 10k runs on Linux, use one CPU allocation per paired process.
Omit the optional tip count. Replace .1 and 8 to vary T and scoring
concurrency. The production scheduler still launches up to eight tasks
per wave. A semaphore limits concurrent column calls to 1–8 (1–2 on
Mac), with one backend per native lane. Only width eight corresponds
to normal large-screen concurrency.

```sh
for name in large-x1-b-dna large-x1-a-aa
do
    build/probe --layouts "$DATA/$name" > "$name.layouts"
    build/probe "$DATA/$name" .1 8 walk cold-hot 2 0 > "$name.walk.tsv"
    build/probe "$DATA/$name" .1 8 walk hybrid-cold 2 0 > "$name.hybrid.tsv"
    build/probe "$DATA/$name" .1 8 neighbors cold-hot 2 0 > "$name.neighbors.tsv"
done
```

Require exit zero, final `PASS`, seven or eight passes and one total
per arm. Each arm compares the complete ordered binary records with
the first arm, including warm-ups. The SHA-256 covers the incumbent
objective, each omission byte, survivor trial byte and fitted η,
reconciliation and objective, then the ordered seed η and scores,
then each lane's columns in call order including η and NaN holes.
Doubles are serialized as little-endian binary64. The digest is for
external comparison only.

| TSV tag | Fields after tag, in order |
|---|---|
| pass | repetition, mode, zero-based pass, digest, start list, winning edge (one-based, 0 retains incumbent), η, objective, charge, requested, masked subset of requested, physical, cumulative directional hits, retained bytes, screen wall s, survivor phase wall s, screen CPU s, survivor phase CPU s, omitted roots |
| total | repetition, mode, requested, physical, charge, screen wall s, survivor phase wall s, screen CPU s, maximum retained bytes, cumulative process peak RSS bytes, survivor phase CPU s |

Screen timing includes the edge list, degree, cache lookup, lane backend
construction, sampling, common audit copies, bounds and page publication.
The second phase includes ordered traversal and survivor fits. The sums
exclude input, generation setup and destruction, tree edits, incumbent
scoring, final cleanup, digesting, comparison and output. Use separate
processes for peak RSS and an independent score diff.

```sh
for mode in cold hot hybrid
do
    build/probe scaled .1 2 walk "$mode" 1 0 > "$mode.tsv"
    awk -F '\t' '$1=="pass"' "$mode.tsv" | cut -f4-12,20 > "$mode.scores"
done
diff -u cold.scores hot.scores
diff -u cold.scores hybrid.scores
```

## Mac measurements

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8, C++20 Release
(`-O3 -DNDEBUG`), BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`.
Shared host, no affinity. Each command ran its arms serially. Exclude
repetition zero. Numbers below are separate medians of measured arms
in seconds. Combined wall is the median of per-arm sums. Screen ranges
show min–max. CPU is process user plus system time.

```sh
build/probe scaled .1 2 walk cold-hot 4 1 > walk.tsv
build/probe scaled .1 2 walk hybrid-cold 4 1 > windows.tsv
build/probe "$DATA/large-x1-b-dna" .1 2 neighbors cold-hybrid 4 1 160 > dna.tsv
build/probe scaled .001 1 neighbors hot-cold 2 1 > small.tsv
build/probe "$DATA/large-x1-b-dna" .1 2 neighbors hot-cold 2 1 160 > nohit.tsv
build/probe "$DATA/large-x1-a-aa" .1 2 walk cold-hot 1 0 128 > aa.tsv
```

| Case | Mode | Screen wall (range) | Screen CPU | Survivor wall | Combined wall | Physical / requested |
|---|---|---:|---:|---:|---:|---:|
| walk | cold | 3.968 (3.939–4.032) | 7.457 | .589 | 4.557 | 45,368 / 45,368 |
| | hot | 3.071 (2.994–3.137) | 5.696 | .591 | 3.660 | 34,433 / 45,368 |
| windows | cold | 3.960 (3.912–4.289) | 7.434 | .596 | 4.556 | 45,368 / 45,368 |
| | hybrid | 3.030 (2.935–3.141) | 5.569 | .596 | 3.625 | 34,433 / 45,368 |
| dna | cold | 12.422 (12.061–13.688) | 23.117 | 3.195 | 15.617 | 31,066 / 31,066 |
| | hybrid | 12.623 (12.620–12.723) | 22.920 | 3.329 | 15.950 | 31,066 / 31,066 |
| small | cold | 6.973 (6.922–7.024) | 6.914 | .430 | 7.403 | 39,750 / 39,750 |
| | hot | 5.965 (5.823–6.108) | 5.902 | .414 | 6.380 | 34,072 / 39,750 |
| nohit | cold | 12.611 (12.568–12.654) | 23.363 | 3.141 | 15.753 | 31,066 / 31,066 |
| | hot | 12.464 (12.446–12.482) | 23.108 | 3.132 | 15.596 | 31,066 / 31,066 |
| aa | cold | 11.460 | 21.350 | 2.534 | 13.994 | 28,339 / 28,339 |
| | hot | 10.043 | 18.584 | 2.517 | 12.560 | 25,050 / 28,339 |

All 128 measured pass pairs and 37 warm-up pass pairs matched.
B's table-only runs had no hits. Treat the 1.2% wall reduction as noise.
On A, only pass 7 saved cells, 3,289 of 3,542. Both arms omitted
2,008 / 2,024 roots and charged 75,035. This single pair is descriptive.

Each 204-tip walk omitted 3,230 / 3,240 roots and charged 119,987
trials. The nine coarse columns and five starts requested 45,360
cells plus eight adaptive cells. On pass 1 the same-species NNI
preserved the ordered layout while the carried η changed to
0.098379401624944893. Only the 405 current-start scores needed
evaluation. On pass 7 all 5,670 scores came from cache. Median screen
wall on those two passes fell from .492 to .069 s and .489 to .001 s.
For passes 2–6 combined it **rose** from 2.485 to 2.498 s. Overall hot
screen wall fell 21.7–24.0% in all four pairs, with 23.6% lower median
screen CPU. The one-worker T = .001 control omitted 2,828 / 2,835,
charged 104,963, and saved 14.4% median wall with one match and
no scripted rescan.

Hybrid reduced walk screen medians 23.5% wall and 25.1% CPU relative
to its own cold run. Across the five changed layouts, 2,010 directional
hits accompanied 2.458 → 2.446 s wall. The two walk sessions do not
establish a reliable incremental speedup from the windows. In the
160-tip B subset all seven layouts differed. All arms omitted
2,205 / 2,219 and charged 82,253 trials. Hybrid recorded 1,872
directional hits yet ran slower in three of four pairs, with 1.6%
higher median screen wall and .9% lower CPU. Paired wall savings
were +7.1%, −2.9%, −4.7%, −.4%. The first cold arm was also the
slowest. Uneven scheduling and window construction or retention
costs can outweigh the small reduction in work at two knots.
An initial single cold-hot pilot on B without warm-up gave 11.287
and 11.452 s screen wall.

## Memory and safeguards

At 19,997 roots each retained page needs at most 38 × 19,997 doubles
plus twice that root count in eight-byte direction records. The
two-page maximum payload is 12.21 MiB. The probe checks capacities
against 14 MiB. One replacement page can coexist during construction.
The peak retained payload on the scaled walk was 106,920 bytes hot,
or 23.32 MiB hybrid including the backend-reported windows. In isolated
walk processes the respective cold, hot and hybrid RSS peaks were
50.45, 51.70 and 73.81 MiB. All three score-only files shared SHA-256
`6ae50a1e98e19a0f48e6febb96e65840e96b06d64f7206d41c7be64401e73728`
on this build.
The B subset retained only 81,152 bytes hot but 98.93 MiB hybrid.
The B hybrid paired process peaked at 280.36 MiB. RSS is cumulative
and includes the verification records. Window hit counts include
within-table hits as well as any inter-tree hits.

Admission reserves 512 MiB shared, 1,536 MiB native workspace plus
256 MiB overhead per active column, and 640 MiB each for two optional
windows even for cold. This is 5.25 GiB at two workers and 15.75 GiB
at eight. It checks each window's reported memory and rejects peaks
at or above 6 GiB on Mac and 18 GiB elsewhere. This estimate and
post-pass RSS check do not impose an OS hard limit. The actual search
would have to account for concurrent sequence work and allocator
retention. Two windows like the earlier 402.6 MiB workers could add
about 805 MiB at 10k.

## Validation and reachability

The first four timing commands preceded the last self-test and layout
CLI additions. A clean Release build reproduced the ordered walk records
and passed `--self-test` twice in 13.94 and 13.95 s with identical output.
A C++20 syntax check with warnings enabled flagged only the existing omitted `eta_hint`
initializer in `nni.cpp:773`. The native `inside_reuse_correctness`
and `directional_root_correctness` CTests passed in 38.57 and 4.48 s.
On the 68-tip, 256-species adaptive fixture the test verified 1,874
samples including 12 masked cells, 128 / 133 omissions and 4,966
logical trials. Repeating needed zero new samples. Penalties 1.19588988
and 1.19589008 respectively kept and omitted the first edge despite
the same cached columns. A one-ULP change with the old η as hint
required 137 new samples. Duplicate .2 starts kept their native order.
Reversing every child order, then swapping mapped tips, forced misses.
Different D, T, L, detection and mapping generations matched their own
fresh oracles and changed the original record. The 204-tip checks
include equal-layout NNI and distinct SPR topologies that share an
ordered layout, plus a changed-layout SPR.

The test rejects one trial below admission, one byte below its reserve,
a CPU limit, an active memory plan and a wall allowance of 899 s.
A pre-set cancellation and an injected parent deadline after sample
work both rejected publication. Each retry recomputed all samples.
Cancellation is polled at column boundaries and during survivor fitting.
An already running kernel can finish. Separate CLI checks rejected
T = 0, zero workers, eight Mac workers and unknown modes or switches.

**Full-size opportunity check.** `--layouts` runs no likelihoods. Its
columns are walk flag, move index, equality with the input, and equality
with either resident layout. Across the six edits excluding the artificial
rescan, B had 0 / 6 resident hits for neighbors and 1 / 6 for the walk
(move 237). Independent move 237 matched the input after eviction.
A had 1 / 6 in each path (move 1). Some same-species swaps with
matching scores in the prior study change the ordered direction
records and miss here.

**Default dispatch cannot execute these scripted trajectories.**
The [CLI](../../src/cli/analysis.cpp) defaults to one thread. The
large [worker pool](../../src/search/nni.cpp) needs eight workers,
8,192–16,384 tips, constant undated DTLX with free η, four FreeRate
categories, no invariant category or MAD, default caches, no CPU or
memory plan, 511–2,047 species nodes, positive T and the eligible tree
solver. Screening also needs nearest rounding, contraction below .8,
a finite incumbent, ≥900 wall seconds or no deadline, and ≥1,279,808
remaining trials at 10k. The diagnostic directly enters the large
scheduler on smaller trees and uses a serial survivor consumer.

The η-zero boundary search disables profiling. Main ML can profile from
η = 0 after parameter activation at a stall or by round six. The positive
restart is a separate generation. Only the active incumbent scan and
a conditional post-fit rescan construct free-η pools. Candidate root
refinement uses fixed η and can already share a local directional worker.
Ordinary active moves refit each round. Adaptive SPR can leave intervals
between fits, but each D/T/L change prevents reuse. An accepted reroot
can also reorder inputs. The existing production pool expires every
scan. There is no default cross-scan cache.

## Post-fit ML replay

A separate scratch observer ran the native NNI `search_joint` with
branch lengths fixed, JC, free η and ML fitting of D/T/L. At each
successful fit it immediately replayed the returned tree, rates and η
through cold and hybrid, using independent backends and sequence state.
Neither result entered search. This covers post-fit states only. At 32
genes and 61 roots the observer invokes large screening directly.

Search stopped at `no-improving-tested-move` in 57 rounds with 56
accepted moves, 60,483 search evaluations and objective
−818.14382441614066. All 53 fits had eligible positive T, 15 had
η = 0 and all 53 byte comparisons passed. Of 52 transitions, 50
changed rates. Fit 37 retained rates and changed layout, yielding
56 directional hits. Fit 53 repeated fit 52's layout and reused
all 793 requested cells. Totals were 44,365 cold and 43,572 hybrid
physical samples, a 1.79% saving. With the replay block disabled, all
53 fit lines and the final search summary matched byte for byte.
Synthetic JC, small size and nonadaptive fitting limit extrapolation.

To repeat this auxiliary check, put this code in
`benchmarks/streamed_spr/replay.cpp` **only in scratch**. Add the
same CMake target as above with `replay` in place of `probe` and
`replay.cpp` in place of `sequential_eta.cpp`. Reconfigure, build
with `cmake --build build --target replay -j3` and run `build/replay`.

```cpp
#define main benchmark_main
#include "sequential_eta.cpp"
#undef main
#include "aioi/parameters.hpp"

int main() {
    auto in=load("cutoff",.1);
    in.gene=parse_newick(balanced(0,32)+";",false);
    for (auto& v : in.gene.nodes) if (v.parent) v.length=.075;
    std::erase_if(in.mapping,[](const auto& kv){return std::stoi(kv.first.substr(1))>=32;});
    auto seq=sequence(in), replay=sequence(in);
    auto dtl=std::make_unique<UndatedDtl>(in.species,in.quality,in.mapping,in.rates);
    SearchModel m{seq,dtl.get(),.35,{},{},0.,true};
    ValidationReport r;
    r.species_tree=in.species; r.quality=in.quality; r.mapping=in.mapping;
    r.reconciliation="DTLX"; r.dtl_mode="undated"; r.model=parse_model("JC",Datatype::dna);
    SubstitutionParameters s;
    ParameterEstimator fit(r,in.mapping,"uniform",true,true,s,in.rates,dtl,m);
    std::unique_ptr<Generation> cache;
    std::cout<<std::setprecision(17);
    m.fit_parameters=[&](const Tree& tree, JointScore& score, std::size_t& count, std::size_t budget){
        auto old=in.rates;
        if (!fit.fit_reconciliation(tree,score,count,budget)) return false;
        const auto [d,t,l]=in.rates;
        if (d!=old.duplication || t!=old.transfer || l!=old.loss) cache.reset();
        const double bound=dtl->linear_solver_statistics().contraction_bound;
        std::cout<<"fit "<<count<<' '<<d<<' '<<t<<' '<<l<<' '<<m.eta<<' '<<bound<<' '<<score.objective<<std::endl;
        if (dtl->supports_positive_nni_workers() && bound<.8) {
            if (!cache) cache=std::make_unique<Generation>(in,2,"hybrid");
            auto a=Generation(in,2,"cold").run(tree,replay,m.eta);
            auto b=cache->run(tree,replay,m.eta);
            check(a.proof==b.proof,"ML replay");
            std::cout<<"matched "<<sha256(b.proof)<<' '<<b.requests<<' '<<b.physical<<' '<<b.hits<<std::endl;
        }
        return true;
    };
    SearchOptions opt;
    opt.optimize_branches=false;
    opt.max_evaluations=10000000; opt.max_rounds=100;
    opt.root_search="all";
    const auto result=search_joint(in.gene,m,opt);
    std::cout<<result.stop_reason<<' '<<result.rounds<<' '<<result.accepted_moves<<' '
             <<result.evaluations<<' '<<result.score.objective<<std::endl;
}
```

## Next run

Measure eligible screen counts and exact generation and layout
transitions in real 10k ML before changing production. Compare isolated process peaks and full
ordered traces including deadline and budget tails. Revisit windows
only if the CPU benefit justifies their memory. Full 10k scoring, Linux
measurements, production integration, full regression tests, Python
oracles and the same-binary standing comparison remain separate work.
