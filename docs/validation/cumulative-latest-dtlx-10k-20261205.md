# Current 10,000-copy GTR+R4/DTLX cumulative comparison

The December 5 Shirokane comparison used Simulation A with 10,000 gene copies, 1,000 species and 768 DNA columns and patterns. Both executables report Aioi 0.1.47-dev. Their source commits are the optimization start `aff12cd5` and code checkpoint `9db9dc53`. Job 134431165 built them with GCC 13.2, matching flags and verified BEAGLE numerical code. Each build passed 78 native CTests. The timed processes used eight matching pinned physical cores on one Intel Xeon 6966P-C node. The executable, runtime and input hashes are included in the receipt.

## Forty evaluations on node-0205f

Job 134432294 used supplied GTR+R4 and DTL parameters and fixed DTLX eta 0.5. It fixed root and branch lengths and evaluated NNI topology proposals. The evaluation ceiling was 40 with one independent final verification. The verified outcomes were exit 6 at the evaluation limit. Both software revisions returned exactly the same model, Q, reconciliation state, search trace, branch lengths and tree, with independent joint log likelihood −2,787,704.578075189. 3 of four planned arms produced verified output. Missing arm indices were 4.

| Order | Elapsed s | Process CPU s | GNU peak RSS MiB | Other selected-core activity | Admitted |
| --- | ---: | ---: | ---: | ---: | --- |
| Start first | 114.69 → 71.15 | 113.78 → 82.57 | 2291.82 → 2165.83 | 7.08% → 9.17% | Yes |

The arrows report optimization-start to code-checkpoint values. Timing admission used two preliminary windows of no more than 1.5 busy core equivalents, a measured other selected-core activity limit of 40% per process and a within-pair difference of at most 10 percentage points. 1 of 2 planned orders qualified. The first qualified order ran in 114.69 → 71.15 seconds.

## Separate 128-evaluation attempts

Job 134431165 completed the checkpoint at 221.91 elapsed seconds and 2,168.83 MiB GNU peak RSS at 46.44% estimated other selected-core activity. The baseline was omitted at quiet preview. Job 134431648 completed the baseline at 339.56 elapsed seconds and 2,294.83 MiB GNU peak RSS at 27.43% other activity. The checkpoint was omitted after six quiet previews. The two independently verified objectives agree at −2,787,683.5912901093. These single arms ran on different allocations, so the receipt preserves them individually.

The fixed-count panels report the cost of equal search work under their specified model. Reaching the evaluation ceiling is a partial outcome and does not establish ML convergence or a comparison with GeneRax. [Machine-readable evidence](cumulative-latest-dtlx-10k-20261205.json.gz)
