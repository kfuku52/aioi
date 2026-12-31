# Ordered protein projections on NEON

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

On Apple M2 Max, process sampling of the 128-tip LG+R4 search at
`ef444780` put the 20-state partial pair kernel first. Four sites
now share coefficients, and four parent states share each pair of child
values. The two NEON lanes retain CPU-Double's even and odd accumulation
order. For two dense children the disjoint destination holds the first
projection until multiplication by the second. In-place calls stay on
the old scalar path. The compact fixed-tree fit has no padding column
and keeps its five-parent tile and temporary output.

## CLI comparison

Use the [branch profile recipe](short-protein-branches-20270101.md#reproduction)
on `ef444780` and this change. Apple Clang 21, CMake 3.31.8 Release on
macOS 27.3, sequential launches on a shared Mac. For each row, discard
a warmup AB then run BA, AB, BA, AB. Times are medians of launch-to-exit
wall and process CPU seconds. RSS is median peak MiB. Threads are
requests. The eight-thread run used four simultaneous model trials.
All 16 protein pairs improved on both clocks. The DNA control was near
flat. All runs were partial by design, with exit 6. The 128-tip cases
reached two rounds and the 32-tip cases reached their evaluation cap.

| Model, tips, threads | Wall s | CPU s | RSS MiB | Evaluations |
| --- | ---: | ---: | ---: | ---: |
| LG+R4, 128, 1 | 15.316 → 13.086 | 15.267 → 13.035 | 196.5 → 183.1 | 114,501 |
| LG+R4, 128, 8 | 14.967 → 12.198 | 17.303 → 14.103 | 289.3 → 241.2 | 114,501 |
| WAG+R4 mixed, 32, 1 | 2.265 → 1.893 | 2.251 → 1.858 | 54.7 → 50.9 | 12,000 |
| LG+G4 ladder, 32, 1 | 3.819 → 3.633 | 3.805 → 3.579 | 47.7 → 56.5 | 12,000 |
| GTR+R4, 128, 1 | 7.093 → 7.108 | 7.067 → 7.079 | 122.0 → 116.4 | 112,219 |

The single-thread LG+R4 wall median fell 14.6%. In a separate profiled
pair, 25,905 sequence evaluations took 12.118 → 9.783 s. Peak RSS varied
in both directions, rising 18.4% on the ladder. Each pair, warmups
included, matched on the tree bytes, search trace, scores, Q, model,
reconciliation state, evaluation budget and stop. The eight-thread
case also matched on exported model bytes. For separate sampled runs
`DYLD_PRINT_LIBRARIES=1` confirmed each executable loaded its own build's
CPU plugin. Their SHA-256 digests were
`da905f8e2a99435a1ca9306066a862e68466e45ba125415d55d2bbbecaaa0216`
and `7bd96a2013313b9ff45037353cb01c9d2f996f815d5c3fbd5b4c04881fdc6feb`.

For every row start with the two-round command. Change `--threads` as
shown, adding `--write-model model.txt` at eight threads. For both 32-tip
cases change `--max-evaluations` to 12000 and use the indicated model.
For mixed observations take zero-based FASTA lines 1, 7, 13, … and edit
zero-based columns starting at the line index modulo 7, stepping by 13.
Use a gap at multiples of three and B elsewhere. For the ladder start
with g00000 and successively join g00001 through g00031 as the right
child of a new root. Set all non-root lengths to 0.08.

## Tile selection and checks

Using four parents for the compact fit as well initially cost 1.6% in
the 128-tip, 256-evaluation LG probe. A ten-pair repeat was slower in
every pair. Keeping five parents gave median fit time 0.625 → 0.609 s
in ten new pairs. At 32 tips an initial 0.159 → 0.165 s prompted 32 more
pairs, giving 0.14429 → 0.14445 s and CPU 0.14411 → 0.14436 s. Both
binaries had RSS clusters near 12.5 and 15.6 MiB on that repeat, with
medians 12.5 → 15.2 MiB. We infer no consistent model-only speedup.
Use `aioi_r4_model_fit_probe alignment.fa gene.nwk aa 256 1` with the
unmodified generated files and the same alternating order. All probe
outputs matched apart from the two clocks.

The kernel tests include four-site boundaries, two-site tails, uneven
partitions, missing tips, single identity edges and aliases. They passed
12,420,000 pair and 1,215,104 state/partial comparisons. An additional
direct old/new header comparison passed 24,480 cases each with
`-ffp-contract=on` and `off`, including subnormal values, signed zero,
all four rounding modes and flush-to-zero. Other NEON processors were
not timed.
