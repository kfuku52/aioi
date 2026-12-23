# Five SPR and root trials · Shirokane · 23 December 2026 JST

**Overlapping sequence and reconciliation cut wall time in all 22 zero-transfer SPR pairs with identical ordered scores.** Early NNI commitment changed two search outcomes. These standalone tests of `9faf7367` measure components only. End-to-end ML speed and convergence remain unmeasured.

Linux GCC 13.2 Release, `mjobs`, shared Xeon 6966P-C or EPYC 9654 nodes. Each task assigned the same eight physical cores to both arms. CSV `other` roughly estimates outside activity on those cores in busy-core equivalents, including setup. It cannot prove contention.

Tables give baseline / trial medians in seconds and **median paired trial ÷ baseline** separately for wall and process CPU (below 1 is faster). Peak RSS (GNU time `-f %M`) is the shared process maximum in GiB. Raw uses separate processes and reports median peaks in MiB.

Results cover 75 of 97 pairs (n), excluding `pair=0` warmups. Arm order alternated. All η pairs count, each in a fresh process with base first (`pair`) or trial first (`reverse`). Only T=0.1 has both orders per model.

## 1. [SPR overlap](../spr_balance-20261223.md) · [spl](spl-pairs.csv)

Both SPR probes use full X1 B DNA (1,536 sites, GTR+R4) and A protein (768 sites, LG+R4) alignments with 10,000 tips and 1,000 species. The 6h replays import only topology and lengths. All use default substitution coefficients, fixed D/L of 1.84687/1.1681 DNA or 2.20077/1.564 AA and η=T=0 except the +T control.

The baseline reconciles serially after sequence scoring. The trial starts R reconciliation and 8−R sequence workers, returning slots at a site block boundary. Times cover scoring and ranking without setup. Cores = CPU / wall.

|Tree|Prefix|R|n|Wall s|Wall ratio|CPU ratio|Cores|GiB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|DNA start|319,000|4|3|13.636/7.925|0.580|0.970|2.97/4.96|3.026|
|AA start|319,000|4|3|27.498/20.314|0.797|0.990|5.11/6.71|6.500|
|DNA 6h|319,000|4|3|13.818/7.852|0.581|0.975|3.08/5.28|3.010|
|DNA 6h|319,000|2|3|17.465/12.488|0.735|1.011|3.11/4.48|3.018|
|DNA 6h|200,000|3|2|11.005/7.038|0.639|0.984|3.58/5.51|3.000|

**Favor four reconciliation workers initially.** On 6h DNA, 5.76 s of serial reconciliation became a 1.48 s span overlapping sequence work. Two workers increased CPU slightly. Different hosts and prefix lengths preclude ranking splits directly.

## 2. [Fitted AA with zero edges](../spr_balance_zero-20261223.md) · [zfit](zfit-pairs.csv)

The probe preserved all four disjoint zero-length edges (three internal, one terminal). Cold checks rebuilt six candidates including all four zero targets (`max_abs` 1.02445e-08, tolerance 1e-7).

|Tree|Prefix|R|n|Wall s|Wall ratio|CPU ratio|Cores|GiB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|AA 6h|319,000|4|3|37.075/30.912|0.808|1.004|4.12/5.00|6.830|
|AA 6h|319,000|2|3|29.388/22.774|0.775|0.994|4.80/6.16|6.801|
|AA 6h|200,000|3|2|32.122/29.511|0.920|1.017|4.79/5.30|6.833|
|AA 6h (+T)|24,576|off|2|28.239/28.795|1.022|1.002|5.23/5.18|6.783|

**Allow isolated zero edges only, with at most one zero tip.** Both splits saved time at 319,000 placements. At 200,000 placements CPU rose and the excluded warmup was slower (wall ratio 1.168). The unchanged T=0.000001 control used no sharing. All 49,152 comparisons agreed despite wall ratios 0.900 and 1.145.

