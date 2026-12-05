# Keep four site blocks resident for large GTR+R4 NNI rechecks

On eligible x86 GTR+R4/DTLX searches, the ordinary sequence recheck of a competitive NNI can use four private 192-pattern owners. They are created for a cold ordinary workspace only after the first finite proposal reaches the ordinary recheck. The dispatch requires a complete precomputed NNI scan, 10,000 taxa, 768 patterns, eight requested workers, fixed branches, auto eta, undated rates, all-edge root search and the synchronous CPU-4State-Double backend. Requests with explicit memory or CPU ceilings retain the ordinary dispatch. Each block receives the same candidate view and retains its dependency state throughout the scan. The weighted total keeps the original global pattern order. The final independent verifier uses the ordinary separate reconstruction.

## Matched replay of actual contenders

Native job 134462926 rebuilt the two actual incumbent trees and replayed the registered 38 boundary and 35 main contenders in each timing order. Every sequence likelihood matched the original ordered score bits. The whole-width workspace and the four-resident workspace both used the same physical core and canonical BEAGLE library. Competing activity was 1.42–1.78%.

| Stage and order | Whole-width scope, s | Four-resident scope, s | Whole-width GNU peak RSS, MiB | Four-resident GNU peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| Main, whole-width first | 1.9149 | 1.6913 | 2,087.78 | 1,519.28 |
| Main, four-resident first | 1.9235 | 1.7186 | 2,087.78 | 1,519.28 |
| Boundary, whole-width first | 1.8892 | 1.7083 | 2,087.78 | 1,519.28 |
| Boundary, four-resident first | 1.8684 | 1.7037 | 2,087.78 | 1,519.28 |

The scope includes workspace construction, candidate traversal, rechecks and teardown. The calls after construction took about 0.08–0.12 seconds longer per stage in the four-resident version. A previous input-manifest check ended before measuring either arm. The registered one-resident variant was held after an exact shadow of all 73 rechecks consumed 38.15 seconds more scoring time. [Cold replay and single-resident control](cumulative-dtlx-auto-cli-20261205.md)

## Whole-search resource evidence

The registered Simulation A GTR+R4 input has 768 DNA columns and 768 distinct patterns for 10,000 gene copies from 1,000 species. The eight-thread CLI command used auto eta, a 120,000-evaluation and 900-second search allowance, one NNI round and fixed branches. Both attempted orders used GCC 13.2 Release and the same BEAGLE runtime. The measured candidate used the four-owner path for all 73 rechecks and exited at the configured round limit after 83,388 evaluations, 39,994 root placements and 39,992 NNI candidates. The model, Q, tree, trace, scores and fresh DenseLU8 check matched the uninstrumented reference. The diagnostic structured solver count was 107,749 versus the reference's 106,949.

| Native job | Observed arm | GNU wall, s | GNU peak RSS, KiB | Competing activity | Partner |
| --- | --- | ---: | ---: | ---: | --- |
| 134463267, HC017 | Whole-width | 373.89 | 4,184,816 | 28.44% | Candidate omitted after 15 previews |
| 134464017, HC004 | Four-resident | 307.84 | 2,796,460 | 21.31% | Whole-width omitted after 35 previews |

These are observations from different allocations. The candidate's high-water mark stayed flat at the first recheck of both stages and through final verification. Both whole pairing attempts ended with one completed arm. A separate pending registration was withdrawn before execution when its allocation remained unavailable. The measured 568.50 MiB memory reduction comes from the matched phase replays.

The native build passed 78 CTests. A separate integrated-library replay matched all 73 raw contender scores. Injected resource refusals during the second owner's setup and the second block's score released the private owners before the exact ordinary fallback. A numerical failure propagated while the original owner could still reproduce its score after cleanup.

## Clean composed Linux build

Job 134465247 reproduced the exact tracked source from `e60ec459` in an observer-free GCC 13.2 native build. The registered CLI completed 83,388 evaluations, 39,994 root candidates and 39,992 NNI candidates in 304.55 seconds GNU wall and peaked at 2,795,032 KiB. Eight physical cores were pinned and eight threads requested. The output reported four effective threads. The tree, search trace, fitted model and Q, scores, charge counts and final DenseLU8 verification matched the reference. The current-generation structured solve count was 107,037 versus 106,949 in the reference. Native CTests passed 78/78. The two preceding launches ended before CLI execution. These memory and elapsed measurements describe the clean candidate. [Machine-readable evidence](nni-resident-recheck-site-bands-20261205.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](nni-resident-recheck-site-bands-20261205.json.gz)
