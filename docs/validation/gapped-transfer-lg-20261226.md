# Early LG+R4 bounds for gapped positive-transfer SPR

26 December 2026 JST · aioi 0.1.63-dev · supplied snapshot `2b7fe481`
· M4/M6 · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 7–8, 12–13, 15–16
· RQ-04–06, RQ-08–12, RQ-16–18, RQ-20

[Standalone patch](../../benchmarks/streamed_spr/gapped_transfer_lg.patch)
· SHA-256 `71cf1a1280c9042fca5ee9a45f882e1ed07f3cdd32319ec9fe56858425e25c7d`

**Midpoint wall time fell 79.22% on Mosaic and 56.06% on Skew** by
median paired ratio on the fitted 10,000-tip LG+R4 prefixes. Whole-process
CPU fell 41.33% and 31.79%. The tree, chronological search trace, model,
scores and charged work matched on every pair. This is a local fixed-work
result. It does not predict completion time for a six-hour ML search.

## Why the earlier scans missed the table

The [Linux handoff](handoff-linux-20261225.md) and [six endpoints](handoff-endpoints-20261226.md)
describe earlier 0.1.62-dev snapshots. The earlier wide LG gains used
T = 0. The separate supplied 21,600 s Shirokane returns used
automatic η, ML, adaptive staging, eight threads, GCC 13.2 and Xeon
6966P-C. All four hit the wall limit after handoff and returned η = 0.
In Mosaic then Skew order, the AA profiles accumulated 9,247.47 and 8,964.07 s in midpoint scoring,
219,473,969 and 196,696,876 dominated positions and zero early LG targets.
DNA accumulated 1,280.06 and 1,233.67 s. Those totals span stages.
The recorded parameters describe the final returns. They cannot recover
the exact state of the earlier broad pass. Historical Linux labels
(including `4001ccfb`, relabeled `d3125649`) are separate from A and B.

* In `src/search/nni.cpp`, `large` uses `SprNeighborhoodStream` at η = 0
  with optimized nontriangular undated DTL, inside reuse, tree elimination
  and at least 511 species states. The nontriangular solver here requires
  positive transfer. Each placement can get an actual summed reconciliation
  score before its sequence comparison. `screen_large` already uses this
  score to set a floor and to reject positions during block scoring.
* The old wide LG opt-in was confined to `clade` (the zero-transfer
  boundary worker) and `check_sequence` (lossless component ranking).
  Neither selects this stream. It has no shared boundary activity.
  The generic hint path needs a complete two-projection cache. For
  19,999 nodes and 768 patterns, two banks of 648-byte rows need about
  18.54 GiB, beyond the 8 GiB allowance. A partial bank cannot supply
  every hint. The counter `spr_lg_early_targets` requires both hints
  and LG focus during measurement. Ordinary block rejections still
  count in `spr_dominated_bounds`. Gaps alone do not disable the table.
* The fitted Mosaic and Skew AA trees have 1,173 and 1,301 zero edges.
  Respectively 63 and 82 zero edges have a zero child, and 37 and 40
  parents have two zero children. The old isolated-zero clade admission
  would fail on both trees even with a change of reconciliation route.

## Patch and safety

A uses the clean snapshot. B adds just this patch. It shares the projection checks from
[medium SPR](mid-spr-ranking-20261226.md) and the [wide LG certificate](wide-spr-certificates-20261225.md).
It is independent of `wide_lg_stream_reuse.patch`. The 400–999-tip admission
and use of medium screening are unchanged.

The new dispatch requires `screen_large && large`, LG+R4 with 8,192–10,000
tips, a binary full-pattern scan at radius zero, eight workers, positive
biological extinction and no CPU cap or explicit memory plan. Biological
extinction iterated from zero stays zero at zero loss. Missing detections
alone cannot enable this path. The existing gates include default inside
limits, a finite incumbent, no active root η profiling, MAD or local
MSC, and at least 1,000,000 evaluations left at scan entry. The pass
must use compact ranking or have no shortlist to retain. This excludes the
positive-η graft path. The automatic ML boundary sets η to zero and
disables root η profiling. An η-zero final return by itself does not
establish admission on every pass.

