# Linux search and root profiles on two complex 10,000-tip families

25 December 2026 JST · aioi 0.1.61-dev · snapshot `7b814102` · integrated code `fc6f4930`

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3–9, 12–13, 16 · RQ-04–12, RQ-16–18, RQ-20

**At 2.4 million evaluations the integrated CLI won 10/12 pairs with identical fitted results.**
Median paired wall savings were 23.59–25.52% for LG and 1.97–6.09% for GTR. Both
losses were on DNA. At one hour the integrated runs reached higher joint log
likelihoods on all four inputs. Skew AA RF worsened from 296 to 300. A separate
fixed-tree experiment saved 84.88–88.54% on full positive η profiles at zero
transfer.

The [inputs](complex-inputs-20261225.md) have **two independent topologies**.
Mosaic relocates subtrees across the species root. Skew concentrates bursts in a
few species. Each has 10,000 genes in 1,000 species. DNA (1,536 sites, GTR+R4)
and protein (768 sites, LG+R4) share each family's truth, start and mapping.
About 3.6% of cells are gaps. J is the joint ML log likelihood. RF counts
differing nontrivial unrooted splits against truth, starting at 602 for mosaic
and 626 for skew. Lower RF is better. The two older X1 inventories in the
[receipt](complex-linux-20261225.json) are references only.

## Fixed evaluation budgets

Baseline A uses archive `07568a43`. Its CLI hash matches build `137114866` from
the [long Linux controls](scale-step-linux-20261225.md). Only documentation
changed through `2db9fa93`. B is the named build, with `confirm` denoting the
integrated code. Each pair ran sequentially in one shared Shirokane `mjobs`
allocation on eight bound physical Intel Xeon 6966P-C cores. Values appear in
**A / B** order.

GNU `/usr/bin/time` measured launch through exit, user plus system CPU seconds
and peak RSS in KiB. Tables give arm medians for time and the largest measured
peak per arm in GiB (KiB / 1,048,576). **Saved** is the median of 100 × (1 − B
wall / A wall) computed within pairs. It can differ from the change between arm
medians. Wins count lower B wall times. Warm-ups enter equivalence checks only.
No measured observations were filtered.

### Integrated search at 2,400,000 evaluations

Three independent allocations per case ran BA, AB, BA for mosaic and AB, BA, AB
for skew, with no explicit warm-up. Each search completed two rounds, scored all
19,997 roots twice (39,994 candidates) and tested SPR moves. In table order they
accepted 38, 38, 36 and 37 individual SPRs.

| Case | Wall s | Saved | Wins | CPU s | Peak GiB | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 309.46 / 303.38 | 1.97% | 2/3 | 1192.2 / 1170.1 | 3.196 / 3.196 | -4,920,761.067 | 594 |
| Skew DNA | 304.87 / 286.79 | 6.09% | 2/3 | 1162.7 / 1145.2 | 3.194 / 3.194 | -4,865,639.184 | 614 |
| Mosaic AA | 580.74 / 436.69 | 25.52% | 3/3 | 2155.8 / 2020.9 | 6.276 / 6.277 | -4,274,054.578 | 576 |
| Skew AA | 610.34 / 466.38 | 23.59% | 3/3 | 2503.4 / 2331.0 | 6.254 / 6.254 | -4,212,256.369 | 610 |

On mosaic AA the arm medians imply 24.80% saved. The median paired reduction was
25.52%. CPU fell in all 12 pairs. In the third DNA pairs wall rose from 306.80
to 307.21 s on mosaic and 291.58 to 297.94 s on skew. Shared load varied. The
receipt's `other_core_seconds` ranged from 32.67 to 407.76 s per process in this
series. The small DNA savings warrant caution. Median `edge_outside` time fell
from 142.3 to 11.3 s and from 135.5 to 11.4 s on mosaic and skew AA. Both DNA
medians stayed near 23 s.

The archive comparison covered **64/64 fixed-work ML pairs** across builds,
including ten warm-ups. Scores and components, fitted model, tree including
lengths, ordered trace, work ledger and final verification agreed exactly within
each pair. The maximum absolute verification difference from the search score
was below 1.8 × 10⁻¹⁰. All stopped on `max-evaluations`. These are feasible
budget stops, with no convergence claim.

### Longer searches

