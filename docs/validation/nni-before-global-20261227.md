# NNI refinement before unrestricted SPR

27 December 2026 JST · aioi 0.1.65-dev · supplied snapshot `bedaff30` · supplied production label `70622e07`

**Keep this [standalone patch](../../benchmarks/streamed_spr/nni_before_global.patch) experimental.** At normal termination on a 4,096-tip trigger, the trial completed four wide scans instead of six and used **28.43% fewer evaluations**. It lost 0.00101678 in the joint objective. Rooted and unrooted RF were both 2, with both distinguishing edges of length zero. The mandatory final pass did not restore equivalence. At an earlier 14-round cap the topology matched and the trial scored slightly higher. The first deferral had displaced a better SPR.

The motivating 16 NNI and one SPR outcomes after 17 complete scans in four 10,000-gene runs come from the supplied audit. An action after a scan cannot identify its winning rank before mixed refinement, a refit or rescue. No historical timings enter the comparisons. This is an M4/M6 search trial under [specification 0.3.0](../../AIOI_SPEC.md) §§8.2–8.5, 12–13 and 15, especially RQ-09, RQ-10, RQ-12 and RQ-16–18. The X1 model and likelihood kernels are unchanged.

## Decision and safeguards

* The unmodified search already scans all NNIs before SPR. After `spr-broaden`, reuse that ordered, all-site scan and the incumbent root search. Run the ordinary refinement on the NNI prefix alone. It selects the joint top K, up to four each by sequence and reconciliation, and four spaced proposals with duplicate indices removed. This is a full NNI scan with bounded refinement. It does not optimize all edges on every neighbor.
* Require large adaptive FreeRate SPR with streaming, greedy SPR batching, full-pattern binary DNA or protein R4, 4,096–10,000 taxa, a finite incumbent, no winning root, K from 1 to 8 and no explicit memory plan. Existing adaptive eligibility excludes a positive radius, disabled branch fitting, MAD and local MSC. Bypass the probe on automatic round allowances, positive restart controls and practical gain stops. Require at least three rounds including this one and at least twice the squared node count in remaining evaluations after NNI scoring. For 4,096 tips that is 134,184,962. This guard leaves room for large cursors but cannot guarantee completion under new fits or deadlines.
* Fit temporary copies under the current rate generation. Recompute each selected tree with the ordinary joint evaluator before root refinement and two changed-edge passes. A prospective winner gets another charged joint check. Disagreement above 10⁻⁷ or a nonfinite check is a numerical error. A deferral needs a verified gain strictly above 10⁻⁸. Ordinary budget polls and best-so-far handling remain active. No resets of the search clock, fitting cadence or evaluation budget.
* A miss leaves the ranked NNI moves, lengths and ordinals available to the original mixed ranking and replay. A hit commits one NNI, refits as usual and restarts locally at radius four. Only one local round can intervene. Its improvement, including a batch, also forces the following round wide. Another deferral requires a completed unrestricted neighborhood first. A deferral never increments the full count. Normal stall termination still goes through unrestricted SPR and the usual plateau rescoring, root checks and rescue when applicable. This certifies completion of the prescribed heuristic pass only.
* In the search trace, subtract the evaluation at `nni-before-global` from the one at `spr-deferred` or `nni-before-global-miss` for incremental probe charges. A start with neither end marker and a budget stop is interrupted work. The existing `nni` action records the committed objective. Count actual completed neighborhoods separately. Neither a request to broaden nor a deferral measures net scans saved.

## Native comparison

A is the supplied source and B applies only the patch. J is sequence log likelihood plus log summed reconciliation likelihood with zero parameter prior. The experiment calls `search_joint` directly with fresh likelihood objects. Both use the real GTR+R4 and undated likelihoods. The sequence-fit callback holds the specified substitution parameters fixed, as in the native medium shortlist test. There is no DTL refit. This isolates adaptive topology and branch work from ML parameter estimation. A separate CLI control below exercises ML.