The workspace checks 128–8,192 patterns and the padded 128 MiB target
limit. A filtered panel starts region reuse at 120,000 placements.
The usual width here is 160,000. The first eligible dense measurement builds
the conditional table. Later passes can restore nested source subtrees and
skip half projections for already rejected targets. The region bank
includes path scales within 256 MiB. A 64 MiB cut penalty guard
supplements the existing table and ordered block limits. Caches belong
to one immutable tree, lengths, model and alignment generation.
Allocation failure can leave the legacy scorer, ordinary ceilings or
dense preparation in use. A cancelled pass cannot publish a partial
table. The worker barriers and deadline polls remain in place.

For each site the residual likelihood in each class multiplies the peak
cut-stem conditional. The ceiling sums all four weighted terms. Two
unchanged sisters can certify a minimum mass on a weaker state at a
target. Only one source-selected class contributes a downward-rounded
reduction. Changed paths, unsupported mass or an open floor cannot use
that reduction. Each exact block replaces its own remaining reduction.
Survivors sum blocks in source order.

The guard checks nearest rounding, gradual underflow, weights and
frequencies at least 1e-5, and full and half matrices on positive
edges. Entries must be at least 1e-12, diagonals at least 1e-5, and
projection sums at most 1.000001. Fused positives are checked per cut.
The log reversal and split allowance must stay below 0.5.
The [path-scale test](clade-zero-20261224.md) includes the fused edge
and changed ancestors. The per-site ceiling must exceed 2⁻¹⁹⁰ times
the path peak bound. A failed site keeps the whole cut open. A positive
stem supplies all states at an identity target. For an identity stem
and positive target both half projections supply the peak stem state.
Two identities stay open, including conflicts. Missing and ambiguous
observations retain their masks. This uses the existing binary64 margins
and libm assumptions.

No move generator, reconciliation, threshold, heap, exploratory ordinal,
fitted override, contender recheck or final verification changed. The
ordered cursor still charges each position, limiting skipped runs to
1,024 and stopping before fitted positions. A ranked drop still has to
lose on all three cutoffs and clear the incumbent recheck band. The
reconciliation threshold retains a 1e-6 margin and sequence floors
retain a 1e-5 margin before numeric padding. With fixed parameters and
branch fitting off, the CLI runs the incumbent-only comparison. The separate rank audit below exercises the component heaps.

## Matched work on the returned trees

Each case has 1,000 species and 10,000 genes. AA has 768 columns and
768 patterns, including 275,518 gap characters in Mosaic and 274,985 in
Skew. DNA has 1,536 columns and 1,536 patterns. The fitted values below
are rounded for display. The driver passes the unrounded numbers.

| Case | D | T | L | η | Input tree SHA-256 prefix |
| --- | --- | --- | --- | --- | --- |
| Mosaic AA | 0.1414582265 | 0.0083279590 | 0.0230178767 | 0 | `30b7ea501d17` |
| Skew AA | 0.3863356432 | 0.0001840801 | 0.0164327646 | 0 | `92a40ffd24cc` |
| Mosaic DNA | 0.1414111766 | 0.0083282413 | 0.0227052138 | 0 | `860c6c5b0621` |
| Skew DNA | 0.3863370884 | 0.0001839730 | 0.0164325391 | 0 | `be371d8fe740` |

Local measurements used macOS 27.3.1 arm64, AppleClang 21.0.0,
C++20 Release, CPU BEAGLE 4.1.0 and eight aioi workers. Hardware model
and affinity were unavailable. Processes ran serially on a shared
machine. Wall covers launch through exit. CPU is child user plus system
time. Peak RSS is the Darwin child maximum divided by 2³⁰. Midpoint
is inclusive `spr_midpoint_scoring` wall time within each process.

