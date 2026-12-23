# Revisiting unrestricted SPR after a fit

23 December 2026 · isolated experiment · aioi 0.1.60-dev

**Do not adopt early NNI commitment as an equivalent optimization.** An improving NNI can lose to SPR in the same replay. In two forced X1 DNA cases, skipping the tail changed the final unrooted tree and reduced the final objective. Retaining a full scan before normal termination did not recover the baseline. The bounded reconciliation cache preserved the measured results. Its useful coverage at 10,000 genes is too small to recommend this representation for the original workload.

The supplied base was identified as main `9faf7367`. The snapshot has no Git metadata to independently resolve HEAD. Its unpatched `src/search/nni.cpp` SHA-256 was `4cdc00595046701f3dee332b03a304a2a167c8db256949754af3c448c0413a06`. Only disposable builds receive the patch. No CLI, model, shared status or five-method results were changed. This is a search-stage experiment under spec §§8.2–8.5, 12–13 and 15, with the integrated comparison reserved for the parent.

## Which work repeats

* The CLI's `dtlx_eta0_boundary` sets eta to zero, disables root eta profiling and gives this stage three quarters of the search evaluation ceiling (`src/cli/analysis.cpp` around 990–1014). D, T and L can still be fitted.
* In `src/search/nni.cpp` on the base, a round takes a const snapshot `current` (1212), checks roots when requested, calls `scan_nni()` (2247) and can accept an NNI group. Otherwise it reaches SPR (2340–2385), potentially local or staged. The label `spr_scan` alone does not establish the radius. When unrestricted compact ranking is admitted (1885–1905) the engine retains an NNI prefix, ordered rank prefixes and exploratory ordinals. It can refine individual trees including their roots and branches.
* With no winner, `fit()` and `all_branches()` update the incumbent (2564–2604). A larger continuous gain restarts search. A local adaptive stall broadens first. At the unrestricted plateau, even a small gain can change candidate rankings. The FreeRate tolerances are 0.03 adaptive and 0.001 otherwise, versus 1e-7 without FreeRate fitting.
* **NNI already comes first in the replay** (2604–2625). The fast path calls `scan_nni(&work, prefix)` at 4,096+ eligible taxa with adequate budget. The fallback loops over the saved prefix. Then `scan_spr(0,...,&work)` traverses the same source and ordered placements, with count and cursor checks. Both passes use the round snapshot for inherited lengths. Individually materialized trees occupy their old positions but may have different roots or fitted lengths. Numerical inputs can change between passes. Other `candidate_rescoring` paths can instead walk the retained list. Root checks can follow, then a wider rescue if still stalled, then commit.
* The supplied progress counts differ by 19,996, exactly 2 × (10,000 − 2), the rooted binary NNI count for unique leaves. That is consistent with the mixed compact replay. Neither label establishes equal DTL parameters or identical scored trees. At T=0 the optimized undated solver is triangular, which excludes `SprDtlNeighborhood::supports`. L=1.168 also rules out the zero-loss shortcut. The large sequence batch may still run alongside ordinary per-placement reconciliation. No 10k sweep or private log was used to infer a hit rate.

## Experiments

The same instrumented `search_joint` runs in all three modes. The observer admits compact ranking at small sizes and, for binary full-pattern R4 fixtures below 500 tips, admits the existing batched sequence and NNI replay scorers. It keeps the platform worker checks. Each pair uses the same admission, initial model, fitting callbacks, radius zero, eight candidate refinements, 30 branch iterations and budgets. The observer-free small-tree path is also checked on the conserved control. The timings cover this forced search stage. The default small-tree dispatch and full CLI pipeline were outside the timing comparison.

