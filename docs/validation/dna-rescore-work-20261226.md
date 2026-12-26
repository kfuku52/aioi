# Guarded GTR+R4 scoring on repeated 10,000-tip SPR panels

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `9ca24a28` · [standalone patch](../../benchmarks/streamed_spr/dna_rescore_work.patch)

M4/M6 · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15 · RQ-08–12, RQ-18, RQ-20

**Recommend a paired Xeon trial.** On the saved X1-B DNA endpoint the 6.4 million-position ranked main prefix saved 42.10% process wall, 57.34% CPU and 66.43% midpoint time on local arm64. The ranked boundary prefix saved 17.97% wall and 37.71% midpoint time. The fixed boundary CLI saved 17.64% wall. These are median paired changes on separately matched workloads. Linux and full ML effects remain open.

## What the completed search did

I checked the [production endpoint](handoff-endpoints-20261226.md) against its companion inventory. The search finished in 3,085.42 s with 17 rounds, 2,415,356,086 evaluations, J = −6647158.920293257 and zero final reconciliation difference. The timing file reports 6,808 midpoint calls taking 1,729.88 s, 3,201,042,644 SPR candidates, 2,393,603,030 dominated positions, 479,232 reused scale blocks and zero skips under `spr_zero_skipped_sequence`. The 1,650.86 s in `native_prepare` include overlapping worker time in [ordinary sequence likelihood](../../src/sequence/likelihood.cpp). The [midpoint scorer](../../src/sequence/spr_likelihood.cpp) prepares its own rows. Adding those phase times would double count elapsed time.

The 53 ordered trace records contain three `spr-broaden` events. Of 404 progress records, only the following SPR windows report the full candidate count. Times are first and last periodic sample in seconds from analysis entry. The rescore totals include 19,996 NNIs.

| Stage and round | Scan positions | Scan samples | Rescore positions | Rescore samples |
|---|---:|---:|---:|---:|
| η-zero boundary 11 | 399,526,802 | 660–790 | 399,546,798 | 840–930 |
| η-zero boundary 13 | 399,526,798 | 1080–1180 | 399,546,794 | 1210–1310 |
| Main 4 | 399,526,802 | 1620–2290 | 399,546,798 | 2340–3020 |

The [search dispatch](../../src/search/nni.cpp) explains the difference.

* The four boundary traversals match the guarded, positive-loss clade route at zero transfer and η. After a 1,024-position seed, each has 1,249 interval panels including a final panel above 150,000. At 1,536 distinct patterns, 4 × 1,248 × 96 exactly accounts for the scale hits. The counters and trace support this attribution. The archive does not contain the per-round substitution arrays or entry trees.
* The saved main fit has D = 0.8182647259525384, T = L = 0, η = 0.49543538672229614 and maximum rate 5197.982427622959. All 19,998 edges are positive. Under complete detection the [lossless ranking path](sequence-only-spr-ranks-20261220.md) still needs sequence ranks for impossible reconciliations. With a fully funded neighborhood, optimized branches and refinements, `check_sequence` uses selected moves and floors. The wide panels reach 480,000 positions after the three rank thresholds become finite. Both lookahead and readout count candidates here. Four boundary traversals plus twice the two main traversals leave 4,828,236 counter visits for other work. A small evaluation cap at positive η would select the sparse unranked route and miss this bottleneck.

A scratch diagnostic started on the saved tree and model and ran the native ranked search with initial branch optimization. After the open 160,000-position panel, eight panels covered 3,840,000 positions. The baseline rejected only 11,119 in measurement. A single-class conditional penalty experiment rejected 3,816,888 there. The number of retained path steps summed after each scoring block fell from 35,236,997 to 474,151. Both ended with 3,839,695 dominated proposals and the same result digest. These are work counts from a diagnostic build. Timing below uses separate Release binaries.

## Change and safety

