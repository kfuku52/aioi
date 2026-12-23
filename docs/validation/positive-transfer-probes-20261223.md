# Positive-transfer root probes, 23 December 2026

Adaptive screening cut median DNA root-pass wall time by **31.3%** and
process CPU by **48.0%** on Shirokane with identical ordered results.
The original study probe at `196bed8d` (aioi 0.1.60-dev) measures free-η
DTLX profiles on fixed trees. CLI inference and tree accuracy are outside scope.

## Shirokane · large-x1-b-dna

Task `137028147.1` exited 0 on a shared Xeon 6966P-C (mjobs, eight
pinned cores, GCC 13.2 Release). DNA used GTR+R4 with 1,536 sites.
Both X1 simulations have 10,000 tips in 1,000 species. The same binary
ran a fixed 32-knot grid (F) and adaptive refinement (A). One excluded
A/F warm-up preceded F/A and A/F. Times in seconds cover setup through
teardown, excluding input, initial scoring and output.

| Pair | F wall | A wall | F CPU | A CPU | F screen | A screen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 156.936 | 103.373 | 1014.330 | 527.731 | 131.004 | 77.960 |
| 2 | 149.025 | 106.686 | 1017.337 | 528.653 | 123.837 | 81.265 |
| Median | 152.981 | 105.030 | 1015.833 | 528.192 | 127.421 | 79.613 |

Median profile plus teardown took 25.481/25.340 s (F/A). The final
process record including warm-up agrees with `0.time` at 795.92 s wall
(4,900 s limit), 4,662.76 s CPU and 4,697,360 KiB peak RSS (4.480 GiB
across both arms). The wrapper reported 1,345.02 other core-seconds.
Two pairs on a shared host limit timing precision.

All 19,997 edges were batched and complete per arm. Each skipped 19,986
and fitted 11. Grid scores fell **64.7%**, from 639,904 to 226,113.
Adaptive stages sampled 9, 3 and 3 columns for 179,973 + 45,867 + 273
scores, leaving 19,996, 207 and 0 edges unresolved. Both arms charged
739,977 trials against 2,000,000. Skips cost 32 plus five starts and
survivors cost 32 plus ordinary trials. Subtracting avoided grid scores
gives 326,186 adaptive trials. Sparse columns still need tree traversals.

Independent verification streamed the tar (`tarfile`, `r|gz`) without
extraction. Archive and member SHA-256 values matched the JSON,
including stdout in the final command record. All four 19,997-row
blocks matched byte for byte after removing rep and mode, including
edge order, completion, skips, charges, η and all score fields.
Recomputing finite objectives and replaying improvements (>1e−8)
from the incumbent confirmed edge **2** as ordered winner and maximum
in every arm, η 0.47348309067933569, reconciliation −37053.886448105441
and joint −7098533.8728000307. Skips carry baseline fields and −∞
objective. Their optima remain untested.

## Mac controls

Darwin 27 arm64, Apple Clang 21 Release, CMake 3.31.8, no CPU binding.

**large-x1-a-aa**, LG+R4, 768 sites. One A/F pair without warm-up
finished in 229.49 s (1,000 s limit), 1,118.10 CPU s and 8.066 GiB peak
RSS. Wall time fell 39.5% and CPU 49.0% in this single observation.
Order effects and host load remain uncontrolled.

| Arm | Wall s | CPU s | Screen s | Profile s | Grid scores |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 84.040 | 375.280 | 60.812 | 23.176 | 179,973 + 40,011 + 242 = 220,226 |
| F | 138.886 | 736.336 | 112.728 | 26.109 | 639,904 |

Both passes batched all 19,997 edges. The same checks found identical
rows, 19,988 skips, 739,970 charges and edge 2 at η 0.53291591253345316,
reconciliation −37058.179293302179 and joint −4390034.9317069519.