1. **early** finishes the actual mixed replay's NNI prefix, including fitted candidates. If an NNI beats the updated incumbent by the existing strict 1e-8 criterion, the trial omits only this round's remaining SPR replay. Root comparison, commit, refit and subsequent rounds are unchanged. The gate requires streamed NNI, a remaining round, room for the current full candidate count, an unexpired clock, no automatic allowance, no practical gain stop and no restart. This headroom is not a guarantee that another round fits. Ordinary budget stops stay partial. Every normally returning observed run must have completed an unrestricted replay in its last round. Visited candidates use the original comparison and tie rules. The final rescue and radius are unchanged.
2. **cache** stores only the ordinary undated reconciliation log likelihood and ascertainment correction. A round-local vector belongs to the same immutable rooted `current`, including ordered node IDs, leaf identities and topology. Each ordinal must also match both SPR endpoints. No row survives the round. A shared owner pins the immutable species, mapping, detection, origin and branch-exposure context across backend replacement. The key compares the bit patterns of D, T, L and eta. An independently allocated context conservatively misses even with identical contents. Only the native optimized, inside-reusing, conditioned tree-elimination backend with the default recipient policy, T=eta=0 and round-to-nearest is admitted. Explicit memory plans, panel, graft, parallel reconciliation and incompatible scorers fall through. Any key change discards the prefix. Fitted trees, nonfinite rows and uncached positions take the regular path. Sequence, prior, joint score, contender rechecks, ranking and logical evaluation charges are retained. The optional audit recomputes both fields exactly on each hit.
3. The cap is a prefix of at most 1,048,576 rows of 32 bytes here (32 MiB payload). A failed allocation leaves ordinary scoring active. At 399,526,802 placements this covers at most **0.263%** of one replay even with perfect validity. The vector can also be filled on rounds that never replay. An uncapped vector of this layout would require about 11.9 GiB. No such allocation was attempted.

## Workload and controls

Darwin 27.0.0 arm64, AppleClang 21.0.0.21000334, CMake 3.31.8, C++20 Release (`-O3 -DNDEBUG`), pinned CPU BEAGLE. Eight workers requested throughout the timing table. The engine reported up to eight for external inputs and four for S, which has four patterns. Individual kernels use fewer. Shared machine, no affinity or load isolation. Fresh sequence engine, estimator and undated backend for every run. One warmup pair per trial (pair 0), then four measured pairs alternating base/trial and trial/base. Each trial has its own baseline. No previous timings were reused.

Each run uses the real all-site GTR+R4 or LG+R4 likelihood on the selected alignment, complete detection, uniform origin, at-least-one ascertainment, eta fixed at 0 and starting (D,T,L) = (0.1,0,1.168). The original observation supplied no D, so 0.1 is a benchmark choice. Unless stated otherwise, the root is fixed, search starts from the induced start tree and performs the native initial FreeRate sequence fit, then only branch optimization between scans. For external inputs the first N postorder gene tips, their mapped species and first K alignment columns define each subset. Unary paths are suppressed with summed lengths. Truth is induced separately for evaluation only.

| Case | Input | Tips / species / sites | Control |
| --- | --- | --- | --- |
| S | built-in DNA | 8 / 6 / 4 | Conserved ties, no initial sequence fit, one real DTL proposal |
| B | X1 B DNA | 24 / 3 / 96 | Branch-only positive cache control |
| Z | X1 B DNA | 24 / 3 / 96 | One zero-transfer D/L change |
| P | X1 B DNA | 32 / 5 / 64 | One D/T/L change to positive transfer |
| M | X1 B DNA | 32 / 5 / 64 | Native alternating `ParameterEstimator::fit` at eta=0 |
| L | X1 B DNA | 36 / 5 / 128 | Second zero-transfer proposal |
| Q | X1 B DNA | 48 / 6 / 64 | Second positive-transfer proposal |
| R | X1 B DNA | 48 / 6 / 64 | Larger branch-only replay |
| C | same as R | 48 / 6 / 64 | Prefix limited to 1,024 rows |
| H | X1 B DNA | 32 / 5 / 64 | Radius-four adaptive expansion, batching and all roots |
| A | X1 A AA | 24 / 4 / 32 | LG+R4 branch-only control |

S, Z, P, L and Q are **forced sensitivity tests**. In pilot searches I looked for DTL settings with an uphill but nearly level incumbent and a changed NNI preference. On external subsets I varied T and L and bisected D against the first-fit reconciliation score. Neither truth nor elapsed time entered this selection. The frozen proposals in the replay commands and built-in fixture make one charged all-site trial at the first parameter callback and install it only for a gain above 1e-8. Incumbent gains were about 5.03e-8 on S and 1e-6 on the four external cases. Such changes need not be produced by the ML optimizer. They exercise a real replay and cannot estimate how often this situation occurs. The no-proposal and ML controls matter for that reason.

