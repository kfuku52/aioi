# Parallelize native LG branch verification on eligible long paths

Native x86 shared-root LG FreeRate verification can use the existing pattern-band workers on certified branch edits with more than 32 dirty rows. This path checks the two separate memory banks before queuing a single row. It counts possible accesses to compact observations and to detached cherry inputs and outputs from the current tree. Each count must be at most 63, which leaves room for a previously retained serial slot in the corresponding 64-slot bank. Workers keep their existing pattern boundaries and ordered pruning and verification rules. The gate requires four effective rates, 128–512 patterns, at least 4,096 taxa and the ordinary bounded native observation path. Explicit memory limits, edge profiles and topology candidates use their established dispatch rules.

## Measured work and time

The frozen Kew 4471 protein alignment has 10,000 empirical sequences and 472 patterns. More than 32 rows occur on 12,862 of the 19,998 starting-tree paths and those paths account for 76.26% of internal path-row visits. Conservative upper bounds were 26 compact-observation references and 18 potential cherry references across long paths. This census describes eligibility. The directed branch replay and timed pairs measure actual work.

In the 165,000-evaluation Kew screen, all four arms matched the model, scores, tree, accepted trace and all 8,014 branch verifications. The enabled path delivered 4,389 long dispatches and 179,274 queued rows in each enabled run. The maximum was 71 rows, seven workers, 26 observation pins and 17 cherry pins. The two paired branch-verification times fell 21.87 → 6.80 seconds and 23.02 → 8.70 seconds. Whole elapsed fell 40.43 → 25.71 seconds and 41.99 → 27.70 seconds. Process CPU rose 48.94 → 53.00 seconds and 50.47 → 54.19 seconds.

The clean Release full Kew crossover pinned both builds to the same eight physical CPUs. The first topology round used 1,181,013 evaluations, 50,563 branch verifications, 50,561 branch updates and 259,142 topology candidates in every arm. Fitted scores, model, outputs and work counters matched. The round limit ended the workload at the fixed-work boundary.

| Arm order, job 134397156 | Process wall s | Branch verification s | Process CPU s | GNU peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 554.88 → 417.03 | 199.40 → 64.24 | 882.23 → 911.52 | 3313.86 → 3316.80 |
| Candidate first | 544.08 → 413.68 | 189.69 → 68.03 | 870.50 → 903.21 | 3319.35 → 3314.01 |

Values run from baseline to candidate. Whole wall fell by 23.97–24.84% and the branch-verification phase by 64.14–67.78%. Process CPU rose by 3.32–3.76%. Whole-process peak RSS changed by +2.94 and −5.34 MiB. Estimated activity outside Aioi on the selected cores was 3.20 → 2.90 and 3.07 → 2.44 core equivalents in the two pairs. The measured phase savings reproduced across both orders and in the shorter verified pairs.

## Scientific and path controls

Both latest native Release builds and the diagnostic build passed all 78 CTests. Fourteen on/off controls matched, with all 28 focused UBSan and assertion-enabled outputs agreeing with Release. These cover 31–33 row boundaries, safe 63-pin admission, serial selection at 64 for either bank, packed and expanded layouts, memory limits, one worker, GTR and thread-creation failure. Actual Kew fitted-tree probes for LG+R4, parsed LG+R3+I with four effective categories, and legal LG+R4 with a zero-rate slot each exercised 164 long verifications and 7,306 queued rows. Scoring and rollback matched bitwise.

The short GTR+R4 guard matched at the 296,143-evaluation first-fit boundary with zero new gate activity in the diagnostic GTR control. Simulation A's LG+R4/DTL guard matched at 280,000 evaluations and 20,301 branch verifications; its diagnostic recorded zero eligible delivered paths. These comparisons supply exactness evidence outside the deep Kew workload.

The separately linked x86 Release pair on parent `63efc092` passed 78/78 native CTests in both arms. Six targeted controls linked to the production library reproduced exact output, with one → three workers in three admitted cases and one worker in both arms of the bank-over-cap, dirty-profile and GTR controls. On Kew job 134398705 both paths reproduced the 165,000-evaluation outputs and 8,014 verifications. Whole wall was 41.40 → 24.73 seconds, branch verification 23.53 → 6.97 seconds, CPU 48.72 → 51.20 seconds and peak RSS 2,710.316 → 2,710.320 MiB. Estimated activity outside Aioi on the selected cores went from 2.68 to 1.25 core equivalents.

The integrated macOS Release/reference build passed 111/111 CTests. It recompiled the changed translation unit and relinked the CLI. Its arm64 executable hash equals the preceding build because the long-path selector requires the x86 native row path. All 560 fresh standing fits matched, with 1,120 independent RF checks. Separate GCC x86 binaries exercised the selected path.

## Reproduction

Build the recorded base and candidate with the same compiler and numerical libraries. Use the frozen tree and alignment and the recorded argv and physical CPUs. The receipt records the actual source and executable hashes, boundary-control jobs, host/core activity and verified scientific outputs. [Machine-readable receipt](lg-long-path-branch-workers-20261205.json.gz)
