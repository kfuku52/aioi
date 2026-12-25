# LG+R4 midpoint reuse in radius-four SPR

25 December 2026 JST · 0.1.61-dev · snapshot `08c625a9` after `fc6f4930`
· M1/M4/M6 · AIOI_SPEC v0.3.0 §§7–8, 12–13, 16 · RQ-08–12, RQ-16–18, RQ-20

**Median paired wall savings on 768-pattern replays were 22.17% for
mosaic and 33.43% for skew** on Mac. CPU fell 20.67% and 22.20%.
Peak RSS rose about 0.11 GiB. In one overlapping pair of mosaic ML runs,
midpoint time fell 31.11% and CLI wall fell 2.90%.

A is the supplied code. B adds the [isolated trial](../../benchmarks/streamed_spr/lg_midpoint_reuse.patch)
with SHA-256 `5b4ab359539aaf892c5d0a7a896fd350cde9d4e052eab486e95b1c5cfd68c78c`.

## Active path

The [Linux controls](complex-linux-20261225.md) spent 1,309 and 1,386
inclusive seconds on midpoints. Improving adaptive rounds use
`scan_spr(4,false,false)` with `SprSequenceLikelihood`. The moved
stem already shares `active_full`. B reuses two other quantities.

* Above a suppressed parent the original outside and sister are unchanged.
  Extend the source pass to the grandparent and share full and half
  projections with their scales across cuts in each site block. Rebuild
  the changed inside path. Omit unused full projections at the top and
  outward radius boundary while retaining the inward path.
* Split preparation by subtree. Save full rows at disjoint 63–255-node
  subtree roots within 64 MiB after a complete pass. Later batches skip
  only subtrees untouched by cut pairs, targets or outside paths.
  Rows expire with the immutable workspace. Allocation failure can disable reuse.

Sharing requires large local LG+R4, dense node IDs, eight workers, ordinary
floating-point controls and no CPU or memory limit. GCC 13 x86-64 also gets the existing
AVX singleton-tip and fused edge kernels with FP contraction off. Gaps and
ambiguities retain full projection. Arm keeps its ordered kernels.
Site order, block widths, caps, deadlines, rankings and rechecks stay intact.

## Mosaic DTLX ML

Both runs shared a 12-CPU Mac with Darwin 27 arm64 and AppleClang 21.
Builds, tests and replays overlapped. Load differed between arms.

| Build | Launch to exit s | CPU s | Peak GiB | Midpoint s | Calls |
|---|---|---|---|---|---|
| A | 1264.95 | 2117.03 | 6.808 | 93.51 | 6 |
| B | 1228.25 | 2077.29 | 5.933 | 64.41 | 6 |

Both radius-four scans ran at D = T = 0.1, L = 0.2 and η = 0. The
1,800,000-evaluation boundary stage stopped during second-round branch
fitting. The main stage used 600,000. Each CLI exited 6 with a verified
feasible result, 526,291 topology candidates, 39,994 root candidates,
36 SPR moves and 99,637 branch updates.

All 16 trace rows, search fields at 31 nonperiodic progress events,
length-labelled Newick (SHA-256 prefix `0a6c733ba1301326`), model, scores
and evaluation ledger matched. Joint log likelihood was −4,274,054.577773007
(sequence −4,244,471.543935289, reconciliation −29,583.033837718).
The final reconciliation difference was −7.28e-12. Both recorded eight
null diagnostic points, eight unwinds each in DTL construction, certification
and tree factorization, and none in midpoint scoring. The 1,005 warnings
matched, including 1,000 complete-detection notices.

Strict equality of physical work failed. The run records differed only
in executable, clocks, RSS and structured solves (585,884/585,138).
Of 76 timing counters, 72 matched. B had 746 fewer tree solves and
recipient calls, seven fewer positive recipient calls and 12,987 fewer
positive rows. Of 82 phase call counts, 78 matched. Tree solve, linear
solve and recipient aggregation each fell by 746 and optimized positive
recipient calls by seven. This is consistent with [dynamic DTL work](lg-spr-half-matrices-20261205.md)
assigned to worker-local models. A single pair cannot identify the cause.

