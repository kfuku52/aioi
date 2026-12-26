# Positive transfer in large undated trees

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `f7490b23` · [standalone patch](../../benchmarks/streamed_spr/positive_transfer_kernel.patch)

M4/M6 · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§4.2, 6, 8, 12–13, 15–16 and A.1 · RQ-05, 06, 09, 10, 12 and 17.

**The patch reduced process CPU by 21.34–23.65% in the four
matched rate-fitting controls.** CPU fell in 12/12 measured pairs and
wall time in 9/12. Both Skew DNA search pairs took longer on the clock.
The scientific outputs matched but some worker counters varied, including
between repeats of the same binary. Treat this as a kernel candidate
for pinned Linux verification. No full-search speedup is established.

## What changes

The one-hour `runtime/plain` profiles motivated this experiment. Mosaic and
Skew DNA spent 2,081 and 1,821 worker-inclusive seconds in
`dtl_tree_solve`, against 2,088 and 1,830 in `dtl_linear_solve`. These
nested Linux measurements identify the repeated structured solve as the
target. They supply no baseline for local speed ratios.

The [earlier layout](../dtlx_solver_layout.md) shared postordered forks.
[Terminal fusion](tree-transfer-leaf-fusion-20261205.md) removed leaf
walks and the [GNU x86 path](medium-tree-transfer-residual-20261211.md)
already reuses equal sister quotients and certifies nominal residuals.
The [complex root program](complex-root-20261225.md) requires zero
transfer. The [positive handoff](transfer-handoff-eta-20261225.md)
reuses projections across η trials. This experiment works below the
profile and search decisions.

* When a `TreeTransferSolve` factor has at least 1,023 species-tree nodes
  and is not a process certificate, schedule its forks once after factorization.
  In blocks of 96 consecutive forks, group by increasing subtree height
  and then by whether each child is a leaf. This exposes independent work
  between dependent rows and groups identical branch cases. The blocks
  limit the loss of locality. A wide reschedule and several block sizes
  helped in exploratory runs. Moving only two-leaf forks together helped
  less. The block size is a measured choice, with no claim of optimality.
* The permutation is linear in species nodes and reuses three setup arrays.
  No persistent or per-solve storage is added. A child in another block
  remains earlier. In a block its key is strictly smaller until saturation
  at 95. The stable counting sort preserves postorder ties there, even on
  a ladder. Each reverse sweep still visits a parent before either child.
  This applies to direct, transposed, residual and graft traversals using
  the same factor. Child order within a row never changes.
* In `UndatedDtl::Impl::join_into`, when recipient means are required,
  a structured solver exists and there are at least 1,023 species nodes,
  assemble duplication and transfer in a contiguous pass. Then add
  speciation only at the existing forks. This is the same expression for
  each donor, with the speciation term last. AppleClang reported width
  two with interleave count four in a separate optimization remark build.
  There is no horizontal reduction, reciprocal approximation or new
  floating-point flag. Direct changes to the paired recipient loop gave
  inconsistent timings in exploration and are absent from the patch.

The gate is structural and applies across alphabets, η values, thread
counts and branch models using these routines. The optimized zero-transfer
path remains triangular. A positive propensity, however small, is never tested against
a new threshold. There is no division by the propensity. Rounded zeros
stay zero. The existing long-double elimination, cancellation recovery,
residual tolerances, restoration of rejected right-hand sides, numerical
fallbacks and independent final verification remain in place. No new
candidate evaluation, charge, deadline check, cache, memory policy or
profiling scope is introduced. The medium root profile is untouched.

## Matching work

A is the snapshot, B the patch and C the fork schedule alone. Each
repeated case has one warm group in parentheses then three measured groups.
All 60 control processes exited 0. The 32 fitting processes deliberately
returned incomplete fits at their evaluation budget. There were no
missing processes, timeouts or failed comparisons. Within each workload,
all scores printed in hexadecimal, phase call counts and complete counter
maps agreed across arms and repetitions including warm-ups. There were
zero tree-solve fallbacks. Values are arm medians and maximum measured
RSS. Savings are 100 × (1 − median of within-group B/A). A win means B
used less of that resource.

### Eight-worker DTL and η fitting

