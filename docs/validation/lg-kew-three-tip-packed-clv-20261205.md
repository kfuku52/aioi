# Packed three-tip partial rows in the Kew LG+R4 branch sweep

The native GNU x86 shared-root LG+R4 branch scorer can retain packed partial rows for eligible three-tip clades at 10,000 taxa, 472 patterns and eight requested workers. An eligible clade contains one leaf and one two-leaf fork and has no more than one distinct site class for every four patterns. The layout pass counts qualifying triples during the existing two-leaf mask scan. It enables the added rows if the estimated partial and class-map savings reach 256 MiB. Packed rows share the existing 64-slot expansion bank. Serial projection reuse copies the completed representatives before publishing the row, while parallel rows are committed after the workers join.

## Native empirical comparison

The Kew Tree of Life release 4.0 locus 4471 contains 10,000 sequences from 10,000 species and 472 protein columns and patterns. Both arms used eight pinned physical cores on one Xeon 6966P-C socket with the same sealed BEAGLE runtime. Both GCC Release builds passed 78 native CTests in job 134426388. A shared trace hook records completed branch proposals in both timed binaries.

| Order in job 134426903 | Whole wall s | GNU CPU s | Branch verification s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original layout first | 46.52 → 45.63 | 125.44 → 125.43 | 17.560 → 17.155 | 2714.816 → 2347.824 | 8.02% → 0.72% |
| Three-tip layout first | 47.86 → 48.99 | 124.72 → 125.15 | 19.656 → 20.951 | 2717.828 → 2347.824 | 14.77% → 11.33% |

Arrows compare the original and extended packing. Whole peak RSS fell 366.992–370.004 MiB, about 13.5–13.6%. Whole elapsed fell 0.89 seconds in one order and rose 1.13 seconds in the other. The latter change was 2.36% against the registered 3% limit. The first job, 134426675, finished one exact baseline and recorded three quiet-preview rejections. Both qualified pairs came from the fresh retry.

All five completed processes reached 411,251 evaluations and reproduced the same 19,986 branch records, including node IDs, proposed lengths and the original score bits. The fitted model, Q, tree, search trace, physical counters and score fields matched. The original cached objective was −581,153.48261171533 and the independent fresh sequence score was −581,153.4826117151.

The linked native job 134426618 passed 15 controls. The Kew layout increased from 3,095 to 4,546 packed rows. One-worker controls, parallel dispatch and serial projection reuse matched ordered row and profile bits. The controls also covered forced worker refusal, a detached-row allocation failure, signed zeros, ambiguous masks, tied rates, WAG demotion and LG restoration. A separate driver matched a bounded set of 512 NNI, 192 SPR and 32 root candidates.

## Uninstrumented product

Native job 134427248 used the actual product source with the branch trace hook omitted. It passed 78 CTests, reached exactly 411,251 evaluations and verified 19,986 branch updates. The final scores, fitted model, Q, work counters, tree, search trace and used-species output matched the qualified instrumented candidate. The exact executable SHA-256 was `06d014ca956408f07356047ffb03f03a9e778a4315eea6f3880050062a4edd50`. This single-arm job establishes product exactness at the registered work cap.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-kew-three-tip-packed-clv-20261205.json.gz)