The table gives A / B values grouped by family. Each AA case had one
warm pair then two measured pairs in opposite orders. DNA had one
pair per family for dispatch only. Warm pairs enter all correctness
checks. I ran Mosaic then Skew for each of the warm-up, first
repeat, second repeat and DNA blocks. Savings use 100 × (1 − median within-pair
B/A) excluding warm pairs. All measured pairs are retained.

| Case | Order | Wall s | CPU s | Midpoint s | Peak GiB |
| --- | --- | --- | --- | --- | --- |
| Mosaic AA | AB warm | 62.65 / 40.93 | 195.08 / 118.82 | 33.41 / 9.35 | 16.36 / 11.61 |
| Mosaic AA | BA | 151.92 / 55.40 | 199.88 / 115.84 | 80.30 / 9.98 | 15.15 / 11.61 |
| Mosaic AA | AB | 146.46 / 110.96 | 203.91 / 121.10 | 78.48 / 22.87 | 14.90 / 10.14 |
| Skew AA | BA warm | 91.18 / 51.70 | 221.14 / 146.89 | 46.34 / 14.60 | 16.05 / 11.58 |
| Skew AA | AB | 121.94 / 75.13 | 219.04 / 147.22 | 63.07 / 21.89 | 14.85 / 11.58 |
| Skew AA | BA | 131.89 / 126.89 | 217.57 / 150.57 | 65.64 / 34.91 | 14.62 / 11.54 |
| Mosaic DNA | AB | 38.24 / 33.56 | 88.24 / 86.85 | 7.79 / 7.15 | 12.70 / 12.71 |
| Skew DNA | BA | 29.97 / 35.07 | 103.59 / 103.58 | 5.70 / 6.35 | 12.67 / 12.67 |

| Case | Wall saved | CPU saved | Midpoint saved | Peak saved |
| --- | --- | --- | --- | --- |
| Mosaic AA | 43.89% | 41.33% | 79.22% | 27.64% |
| Skew AA | 21.09% | 31.79% | 56.06% | 21.56% |

All four measured AA pairs favored B on all four measures. Wall
savings ranged from 24.2% to 63.5% on Mosaic and 3.8% to 38.4% on
Skew. Run order and shared load limit inference from two repeats.
The DNA pairs had unchanged dispatch, opposite wall directions and
zero early targets. There is no DNA speed claim.

All 16 processes returned feasible, verified partial results at
`max-evaluations` (exit 6), with no failures, timeouts or missing
returns. The cap was 1,139,997 evaluations, including 19,997 before SPR
and seven full 160,000-position panels. All accepted one NNI, zero SPR
moves and completed zero neighborhoods. Each recorded 1,139,997 topology
candidates, 3,360,001 generated SPR candidates and one final verification.
The counters below were constant within each case and arm.

| Case | Early A / B | Dominated A / B | Sequence calls A / B | Tree / trace SHA-256 prefixes |
| --- | --- | --- | --- | --- |
| Mosaic AA | 0 / 961,741 | 1,120,000 / 1,120,000 | 39 / 39 | `32e2b0899be3` / `144a2ca62885` |
| Skew AA | 0 / 940,552 | 1,119,295 / 1,118,700 | 759 / 771 | `1908211cebd7` / `48bbf7157b01` |
| Mosaic DNA | 0 / 0 | 1,120,000 / 1,120,000 | 23 / 23 | `d416f5c63f4b` / `bc7fbcce643f` |
| Skew DNA | 0 / 0 | 1,120,000 / 1,120,000 | 23 / 23 | `b7b94231308b` / `95391618b580` |

Early targets count rejections during measurement. They overlap the
dominated count. On Skew AA, B kept 595 more positions open and made
12 more ordinary sequence calls. The additional positions correspond
to the remaining identity targets of a zero-stem cut. Numeric uncertainty
can cost more exact work. No dropped position reduces the evaluation
charge. `spr_candidates` counts the reconciliation producer, lookahead
and readout cursors, including one additional readout step at the cap.