Call the production `ParameterEstimator::fit_reconciliation` on the
fixed start tree with the GTR+R4 (DNA) or LG+R4 (AA) sequence likelihood,
D/T/L = 0.1/0.1/0.2 and η starting at zero. The initial score uses the
first of 32 charges. The estimator can vary D, T, L and η. Eligible cold positive
trials use parallel rate scoring. All four profiles recorded eight workers.
Process measurements include input, sequence setup, initial scoring,
the fit, a fresh serial reconciliation check and exit. DNA has 1,536
sites and AA has 768, each with one distinct pattern per site. The timing
session covers the fit alone.

| Case and order | CPU s A / B | Saved and wins | Wall s A / B | Saved and wins | Peak MiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA (AB) BA AB BA | 42.673 / 33.566 | 21.34% · 3/3 | 13.319 / 11.890 | 6.46% · 2/3 | 2836.69 / 2900.34 |
| Skew DNA (BA) AB BA AB | 33.259 / 25.985 | 21.49% · 3/3 | 12.823 / 10.776 | 18.97% · 3/3 | 2821.00 / 2892.17 |
| Mosaic AA (BA) AB BA AB | 42.932 / 32.838 | 23.65% · 3/3 | 17.097 / 26.952 | -49.82% · 1/3 | 5595.86 / 5596.20 |
| Skew AA (AB) BA AB BA | 33.388 / 25.723 | 23.51% · 3/3 | 20.360 / 13.893 | 34.55% · 3/3 | 5579.44 / 5577.72 |

| Case | Structured / triangular solves | Fit s A / B | Tree solve s A / B | Recipient s A / B | T / η at cap | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 749,022 / 215,824 | 9.169 / 8.433 | 30.292 / 23.883 | 11.911 / 13.958 | 0.01049836 / 0.08919556 | -6621454.572217446 |
| Skew DNA | 570,667 / 264,960 | 8.828 / 6.187 | 29.029 / 18.196 | 11.502 / 10.282 | 0.00261391 / 0.06581721 | -6558134.772918567 |
| Mosaic AA | 749,022 / 215,824 | 10.834 / 15.818 | 35.077 / 42.192 | 13.543 / 24.370 | 0.01049836 / 0.08919556 | -5384142.744900265 |
| Skew AA | 570,667 / 264,960 | 10.992 / 7.091 | 35.657 / 19.849 | 14.147 / 10.487 | 0.00261391 / 0.06581721 | -5307693.816884756 |

The fresh score agreed exactly in every run. The gain is clearest in
process CPU. Mosaic DNA's fit phase took **4.16% longer** by paired ratios
despite the lower arm median. Its three wall pairs for that phase were
9.169 / 10.031, 8.096 / 8.433 and 10.125 / 7.860 s. Skew DNA's fit phase
was 34.14% shorter by the same calculation. Recipient time moved both
ways. Peak process RSS rose by 64 and 71 MiB respectively in these
DNA series despite unchanged solver storage. The measurements do
not isolate an allocator or worker scheduling effect.

Mosaic AA had a 23.65% paired CPU reduction but a **49.82% wall
increase**. Wall pairs were 17.10 / 26.95, 18.81 / 28.18 and
16.62 / 12.39 s. In the first two the CPU seconds per wall second fell
from 2.52 to 1.22 and from 2.28 to 1.16. The same solves were counted.
The worker-inclusive phase times include waits for CPU. The cause of
the lower utilization is unresolved. Skew AA had shorter wall times in
three pairs. Its fit phase fell 37.20% by paired ratios. The two
alphabets have the same reconciliation inputs within each family, so
these are repeated measurements of two families.

### Single-worker reconciliation

For each process evaluate the original 10,000-tip tree twice, rebuilding
the model with D = 0.1, L = 0.2 and complete detection. First use T = 0.1
and η = 0, then η = 0.005 with T = 0.008 on Mosaic and 0.0001 on Skew.
The latter are probe settings. Both alphabets share byte-identical trees
and mappings within family. This control does no alignment work.