## Search outcomes

All 128 searches in the timing tables completed normally (16 comparisons × 4 pairs × 2 runs). All warmups also finished. Scores and counts repeated within each case and mode. A fresh sequence evaluation with incremental reuse off and a fresh undated backend with inside reuse off checked each final tree outside timing. Maximum observed absolute sequence or reconciliation discrepancy was zero (guard 1e-7). This cold check uses the same engine. Highest sampled process peak across measured runs was 205,045,760 bytes.

Actions are accepted NNI (N) or SPR (S) in order. RF is the raw symmetric difference of nontrivial unrooted bipartitions, counting each once. Ties count calls to the existing candidate retention comparison within 1e-8 of the running best, including refinements. Skipping a tail removes some comparisons. Full / prefix / tail counts completed unrestricted initial scans, completed mixed replay NNI prefixes and completed SPR replays respectively. F means `free-rate-small-continuous-gain`, N means `no-improving-tested-move`. Omitted trial rows duplicate the case baseline exactly on these fields.

| Case | Mode | Evaluations | Final objective | Actions | RF to truth | Ties | Full / prefix / tail | Stop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S | base | 1918 | -24.7099401484 | NN | – | 26 | 3 / 2 / 2 | N |
| S | early | 1812 | -24.7099401484 | NN | – | 20 | 3 / 2 / 1 | N |
| B | base | 51478 | -1348.4557334087 | NS | 4 | 0 | 3 / 2 / 2 | F |
| Z | base | 39249 | -1341.2235178309 | NN | 4 | 0 | 3 / 2 / 2 | F |
| Z | early | 37569 | -1341.2235178309 | NN | 4 | 0 | 3 / 2 / 1 | F |
| P | base | 151094 | -1247.5015920777 | NNNSSSSN | 10 | 0 | 11 / 4 / 4 | N |
| P | early | 123182 | -1251.9932991830 | NNNNSN | 12 | 0 | 8 / 4 / 3 | N |
| M | base | 81061 | -1187.0357567150 | NNNSNN | 8 | 11 | 8 / 1 / 1 | F |
| L | base | 63398 | -2507.6609379210 | NN | 4 | 0 | 3 / 2 / 2 | F |
| L | early | 59172 | -2507.6609379210 | NN | 4 | 0 | 3 / 2 / 1 | F |
| Q | base | 133341 | -1833.7768174805 | NNNSSS | 10 | 0 | 7 / 2 / 2 | F |
| Q | early | 143935 | -1838.8123302028 | NNNN | 6 | 0 | 6 / 3 / 2 | N |
| R | base | 195141 | -1836.7132553207 | NNNNS | 10 | 0 | 7 / 3 / 3 | N |
| C | base | 195141 | -1836.7132553207 | NNNNS | 10 | 0 | 7 / 3 / 3 | N |
| H | base | 41351 | -1253.6202634959 | NNNN | 6 | 1 | 2 / 1 / 1 | F |
| A | base | 62385 | -643.8715435456 | NSN | 6 | 0 | 5 / 3 / 3 | N |

* **Early NNI matched S, Z and L** on ordered accepted rooted topologies, final canonical tree with lengths, score components, stop and RF (between-run RF 0). They skipped one replay each, saving 106, 1,680 and 4,226 SPR placements respectively. The real prefix gains were 1.345616, 7.615187 and 4.604156. In B and M no prefix won and no work was skipped. M refitted to approximately (0.749994,0,0).
* **P and Q diverged in every pair.** The first three accepted moves were NNI. Next the trial accepted NNI where baseline took SPR. P gained 0.477015 in the prefix but finished 4.491707 lower (between-run RF 8). It skipped 3,238 placements and used 27,912 fewer evaluations overall. Q gained 0.832350 in the prefix but finished 5.035513 lower (RF 4). Despite skipping 7,844 placements Q used 10,594 more evaluations. RF to truth improved on Q while the objective fell. Neither speed nor RF is a substitute for the other checks.
* **Cache matched all nine controls** on score components, final D/T/L, canonical rooted tree with lengths, accepted topology sequence, stop, ties, evaluation counts and full engine trace. All 36 cache pairs had delta 0 and between-run RF 0. The equality check includes the ordered sequence of accepted rooted topologies, so identical final trees alone cannot hide a changed path.

