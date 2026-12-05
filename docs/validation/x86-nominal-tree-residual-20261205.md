# Conservative native x86 residual certification for structured DTL solves

The optimized GNU x86-64 Release solver computes a nominal binary64 residual and one conservative outward-rounded allowance for the right-hand side. It uses separate coefficient bounds for the local equation and the incoming recipient sum. When the allowance proves that the original x87 residual falls within tolerance, the solver accepts the existing solution. Uncertain, nonfinite and unsupported floating-point cases use the original complete x87 calculation. The structured solve, solution values, tolerance and independent dense verification retain their original arithmetic. The new path reuses dead scratch and adds 32 bytes of immutable coefficient bounds per factor.

## Native positive-eta DTLX

Job 134418862 compared base `122bf74c` with the nominal residual patch. Both GCC 13.2 Release builds passed 78 native CTests and loaded the same BEAGLE libraries. The baseline-first pair used eight pinned physical cores on one Intel Xeon 6966P-C socket. Simulation A contains 10,000 copies from 1,000 species and 768 DNA columns and patterns. The benchmark used GTR+R4, supplied sequence and DTL parameters, fixed eta of 0.5, a fixed root and branch optimization off. Both reached the registered 512-evaluation limit and accepted the same NNI. [Earlier cumulative 512-evaluation comparison](cumulative-sim-a-dtlx-512-20261205.md)

| Metric | Original residual | Nominal certificate |
| --- | ---: | ---: |
| Whole process wall (s) | 934.96 | 822.36 |
| Process CPU (s) | 941.35 | 828.37 |
| GNU peak RSS (MiB) | 2167.33 | 2168.82 |
| Summed linear-solve time (s) | 495.658 | 400.119 |
| Inclusive inside recurrence (s) | 913.863 | 801.247 |
| Other selected-core activity | 8.38% | 11.54% |

Wall improved by 112.60 seconds (12.04%) and CPU by 112.98 seconds. GNU peak RSS rose 1.49 MiB. Both processes matched all scientific reports, model, Q, reconciliation state, tree, trace and independently verified joint objective of −2,787,683.5912901093. The 11,861,143 structured solves and 11,863,798 linear-solve phase calls matched exactly. The independent verifier's incumbent-to-fresh objective difference was +4.66 × 10⁻¹⁰ in both processes.

## Exactness and resources

Two activity-qualified direct orders on 110 captured 1,999-node right-hand sides saved 6.639 and 6.495 μs per solve, with identical returned bytes and peak RSS. Tests covered adjacent threshold decisions, signed and subnormal values, zero signs, rejected-input rollback, factor reuse, and x87 and MXCSR configuration. A 2,049-node asymmetric tree with signed inputs and markedly different coefficient scales matched its x87 reference. A finite-return case exercised the outward allowance overflow fallback above the admission threshold. Building a factor under nondefault MXCSR and solving under the ordinary environment also matched. The earlier two-sided interval prototype was held after two activity-qualified slowdowns of 7.85–8.01 μs per solve.

The two independently completed LG+R4 40-evaluation correctness processes matched the model, Q, tree, trace and freshly verified objective. Each registered LG timing lost its other arm at the launch preview, leaving two single-arm receipts.

## Composed product and standing comparison

On the SPR-frontier source, job 134420242 repeated the archived positive-eta GTR+R4 DTLX 40-evaluation command on the same Sim A input. The candidate-first order used identical sealed BEAGLE libraries and eight pinned physical cores for both arms. Wall improved from 81.01 to 72.98 seconds and process CPU from 89.94 to 84.40 seconds. GNU peak RSS was 2165.816 MiB in both arms. Measured competing occupancy was 10.43% in the baseline and 5.10% in the candidate. Both native builds passed 78 CTests. Models, Q, search work, tree, trace and independently verified joint objective of −2,787,704.578075189 matched exactly.

Job 134420667 further checked the final source with the odd-width GTR change applied. All 78 native CTests passed. The candidate-only run reproduced the measured composed candidate's exact input hashes, invocation, work, scientific output and independent score. This guard supplies correctness evidence. The first setup-only attempt, job 134420649, stopped before tests or inference when the loader resolved the embedded original build-directory RPATH. The completed attempt copied the sealed shared libraries to that path and verified their loaded digests.

The integrated macOS Release/reference build passed all 111 CTests. The integrated binary then completed 560 fresh standing five-method fits with 112 of 112 successful inputs per method, and all audited scientific fields matched the preceding panel. The native numeric path has an independent GNU x86-64 release admission guard. [Standing panel](../five_method_comparison.md) · [Compressed verification record](x86-nominal-tree-residual-20261205.json.gz)