| Case and order | CPU s A / C / B | Wall s A / C / B | Peak MiB A / C / B | CPU / wall saved B vs A |
| --- | ---: | ---: | ---: | ---: |
| Mosaic (ACB) BCA ACB BCA | 2.349 / 1.833 / 1.667 | 2.386 / 1.848 / 1.683 | 116.66 / 116.66 / 116.72 | 28.59% / 29.49% |
| Skew (BCA) ACB BCA ACB | 2.317 / 2.040 / 1.808 | 2.441 / 2.505 / 2.136 | 106.94 / 107.78 / 106.78 | 24.15% / 19.16% |

B had lower CPU and wall time in 6/6 comparisons with A. C reduced
CPU by 21.97% and 17.04% against A. Adding the contiguous source pass
reduced CPU another 8.98% and 8.57% against C. Mosaic made 50,206
structured solves and 47,626 joins, Skew 45,808 and 43,570. Median
A / B tree solve times were 1.294 / 0.793 and 1.289 / 0.975 s.
Recipient medians were 0.438 / 0.420 and 0.487 / 0.585 s. The latter
phase was slower in all three Skew pairs.

Single boundary controls at η = 0.005 used the same program with just
one T and η pair, without warm-up. They check dispatch and numerical
identity. No speed estimate is inferred.

| Case and order | Dispatch | CPU s A / B | Wall s A / B | Peak MiB A / B |
| --- | --- | ---: | ---: | ---: |
| Mosaic T = 0, AB | 30,832 triangular, 0 structured | 0.036 / 0.040 | 0.040 / 0.044 | 27.69 / 30.69 |
| Skew T = 10⁻¹², BA | 0 triangular, 39,903 structured | 2.208 / 1.707 | 2.438 / 1.934 | 105.05 / 106.97 |

## Eight-thread ML searches

Use `mosaic-dna` and `skew-dna`, TYPE = dna, MODEL = GTR+R4,
CAP = 2,400,000. Each case has 10,000 tips, 1,000 species, 1,536 sites
and 1,536 patterns. The [prior Linux handoff](handoff-linux-20261225.md)
used this cap. Its [uncapped endpoints](handoff-endpoints-20261226.md)
concern different families. There was no paired warm-up. Run Mosaic
AB, Skew BA and then Skew AB to check the longer first Skew wall time.
The Mosaic baseline preceded the candidate build. The Skew repeat
followed the DNA controls.

| Case | Wall s A / B | CPU s A / B | Peak MiB A / B | Tree solve s A / B | Root scoring s A / B | Structured solves A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic AB | 224.82 / 222.65 | 644.33 / 624.79 | 4011.03 / 3905.02 | 23.32 / 16.45 | 5.43 / 2.77 | 845,846 / 845,689 |
| Skew BA | 316.70 / 345.64 | 687.24 / 678.60 | 3873.02 / 3893.78 | 18.66 / 15.40 | 3.90 / 3.89 | 597,157 / 596,251 |
| Skew AB | 271.93 / 326.05 | 669.24 / 669.71 | 3901.25 / 4013.50 | 17.34 / 14.98 | 3.12 / 3.38 | 598,246 / 599,651 |

All six searches returned verified **partial** results at exactly
2,400,000 evaluations, two rounds and eight accepted moves. Exit 6 was
expected. None was missing, failed or timed out. Each spent 1,800,000
charges on the η-zero boundary, stopped short of the wall deadline and returned
D/T/L = 0.1/0.1/0.2 and η = 0. The runs request all roots and automatic
η. They include root scoring and no recorded `dtl_parameter_fit` time.
They provide no evidence about convergence or a one-hour endpoint.

| Case | Joint log likelihood | Joins | Paired projections | Tree / trace SHA-256 prefixes |
| --- | ---: | ---: | ---: | --- |
| Mosaic | −4920761.0679561235 | 691,333 | 676,934 | `0c450a1ca329` / `2e5f663261cc` |
| Skew | −4865639.177719161 | 501,196 | 487,988 | `6d9d8d2a1169` / `1f1e0786461b` |

Within each family the complete Newick with lengths, ordered search log
and used-quality TSV were byte-identical. Stdout, run JSON and diagnostics
agreed for each process. Across arms the fitted model, reconciliation
state, Q matrix, scores, search, budgets, parameter diagnostics and all
1,005 warnings agreed, including the 1,000 complete-detection notices.
The fresh batched dense LU verifier with positive sibling sums differed
from the returned reconciliation by −1.46 × 10⁻¹¹ throughout. No tree
solve fell back.