### Reconciliation reuse

The denominator includes every charged SPR replay position, including individually fitted placements. Stores include initial passes with no replay. Invalidations below occurred once each on S, Z and P. Other rows expire at round end. Peak bytes measure vector payload only.

| Case | Stores | Invalidated rows | Hits / replayed SPR | Hit % | Fitted | Peak bytes |
| --- | --- | --- | --- | --- | --- | --- |
| S | 106 | 106 | 0 / 212 | 0.00 | 17 | 3392 |
| B | 5016 | 0 | 3330 / 3348 | 99.46 | 18 | 53760 |
| Z | 5040 | 1680 | 1679 / 3372 | 49.79 | 21 | 54144 |
| P | 12974 | 3238 | 0 / 12988 | 0.00 | 43 | 103872 |
| M | 25996 | 0 | 680 / 3262 | 20.85 | 7 | 104384 |
| R | 54920 | 0 | 23494 / 23532 | 99.84 | 38 | 251328 |
| C | 7168 | 0 | 3072 / 23532 | 13.05 | 38 | 32768 |
| H | 0 | 0 | 0 / 3238 | 0.00 | 11 | 0 |
| A | 8546 | 0 | 5093 / 5120 | 99.47 | 27 | 54848 |

B changed 34 incumbent branch coordinates across two replays and R changed 15 across three. All inherited positions hit in both. In Z the first 1,680 entries became stale even though T and eta stayed zero. The subsequent unchanged-rate replay supplied all 1,679 hits. In P and S moving to positive transfer invalidated the stored prefix and excluded later scans. M ended at zero loss. After 7 fitted exceptions, 2,575 inherited positions failed the finite-row condition and used ordinary recomputation. H used the small adaptive graft path and stored nothing. C only covered 13.05% of replay even at 48 tips.

## Timings

All durations below are **median wall / process CPU milliseconds** for `search_joint` or its SPR replay portion (tail), accumulated over rounds. Input, initial object creation, cold checks, RF computation and printing are outside the timers. Both sides include observation overhead. Each ratio is the median of the four within-pair trial/base ratios with min–max in parentheses. A ratio below one means less time on that metric. Ratios can differ from ratios of the marginal medians.

| Case | Trial | Base total | Trial total | Wall ratio (range) | CPU ratio (range) | Base tail | Trial tail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S | early | 8.75/9.74 | 8.10/8.91 | 0.924 (0.907–0.941) | 0.927 (0.910–0.953) | 1.28/1.45 | 0.49/0.57 |
| S | cache | 9.13/9.43 | 8.76/9.78 | 0.981 (0.933–1.182) | 1.037 (0.994–1.039) | 1.27/1.44 | 1.27/1.45 |
| B | early | 590.45/413.67 | 515.02/418.32 | 0.927 (0.783–1.031) | 1.006 (0.963–1.098) | 37.27/49.56 | 39.17/48.73 |
| B | cache | 590.23/389.58 | 631.30/379.09 | 1.061 (0.915–1.138) | 0.947 (0.899–1.011) | 36.14/41.79 | 18.62/26.63 |
| Z | early | 462.19/348.80 | 463.74/323.68 | 1.010 (0.855–1.121) | 0.931 (0.908–0.996) | 38.40/50.20 | 19.67/22.51 |
| Z | cache | 313.10/339.01 | 300.68/327.37 | 0.992 (0.696–1.070) | 0.983 (0.900–1.064) | 37.47/49.70 | 28.34/40.90 |
| P | early | 1571.09/1130.05 | 1084.16/903.55 | 0.669 (0.557–0.868) | 0.806 (0.753–0.814) | 127.27/150.73 | 87.23/112.94 |
| P | cache | 1412.80/1073.99 | 1293.41/1021.08 | 0.829 (0.616–1.302) | 0.978 (0.821–1.124) | 133.08/137.81 | 116.25/130.04 |
| M | early | 864.29/785.27 | 951.11/812.94 | 0.999 (0.948–1.368) | 1.003 (0.947–1.074) | 20.95/28.28 | 34.17/30.84 |
| M | cache | 644.27/700.51 | 611.66/671.96 | 0.950 (0.820–1.025) | 0.958 (0.899–1.024) | 16.07/23.94 | 12.82/18.89 |
| L | early | 966.00/810.50 | 949.44/742.66 | 0.937 (0.736–1.161) | 0.907 (0.856–0.942) | 114.24/144.03 | 57.49/69.17 |
| Q | early | 1451.53/1224.28 | 1367.94/1199.30 | 0.976 (0.736–1.175) | 0.980 (0.962–1.026) | 208.60/179.71 | 172.46/182.61 |
| R | cache | 1448.21/1404.14 | 1376.57/1295.94 | 0.931 (0.893–1.084) | 0.930 (0.816–1.003) | 181.20/231.59 | 57.51/109.99 |
| C | cache | 2210.09/1535.62 | 1877.67/1483.51 | 0.882 (0.763–0.930) | 0.976 (0.927–1.006) | 299.91/263.76 | 200.38/236.95 |
| H | cache | 550.44/373.77 | 555.38/347.16 | 0.978 (0.851–1.219) | 0.949 (0.920–0.969) | 22.49/25.41 | 31.50/26.94 |
| A | cache | 1789.53/1481.63 | 1695.62/1414.48 | 0.974 (0.812–1.105) | 0.945 (0.920–0.989) | 147.99/166.90 | 117.68/143.61 |

