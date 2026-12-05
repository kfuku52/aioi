# Two site bands in the 184-pattern LG fit

The x86 fixed-branch LG+R4 fitter can use two private CPU-AVX20-Double BEAGLE bands of 92 patterns on eligible 10,000-taxon inputs. Admission requires exactly eight requested workers, a matching fixed-root certificate and at least 128 MiB of modeled compact-tip and transition-matrix savings. Each band uses four numerical workers. The fitter folds all site likelihoods in their original order.

## Native equal-work comparison on TL17

The Kew Tree of Life release 4.0 TL17 locus (4691) has 10,000 species and 184 amino acid columns and patterns. The two contiguous bands have zero and 8,477 compact tips. The tip and matrix model predicts 216.68 MiB of payload savings after charging the additional padded matrix bank. Each native Aioi 0.1.47-dev fit used the supplied tree, fixed branches and root, sequence-only LG+R4 and the same eight pinned Intel cores. [Input registration](../../benchmarks/cpu_budget_r4/kew_4691_suite.json)

| Job 134415707 and order | Process wall s | Fit wall s | CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full width first | 66.14 → 40.59 | 63.257 → 37.706 | 76.33 → 88.25 | 1610.60 → 1580.61 | 15.24% → 10.99% |
| Two bands first | 66.18 → 40.72 | 63.274 → 37.852 | 76.41 → 88.35 | 1616.68 → 1580.61 | 14.97% → 13.48% |

Arrows read from one full-width scorer to two private bands. All four runs reached 100 evaluations and returned exit 6. The fitted model and Q, sequence likelihood, tree and byte-level trace matched. Independent verification gave −212,275.2015060904 exactly in both layouts. The additional band doubled each of 99 model-likelihood generations. Physical matrix uploads rose from 2,059,794 to 4,039,596 and pruning operations from 1,029,897 to 2,019,798. Both native GCC Release builds passed 78/78 CTests.

The sampled fit PSS rose about 82 MiB near the end of fitting. The peak sampled PSS during independent final verification fell from 1609.14 and 1615.65 MiB to 1581.76 MiB. The GNU peak covers the entire fit-to-verification transition and fell 29.98–36.07 MiB. A separate direct fixture exercised ordinary-owner restoration and NNI with exactly matching scores. Its native ABBA took 222–235 ms less per warm changed-model evaluation across 184 site values and the ordered sum. The correctness checks include ambiguous sites at the new boundary, nonuniform weights, fixed-root certificate invalidation and joined resource-error recovery.

## Integrated source confirmation

Job 134415995 reproduced the result on the source composed with the shorter four-band GTR path. Native whole wall was 65.41 → 40.78 seconds, fitting wall 62.449 → 37.860 seconds, CPU 76.60 → 89.14 seconds and GNU peak RSS 1632.86 → 1580.61 MiB. Both arms returned independent score −212,275.2015060904 at 100 evaluations, with exact models, Q, tree and trace. Residual selected-core activity was 2.73% → 3.08%.

Both integrated native builds passed 78/78 CTests. The linked checks covered LG at 184, 256 and 472 patterns and GTR at 584 patterns, including exact weighted scores and recovery from private-worker errors. The integrated macOS Release/reference executable passed 111/111 CTests. It completed 560 fresh standing fits with all scientific records equal to the preceding panel. The independent audit checked all inventories and process peaks, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](lg-tl17-184-fixed-fit-site-bands-20261205.json.gz)
