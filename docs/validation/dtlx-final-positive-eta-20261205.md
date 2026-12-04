# Parallel final DTLX verification at positive eta

Large constant-undated DTLX infer runs at positive eta can use two workers on the existing dense RHS tiles. They retain the original eight-node X1 batches, preserving the order of the first and second B operands, tile boundaries and scalar tails. The coordinator retains join construction and normalization. The existing paired backward solve uses one worker, and the eta-zero verifier still uses its existing dispatch. The infer, explicit-memory, sequence-count and species-node guards apply.

## Matched 10,000-copy simulation A

The species tree has 1,000 leaves. GTR+R4 ran with fixed eta .5, fixed substitution and FreeRate parameters, D=.4, T=.001 and L=.2, and the same rooted start. Every arm completed 40 evaluations and 40 NNI proposals and returned an independently verified max-evaluations partial (exit 6). Each pair reproduced the model, tree, trace, score and solver records. All ten arms used 6,862 ordered dense tiles and 50,989 batched RHS. The printed reconciliation verification difference matched exactly within each pair, at 2.3283064365386963e−10 on GCC and 2.2919266484677792e−10 on AppleClang.

Linux arms used GCC 13.2 Release and the same eight pinned physical cores within each job. The AppleClang Release arms used the same M2 Max with eight requested threads, under macOS scheduling. Apple and Xeon reverse their arm order for the second pair. Final verification wall includes fresh setup. Whole wall, CPU and peak RSS come from the platform time utility.

| Platform | First arm | Verifier workers | Verification s | Whole wall s | Process CPU s | Peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Xeon 6966P-C | before | 1 → 2 | 25.767 → 18.038 | 113.32 → 105.94 | 112.35 → 112.62 | 2164.77 → 2164.75 |
| Xeon 6966P-C | candidate | 1 → 2 | 25.256 → 17.881 | 112.85 → 104.82 | 112.02 → 111.76 | 2165.84 → 2165.84 |
| EPYC 9654 | before | 1 → 1 | 47.709 → 42.821 | 184.19 → 176.83 | 183.02 → 175.70 | 2167.29 → 2166.58 |
| Apple M2 Max | before | 1 → 2 | 26.061 → 17.697 | 66.37 → 58.57 | 66.35 → 68.02 | 3019.94 → 2934.27 |
| Apple M2 Max | candidate | 1 → 2 | 25.855 → 17.401 | 74.35 → 57.97 | 74.34 → 67.35 | 2936.38 → 2934.30 |

The table shows baseline → candidate. The Xeon pairs reduced verification by 7.37–7.73 seconds and whole wall by 7.38–8.03 seconds. CPU differed by −0.26 and +0.27 seconds, and RSS differed by at most 0.02 MiB. The Apple pairs reduced verification by 8.36 and 8.45 seconds. Their whole-wall reductions were 7.80 and 16.38 seconds. In the reverse Apple pair, search wall also moved from 48.43 to 40.51 seconds even though search dispatch and work were identical.

The EPYC control retained one worker and 4,601 backward invocations in each arm. Xeon and Apple each recorded 6,865 backward invocations in both arms. The single EPYC pair verifies the existing paired-backward dispatch. The capped fits measure verification at fixed work and eta.

## Independent and regression checks

Nine 1,033-copy Apple CLI fixture pairs matched scientific output exactly. They covered eta zero at transfer zero and .001, positive eta .5 and 1 at transfer zero and .001, an explicit 8 GiB plan, one-worker infer, and evaluate. Eta zero retained four verifier workers in both arms. All four eligible positive controls went from one worker to two, while explicit-memory and single-worker controls retained one. The combined macOS Release/reference build passed 111/111 CTests. Focused dense LU and DTLX cache-failure ASan/UBSan tests and four sanitizer CLI controls passed. Both GCC builds passed the DTLX cache-failure test.

The combined Release binary completed 560 fresh JC fits on December 5 JST. Each of the five methods ran all 112 inputs across 20 families at the shared one-worker, 60-second wall ceiling. Consumed time and evaluation counts varied by method. The scientific records matched the preceding verified panel. The independent audit checked all 560 inventories, commands and process peak RSS records, 336 native schema and trace contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1715 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1792 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2501 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2305 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5794 | 0 |

## Reproduction

Build the two Release binaries from a417ac56 and its positive-eta verifier patch with the same BEAGLE source. Extract the verified simulation A archive large.input.tar.gz with SHA-256 57136b9af76fd89b37134c95c8f7133c7c9678840a9bed4b3eb01c9b68db8dd2. The machine receipt lists job IDs 134388912 and 134388913, the executable digests, archive hashes and full command arrays for all arms. The earlier scratch build that emitted identical binaries was discarded before the exact-base measurement. [Machine-readable receipt](dtlx-final-positive-eta-20261205.json.gz)
