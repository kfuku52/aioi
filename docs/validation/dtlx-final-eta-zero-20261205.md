# Parallel final DTLX verification at eta zero

Constant-undated DTLX infer runs with at least 1,000 aligned gene copies and 256 species-tree nodes can use up to four existing dense verification workers when final eta is exactly zero. An explicit memory limit keeps one verifier worker, and DTLX parameter diagnostics retain one worker.

At eta zero, each internal node contributes one B operand. Larger chunks preserve the original ordered eight-RHS tiles and scalar tails. The same independent pivoted dense factorization and per-column residual checks apply. The original singleton leaf remains outside the shared leaf batch and uses its scalar solve.

## Matched simulation A

The registered input has 10,000 gene copies and 1,000 species. The GCC 13.2 Release crossovers used the same eight pinned physical cores within each host. Both GTR+R4 and LG+R4 fits used auto eta, the same D=.4, T=.001 and L=.2 start, a fixed root, a one-round ceiling, and disabled support and branch optimization. Verification wall includes fresh setup. Whole wall, CPU and peak RSS are GNU time measurements.

All 16 fitted processes reached the 240-evaluation limit and returned verified exit-6 partials. Each spent 180 evaluations at the eta-zero boundary and used the remaining 60 before any topology proposal or independent positive start. All fitted eta zero. Trees, serialized traces, model, scores and solver records matched within every pair. Each used 1,380 ordered dense tiles and 10,990 batched RHS. The printed independent reconciliation difference was exactly 2.219167072325945e−10 in all 16 fits.

| Model | Host | First arm | Final verification s | Whole wall s | Process CPU s | Peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4 | node-b9efa | candidate | 7.257 → 4.148 | 95.64 → 93.66 | 95.01 → 96.07 | 2161.34 → 2171.84 |
| GTR+R4 | node-b9efa | before | 7.381 → 4.428 | 95.35 → 93.39 | 94.71 → 95.75 | 2161.34 → 2170.34 |
| GTR+R4 | node-351b4 | candidate | 9.013 → 5.334 | 99.90 → 95.30 | 98.81 → 98.81 | 2163.08 → 2175.40 |
| GTR+R4 | node-351b4 | before | 9.352 → 5.264 | 100.56 → 96.62 | 99.99 → 100.06 | 2162.96 → 2176.18 |
| LG+R4 | node-b9efa | before | 8.947 → 5.692 | 278.64 → 275.41 | 275.74 → 275.72 | 3538.45 → 3547.44 |
| LG+R4 | node-b9efa | candidate | 8.903 → 5.860 | 278.69 → 275.68 | 276.53 → 276.35 | 3538.45 → 3545.95 |
| LG+R4 | node-351b4 | before | 10.682 → 7.172 | 292.56 → 287.64 | 291.13 → 290.13 | 3540.12 → 3552.63 |
| LG+R4 | node-351b4 | candidate | 10.382 → 7.017 | 289.81 → 288.17 | 288.51 → 290.60 | 3540.72 → 3552.79 |

The table shows baseline → candidate. Host node-b9efa is a Xeon 6966P-C (job 134387292), and node-351b4 is an EPYC 9654 (job 134387302). Process CPU differences ranged from -1.00 to +2.09 seconds. Peak RSS increased 7.50–13.22 MiB. The searches stopped at the evaluation ceiling before convergence.

## Independent and regression checks

Two 10,000-copy Xeon controls had exact outputs and retained one worker in both arms. Fixed eta zero under an explicit 8 GiB plan used one evaluation. Fixed eta .5 without a memory limit used 40. Seven 1,033-copy macOS CLI controls also matched exactly and covered one-worker infer and evaluate, transfer zero and .001, eta .5 and 1, and the 8 GiB gate.

Eight direct fixture cases used 17 or 129 species and 33, 1,000 or 1,033 gene copies with transfer zero or .001. Serial batched and four-worker scores and solve counts agreed bitwise. The largest absolute likelihood difference from the scalar explicit-recipient oracle was 5.6843418860808015e−14. At 257 and 1,999 states, ordered dense solves with 31–34 RHS matched the solution bits, captured original-matrix products, and width-33 scalar tail. Deliberately mismatched leaf RHS failed their residual checks.

The candidate passed 111/111 reference-enabled macOS Release CTests and 82/82 native ASan/UBSan CTests. Three sanitizer CLI reruns exercised four workers for eta zero at transfer zero and .001, and one worker under the explicit memory plan. Both GCC arms passed the focused DTLX cache-failure check. ThreadSanitizer was not run.

The Release binary completed all 560 fresh JC fits on December 5 JST across 112 inputs from 20 families. All five methods used one worker and the same 60-second wall ceiling. Consumed wall time and evaluation counts varied by method. All scientific records matched the preceding verified panel. The independent audit checked 560 inventories, process peak RSS records and commands, 336 native schema and trace contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1736 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1794 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2498 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2337 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5898 | 0 |

## Reproduction

Build GCC Release from baseline cdbfbf97 and the eta-zero dispatch patch using the same BEAGLE source. The intervening 797aafcd commit changes documentation and evidence only. Extract the registered large.input.tar.gz with SHA-256 57136b9af76fd89b37134c95c8f7133c7c9678840a9bed4b3eb01c9b68db8dd2. Use the command arrays and recorded input hashes with local paths and eight pinned physical cores. Alternate the arm order within a host and retain GNU time, phase timing and native output files. [Machine-readable receipt](dtlx-final-eta-zero-20261205.json.gz)

The measured macOS executable SHA-256 is fa5ccdce6fcb9366585f5385c39f9b6e4c8d6d1d4097f0e754d67f2f7a0d55e9.