Each row is one fresh pair without warm-up. DNA reached 11.2 million evaluations
in 18 rounds and AA reached 8.8 million in 15 rounds. `harder` includes compact
fitting, branch packing, repeated clades and
[candidate root rescoring](complex-rescore-adoption-20261225.md). It predates
the LG-only outside update. Its DNA results inform the same path but remain
intermediate. Only AA has long `confirm` pairs.

| Build | Case | Wall s | Saved | CPU s | Peak GiB | J | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| harder | Mosaic DNA | 1352.04 / 1311.08 | 3.03% | 5258.8 / 5212.9 | 3.331 / 3.292 | -4,898,621.111 | 212 |
| harder | Skew DNA | 1295.19 / 1297.87 | -0.21% | 5210.1 / 5128.1 | 3.333 / 3.321 | -4,840,925.683 | 292 |
| harder | Mosaic AA | 2545.24 / 2415.22 | 5.11% | 9555.0 / 8965.1 | 6.302 / 6.301 | -4,249,494.292 | 268 |
| harder | Skew AA | 2425.29 / 2371.19 | 2.23% | 9451.0 / 9237.4 | 6.285 / 6.286 | -4,186,054.639 | 318 |
| confirm | Mosaic AA | 2449.21 / 1999.35 | 18.37% | 9127.7 / 8710.4 | 6.303 / 6.304 | -4,249,494.292 | 268 |
| confirm | Skew AA | 2447.17 / 1873.05 | 23.46% | 9453.6 / 8814.7 | 6.264 / 6.261 | -4,186,054.639 | 318 |

Skew DNA was effectively flat despite lower CPU. One scan per round gave 359,946
DNA and 299,955 AA root candidates. Heavier root rescoring came later in the
hour runs. On AA the integrated `edge_outside` timer fell from 484.6 to 40.3 s
on mosaic and 483.5 to 36.9 s on skew. The two builds used separate baseline
runs, so their percentages cannot isolate the incremental effect.

## One-hour ML controls

### Time to the same completed round

`complexhour` (A) and `newhour` (B) ran once per input on different nodes. Both
used DTLX ML, automatic η and a 3,600 s search ceiling. Logs showed T > 0 and
η = 0 throughout, with zero root η profile evaluations. Elapsed times come from
the last shared `round_end` in the progress logs. The table shows completed
rounds for A / B. The smaller count is the matched boundary. Evaluation counts,
score components, J, move counts and ordered trace agreed through that boundary.
No checkpoint trees were saved.

| Case | Complete rounds | Trace rows at match | Evaluations | J | Elapsed s | Saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 43 / 50 | 107 | 34,019,939 | -4,897,947.165 | 3567.26 / 3070.28 | 13.93% |
| Skew DNA | 44 / 50 | 109 | 35,860,113 | -4,840,188.404 | 3522.66 / 3154.74 | 10.44% |
| Mosaic AA | 23 / 28 | 59 | 13,571,200 | -4,248,182.959 | 3524.60 / 2907.84 | 17.50% |
| Skew AA | 23 / 30 | 59 | 13,451,951 | -4,184,927.234 | 3441.16 / 2737.58 | 20.45% |

All 133 common completed rounds matched. The receipt retains 24 earlier
checkpoints plus the four above. Its longest common trace prefixes are 107, 110,
59 and 60 entries in table order. The skew prefixes each extend one entry past
the boundary. Skew DNA was slower by 4.18%, 4.19% and 2.07% at rounds 5, 10 and
15 before pulling ahead by round 20.

### Results at the ceiling

All eight searches stopped on `max-wall-seconds`. In-flight work, final
verification and output added time. The CLI took 3,607.07 to 3,612.54 s. Final
trees differ. ΔJ is B minus A, computed before rounding.

| Case | Evaluations | More work | J | ΔJ | RF |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 34,525,188 / 41,299,087 | 19.62% | -4,897,927.966 / -4,897,825.718 | +102.248 | 158 / 144 |
| Skew DNA | 36,528,203 / 42,102,638 | 15.26% | -4,840,173.525 / -4,840,070.430 | +103.095 | 252 / 240 |
| Mosaic AA | 13,975,983 / 18,203,473 | 30.25% | -4,248,154.169 / -4,248,051.733 | +102.435 | 166 / 156 |
| Skew AA | 14,100,069 / 19,335,534 | 37.13% | -4,184,906.815 / -4,184,738.078 | +168.737 | 296 / 300 |