| Case | Sequence | Reconciliation | J | Verifier difference |
| --- | --- | --- | --- | --- |
| Mosaic AA | -4222382.213989028 | -25003.871979350617 | -4247386.085968378 | -8.73e-11 |
| Skew AA | -4152612.263977644 | -31485.864568676985 | -4184098.128546321 | -3.27e-11 |
| Mosaic DNA | -4872253.870353607 | -24978.95053559926 | -4897232.820889207 | -3.42e-10 |
| Skew DNA | -4808329.360801906 | -31486.895485083147 | -4839816.25628699 | -2.91e-11 |

J adds log sequence and log summed reconciliation with zero prior. Each
return passed the fresh reconciliation check at 1e-6. I compared stdout
to `run.json` and checked the run and diagnostics JSON between arms and
repeats. Only argv[0], runtime seconds, runtime peak RSS and the structured
solve count were excluded from equality. Newick with lengths, ordered
search JSONL and the used quality TSV matched byte for byte. The fitted
substitution arrays agreed with the supplied values to within 1e-13
after CLI normalization. D/T/L and η matched exactly.

The count `solver.current_parameter_generation_solves.structured`
varied even on A. Its ranges including warm-ups were 32,059–33,334
on Mosaic AA and 19,864–21,195 on Skew AA. On B the ranges were
32,487–32,723 and 20,177–20,852. DNA gave 32,097 / 32,716 and
20,653 / 20,364. In `SprDtlNeighborhood::Workspace::score_distinct`
an atomic index distributes groups between the owner model and private
worker models. The reported owner count depends on that distribution.
It does not count charged proposals. Stderr was empty. The same 1,005
run warnings per case covered bounded inference, optional traceback,
shortlists, complete detection (including 1,000 species messages)
and unused species lengths.

## Checks and limits

The patch applied, reversed and reapplied with `patch -p1 -F0` without
offsets, fuzz or rejects. Each step reproduced the expected source,
header and test trees byte for byte. All 21 protected bundle hashes
matched. Both clean native builds emitted the same 100 compiler warnings
by message and file, including 51 sign conversions and 23 shadowed names.
B passed all 41 selected native CTests in 213.43 s, zero skips and no
test warnings.

The patched `spr_boundary` regression exercises 120,000 legal moves
at 8,192 tips with 131 distinct AA patterns, missing and ambiguous
observations, zero sisters and a zero chain. It uses real positive
transfer scores, compares each retained score bitwise to an unfiltered
workspace, checks every rejection and verifies the joint, sequence and
reconciliation heaps of sizes 8/4/4. It reopens targets and interrupts
both dense and sparse work. It also checks rejection of DNA, unsafe
projections, CPU and memory limits, and expiration during validation.

### Fitted-window rank audit

A separate correctness probe in scratch linked to B repeated the regression on the
fitted cases. It used 160,000 legal placements after skipping 1,520,000
on Mosaic or 480,000 on Skew, choosing windows that include zero stems.
These were separate windows, outside the CLI timing comparison.
The first Mosaic check failed its expectation of positive early activity
with locally seeded heaps. I repeated it with diagnostics and checked
both passes in full, including the original activity expectation.
Every rejection, survivor and heap comparison passed. The zero early
count persisted. The weakest retained sequence score was −4,223,551.01
with local seeds and −4,222,513.82 with seeds from the beginning.
The looser cutoff left the ordinary block ceiling to do the pruning.

| Case and seed | Early first / retry | All drops first / retry | Reopened | Negative infinity per pass |
| --- | --- | --- | --- | --- |
| Mosaic local | 0 / 0 | 153,404 / 152,812 | 592 | 1,290 |
| Mosaic start | 68,949 / 68,685 | 157,000 / 156,392 | 608 | 1,290 |
| Skew local | 32,702 / 32,575 | 154,964 / 154,360 | 604 | 717 |
| Skew start | 97,783 / 97,408 | 157,978 / 157,362 | 616 | 717 |