Selected phase medians in the same units follow. Initial columns include all non-replay scans of that kind across rounds. The fit timer covers the stall callback and its following branch pass. Initialization, shortlist refinement, rescue, root work and other branch passes are outside these phase columns.

| Case | Mode | Initial NNI | Initial SPR | Stall fit + branches | NNI replay | SPR replay |
| --- | --- | --- | --- | --- | --- | --- |
| Z | base | 23.00/5.04 | 70.33/74.13 | 11.09/6.72 | 7.70/4.24 | 38.40/50.20 |
| Z | early | 16.09/4.60 | 69.50/74.50 | 9.12/6.58 | 7.48/3.68 | 19.67/22.51 |
| P | base | 153.75/22.45 | 342.63/399.27 | 43.37/20.71 | 24.65/9.35 | 127.27/150.73 |
| P | early | 45.68/16.26 | 236.28/290.80 | 13.83/12.07 | 31.37/8.85 | 87.23/112.94 |
| M | base | 6.38/13.28 | 122.93/172.47 | 111.87/111.82 | 0.90/1.88 | 16.07/23.94 |
| M | cache | 6.67/13.02 | 124.40/172.02 | 111.29/111.21 | 0.83/1.75 | 12.82/18.89 |
| R | base | 55.37/16.62 | 512.34/561.22 | 6.65/6.65 | 23.58/8.02 | 181.20/231.59 |
| R | cache | 27.45/16.72 | 512.59/560.85 | 8.75/6.66 | 19.62/8.12 | 57.51/109.99 |

On R the paired SPR tail ratios were 0.312 wall and 0.460 CPU. Total ratios were 0.931 and 0.930, both with ranges crossing 1. Restricting the prefix in C left a tail CPU ratio of 0.910. Even B's 99.46% hit rate coincided with a total wall regression. In H there were zero hits yet the total CPU ratio was 0.949. These negative controls and the large differences between separately paired baselines show why small total shifts are inconclusive. Z and L saved replay CPU but wall ranges crossed 1. P's shorter search lost score. There is no measured 10k speedup.

## Reproduction

Use a Bash or Zsh script and absolute paths for the variables below. Use the supplied snapshot as the working directory. Set `CMAKE_BIN` to the CMake 3.31.8 bin directory, `BEAGLE` to the local immutable `beagle-lib-615c85312953c7febffc0d79b213d060e5302412` source and `INPUTS` to the directory containing the two X1 fixture directories. Use a fresh scratch directory outside the snapshot. No downloads or Python are needed by the probe.

