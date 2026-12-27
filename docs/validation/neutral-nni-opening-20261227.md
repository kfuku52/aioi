# Neutral NNI opening | 27 December 2026

**Keep the [patch](../../benchmarks/streamed_spr/neutral_nni_opening.patch) experimental.** At 32 tips and 768 LG sites the probe recovered two planted pairs missed by ordinary batching. All-root scores barely changed. A tight cap reduced the DNA score. No 10k or elite accuracy claim.

## Probe

Set `AIOI_BENCH_NEUTRAL_OPENING=1` to probe once after initial sequence and branch fits. Auto η probes only at the η=0 boundary.

Requires constant undated ML DTLX, GTR or LG R4 with positive fitted rates and weights, adaptive streaming SPR at radius zero, branch fitting, both batches requested, sequence seed off, 4–10,000 tips, ≤4,096 sites, one site block and native sharing from 1,000 tips. Excludes memory plans, automatic allowances, penalties, MAD, local MSC selection and conversion search.

Assign IDs by species or unordered child pair. On edge p–v of length ≤10⁻⁷ below a nonroot p, exchange a child of v with v’s sibling only for identical rooted species-labelled shapes. Close eligible edges on a copy. Abort for a sequence log likelihood shift >0.1. Group swaps with disjoint five-node neighborhoods. At zero the transition is identity, so regrouping the subtree products preserves other profiles in exact arithmetic. Use one immutable tree per group, undoing edits after branch scope exit.

Score all sites at lengths 0, .001, .003, .01, .03, .1 and .3. Check zero within 10⁻⁶. Prefer shorter lengths within 10⁻⁷. Require a heuristic margin >5 log units over zero, the rival neutral swap if any and reopening the original resolution. Greedily take disjoint winners by advantage over the original, breaking ties in postorder. Rebuild from the incumbent. Require a joint gain, then fit the four adjacent branches per winner in one ordinary sweep with centers held open.

Recheck both trees at frozen parameters with nonincremental BEAGLE (256 MiB nominal partial slab) and fresh DTL workers. Require reconciliation invariance and cold/live agreement within 10⁻⁷, with joint gain >10⁻⁶ both cold and on ordinary rescoring. Commit one `neutral-nni-opening` move with `nni_count` and length updates. Require room for worst-case charges plus node count. Stderr counts grid, fit and tree checks. Poll deadlines until commit. A single evaluation may overrun. Ordinary search and final verification continue.

## Reproduction

A uses 0.1.65-dev as supplied. C uses a fresh copy patched with finaltest.patch. D is the CMake 3.31.8 bin directory, BG BEAGLE `615c85312953c7febffc0d79b213d060e5302412`. Darwin arm64, AppleClang 21.

```sh
(cd experiment && git apply --check --whitespace=error-all ../finaltest.patch &&
 /usr/bin/patch -p1 -F0 -i ../finaltest.patch)
# SRC/OUT = base/A or experiment/C
"$D/cmake" -S "$SRC" -B "$OUT" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=20 \
 -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$D/cmake" --build "$OUT" --parallel 3
"$D/ctest" --test-dir "$OUT" --parallel 3 --output-on-failure
c++ -std=c++20 -O3 -DNDEBUG -Iexperiment/include experiment/benchmarks/streamed_spr/neutral_opening_check.cpp \
 C/libaioi_core.a C/lib/libhmsbeagle.1.dylib -Wl,-rpath,"$PWD/C/lib" -o auditC
./auditC && ./auditC dna && ./auditC aa
```

No fuzz, offsets or rejects. Git apply and reverse matched both copies byte for byte. Both application orders with the `lg_identity_only.patch` hunk for `nni.cpp` gave identical files. No Git history to check a8defb4b. Same 100 compiler warnings (mostly conversions and shadowing). Native CTest A 88/88 in 582.28 s, C 88/88 in 474.50 s, none skipped.

## ML inputs and commands

Use 4 blocks (16 tips, 384 sites) or 8 (32 tips, 1,536 DNA or 768 AA sites). Recursively bisect blocks with .2 stems. Block j has consecutive g indices 4j…4j+3 in `(((a:.04,b:.04):0,c:.04):.05,d:.04)`. Map to S indices 2j+(0,1,0,1) on a balanced species tree in index order. Reset Python 3.9.6 `random.Random(71)` per file. M(x,p) returns a random different letter if random()<p, else x. Use choice in ACGT or ARNDCQEGHILKMFPSTWYV order. Per site choose a root letter and generate all block roots left first with M at .18 per stem. Then for each block root u draw v=M(u,.05), w=M(v,.13) even for odd j. Emit independent M with .055 on (v,w,w,u) for even j or (v,v,v,u) for odd j.

