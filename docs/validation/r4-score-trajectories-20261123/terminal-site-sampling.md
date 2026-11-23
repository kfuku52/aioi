# Site sampling for a terminal FreeRate update

A five-evaluation update used a tangent and two intermediate trials on a stratified subset of the sites, then checked the two proposed steps on the full 10,000-tip alignment. Only a verified full score could replace the incumbent. All comparisons start with the same topology, branches, model and score within each row. The full-site control also tried the two midpoints as possible incumbents. A second full-site control applied the same acceptance restriction as the subset runs and obtained the same six scores.

| Fixed endpoint | Full-site gain in log L | Half sites | Quarter, seed 0 | Quarter, seed 1 | Fit CPU s, full / quarter 0 / quarter 1 |
|---|---:|---:|---:|---:|---|
| Multicopy B, LG+R4 | 741.67 | 737.82 | 755.33 | 754.81 | 5.17 / 3.74 / 3.71 |
| Kew 4757, GTR+R4 | 2,481.04 | 2,439.27 | 2,511.98 | 2,236.20 | 0.53 / 0.54 / 0.51 |
| Displaced tree, GTR+R4 | 162.03 | 161.81 | 155.59 | 153.00 | 0.95 / 0.74 / 0.79 |
| TL17, LG+R4 | 446.49 | 416.69 | 408.40 | 482.09 | 2.78 / 2.27 / 2.28 |
| Kew 4471, LG+R4 | 89.90 | 66.38 | 29.73 | 17.51 | 5.63 / 4.12 / 4.09 |
| Multicopy A, GTR+R4 | 599.89 | 596.98 | 592.26 | 599.19 | 0.92 / 0.73 / 0.75 |

Both quarter samples improved the final full-alignment score over the full-site update on B protein. On Kew 4471 the same two samples preserved only 33% and 19% of the improvement. The seed changed which method ranked first on TL17 and Kew 4757. These results cover six of eight registered endpoints at five evaluations. The two family-C endpoints were pending when this panel was frozen. Of the first 30 original processes, 28 succeeded. Both TL17 quarter samples had fewer than 64 distinct patterns. A companion executable allowed smaller samples when explicitly requested and supplied both missing estimates. All 30 reported states passed independent native and IQ-TREE fixed-state scoring.

A separate 20-process experiment released the subset scoring workspace before constructing the full candidate workspace. Five conditions each used two fresh runs per executable in reversed order. Scores, accepted parameters, trial histories and evaluation counts agreed in all 20 runs. For B protein with ten evaluations, peak RSS ranged from 3.52 to 3.64 GiB with the subset retained and from 3.14 to 3.45 GiB after release. With five evaluations on the same input the observed ranges overlapped (2.71–4.56 versus 2.70–2.93 GiB), and the TL17 released runs had higher peaks than the retained runs. Whole-process peak RSS on this shared machine did not consistently decrease. These CPU and memory measurements cover one fixed-tree update, including separate whole-process measurements in the archive. [Inputs, commands, frozen rows, original failures, recovery checks and timing](terminal-sample-first-panel.json.gz)
