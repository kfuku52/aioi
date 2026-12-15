# DTLX positive-start stopping on December 16, 2026

Shirokane job 135944754 built baseline `15067bfd` and a candidate
with only the optional restart change using GCC 13.2.0 Release.
Each pair ran serially on the same eight physical cores. The effective
settings were `infer --parameter-mode ml --reconciliation DTLX --x-rate auto
--root-search all --root-support off --traceback-mode off --topology-moves spr
--spr-radius 0 --spr-staging radius4-adaptive --spr-stop-gain 1 --spr-batching on
--nni-batching positive-start --sequence-seed screened --threads 8 --seed 0`
with matched starting trees, alignments and mappings. DNA used GTR+R4
and protein used LG+R4. Each arm allowed 10¹² evaluations and 100,000
rounds. The wall ceilings were 6,800 s for the 253-tip cases and 21,600 s
for the others. All 22 runs stopped normally. No timeouts or missing results.

A denotes baseline and B denotes the change. Columns with arrows are
always A → B. Load measures competing CPU seconds on the assigned cores
per elapsed second. Truth RF is unrooted and identical across each pair.
Empirical OGs have no known true tree.

| Job | Input | Order | Wall s | Peak MiB | Load | Truth RF | Extra start |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 135944755.1 | DTL 253 DNA | AB | 154.79 → 138.86 | 406.1 → 389.5 | 3.81 → 3.27 | 14 | released |
| 135944756.1 | DTL 253 DNA | BA | 152.75 → 138.76 | 399.6 → 398.0 | 3.40 → 3.32 | 14 | released |
| 135944757.1 | DTL 253 AA | AB | 352.67 → 341.74 | 568.8 → 551.5 | 2.92 → 3.23 | 24 | won |
| 135944759.1 | OG0000042 502 DNA | AB | 861.31 → 874.26 | 627.1 → 627.1 | 2.20 → 2.11 | — | won |
| 135944761.2 | OG0000042 502 AA | AB | 735.57 → 702.92 | 844.9 → 843.8 | 2.59 → 2.11 | — | skipped |
| 136003841.1 | DTL 541 DNA | AB | 2065.98 → 2026.19 | 841.4 → 736.0 | 2.73 → 2.56 | 40 | won |
| 136003841.2 | DTL 541 AA | BA | 1300.92 → 1336.90 | 905.5 → 941.2 | 2.42 → 2.95 | 64 | won |
| 136003841.3 | DTL 610 DNA | AB | 768.98 → 762.84 | 654.0 → 657.4 | 2.41 → 2.44 | 34 | won |
| 136003841.4 | DTL 610 AA | BA | 1127.05 → 1127.41 | 801.4 → 795.6 | 1.85 → 2.16 | 32 | won |
| 136003841.5 | DTL+ILS 562 AA | AB | 1625.58 → 1497.15 | 916.3 → 929.4 | 3.69 → 2.75 | 140 | skipped |
| 136003842.11 | OG0000068 400 DNA | BA | 323.77 → 346.82 | 771.8 → 772.3 | 2.29 → 2.63 | — | skipped |

Only the 253-tip DNA simulation triggered early release. The additional
start used 703,517 instead of 1,063,670 evaluations. Overall evaluations
fell from 3,174,163 to 2,814,010. Wall time fell 10.3% and 9.2% with
opposite run orders. CPU time fell from 328.07 to 292.27 s and from
327.31 to 291.87 s. The final joint objective was −118482.813124.
The optional search has a shorter trace on this input. The other nine
pairs have identical traces. Timing changes on those pairs do not
measure a stopping-rule effect.

All eleven pairs had identical fitted model records, branch-labelled
trees, joint scores and unrooted splits. Separate fixed-model replay of
every site and the fitted DTLX parameters agreed to within 4 × 10⁻¹⁰
on sequence, reconciliation and joint scores. Six winning restarts were
retained. The threshold is heuristic, so later reversals on other data
remain possible.
