# Workspace optimization evidence

Baseline c555fc397ffe8c4fc795f820dd08e52e7941e2c5, version0.1.20; candidate0.1.21. Release/native 72, reference-enabled 87, strict Linux ASan/UBSan/LSan 68, SIMD-OFF 72; all required phase receipts pass. Darwin sanitizer allocator/optimizer recovery7/7 cumulatively; initial missing-build receipt retained.

## Paired local measurements

Ratios are candidate/baseline paired medians, seven pairs per cell/panel after warmup. CPU/wall/RSS remain separate.

| Panel | Cell | Before CPU s | After CPU s | CPU ratio | Wall ratio | RSS ratio | CPU wins |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | optimizer-quadratic-4 | 1.221299 | 1.045864 | 0.851256 | 0.854679 | 1.000000 | 7/7 |
| 1 | optimizer-quadratic-12 | 1.258096 | 1.167189 | 0.925684 | 0.925471 | 1.000000 | 7/7 |
| 1 | optimizer-analytic-4 | 1.254186 | 0.888844 | 0.708520 | 0.709312 | 1.000000 | 7/7 |
| 1 | optimizer-analytic-12 | 1.273378 | 1.040730 | 0.813579 | 0.813594 | 1.000000 | 7/7 |
| 1 | optimizer-curved-4 | 1.279984 | 1.022596 | 0.797480 | 0.797254 | 1.000000 | 7/7 |
| 1 | optimizer-curved-12 | 1.262857 | 1.160843 | 0.913517 | 0.912896 | 1.000000 | 7/7 |
| 1 | beagle-dna-64 | 1.074031 | 1.076143 | 1.000989 | 1.002140 | 1.000000 | 2/7 |
| 1 | beagle-aa-32 | 1.290992 | 1.292911 | 0.999634 | 0.999045 | 0.998507 | 4/7 |
| 1 | native-dna-all-128 | 1.198186 | 0.911595 | 0.756127 | 0.755566 | 1.000495 | 7/7 |
| 1 | native-dna-single-128 | 3.088414 | 2.803666 | 0.919275 | 0.918205 | 0.999506 | 7/7 |
| 1 | native-aa-control | 1.290084 | 1.273279 | 0.989442 | 0.989083 | 0.998484 | 5/7 |
| 2 | optimizer-quadratic-4 | 1.254956 | 1.065811 | 0.847374 | 0.847035 | 1.000000 | 7/7 |
| 2 | optimizer-quadratic-12 | 1.264043 | 1.168056 | 0.924051 | 0.923818 | 1.000000 | 7/7 |
| 2 | optimizer-analytic-4 | 1.257112 | 0.888015 | 0.705934 | 0.705151 | 1.000000 | 7/7 |
| 2 | optimizer-analytic-12 | 1.276411 | 1.041123 | 0.815240 | 0.815086 | 1.000000 | 7/7 |
| 2 | optimizer-curved-4 | 1.278079 | 1.016982 | 0.798003 | 0.797233 | 1.000000 | 7/7 |
| 2 | optimizer-curved-12 | 1.280464 | 1.160046 | 0.905614 | 0.905085 | 1.000000 | 7/7 |
| 2 | beagle-dna-64 | 1.075473 | 1.073431 | 0.997862 | 0.997388 | 1.000000 | 4/7 |
| 2 | beagle-aa-32 | 1.312798 | 1.313287 | 0.998695 | 1.000344 | 0.998507 | 4/7 |
| 2 | native-dna-all-128 | 1.214901 | 0.933383 | 0.766218 | 0.766928 | 0.999505 | 7/7 |
| 2 | native-dna-single-128 | 3.091287 | 2.866802 | 0.927098 | 0.922679 | 0.998518 | 7/7 |
| 2 | native-aa-control | 1.278176 | 1.273403 | 0.992823 | 0.992528 | 0.997722 | 6/7 |

Optimizer objectives are synthetic, and sequence timing uses clean tips on an Apple M2 Max shared macOS host. Exact scientific/work digests match; no cross-platform or maximum-scale performance extrapolation. Process RSS includes the complete driver workspace.

## Complete CLI

| Method | Pairs | Wall ratio | CPU ratio | RSS ratio | Differences |
|---|---:|---:|---:|---:|---:|
| aioi_DL | 7 | 0.948655 | 0.953125 | 1.005017 | 0 |
| aioi_DTL | 7 | 0.978233 | 0.965517 | 0.996639 | 0 |
| aioi_DTLX | 7 | 0.987473 | 0.985714 | 0.983673 | 0 |

One metadata-selected20-gene100-site standing input, all three native models;48 commands including warmups. Scientific JSON/trace/work/status and tree bytes match (float atol1e-8,rtol1e-11). A small one-input timing change is descriptive, not a broad inference claim.

## Standing five methods

112 inputs/20 families,560 planned, fresh timing dates 2026-10-27, reused 0. Status order success/partial/failed/timeout/missing/other.

| Method | Status (planned) | Family-mean RF | Family-mean wall s | Family-mean peak MiB |
|---|---|---:|---:|---:|
| GeneRax_DL | 112/0/0/0/0/0 (112) | 0.129993 | 0.172820 | 11.262 |
| GeneRax_DTL | 112/0/0/0/0/0 (112) | 0.098071 | 0.179119 | 11.305 |
| aioi_DL | 112/0/0/0/0/0 (112) | 0.133551 | 0.293329 | 6.625 |
| aioi_DTL | 112/0/0/0/0/0 (112) | 0.104577 | 0.299493 | 6.650 |
| aioi_DTLX | 112/0/0/0/0/0 (112) | 0.086614 | 0.920084 | 8.148 |

All methods/inputs are preselected. One worker/repetition,60s whole-command ceilings, native500000 evaluation cap, seed0, SPR radius5. Common ceilings do not imply equal consumed time or likelihood evaluations. Repeated site lengths are not independent families; this is an existing regression cohort. No prior timings are reused. Historical panels and all failed/partial/timeout/missing rows remain in denominators.

The initial interrupted-creation leak (2784bytes/96 allocations) is retained with symbolized stacks. Scoped resource lists and pending instance ownership fix it; the strict sanitizer rerun retains leak detection and all recovery checks.