Use the setup in the patched `adaptive_nni(4096,1)` test for both source trees. In a separate driver use its tree, model and options through the call to `search_joint`. Replace the test clock with the indicated budget. Save the returned trace, `canonical_newick(result.tree)`, result fields and `TimingSession(true)` counters. Recheck with the test's new nonincremental sequence engine and new DTL backend. A driver exit of zero requires a fresh joint score within 10⁻⁷. Search budget exhaustion is recorded separately. For timing, link the same driver with each build's `libaioi_core.a` and `lib/libhmsbeagle.1.dylib` using Apple `c++ -O3 -DNDEBUG -std=gnu++20` and the matching include and runtime library paths.

* Recursively bisect the integer intervals [0,4096) and [0,512) at the floor midpoint. Label tips `g` followed by the decimal index. All nonroot gene edges start at 0.01. Map gene i to species floor(i/8). Use complete detection, crown origin, D = 0.8, T = L = η = 0.
* Eight sites per gene. For the first eight genes draw `std::mt19937(1)` in gene-major order, one output modulo four per site into ACGT. For all others use the index `(i >> (3+j)) % 4` for zero-based site j. Use default GTR+R4 parameters. Set radius zero, adaptive expansion and SPR batching on, NNI batching off, fixed root, four scoring workers, K = 8, four branch iterations. Other settings use snapshot defaults.
* The principal comparison allows 14 rounds, 500,000,000 evaluations and 500 wall seconds per search. All six runs including warm-ups stopped at the round cap. These are verified partials. The arms share ceilings and completed rounds. They consume different work.

| Trigger measurement | A | B |
|---|---:|---:|
| Completed wide scans | 3 | 2 |
| NNI probes / deferrals | 0 / 0 | 2 / 2 |
| Additional probe evaluations | 0 | 299 + 265 |
| Charged evaluations | 202,680,529 | 135,620,929 |
| Topology candidates | 202,208,525 | 135,149,077 |
| NNI cursor visits | 114,632 | 114,632 |
| SPR cursor visits | 402,929,016 | 268,924,524 |
| Accepted moves / SPR moves | 14 / 7 | 14 / 7 |
| Branch updates | 20,351 | 20,353 |
| Sequence log likelihood | −2172.288513649244 | −2172.288500668034 |
| Reconciliation log likelihood | −8559.624251202109 | −8559.624251202109 |
| Joint objective | −10731.912764851353 | −10731.912751870143 |

A wide cursor here covers about 66.95 million placements. Lookahead and scoring cursors can both visit a placement. The net reduction was 67,059,448 topology candidates and 67,059,600 charges, including changes to later local work. Both arms reached −10732.995199190809 at charge 1,049,645. A accepted SPR at 68,003,238 for −10732.992719869537. B accepted NNI at 1,058,132 for −10732.994300136234. B then accepted one local NNI, broadened at 1,220,437 and accepted SPR at 68,174,029. This demonstrates renewed access to SPR without establishing that it was the original placement. At round 14 the joint delta B − A was +0.00001298121. The maximum absolute length difference on matching rooted edges was 0.0189291. No generating truth was assumed for this fixture.

**Preliminary concurrent timings.** Independent processes on a shared Mac, no affinity or load isolation. One A then B warm-up pair was excluded from ratios. Two measured pairs ran sequentially within each pair in opposite orders. Other jobs overlapped. Python measured launch through `wait4` using the monotonic clock, child user plus system seconds and Darwin peak bytes divided by 2²⁰. Warm-up seconds cover the search clock only. All three runs per arm reproduced the same within-arm tree bytes, trace, reported work, scores and stop. No driver failures or stderr output in the measured pairs.

| Pair | Wall s A / B | CPU s A / B | Peak MiB A / B |
|---|---|---|---|
| Warm AB, search only | 135.16 / 93.16 | unmeasured | unmeasured |
| BA | 165.62 / 81.89 | 70.73 / 51.03 | 293.75 / 292.59 |
| AB | 127.12 / 117.93 | 71.35 / 53.78 | 296.73 / 276.16 |

The median of the two paired changes, 100 × (B/A − 1), was −28.89% wall, −26.24% CPU and −3.66% peak RSS. Wall reductions ranged from 7.23% to 50.56%. Two pairs cannot resolve host noise. The more reliable result is the work count.