[Earlier reuse across a refit](spr-refit-delta-20261224.md) lost its benefit when substitution rates changed. [Reconciliation reuse](clade-rank-reuse-20261224.md) also missed after D/L updates. This patch keeps all state inside the immutable source workspace, rebuilt for each scan and rescore. It borrows the [existing interval certificate](spr-interval-20261224.md) for selected DNA panels and leaves the LG implementation and ranking policy in place.

1. For a funded high-rate DNA scan, cache full and midpoint projections from the initial panel. Previously the interval path prepared the seed and the first measuring and scoring passes before populating the cache. During dense preparation each worker owns whole 16-pattern rows in a contiguous postorder range. Defer any node with a child outside its range or an already deferred child. After the barrier, finish the deferred nodes in postorder, including the root. Every child is ready before its parent, even across an unbalanced split. This works on a single-cut seed and leaves block order and deadline checks intact.
2. An extreme class can make the minimum over all classes weak. At each pattern choose the largest weighted source-root class h for a reduction only. For residual class weights W, stem maxima M and stem values S at certified state s, the ceiling is `sum_k W[k] M[k] − c W[h] (M[h] − S[h,s])`. The two unchanged sister clades give a lower bound c on midpoint mass in h by minimizing over every outside state. The other three classes retain their maxima. Recompute W and S for each suppression. The old downward rounding, saturation, matrix allowances and strict comparisons apply. Each actual block replaces its corresponding penalty. Survivors sum all four classes and all blocks in original order.
3. Require the [high-rate source, fusion and path tests](high-rate-clade-20261224.md). Cache source peaks and path powers only after a complete measuring pass. Recompute the fused edge and its ancestor path for every cut. Uncertain final-site scales disable rejection for the entire cut. Changed contexts give no conditional reduction. The ordered readout keeps fitted placements, protected positions, ties, contender rechecks and one evaluation charge per placement, including rejected runs of at most 1,024. No bound supplies an incumbent. Reconciliation still sums histories.
4. Production requests reuse on an existing clade or lossless ranked path with eight scoring workers, finite preceding midpoints, rate above 100, at most 1,536 patterns and at least 960,000 positions funded. The high-rate gate requires positive-edge rooted four-state FreeRate trees with 8,192–10,000 tips, normalized mixtures, nearest rounding, gradual underflow and safe actual matrices. This includes qualifying four-state models beyond GTR. Explicit CPU and memory limits exclude the new request. Wall deadlines remain active.

The optional 8 GiB projection allowance now applies earlier. At 10,000 tips the two banks use 8,355,422,208 bytes. The 256 MiB scale allowance covers 245,747,712 bytes here, already present for intervals and additional on the ranked main path. The existing conditional code table still has a 128 MiB cap. An allocation failure can retain ordinary projection preparation, block-local scales or the unpenalized ceiling. No partial table can be read as complete. The diagnostic `spr_reused_scale_blocks` now counts reuse in selected panels too.

## Matched local measurements

A is the supplied snapshot. B adds only the patch. Both used macOS 27.3.1 arm64, AppleClang 21.0.0, C++20 Release, eight requested workers, single-thread BLAS and OpenMP, no affinity and no memory or CPU cap. Python 3.12.16 measured process wall from launch through exit, user plus system CPU and peak Darwin RSS in GiB. Midpoint and native prepare are inclusive timing-session seconds. Per-arm phase sums can overlap. Runs were serial on a shared machine. All 24 scheduled processes returned the intended partial results. No process failed, timed out externally or went missing. Each workload had a warm-up pair for equivalence and three measured pairs. Tables give A / B and 100 × (1 − median of within-pair B/A). Peak RSS is process residency, which varied even for the same allocation sizes.

### Main, positive η and zero loss

