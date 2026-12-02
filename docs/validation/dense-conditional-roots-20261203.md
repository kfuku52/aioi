# Independent dense conditional-root reports

Aioi used the fresh dense reconciliation backend to calculate each direction of every gene-tree edge once. The change applies to root support after a fit or during fixed evaluation of constant undated DL and DTL with eta zero. Each root combines its two incident directions with the same ordered dense branching-process operator, observation model, copy-label correction and ascertainment adjustment. The same native iterator supplies the edge and child order.

The tables use the matrixanchor source archive `00af01daa910fcff213c5d273d090037e2c14bac28923795c0f276bc178772b8`. The candidate archive is `86b36b5517af235c704c4d96a260cee4a83ff900aee9a79fe735a62c7c6f7366`. The full-output endpoint and first Mac comparisons used the numerical implementation before a profile join counter and its regression test were added.

## Native fixed evaluation

The empirical gene family has 502 tips mapped to 24 species and 1,503 aligned DNA columns. The simulated asymmetric family C has 10,000 tips mapped to 1,000 species and 768 aligned DNA columns. Both used GTR+R4, supplied branch lengths and fixed parameters. Each CLI ran on one thread and emitted the full default conditional-root report to stdout. The Mac was shared with concurrent work.

| Dataset and model | Root rows | Paired historical dense / candidate wall (s) | Dense / candidate CPU (s) | Dense / candidate peak RSS (MiB) | Maximum score / weight difference |
|---|---:|---:|---:|---:|---:|
| real502-DTL | 1,001 | 8.735 / 0.854 | 1.953 / 0.195 | 439.562 / 357.688 | 0 / 0 |
| real502-DL | 1,001 | 7.237 / 0.622 | 1.883 / 0.189 | 258.125 / 315.172 | 0 / 0 |
| simulated10000-C-DTL | 19,997 | unrun / 431.732 | unrun / 88.755 | unrun / 7,751.031 | 0 / 0 |

The historical full 10,000-tip run was interrupted during repeated dense root support and did not produce a complete report. Both CLI arms enabled internal phase timing for this table. The 502 comparisons each have one observation per arm and check all 1,001 historical dense root rows. Each corresponding complete scientific record and exact printed root list matched. Root-support dense solves and full-pass dense solves combined fell from 1,005,006 to 3,528 in both models. Method-cost comparisons without internal instrumentation use the paired validation below.

The 10,000-tip run returned exit 0 and completed 2,203,345,416 bytes of JSON. All 19,997 rows were finite. Exactly one row was labelled as the returned root, at zero-based index 2. Its conditional weight was 0.997183245098767. Peak RSS includes native Newick and run-record construction. The full run used 88.755 CPU seconds. The hash of the native ordered Newicks was `57df5ba469c128a033f80835b458eca51c554a03c48153dc0a5131d63dcb9d0d`.

## Independent checks

In the 10,000-tip fixture the direct numerical experiment evaluated 39,994 directed messages, then 19,997 root pairs. Its all-root numerical phase took 159.913 s with two verification workers. The historical dense operator separately evaluated the returned root and the prespecified midpoint row. Their unconditioned and conditioned scores and ascertainment corrections matched exactly. The direct numerical experiment checked the endpoint identity of all 19,997 native roots. Its score and weight tables matched the one-thread native CLI output at every row. The remaining 19,995 full historical dense recomputations were outside the protocol.

Both empirical controls compared every root directly. Eight smaller cases covered copy multiplicity, crown and uniform origins, incomplete detection, ascertainment on and off, singletons, pairs, and partially or wholly infeasible root sets. Every declared finite or infinite status matched. Small native runs also checked memory-limited evaluation, dated and branch-scaled DTL, positive-eta DTLX, and MAD root weights. All native rows in these checks matched the previous executable.

The numerical direction workspace has a conservative 1 GiB admission ceiling. An explicit analysis memory budget continues to use repeated per-root evaluation. The standalone complete 10,000-tip test, including the sampled historical evaluations, peaked at 912.1 MiB. Native report serialization accounts for additional memory.

## Uninstrumented paired comparisons

Mac recorded 12 of 12 CLI processes. Each comparison uses one of each binary on the same inputs and host. Binary order alternates across repetitions. Process wall time includes native stdout written to the local filesystem and excludes JSON validation.

| Model | Complete pairs | Median old / new wall (s) | Median paired speedup | Maximum paired log-score difference |
|---|---:|---:|---:|---:|
| real502-DTL | 3/3 | 9.428 / 0.652 | 14.46× | 0 |
| real502-DL | 3/3 | 9.394 / 0.743 | 12.64× | 0 |

Shirokane recorded 12 of 12 CLI processes. Each comparison uses one of each binary on the same inputs and host. Binary order alternates across repetitions. Process wall time includes native stdout written to the local filesystem and excludes JSON validation.

| Model | Complete pairs | Median old / new wall (s) | Median paired speedup | Maximum paired log-score difference |
|---|---:|---:|---:|---:|
| real502-DTL | 3/3 | 3.351 / 0.244 | 13.69× | 0 |
| real502-DL | 3/3 | 3.337 / 0.245 | 13.62× | 0 |

## Regression and common five-method suite

The targeted dense LU regression passed 107,806 checks, with maximum scalar log-score difference zero.

The Shirokane GCC 13.2 Release job is 134081152. Uninstrumented native pairing reused its installed binaries in job 134081776.

macOS Release with reference tests recorded 100% tests passed, 0 tests failed out of 109.

macOS Release with ASan and UBSan recorded 100% tests passed, 0 tests failed out of 85.

Linux GCC Release recorded 100% tests passed, 0 tests failed out of 76.

The common suite verified 560 rows across 112 datasets. Verified reused rows total 224. Status counts are {'success': 560}.

| Method | Success / partial / other | Reused | Mean RF | Mean quartet error | Mean wall (s) |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 112 | 0.1300 | 0.0628 | 0.2794 |
| GeneRax_DTL | 112 / 0 / 0 | 112 | 0.0981 | 0.0466 | 0.3050 |
| aioi_DL | 112 / 0 / 0 | 0 | 0.1336 | 0.0667 | 1.2345 |
| aioi_DTL | 112 / 0 / 0 | 0 | 0.1046 | 0.0510 | 1.1361 |
| aioi_DTLX | 112 / 0 / 0 | 0 | 0.0866 | 0.0426 | 3.2230 |

The table gives equal-family means, with 112 common data pairs, one thread per process, a common 60 s per-process wall ceiling, and an Aioi evaluation ceiling of 500,000. GeneRax DL and DTL reuse 224 matched measurements from December 2, 2026. The 336 Aioi rows were measured December 3, 2026. Each reused row has its exact execution key and verified historical inventory.

All 560 corresponding matrixanchor rows agreed on returned-tree SHA-256, objective, accuracy metrics, eta and exit status. The standing suite disables conditional root support.

The adjacent compressed JSON records input identities, argument vectors, complete per-run measurements, inventory digests and verification scope.
