# Parallelize native DNA branch verification on eligible long paths

The native x86 four-state FreeRate verifier can dispatch pattern-band workers on certified branch edits beyond the existing 32-row workspace. It keeps the first 32 widened representative rows and lazily allocates disjoint overflow slices within a 1 MiB slab. Before it borrows worker spans, it counts eligible internal rows and conservatively bounds compact observations to 63 accesses. This leaves room for the serial reader in the existing 64-slot observation bank. Site bands, postorder, per-site arithmetic and the ordered root accumulation keep their existing rules. Cases outside the bounds or whose worker setup fails use the existing scalar route. Edge profiles, topology candidates, explicit memory limits and the old short-path gate retain their established dispatch rules.

## Data and fixed work

The alignment is the empirical Kew 4471 D2HGDH locus with 10,000 taxa, 1,416 DNA columns and 1,414 distinct patterns. Both Aioi 0.1.47-dev binaries in each pair were built with GCC 13.2 and matching Release flags. The full crossover used the same eight physical Shirokane CPUs and one job-local filesystem. It fixed the initial tree and root, used sequence-only GTR+R4 with radius-four adaptive SPR staging, and stopped after one topology round. The 2,000,000-evaluation and 900-second wall limits were also set. Application exit 6 marked a valid `max-rounds` partial.

All four arms completed 1,318,709 evaluations, 56,938 branch verifications, 56,935 branch updates, 259,094 topology proposals and three accepted SPR moves. The independent final likelihood was −1,523,428.9719694522 in each arm. Fitted models, detailed counters, trace and final tree matched. The fixed work covers the first topology round and its final independent verification.

| Arm order, job 134404023 | Process wall s | Verification s | Process CPU s | GNU peak RSS MiB | Other busy core equivalents |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline first | 384.78 → 255.94 | 181.89 → 76.74 | 564.15 → 596.02 | 2,668.38 → 2,665.80 | 2.029 → 1.601 |
| Candidate first | 375.53 → 269.37 | 179.08 → 77.63 | 555.89 → 587.34 | 2,668.93 → 2,665.29 | 1.835 → 1.872 |

Values read from baseline to candidate. Whole elapsed fell by 28.27–33.48% and branch verification by 56.65–57.81%. Process CPU rose by 5.65–5.66%. The reverse pair reproduced the elapsed gain with slightly higher other-core activity in the candidate window. Peak RSS changed by −2.58 and −3.64 MiB. Both builds reached the same stopping condition with all expected output files and independently verified scores. The 0.1.46-dev historical run reproduced the full trajectory after accounting for version metadata in the trace. The timing numbers come from newly run 0.1.47-dev arms.

## Dispatch and numerical controls

In the initial 165,000-evaluation diagnostic pair, all 8,522 branch coordinates matched bitwise with the registered trajectory. The candidate delivered 4,664 long-path dispatches and 190,768 queued internal rows. The maximum dirty order was 72, the maximum queue was 71 rows, and the maximum number of simultaneous observation pins was 26. Verification took 22.29 → 9.96 seconds and whole elapsed 35.72 → 23.40 seconds, with process CPU 42.87 → 47.00 seconds and other-core activity 2.060 → 1.402. This pair used diagnostic binaries. The full crossover used clean Release executables.

The x86 Release pair passed 78/78 tests in each arm. Thirteen paired controls matched the likelihood, profile and derivative bits around path lengths 31–33, 63/64 observation pins and the 1 MiB scratch boundary. The controls also covered parsed GTR+R3+I, zero and tiny branches, legal zero effective rates, repeated site classes, rollback, topology and model changes, workspace release, site blocking and the explicit memory path. Eight focused GCC UBSan and assertion-enabled checks reproduced Release results. Forced thread creation and overflow allocation refusals selected serial work and reproduced the digest.

Sim A GTR+R4/DTL reproduced all results and phase call counts at the 296,143-evaluation first-fit boundary. The Kew LG+R4 guard reproduced 165,000 evaluations with 8,014 verifications. The observed whole timings of these guards were 99.18 → 102.67 and 24.27 → 26.26 seconds, with higher other selected-core activity in both candidate windows.

## Integrated build

The full native comparison uses frozen parent `7a9d21f3`. Reapplying the same patch on `bf371de5` produced an identical candidate sequence-likelihood translation unit. Clean x86 builds of that combination passed 78/78 native tests per arm. All 13 focused cases matched the parent and older controls, including actual parallel dispatch and serial selection at the pin and scratch boundaries. A native initial launch lacked its thread-refusal shim. The corrected launch completed all cases.

The rebuilt x86 pair on Kew job 134405756 matched scores, scientific files and all counters at 165,000 evaluations and 8,522 branch verifications. Elapsed was 32.81 → 18.98 seconds, verification 20.61 → 7.00 seconds, process CPU 39.55 → 41.90 seconds and peak RSS 2,479.37 MiB in both arms. Other-core activity was 0.884 → 0.227 core equivalents. The independent scoring pass accepted both results.

The integrated macOS Release/reference executable passed 111/111 CTests and all 560 fresh standing fits. All standing scientific records matched the preceding panel. The separate audit verified 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. The x86 checks above exercised the dispatched path.

## Reproduction

Build both recorded sources with the same compiler, numerical libraries and flags. Use the frozen alignment and trees, the Kew sequence-only GTR+R4 arguments and the same physical cores for all arms. The receipt records the source and executable hashes, command, work and stopping conditions, affinity, process and phase timing, independent verification and standing-panel results. [Machine-readable receipt](dna-long-path-branch-workers-20261205.json.gz)