All eight driver exits were 0 after the expected internal `max-wall-seconds` stop. All eight searches are partial. Each did 15 branch updates, 19,996 NNIs and 6,400,000 charged unrestricted placements, with 6,668,271 total evaluations, 12,800,001 counter visits and 6,239,681 dominated positions. A recorded zero scale reads and B recorded 1,152. The ordered result digest `f4d0c8ebe1bfc5ef…` covers the incumbent with branch lengths, trace, component scores, counts and stop. No move was accepted. All returned S = −6623093.9182838136, R = −24065.002009252643 and J = −6647158.9202930667. The early stop precedes final shortlist selection. The direct score checks below cover individual decisions.

| Pair | Order | Wall s | CPU s | Peak GiB | Midpoint s | Native prepare s | Branches s |
|---|:---:|---:|---:|---:|---:|---:|---:|
| Warm | BA | 122.53 / 72.60 | 90.46 / 37.89 | 8.60 / 10.74 | 50.89 / 14.77 | 4.34 / 5.41 | 62.21 / 47.48 |
| 1 | AB | 92.35 / 49.73 | 85.12 / 35.70 | 11.44 / 11.30 | 48.60 / 11.93 | 2.78 / 2.30 | 35.41 / 32.66 |
| 2 | BA | 65.16 / 37.73 | 84.92 / 36.27 | 11.37 / 11.31 | 31.09 / 10.44 | 2.04 / 1.82 | 28.11 / 22.82 |
| 3 | AB | 38.65 / 26.55 | 88.05 / 37.56 | 11.43 / 11.30 | 20.95 / 7.67 | 0.98 / 1.43 | 14.89 / 15.62 |
| Median | 1–3 | 65.16 / 37.73 | 85.12 / 36.27 | 11.43 / 11.30 | 31.09 / 10.44 | 2.04 / 1.82 | 28.11 / 22.82 |
| Paired saving | 1–3 | 42.10% | 57.34% | — | 66.43% | 10.63% | 7.77% |

B saved 31.31–46.15% wall and 57.28–58.06% CPU across the three measured pairs. The unchanged branch phase ranged from 14.89 to 35.41 s. In pair 3, B spent longer both in branches and in native prepare. The repeatable reduction is inside midpoint scoring. The patch leaves the separate native preparation kernel unchanged.

### Ranked boundary, zero η and positive loss

Keep the saved tree and GTR+R4 model. Use D = 1.8469665432908, T = 0, L = 1.168193297651436 from the earlier [high-rate control](matrix-linux-20261224.md) and η = 0. This reproduces the boundary dispatch on a realized high-rate fit. The exact intermediate ML state is unavailable.

All eight driver exits were 0 at the expected partial clock stop. Each branch-enabled search charged 3,841,024 unrestricted placements and 4,109,295 total evaluations after 15 branch updates and 19,996 NNIs. Both arms recorded 3,830,983 dominated positions and 1,056 reused scale blocks. All returned J = −6648076.695966588, no accepted moves and the same ordered digest `f4e15259d811b304…`.

| Pair | Order | Wall s | CPU s | Peak GiB | Midpoint s | Native prepare s | Branches s |
|---|:---:|---:|---:|---:|---:|---:|---:|
| Warm | BA | 33.61 / 39.46 | 53.11 / 40.65 | 11.49 / 11.48 | 15.02 / 13.30 | 1.42 / 2.21 | 14.87 / 20.03 |
| 1 | AB | 30.51 / 25.48 | 51.72 / 42.31 | 11.48 / 11.48 | 12.24 / 9.26 | 1.48 / 0.84 | 14.38 / 13.25 |
| 2 | BA | 39.81 / 32.66 | 54.46 / 41.12 | 11.48 / 11.48 | 16.24 / 10.12 | 1.26 / 2.54 | 19.26 / 17.16 |
| 3 | AB | 56.13 / 45.75 | 51.10 / 39.14 | 11.48 / 11.48 | 23.84 / 11.39 | 2.70 / 1.75 | 25.73 / 28.96 |
| Median | 1–3 | 39.81 / 32.66 | 51.72 / 41.12 | 11.48 / 11.48 | 16.24 / 10.12 | 1.48 / 1.75 | 19.26 / 17.16 |
| Paired saving | 1–3 | 17.97% | 23.40% | — | 37.71% | 35.27% | 7.82% |