## Extending the same trigger to a normal stop

The slight score advantage at round 14 **reversed**. With 48 rounds, two billion evaluations and 900 wall seconds available, both traces reproduced the entire earlier trajectory up to the 14-round budget marker. Both stopped normally in round 22 with `free-rate-small-continuous-gain`. B made three deferrals and one miss, spent 1,009 extra probe charges (299, 265, 223, 222) and completed two fewer wide scans net.

| One extended pair, B then A | A | B |
|---|---:|---:|
| Full neighborhoods / stall rescues | 6 / 11 | 4 / 11 |
| Accepted moves / SPR moves | 20 / 9 | 21 / 9 |
| Topology candidates | 403,681,229 | 269,676,815 |
| Charged evaluations | 471,539,999 | 337,498,828 |
| Final sequence log likelihood | −2172.243552124023 | −2172.244568900241 |
| Final J | −10731.867803326131 | −10731.868820102351 |
| Wall s / CPU s / peak MiB | 263.06 / 159.88 / 285.36 | 260.55 / 131.21 / 291.70 |

B used 28.43% fewer charges and 17.93% less CPU. Wall differed by just 0.95% in this single shared-host comparison. After B's last `spr-broaden` at 203,330,875 the probe missed, branch fitting ended at 270,341,080 and replay plus rescue ended at 337,498,828. A's corresponding counts were 337,373,230, 404,382,838 and 471,539,999. Each arm visited 188,324 NNI positions, 22 scans of 8,188 and the final replay. Both therefore retained the full final check despite earlier changes in order.

The endpoint lost 0.00101677622 in J entirely on sequence likelihood. Reconciliation remained −8559.624251202109. Rooted and unrooted RF were both 2. The differing rooted clades were {g2, g7} in A and {g0, g2, g4, g5} in B. Both distinguishing edges have length zero. These resolutions account for the raw split difference, while even shared edge lengths differed by up to 0.00777667. Count the topology difference as observed. Fresh verification checks each returned state but cannot recover the alternative search path.

## Miss and interruption checks

**Flat control.** Use the same 4,096 tips with all nonroot lengths zero and a single A at every tip. Allow five rounds, 300,000,000 evaluations and 420 wall seconds. A and B stopped normally in round two with `no-improving-tested-move`, one completed unrestricted neighborhood, the full replay, eight rescue candidates, no moves or branch changes and byte-identical trees. Both scored −8561.010545563229 and visited 24,564 NNI and 267,894,668 SPR cursor positions. Both counted 67,075,888 topology candidates. The sole probe missed at 180,170 after starting at 180,071. B spent **99 extra evaluations** and avoided zero scans. Total evaluations were 134,225,873 and 134,225,972. Search walls were 219.18 and 284.96 s in one concurrent-load pair. The large elapsed difference is unresolved by 99 charges. No speed benefit is inferred for misses.

**Insufficient headroom.** With the trigger capped at 1,300,000 evaluations and 300 wall seconds the probe stayed off. The two arms matched exactly on the trace, tree, timing counters and result, including 986,114 topology candidates and a verified SPR at −10732.992753102553. Both exhausted the cap exactly with zero completed wide scans.

**Deterministic interruptions.** The same 14-round fixture used `CpuBudget` with no CPU limit and a one-second test wall clock. Its reading jumps from zero to one at a reproducible work boundary. For the probe test, expire on the 13th clock read with `nni_candidates` at least 7 × 8,188. For the wide tests use the regression's `spr_clock`, which expires at 2,000,000 SPR cursor visits. The all-root test also had a 450 s real-time safeguard that did not fire. These counters include lookahead and can advance in chunks. All six searches returned `max-wall-seconds`, zero completed neighborhoods and a retained incumbent with sequence and reconciliation terms reproduced by a fresh engine. RF counts are raw split symmetric differences between A and B, computed on a common taxon namespace in DendroPy.