```sh
"$BIN" infer --species-tree sp.nwk --gene-tree gene.nwk --alignment aln.fa --mapping map.tsv \
 --datatype "$TYPE" --model "$MODEL" --parameter-mode ml --reconciliation DTLX \
 --root-search "$ROOT" --x-rate "$X" --topology-moves spr --spr-radius 0 \
 --spr-staging radius4-adaptive --spr-batching on --nni-batching "$NNI" \
 --branch-optimization on --sequence-seed off --threads 8 --seed 0 --max-rounds "$ROUNDS" \
 --max-evaluations 1000000000000 --max-wall-seconds 3000 --dtl-parameters dtl.json \
 --free-rate-rates .2,.6,1.2,2 --free-rate-weights .25,.25,.25,.25 \
 --root-support off --traceback-mode off --profile-timing "$T" --prefix "$OUT"
```

Use dna/GTR+R4 or aa/LG+R4 with `{"duplication":0.14,"transfer":0.008,"loss":0.023}`. ROOT/X/NNI/ROUNDS are fixed/fixed:0.1/on/1 (round partial, exit 6) or all/auto/positive-start/100000 (exit 0). Equal ceilings, different work.

C has the flag set. J sums both log likelihoods. Opening gives count / charges / immediate ΔJ. RF compares returned trees, rooted/unrooted.

|Tips/model/root|Opening|Evaluations A/C|J A/C|ΔJ|RF|
|---|---|---|---|---:|---|
|16 GTR fixed|2 / 149 / 151.12|2854/4544|−3961.61247 / −3960.65188|+.96059|2/2|
|16 LG fixed|1 / 104 / 136.26|1939/3508|−7035.94537 / −7035.85236|+.09301|0/0|
|16 GTR all|2 / 149 / 151.12|62756/63043|both −3954.552552|+3.91e−7|0/0|
|16 LG all|1 / 104 / 136.26|57956/48198|both −7024.495415|+1.53e−9|2/0|
|32 LG fixed|2 / 168 / 705.54|2965/3210|−28920.37151 / −28191.07253|+729.299|4/4|
|32 GTR fixed|fitted zero rate|5008/5008|both −32023.12653|0|0/0|
|32 GTR variable|4 / 341 / 1300.91|4714/6912|−32080.68618 / −32079.70108|+.98509|2/2|

Both 32-tip LG runs scanned 60 NNIs and took the ordinary two-NNI batch before the cap, without SPR. C additionally recovered b,c in blocks 4 and 6 (4/4 vs 2/4). Reconciliation matched. Variable DNA (fixed) uses the same generator until 1,536 variable sites, skipping six constants. Both recovered 4/4.

Without adjacent fitting, variable DNA lost 37.85 and 16-tip LG lost .120. Fitting helped on all five triggering development inputs. Selection was in-sample.

All-root runs completed boundary and main without a positive restart. Full scans A/C were 4/4 DNA and 3/2 LG. LG A found no improving tested move. Others stopped on small continuous gain.

**Preliminary under concurrent load**, 16 tips fixed. After warmup use CA and AC. Median wall/CPU seconds (perf_counter and wait4) and peak MiB A→C were DNA 1.46/.440/14.7→1.57/.515/14.9, LG 4.52/.899/36.4→5.55/1.145/37.8. Median CPU rose 17% and 27%.

## Checks and limits

Rescored all 65 returns (56 round and 3 evaluation partials, 6 normal) in A with `evaluate --parameter-mode fixed --threads 1`, returned tree, D/T/L, fixed η, rates, weights and DNA frequencies/exchangeabilities. Maximum absolute error 3.64e−12. Each run gave 4 + species count notices on heuristics, traceback and detection. Both builds rejected adaptive R3 and fixed mode with explicit sequence seed (exit 3). Evaluate with 8 threads also exited 3.

Unset or 0 matched A on tree and trace bytes, model, scores, search, solver and work counters. Eleven bypass controls matched, including fixed parameters, DTL, distinct mappings, zero rates, 2 GiB and cap 2993. **At 2994 C lost 2.75** when evaluations ran out. A reached the round limit at 2854. DNA mapping offsets 0,1,1,0 gave a miss for 21 charges with unchanged tree and J. Offsets 0,0,0,1 admitted both alternatives (+.089 final J). Starting at 10⁻¹² cost one contraction check. Fixed repeats and serial DNA reproduced their results.

The audit freezes parameters and stops at NNI entry. Twelve tips gained 100.85 for 174 charges. Expiry at 3, 50 or 174 and mismatched cold input at 172 preserved the incumbent. Continuing after mismatch reproduced the baseline tree and scores for DNA/LG (+172/126 charges). Separate checks matched 28 grouped scores to isolated trees within 2.8e−11. A four-tip near-tie (+578.006 each) gave no nomination in either child order after 14 charges. Against ((A,B),C), (A,(B,C)) cost zero and (C,(B,A)) cost 7 at length zero, none at .04.

Native DNA/LG used 128 sites, four species and three groups. Charges include two cold checks.

|Tips|Eligible|Opened|Charges|Native partials|
|---|---|---|---|---|
|1032|243/239|163/168|12423/12932|8361/8674|
|4104 (172→684 blocks)|890/891|640/641|49518/50132|37507/38256|

At 4104 tips branch rescoring used 4/5 workers. Fresh J differed by ≤6e−11.

Parent follow-up covers a8defb4b, 10k truth, elite controls, timing and shared reporting.
