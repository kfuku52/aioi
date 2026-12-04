# Reuse inside projections in LG edge profiles

The native x86 LG FreeRate edge profiler can compute one inside spectral projection per exact site class on an internal edge. It reuses the corresponding coefficients before multiplication by the site's own outside projection. Each dot product follows the existing state order. The profile retains per-site raw rows and scales for likelihoods and derivatives. The gate requires four effective rate slots, 64–2,048 patterns, the incremental native path, a current representative map and the ordinary memory policy. Scratch retains at most 1.25 MiB of projection data and is overwritten for each eligible profile.

## Clean Release measurements

The baseline is `fb37e5fa`. Each pair used the same eight physical Shirokane cores, GCC 13.2 Release and verified input bytes. The Kew 4471 sequence-only LG+R4 alignment has 10,000 sequences and 472 patterns. Both arms completed the requested first topology round at 1,181,013 evaluations. Simulation A has 10,000 gene copies from 1,000 species and 256 protein patterns. Its LG+R4/DTL arms reached the 705,000-evaluation ceiling. The GTR+R4/DTL control used Simulation A's 768 DNA patterns and reached 1,050,000 evaluations. All eight arms emitted independently verified results with exit 6 at the selected search limit. Scores, model, tree, accepted trace and scientific evaluation counts matched within their pairs.

| Model and job | First arm | Process wall s | Process CPU s | Peak RSS MiB | Edge-outside s |
| --- | --- | ---: | ---: | ---: | ---: |
| Kew LG+R4, 134391952 | Baseline | 501.89 → 491.86 | 831.08 → 825.39 | 4105.03 → 4107.20 | 53.478 → 45.948 |
| Simulation A LG+R4, 134391953 | Candidate | 172.44 → 186.19 | 565.43 → 562.58 | 2937.78 → 2938.66 | 18.997 → 16.422 |
| Simulation A GTR+R4, 134392402 pair 1 | Baseline | 166.62 → 162.77 | 455.54 → 453.01 | 1917.48 → 1916.84 | 7.655 → 7.711 |
| Simulation A GTR+R4, 134392402 pair 2 | Candidate | 157.14 → 146.82 | 452.51 → 453.26 | 1933.79 → 1921.10 | 7.552 → 7.710 |

Values run from baseline to candidate. GNU time measures the whole-process wall, CPU and peak RSS. The edge-outside timer includes outside propagation and the coefficient assembly. It fell 14.08% on Kew and 13.55% on Simulation A. Kew whole wall fell 2.00%, while Simulation A whole wall rose 7.97% alongside a 16.78-second increase in parameter fitting. Earlier switchable builds also saved about 8.3 seconds in both orders of the Kew edge-outside comparison. The GTR control's CPU moved by −2.53 and +0.75 seconds and edge-outside by +0.056 and +0.158 seconds. These paired observations establish the LG phase gain and give workload-specific whole-process results.

## Numeric and path controls

Both Linux GCC Release builds passed 78 native CTests. Linux and Apple arm64 Release probes matched complete edge profiles and five branch-length likelihoods and derivatives. The parsed model cases include LG+R3+I with four effective rate slots, LG+R2, LG+R5, LG+G4 and WAG+R4. The fixtures exercise compact and ambiguous tips, pattern blocks, a nonincremental profile and counts below, within and above the eligible range. The registered Kew and Simulation A checks match profile digests over 180 sampled internal edges per tree. They also exercise model changes, branch and NNI rollback, and workspace recreation.

The integrated macOS Release/reference build passed 111/111 CTests and completed all 560 standing five-method fits with fresh runs. All 560 scientific records matched the preceding verified panel. The independent audit checked 1,120 RF values and verified the output inventories, process peak RSS and command for each run. The standing suite uses JC across 112 inputs and checks smaller-tree compatibility. The native x86 experiments supply the large LG and GTR evidence.

## Reproduction

Build the documented base and candidate with the same GCC Release configuration and BEAGLE build. Use the frozen alignments, trees and mapping with the argument arrays and physical-core placement in the receipt. The receipt preserves the compared profile hashes, software and input identities, phase timings, and standing verification. [Machine-readable receipt](lg-edge-projections-20261205.json.gz)
