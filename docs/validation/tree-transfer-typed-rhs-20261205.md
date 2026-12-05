# Keep structured solver RHS snapshots in binary64

The structured tree solver reuses its extended-precision incoming buffer for upward elimination totals. After the upward finite check it snapshots the original binary64 RHS, then resets the incoming root and runs the original downward equations. Failure restoration copies the original double bytes. The scalar verifier widens the saved double where it computes the existing residual. The AArch64 interval check consumes those doubles directly. The transposed solver now stores its total adjoint in the left-source scratch buffer, whose contents are dead for that solve. Every forward and transposed pass writes the entries it later reads.

## Measurements

The native x86 microbenchmark uses 110 captured RHS records from two actual fixed-eta DTLX coefficient sets on the 1,000-species tree. The complete solve median fell from 44.581 to 42.333 µs in a paired repeated replay and all returned bits matched. For the 1,999-node factor, measured retained bytes after forward solving fell from 424,176 to 408,184. A factor used for transpose alone retained 360,208 bytes in both versions.

| GTR+R4/DTLX, job 134401457 | Process wall s | Process CPU s | GNU peak RSS MiB | Estimated other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 88.36 → 84.28 | 95.19 → 91.31 | 2165.832 → 2164.758 | 63.78% → 53.47% |
| Candidate first | 88.22 → 84.19 | 95.20 → 91.22 | 2165.832 → 2165.832 | 58.43% → 65.23% |

Values run from baseline to candidate. Every arm used the same frozen 10,000-copy simulation, 1,000 species, fixed eta=.5, 40 evaluations and eight pinned physical cores. The fitted state, all score fields, tree, trace, independent verifier, 842,746 structured solves and cache counts matched exactly. Wall fell by 4.03–4.08 seconds and CPU by 3.88–3.98 seconds across both arm orders. Whole-process peak RSS was stable within 1.08 MiB.

The ordinary GTR+R4/DTL control (134401855) reached 1,050,000 evaluations under the registered 900-second wall ceiling. Science, tree, model, trace, verifier, search counts and cache fields matched. Both capped-prefix counters were zero. Direct structured solve time fell from 46.68 to 42.29 µs per call, as call counts changed from 678,806 to 677,228. Recipient and solve counters each changed by 0.23%. Process CPU was 444.78 → 442.55 seconds and wall was 137.49 → 131.20 seconds, with residual selected-core occupancy at 25.44% → 22.27%. GNU peak RSS was 1,869.86 → 1,889.52 MiB, and matched initial branch RSS was 1,419.05 → 1,419.03 MiB.

## Exactness and memory controls

Native GCC Release and asserted UBSan reproduced the captured doubles, transposed answers, rejection errors, input bytes after rejection and results after retry. Controls interleave forward and transposed calls on one factor, and cover singleton, asymmetric child coefficients and reversed IDs, signed and subnormal input, overflow, nonfinite input and adjacent tolerance cases. Linux AArch64 with binary128 long double reproduced returned and restored bits and the active enclosure, scalar fallback and directed-rounding controls.

The 8 GiB explicit-memory guard (134400977) matched the 6,886,841,632-byte plan, all 768 sites and the same inside-cache cap. Both arms made 62,418 structured solves and returned identical results at the two-evaluation stop. The two-evaluation LG+R4 fixed-eta guard (134401459) matched 62,427 solves, cache fields and verifier. The rate-accounting probe (134401514) reported the same 96 evaluations, 61 backend builds, 15 rate-score hits, 59 byte-trim evictions and 43,263 solves in both arms.

The integrated macOS Release/reference build passed 111/111 CTests and all 560 fresh standing fits matched the preceding scientific reports. The independent standing audit checked 1,120 RF values, process peak RSS and the command and output inventory for each fit.

## Reproduction

Build the immutable source snapshots with the recorded numeric libraries and Release compiler settings. Use the frozen inputs, CLI options, selected physical CPUs and row inventory from the receipt. The receipt also records the typed solver boundary checks, byte-accounting probe and fresh standing comparison. [Machine-readable receipt](tree-transfer-typed-rhs-20261205.json.gz)

## Contiguous input and output norm scans

Job 134470866 moved two binary64 norm reductions out of the tree traversal in a scratch GNU x86 prototype. The original binary80 elimination, materialization order and residual calculation stayed in place. All 110 captured results and independent residuals matched bit for bit. Special-value controls also matched the floating-point status, errors and RHS bytes after rejection. Native disassembly confirmed AVX-512 unsigned integer reductions. Across six quiet pairs on the same physical core, median savings were 0.284 µs baseline-first and 0.148 µs candidate-first per complete solve, including the two new scans. Both fell short of the 1.30 µs requirement. The CLI follow-up was omitted and the solver remains unchanged. [Machine-readable receipt](tree-transfer-typed-rhs-20261205.json.gz)

## Two lanes in the upward elimination pass

Job 134474396 measured about 20 µs of serial upward work and about 3 µs of bounded empty dispatch and join per right-hand side. The scratch candidate split four independent species subtrees over two physical cores. It kept the ordered binary80 equations and serial skeleton, downward pass and residual checks. Job 134474708 exhausted quiet admission before science or timing. The HC016 recovery, job 134474786, matched all 110 signed solutions and independent residuals, including rollback, retry and floating-point status controls.

Three of six timing pairs qualified on activity. The complete solver took 0.237 µs longer in the only qualifying baseline-first pair and 1.156 and 6.658 µs longer in the two qualifying candidate-first pairs. The prototype missed the 3 µs saving screen, and the optimizer follow-up was omitted. [Machine-readable receipt](tree-transfer-typed-rhs-20261205.json.gz)
