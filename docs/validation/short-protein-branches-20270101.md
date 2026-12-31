# Protein branch profiles on fewer than 250 tips

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

For four-category protein FreeRate models, the
[existing deferral](flat-branch-defer-20261212.md) now applies below
250 tips too. In a private incremental sweep the next edge profile
needs the row below that edge and the siblings on its path to the root.
It never reads its strict ancestors' rows. Leave those rows on the dirty
list until consumed. Keep the separate BEAGLE verification, transition
updates and score arithmetic unchanged. This requires flat scaling,
branch sharing, no shared native root, no site blocks and no explicit
memory budget. Topology candidates and public calls retain their full
refresh rules.

In a profiled 128-tip LG+R4 pair against `9c13005b`, exclusive native
preparation fell from 7.146 to 0.640 s. The profiler counted 136,658 →
99,543 native partial updates, including model fitting, and 94,631 →
95,083 branch rows checked. A deferred row can be visited again before
use. BEAGLE partials (163,752), native matrices (195,683), BEAGLE matrices
(62,032), edge preparations (6,894) and sequence evaluations (25,905)
were unchanged.

## Paired CLI checks

Apple M2 Max, Apple Clang 21, macOS 27.3, CMake 3.31.8 Release, pinned
BEAGLE CPU plugin, one thread. Both builds enabled benchmark and
reference tests. The 128-tip trial build and the full candidate had
identical bytes for all 62 product objects. Relative to the parent, only
the likelihood object changed. Each case excluded an AB warmup, then ran
BA, AB, BA, AB sequentially on the same shared host without affinity.
Times are medians in seconds. Wall time covers launch through exit.
CPU is child user plus system time. Peak RSS is the median process high
water mark in MiB. Wins count pairs with lower candidate wall time.

| Model, tips | Wall s | CPU s | Peak MiB | Wins | Evaluations | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| LG+R4, 128 | 22.306 → 15.444 | 22.080 → 15.335 | 197.3 → 196.0 | 4/4 | 114,501 | max-rounds |
| LG+R4, 32 | 37.075 → 26.993 | 36.929 → 26.851 | 61.1 → 60.4 | 4/4 | 287,044 | no-improving-tested-move |
| GTR+R4, 128 | 7.189 → 7.173 | 7.119 → 7.112 | 128.0 → 120.8 | 2/4 | 112,219 | max-rounds |

The LG+R4 wall medians fell 30.8% at 128 tips and 27.2% at 32 tips.
The unchanged DNA path was effectively flat. The 128-tip runs are partial
(exit 6). All pairs, including warmups, matched on tree bytes, ordered
search trace, model, substitution matrix, reconciliation, scores,
evaluation budget and stop. The 32-tip runs also matched on exported
model bytes. The branch regression compares with eager refresh after an
interrupted search on 127 balanced tips and a 31-tip ladder with 83
sites and ambiguous observations. It checks the likelihood against
independent pruning and then probes both root daughters.

## Reproduction

From the repository root use `generate(Path(D), T//4, T, TYPE)` in
`benchmarks/cpu_budget_r4/run.py` for each input directory D, with
T = 32 or 128 tips and TYPE = `aa` or `dna`. The seed is 422. The 256
amino-acid sites use LG+R4. The 768 DNA sites use GTR+R4.
Use the same input directory for both executables and a separate output
directory for every launch.

```sh
"$EXE" infer --species-tree "$D/species.nwk" --gene-tree "$D/gene.nwk" \
  --mapping "$D/mapping.tsv" --alignment "$D/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --parameter-mode ml \
  --reconciliation DTLX --x-rate auto --root-search all --root-support off \
  --topology-moves spr --spr-radius 5 --candidate-refinements 24 \
  --max-evaluations 200000 --max-rounds 2 --threads 1 --seed 0 --prefix fit
```

For 32 tips use `--max-evaluations 5000000 --max-rounds 100` and add
`--write-model model.txt`. For the separate timing pair add
`--profile-timing time.json` to the 128-tip command.
