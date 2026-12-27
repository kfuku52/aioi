# GTR+R4 refits after a rare-component correction, 27 December 2026

- Patch [`benchmarks/streamed_spr/r4_joint_fit_work.patch`](../../benchmarks/streamed_spr/r4_joint_fit_work.patch)
- Report `docs/validation/r4-joint-fit-work-20261227.md`
- Patch SHA-256 `0dd5adaf04945ea71cb225b5734f5c80cbaf9eeb1b6670b6fa1bc385c1c560d8`
- Patch SHA-256 measured before normalizing the three blank context lines (12, 20 and 84) `353c657a4a3c9bb9b6f93eb82b2871e7c3e11478cfd9a1476ef74622e9e96e8e`

**Eight-worker CPU per charged fit score fell 9.5% across two short pairs.** The clonal fit cost 1.7% more CPU
and the capped CLI ran slower. Concurrent Mac timings are preliminary. No end-to-end gain is established.
A is the supplied snapshot (reported `a8defb4b`, tree `0a83ea0f`, no Git metadata). B adds only this patch.
A and B use identical restart settings. The original 10k-tip X1-B restart comparison reached different optima.

## Native fit work and parity

Changing one weight can affect every normalized rate. The 120 positive visits had 120 distinct
(frequencies, Q, eigensystem, rate) keys. To keep one transition matrix in registers across class rows,
`PatternBand::combine_dna` selects the ordinary non-root loop once. A non-inlined helper adds the logs
in order between 128-row tiles. Keeping final tiles inline avoids 982,800 extra calls. Code grew 372 bytes.
No new flag or cache. Worker affinity, key resets, normalization, arithmetic order, safety checks and polls stay intact.
Roots, zero rates, deferred scaling, two-band and log fallbacks, LG and branch/SPR scoring keep their paths.

The new `r4_joint_fit_parity` test uses 8,192 balanced tips, 521 DNA patterns, seed 477 and nonuniform GTR.
`FreeRateLine::scale` changes 16,382 branches before `ParameterEstimator::fit_sequence`. J is sequence-only.
Both builds at one and eight workers gave bitwise identical scores, raw parameters, fitted Q, rates and weights
(SHA-256 `6b9ef6da2257219b93707f7700b150ea7e64fbe14902abdc0c88d0c07a3f81d5`).
J went from -1967073.6112427453 to -1950929.0949783009 after restart and -1950922.8336260852 at the cap.
At eight workers the restored score and fresh BEAGLE agreed exactly. Both arms used 32 scores and 33 installs.
After 14 gradient coordinates and four line probes, the cap preserved the best sample with zero accepted steps.
Native prepares were 32/256 (one/eight workers), with 524,224 matrices and 524,256 partials each.

Separate diagnostics confirmed ordinary eight-worker forest pruning on all 32 scores, no log fallback,
matching models and eight zero rates on the identity path. Weight sum and weighted mean rate were one within 2e-15.
In `prune_projected_dna` with `!defer_scaling`, sum `n = entry.children.size()` and `ceil(n/128)` over
non-root internal visits. The 120 positive categories gave 93,747,000 rows, 1,414,680 tiles and 982,800 node visits.
Uninstrumented arm64 assembly showed one stack reload of the matrix per row in A and one per helper
return in B. Estimated reloads fell **99.54%** to 1,414,680 - 982,800 = 431,880. At 128 bytes per matrix,
stack loads fell from 11,443.73 to 52.72 MiB (**355.97 MiB per score** saved), excluding initial loads and stores.

## Preliminary timings and controls

Times cover `fit_sequence` including installs and worker creation. Each run used one worker then eight.
After one warmup per arm the eight-worker mean fell from 36.75 to 33.28 CPU ms per score.

| Workers, order | CPU A / B (s) | Change | Wall A / B (s) |
| --- | --- | ---: | --- |
| 8, AB | 1.1226 / 1.0160 | -9.5% | 3.3851 / 2.3779 |
| 8, BA | 1.2297 / 1.1139 | -9.4% | 1.3686 / 1.5139 |
| 1, AB | 1.2883 / 1.4934 | +15.9% | 10.2905 / 21.6232 |
| 1, BA | 1.4114 / 1.4347 | +1.7% | 21.4046 / 17.4412 |