| Case | Wall s | CPU s | Peak GiB | Root candidates |
| --- | ---: | ---: | ---: | ---: |
| Mosaic DNA | 3607.07 / 3607.64 | 14528.73 / 15874.78 | 3.245 / 3.506 | 9,698,545 / 12,658,101 |
| Skew DNA | 3607.14 / 3607.50 | 14732.29 / 15308.18 | 3.227 / 3.465 | 10,938,359 / 13,218,017 |
| Mosaic AA | 3612.45 / 3612.54 | 14564.86 / 16933.94 | 6.300 / 6.334 | 1,599,762 / 3,379,493 |
| Skew AA | 3611.40 / 3610.90 | 15181.37 / 17664.83 | 6.281 / 6.278 | 1,919,712 / 3,849,778 |

The ceiling fixed neither work nor consumed time. B spent more CPU in every case
and reached 15.26–37.13% more evaluations. DNA peaks rose by 0.261 and 0.238
GiB. Skew AA gained the most J while RF worsened from 296 to 300. These single
runs cannot establish convergence, a general accuracy gain or a load-independent
speed ratio.

### Where the hour went

Inclusive phase seconds accumulate across nested calls and overlapping workers.
They cannot be added or read as fractions of wall time. Root cost divides
`root_scoring` by root candidates, since one call can score a batch. The
candidate mix changes as each search advances.

| Case | Roots s | µs per candidate | Branch s | Outside s | SPR midpoint s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 669.7 / 363.1 | 69.05 / 28.69 | 891.9 / 933.6 | 195.5 / 221.5 | 344.5 / 359.0 |
| Skew DNA | 708.5 / 374.4 | 64.77 / 28.33 | 914.7 / 991.1 | 203.1 / 228.7 | 302.9 / 354.7 |
| Mosaic AA | 142.0 / 185.9 | 88.76 / 55.01 | 1115.2 / 612.0 | 665.2 / 75.1 | 1072.0 / 1309.0 |
| Skew AA | 125.4 / 125.3 | 65.34 / 32.55 | 1102.4 / 573.9 | 665.9 / 68.3 | 1076.9 / 1386.3 |

* **DNA.** With ordered join reuse in candidate root tables, time per
  root fell by more than half on both shapes. Branch work and parameter fitting
  remained substantial. B spent 902.5 and 828.3 s in sequence fitting.
  `native_prepare` accumulated 6,621 and 6,225 worker seconds.
* **AA.** The [LG outside update](complex-branch-adoption-20261225.md)
  reuses projections and splits site ranges across workers. Even with
  more calls, `edge_outside` dropped from about 666 s to 68–75 s.
  Mosaic's total root time rose as candidate count more than doubled.
  `spr_midpoint_scoring` remained expensive on both shapes, reaching
  1,309 and 1,386 s in B. The higher totals include extra search work.

## Fixed-tree positive η controls

The X1 driver profiles η on the starting tree with D = 0.1, T = 0, L = 0.2 and
complete detection. It performs no ML tree search. Both `hardroot` and
`hardrepeat` compare against the original A. The
[first plan](complex-root-adoption-20261225.md) underestimated cache turnover
for repeated mapped clades and fell back to scalar scoring. It won two full
scans and lost two. The [extension](complex-repeat-20261225.md) replays ordered
requests including delayed grandchildren. Full-scan CPU fell 84.87–87.03% with
the extension. The hour searches stayed on the η = 0 boundary.

Each 19,997-edge comparison used one pair without warm-up. For each 512-edge
prefix one BA warm-up preceded AB, BA, AB in the same allocation. Times include
startup and writing the table. The receipt also gives profile-only times.

