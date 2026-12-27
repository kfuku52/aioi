# Native LG+R4 SPR rechecks

- `benchmarks/streamed_spr/lg_native_conflicts.patch`
- `docs/validation/lg-native-conflicts-20261227.md`

The standalone patch saved **6,864 whole sequence calls (41.16%)** at
equal J, tree and trace on a 4,096-tip ML prefix. The 10k panels start
positive and can benefit only if fitting creates zero edges. Their savings,
full ranked replay and any speedup remain unmeasured.

## Eligibility and proof

Supplied snapshot 0a83ea0f, production a8defb4b. No Git metadata or
production edits. Fixed BEAGLE counts from `positive_panel_recovery.patch`
cannot establish ML gains. Branch fitting disables `lg_identity_only.patch`
drops gated by `!can_refit && !keep_ranked && !rescore`. Adaptive batching
has `ZeroLengthSpr`. Its 64 MiB cap fits 419 patterns at 19,999 nodes.
768 would need 122,873,856 bytes.

Require the positive-transfer undated DTL stream (eta 0, >=511 DTL states,
default inside cache), LG+R4 sequence batch, branch optimization, unblocked
`aioi-native-double-shared`, finite incumbent and round-to-nearest.
Admission includes 4,096-10,000 tips, >=128 patterns, >=4 SPR workers and
no explicit memory plan. Broad batching needs one remaining charge per node.
Large-panel screening needs >=1,000,000.

For a midpoint of -inf, inspect the graft. Suppression can lengthen
the sister. Require exact zeros on the cut stem and target before and
after bisection. A positive subnormal can halve to zero. Missing lengths
default to 0.1. Zero edges are native identities even in zero-rate classes.
An empty mask intersection on a zero-edge component at a positive-weight
pattern forces zero likelihood in every class. Scaling preserves zeros.
Gaps impose no constraint. Inspect at most 64 nodes and 64 patterns.
A miss, underflow, scale fault, zero class, NaN or +inf alone never suffices.

Supply only the sequence term. Score -inf with unchanged reconciliation,
ties, ordinal, exploratory and refinement slots, batching and charges.
Retain floors until readout. Nonfinite floors (including explicit -inf)
and streamed replay force full nonfinite rechecks even with old proofs.
Fitted trees and ordinary replay keep their evaluations. No proof survives
a branch change. No finite bound changes.

## Verification

Disposable clean copies, fresh Release builds, CMake/CTest 3.31.8, Apple
Clang 21.0.0, macOS arm64, BEAGLE 615c85312953c7febffc0d79b213d060e5302412,
options below. Git apply, reverse checks and `patch -p1` passed.
Full native CTest passed 88/88 in all four builds, no skips. Clean took
1089.30 s, drafts 2529.30 and 3236.70 s, final 3647.35 s. Each build had
the same 100 compiler warnings. No errors or configure/CTest warnings.
All 51 final core and CLI objects matched the measured build bytewise.

### Matched native ML prefixes

Balanced trees, 4,096 genes and 256 species. Gene i maps to floor(i/16).
Edges below clades of eight are zero, others 0.075. For zero-based sites
j in 0..127, use gap if (i+j)%151=0, else residue index
`(j + (j%4 ? floor(i/8) : 0)) % 20` in `ARNDCQEGHILKMFPSTWYV`.
Use the flags below. All six exited 6 at the cap (partial).
Transfer was 0.008. The first fitted rate was zero. Model, scores, search,
260 warnings (4 general, 256 detection), reconciliation state hash and
bytewise tree and trace matched per pair.

| Charges | Eligible | -inf | Existing | Reused | Whole calls, clean / patch | Seconds, clean / patch |
|---|---:|---:|---:|---:|---:|---:|
| 110,000 | 0 | 0 | 0 | 0 | 15,064 / 15,064 | 177.47 / 143.17 |
| 113,000 | 8,259 | 6,864 | 0 | 6,864 | 16,678 / 9,814 | 161.67 / 193.68 |
| 85,000 adaptive | 23,897 | 2,144 | 2,144 | 0 | 9,924 / 9,924 | 123.99 / 120.36 |

Concurrent timings are preliminary. The patched 113k run took longer.
Under `spr_native_lg_`, `midpoints` counts eligible charged placements and
`neg_inf` counts negative infinities. Nonfinite results fall into `existing`,
`reused` (new proof), `required` or `fallback`. The last two were zero above.

At 110k only 5,259 charges remained for 8,191 nodes. No SPR batch ran.
Both plain pairs had J = -161857.06926638226 and 3,511 branch updates.
At 113k both had 16,464 topology candidates, two midpoint batches, zero
bound drops and 6,263 reconciliation evaluations. Native partials fell
1,169,912 to 1,080,596. Profiled tree solves (29,281 vs 28,757) and structured
solver counts vary with dynamic group scheduling and unmerged worker counts.

