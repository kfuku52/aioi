# Paired SPR searches on 10,000 tips

26 December 2026 JST · [Linux receipt](weekend-spr-20261226.json) · [Implementation status](../implementation_status.md) · [Five-method comparison](../five_method_comparison.md)

**The combined DNA and LG changes preserved both normal ML endpoints.**
In array `137298548`, the build corresponding to `d3125649` used
**37.08% less wall time and 51.04% less CPU on X1-B DNA** and
**69.05% less wall time and 74.35% less CPU on X1-A LG** than the
pre-series build. Each result comes from one sequential pair. The DNA
pair ran on AMD, the LG pair on Intel. LG peak RSS fell from 15,818,908
to 7,525,980 KiB.

**Late LG subtree reuse (`dd9c01bd`) saved 19.89% wall and
17.42% CPU relative to `d3125649`** by median paired ratio in two LG
searches with opposite orders. There was no direct pre-series versus
`dd9c01bd` ML pair. The ratios cannot be chained. All 13 normal ML
pairs agreed on J, raw RF, tree, search summary, ordered trace, model
and reconciliation rates.

All Linux observations below used **historical aioi 0.1.62-dev** builds.
[Local verification](#local-release-checks) covers the later 0.1.65-dev
snapshot. This analysis adds no benchmark runs.

M1/M4/M6 and M7 build checks · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 6–9, 11–13, 15–16 · RQ-04–06, RQ-08–12, RQ-14, RQ-16–18, RQ-20–21.

## How to read the comparisons

Both [ungapped simulations](refine-linux-20261225.md#inputs-and-measurement)
have 10,000 genes in 1,000 species. All fits use undated DTLX. X1
represents topological discordance without identifying its cause.
J in nats adds the **sum of site log likelihoods** with pattern
multiplicities to the **log of the sum of reconciliation likelihoods**
over histories. The prior contribution is zero. A single best history
cannot replace the sum. Higher J is better within a case and model.

RF is raw unrooted Robinson–Foulds distance, the size of the symmetric
difference of nontrivial split sets. Lower is better. RF columns give
distance to truth first (`truth_rf`), then distance to the original
start (`start_rf`). Both inputs have truth. For empirical data without
truth only comparisons between observed outputs would apply.

* **A / B** always gives baseline then candidate. A is `runtime/plain`
  and B is `runtime/probe`. Read each process's `arm` with the executable
  in `first_commands` and check `order`. For example, `historypair.2`
  and `.4` ran BA and AB despite their AB and BA labels. `joined.8` ran
  AB despite its BA label. Output filenames also need not follow launch
  order. Task indices refer to the [array inventory](#builds-and-task-inventory).
* GNU time measured wall through exit, CPU as user plus system seconds
  and peak process RSS in KiB. Tables show arm medians and the **maximum**
  peak per arm over measured pairs. Parentheses in the order column mark
  the first **pair** of each four-pair task. Timing summaries exclude
  only those warm-ups. Separate single-pair tasks retain every pair,
  including reverse orders. No outliers were removed.
* Saved is 100 × (1 − median of within-pair B/A), computed before
  rounding. A negative value means B cost more. Wins count lower B wall
  times. The ratio of arm medians can differ from the paired median.
  Times use two decimals, rounded half up.
  Each pair shared one allocation. Load varied on shared hosts. Compare
  within pairs, never across independent hosts.

## Normal ML stops

All **26/26** unrestricted ML searches started from `start.nwk` without
an internal wall limit and returned exit 0 at
`free-rate-small-continuous-gain`. The rule checks a completed candidate
test and a continuous gain of at most 0.001 nat. This establishes a
stopping condition, with no guarantee of convergence or optimality.
No search reached the ceiling of 10¹² evaluations, 100,000 rounds or
82,000 s externally.

| Input | Sites / patterns | Start RF to truth | Returns | Rounds | Charges | J | RF truth / start |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| X1-B DNA GTR+R4 | 1,536 / 1,536 | 128 | 14/14 | 17 | 2,415,356,086 | -6647158.920293257 | 4 / 132 |
| X1-A AA LG+R4 | 768 / 768 | 122 | 12/12 | 22 | 2,816,357,933 | -4208431.180388484 | 16 / 138 |

Each rerun matched all three [earlier independent searches for its
input](handoff-endpoints-20261226.md) on J, both RF distances, charges,
stop reason and the hashes of the tree, ordered trace and model. The
last column below gives inclusive `spr_midpoint_scoring` time. It
overlaps other work.

| Task and case | Order | Wall s (saved) | CPU s (saved) | Peak KiB | SPR midpoint s |
| --- | --- | ---: | ---: | ---: | ---: |
| historypair.1 DNA | AB | 3,085.59 / 3,110.92 (-0.82%) | 11,591.23 / 11,747.46 (-1.35%) | 12,030,684 / 12,057,716 | 1,782.42 / 1,809.18 |
| historypair.2 LG | BA | 21,255.72 / 22,262.76 (-4.74%) | 83,377.19 / 90,190.54 (-8.17%) | 15,806,224 / 15,803,460 | 18,570.45 / 19,534.26 |
| historypair.3 DNA | BA | 3,153.92 / 3,317.61 (-5.19%) | 12,115.20 / 12,351.97 (-1.95%) | 12,008,628 / 12,029,508 | 1,819.77 / 1,907.44 |
| historypair.4 LG | AB | 18,596.92 / 18,905.17 (-1.66%) | 79,302.44 / 80,551.65 (-1.58%) | 15,758,508 / 15,747,848 | 16,468.58 / 16,685.51 |
| dnatop.1 DNA | AB | 3,132.44 / 1,874.63 (+40.15%) | 11,814.54 / 5,603.95 (+52.57%) | 12,075,196 / 11,980,020 | 1,791.89 / 547.64 |
| dnatop.2 DNA | BA | 3,272.81 / 2,041.66 (+37.62%) | 11,740.55 / 5,519.18 (+52.99%) | 12,063,444 / 11,967,248 | 1,889.57 / 619.83 |
| lgres.6 LG | AB | 19,043.96 / 6,162.78 (+67.64%) | 82,400.85 / 22,021.99 (+73.27%) | 15,800,548 / 7,510,884 | 16,881.73 / 4,057.05 |
| roundrep.5 DNA | AB | 3,495.26 / 3,549.79 (-1.56%) | 11,583.94 / 11,996.21 (-3.56%) | 12,063,456 / 12,047,740 | 2,023.44 / 2,088.96 |
| roundrep.6 DNA | BA | 3,738.82 / 3,759.27 (-0.55%) | 12,067.95 / 11,967.56 (+0.83%) | 12,034,392 / 12,028,316 | 2,222.18 / 2,237.59 |
| joined.7 DNA | BA | 5,155.87 / 3,244.19 (+37.08%) | 17,111.22 / 8,377.73 (+51.04%) | 12,030,192 / 11,961,936 | 3,044.37 / 1,112.87 |
| joined.8 LG | AB | 20,669.87 / 6,396.99 (+69.05%) | 87,885.93 / 22,539.90 (+74.35%) | 15,818,908 / 7,525,980 | 18,375.10 / 4,346.00 |
| both/clg.6 LG | BA | 7,740.68 / 6,023.16 (+22.19%) | 22,579.46 / 18,652.80 (+17.39%) | 7,529,380 / 7,528,768 | 5,302.00 / 3,552.11 |
| both/clg.7 LG | AB | 6,756.62 / 5,567.73 (+17.60%) | 22,722.65 / 18,756.44 (+17.45%) | 7,540,624 / 7,527,996 | 4,512.70 / 3,209.20 |

### What the repeated searches show

These five comparisons each have two normal pairs. Each row gives the
two arm medians and the median paired savings. The three single pairs
above stand alone.

| Tasks | Wall s A / B | Wall saved | CPU s A / B | CPU saved | Wall wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| historypair.1,3 DNA | 3,119.76 / 3,214.27 | -3.01% | 11,853.22 / 12,049.72 | -1.65% | 0/2 |
| historypair.2,4 LG | 19,926.32 / 20,583.97 | -3.20% | 81,339.82 / 85,371.10 | -4.87% | 0/2 |
| dnatop.1,2 DNA | 3,202.63 / 1,958.15 | +38.89% | 11,777.55 / 5,561.57 | +52.78% | 2/2 |
| roundrep.5,6 DNA | 3,617.04 / 3,654.53 | -1.05% | 11,825.95 / 11,981.89 | -1.36% | 0/2 |
| both/clg.6,7 LG | 7,248.65 / 5,795.45 | +19.89% | 22,651.06 / 18,704.62 | +17.42% | 2/2 |

* **Historical control.** A was pre-series production `9ca24a28`
  (now `47e77e3e`). B was the reconstructed earlier `two`, before
  worker synchronization and fitted model work. On 25–26 December
  `two` had appeared faster on LG on different hosts, 18,716.09 versus
  21,112.66 s for production. In these direct pairs **A used less wall
  and CPU in 4/4**. The pairs measure the two changes together.
  They give no estimate for synchronization alone.
* **DNA and LG.** [DNA panel reuse](dna-rescore-work-20261226.md)
  reduced wall and CPU in both orders. [Standalone LG screening](lg-rescore-work-20261226.md)
  saved 67.64% wall and 73.27% CPU in one pair. The [integrated version](lg-rescore-integrated-20261226.md)
  retained DNA reuse and guarded placements incident to isolated zero
  edges in LG. In `joined` the midpoint phase fell by 1,931.50 s on
  DNA and 14,029.10 s on LG. The DNA scorer reused 638,976
  scale blocks, up from 479,232. The LG early target count rose from
  1,581,135,804 to 2,766,553,714.
  These counters measure work inside the filter. Candidate charges stayed
  fixed.
* **Late LG.** [Nested subtree reuse](late-lg-clades-20261226.md)
  reduced LG wall and CPU in 2/2 normal searches. Peak RSS changed
  little. The larger wall reduction in `both/clg.6` coincided with
  lower other-core activity for B. CPU savings of 17.39% and 17.45%
  were similar in the two orders.
* **Round replay.** The separate [within-round trial](spr-round-replay-20261226.md)
  lost both DNA wall comparisons. The savings in its smaller fixed
  trial did not carry over to ML. It was not adopted.

## Replays with a fixed model and root

These one-round tests used either the saved ML endpoint (`final.nwk`)
or the original start. Branch optimization and budgets differ below.
Each shared J and RF applies to both arms, including any warm-ups.
The ceilings in seconds are internal / external. M and B denote million
and billion evaluations in the tables.

### Branch optimization on

All 18 tasks here used the terminal tree, its fitted parameters and
positive η. All 36 returns accepted zero topology moves. Only
**`dnatop.3` returned normally in both arms**, with
`no-improving-tested-move` after 804,318,135 evaluations. Those two
normal exits are fixed-endpoint results. The other 34 returns were
partial (exit 6).

| Case and cap | Pairs | Limits s | Stop | Actual charges per arm | J | RF truth / start |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| DNA 3.68M or 18.2M | 1 each | 6,000 / 6,300 | evaluations | 3,680,000 or 18,200,000 | -6647158.920293197 | 4 / 132 |
| LG 3.68M or 18.2M | 1 each | 6,000 / 6,300 | evaluations | 3,680,000 or 18,200,000 | -4208431.180386708 | 16 / 138 |
| DNA 500M | 6 | 25,200 / 25,500 | evaluations | 500,000,000 | -6647158.920293197 | 4 / 132 |
| LG 500M | 6 | 25,200 / 25,500 | rounds | 400,413,889 | -4208431.180386289 | 16 / 138 |
| DNA 1.1B | 1 | 12,800 / 13,100 | normal | 804,318,135 | -6647158.920293197 | 4 / 132 |
| LG 1.1B | 1 | 22,800 / 23,100 | rounds | 400,413,889 | -4208431.180386289 | 16 / 138 |

| Tasks and case | Order | Wall s (saved) | CPU s (saved) | Peak KiB | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: |
| histrank.1 DNA 3.68M | AB | 17.41 / 17.57 (-0.92%) | 33.29 / 36.03 (-8.23%) | 7,169,936 / 7,170,420 | 0/1 |
| histrank.2 DNA 18.2M | AB | 15.45 / 15.95 (-3.24%) | 46.84 / 47.08 (-0.51%) | 7,170,052 / 7,169,004 | 0/1 |
| histrank.3 LG 3.68M | BA | 43.93 / 41.06 (+6.53%) | 92.99 / 92.90 (+0.10%) | 15,057,940 / 15,056,092 | 1/1 |
| histrank.4 LG 18.2M | BA | 42.13 / 42.57 (-1.04%) | 104.96 / 106.66 (-1.62%) | 15,057,324 / 15,057,388 | 0/1 |
| dnares.1–2 DNA 500M | AB BA | 930.50 / 122.03 (+86.88%) | 4,347.21 / 445.21 (+89.76%) | 11,731,960 / 11,621,864 | 2/2 |
| lgres.1–2 LG 500M | AB BA | 4,675.21 / 524.91 (+88.77%) | 21,929.36 / 1,964.24 (+91.04%) | 15,463,412 / 7,136,460 | 2/2 |
| roundrep.1–2 DNA 500M | AB BA | 960.59 / 941.99 (+1.95%) | 4,373.48 / 4,326.36 (+1.08%) | 11,734,568 / 11,735,540 | 1/2 |
| roundrep.3–4 LG 500M | AB BA | 4,836.02 / 5,007.06 (-3.96%) | 22,225.12 / 22,690.09 (-2.63%) | 15,466,904 / 15,467,472 | 1/2 |
| joined.1–2 LG 500M | AB BA | 4,627.02 / 592.99 (+87.19%) | 21,140.70 / 1,933.03 (+90.86%) | 15,465,656 / 7,138,876 | 2/2 |
| joined.3–4 DNA 500M | AB BA | 966.72 / 112.15 (+88.39%) | 4,525.82 / 419.75 (+90.71%) | 11,735,764 / 11,619,604 | 2/2 |
| dnatop.3 DNA 1.1B | AB | 1,772.35 / 404.45 (+77.18%) | 7,297.10 / 1,079.07 (+85.21%) | 11,736,172 / 11,623,284 | 1/1 |
| joined.5 LG 1.1B | BA | 4,960.88 / 549.22 (+88.93%) | 22,983.37 / 1,929.48 (+91.60%) | 15,467,060 / 7,137,220 | 1/1 |

**LG stopped at `--max-rounds 1` with `evaluations = 400413889` under the 500M cap.**
Raising the evaluation ceiling to 1.1B in `joined.5` left the round
limit binding. The 500M DNA pairs exhausted the evaluation allowance.
The large fixed-work reductions in `dnares`, `lgres` and `joined` concern
these particular scans. For `roundrep` the two LG wall changes were
5.04% saved and 12.95% more used. The short `histrank` controls also
varied in sign.

### Matched wall ceilings

Both tasks again used the fitted endpoint with branches optimized and
a 500M cap. All **4/4** outputs were feasible partials (exit 6).
The 120 s DNA and 420 s LG limits had external timeouts of 420 and 720 s
respectively. Process wall includes in-flight work, verification and exit.

| Task and limit | Order | Wall s | CPU s | Peak KiB | Charges |
| --- | --- | ---: | ---: | ---: | ---: |
| dnares.4 DNA 120 s | AB | 125.05 / 123.86 | 503.13 / 436.00 | 11,692,784 / 11,618,724 | 51,663,974 / 500,000,000 |
| lgres.3 LG 420 s | BA | 426.23 / 426.11 | 1,937.72 / 1,598.10 | 15,457,136 / 7,136,740 | 32,210,912 / 330,770,912 |

DNA A stopped at the wall limit, B at the evaluation limit. A and B
made 5 and 104 branch updates. They matched at J = -6647158.920293197
and RF 4 / 132. Both LG arms stopped at the wall limit with 138 branch
updates, J = -4208431.180386708 and RF 16 / 138. More charged work
produced no J or RF gain in either pair. Equal ceilings did not equalize
consumed time, evaluations or search histories.

### Branch optimization off

All **94/94** processes here returned partial results (exit 6).
The 11 repeated tasks each supplied one warm-up and three measured pairs.
Three separate LG full-round tasks supplied one pair each. Only
`lgres.4` ran on AMD in this table. The rest ran on Intel.

| State | Cap and actual charges | Limits s | J | RF truth / start |
| --- | --- | ---: | ---: | ---: |
| DNA final, fitted η | 6,419,997 | 10,800 / 11,100 | -6647158.9202932585 | 4 / 132 |
| LG final, fitted η | 6,419,997 | 10,800 / 11,100 | -4208431.180388484 | 16 / 138 |
| DNA final, η zero and positive loss | 1,939,997 short or 6,419,997 | 10,800 / 11,100 | -6648076.69596678 | 4 / 132 |
| DNA start, η zero and positive loss | 6,419,997 | 2,400 / 2,640 | -6990942.630230613 | 126 / 2 |
| LG start, η zero and positive loss | 6,419,997 | 2,400 / 2,640 | -4368839.401830726 | 120 / 2 |
| LG start, full round | 410,000,000 cap, 399,533,855 actual | 10,000 / 10,500 | -4368839.401830726 | 120 / 2 |

| Tasks and case | Order | Wall s (saved) | CPU s (saved) | Peak KiB | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: |
| historypair.5 DNA final | (AB) BA AB BA | 10.10 / 9.93 (+1.39%) | 24.62 / 23.64 (+0.34%) | 6,826,908 / 6,828,976 | 2/3 |
| historypair.7 LG final | (BA) AB BA AB | 19.56 / 19.11 (-0.16%) | 51.89 / 52.11 (-0.66%) | 14,767,916 / 14,769,276 | 1/3 |
| dnaedge.3 DNA final | (AB) BA AB BA | 13.03 / 12.62 (+3.15%) | 39.72 / 37.18 (+7.50%) | 6,827,804 / 6,825,580 | 3/3 |
| lgres.4 LG final | (BA) AB BA AB | 43.71 / 38.62 (+11.64%) | 89.03 / 79.45 (+4.39%) | 14,769,992 / 14,769,536 | 3/3 |
| dnaedge.1 DNA η zero, short | (AB) BA AB BA | 15.87 / 11.24 (+27.47%) | 52.10 / 25.56 (+50.92%) | 11,202,568 / 11,201,288 | 3/3 |
| dnaedge.2 DNA η zero | (AB) BA AB BA | 11.20 / 10.44 (+6.43%) | 35.61 / 22.05 (+38.08%) | 11,203,452 / 11,203,296 | 3/3 |
| dnares.5 DNA start | (AB) BA AB BA | 19.64 / 12.69 (+36.58%) | 59.01 / 31.46 (+46.69%) | 11,222,184 / 11,222,572 | 3/3 |
| lgres.5 LG start | (AB) BA AB BA | 26.84 / 25.89 (+1.30%) | 74.75 / 74.89 (-0.19%) | 6,758,472 / 6,759,352 | 2/3 |
| joined.6 LG start | (AB) BA AB BA | 32.51 / 31.35 (-1.75%) | 79.80 / 80.10 (-0.63%) | 6,759,496 / 6,759,024 | 1/3 |
| both/clg.1 DNA start | (AB) BA AB BA | 12.93 / 13.27 (-4.56%) | 29.45 / 29.73 (+0.44%) | 11,220,256 / 11,221,648 | 1/3 |
| both/clg.2 LG start | (AB) BA AB BA | 30.68 / 25.97 (+13.23%) | 78.20 / 64.47 (+17.43%) | 6,757,604 / 6,756,696 | 3/3 |
| both/clg.3–5 LG start, full | AB BA AB | 688.01 / 384.57 (+42.53%) | 1,956.87 / 1,072.74 (+45.14%) | 6,780,540 / 6,782,728 | 3/3 |

The full LG round stopped at `max-rounds`. The 88 shorter runs stopped
at `max-evaluations`. Late LG reuse saved 42.53% wall and 45.14% CPU
on the full round and 13.23% and 17.43% on its short LG counterpart.
The short DNA control instead took 4.56% longer with a 0.44% CPU saving.
On the LG start `joined.6` lost two of three wall comparisons even though
the B wall median was lower. Small changes on these prefixes are noisy.

## Builds and task inventory

**54/54 tasks accounted for.** All 47 completed tasks returned
verified feasible outputs. Four tasks failed before inference and three
were cancelled manually. None went missing or timed out externally. Of 192
planned process slots, 160 yielded verified results, four exited 3,
three recorded only progress and 25 never started. Of the 160,
28 exited 0 (26 ML and two fixed) and 132 exited 6 (109 evaluation,
20 round and three wall stops). No failed or cancelled task contributes
a score or a timing pair.

| Series | Build / array | Tasks complete | Outputs / slots | Plan | Change | CLI A / B |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| historypair | 137286739 / 137286740 | 6/8 | 24/40 | `945120b28bd7` | `825c324f3212` | `e0afa350f0c9` / `f9019f6ef8ae` |
| histlate | 137286739 / 137289308 | 0/4 | 0/8 | `ec29c0ccdd87` | `825c324f3212` | `e0afa350f0c9` / `f9019f6ef8ae` |
| histrank | 137286739 / 137290584 | 4/4 | 8/8 | `9943129dcc75` | `825c324f3212` | `e0afa350f0c9` / `f9019f6ef8ae` |
| dnares | 137290600 / 137290601 | 4/5 | 14/22 | `f1f110c9fdcc` | `97f2e2d79d1f` | `e0afa350f0c9` / `3da841f6b783` |
| dnaedge | 137290600 / 137291572 | 3/3 | 24/24 | `70ad08beb98e` | `97f2e2d79d1f` | `e0afa350f0c9` / `3da841f6b783` |
| dnatop | 137290600 / 137292135 | 3/3 | 6/6 | `f81af1ef9aad` | `97f2e2d79d1f` | `e0afa350f0c9` / `3da841f6b783` |
| lgres | 137292061 / 137292063 | 6/6 | 24/24 | `9259428ce2a0` | `d1c5ce331747` | `e0afa350f0c9` / `94459ff6402b` |
| roundrep | 137290621 / 137290622 | 6/6 | 12/12 | `633cb10d2aea` | `2c98b6507d1c` | `e0afa350f0c9` / `02bbdb246240` |
| joined | 137298547 / 137298548 | 8/8 | 22/22 | `dd9c4de6652b` | `df5021adf6fc` | `e0afa350f0c9` / `f663481e5d75` |
| both/clg | 137303589 / 137303590 | 7/7 | 26/26 | `45d19dc4ee75` | `fb417f7abbdb` | `f663481e5d75` / `50c4236cf40a` |

Numbers after a series name identify the task within its array.
Plan, normalized change and CLI values are SHA-256 prefixes. `histlate`
used the same build as `historypair` and `histrank`. The receipt's `base`
is the build-time revision. `dated_lineage` maps each original label to
`current` at verification. The source, headers, tests, `CMakeLists.txt`
and trial patch directories were verified identical across each relabeling.
Repository metadata changed separately.

* Every series except `both/clg` used A = `9ca24a28` → `47e77e3e`
  (source hash `b10acaaadbbb`). Its CLI matches [25 December production](handoff-linux-20261225.md#builds-and-reproduction)
  `0e412dae`. For `historypair`, `histlate` and `histrank`, B matches
  historical `two`. Starting from that A, reverse [fitted model work](fitted-model-work-adoption-20261225.md)
  then [worker synchronization](handoff-worker-sync-adoption-20261225.md).
  This retains wide SPR certificates and positive-transfer η replay.
  The older independent base `50fe0158` was a different build.
* `dnares`, `dnaedge` and `dnatop` added [dna_rescore_work](../../benchmarks/streamed_spr/dna_rescore_work.patch),
  [adopted](dna-rescore-work-adoption-20261226.md) as `b83bdcee` → `f0c99fb1`.
  `lgres` added only [lg_rescore_work](../../benchmarks/streamed_spr/lg_rescore_work.patch).
  `roundrep` added only [spr_round_replay](../../benchmarks/streamed_spr/spr_round_replay.patch).
* `joined` added DNA reuse then [lg_rescore_integrated](../../benchmarks/streamed_spr/lg_rescore_integrated.patch).
  The [merged implementation](lg-rescore-integrated-adoption-20261226.md)
  is `4001ccfb` → `d3125649`. Its CLI became A in `both/clg` (source
  hash `5b3f6a42390c`). B there added [late_lg_clades](../../benchmarks/streamed_spr/late_lg_clades.patch),
  [adopted](late-lg-clades-adoption-20261226.md) as `f7490b23` → `dd9c01bd`.

### Failed and cancelled tasks

Each failure below attempted only the first arm of two. `histlate`
requested fixed parameters with optimized branches, SPR batching on,
`--nni-batching positive-start` and `--sequence-seed off`. The incompatible
options caused exit 3 before inference. The limits were 3,200 / 3,500 s.
`histrank.1–4` repeated the same cases with both kinds of batching off,
the sequence-seed option removed and the longer limits above.

| Job | Case and cap | First arm | Wall s | CPU s | Peak KiB |
| --- | --- | --- | ---: | ---: | ---: |
| 137289308.1 | DNA 3.68M | A | 0.38 | 0.37 | 164,144 |
| 137289308.2 | DNA 18.2M | A | 0.37 | 0.36 | 164,144 |
| 137289308.3 | LG 3.68M | B | 0.13 | 0.13 | 87,520 |
| 137289308.4 | LG 18.2M | B | 0.13 | 0.13 | 86,016 |

The other three tasks stopped manually during the first SPR scan with
no finite objective. Each planned eight processes at 10,800 / 11,100 s.
These are last progress observations. No final process time, CPU, J
or RF is assigned.

| Job | Task and cap | First arm | Charges | Elapsed s | Progress peak bytes |
| --- | --- | --- | ---: | ---: | ---: |
| 137286740.6 | historypair DNA 6,419,997 | A | 642,180 | 1,140.01 | 2,811,731,968 |
| 137286740.8 | historypair LG 6,419,997 | B | 141,127 | 840.01 | 6,617,227,264 |
| 137290601.3 | dnares DNA 1,939,997 | A | 143,866 | 210.00 | 2,789,597,184 |

`historypair.6` and `.8` applied the lossless endpoint rates to the
initial tree. `dnares.3` forced η = 0 with zero loss on the terminal
tree. The positive-loss `dnaedge.1–2` controls restored feasibility.
`dnaedge.3` retained the fitted η. Corrections and cancellations remain
separate entries.

## Reproduction and checks

The [Linux harness](handoff-linux-20261225.md#builds-and-reproduction)
used Shirokane, GCC 13.2 C++20 Release, default CPU dispatch, the
inherited include flag and BEAGLE 4.1.0 CPU double at
`615c85312953c7febffc0d79b213d060e5302412`. Each sequential pair used
eight scheduler-bound physical cores (`-pe def_slot 8 -binding linear:8`)
and eight aioi threads. Among the 47 completed tasks, `joined.7` and
`lgres.4` used AMD EPYC 9654, the other 45 Intel Xeon 6966P-C.
All completed tasks started on 26 December JST.

1. Verify the archive before extracting to empty scratch. Reject absolute
   paths, traversal, duplicate names, links and special files. Use Python
   3.12 tarfile's data filter. Check the 30 files against `input_inventory`
   in the [handoff receipt](handoff-linux-20261225.json). Join its lines
   in order with an LF after each and compare SHA-256 to `data`. Use
   `large-x1-b-dna` or `large-x1-a-aa`. Reserve `truth.nwk` for assessment.
2. Use clean copies of the measured sources, applying the named trial
   patches with `patch -p1 -F0` in the order above (`-R` for reversal).
   Configure each arm with the linked Linux build recipe. Place the CLIs
   in `runtime/plain` and `runtime/probe`. The [ML command](handoff-endpoints-20261226.md#lineage-and-command)
   uses `--parameter-mode ml --root-search all --x-rate auto`,
   unrestricted adaptive SPR, batching, seed 0, no sequence seed and
   `--freerate-scale-step off`. Root support and traceback are off.
3. For fixed runs use the exact `first_commands` arrays including
   FreeRate rates and weights, DNA exchangeabilities and frequencies.
   Set `--parameter-mode fixed --root-search fixed --max-rounds 1`,
   `--spr-radius 0 --spr-staging off --spr-batching off --nni-batching off`
   and the tabulated branch settings and ceilings. Use the earlier production
   ML Newick for `final.nwk` and check `replay`. Write the DTL files
   from the row's `rates` using Python `json.dumps` defaults on
   `duplication`, `transfer`, `loss` in that order followed by LF.
   Pass η separately through `--x-rate`.

| Input state | Rate file | Duplication | Transfer | Loss | η |
| --- | --- | ---: | ---: | ---: | ---: |
| DNA final | `final.json` | 0.8182647259525384 | 0 | 0 | 0.49543538672229614 |
| LG final | `final.json` | 0.8182634200606472 | 0 | 0 | 0.5456547078172163 |
| DNA final, positive loss | `dna-ml.json` | 1.8469665432908 | 0 | 1.168193297651436 | 0 |
| DNA start | `dna.json` | 1.84687 | 0 | 1.1681 | 0 |
| LG start | `aa.json` | 2.20077 | 0 | 1.564 | 0 |

For each arm in record order, use a fresh working directory containing
the inputs, replay files and executables. Set the shell arguments to the
corresponding command array including the executable. LIMIT is
`external_limit_s`. Keep each outcome, including exit 6.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir result
timeout "$LIMIT" env time -f '%e %U %S %M' -o result/time "$@"
```

### Evidence audit

The Linux audit rechecked uploads against their hashes, verified task
archives and members, and matched stdout to the returned run records. The compact
sanitized [receipt](weekend-spr-20261226.json) is unchanged.

| Item | SHA-256 |
| --- | --- |
| Receipt, 412,222 bytes | `2ab58ab2626aad1986ad729c7070166adcedc8827c91f038f68a0089bf8e57b0` |
| Input archive | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| Ordered inventory | `2120d1def46b6a8b52377736a9bd2e0bfd1da9be22c1fef72b44f9c368ebc538` |
| Earlier six-case hour plan | `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` |

Local checks matched all four digests, 30/30 files, all six input
dimensions, pattern counts and start RFs (DendroPy 5.0.8), both
terminal tree and DTL file hashes, and all 21 specification files.
Scratch reconstruction followed the [reverse patch order](weekend-handoff-20261226.md#builds)
through the three SPR adoptions. All ten adopted file hashes and six
distinct normalized changes matched using [sorted unified diffs](refine-linux-20261225.md#build-and-run)
with the null device for an absent side. The 16 production and 13
`two` file digests matched the 25 December inventory. Restoring just
the CMake project version from 0.1.65 to 0.1.62 in the in-memory
reconstructions reproduced both [interim 133-file inventories](weekend-first-20261226.json),
`72e04162086e` before the series and `37ac8376ad14` after late LG.
The build trees for local testing used the supplied version unchanged.

Recalculation from the records matched **141/141** task summaries,
including median peaks, ratios and wins. For each task split `records` into adjacent
pairs and index by `arm`. Use every row for science checks. Drop the
first pair from timing only when `warmup_pairs` is 1. This gives **69
measured and 11 warm-up pairs**.

* `diff` compares scores, search summary, tree, ordered trace, model
  and rates across all rows including warm-ups. `differences` separately compares digests
  of the raw score, search, model and reconciliation-state sections.
  Both lists were empty for **45/47** completed tasks, covering all
  **78/78** equal-work pairs including warm-ups.
* Only the two wall controls differed. `dnares.4` differed in search
  summary and trace, `lgres.3` in search summary alone. Only the raw
  search digest differed in each. Within all 80 pairs, J, both RFs,
  scores, model, rates and tree hash agreed. All 160 final reconciliation
  differences were zero against a 10⁻⁶ tolerance.

## Local Release checks

Fresh scratch builds used the supplied `3c809607` snapshot, macOS
27.3.1 arm64, AppleClang 21.0.0, CMake and CTest 3.31.8, and the same
pinned CPU BEAGLE source. `aioi --version` reported **0.1.65-dev**,
`commit=unversioned`, schema 0.1.0 and spec 0.3.0. The revision label
comes from the supplied snapshot. The development interpreter was Python
3.12.16 with NumPy 2.5.4, SciPy 1.18.1 and jsonschema 4.26.0.

Use an empty BUILD per row. For REF on, pass `-DPython3_EXECUTABLE="$PY"`
through `"$@"`. BENCH adds correctness tests. It defaults to OFF.
The suites overlapped, so elapsed test times serve only as run records.

```sh
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS="$BENCH" \
  -DAIOI_ENABLE_REFERENCE_TESTS="$REF" "$@"
cmake --build "$BUILD" --parallel 4
"$BUILD/aioi" --version
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure
```

| BENCH | REF | Passed / run | Reference subset | Failed / timed out / skipped | Exit | Elapsed s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| OFF | OFF | 86/86 | — | 0 / 0 / 0 | 0 | 168.24 |
| OFF | ON | 106/106 | 20/20 | 0 / 0 / 0 | 0 | 364.94 |
| ON | OFF | 91/91 | — | 0 / 0 / 0 | 0 | 368.43 |
| ON | ON | 116/116 | 25/25 | 0 / 0 / 0 | 0 | 395.73 |

Each build emitted 100 compiler warnings, including 51 signedness
conversions and 23 shadowed names. CTest logged one CMP0054 developer
warning per default suite and two per expanded suite. The Linux-only
[GNU time integration subtest](../../benchmarks/generax/fair_aa_linux_tests.py)
skipped once in each reference suite on macOS. No entire CTest skipped.

Each reference suite checked 4,280 exact X1 cases. Maximum absolute
errors were 1.42 × 10⁻¹⁴ for the AA reference and 1.88 × 10⁻⁹ across
15 fixed FreeRate cases. The FreeRate checks also covered nine invalid
cases and two ML fits, both with zero replay error.

## Earlier checkpoints and limits

The [standalone LG trial](lg-rescore-work-20261226.md#outstanding-reference-checks)
passed 37/37 focused native tests but only 2/4 supplementary references
(CTest exit 8). The AA and FreeRate checks failed importing `jsonschema`.
Both passed in the [integrated checks](lg-rescore-integrated-adoption-20261226.md#local-verification).
The [DNA adoption](dna-rescore-work-adoption-20261226.md#local-checks)
passed 32/32 Release and 32/32 sanitizer checks plus 4/4 references.
[Integrated LG](lg-rescore-integrated-adoption-20261226.md#local-verification)
and [late LG](late-lg-clades-adoption-20261226.md#local-verification)
each passed 41/41 focused native, 5/5 reference and 5/5 SPR sanitizer
tests. The [later integration](sparse-conflict-rescue-adoption-20261226.md#local-verification)
passed 52/52 focused native, 5/5 reference and 24/24 sanitizer checks.
See also the [FreeRate](weekend-fit-20261226.md#local-release-checks)
and [handoff](weekend-handoff-20261226.md#local-release-checks) checkpoints.

The [interim 0.1.62-dev audit](weekend-first-20261226.md#freerate-fit-limits)
at `45a1a85e` → `5899efb9` found **two independent LG+R4 failures**.
Uniformization minus fitted score was −1.531 × 10⁻⁶ nat on Mosaic AA
and −1.205 × 10⁻⁶ on Skew AA against a 10⁻⁷ threshold. The ungapped
X1-A check was within tolerance. Identical paired outputs and a zero
reconciliation difference do not test this sequence error. The
[experimental matrix change](protein-transition-speed-20261226.md#independent-fixed-tree-checks)
passed those cases. Fresh independent verification of later production
code remains separate.

The [interim five-method regression](weekend-first-20261226.md#installed-five-method-regression)
completed 112/112 JC DNA fits each for GeneRax 2.1.3 DL and DTL and aioi
DL, DTL and DTLX with a 60 s external ceiling, zero missing, failed,
partial or timed-out fits. The [standing comparison](../five_method_comparison.md)
has its own cohort. These two simulations establish neither broader
biological accuracy nor a speed ranking against GeneRax. Newer Linux
builds and final five-method validation require separate evidence.