```sh
export PATH="$CMAKE_BIN:$PATH"
test -d "$BEAGLE/libhmsbeagle" || exit 1
w=$(mktemp -d)
s="$w/work"
b="$w/build"
mkdir -p "$s/benchmarks/streamed_spr"
cp -R CMakeLists.txt cmake include src tests dependencies.lock.json "$s/"
cp benchmarks/streamed_spr/spr_revisit.{cpp,patch} "$s/benchmarks/streamed_spr/"
cd "$s" || exit 1
git apply --check --whitespace=error benchmarks/streamed_spr/spr_revisit.patch &&
git apply --whitespace=error benchmarks/streamed_spr/spr_revisit.patch || exit 1
printf '\nadd_executable(probe benchmarks/streamed_spr/spr_revisit.cpp)\ntarget_link_libraries(probe PRIVATE aioi_core)\n' >> CMakeLists.txt
cmake -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$b" -j3 --target probe
P="$b/probe"
"$P" --self-test
X="$INPUTS/large-x1-b-dna"
A="$INPUTS/large-x1-a-aa"
```

The following shell commands reproduce the timed cases in table order. For Linux, `timeout -k 5s 12m` can prefix each invocation of the binary for a process-wide backstop covering warmups, I/O and verification. Keep each worker setting fixed within a comparison.

```sh
measure_revisit() { "$P" --workers 8 --pairs 4 --seconds 30 "$@"; }
dna_revisit() { measure_revisit --data "$X" --truth "$@"; }
measure_revisit --fit switch                                                     # S
dna_revisit --tips 24 --sites 96                                                 # B
dna_revisit --tips 24 --sites 96 --proposal .028541149920201854 0 .01             # Z
dna_revisit --tips 32 --sites 64 --proposal .020136879424098877 .02 .01           # P
dna_revisit --tips 32 --sites 64 --fit ml                                        # M
dna_revisit --tips 36 --sites 128 --proposal .02406467228924157 0 .01 --trial early # L
dna_revisit --tips 48 --sites 64 --proposal .020769067970395558 .02 .01 --trial early # Q
dna_revisit --tips 48 --sites 64 --trial cache                                   # R
dna_revisit --tips 48 --sites 64 --trial cache --cap 1024                        # C
dna_revisit --tips 32 --sites 64 --adaptive --roots all --trial cache             # H
measure_revisit --data "$A" --type aa --truth --tips 24 --sites 32 --trial cache  # A
```

The input SHA-256 prefixes below identify the read-only files in order. Every external run uses `start.nwk` as its search seed.

| Directory | alignment.fa | mapping.tsv | species.nwk | start.nwk | truth.nwk |
| --- | --- | --- | --- | --- | --- |
| large-x1-b-dna | 9523d5e9c908f1ca | 9131c8c4d71b2683 | 493b1615d010c33d | 47562596fe1a3467 | 4eff39c985e2a32f |
| large-x1-a-aa | 683c599acc1b1ecb | 1b552933a276afca | 85f0bd5c32074792 | 9ef41aa2b9d5fa03 | 7df65145fb01e33c |

### CLI and output

* Use `--self-test` alone, `--fit switch` for S, or `--data DIR` with `--type dna|aa` (dna), `--tips N` and `--sites K` (0 or omitted keeps all), optional `--truth`, `--roots fixed|all` (fixed) and optional `--adaptive`. A subset needs at least four genes and two species. Use explicit small subsets for local runs.
* `--fit branches|ml` defaults to branches. With branches, `--proposal D T L` enables one explicit fit trial, each value in [0,20]. `--trial early|cache|both` defaults to both, each paired independently against base. `--audit` checks cache hits with extra live backend evaluations outside logical search accounting and is for correctness only.
* `--workers` 1–8 (8), `--pairs` 1–50 (2 measured after one warmup), `--cap` 0–1048576 (1048576 rows, 0 disables storage), `--eval` 1–4000000000 (20000000), `--rounds` 1–256 (60), `--seconds` 1–3600 (30 per search, cooperative wall limit). Matching ceilings can yield different work. The probe never retries a capped run with a smaller radius. A process-wide timeout can still interrupt a run before it prints a row.
* Each `run` prints seconds, stop and logical work, maximum reported scoring workers, actions, ties, completed passes, gains, skips and cache counters. `first_tail` is the evaluation counter just after the first completed prefix and `first_size` the planned SPR count. `saved` counts omitted positions only. `nni`, `spr`, `fit`, `prefix` and `tail` give wall seconds, CPU seconds and evaluations in that order. The line ends with D/T/L, components, final objective, cold error, process high-water RSS in bytes and RF to start and optionally truth. `compare` prints completeness, equality, trial minus base objective, between-run RF, ordered move equality, total evaluations saved and trial/base time ratios.
* Exit 0 means completed measurements or a passing self-test. An early divergence is a result (`same=0`), never an equivalence pass. Exit 1 signals a bad option or failed check. Exit 2 signals a partial comparison. For a bounded Linux full-input smoke run on a suitably provisioned host, use the following. An early stop before any replay gives no evidence on either trial. The 10k input may need substantially more time and memory for full evaluation and cold verification.