The serial path bypasses the change. An excluded three-lane division trial lost both 32-score pairs
(A/trial CPU seconds 1.286/1.318 and 1.212/1.227). Deadline and optimizer logging used separate scratch builds.

- With a **scripted 0.5 s deadline** and cap 52, the clock returned 0 at origin and for 32 reads, then 1.
  Both stopped at 32 charges with `max-wall-seconds` and identical incumbents. Real deadlines can bind differently.
- A **complete clonal DTLX fit** used a 641-site scratch harness. Copy the parent with no random draws
  below 32 descendant tips at zero length (256 groups, 635 patterns). Map halves to A/B on `(A,B);`,
  detection .9, D/T/L .1/.05/.2, uniform origin, ascertainment on, eta .1, eight workers, `AIOI_FIT_REUSE=1`, cap 4096.
  After 510 changed branches J went from -155423.91811313183 to -155000.33136398753 to -153962.7895461825.
  Sequence -76006.512655039303, reconciliation -77956.276891143207, correction 0.24539302937690971.
  Fresh J was -153962.78954618252 (within 3e-11). Both used 1,246 charges, 1,261 installs, 9,968 prepares,
  20,411,972 matrices and 20,413,218 partials. All 1,740 optimizer records matched bytewise across 33 gradients
  and 33 line searches (924 stencil, 160 line, 162 scalar scores, 462 verified derivatives, 32 accepted steps).
  The optimizer log SHA-256 was `392b6a6367cdc36cda3292a13b2bdd7ab39b974f6394bb8ef17bd388d6428035`.
- One **clonal AB pair** with logging, no warmup, took 5.473/5.568 CPU s and 25.359/36.158 wall s. Calling the
  helper on every tile took 5.682 CPU s. At 96 scores, A/every-tile/B used 0.570/0.488/0.498 CPU s, then
  0.476/0.515/0.473 in reverse order. With 7.26 vs 95.39 rows per node, savings fell to 28.38 MiB per score.
- The **sparse DTLX CLI** below exited 6 at 33,280/33,280 evaluations before restart or topology search.
  J -85392.5011080406, sequence -7596.772754765483, reconciliation -77795.72835327512, 11 branch updates,
  zero accepted moves, 395 fit scores, 396 installs, 14 gradients, 13 line searches, 6,487,283 matrices and
  6,487,810 partials. Trace (initial 1, branches 32,885), tree and species quality matched bytewise.
  All 78 counters, 82 phase counts and six warnings matched. Elapsed 105.09/198.32 s, peak RSS
  1,466,073,088/1,476,542,464 bytes. Inclusive run 105.12/198.78 s, fit 3.25/6.44 s, branches 11.71/28.53 s.
  B overlapped another build. 96.6% of the extra time fell outside the fit.
- For the **small BEAGLE trace** use [the CTest fit inputs](../../tests/integration/free_rate_restart.cmake) with fresh
  prefixes and `--parameter-mode ml --threads 8 --seed 0 --freerate-restart --max-evaluations 15000`.
  Both accepted at 14,375 (J -2736.7218473702924 to -2732.9658653391684) and exited 6 at J -2732.946551017528.
  All 15 trace rows, tree bytes and work counts matched.

## Reproduce on macOS

The original runs used macOS 27.3.1 arm64, AppleClang 21.0.0.21000503, C++20 Release (`-O3 -DNDEBUG`).
Full native CTest passed A 88/88 (2114.72 s), B 89/89 (3143.39 s), every-tile 89/89 (2994.61 s).
No failures or skips. Each build had 100 existing compiler warnings and each test log one CMP0054 warning.
Two independent verifier runs timed out at 600 s each. This revision rechecked the hash and patch in both directions.

Run both blocks in the same `sh` from the snapshot root. Export `CMAKE_BIN` (directory with CMake and
CTest 3.31.8), `AIOI_BEAGLE_SOURCE_DIR` (local source at `615c85312953c7febffc0d79b213d060e5302412`)
and `TMPDIR` (outside the source). Use the same compiler for both arms. Link B's test object against A.