To repeat this audit, use the patched `transfer_lg` test loop in
`tests/unit/spr_boundary_tests.cpp` with the case tree, alignment, model,
mapping, species, full detection and D/T/L from the final JSON. Advance `SprCandidates`
with `skip_deferred` by the given offset, copy it as the origin of
`SprNeighborhoodStream` and append 160,000 moves. Compare to
`score_selected` with no floors. Local uses the first 1,024 window
entries to seed its heaps. Start initializes both sets of heaps from
the first 1,024 legal SPR placements of the whole tree before processing
the entire window. Preserve absolute ordinal order. In both cases,
freeze the weakest ranks, keep every 991st floor open, include the
test's one-ulp ties and reopen rejected indices divisible by 257 at
their exact score. These are controlled rank probes, with no assumed
history for intervening placements. The test fixture itself still
requires positive early activity on both passes.

### Deadline check and scope

I also ran B on Mosaic AA with the same fixed command, changing
`--max-evaluations` to 6,419,997 and adding `--max-wall-seconds 35`.
It reached the wall limit after 179,997 charges with exit 6. One midpoint
panel completed with 158,463 early targets. Search overshoot was
0.030 s and final verification took 19.95 s. The process took 55.67 s wall and 72.42 s CPU through reporting,
peaking at 11.55 GiB. It returned the same verified tree and J as the
longer prefix. This is a deadline check outside the paired timings.

A separate reference build passed all four selected tests in 9.99 s
with no skips or test warnings. It used Python 3.12.16, NumPy 2.5.4,
SciPy 1.18.1 and jsonschema 4.26.0. Its build repeated the 100 warnings.
Use the same configure command as below in a fresh directory with
`-DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"`.
Build target `aioi` with four jobs and select
`^(aa_cli_independent|free_rate_independent|model_transfer|x1_exact)_reference$`.

Preliminary diagnostics are separate from these timings. A first
fixed-mode command with `--sequence-seed off` was rejected as ML-only
(exit 3). Removing it gave two pilot pairs at the same evaluation cap,
one on each AA case, using an earlier version of the patch. Both pairs
matched on scientific outputs. The Skew pilot also set a 240 s wall
limit and overlapped the end of a test. Neither pilot enters the table.

These fixed prefixes do not measure a full broad pass, automatic η
handoff, accuracy, convergence or Linux speed. Linux comparisons,
the full suite, five-method comparison and status update belong to the
parent integration. No sanitizer run was made in this trial.

## Reproduce the prefix

Use two clean copies of the snapshot as A and B. Apply the patch only
in B. PATCH points to the standalone diff. BG points to the pinned local BEAGLE tree at
`615c85312953c7febffc0d79b213d060e5302412`. OUT is private scratch.
Use CMake and CTest 3.31.8.

```sh
set -eu
patch -d "$B" -p1 -F0 < "$PATCH"
for arm in A B
do
    source_dir=$A
    if test "$arm" = B
    then
        source_dir=$B
    fi
    cmake -S "$source_dir" -B "$OUT/$arm" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$OUT/$arm" --parallel 4
done
tests="spr|timing_|sequence_|candidate_|memory_budget|cpu_budget|\
progress_|aa_correctness|edge_exact|aa_cli_independent|\
free_rate_independent|analysis_contract|optimizer_workspace|\
native_workspace|tree_transfer|dtl_graft|dtlx_cache|parallel_spr|\
streaming_allocation|reconciliation_reuse|rate_reuse|recipient_nni|\
beagle_mixed|ml_bounds|parameter_bounds|cli_contract|inside_reuse"
ctest --test-dir "$OUT/B" --output-on-failure --no-tests=error \
    -R "$tests"
```

Check SHA-256 before extracting into empty scratch.

| File | SHA-256 |
| --- | --- |
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `deep-return.tar.gz` | `4009ae3daef0806e86a530a2d43d7d09bab85e70a6adb1c57eff9c422f8184d8` |
| `deep-return.json` | `c22ba6216aff8bf64ad2187b0845cdc4b31103b444c88b9aa681c979a47db16a` |