| Clock and root | Charges A / B | Completed rounds A / B | J in A / B | Rooted / unrooted RF |
|---|---:|---:|---|---:|
| During probe, fixed | 1,057,833 / 1,057,840 | 6 / 6 | −10732.99519919 / −10732.99519919 | 0 / 0 |
| Wide prefix, fixed | 1,697,833 / 1,788,088 | 6 / 8 | −10732.99275310 / −10732.33855893 | 0 / 0 |
| Wide prefix, all | 2,279,252 / 2,639,149 | 6 / 8 | −10732.99275310 / −10732.32217214 | 14 / 14 |

B spent seven extra charges inside the interrupted probe and kept the byte-identical incumbent. In the fixed-root wide test B accepted the verified SPR from the forced pass before returning a partial. The all-root probe cost 131,320 charges including candidate root work. Total root candidates rose from 581,419 to 851,656. The different all-root trees make accuracy at deadlines a material open question. None of these pairs measures equal elapsed time.

**Fixture selection.** I rejected a separate exploratory generator with zero lengths, eight discordant sites in the first copy group and A elsewhere. Initial scores for seeds 5, 1 and 2 were all −∞. The seed-5 diagnostic at 350,000 charges still had no finite incumbent, which fails the probe guard. I interrupted the unsuccessful fixture search during seed 5 (exit 130). No runs from that generator enter the comparison. The finite starting lengths and the separate all-A control above avoid this problem.

## CLI equivalence and inputs

The approved inputs were SHA-256 checked before use. Extraction into an empty private directory admitted only regular files below the destination, rejected absolute paths, traversal and collisions, and used the Python 3.12 data filter. All 30 input members and eight return members passed. The four family keys in the JSON matched the returned families.

| Input | SHA-256 |
|---|---|
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `deep-return.tar.gz` | `4009ae3daef0806e86a530a2d43d7d09bab85e70a6adb1c57eff9c422f8184d8` |
| `deep-return.json` | `c22ba6216aff8bf64ad2187b0845cdc4b31103b444c88b9aa681c979a47db16a` |

Use Skew DNA, the first 24 mapping rows after the header and the first 128 alignment columns. In DendroPy 5.0.8 load `deep.nwk`, `species.nwk` and `truth.nwk` as rooted. Retain the corresponding gene or species labels with unary suppression, clear the new root length and write Newick without rooting tokens. Preserve mapping order. Use `deep.json` as DTL input. Set F, E, R and W to comma-joined Python strings of the frequencies, exchangeabilities, category rates and category weights from the `skew-dna` model in `deep-return.json`. Run from the induced input directory with a fresh prefix.

```sh
"$BIN" infer --species-tree species.nwk --gene-tree deep.nwk \
  --mapping mapping.tsv --alignment alignment.fa --datatype dna --model GTR+R4 \
  --reconciliation DTLX --parameter-mode ml --threads 4 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
  --spr-staging radius4-adaptive --spr-batching on --nni-batching positive-start \
  --sequence-seed off --x-rate auto --max-evaluations "$CAP" --max-rounds 100 \
  --max-wall-seconds "$WALL" --dtlx-boundary-wall-fraction off --prefix "$OUT" \
  --freerate-scale-step off --dtl-parameters "$RETURN/skew-dna/deep.json" \
  --frequencies "$F" --exchangeabilities "$E" --free-rate-rates "$R" --free-rate-weights "$W"
```

| CAP / WALL seconds | Exit and stop in A and B | Evaluations A / B | J in both |
|---|---|---:|---:|
| 10,000,000 / 120 | 0 · free-rate-small-continuous-gain | 88,242 / 88,242 | −1220.2662441108844 |
| 777 / 120 | 6 · max-evaluations | 777 / 777 | −1245.2058673379827 |
| 10,000,000 / 0.15 | 6 · max-wall-seconds | 7,946 / 8,279 | −1235.9432984752498 |