Measured wall savings ranged from 16.48 to 18.49%. Midpoint savings ranged from 24.35 to 52.23%. The warm B process took 5.85 s longer even as its midpoint was 1.72 s faster. Branch time rose by 5.16 s in that pair. In measured pair 2 native preparation more than doubled. Median wall savings fell below 20% despite larger midpoint and CPU savings.

### Fixed boundary CLI

The fixed CLI keeps the same inputs as the ranked boundary replay with branch optimization off. All eight processes returned feasible exit 6 at 1,939,997 evaluations. They recorded 1,920,001 counter visits, 1,916,367 dominated positions and 480 scale reads, with zero `native_prepare` time. All returned J = −6648076.695966787, zero reconciliation difference and the original tree. The complete search, model, scores, numerical reconciliation, reconciliation state, warnings, ordered trace (`5e6efea057db…`), Newick (`a0141451d9d9…`) and quality table agreed. CLI stdout matched each run JSON.

| Pair | Order | Wall s | CPU s | Peak GiB | Midpoint s |
|---|:---:|---:|---:|---:|---:|
| Warm | AB | 23.23 / 17.62 | 31.46 / 20.32 | 10.93 / 10.93 | 12.04 / 6.05 |
| 1 | BA | 21.54 / 21.04 | 33.75 / 20.29 | 10.93 / 10.23 | 9.78 / 7.76 |
| 2 | AB | 24.86 / 20.48 | 32.80 / 19.73 | 10.93 / 10.93 | 13.26 / 5.83 |
| 3 | BA | 24.03 / 18.97 | 29.86 / 20.29 | 10.93 / 10.93 | 10.91 / 6.73 |
| Median | 1–3 | 24.03 / 20.48 | 32.80 / 20.29 | 10.93 / 10.93 | 10.91 / 6.73 |
| Paired saving | 1–3 | 17.64% | 39.85% | — | 38.34% |

B won all three midpoint comparisons. Wall savings ranged from 2.32 to 21.05%. In pair 1 the midpoint saved 2.03 s but the rest of the process used about 1.53 s more. The fixed CLI's median process saving fell below 20%. All eight CLIs reported the same 1,005 warnings about bounded search, traceback, refinement, assumed detection and unused species branch lengths.

All comparisons include setup. None repeats the 17-round adaptive ML search. The archived ML search enabled `radius4-adaptive` and NNI and SPR batching. With eight refinements its streamed joint, sequence and reconciliation limits are 8/4/4. The subsequent full-branch union uses 8/3/3. Both ranked replays use 32/8/8 streaming limits with staging and batching disabled. The floors can therefore differ from production. The fixed boundary CLI has no ranked shortlist.

For selected main panels the Apple path uses 8-bit saturated penalties at scale 128 and a 16-target lookup. The intended GCC 13.2 x86 path uses 16-bit penalties at scale 4,096, partial sums in groups of 64 and the existing AVX midpoint kernel when available. Both round down. Interval screening on both platforms checks sums after groups of up to 128 patterns. Neither the wall savings nor the early-rejection counts transfer directly to the Xeon target.

## Verification and limits