**Internal work counts vary in these searches.**
Besides paths, times and peak RSS, run JSON differed only in the current
generation structured count. Profile counts differed in tree solves,
single projections and positive-exception activity. The solve delta
matched the single-projection delta. Even the unchanged Skew baseline
varied by 1,089 solves. This is consistent with
`SprDtlNeighborhood::Workspace` assigning groups dynamically. Its
owner uses the current model, other lanes use separate models, and
the asynchronous traversals do not merge all thread-local timing
counts. We cannot infer identical internal work from evaluation counts.

On Skew BA the patched search took 28.94 s longer. Branch optimization
alone rose from 165.69 to 190.44 s. Even the baseline ranged from
271.93 to 316.70 s.
The reverse-order repeat also took longer on B, by 54.13 s. Branch
optimization rose from 147.46 to 168.05 s and sequence fitting from
60.74 to 80.16 s. CPU differed by just 0.47 s. CPU per wall second
fell on B in both Skew pairs. Shared load and worker utilization were
uncontrolled. Both longer Skew wall times warrant a pinned repeat
before adoption. There is no end-to-end speed claim here.

The additional discovery run on Mosaic A at 1,200,000 charges stopped
on budget with 448,619 solves, 146.48 s wall, 321.21 s CPU and
4021.84 MiB peak RSS. It overlapped exploratory work and is excluded
from comparisons. Early scratch trials and a five-charge fit smoke
test informed the design only.

## Verification

Applied the [patch](../../benchmarks/streamed_spr/positive_transfer_kernel.patch)
with `patch -p1 -F0` in two clean scratch copies. Both applications matched
the tested source, headers and tests, with no offsets, rejects or trailing
whitespace. All 21 preserved specification file hashes matched. The patch
SHA-256 is `e7fcb5fb0c8591c558768da42a0f2807c8ef859098664c3e44fc292830bdc99c`.

* Native Release passed **43/43** focused CTests. The new workspace test
  compares returned bits to the frozen solver, brackets the residual cutoff
  with adjacent doubles, checks restoration and transposed reuse, and uses
  an analytic no-loss case with complete detection. The latter covers
  sister and unrelated tips, overlapping mass, zero T, the smallest
  subnormal, the smallest normal, 10⁻¹² and 10⁻⁴. At zero extinction
  the hidden operator vanishes, so the normalized source and its log scale
  can be checked directly. The workspace test also passed on its own.
* Release with development references passed **11/11**, including 4,280
  rational X1 topology and parameter checks. Python 3.12.16 used NumPy
  2.5.4, SciPy 1.18.1 and jsonschema 4.26.0. Reconfiguring with references
  left the candidate CLI and core archive SHA-256 unchanged.
* The first ad hoc sanitizer link mixed instrumented units with an
  uninstrumented static library. It aborted on an ASan container-overflow
  report in vector growth in `PositiveRecipients`, with 37 symbolizer
  warnings. Mixing libc++ vector annotations makes that run inconclusive.
  A fresh CMake build instrumenting the entire core passed **3/3**
  focused ASan/UBSan tests with no report or suppression. Workspace
  checks numbered 7,205, including 665 restored residual failures.
  Solver layout passed 22,086 checks and tree transfer passed 52,563,
  with maximum scaled matrix error 2.78 × 10⁻¹³ and score error
  3.41 × 10⁻¹³.
* After removing a duplicate test include, the rebuilt workspace test
  passed again under ASan/UBSan. The combined Release rerun passed
  **56/56**. With references enabled the root filter also selected
  `mixture_root_reference` and `nonreversible_root_reference`.
  The Release CLI and core hashes were unchanged. The two production
  sources are byte-identical to the timed versions.
* Each core build emitted 100 compiler warnings. For the two Release
  arms the diagnostic inventories matched after normalizing paths and
  positions, including 51 signedness conversions and 23 shadowed names.
  No selected CTest was skipped. Linux timing, the full suite, the standing
  five-method comparison and status integration remain with the parent
  run. The only checkout changes are the patch and this note.

## Reproduction