All three matched. I verified all 30 regular input files against the
[Linux inventory](handoff-linux-20261225.json) and the four trees against
`deep26-summary.json` → case → `records[0].tree_sha`. Accept only unique
regular members with safe relative names. For each of `mosaic-aa`,
`skew-aa`, `mosaic-dna` and `skew-dna`, copy only `mapping.tsv`,
`species.nwk` and `alignment.fa` from the inputs and `deep.nwk` from
the returns into `$DATA/$case`. Read D/T/L and FreeRate values from
the matching case in the verified JSON. The DNA control also takes
the fitted frequencies and exchangeabilities. LG uses its empirical
matrix and frequencies. Supply the final JSON path as MODELS.

Save this as `replay.py` in scratch and run once per fresh result
directory as described above, for example
`python3 replay.py "$OUT/B/aioi" "$DATA/skew-aa" "$OUT/skew-B1" "$MODELS"`.
Use a fresh Python process each time. Darwin reports peak RSS in bytes
and GNU/Linux reports KiB. The CLI should return 6. Check for seven
midpoint calls and positive `spr_lg_early_targets` only on B for AA.
I checked this driver's argument vectors on all four cases and ran
the documented Skew AA command on B in a fresh directory. That extra
verification run matched the paired scientific outputs and both
rejection counts. It is excluded from the timing summary.

```python
import json, os, pathlib, resource, subprocess, sys, time
P = pathlib.Path
binary, case_dir, result = map(P, sys.argv[1:4])
model = json.loads(P(sys.argv[4]).read_text())[case_dir.name]["model"]
case_dir = case_dir.resolve()
csv = lambda key: ",".join(map(str, model[key]))
result.mkdir()
rates = {k: model["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")}
rate_file = case_dir / "rates.json"
if not rate_file.exists():
    rate_file.write_text(json.dumps(rates) + "\n")
assert json.loads(rate_file.read_text()) == rates
args = [binary.resolve(), "infer", "--species-tree", case_dir / "species.nwk",
        "--gene-tree", case_dir / "deep.nwk", "--mapping", case_dir / "mapping.tsv",
        "--alignment", case_dir / "alignment.fa", "--datatype", model["datatype"],
        "--model", model["substitution"], "--reconciliation", "DTLX",
        "--parameter-mode", "fixed", "--threads", "8", "--seed", "0",
        "--branch-optimization", "off", "--root-search", "fixed",
        "--root-support", "off", "--traceback-mode", "off", "--topology-moves", "spr",
        "--spr-radius", "0", "--spr-staging", "off", "--spr-batching", "off",
        "--x-rate", "fixed:0", "--dtl-parameters", rate_file,
        "--free-rate-rates", csv("category_rates"), "--free-rate-weights", csv("category_weights"),
        "--max-evaluations", "1139997", "--max-rounds", "1",
        "--profile-timing", "timing.json", "--prefix", "aioi",
        "--progress-log", "progress.jsonl", "--progress-interval", "10"]
if model["datatype"] == "dna":
    args += ["--frequencies", csv("frequencies"), "--exchangeabilities", csv("exchangeabilities")]
start = time.monotonic()
with (result / "stdout").open("wb") as out, (result / "stderr").open("wb") as err:
    rc = subprocess.run(args, cwd=result, stdout=out, stderr=err,
                        env=dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")).returncode
wall = time.monotonic() - start
u = resource.getrusage(resource.RUSAGE_CHILDREN)
print(rc, wall, u.ru_utime + u.ru_stime, u.ru_maxrss)
if rc != 6:
    raise RuntimeError(rc)
run = json.loads((result / "stdout").read_text())
assert run == json.loads((result / "aioi.run.json").read_text())
assert run["search"]["stop_reason"] == "max-evaluations"
assert run["search"]["evaluations"] == 1139997 and run["scores"]["feasible"]
assert abs(run["final_reconciliation_log_difference"]) < 1e-6
prof = json.loads((result / "timing.json").read_text())
print(prof["phases"]["spr_midpoint_scoring"])
print({k: v for k, v in prof["counters"].items() if k.startswith("spr_")})
```
