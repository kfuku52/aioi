# Four-thread site bands for larger fixed-branch LG fits

The x86 nonshared LG+R4 fixed-branch fitter can use two independent BEAGLE bands with four requested numerical workers across the existing even 256–512 pattern range. Each band uses its caller and one matrix worker. Admission still requires the existing compact-tip, memory and backend constraints. The earlier 256-pattern path, eight-worker fit and original final independent verification retain their established behavior.

## Fixed-work Kew protein fitting

The empirical Kew 4471 D2HGDH protein alignment has 10,000 sequences, 472 columns and 472 distinct patterns. Both runs used the same starting tree, fixed branches and root, sequence-only LG+R4, four pinned physical cores and 100 evaluations with a 600-second search ceiling. Both binaries report Aioi 0.1.47-dev. Each qualified process stopped at the 100-evaluation cap with exit 6 and independently verified the same objective of −590,825.2029493616. Fitted parameters, Q, diagnostics, gene tree, trace and scientific outputs matched exactly.

| Job and arm | Execution | Wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: |
| 134410772 HC003 parent | Initial incomplete pair | 165.66 | 173.35 | 6,161.21 | 11.94% |
| 134410772 HC003 candidate | Quiet preview exhausted before launch | — | — | — | — |
| 134410909 HC005 parent | Qualified pair | 167.84 | 176.43 | 6,161.21 | 5.18% |
| 134410909 HC005 candidate | Qualified pair | 96.23 | 180.10 | 6,168.70 | 7.84% |

The HC005 pair reused the verified binaries and inputs and ran both processes from scratch on physical cores 2–5. The preview bound increased from 12 to 24 windows. The quiet and actual timing thresholds stayed the same. The measured wall fell 42.67%, from 167.84 to 96.23 seconds, and the fit stage fell from 159.192 to 87.660 seconds. Whole-process CPU rose 2.08% and GNU peak RSS rose 7.49 MiB. Fit RSS and PSS medians each rose 7.27 MiB. Both arms reported four numerical workers and up to five sampled tasks including the progress reporter. Additional BEAGLE setup and pruning increased the physical counters while logical work stayed at 100 evaluations.

## Native controls

Original x86 builds passed 78/78 CTests per arm. Eleven direct cases checked ordered likelihoods and lifecycle, including two active 236-pattern bands from 472 patterns, two active 235-pattern bands from 470, one full scorer at odd width 471, unchanged Simulation A 256 and Kew eight-worker behavior, and exact root allocation failure recovery after joining.

The composed native build passed 78/78 CTests and seven direct scenarios, including the GTR one- and two-worker gates. The composed and width-only Kew LG fits matched at 12 evaluations with an independent objective of −590,986.2238092945, identical model, tree, trace and physical counters.

The integrated Release/reference executable passed 111/111 tests. The 560 fresh standing fits matched the preceding scientific panel, with independently verified result inventories and peak RSS. [Machine-readable receipt](lg-four-worker-larger-fixed-fit-site-bands-20261205.json.gz)