Use macOS 27.3.1 arm64, AppleClang 21.0.0, CMake and CTest 3.31.8 and the
pinned CPU BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`.
Here double and long double have 53 significand bits. The Linux x86
nominal residual and Linux AArch64 certificates were not exercised.
Set P to the supplied clean snapshot, Q to an independent scratch copy, W
to private scratch, BG to that dependency, and PY to the development
interpreter with the supplied dependency directories on PYTHONPATH.
Use separate empty build directories. A is the snapshot and B adds only
this patch. The local CLI hashes start with `09a9162384d7` and
`cdf153fb8b2a` respectively.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
A="$W/base"
B="$W/next"
(cd "$Q" && patch -p1 -F0 < "$P/benchmarks/streamed_spr/positive_transfer_kernel.patch")
configure_arm() {
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
      -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
      -DAIOI_ENABLE_REFERENCE_TESTS=OFF
}
configure_arm "$P" "$A"
configure_arm "$Q" "$B"
cmake --build "$A" --parallel 4 --target aioi
cmake --build "$B" --parallel 4
export group='^(tree_.*|.*recipient.*|dtl.*|spr_.*|parallel_spr_reconciliation|.*root.*|candidate_dp_correctness|rate_reuse_correctness|inside_reuse_correctness|solver_layout_correctness|reconciliation_.*|subcritical_certificate_correctness|lu_batch_correctness|memory_budget_.*|cpu_budget_correctness|x1_scope_correctness|timing_.*|analysis_contract|ml_bounds_contract|parameter_bounds_correctness|model_correctness|progress_.*|optimizer_workspace_correctness|candidate_selection_correctness|history_correctness|cli_contract)$'
export refgroup='^(model_transfer_reference|x1_exact_reference|native_history_reference|representative_derivation_reference|free_rate_independent_reference|aa_cli_independent_reference|event_count_reference|event_accuracy_reference|event_decision_reference|event_sampled_reference|event_stability_reference)$'
ctest --test-dir "$B" --parallel 4 --no-tests=error --output-on-failure -R "$group"
cmake -S "$Q" -B "$B" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$B" --parallel 4
ctest --test-dir "$B" --parallel 4 --no-tests=error --output-on-failure -R "$refgroup"
ctest --test-dir "$B" --parallel 4 --no-tests=error --output-on-failure -R "$group|$refgroup"
configure_arm "$Q" "$W/checked"
cmake -S "$Q" -B "$W/checked" -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$W/checked" --parallel 4 --target aioi_tree_workspace_tests \
  aioi_solver_layout_tests aioi_tree_transfer_tests
UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir "$W/checked" --output-on-failure \
  --no-tests=error -R '^(tree_workspace|solver_layout|tree_transfer)_correctness$'
```

Use the input archive with SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Verify before extraction, allow only relative regular files without
traversal or duplicate destinations and use Python 3.12's tarfile data
filter in fresh scratch. All 30 file hashes matched the
[handoff inventory](handoff-linux-20261225.json). For each process below,
use a fresh output directory and measure start through exit with
`time.monotonic()` around `subprocess.Popen` and `os.wait4`.
CPU is child user plus system seconds. Peak RSS is macOS
`ru_maxrss` divided by 2²⁰ for MiB. Processes ran sequentially on
a shared machine without affinity. Worker-inclusive phase seconds
nest and overlap and must not be summed.

### Search command

Use the relevant case directory as DIR, the arm executable as BIN and
a fresh OUT. These are the supplied `runtime/plain` arguments with
a reduced evaluation cap and fresh output names.

```sh
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations "$CAP" --max-rounds 100000 --max-wall-seconds 3600 \
  --profile-timing "$OUT/0.timing.json" --prefix "$OUT/0.aioi" \
  --progress-log "$OUT/0.progress.jsonl" --progress-interval 10 --freerate-scale-step off
```

### Fixed-tree controls

Save the following two temporary sources in W as `micro.cpp` and
`fit.cpp`. They use the production C++ API. Keep the driver and each
build's headers and library together. The timing JSON goes to stderr
and the hexadecimal scores go to stdout.

