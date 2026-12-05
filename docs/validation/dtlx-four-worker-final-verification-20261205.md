# Four-worker independent verification for large positive-eta DTLX fits

The independent final verifier can use four workers with eight requested threads, at least 8,192 tips and at least 1,999 species-tree nodes on the Intel AVX-512 reference path. The tested mode is positive-eta undated constant DTLX under the default memory policy. The four workers execute independent solve tiles with the same per-tile coefficient factorization, scalar tails, residual checks and result order as the two-worker comparison.

## Matched standalone verification

Shirokane job 134412071 used Simulation A, a synthetic alignment of 10,000 gene copies from 1,000 species with 768 nucleotide columns. The fresh verifier used the archived GTR+R4 model, positive DTLX eta 0.5, the original oriented tree and the registered species mapping. The two requested verification widths ran on identical eight physical-core affinities, with alternating arm orders. Each process matched the archived sequence likelihood, reconciliation likelihood, objective, Q, tree and reconciliation-state digest bit for bit.

| Order | Complete process wall s | Independent verifier wall reduction s | Process CPU s | GNU peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Two workers first | 18.70 → 13.91 | 4.794 | 26.56 → 26.30 | Approximately 898 in both |
| Four workers first | 18.49 → 14.09 | 4.399 | 26.37 → 26.53 | Approximately 898 in both |

Values read from two to four workers. All four runs matched 2,204 nonempty solve groups, 6,862 batched tiles and 50,989 batched right-hand sides. The measured worker width changed from two to four. Selected-core activity ranged from 12.63% to 12.75%, with both paired gaps below 0.1 percentage points.

## Whole inference at equal work

Shirokane job 134412138 ran four Aioi 0.1.47-dev processes in ABBA order. All requested eight threads and used the same eight physical cores on Intel Xeon node-257f5. The GTR+R4 and positive-eta 0.5 DTLX inputs, initialization and search options matched. Each ended with exit 6 at 40 evaluations, then verified the incumbent independently.

| Order | Whole wall s | Final verification wall s | Process CPU s |
| --- | ---: | ---: | ---: |
| Two workers first | 84.77 → 79.27 | 18.615 → 13.599 | 92.42 → 91.21 |
| Four workers first | 84.39 → 78.84 | 18.275 → 13.622 | 92.01 → 90.78 |

Both orders passed the registered activity thresholds. Residual selected-core activity peaked at 13.27%, with paired gaps of 3.24 and 0.64 percentage points. Whole wall fell 6.49–6.58%. The search phase varied by 0.50–0.90 seconds. GNU peak RSS was approximately 2,165.83 MiB and remained within 4 KiB across the four processes. The verification worker metadata changed from two to four. All fitted scientific values, incumbent and independent objective records, likelihoods, model and Q, reconciliation state, tree, trace, logical work and phase call counts matched the archived results. The final sequence likelihood was −2,761,540.809102185 and the reconciliation likelihood was −26,163.768973004197.

The two native builds passed 78/78 CTests. The integrated Release/reference executable passed 111/111 tests. The 560 fresh standing fits matched the preceding scientific panel with independently checked inventories, peak RSS, RF distances and native search contracts. [Machine-readable receipt](dtlx-four-worker-final-verification-20261205.json.gz)