**4,228,000 + 2,314,000 = 6,542,000** ordered placements matched bit for bit at positive loss and zero transfer, including overlaps and repeats once per pair. Endpoints, components, corrections, objectives and ranks agreed. No rechecks or winners occurred. Prefixes cover at most 0.08% each of ~399.5 million placements and omit later cuts, refits and commits.

## 3. [SPR replay after fitting](../spr_revisit-20261223.md) · [rev](rev-pairs.csv)

The probe forced compact search on X1 subsets with fixed root and η=0. Each comparison had three completed pairs with its own baseline. Limits were 60 s, 60 rounds and 20 million evaluations per search. Peak RSS was 0.154 GiB. DNA tips × sites were 32×64 (P, M), 48×64 (Q) and 24×96 (Z, B). A used AA 24×32. P/Q force positive-transfer proposals, Z changes D/L at T=0, M uses native ML fitting and B/A fit branches only.

### Early NNI commitment

|Case|Wall s|Wall ratio|CPU ratio|Evals saved|Δ objective (trial − base)|RF between|RF to truth|
|---|---:|---:|---:|---:|---:|---:|---:|
|P|1.063/0.900|0.843|0.814|+27,917|-4.4917|8|10/12|
|Q|1.213/1.258|1.037|1.016|-10,599|-5.0355|4|10/6|
|M|0.897/0.864|0.967|1.000|0|0|0|8/8|
|Z|0.324/0.311|0.959|0.956|+1,680|0|0|4/4|

**Reject skipping the SPR tail after an improving NNI.** P and Q changed moves and lowered the objective in all six pairs despite a final full replay. Q improved unrooted RF to truth while using more evaluations. M and Z matched outcomes. Selected stress cases cannot establish frequency.

### Round-local reconciliation cache

|Case|Wall s|Wall ratio|CPU ratio|Hits|% of SPR replay|Invalidations|
|---|---:|---:|---:|---:|---:|---:|
|P|1.057/1.078|1.020|0.999|0|0.00%|1|
|B|0.413/0.394|0.952|0.973|3,330|99.46%|0|
|M|0.868/0.863|0.998|0.996|680|20.85%|0|
|Z|0.324/0.327|1.008|0.983|1,679|49.79%|1|
|A|1.226/1.241|1.000|0.985|5,093|99.47%|0|

**Defer this cache at 10,000 tips.** All 15 pairs matched scores, trees, moves, trace, stops and evaluation counts (RF 0). A had a near-flat wall ratio despite 99% hits. Rate changes invalidated entries in P and Z. Z hits required unchanged rates. The 32 MiB prefix holds 1,048,576 rows, at most 0.263% of a large replay.

## 4. [Adaptive η workers](../eta_workers-20261223.md) · [eta](eta-pairs.csv)

Both root passes exclude initial scoring and use a 2,000,000-trial cap, D=0.1, L=0.2 (0.5 at T=0.3) and initial η=0.35 DNA or 0.45 AA. On the original X1 trees the trial adds spare workers to 2–4 masked columns. Baseline uses one per column. Ref is d1+d2 wall within the root pass.

|X1|T|n|Wall s|Wall ratio|CPU ratio|Ref s|Ref ratio|GiB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|DNA|0.0001|1|195.456/194.191|0.994|1.040|46.09/32.32|0.701|2.149|
|DNA|0.01|1|106.711/87.662|0.821|1.004|28.73/12.33|0.429|2.144|
|DNA|0.1|2|103.965/91.016|0.875|1.002|28.48/15.98|0.561|2.142|
|DNA|0.3|1|111.367/102.615|0.921|1.002|29.59/21.14|0.715|2.142|
|AA|0.0001|1|109.797/95.813|0.873|0.996|26.36/14.60|0.554|2.018|
|AA|0.01|1|110.284/95.492|0.866|1.001|29.29/15.41|0.526|2.016|
|AA|0.1|2|216.977/195.874|0.902|1.002|49.12/34.51|0.705|2.024|
|AA|0.3|1|149.541/119.959|0.802|1.004|29.92/16.33|0.546|2.020|

