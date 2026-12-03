# Zero-transfer final verification on a deep species tree

The historical five-hour, 10,000-copy GTR+R4 search reached final verification at D=0.72532763166669845, T=0 and L=0. The independent setup rejected its weighted subcriticality witness. The reproduction recovered the same DTL incumbent, −23,344.790116555156, as the original failed run.

At exactly zero transfer, mean progeny has only diagonal duplication and parent-to-child speciation terms. In species postorder its spectral radius is the largest diagonal entry, about 0.841 for these rates. The former unit-RHS witness could nevertheless have a weighted row bound close to one, leaving little margin for the independent rounded certificate. The new path validates the triangular diagonal and solves for a shifted positive witness in species postorder. It checks its weighted norm with outward rounding against the existing 10⁻¹² margin. Independent final likelihood calculations still use dense LU.

## Targeted Shirokane reproduction

GCC 13.2 on node-0e153 used the original 1,999-node species tree, mapping and DNA alignment. For the fixed-rate replay, we replaced each species leaf by a clade containing its mapped gene copies, allowing a finite likelihood when transfer and loss are both zero. This tree is a constructed input. The emitted reconciliation log likelihood equals the old search's reported incumbent to the printed precision.

| Build | Exit | Reconciliation log likelihood | Independent score difference |
| --- | ---: | ---: | ---: |
| Previous combined Release | 2, certificate rejected | — | — |
| New Release | 6, requested one-evaluation limit | −23,344.790116555156 | 0 |

The replay used the inference entry point with fixed coefficients and disabled branch optimization. It checked finalization on the captured rates and species tree directly. A separate unit regression fixes the same rates on a deep comb species tree, compares the optimized and independent dense DTL likelihoods, and requires rejection at the critical rate. The positive-transfer proof and the dense likelihood residual check retain their existing criteria.

On Apple arm64, the independent `evaluate` command also reproduced the old error and scored the same tree with explicit branch lengths after the change. A control at D=0.5, T=L=0 returned exactly the same sequence, DTL and joint scores in both builds. Its single sampled command took 7.52 / 6.85 wall seconds before / after. Certificate setup fell from 0.609 seconds to under 0.001 seconds. This is a descriptive fixed-tree measurement on the shared Mac.

The combined check covers all 111 reference-enabled Release tests, the focused ASan/UBSan regression, and the same focused regression under GCC 13.2 on Shirokane. All 560 standing five-method fits and 1,120 independent RF checks completed. Their scientific fields matched the prior build. [Run receipts and standing comparison](zero-transfer-final-verification-20261204.json.gz)