## Ordered replays

Each fresh process scored the starting tree's full radius-four neighborhood
at default LG+R4 using the first 129 or all 768 patterns. Time spans workspace
construction through file close. Each row used one warm-up pair then BA,
AB, BA on mosaic and AB, BA, AB on skew. Warm-ups reversed the first pair.
Saved is median paired 100 × (1 − B/A). CPU shows median user plus system
seconds. RSS shows the largest measured peak per arm from macOS bytes.

| Layout | Case | Patterns | Wall pairs A/B | Saved | CPU A/B | Peak GiB A/B |
|---|---|---|---|---|---|---|
| Native | Mosaic | 768 | 33.12/23.34, 22.74/17.70, 28.84/23.88 | 22.17% | 118.23/93.16 | 1.190/1.303 |
| Native | Skew | 768 | 31.28/19.96, 28.05/18.67, 34.43/35.71 | 33.43% | 122.71/92.24 | 1.191/1.297 |
| Native | Mosaic | 129 | 15.60/12.40, 15.93/14.46, 19.11/16.00 | 16.26% | 22.56/18.13 | 1.155/1.223 |
| Native | Skew | 129 | 17.71/14.74, 17.24/13.40, 22.29/21.01 | 16.76% | 22.41/18.30 | 1.149/1.211 |
| Eight sites | Mosaic | 129 | 24.64/20.29, 14.90/9.86, 14.48/8.86 | 33.81% | 29.58/19.69 | 0.715/0.730 |
| Eight sites | Skew | 129 | 17.48/12.54, 11.01/8.09, 12.07/11.91 | 26.48% | 29.23/20.17 | 0.696/0.716 |

All 24 pairs including warm-ups matched bytewise on cut, target and score
for 243,060 mosaic and 245,052 skew moves each. Full-pattern SHA-256
prefixes were `9ddf7c5274f5` and `66a80eedfeb3`. Changing block width
alone changes baseline scores by up to 5.83e-10 at 129 patterns.

CPU fell in all 18 measured pairs and wall in 17. The final skew pair
used 123.08/98.54 CPU seconds but averaged 3.58/2.76 CPUs. Setup accounts
for 0.19 s of the 1.29 s wall loss. One-minute host load at replay launches
ranged from 76 to 227. Scheduling effects remain unresolved.

The native Arm layout groups 16 sites and up to 8,192 cuts. The eight-site
control sets `wide_local_protein(false)` in both scratch scorers for the
Xeon layout of 2,048 cuts, retaining Arm arithmetic and tip lookup.
Separate per-block timers surrounded preparation dispatch and placement.
Median paired savings were 50.39% and 44.99% in preparation, 20.94% and
14.04% in placement. A full eight-site block already uses four preparation
lanes. Skew's driver wall medians were close at 12.07 and 11.91 s despite
larger savings in the first two pairs.

A postorder count on the starts reproduced the ten logged batches.
Each scan has 79,880 ancestor steps. Counting distinct edges per batch
leaves 6,923 and 6,890 opposite rows per pattern. The 125 and 112 cached
roots reduce source visits per pattern from 199,980 to 61,988 and 68,802.
There were 59,588 and 61,084 internal frontier edges with no in-radius child.

## Reproduction

