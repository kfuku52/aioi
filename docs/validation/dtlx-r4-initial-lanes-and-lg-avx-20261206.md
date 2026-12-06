# Initial four-category model fitting and LG branch profile AVX

These optimizations target the first eta-zero boundary search of ordinary undated ML DTLX with automatic eta, branch optimization, all-root search, unbounded SPR, and eight requested threads. The initial model fit can evaluate four independent FreeRate categories through one full pattern band with the shared native sequence backend on Linux x86-64 with AVX. Selection remains restricted to 10,000 copies from 1,000 species and 768 compressed GTR+R4 patterns or 256 compressed LG+R4 patterns. The LG AVX assembly is restricted to the first private branch scope on the 10,000-copy, 256-pattern LG+R4 route under the tested GNU 13 default Linux x86-64 Release configuration, CPU support, and floating-point environment. It vectorizes across output states while retaining the scalar accumulation order within each state. Explicit CPU and application memory budgets exclude both routes.

## Fixed-work timings

The December 6 Shirokane rematch used GCC 13.2 Release and eight physical cores from one NUMA node per block on Xeon 6966P-C. The sealed synthetic inputs have 10,000 copies from 1,000 species, with 768 DNA sites or 256 amino-acid sites. All 32 applications completed their prescribed checkpoints with exact same-input scores, fitted models, work, and output trees. The four-category fit runs ended at 681,929 and 626,053 charged evaluations. The AVX runs measured the second of two consecutive 19,998-coordinate sweeps before fitting.

| Optimization | Observed phase wall s, baseline → candidate | Phase process CPU | GNU checkpoint peak RSS change | Load-matched comparisons |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 first fit | 312.26–314.61 → 83.87–84.35 | +4.7–6.2% | −0.01 to +1.50 MiB | 0/4 |
| LG+R4 first fit | 376.58–377.26 → 94.41–95.20 | −0.6 to −0.4% | +1.50 to +3.00 MiB | 0/4 |
| LG+R4 second sweep AVX, matched pairs | 19.18–19.51 → 15.79–15.96 | about −10% | −4 to 0 KiB | 3/8 |

The fit reductions were about 73–75% in the observed pairs. Every fit pair exceeded the prospective maximum difference of three percentage points in estimated competing CPU. The three matched AVX pairs saved 3.332–3.548 seconds in the complete second sweep, with both orders represented across blocks. No AVX block had two qualifying reciprocal comparisons on the same core tuple. The integration decision accepts the exact, narrow scopes and records the incomplete timing qualification. Normal-stop time and peak RSS have yet to be measured for either change. The source-composition check is a correctness test.

Rematch jobs were 134520268 and 134520270 for fitting and 134520272, 134520275, 134520786, and 134520790 for AVX. The first AVX wrappers rejected differing node-local absolute prefixes. The audit normalized the paths relative to the input bundle and verified original content hashes, ordered output and work, and all archive inventories. The earlier studies retain their original scientific and timing dispositions.

[Four-category native science](dtlx-branch-on-four-category-first-fit-20261206.md) · [Four-category timing protocol](dtlx-four-category-corrected-first-fit-timing-20261206.md) · [AVX paired live assembly](lg-dtlx-avx-paired-live-assembly-20261206.md) · [AVX second-sweep protocol](lg-dtlx-avx-second-prefit-sweep-20261206.md)

## Integrated checks

The macOS Release/reference build passed 111 CTests. The standing JC panel ran 560 fresh processes with the integrated executable SHA-256 `bc273d204a967ec87f6d07b6f91821a6f23b51cbae6af19ced9dc3edabbc3c98`. All 560 passed the independent inventory audit and matched the previous standing panel's scientific results. [Five-method comparison](../five_method_comparison.md)

Native job 134527442 passed 78 product CTests with the cluster's inherited include flag, which keeps the narrowly guarded AVX profile disabled. Job 134527520 passed the same 78 CTests with the default GNU Release flags and confirmed the AVX compilation definition and disabled floating-point contraction. Its separate checkpoint observer stopped at link because its source was missing from the scratch target. The product source and the timing results were unaffected. The corrected observer adds that source to the scratch target.

Job 134527739 rebuilt the final product sources, passed all 78 native CTests, and ran the corrected observer on the two sealed Simulation D inputs. Both used four fitting workers and returned through the ordinary independent verifier. The LG run called both AVX coefficient helpers in the initial branch scope. Both runs matched the preceding serial checkpoints in fitted parameters, ordered tree and trace, all charged work, and every model install and proposal score. The GTR check covered 2,004 installs and 1,988 scores at 681,929 charged evaluations. The LG check covered 643 installs and 635 scores at 626,053. The native result archive passed its 49-member hash audit (`5ee22229d8b59258052cc0bcf61b2d96d306586565487798e858fd307c600f9b`).