| Build | Case | Edges | Wall s | Saved | Wins | CPU s | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| hardroot | Mosaic DNA | 19,997 | 1662.11 / 1683.61 | -1.29% | 0/1 | 13051.8 / 13189.5 | 0.536 / 0.536 |
| hardroot | Skew DNA | 19,997 | 1575.98 / 1584.10 | -0.52% | 0/1 | 12306.4 / 12403.2 | 0.533 / 0.534 |
| hardroot | Mosaic AA | 19,997 | 1678.22 / 1624.23 | 3.22% | 1/1 | 13125.6 / 12743.6 | 1.414 / 1.413 |
| hardroot | Skew AA | 19,997 | 1586.82 / 1576.63 | 0.64% | 1/1 | 12476.3 / 12389.3 | 1.410 / 1.411 |
| hardrepeat | Mosaic DNA | 19,997 | 2064.23 / 236.54 | 88.54% | 1/1 | 14192.0 / 1841.2 | 0.536 / 0.536 |
| hardrepeat | Skew DNA | 19,997 | 1520.36 / 229.86 | 84.88% | 1/1 | 11924.8 / 1804.0 | 0.534 / 0.533 |
| hardrepeat | Mosaic AA | 19,997 | 1795.83 / 237.63 | 86.77% | 1/1 | 13959.6 / 1848.9 | 1.413 / 1.413 |
| hardrepeat | Skew AA | 19,997 | 1641.32 / 234.28 | 85.73% | 1/1 | 12892.3 / 1830.5 | 1.411 / 1.411 |
| hardroot | Mosaic DNA | 512 | 44.54 / 44.07 | -0.54% | 1/3 | 335.2 / 334.1 | 0.537 / 0.537 |
| hardroot | Skew DNA | 512 | 44.55 / 45.72 | 0.58% | 2/3 | 336.1 / 347.9 | 0.534 / 0.533 |
| hardroot | Mosaic AA | 512 | 46.22 / 47.03 | -1.05% | 0/3 | 346.2 / 347.9 | 1.413 / 1.413 |
| hardroot | Skew AA | 512 | 41.64 / 42.56 | 0.14% | 2/3 | 307.2 / 309.8 | 1.410 / 1.411 |
| hardrepeat | Mosaic DNA | 512 | 46.05 / 8.22 | 82.21% | 3/3 | 347.6 / 49.9 | 0.537 / 0.537 |
| hardrepeat | Skew DNA | 512 | 41.97 / 7.96 | 81.03% | 3/3 | 316.9 / 48.7 | 0.532 / 0.532 |
| hardrepeat | Mosaic AA | 512 | 45.18 / 8.79 | 80.68% | 3/3 | 336.2 / 50.0 | 1.413 / 1.413 |
| hardrepeat | Skew AA | 512 | 42.69 / 9.13 | 78.61% | 3/3 | 314.3 / 49.7 | 1.410 / 1.409 |

All **40/40 pairs** including eight warm-ups matched byte for byte on the
ordered TSV, including every evaluation charge, fitted η and score. The two
trials also agree on the TSV digest for each case and length. For either
alphabet the full mosaic scan charged 340,531 evaluations and chose edge 17,972
(η ≈ 0.05718534). Skew charged 375,729 and chose edge 3 (η ≈ 0.04994739).
Prefixes charged 8,720 and 9,581 and chose edges 8 and 3 respectively.

**Warm-cache limit.** Across roots, η keys can recur. Warm mapped hits can skip
subtrees, so counting requests alone cannot guarantee eviction of older
directions. [Adoption checks](complex-repeat-adoption-20261225.md) found exact
agreement even with overlap. Equivalence for arbitrary warm cache histories
remains unproved.

## Other ML controls and intermediate builds

Eight additional standalone controls used A once per case. Values are wall s /
CPU s / peak GiB. `complex` stopped before root scans with a 655,360 cap. Mosaic
DNA used 655,359 evaluations and all others used the cap. `complexscan`
reproduced the 2.4 million results above, including J, RF, tree and trace.
Neither series enters the paired statistics.

| Case | complex s / s / GiB | J at short stop | RF | complexscan s / s / GiB |
| --- | ---: | ---: | ---: | ---: |
| Mosaic DNA | 103.50 / 379.1 / 2.693 | -4,985,434.061 | 602 | 319.45 / 1199.5 / 3.194 |
| Skew DNA | 106.71 / 414.1 / 2.697 | -4,926,060.893 | 626 | 293.05 / 1161.7 / 3.190 |
| Mosaic AA | 206.88 / 848.2 / 5.427 | -4,297,643.301 | 600 | 596.56 / 2163.9 / 6.274 |
| Skew AA | 227.95 / 1069.3 / 5.427 | -4,234,782.849 | 626 | 598.37 / 2497.9 / 6.253 |