* `patch -p1 -F0` applied without offsets or rejects. All files under `src`, `include` and `tests` then matched the tested scratch tree byte for byte. The patch SHA-256 is `ec2044b07b3ed98ac9ae06ccebb543b331b5a6f3de23a4d417bad0dd684d7b77`. It changes the internal SPR header, the search dispatch, the scorer and `spr_boundary_tests.cpp`. All 21 preserved specification files matched the manifest.
* Native Release configuration and builds succeeded. Initial full builds emitted 100 compiler warnings per arm. The final incremental build emitted 18, all present in A, including eight shadowing, nine conversion and one missing initializer warning. CTest passed 32/32 with no failures, skips or warnings in 104.69 s. The new test compares 240,000 selected placements with ordinary midpoint scoring on 8,192 tips and 37 patterns. It exercises an open seed, two panels with different cuts, ambiguity, exact and one-ULP ties, protected positions, an interrupted measurement and retry, scale reuse and a final-site underflow guard.
* A separate scratch audit on the saved 10,000-tip tree checked 160,000 positions at each zero-based SPR offset 99,786,703 and 299,560,102. The default floor was the maximum unfiltered midpoint in each window minus 10⁻⁵. At multiples of 97 within the window the floor was the exact score, otherwise at multiples of 59 it was the next larger double. Multiples of 251 and the central exploratory position were forced open. Every one of 9,916 survivors matched bitwise. All 310,084 drops were strictly below their floors, with no lost near ties. These are forced cutoffs for validation.
* A scratch allocator denied one request at a time for the 213,896,448-byte projection bank, 6,291,072-byte scale cache, 606,208-byte hint table and 16,383-byte partition marks. Each initial pass and retry checked 120,000 placements against unfiltered scoring. All 960,000 decisions were valid. Projection and hint denial each removed 118,041 positions on the first call versus 118,050 on retry. The other calls removed 118,050. A fallback can therefore change work inside the filter.
* The initial sanitizer probe mixed a Release core with instrumented objects. ASan reported a vector container overflow while resetting fixture rates before the new scorer ran. Rebuilding the core with ASan and UBSan at `-O1` gave 100 compiler warnings and resolved that failure. I ran both `high_rate_guards` and `dna_panel_reuse` with the generic 16-bit path and again with the original `-O2` Apple scorer and test flags against the instrumented core. Both focused runs exited 0 with no diagnostics. Container checks remained enabled. These runs do not cover x86 AVX.

```sh
ctest --test-dir "$BUILD/B" --parallel 4 --output-on-failure --no-tests=error \
  -R 'spr|sequence_|candidate_|timing_|budget_|progress_|ml_bounds|analysis_contract|optimizer_workspace|native_workspace|tree_workspace|x1_scope|native_leaf_projection|rate_reuse'
```

The positive-η CLI on B also exercised an actual 120 s wall limit. An initial setup attempt exited 2 because the input DTL object included output metadata. Passing exactly the three rates gave a feasible exit 6 with 307,628,271 evaluations, 307,360,000 charged SPR placements, 615,200,001 counter visits including lookahead, 61,344 scale reads and 307,199,448 dominated positions. No move was accepted. Search ended at 119.80 s, followed by final verification with zero reconciliation difference. The process used 127.90 s wall, 154.66 s CPU and 11.35 GiB peak RSS. Midpoint took 85.90 s and native prepare took 2.55 s. It emitted the same 1,005 warnings as the boundary CLI. A diagnostic build ran concurrently with this single-arm dispatch check. It contributes no timing ratio.

Next run the Linux pairs in the same allocation on eight physical Xeon 6966P-C cores. Check both the early and later ranked prefixes and the full adaptive trace, especially fitted placements after a refit. The parent integration owns Linux comparisons, the full suite, five-method refresh and implementation status. No speed claim here covers a full ML endpoint or convergence.

## Reproduction