```sh
timeout -k 5s 300s "$P" --data "$X" --truth --type dna --fit ml --roots all \
  --workers 8 --trial both --pairs 1 --seconds 25 --rounds 32 --eval 4000000000
```

## Validation and next run

The patch passed `git apply --check --whitespace=error` and applied to a second clean source copy. Patched `include/` and `src/` matched the timed build byte-for-byte. Appending just the two target lines above, the fresh Release probe built and passed `--self-test` in 0.59 s wall. All nine targeted native CTests passed in 91.19 s total. The Debug ASan/UBSan build also passed the self-test in 9.67 s wall with no diagnostics. The complete project suite and optional reference oracles were outside this prototype.

The one-worker self-test compares S to the observer-free path and checks the winning prefix, score, move, RF, ties and required final replay. At 289 evaluations the early gate fell back and matched the partial baseline trace. A one-round ceiling also retained the tail and returned a budget stop. The variable-site eight-tip control made 49 branch updates before replay. It audited 93 hits with 13 fitted exceptions. A 31-row cap yielded 28 hits. Injected allocation failures produced zero hits and the baseline result. An interruption at 4,503 evaluations matched the baseline after 53 replay positions. Key tests separately reject mismatched endpoints, context owners and eta.

The extra live audits for B, Z, R and M recomputed 3,330, 1,679, 23,494 and 680 hits per trial respectively, with no mismatch. A one-second 96-tip deadline control exited 2. Both warmup runs and both measured runs stopped before replay. The measured base/cache runs took 1.039/1.007 s wall and 0.599/0.797 s CPU at 16,589/24,626 evaluations. They differed by 1.42e-7 in objective (RF 0). These partial, unequal-work results are excluded from the tables. The 289-evaluation CLI control returned 2 with identical results and an oversized cache request returned 1.

```sh
cmake --build "$b" -j3 --target aioi_cpu_budget_tests aioi_spr_stream_tests \
  aioi_spr_compatibility_tests aioi_recipient_nni_tests aioi_candidate_selection_tests \
  aioi_inside_reuse_tests aioi_rate_reuse_tests aioi_parallel_spr_reconciliation_tests \
  aioi_spr_dtl_neighborhood_tests
ctest --test-dir "$b" --output-on-failure -R '^(cpu_budget_correctness|spr_stream_correctness|spr_public_compatibility|recipient_nni_correctness|candidate_selection_correctness|inside_reuse_correctness|rate_reuse_correctness|parallel_spr_reconciliation|spr_dtl_neighborhood)$'
cmake -S . -B "$w/san" -DCMAKE_BUILD_TYPE=Debug -DAIOI_ENABLE_SANITIZERS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$w/san" -j3 --target probe
"$w/san/probe" --self-test
audit_revisit() { "$P" --workers 8 --pairs 1 --seconds 30 --data "$X" --truth --trial cache --audit "$@"; }
audit_revisit --tips 24 --sites 96
audit_revisit --tips 24 --sites 96 --proposal .028541149920201854 0 .01
audit_revisit --tips 48 --sites 64
audit_revisit --tips 32 --sites 64 --fit ml
# Expected nonzero exits, in order 2, 2, 1
"$P" --data "$X" --tips 96 --sites 128 --truth --trial cache --pairs 1 --seconds 1
"$P" --fit switch --eval 289 --pairs 1 --trial early --workers 1
"$P" --fit switch --cap 1048577
```

**Next run.** Keep baseline ordering for equivalent inference. If the parent evaluates the heuristic separately, include positive-transfer counterexamples and compare final scores and topology under matched budgets. On Linux first repeat the bounded scaled cases. Instrument the actual boundary round's D/T/L transitions and eligible fraction before considering further reuse. A bounded prefix alone cannot address a roughly 400-million-position sweep. Larger Linux measurements, production adoption and the standing five-method refresh on any integrated version remain with the parent.