`hardfit` isolates [compact FreeRate fitting](complex-fit-adoption-20261225.md),
`hardbranch` isolates [ordered branch trials](complex-branch-20261225.md) and
`jointbase` combines both with the first zero-transfer root plan. `outside`
isolates the [LG update](complex-outside-20261225.md). At 350,000 and 655,360
each task ran one warm-up and three measured pairs in alternating order. At 2.4
million each ran one pair without warm-up.

| Build | Case | Cap | Wall s | Saved | Wins | CPU s | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| hardfit | Mosaic DNA | 655,360 | 106.17 / 102.56 | 3.40% | 3/3 | 381.0 / 376.0 | 2.696 / 2.697 |
| hardfit | Skew DNA | 655,360 | 118.09 / 119.27 | -1.00% | 1/3 | 416.8 / 412.2 | 2.694 / 2.696 |
| hardfit | Mosaic AA | 655,360 | 207.14 / 197.53 | 2.89% | 3/3 | 846.7 / 810.0 | 5.430 / 5.430 |
| hardfit | Skew AA | 655,360 | 224.66 / 214.29 | 4.69% | 2/3 | 1069.6 / 995.1 | 5.429 / 5.427 |
| hardbranch | Mosaic DNA | 655,360 | 108.42 / 101.00 | 5.40% | 2/3 | 379.4 / 371.6 | 2.696 / 2.696 |
| hardbranch | Skew DNA | 655,360 | 108.63 / 102.54 | 5.51% | 3/3 | 414.6 / 407.9 | 2.698 / 2.697 |
| hardbranch | Mosaic AA | 655,360 | 200.17 / 202.19 | -2.28% | 1/3 | 840.8 / 846.3 | 5.430 / 5.430 |
| hardbranch | Skew AA | 655,360 | 227.69 / 225.83 | 1.74% | 2/3 | 1073.6 / 1076.0 | 5.429 / 5.429 |
| jointbase | Mosaic DNA | 2,400,000 | 312.16 / 293.86 | 5.86% | 1/1 | 1193.9 / 1173.7 | 3.195 / 3.195 |
| jointbase | Skew DNA | 2,400,000 | 344.42 / 286.05 | 16.95% | 1/1 | 1164.2 / 1150.5 | 3.194 / 3.192 |
| jointbase | Mosaic AA | 2,400,000 | 596.22 / 566.02 | 5.07% | 1/1 | 2196.5 / 2109.3 | 6.274 / 6.275 |
| jointbase | Skew AA | 2,400,000 | 617.97 / 600.42 | 2.84% | 1/1 | 2490.2 / 2406.9 | 6.254 / 6.254 |
| outside | Mosaic AA | 350,000 | 64.13 / 44.49 | 29.69% | 3/3 | 120.3 / 108.2 | 5.416 / 5.417 |
| outside | Skew AA | 350,000 | 70.41 / 46.04 | 35.08% | 3/3 | 125.2 / 114.8 | 5.420 / 5.422 |
| outside | Mosaic AA | 2,400,000 | 585.92 / 447.40 | 23.64% | 1/1 | 2183.1 / 2097.7 | 6.271 / 6.275 |
| outside | Skew AA | 2,400,000 | 653.71 / 478.36 | 26.82% | 1/1 | 2483.5 / 2412.3 | 6.255 / 6.254 |

The 655,360 results match `complex`, including the one unused evaluation. At
350,000 both AA topologies stayed at their starts. J was −4,696,648.894 and
−4,645,573.457 for mosaic and skew. Skew DNA fitting and mosaic AA packing lost
two of three pairs each. On skew DNA `jointbase` saved 16.95% wall but only
1.18% CPU, with 422.9 / 98.8 other core seconds. Shared load limits attribution.
The isolated LG update won both 2.4 million pairs. Its outside timer fell from
144.09 to 10.85 s and 133.19 to 10.48 s. See also the
[Mac control](complex-mac-20261225.md) for different dispatch and load.

## Inventory and replay

The [sanitized receipt](complex-linux-20261225.json) has 183,603 bytes and
SHA-256 `c36093c36769af7487609890793dbf3890e1e012ec68645d79840b4291d55b25`.

