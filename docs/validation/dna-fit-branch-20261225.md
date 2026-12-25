# DNA FreeRate fits and branch sweeps

25 December 2026 JST · aioi 0.1.61-dev · snapshot `08c625a9` · M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15.2–15.3 · RQ-08–12

**Refit CPU fell in all ten measured Mac replays** with median paired
savings of 11.0% on mosaic and 9.6% on skew. Branch wall time rose in
six pairs. The [trial](../../benchmarks/streamed_spr/dna_fit_branch.patch)
needs GCC 13.2 measurements on eight Xeon 6966P-C cores before adoption.
The [production Linux hour](complex-linux-20261225.md#where-the-hour-went)
on `fc6f4930` spent 902.5 / 828.3 s fitting and 933.6 / 991.1 s on branches.

## Dispatch

* **Fitting.** Two workers per rate divide the full postorder by estimated
  work. One prunes a forest of complete subtrees. The other processes
  independent nodes, waits on the category latch and uses the saved roots
  for their ancestors. Linux extends grouped projections to DNA. The
  vector product processes four adjacent states in order.
* **Work per model.** Removing the second site band halves transition
  requests to 79,992 before cache hits. Parent classes per category fell
  from 3,332,725 to 3,050,598 on mosaic and 3,397,290 to 3,126,622 on skew.
  Every probe resets transition keys. Apple still pairs initial gradient
  probes in separate four-worker workspaces.
* **Branches.** Workers integrate root sites after pruning their paths.
  The caller sums in pattern order with up to 16 KiB of scratch. Each
  outside slice follows cache misses through propagation, basis projection
  and category normalization. The latter now counts in `edge_outside`.
  Apple uses one outside worker and Linux eight. Packed trials, charges,
  deadlines, acceptance and rollback stay unchanged.

Scheduling requires eight requested threads, shared native roots, ordered
FP controls and no blocking, memory budget or CPU limit. Ordered AppleClang
21 arm64 and stock GCC 13 Linux x86-64 Release qualify. Linux requires
runtime AVX for the split and outside. The GTR+R4 split needs ≥8,192 tips
and 512–2,048 patterns. The fit keeps two bands if planning runs out of
memory, joins exceed 64 or the critical path exceeds 56% of estimated work.
Zero rates and extreme scales keep the identity and log paths.

Branch scheduling needs ≥4,096 tips. Outside needs 513–2,048 patterns,
four positive rates and weights, bounded observations and ≤63 edges.
Root work needs 512–2,048 patterns and the root last in the batch.

## Full-size controls

A is the snapshot and T includes only the patch. The [two DNA inputs](complex-inputs-20261225.md)
each have 10,000 genes, 1,000 species and 1,536 sites, all distinct.
Mosaic and skew had 553,856 and 554,419 gaps. The archive matched SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
and all ten members matched the [receipt](complex-linux-20261225.json).
All runs used eight threads and fresh processes with `OMP_NUM_THREADS=1`
and `OPENBLAS_NUM_THREADS=1`.

### Production CLI

Use the [Linux command](complex-linux-20261225.md#reproduction) for
`dna`, `GTR+R4`, DTLX ML, cap 655,360 and wall limit 1,300 s.
One pass per case and arm ran A mosaic, A skew, T skew, T mosaic without warm-up.
Wall uses a monotonic clock. CPU and peak RSS come from `wait4`.
Timers overlap. Builds and tests ran concurrently with parts of this
series. Host load varied.

| A / T | Wall s | CPU s | MiB | Fit s | Gradient s | Branch s | Verify s | Outside s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 193.96 / 193.67 | 230.03 / 214.25 | 3406 / 2972 | 39.25 / 40.58 | 25.54 / 27.01 | 127.87 / 111.13 | 83.03 / 72.06 | 18.85 / 14.59 |
| Skew | 165.38 / 280.47 | 246.87 / 240.12 | 2790 / 2742 | 46.14 / 86.80 | 28.23 / 61.36 | 102.82 / 156.75 | 67.50 / 99.84 | 14.90 / 22.81 |

CPU fell 6.86% and 2.73%. Wall changed by −0.15% and +69.59%.
Even the unchanged skew edge evaluation timer rose from 9.16 to 16.32 s.
From the last SPR probe to the initial fit update, progress snapshots showed
112.9 / 103.4 and 136.1 / 124.2 CPU s, including intervening work.

All four stopped with feasible results at the cap (exit 6). Each arm spent
491,520 evaluations in the boundary stage and 163,840 in the main stage.
Within each pair the length-bearing tree and eight-row trace were byte
identical. All 76 counters, fitted parameters, scores, verification and
1,005 warnings matched. The warnings include 1,000 complete-detection
notices. Only runtime, arguments and wall-budget metadata differed.
Search stopped before root scans. No convergence claim follows.

| Case | Branch updates | Sequence | Reconciliation | Joint | Tree SHA-256 prefix |
| --- | ---: | ---: | ---: | ---: | --- |
| Mosaic | 32,705 | −4,955,811.720453 | −29,662.247177 | −4,985,473.967630 | `47d0d70b8b6d058d` |
| Skew | 32,498 | −4,887,035.978561 | −39,174.970808 | −4,926,210.949369 | `65767e7430281997` |

### Branch and refit replay

The [driver](#replay-driver) runs the branch optimizer from the
start tree with a 32,768 cap. It then gives the ordinary GTR+R4 refit
96 evaluations on the updated tree. This isolates later gradients with
reconciliation off. Input, setup, initial scoring and output fall outside
the two phase timers. Peak RSS covers the process.

Mosaic then skew ran sequentially in each block. One AT warm-up per
input preceded TA, AT, TA, AT, TA. Two pairs were added after the third
skew result varied sharply. Tables use arm medians and largest peak RSS.
Savings are median paired 100 × (1 − T/A), which can differ in sign from
the change between arm medians. No measured rows were removed. Verify
measures `branch_coordinate_verify` and Gradient measures `fit_gradient`.
Prepare is `edge_prepare`, which includes `edge_outside`.

| Wall s | Mosaic A / T | Saved (wins) | Skew A / T | Saved (wins) |
| --- | ---: | ---: | ---: | ---: |
| Refit | 4.617 / 4.322 | -1.9% (2/5) | 4.477 / 4.568 | +8.3% (3/5) |
| Gradient | 4.182 / 3.871 | -2.0% (2/5) | 4.086 / 4.199 | +8.7% (3/5) |
| Branches | 4.314 / 3.670 | -10.5% (2/5) | 3.868 / 4.402 | -4.3% (2/5) |
| Verify | 2.721 / 2.334 | -32.4% (2/5) | 2.572 / 3.259 | -27.5% (2/5) |
| Prepare | 0.810 / 0.470 | +31.7% (5/5) | 0.655 / 0.413 | +39.5% (5/5) |
| Outside | 0.642 / 0.465 | +14.1% (3/5) | 0.526 / 0.408 | +26.8% (4/5) |
| Evaluate | 0.406 / 0.467 | -13.0% (1/5) | 0.343 / 0.378 | -0.6% (2/5) |
| Derivatives | 0.312 / 0.358 | -19.5% (1/5) | 0.267 / 0.305 | -20.9% (1/5) |

| A / T | Refit CPU s | Branch CPU s | Process wall s | Process CPU s | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 16.09 / 14.48 | 3.53 / 3.91 | 11.01 / 10.85 | 20.84 / 19.68 | 2752 / 2752 |
| Skew | 15.77 / 14.37 | 3.46 / 3.61 | 10.06 / 10.16 | 20.43 / 19.18 | 2756 / 2756 |

All 12 pairs including warm-ups matched on serialized scores, parameters,
trees, every branch length, trace, counters and phase calls. Each process made
1,537 or 1,544 branch updates and three gradient calls. Refit sequence
scores were −6,455,350.018479 and −6,385,964.650689. Median paired branch
CPU savings were 1.8% / 5.7% (6/10 wins).

Branch wall savings by pair (%) were +21.9, -21.3, +24.9, -41.8, -10.5
on mosaic and +45.2, +15.1, -113.9, -15.2, -4.3 on skew. In skew pair 3 the
refit used 4.95 / 2.94 CPU s per wall s. With unchanged packed trial code,
derivatives took 0.166 / 0.305 s. Host load and scheduling limit attribution.

### Isolating verification

Since verification slowed in 6/10 pairs, we repeated just the branch prefix
with both drivers linked to T. R omits the `enable_gtr_branch_root_fold` call
to retain serial integration on Apple. Run `32768 0` with RT warm-up then
TR, RT, TR. All eight pairs matched the original branch results and calls.

| R / T medians | Verify s | Paired savings | Branch wall s | Branch CPU s |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 0.789 / 0.548 | 30.5% (2/3) | 1.389 / 1.144 | 2.858 / 2.646 |
| Skew | 0.613 / 0.488 | 22.6% (3/3) | 1.204 / 1.078 | 2.711 / 2.725 |

This later series ran much faster in both arms. It supports parallel
integration under those conditions. It cannot establish a general sweep
speedup.

### Pilot observations

* Scratch counters on the same prefix saw 1,537 / 1,544 parallel root
  integrations, 2,324 / 2,344 outside misses and 20,718 / 22,988 cached
  projection rows across 22,662 / 24,944 dirty rows. Packed calls succeeded
  on 27,869 / 29,406 and 27,825 / 29,369 trials. The remaining counts
  equal one endpoint per coordinate.
* With eight versus one outside worker, Apple `edge_outside` took
  0.544 vs 0.306 s on mosaic and 0.924 vs 0.561 s on skew in single runs.
  We dropped a contiguous class shortcut tested in the serial variant.
  Both child maps were identities for only 30,720 and 23,040 parent classes.

## Reproduction and checks

Shared macOS 27.0.1 arm64, AppleClang 21.0.0,
CMake 3.31.8 and CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Apply to a fresh copy and use
a separate build directory per arm. All 61 zero-context hunks matched
both coordinates. Applying and reversing in scratch gave identical bytes
without offsets or fuzz. Patch SHA-256
`b4be73d43adc6d45d117dace45e82c43f9e57bfa91d60f107f366ad5aa169a3b`.

```sh
(cd "$TRIAL" && patch -p1 -F0 < "$PATCH")
cmake -S "$SOURCE" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure -j4
```

* Native CTest passed **86/86 per arm**. Compiler warnings fell from 102
  to 100. Three warnings on the edited dispatch line repeat the existing
  state-count conversion. The new tests compare one and eight workers on
  4,096 tips with 520 patterns for branches and on an uneven 8,192-tip tree
  with 521 patterns for the initial fit and refit.
* Release ASan/UBSan passed **9/9** with 100 build warnings.
  Added `-DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`
  with halt on error. CTest used `-j2` and
  `-R '^(cpu_budget_correctness|edge_exact_regression|(native_workspace|large_native_workspace|shared_root|optimizer_workspace)_correctness|sequence_(transaction|workspace|allocation)_recovery)$'`.
  This configuration disables ordered Apple scheduling. Renaming a scratch helper
  resolved an initial case-insensitive build directory collision.
* A temporary direct check compared 52,585,472 doubles bitwise in each
  of Release and ASan/UBSan. The 64 cases covered one and eight actual
  outside workers, 513 / 519 / 1,536 / 2,048 patterns, internal and tip
  edges, impossible categories and 0 / 1 / 5 / 125 steps. A separate
  macOS x86-64 object compiled with 34 warnings. Neither check executes
  GNU AVX dispatch.
* With `AIOI_ENABLE_REFERENCE_TESTS=ON`, the optional
  `free_rate_independent_reference` CTest failed at import
  with missing `jsonschema` (0/1, CTest exit 8). SciPy was also unavailable. In a
  separate NumPy 2.3.5 check, rebuilding GTR from fitted parameters,
  diagonalizing the reversible matrix and pruning all uncompressed sites
  on each output tree gave absolute sequence differences below 1.8 × 10⁻⁸.
  The first checker missed the category dimension for two zero-length tips
  on skew. Broadcasting the identity case fixed the checker.
* Outstanding work includes the optional oracle with dependencies, GNU
  13.2 comparisons, long searches, integration and the five-method report.
  No SPR code or public defaults changed.

## Replay driver

<details>
<summary>Save as phase.cpp in scratch</summary>

Compile once per arm. Set paths to absolute names and run in fresh
directories. Compare `results` byte for byte, plus both JSON counter maps
and all phase call counts. Parent `wait4` records process CPU and peak RSS.

```sh
c++ -std=c++20 -O3 -DNDEBUG -I"$SOURCE/include" phase.cpp \
  "$BUILD/libaioi_core.a" -L"$BUILD/lib" -lhmsbeagle \
  -Wl,-rpath,"$BUILD/lib" -o "$BUILD/phase"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "$BUILD/phase" "$DIR" 32768 96
```

```cpp
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <cmath>
#include <sys/resource.h>
using namespace aioi;
using clk=std::chrono::steady_clock;
static double cpu(){
    struct rusage u{};
    if(getrusage(RUSAGE_SELF,&u)) throw std::runtime_error("rusage");
    return u.ru_utime.tv_sec+u.ru_stime.tv_sec+1.e-6*(u.ru_utime.tv_usec+u.ru_stime.tv_usec);
}
int main(int argc,char** argv){
    std::filesystem::path dir=argv[1];
    std::size_t b=std::stoul(argv[2]),f=std::stoul(argv[3]);
    auto tree=parse_newick(read_text(dir/"start.nwk"),false);
    ValidationReport report;
    report.alignment=parse_fasta(read_text(dir/"alignment.fa"),"dna");
    report.model=parse_model("GTR+R4",Datatype::dna);
    report.reconciliation="none";
    SubstitutionParameters p;
    initialize_free_rate(report.model,p);
    auto model=make_substitution(report.model,Datatype::dna,p);
    SequenceLikelihood seq(report.alignment,model,true,true);
    seq.enable_model_fit_pattern_classes();
    seq.set_model_fit_workers(8);
    detail::enable_gtr_branch_root_fold(seq);
    if(seq.pattern_count()!=1536 || seq.backend()!="aioi-native-double-shared") return 2;
    SearchModel search{seq};
    DtlParameters rates;
    std::unique_ptr<ReconciliationBackend> rec;
    ParameterEstimator est(report,{},"uniform",true,false,p,rates,rec,search);
    auto score=score_tree(tree,seq,nullptr,0);
    std::ofstream out("results");
    out<<std::hexfloat<<score.sequence<<'\n';
    if(b){
        SearchOptions opts;
        opts.max_evaluations=b;
        opts.max_rounds=1;
        opts.topology_moves="spr";
        TimingSession timing(true);
        auto t=clk::now();
        auto start=cpu();
        auto r=search_joint(tree,search,opts);
        std::cout<<"branch "<<std::chrono::duration<double>(clk::now()-t).count()<<" "<<cpu()-start<<std::endl;
        out<<r.evaluations<<" "<<r.branch_updates<<" "<<r.stop_reason<<" "<<r.score.sequence<<"\n";
        for(auto& row:r.trace) out<<row<<"\n";
        out<<canonical_newick(r.tree)<<"\n";
        for(auto& n:r.tree.nodes)out<<n.length.value_or(-1)<<" ";
        out<<"\n";
        if(!r.budget_exhausted || r.evaluations+1<b || r.evaluations>b || !r.branch_updates) return 3;
        tree=std::move(r.tree);
        score=r.score;
        std::ofstream("branch.json")<<timing.json();
    }
    if(f) {
        TimingSession timing(true);
        auto t=clk::now();
        auto start=cpu();
        std::size_t n=0;
        auto complete=est.fit_sequence(tree,score,n,f,false,false);
        std::cout<<"fit "<<std::chrono::duration<double>(clk::now()-t).count()<<" "<<cpu()-start<<std::endl;
        out<<n<<" "<<complete<<" "<<score.sequence<<" "<<seq.model_fit_pattern_classes_used()<<" "<<seq.model_fit_workers_used()<<"\n";
        for(auto& v:{p.frequencies,p.exchangeabilities,p.free_rate_rates,p.free_rate_weights}){
            for(auto x:v)out<<x<<" ";
            out<<"\n";
        }
        if(complete || n!=f || !seq.model_fit_pattern_classes_used() || seq.model_fit_workers_used()!=8) return 4;
        std::ofstream("fit.json")<<timing.json();
    }
    out.close();
    if(!std::isfinite(score.sequence) || !out) return 5;
}
```

</details>
