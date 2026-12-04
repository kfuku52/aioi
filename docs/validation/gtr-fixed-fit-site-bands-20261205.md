# Independent site bands for fixed-branch GTR fits

Eligible x86 GTR+R4 fixed-tree fits with 768 patterns can score two contiguous 384-pattern bands on separate nonshared BEAGLE handles. The owner folds the site scores in the original weighted order. Two callers score the bands concurrently. The LG matrix batch is disabled for GTR. The existing site-band memory gate, private installer, ordinary full-score lifecycle, two-lane cleanup and independent verifier apply.

## Matched 100-evaluation GTR fit

Both Aioi 0.1.47-dev binaries used the frozen Simulation A alignment of 10,000 gene copies and 768 distinct DNA patterns. Both pairs used sequence-only GTR+R4, fixed branches and root, and identical eight-core physical affinity. Each process reached 100 evaluations and returned an independently verified `max-evaluations` result with exit 6. Every fitted model, Q matrix, score, search decision, tree and trace matched. Fresh verification reported −2,787,115.1688268357 with zero score difference in all arms.

| Arm order, job 134410596 | Process wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 30.15 → 16.11 | 29.95 → 28.76 | 2,090.83 → 2,096.83 | 43.50% → 34.72% |
| Candidate first | 30.03 → 16.07 | 29.84 → 28.72 | 2,090.83 → 2,096.82 | 25.78% → 31.79% |

Values read from baseline to candidate. The first baseline exceeded the registered 40% other-core activity threshold. The reverse pair met the activity requirements despite a higher candidate-side load. It reduced elapsed by 46.49% and process CPU by 3.75%, with peak RSS about 6 MiB higher. Median sampled fit PSS rose by about 6.72 MiB. The profiler reported one numerical scorer in the baseline and two in the candidate. With progress logging, the maximum sampled process task counts were two and three.

Physical BEAGLE matrix uploads rose from 2,059,794 to 4,039,596, partial operations from 1,029,897 to 2,019,798, and checked rows from 2,059,897 to 4,039,798. The model optimizer's counted evaluations and returned scientific state matched throughout.

## Exact controls

Direct native A and B controls reproduced every site score and all weighted totals, including unequal weights, partial ambiguity, zero and tied rates and changing GTR frequencies and Q. The full owner and the private bands held separate, nonoverlapping lifetimes. The source-matched native build passed 78/78 tests. Fourteen focused controls checked the short driver, Linux backends, ordinary LG behavior, explicit memory limits and directed rounding. Resource and thread failures, rollback, one-worker scoring and simultaneous lane errors exercised the existing owner-side cleanup. Three real 12-evaluation optimizer runs, including one whose peer was active during a root-score resource failure, matched the fitted result and verified score.

The integrated macOS Release/reference build passed all 111 CTests and the 560 fresh standing fits. The independent comparison checked 1,120 RF values and found exact scientific equality to the preceding panel.

The receipt records exact source and binary identities, machine placement, arguments, timing, resource data and independent validation. [Machine-readable receipt](gtr-fixed-fit-site-bands-20261205.json.gz)