* **16 standalone controls** and **50 paired tasks** produced 224 process
  records. The 34 ML tasks ran 54 measured and 10 warm-up pairs. The 16
  profile tasks ran 32 measured and eight warm-up pairs. That gives
  86 measured plus 18 warm-up pairs, or **208 paired processes**.
  Output checks passed for 104/104 pairs.
  Across all 224, summed process wall was 105,417.34 s and CPU was
  516,369.46 s. Jobs overlapped. The largest peak was 6,641,436 KiB.
* **One failed build.** GNU patch rejected hunk 4 during build
  `137132725` because of context formatting. Tasks `137132726.1–4`
  could not start. Normalizing the diff against the same verified files
  produced build `137132802`. All four ran as `outside` (`137132803.1–4`).
  No timings were lost. The receipt retains both patch hashes.
* The original study verified the returned archives and reconstructed
  `confirm`. All 227 files in `src`, `include` and `tests` matched the
  integrated source. Independent receipt checks reproduced all 182
  per-task resource summaries and all four integrated summaries from
  individual runs, checked score sums and compared results across
  builds at equal work. All ten `confirm` file hashes and the 132-file
  [Release digest](complex-checks-20261225.md) match this snapshot.
  Raw per-arm trees, logs and TSVs require the archived outputs.

### Reproduction

1. Generate the [four fixtures](complex-inputs-20261225.md) and check
   the five member hashes per folder under `inputs`. Use fresh directories
   per process. Build A and each named B separately with C++20,
   GCC 13.2.0, CMake Release, default vector dispatch and CPU BEAGLE
   `615c85312953c7febffc0d79b213d060e5302412`. Match the recorded
   `source_inventory`, plan and program hashes. The baseline and final
   CLI SHA-256 prefixes are `508ee538754b` and `4a7102b0d20f`.
2. Bind eight physical cores. Set `OMP_NUM_THREADS=1` and
   `OPENBLAS_NUM_THREADS=1`. Replay each task's `order` and
   `warmup_pairs` sequentially. Run the following with `DIR` set to the
   case folder, `TYPE` and `MODEL` set to `dna` and `GTR+R4` or `aa` and
   `LG+R4`, and a fresh `ml` directory. Set `BIN` to the executable.
   The receipt's `cli_template` records the DNA form.

```sh
/usr/bin/time -v "$BIN" infer --species-tree "$DIR/species.nwk" \
  --gene-tree "$DIR/start.nwk" --mapping "$DIR/mapping.tsv" \
  --alignment "$DIR/alignment.fa" --datatype "$TYPE" --model "$MODEL" \
  --reconciliation DTLX --parameter-mode ml --threads 8 --seed 0 \
  --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off \
  --x-rate auto --max-evaluations "$CAP" --max-rounds 100000 \
  --max-wall-seconds "$WALL" --profile-timing ml/timing.json \
  --prefix ml/aioi --progress-log ml/progress.jsonl --progress-interval 10 \
  --freerate-scale-step off
```

Set `WALL` to 1,300 s for caps 350,000 and 655,360, 2,700 s for 2,400,000, 5,200
s for 8,800,000 and 11,200,000, and 3,600 s for the hour controls with cap 10¹².
Paired ML wrappers allowed 240 s more. Check for a feasible
[budget stop](../file_formats.md#inference-budgets) (exit 6), final verification
and the exact ledger before timing comparisons.

For the profiles compile
[root_eta_share.cpp](../../benchmarks/streamed_spr/root_eta_share.cpp) against
each matching static core and private search headers with the
[driver recipe](complex-root-20261225.md#reproduction), omitting the Apple
transition define on Linux. Run `rankA` or `rankB` as `PASS` in separate
directories. The default budget is 2,000,000. Set `ETA` to 0.35 for DNA or 0.45
for AA. Outer limits were 6,490 and 990 s.

```sh
/usr/bin/time -v "$PASS" "$DIR" "$TYPE" 6400 0 >full.tsv
/usr/bin/time -v "$PASS" "$DIR" "$TYPE" 900 0 "$ETA" 512 >prefix.tsv
```

Compare complete ordered TSV bytes, row counts and charges before using the
timings. The separate
[five-method regression](complex-checks-20261225.md#standing-five-method-comparison)
used small JC DNA inputs on macOS. These Linux runs compare aioi builds only.