**Ineligible controls.** Preprocessed Triphyophyllum/Ancistrocladus
OG0000042 DNA and protein share 502 tips, 24 species and branch lengths.
Alignment SHA-256 prefixes are `457e0c225ba4` and `98269ff1557d`.
Both paired commands exited 1 in warm-up (0/2 pairs each, no grid).
A scratch harness checked `score_tree` and `RootProfileWorkers` on
unpatched sources.

* DNA (1,503 sites) failed with `Nonfinite starting objective`.
  Unpatched sequence log L was −∞ with finite reconciliation
  (−2789.766707). The tree has 24 zero-length branches.
  Tip state masks within two zero-length components had empty
  intersections at three sites in total.
* Protein (501 sites) failed with `Ordered worker dispatch unavailable`.
  Its initial joint score was −83227.963884. The diagnostic requests
  the large backend, which requires 511–2,047 species-tree nodes.
  Both fixtures have 47. The ordinary small-tree path used four of eight
  requested workers, completed 1,001/1,001 protein edges, skipped none
  and charged 23,499. It chose edge 424, η 0.30175019858529772,
  joint −83213.517068023299. All 1,001 rows matched scalar replay
  in order, η, sequence, reconciliation, objective and trials after
  subtracting nine small-grid charges per edge (14,490 scalar trials).

## Reproduction and provenance

In a disposable `196bed8d` copy place the study archive's original
`adaptive_eta.cpp` and `adaptive_eta.patch` in `benchmarks/streamed_spr`.
Set `BEAGLE` to the pinned source and `DATA` to the fixture parent.
Each case uses `start.nwk`, `species.nwk`, `mapping.tsv`, `alignment.fa`,
supplied lengths, detection one, D=T=0.1, L=0.2 and initial η 0.35
(DNA) or 0.45 (protein). Save stdout (TSV) and stderr per command.

```sh
patch -p1 < benchmarks/streamed_spr/adaptive_eta.patch
cat >> CMakeLists.txt <<'EOF'
add_executable(probe benchmarks/streamed_spr/adaptive_eta.cpp)
target_link_libraries(probe PRIVATE aioi_core)
EOF
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build build --target probe -j3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
build/probe "$DATA/large-x1-b-dna" dna .1 8 fa 2 .35 0 2000000 .1 .2
build/probe "$DATA/large-x1-a-aa" aa .1 8 af 1
build/probe "$DATA/OG0000042-dna" dna .1 8 af 2
build/probe "$DATA/OG0000042-aa" aa .1 8 af 2
build/probe "$DATA/OG0000042-aa" aa .1 8 scalar 1
```

Driver, patch, full commit plus LF and JSON data digest matched
`upload.sha256` entries (data refers to `inputs.sha256`).
Local X1 files matched the ordered-root inventory.
The Linux program, scripts and raw inputs were not rehashed. Manifest
SHA-256 prefixes include `2b541baf036d` (build), `6dac062b4487` (run),
`24d4fc6c2e1b` (measure), `23a6d9b65607` (pinning), `cc2bb0548e17`
(submit) and `0800d51b002c` (input inventory).

```text
driver   e097fa3866ec79b1fa7728cc16c310b32fd2c7c0ca806ae77730d624a940d88b
patch    2e21e175c68b804b350e58dafcde59291233eeca61132018ff70a0c50718b5c1
upload   1be20a37a588292e283bf6bd2dc1028854005cb682696b6007c458aa59b5d91a
program  68c15a7d38f527d15a677b3d10045cccbd59dbeb3f68d2f157775bccae1f17e1
tar.gz   7d99f961bba5cf6a1521f1271c60efcb20932a1cb22147a3a3b71124288a8fb4
0.out    7b309b992a90c1058814d239d6df9430a52baf0e1f006c2e21165b65a7b45240
```

Submitted tasks `137028147.2–10`, incremental `137028169.1–6` and SPR
`137028178.1–6` are outside this check. No partial results enter
the comparison. Production adoption and the standing suite are separate.