All 10 pairs agreed exactly on **3,220,989 sampled scores**, **199,970 ordered rows** (19,997 per pass), masks, charges, η and winning edge 2. The common screen left 108 fits per arm across pairs. Skips were not exhaustively rescored.

**Favor sharing for latency.** Refinement and pass wall times fell in all 10 pairs (median ratios 0.565 and 0.873). Pass CPU ratio was 1.002. Unchanged d0 varied by up to 20.01 s within pairs. AA pass wall ratios at T=0.1 ranged from 0.832 to 0.972. Single pairs elsewhere limit precision.

## 5. [Reuse evicted raw join buffers](../root_buffers-20261223.md) · [raw](raw-pairs.csv)

Floored OG0000042 has 502 tips, 24 species and 1,503 DNA or 501 AA sites, T=0.1. With eight requested, ordinary screened `plain` used four workers. Diagnostic `fits8` funds all fits without screening. Compare allocation against reuse within each mode.

|Mode|Workers|n|Wall s|Wall ratio|CPU ratio|MiB|Charges/skips|SHA-256 prefix|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|plain DNA|4|5|11.304/10.883|0.962|0.969|247.66/247.92|23,687/2|`c32fa7b4`|
|plain AA|4|5|10.940/10.203|0.937|0.933|367.90/368.01|23,499/0|`d093344f`|
|fits8 DNA|8|2|5.796/6.212|1.066|0.992|275.53/275.54|14,708/0|`669d738f`|
|fits8 AA|8|2|5.961/5.477|0.924|0.944|395.89/395.54|14,490/0|`a570983c`|

All 1,001 ordered rows matched byte for byte per pair (14,014 measured comparisons). **Favor buffer reuse in plain mode.** All 10 plain pairs saved wall and CPU, though RSS rose in 9. `fits8` changes the work, so it cannot justify changing the default. Its DNA wall ratios were 0.948 and 1.183.

## Earlier production snapshots

[Rate audit](rate-audit.json) · [Partial RF](rf-partial.json)

Jobs 137001048 (candidate) and 137000964 (base) used distinct earlier builds. Independent DendroPy unrooted Robinson–Foulds (RF) distances against `truth.nwk` match candidate checkpoints by objective. All snapshots are partial.

|Candidate|RF at 1h/6h/latest|Moves|RF from 6h to latest|
|---|---|---|---:|
|DNA task 3|4/4/6|10/10/12|2|
|AA task 4|6/6/8|8/8/11|6|

Across round 11 from 1h to 6h, candidate DNA kept its topology but changed 234 branch lengths, substitution parameters and D/L (1.846967/1.168193 → 1.846928/1.168177), ruling out exact reuse. The latest base DNA state matched candidate 6h. AA was unchanged at 6h. Later RF rose as objectives improved across multiple moves. These data cannot isolate a single move's effect.

## Inventory and replay

[linux.json](linux.json) records probe IDs, builds, hosts, cores, hashes and exact `plan.cmds`. Task limits were 1,200 s for rev/etaw, 300 s for buf/raw and 2,800 s for spl/zfit (1,800 s for +T). **27 of 34 array tasks succeeded.** Four `buf` tasks failed before measurement on a build-script path and all succeeded as `raw`. Three `spl` tasks correctly rejected fitted AA (exit 1) and all succeeded as `zfit`. No timeouts or partial pairs.

In separate scratch copies of `9faf7367`, use `git checkout 016ea7d4 -- benchmarks/streamed_spr` and the linked `git apply` and build recipes. Both SPR schedules use `spr_balance.patch`. Recorded patch hashes differ because single-space context lines became blank in Git (rev 1, spl 2). Applied trees were verified identical. Match [inputs.sha256](inputs.sha256), including 6h states. Run commands in order under each limit with `runtime/probe` and, for raw, unpatched `runtime/plain`. Save raw's first stdout as `result/0.out`.