The approved input archive matched SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`. The production DNA archive matched its companion SHA-256 `4be5b91198a49478fa8fade91bfba7271ca2827d592fa453ce6a8569efec3eb4`. Verify both before extracting to fresh private scratch directories. Reject absolute names, traversal, duplicate paths, links and special files. Copy regular members only. I verified all 30 inputs, all ten `ml/` outputs and the seven supplied replay inputs against the companion and [Linux inventory](handoff-linux-20261225.json). The earlier `etahour` plan matched `cefd6b746b40…`. Its timed boundary policy does not apply to the natural endpoint.

Build A from the supplied snapshot. Apply [the patch](../../benchmarks/streamed_spr/dna_rescore_work.patch) to a clean scratch copy B. Use separate directories, CMake 3.31.8 and CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412` at BG. For Linux use GCC 13.2 Release with the [handoff flags](handoff-linux-20261225.md#builds-and-reproduction).

```sh
patch -d "$B" -p1 -F0 < benchmarks/streamed_spr/dna_rescore_work.patch
export CXX=g++ CXXFLAGS=-I/usr/local/include
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for arm in A B
do
    src=$A
    if test "$arm" = B
    then
        src=$B
    fi
    cmake -S "$src" -B "$BUILD/$arm" -DCMAKE_BUILD_TYPE=Release \
      -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$BUILD/$arm" --parallel 4
done
```

### Short Linux CLI probes

Export BIN for one native executable, DIR for `large-x1-b-dna`, ML for the extracted `ml` directory, CORES for eight assigned physical cores and OUT for a fresh output directory. Set STAGE to `boundary` or `main`. Run once per arm with fresh OUT. The boundary probe fixes branches and charges exactly 1,920,000 SPR placements after initialization and NNI. Main uses the endpoint parameters and optimizes branches. Its 120 s wall allowance is for checking dispatch. For a sufficiently long main scan, expect zero scale reads on A and positive scale reads on B. For the fixed boundary case expect 480 on each. Use the matched driver below for a fixed ranked prefix, or omit the wall limit and finish the round on both builds. Compare exits, charges, stop reasons and scientific outputs before computing a ratio.

```sh
python3 - <<'PY'
import json, os, pathlib, subprocess
P = pathlib.Path
d, ml, out = (P(os.environ[k]).resolve() for k in ("DIR", "ML", "OUT"))
out.mkdir()
m = json.loads((ml / "aioi.run.json").read_text())["model"]
main = os.environ["STAGE"] == "main"
dtl = {k: m["dtl_parameters"][k] for k in ("duplication","transfer","loss")} if main else dict(
    duplication=1.8469665432908, transfer=0, loss=1.168193297651436)
(out / "dtl.json").write_text(json.dumps(dtl))
args = [os.environ["BIN"], "infer", "--species-tree", d / "species.nwk",
        "--gene-tree", ml / "aioi.gene_tree.nwk", "--mapping", d / "mapping.tsv",
        "--alignment", d / "alignment.fa"]
args += """--datatype dna --model GTR+R4 --reconciliation DTLX --parameter-mode fixed
--threads 8 --seed 0 --root-search fixed --root-support off --traceback-mode off
--topology-moves spr --spr-radius 0 --spr-staging off --spr-batching off
--nni-batching off""".split()
args += ["--x-rate", "fixed:" + str(m["eta"] if main else 0),
         "--dtl-parameters", out / "dtl.json", "--branch-optimization", "on" if main else "off",
         "--max-evaluations", "500000000" if main else "1939997", "--max-rounds", "1",
         "--profile-timing", out / "timing.json", "--progress-log", out / "progress.jsonl",
         "--progress-interval", "10", "--prefix", out / "run"]
for key in ("frequencies", "exchangeabilities", "category_rates", "category_weights"):
    args += ["--" + key.replace("category_", "free-rate-"), ",".join(map(str, m[key]))]
if main:
    args += ["--max-wall-seconds", "120"]
cmd = ["taskset", "-c", os.environ["CORES"], "/usr/bin/time",
       "-f", "%e %U %S %M", "-o", out / "time", *args]
with (out / "stdout").open("wb") as log, (out / "stderr").open("wb") as err:
    rc = subprocess.run(cmd, stdout=log, stderr=err).returncode
r = json.loads((out / "run.run.json").read_text())
assert rc == r["exit_code"] and rc in (0, 6) and r["scores"]["feasible"]
assert abs(r["final_reconciliation_log_difference"]) < 1e-6
print(rc, r["search"]["stop_reason"], r["search"]["evaluations"],
      json.loads((out / "timing.json").read_text())["counters"]["spr_reused_scale_blocks"])
PY
```

### Matched ranked prefix

The scratch wrapper below uses the [existing ranked driver source](matrix-linux-20261224.json) and its tree, trace and score digest. It only changes fixtures, instrumentation and the counter-based stop. Export SRC for the arm’s source tree, ML as above and ARM for the corresponding build directory. Work in the scratch directory containing `raw/large-x1-b-dna`. Compile once per arm. Both ranked replays use 500 million available evaluations and the ordinary `search_nni` branch and shortlist logic. The synthetic wall clock stops the main replay after 12,800,000 counter visits. The wrapper checks 6,400,001 SPR proposals including the uncharged next move. The 6.4 million charged positions include one open 160,000-position panel and thirteen 480,000-position panels. For the boundary replay, the counter advances once per placement. The clock stops after the 1,024-position seed and twelve 320,000-position panels.

```sh
python3 - <<'PY'
import json, os
from pathlib import Path as P
s = json.loads((P(os.environ["SRC"]) / "docs/validation/matrix-linux-20261224.json")
               .read_text())["examples"]["ranked_driver_source"]
m = json.loads((P(os.environ["ML"]) / "aioi.run.json").read_text())["model"]
P("params.hpp").write_text("".join(
    "p." + k.replace("category_", "free_rate_") + "={" + ",".join(map(str, m[k])) + "};\n"
    for k in ("frequencies", "exchangeabilities", "category_rates", "category_weights")))
s = s.replace("std::size_t cap;\nClock::time_point spr;", "size_t cap;")
s = s.replace("    if(n && spr==Clock::time_point{}) spr=Clock::now();\n", "")
s = s[:s.index("    check(argc")] + '''    check(argc==4,"ARGS tree eta positions");
    auto x=load("raw/large-x1-b-dna","dna");
    x.gene=parse_newick(read_text(argv[1]),false);
    const auto eta=std::stod(argv[2]);
    SubstitutionParameters p;
    #include "params.hpp"
    if(eta) x.rates={0.8182647259525384,0.,0.};
    else x.rates={1.8469665432908,0.,1.168193297651436};
''' + s[s.index("    x.model=make_substitution"):]
s = s.replace("cap=number(argv[3]);", "cap=number(argv[3])*(eta?2:1);")
s = s.replace("seq,&dtl,0.,o", "seq,&dtl,eta,o").replace("nni+cap+1", "nni+number(argv[3])+1")
s = s.replace('<<" workers="', '<<" scale="<<count(TimingCounter::spr_reused_scale_blocks)<<" workers="')
s = s.replace("spr_ns=", "native_ns=").replace("ns(spr)", "phase(TimingPhase::native_prepare)")
P("driver.cpp").write_text(s)
PY
c++ -std=c++20 -O3 -DNDEBUG -I"$SRC/include" -I"$SRC/benchmarks/streamed_spr" \
  driver.cpp "$ARM/libaioi_core.a" -L"$ARM/lib" -Wl,-rpath,"$ARM/lib" \
  -lhmsbeagle -pthread -o "$ARM/run"
taskset -c "$CORES" /usr/bin/time -f '%e %U %S %M' "$ARM/run" \
  "$ML/aioi.gene_tree.nwk" 0.49543538672229614 6400000
taskset -c "$CORES" /usr/bin/time -f '%e %U %S %M' "$ARM/run" \
  "$ML/aioi.gene_tree.nwk" 0 3841024
```

On macOS I used AppleClang 21, `AIOI_ORDERED_APPLE_TRANSITION=1`, `AIOI_NATIVE_AVX20_ENABLED=0` and the build's versioned BEAGLE dylib. The fixed-mode CLI rejects the ML-only `--sequence-seed` option. A preliminary invocation exited 3 and both measured arms omitted that option. I used the same CLI arguments without Linux affinity or GNU time and measured the child with `wait4`. On Linux use the default native core dispatch. Repeat the main and ranked boundary pairs in BA, AB, BA, AB order and the fixed boundary CLI pairs in AB, BA, AB, BA order. Discard the first pair of timings for each. GNU time reports peak RSS in KiB.