These are A and the clean patch build. All six trees had unrooted RF zero to induced truth. The normal and evaluation-capped pairs agreed exactly on tree and trace bytes, search and stage objects, model, scores and reconciliation-state hash. The normal pair had 13,062 topology candidates and 1, 1 and 2 complete neighborhoods across the boundary, main and positive-start stages. Neither used the probe. Both timed partials retained the same tree despite different traces. Recorded search overshoots were 38 and 51 μs. An earlier B timing at 7,503 evaluations returned −1235.9433045483834 with different lengths, also RF zero. Wall ceilings do not match consumed evaluations. Absolute final reconciliation discrepancies were at most 3.56 × 10⁻¹⁵. All CLI calls carried the same 29 notices covering heuristic limits, optional traceback, candidate refinement, complete detection including 24 species notices and unused species branch lengths.

## Patch and verification

Only `src/search/nni.cpp` and `tests/unit/spr_stream_tests.cpp` differ inside the trial. Base SHA-256 values in that order are `5249a4996b5399682574da2461c9841aa641520ea221e49b1fa5a0beadf78e6b` and `3017afb45ff06a8830c6231dfc7316470b6be4d6a6bb86642819e9e51a380e22`. The patch SHA-256 is `375f99b47c0fde9ca4ef9a4103e7b4718fc80634e154a7fb2e19e5658e155f88`. Apply once in a clean disposable copy. The measured development and final Release `nni.cpp.o` files matched byte for byte after a local variable rename and formatting cleanup. Their SHA-256 was `bc183b6862f88cacf2cb5bbadcc3861cd712fe571b7430339c4527cc98eba2f0`.

Use the supplied CMake and CTest 3.31.8 directory as BIN_DIR and the audited CPU BEAGLE source at `615c85312953c7febffc0d79b213d060e5302412` as BG. Darwin 27.3.0 arm64, AppleClang 21.0.0.21000503, Release C++20, Python 3.12.16 for local preparation and measurement only. SRC and BUILD are separate scratch paths per arm.

```sh
# B only, from the scratch source root
/usr/bin/patch -p1 -F0 -i "$PATCH"

"$BIN_DIR/cmake" -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_STANDARD=20 -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$BIN_DIR/cmake" --build "$BUILD" --parallel 3
# A
"$BIN_DIR/ctest" --test-dir "$BUILD" --output-on-failure
# B
"$BIN_DIR/ctest" --test-dir "$BUILD" --output-on-failure --parallel 2 \
  -R '^(analysis_contract|spr_stream_correctness|cpu_budget_correctness)$'
"$BIN_DIR/ctest" --test-dir "$BUILD" --output-on-failure --parallel 3
```

Clean application with `/usr/bin/patch -p1 -F0` had no offset, fuzz, rejects, backup files or trailing whitespace. Both Release builds succeeded. The compiler emitted 100 warnings for A and 99 for B. The difference was one fewer shadowed name in the moved root loop. Remaining diagnostics cover conversions, shadowing, ignored qualifiers, missing field initializers and a potentially evaluated expression. No new warning class appeared.

A passed **86/86** native tests in 568.92 s. B passed **3/3** focused tests in 56.63 s and **86/86** native tests in 237.73 s, zero skipped or failed in each final run. Test parallelism differs. These durations are verification records only. An initial development assertion incorrectly required broadening to be the last timeout action. The direct replay showed a better SPR had been scored in the prefix. The regression now requires the ordered deferral, local NNI and renewed broadening, then the retained SPR, its exact traced objective, a fresh score check and zero completed wide scans. The 64-tip seed-5 case requires the ordinary stop with a full neighborhood and no probe.

## Acceptance limits

Require strict verified gains, a fresh score agreement within 10⁻⁷ on these native fixtures, exact bypass results at fixed work, preserved partial incumbents, no premature full-neighborhood credit, return to unrestricted search after one local round, and a complete unrestricted pass before ordinary termination. Evaluate savings by actual charged work and completed scans. Treat any change to scores, splits, lengths or decisions as a trajectory change. This trial cannot establish equivalence or a general speedup. A future adoption decision needs matched long DNA and protein searches, including late SPR winners, positive η, full parameter fitting and truth-based accuracy. The [prior replay study](spr_revisit-20261223.md) also found examples where later scans failed to recover lost accuracy.

No 10,000-tip six-hour search was repeated. Cluster testing, the standing five-method comparison, adoption and shared status updates remain with the parent.