Adaptive J = -162413.5821030474, 7,847 neutral reuses per run. Denying the
first 8,191 x 128 mask allocation after midpoint scoring exposed exit 5
in the draft. The patch discarded partial masks, kept neutral ties and
fell back once. Retest gave 2,143 replacement proofs, 9,925 whole calls,
identical adaptive results and exit 6.

### Independent controls

- `spr_boundary` uses full native pruning on six independent 8,192-tip
  regrafts with and without a zero-rate class. Once suppression lengthens
  the N sister, `B=N|D` agrees with D. B/Z and a conflict through the
  target parent are impossible. Floor -1 saves two calls. A late
  mismatch and explicit -inf still cost two. Also checked zero observation
  weights, faults, tiny targets, positive and missing stems.
  Two 1e-200 edges gave -inf by underflow without a proof. Raising them
  to 1e-120 restored a finite score.
- A test clock stopped two 4,096-tip refit scans (caps 300k and 100M
  ranked) at the 32nd -inf in 47 scores. Whole calls were 8,012 with reuse,
  8,044 with forced scores. Tree, trace, J and 61,181 charges matched.
- Raising only 300k to 2,581,000 broke that match (77,520 vs 61,181
  charges). The finite bound skipped 16,325. At 340,228 generated
  including lookahead, both modes and builds matched J, tree, trace and
  77,521 charges. Reused 33 of 62 scored midpoints (8,063 to 8,030 calls).
  The ranked panel rechecked all 13,613 -inf results in 16,387 scores.
  Whole calls stayed at 21,643. Bound drops matched per mode.
- Direct 10k check with 768 distinct gapped patterns and one zero-rate class.
  Transfer filter kept 4/4. Old mask proof 0/4, new 1/4. Full native pruning
  in 32-pattern blocks confirmed impossible B/Z, finite B/D, impossible
  site-65 miss and mandatory join. A positive stem reopened B/Z. Blocking
  was oracle-only. No 10k ML timing on Mac.
- Direct 1,024-tip check across two source/rate settings. All 16,384 scores
  matched bitwise over 12,381 proof skips, 794 forced negative rechecks and
  49 positive-stem refits. Joint/sequence/reconciliation top 32/8/8 indices
  matched in order. Direct controls bypass search admission.

## Linux measurement

At copy root set PROD and BEAGLE to absolute clean production and pinned
source paths. Use Python with NumPy, one idle host and compiler. Run
`skew-aa/alignment.fa` and `mosaic-aa/alignment.fa`. Alternate run order.

```bash
set -eu
w=$(mktemp -d)
p=$PWD/benchmarks/streamed_spr/lg_native_conflicts.patch
cp -R "$PROD" "$w/src"
git -C "$w/src" apply --check "$p"
git -C "$w/src" apply "$p"
for b in base trial; do
  s=$PROD
  [ "$b" = base ] || s=$w/src
  cmake -S "$s" -B "$w/$b" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DFETCHCONTENT_FULLY_DISCONNECTED=ON
  cmake --build "$w/$b" --parallel 3
  ctest --test-dir "$w/$b" --output-on-failure
done
python3 benchmarks/streamed_spr/complex_10k.py --out "$w/in"
echo '{"duplication":0.14,"transfer":0.008,"loss":0.023}' > "$w/rates.json"
for f in skew-aa mosaic-aa; do
  d=$w/in/$f
  for b in base trial; do
    o=$w/$f.$b
    rc=0
    "$w/$b/aioi" infer --species-tree "$d/species.nwk" --gene-tree "$d/start.nwk" \
      --alignment "$d/alignment.fa" --mapping "$d/mapping.tsv" --datatype aa \
      --model LG+R4 --reconciliation DTL --dtl-mode undated --dtl-parameters "$w/rates.json" \
      --parameter-mode ml --branch-optimization on --sequence-seed off --threads 8 \
      --root-search fixed --topology-moves spr --nni-batching off --spr-staging off \
      --spr-batching off --max-rounds 1 --max-evaluations 2581000 --prefix "$o" \
      --profile-timing "$o.timing.json" >"$o.log" 2>&1 || rc=$?
    echo "$rc" >"$o.exit"
  done
done
echo "$w"
```

Repeat with `--spr-staging radius4-adaptive --spr-batching on`.
Match exit, stop, charges, native backend, model and scores in `.run.json`.
Use `cmp` on `.gene_tree.nwk` and `.search.jsonl`. Check admission, then
`phases.sequence_evaluate.calls`, `counters.native_partials` and new counters
in `.timing.json`. Keep failures and partials (6 = budget stop).
Equal caps guarantee neither equal work nor equal time.