Use fresh copies. Apply `patch -p1 -F0 < "$PATCH"` only to B.
Set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. Use CMake 3.31.8
with local CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure
```

Use [mosaic-aa and skew-aa](complex-inputs-20261225.md) from the verified
archive `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Both have 10,000 tips, 1,000 species and 768 distinct patterns in 768
sites, with 275,518 and 274,985 gaps. Use the [ML command](complex-linux-20261225.md#reproduction)
with `TYPE=aa`, `MODEL=LG+R4`, `CAP=2400000`, `WALL=2700` and fresh output.

For a standalone replay, save the following as `replay.cpp` in scratch.
Pass a fixture folder, retained pattern count and fresh output file.

```cpp
#include "aioi/search.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include <bit>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sys/resource.h>
using namespace aioi;
int main(int, char** v) {
    const auto dir = std::filesystem::path(v[1]);
    auto t = parse_newick(read_text(dir/"start.nwk"), false);
    auto p = compress_patterns(parse_fasta(read_text(dir/"alignment.fa"), "aa"));
    const auto n = std::stoul(v[2]);
    p.masks.resize(n);
    p.weights.resize(n);
    const auto m = make_substitution(parse_model("LG+R4", Datatype::aa), Datatype::aa);
    std::ofstream out(v[3], std::ios::binary);
    out.exceptions(std::ios::badbit | std::ios::failbit);
    const auto w = detail::monotonic_seconds(), cpu = detail::process_cpu_seconds();
    detail::SprSequenceLikelihood scores(t,p,m,4,8);
    SprCandidates moves(t,4);
    while (moves.next_deferred()) {
        auto e = moves.move();
        double s = scores.score(e.pruned,e.target).value();
        if (!std::isfinite(s)) return 1;
        for (uint64_t x : {uint64_t(e.pruned),uint64_t(e.target),std::bit_cast<uint64_t>(s)})
            out.write(reinterpret_cast<const char*>(&x),8);
    }
    out.close();
    const auto wall = detail::monotonic_seconds()-w, used = detail::process_cpu_seconds()-cpu;
    rusage r{};
    getrusage(RUSAGE_SELF,&r);
    std::cout << wall << " " << used << " " << r.ru_maxrss << "\n";
    return scores.workers_used()!=8;
}
```

```sh
clang++ -std=c++20 -O3 -DNDEBUG -I"$SRC/include" replay.cpp \
  "$BUILD/libaioi_core.a" "$BUILD/lib/libhmsbeagle.1.dylib" \
  -Wl,-rpath,"$BUILD/lib" -o "$BUILD/replay"
"$BUILD/replay" "$DIR" "$N" "$OUT"
cmp "$OUT_A" "$OUT_B"
```

For the eight-site control, rebuild the edited scorer alone with
`-std=c++20 -O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1`,
`-DAIOI_NATIVE_AVX20_ENABLED=0` and the source include path. Link its
object before the core archive. The standalone replays omit reconciliation.

## Checks and limits

* Both Release suites passed **86/86**, serial A and four-way B. Each
  build emitted the same 102 warnings plus one CMake version test warning.
  All 18 hunks applied at exact coordinates. Only two of 227 source, header
  and test files differed. All 21 bundle hashes matched.
* The 4,099-tip, 19-pattern regression checks eight against 16 workers
  bitwise and samples full likelihoods within 1e-8. It covers varied and
  zero lengths, B/Z/J/X, gaps, missing data, skipped and rolled-back moves,
  interruption and retry, a one-cut revisit and a CPU-limited fill.
  Arm off, audit and active modes agreed on 3,000 mosaic moves at 19 patterns.
* A mixed sanitizer build reported a container overflow in uninstrumented
  `sequence_postorder`. With the whole core instrumented at `-O1 -DNDEBUG`
  and both replay drivers and scorers at `-O3` with the ordered Apple define,
  ASan/UBSan passed all 245,052 skew moves at 19 patterns. A/B bytes matched
  in each build mode. Baseline scores across modes differed by ≤9.32e-10.
* The forced AVX branch cross-compiled for macOS x86-64. GCC 13.2 Xeon validation,
  five-method comparison and integration remain separate parent work.
  Reference tests were off for this unchanged mathematical model.
  The supplied runtime lacked SciPy, jsonschema and DendroPy.