```cpp
#include "aioi/reconciliation.hpp"
#include "aioi/timing.hpp"
#include <iostream>
#include <iomanip>
using namespace aioi;
int main(int argc,char** argv) {
    std::string d=std::string(argv[1])+"/";
    auto s=parse_newick(read_text(d+"species.nwk"),true);
    auto g=parse_newick(read_text(d+"start.nwk"),false);
    auto m=parse_mapping(read_text(d+"mapping.tsv"));
    QualityResult q;
    for(auto& x:s.leaf_labels()) q.species[x].detection=1;
    TimingSession timing(true);
    TimingScope run(TimingPhase::run);
    for(int k=2;k<argc;k+=2) {
        UndatedDtl model(s,q,m,{.1,std::stod(argv[k]),.2});
        auto score=model.evaluate(g,std::stod(argv[k+1]));
        std::cout<<std::hexfloat<<score.log_unconditional<<" "<<score.log_ascertainment_correction<<" "<<score.log_likelihood<<" "<<score.bilinear_operations<<"\n";
    }
    run.finish();
    std::cerr<<timing.json()<<'\n';
}
```

```cpp
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
using namespace aioi;
int main(int argc,char** argv) {
    std::string path=std::string(argv[1])+"/";
    ValidationOptions o{path+"species.nwk",path+"start.nwk",path+"alignment.fa",path+"mapping.tsv"};
    o.datatype="dna";o.model="GTR+R4";
    const auto r=validate_inputs(o);
    SubstitutionParameters sp;
    auto p=DtlParameters{.1,.1,.2};
    auto d=std::make_unique<UndatedDtl>(r.species_tree,r.quality,r.mapping,p);
    SequenceLikelihood seq(r.alignment,make_substitution(r.model,r.alignment.datatype,sp),true,true);
    seq.set_model_fit_workers(8);
    SearchModel model{seq,d.get(),0.};
    ParameterEstimator fit(r,r.mapping,"uniform",true,true,sp,p,d,model);
    auto score=score_tree(r.gene_tree,seq,d.get(),model.eta);
    std::size_t used=1;
    const std::size_t cap=std::stoul(argv[2]);
    TimingSession timing(true);
    TimingScope run(TimingPhase::run);
    const bool complete=fit.fit_reconciliation(r.gene_tree,score,used,cap);
    run.finish();
    std::cerr<<timing.json();
    UndatedDtl fresh(r.species_tree,r.quality,r.mapping,p);
    auto check=fresh.evaluate(r.gene_tree,model.eta).log_likelihood;
    std::cout<<std::hexfloat<<used<<" "<<complete<<" "<<p.duplication<<" "<<p.transfer<<" "<<p.loss<<" "<<model.eta<<" "<<score.sequence<<" "<<score.reconciliation<<" "<<score.ascertainment_correction<<" "<<score.objective<<" "<<check<<"\n";
    return complete || used!=cap || !std::isfinite(score.objective) || !(std::abs(check-score.reconciliation)<1e-7);
}
```

For the protein controls save a second copy of `fit.cpp` as `lg.cpp`,
changing only `o.datatype="dna"` to `o.datatype="aa"` and
`o.model="GTR+R4"` to `o.model="LG+R4"`. Use the matching `-aa` directory.
For the single-worker controls use the DNA directory with the T from
the table description. For the boundary checks replace the four numeric
arguments with `0 .005` or `1e-12 .005`.

C isolates the solver schedule by linking its candidate object before
the baseline archive. For each arm in the table order, run the listed
process in a fresh output directory.

```sh
compile_control() {
    name="$1" src="$2" lib="$3" side="$4"
    shift 4
    c++ -O3 -DNDEBUG -std=c++20 -I"$src/include" "$W/$name.cpp" "$@" \
      "$lib/libaioi_core.a" -L"$lib/lib" -lhmsbeagle -Wl,-rpath,"$lib/lib" -o "$W/$name$side.exe"
}
compile_control micro "$P" "$A" A
compile_control micro "$Q" "$B" B
compile_control micro "$P" "$A" C "$B/CMakeFiles/aioi_core.dir/src/numerics/tree_transfer_solve.cpp.o"
compile_control fit "$P" "$A" A
compile_control fit "$Q" "$B" B
compile_control lg "$P" "$A" A
compile_control lg "$Q" "$B" B
"$W/micro$ARM.exe" "$DIR" .1 0 "$T" .005
"$W/fit$ARM.exe" "$DIR" 32
"$W/lg$ARM.exe" "$AA_DIR" 32
```