```sh
set -eu
umask 077
W=$(mktemp -d "$TMPDIR/r4.XXXXXXXX")
echo "Builds and logs in $W"
for arm in A B; do cp -R "$PWD" "$W/$arm"; done
patch -d "$W/B" -p1 -F0 -i "$PWD/benchmarks/streamed_spr/r4_joint_fit_work.patch"
for arm in A B; do
    b="$W/build-$arm"
    "$CMAKE_BIN/cmake" -G "Unix Makefiles" -S "$W/$arm" -B "$b" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
        -DAIOI_BEAGLE_SOURCE_DIR="$AIOI_BEAGLE_SOURCE_DIR" >"$b.configure.log" 2>&1
    "$CMAKE_BIN/cmake" --build "$b" --parallel 3 >"$b.build.log" 2>&1
    "$CMAKE_BIN/ctest" --test-dir "$b" --output-on-failure >"$b.ctest.log" 2>&1
    otool -tvV "$b/CMakeFiles/aioi_core.dir/src/sequence/likelihood.cpp.o" >"$b.asm"
done
testbin=aioi_r4_joint_fit_tests
a="$W/build-A"
c++ -O3 -DNDEBUG -Wl,-search_paths_first -Wl,-headerpad_max_install_names -Wl,-rpath,"$a/lib" \
    "$W/build-B/CMakeFiles/$testbin.dir/tests/unit/r4_joint_fit_tests.cpp.o" \
    "$a/libaioi_core.a" "$a/lib/libhmsbeagle.1.dylib" -o "$a/$testbin"
for run in warm-A warm-B AB-A AB-B BA-B BA-A; do
    "$W/build-${run#*-}/$testbin" >"$W/$run"
    sed '/^CPU /d' "$W/$run" >"$W/$run.fixed"
    cmp "$W/warm-A.fixed" "$W/$run.fixed"
    grep -H '^CPU ' "$W/$run"
done
grep '^workers 8 classes 1 used 32 ' "$W/warm-A.fixed"
```

For the separate sparse CLI control, Python 3 only generates the fixture. Exit 6 is the expected cap.

```sh
cd "$W"
python3 - <<'PY'
from pathlib import Path
nodes = []
with open("data.fa", "w") as fa, open("map.tsv", "w") as mp:
    print("gene\tspecies", file=mp)
    for i in range(8192):
        k = i % 4096
        nodes.append(f"t{i}:" + (".2" if k < 5 else "0"))
        dna = "".join("ACGT"[j // 4**k % 4] for j in range(521)) if k < 5 else "A"*521
        print(f">t{i}\n{dna}", file=fa)
        print(f"t{i}", "AB"[i // 4096], sep="\t", file=mp)
while len(nodes) > 2:
    nodes = [f"({a},{b}):0" for a, b in zip(nodes[::2], nodes[1::2])]
Path("gene.nwk").write_text("(" + ",".join(nodes) + ");\n")
Path("species.nwk").write_text("(A,B);\n")
PY
for arm in A B; do
    rc=0
    "build-$arm/aioi" infer --species-tree species.nwk --gene-tree gene.nwk --alignment data.fa \
        --mapping map.tsv --datatype dna --model GTR+R4 --reconciliation DTLX --parameter-mode ml \
        --x-rate fixed:0 --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
        --sequence-seed off --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
        --free-rate-rates .087,.435,1.092,2.392 --free-rate-weights 1,1,1,1 --freerate-restart \
        --max-rounds 100 --max-evaluations 33280 --prefix "cli-$arm" --profile-timing "timing-$arm.json" \
        >"cli-$arm.stdout" 2>"cli-$arm.stderr" || rc=$?
    test "$rc" -eq 6
done
for ext in search.jsonl gene_tree.nwk species_quality.used.tsv; do cmp "cli-A.$ext" "cli-B.$ext"; done
```

**Before adoption on Linux x86-64**, verify GCC 13.2 Release with AVX and `AIOI_ORDERED_R4` (`-ffp-contract=off`,
no FMA or fast math). Use shared native rooted GTR+R4 without +I, eight workers, at least 8,192 tips,
512-2,048 patterns and no blocking, memory plan or CPU cap. Verify the forest split and inspect the loops
with `objdump -drC`. If GCC already hoists the loads, the helper may only add cost. Pair X1-B with
`--freerate-restart` in both arms, fixed placement and opposite orders. Compare charges, models, scores,
trees and traces before CPU per fit score and wall time. Worker `native_prepare` times can overlap.
No DRAM measurement, production edits, five-method comparison or new X1-B result are included.
