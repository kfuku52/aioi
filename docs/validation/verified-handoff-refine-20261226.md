# A short verified DTLX refinement after the timed η profile

26 December 2026 JST · aioi 0.1.62-dev · snapshot `b5a9761f` · M1/M4/M6
AIOI_SPEC 0.3.0 §§3, 6, 8, 12, 13, 15–16 · RQ-05–06, RQ-08–12, RQ-16–18, RQ-20

**The patch improved verified J in all eight matched 90 s pairs**
by 0.903–5.126 nats (median 3.130). The rooted topologies and RF distances were
unchanged. Median process wall through exit rose 6.15%.
The benefit comes from a short D/T/L and η update on the
same fitted tree. All 16 searches entered ordinary main search and
stopped on the wall limit. This supports testing the patch in live
one-hour searches. No live 3,600 s pair was run here.

**Experimental patch only.** [verified_handoff_refine.patch](../../benchmarks/streamed_spr/verified_handoff_refine.patch)
has SHA-256 `e0f10014a85dbb6e486c5a44b0038fdb19ae8c148248a695924a1e8052249830`.
Production, its CLI and the benchmark drivers are unchanged.

## What this isolates

The [earlier long joint start](dtlx-fitted-handoff-20261225.md) gained J on
identical starts. In the [live Linux comparison](handoff-linux-20261225.md#early-joint-fit-in-live-searches)
it lost J and RF in three of four pairs that already had different trees
at handoff. The later production `fitwall` runs reached main search but
started zero ordinary main fits on all four positive-transfer cases.
This leaves a short interval for trying new rates on the committed tree.
The [six no-wall endpoints](handoff-endpoints-20261226.md) concern a
different stopping rule.

At the default 0.975 fraction the nominal tail is 90 s of 3,600 s.
A and B here each get a real **90 s analysis clock**, including initial
scoring, a one-evaluation boundary, the ordinary η profile and main search.
B also pays for refinement on that clock. A is the clean snapshot and B
applies just this patch. Each pair uses the *same* saved production return,
including lengths, D/T/L and fitted substitution parameters. Set
`--dtlx-boundary-wall-fraction 1e-15` and automatic X1 so that both sides
score the same tree at η = 0 before the first local stop. Refit η and compare
the two initial trace records, profile and ledger before comparing later work.

These are controlled end stages. The input is the **final** tree and model
after branch and sequence work in the saved run. This does not reconstruct
its earlier branch lengths, cache temperature or exact 3,510 s state.
Reinitialization consumes some of the 90 s. The experiment cannot establish
a live one-hour improvement, a change in convergence, or a speed ratio
at equal work. A useful follow-up is to replay the same frozen starts
on Linux, then run separate full 3,600 s pairs in alternating order.
Keep differences already present at handoff separate from gains thereafter.

## Dispatch and safeguards

* Require a real timed automatic DTLX ML handoff with a complete, accepted
  positive η profile and positive T. The seed is off. The normal profile
  and its separate check run first. The path uses constant undated
  GTR+R4 or LG+R4 without an invariant component, legacy rates, all roots,
  branch optimization, radius-zero adaptive staged SPR with batching,
  and no MAD, local MSC selection, initial substitution screen, explicit
  cache options, CPU cap or memory cap. A completed prior rate fit is
  unnecessary. Explicit wall fractions can qualify. No wall, fraction off,
  a natural boundary exit, zero transfer or a retained zero η bypass it.
* Require at least eight requested threads and eight observed root η
  workers. The existing positive-transfer plan rechecks a rooted tree
  with 8,191–32,767 nodes, 512–2,047 species-tree nodes, default caches,
  round-to-nearest, eligible tree elimination with hidden bound below
  0.95, positive recipient exceptions and no active root reuse.
  The caller and seven workers score one point at a time. Workers join
  before the next point. Main search uses its original worker allowance.
* Require ≥200 charges and ≥30 s remaining after profiling. At most 18
  trials plus one independent scalar check form a separate
  `dtlx_handoff_rates` stage. Trial starts stop after the smaller of 12 s
  and 15% of the remaining wall allowance. A check can start only with at
  least 80% of that original remainder still available. Poll global limits
  before every charge. An in-flight evaluation can overrun. The reserve
  controls starts and cannot guarantee a completion time.
* Hold the rooted tree, lengths and sequence model fixed. Try T, D, L,
  η, T and L in order. Each coordinate uses two symmetric probes
  (25%, 1%, 5% and 12.5% of T, D, L and η respectively, shortened near
  the upper bound). With finite negative second difference, also try
  the parabolic maximum clipped to two steps and the model bounds.
  Zero-width coordinates stay put. Only actual evaluations can win.
  This is one bounded local pass. Ordinary multi-start fitting remains
  available and the main fit counters keep their ordinary meaning.
* Reuse the existing ordered raw B and X1 mixture graph machinery.
  Build the full ordered graph once in postorder on a private workspace.
  Share mapped observations, repeated ordered joins, factorial corrections,
  dependencies and storage. Across rate changes rebuild all lane solvers,
  extinction and ascertainment terms and recompute every numeric row,
  including leaves, recipient means and η-independent joins. No rate
  trial reads or commits scalar LRU entries. Keep the 896 MiB graph
  allowance, separate from allocator, sequence and solver storage.
  An unavailable workspace or worker stops proposals and releases the
  graph. The existing profile fallback and main search remain available.
* J is the all-site log sequence likelihood plus the log of the **sum**
  over reconciliation histories and any declared penalty (zero here).
  Reuse the exact unchanged sequence term. A pending improvement over
  10⁻⁸ receives one charged `score_tree` check with a fresh scalar
  reconciliation backend after graph release. Nonfinite verification
  or disagreement above 10⁻⁷ is a numerical error. Only a checked gain
  above 10⁻⁸ installs D/T/L, η, score and backend together. A missed
  check leaves the incumbent intact. The CLI records the stage, workers,
  trials, checks and acceptance in the budget, trace and
  `dtlx_boundary_wall.rate_refinement`. Main still charges its own initial
  score. Full final sequence pruning and dense reconciliation follow
  outside the search limit.

## Paired results

A / B gives clean / patched. ΔJ is B minus A before rounding. RF is raw unrooted Robinson–Foulds distance to truth. Each row is a separate pair.

| Case | Pass | Order | Final J A | Final J B | ΔJ | RF A / B | Main charges A / B |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| Mosaic DNA | one | BA | -4897619.178690 | -4897614.449272 | +4.729417 | 134 / 134 | 769,305 / 638,338 |
| Skew DNA | one | AB | -4840026.570023 | -4840025.666927 | +0.903097 | 236 / 236 | 638,912 / 643,536 |
| Mosaic AA | one | AB | -4247785.216086 | -4247780.089903 | +5.126183 | 140 / 140 | 499,041 / 386,417 |
| Skew AA | one | BA | -4184545.291445 | -4184543.761106 | +1.530339 | 282 / 282 | 201,652 / 201,572 |
| Mosaic DNA | two | AB | -4897619.178690 | -4897614.442935 | +4.735754 | 134 / 134 | 769,355 / 703,310 |
| Skew DNA | two | BA | -4840026.570023 | -4840025.666927 | +0.903097 | 236 / 236 | 643,536 / 645,167 |
| Mosaic AA | two | BA | -4247785.217698 | -4247780.100520 | +5.117178 | 140 / 140 | 426,571 / 296,394 |
| Skew AA | two | AB | -4184545.291445 | -4184543.761106 | +1.530339 | 282 / 282 | 201,915 / 201,628 |

The analysis clock is internal. Process wall includes startup, any in-flight work, verification, diagnostics and exit. CPU is process user plus system from `wait4`. Peak is maximum resident bytes divided by 2²⁰ on macOS. Fit is B’s inclusive `dtl_parameter_fit` time, already included in wall.

| Case | Pass | Search s A / B | Process s A / B | CPU s A / B | Peak MiB A / B | Fit s B |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | one | 91.974 / 90.001 | 125.52 / 120.88 | 320.42 / 318.98 | 4,017.7 / 4,124.7 | 6.612 |
| Skew DNA | one | 90.719 / 90.716 | 125.42 / 123.27 | 331.28 / 334.08 | 3,908.5 / 3,922.3 | 6.397 |
| Mosaic AA | one | 90.001 / 90.002 | 122.74 / 139.79 | 429.83 / 439.75 | 6,158.3 / 6,194.2 | 5.308 |
| Skew AA | one | 90.082 / 90.156 | 131.84 / 135.04 | 322.97 / 286.11 | 6,089.7 / 6,118.3 | 9.379 |
| Mosaic DNA | two | 91.834 / 90.017 | 129.38 / 142.15 | 310.23 / 336.51 | 3,968.1 / 4,000.0 | 8.387 |
| Skew DNA | two | 90.914 / 90.003 | 124.74 / 124.56 | 319.36 / 336.18 | 3,904.2 / 3,943.8 | 4.174 |
| Mosaic AA | two | 90.001 / 90.434 | 122.32 / 134.99 | 415.25 / 224.61 | 6,166.9 / 6,191.5 | 6.645 |
| Skew AA | two | 90.106 / 90.124 | 133.41 / 159.90 | 509.44 / 323.26 | 6,069.5 / 6,098.1 | 10.230 |

All eight B runs used exactly 18 proposals and one check. Across
the measured pairs the median within-pair change, 100 × (B/A − 1),
was +6.15% in process wall, +0.20% in CPU and
+0.53% in peak RSS. CPU changes ranged from -45.91% to
+8.47%. The second Skew AA B run took 159.90 s through exit
despite stopping search at 90.124 s. All rows are retained. Process
variation and different work make a throughput claim unwarranted.

Refinement took 4.174–10.230 s. B entered main at
7.649–22.714 s on the progress clock. Main did fewer branch updates
in 4/8 pairs and the same number in 4/8. The sequence contribution
changed by -0.012663 to +0.000000 nats. No ordinary main joint
fit started in either arm. The refinement stage is counted separately.

| Case | Common J at η = 0 | Verified J after η | η charges incl. check | B rate charges incl. check | ΔJ at rate check | η before / after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | -4897733.636766 | -4897619.287627 | 21 | 19 | +4.742081 | 0.00481218 / 0.00481218 |
| Skew DNA | -4840049.378439 | -4840026.666782 | 21 | 19 | +0.903097 | 0.00158176 / 0.00160070 |
| Mosaic AA | -4247908.466234 | -4247785.248038 | 22 | 19 | +5.129727 | 0.00500026 / 0.00500026 |
| Skew AA | -4184589.490409 | -4184545.299353 | 22 | 19 | +1.530339 | 0.00270034 / 0.00270034 |

The final rates repeated across both passes. Only Skew DNA changed η
after the profile. Loss decreased in all four cases.

| Case | D A / B | T A / B | L A / B |
| --- | ---: | ---: | ---: |
| Mosaic DNA | 0.143398024 / 0.143058405 | 0.0087908291 / 0.00855766027 | 0.0276180125 / 0.0231349186 |
| Skew DNA | 0.388173358 / 0.388502058 | 8.54508234e-05 / 9.29764618e-05 | 0.0200673579 / 0.0177268861 |
| Mosaic AA | 0.143483427 / 0.14313446 | 0.00873629321 / 0.00855854727 | 0.027836771 / 0.023114016 |
| Skew AA | 0.388346887 / 0.388691928 | 0.000163370642 / 9.19059428e-05 | 0.0201949867 / 0.0174117435 |

Within each case the first two trace lines were identical across arms
and the profile and verified rate decisions repeated. The maximum
absolute deviation after profiling from saved J was
3.35e-08. Both sides charged one initial boundary evaluation
in addition to the charges shown. The final objective includes any
later branch or sequence gains. No pair gained RF accuracy. I compared
nontrivial unrooted split sets using the side excluding the first
label, and rooted clade sets separately. All 10,000 labels and 9,997
unrooted splits were present per tree. Start-to-truth RF was 602
for Mosaic and 626 for Skew.

The four excluded warm-up pairs used the same wall ceiling with 256
evaluations. The four controls omitted both wall options and allowed
200 evaluations. The order was AB, BA, BA, AB in input order for both
groups. The two measured passes ran in forward and reverse case order
with ceilings of 10¹² evaluations and 100,000 rounds. Each CLI process finished
before the next started. Preliminary development runs on Mosaic with
concurrent compilation or unit checks were excluded before measurement.
They used an earlier build and provide no paired timing evidence.

All 32 scheduled returns were feasible partial results (exit 6).
The 16 measured stops were on wall and all 16 warm-up and control stops
were on evaluations. Zero missing, failed or externally timed out.
No-wall pairs matched byte for byte in trees and traces, with equal
model, score, search, stage ledger and reconciliation state objects.
The larger no-wall workloads remain for the parent run.

I checked CLI stdout against run JSON, input hashes, summed stage
charges, progress totals, trace order and incumbent retention. The
maximum absolute final reconciliation difference was
7.02e-10 (tolerance 10⁻⁶). Each process had empty stderr and
1,005 run warnings, identical within pairs. They cover heuristic
optimization and screening, conditional slices, representative histories
and checkpoint limits, assumed complete detection including 1,000
species notices, and unused species lengths.

| Case | Warm charges A / B | Warm ΔJ | Control charges A / B | Control J both |
| --- | ---: | ---: | ---: | ---: |
| Mosaic DNA | 255 / 256 | +4.742081 | 199 / 199 | -4897733.636755 |
| Skew DNA | 256 / 255 | +0.903096 | 199 / 199 | -4840049.378437 |
| Mosaic AA | 256 / 256 | +5.129727 | 199 / 199 | -4247908.466232 |
| Skew AA | 255 / 255 | +1.530339 | 199 / 199 | -4184589.490409 |

## Reproduction

Use the specified pinned CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412` and two separate source
copies A and B. PATCH denotes the linked file. CM and CT are CMake and
CTest 3.31.8. The local platform was Darwin 27.3.0 arm64, AppleClang
21.0.0, Release C++20, eight requested threads, unpinned on a shared
machine. The CLI SHA-256 prefixes were `4bead7164ba1` and `8730e82670fd`.
Use separate empty build directories BA and BB. Only the CLI target
was needed for the timed baseline. The patched copy was built in full.

```sh
(cd B && patch -p1 -F0 < "$PATCH")
for arm in A B
do
  "$CM" -S "$arm" -B "B$arm" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG"
  "$CM" --build "B$arm" --parallel 4
done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
```

Verify the input tarball digest
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
before reading members. All 30 files matched the [Linux inventory](handoff-linux-20261225.json)
and all 20 Mosaic and Skew files matched the additional read-only inputs.
The six-case etahour plan hash starts `cefd6b746b40`. For each `fitwall`
archive verify the full companion `archive_sha256` first and every member
against `members`. All 80 matched. Use empty private scratch, allow only
relative regular files and directories, reject traversal, links, duplicate
file destinations and special files, and create each file exclusively.
The following arm indices select production by command identity before
looking at scores. P is the extracted prefix ending in `.aioi`.

| Input directory | Task | Archive SHA-256 prefix | Arm |
| --- | --- | --- | --- |
| mosaic-dna | 137210332.1 | c76604e8d73a | 1 |
| skew-dna | 137210332.2 | a46cbc5f6280 | 0 |
| mosaic-aa | 137210332.3 | 1eb22ee6be3d | 1 |
| skew-aa | 137210332.4 | 79b7049de4db | 0 |

Run this Python 3.12 snippet once per arm as
`python3 replay.py BIN DIR P OUT 90 1000000000000`. Use a fresh OUT
each time. Supply 256 instead of 10¹² for warm-ups and `0 200` for the
no-wall controls. Use the explicit GTR frequencies because an imported
model string would recalculate frequencies from the alignment.

```python
import json, os, subprocess, sys, time
from pathlib import Path

binary, directory, prefix, output, seconds, cap = sys.argv[1:]
d, out = Path(directory), Path(output)
out.mkdir()
m = json.loads(Path(prefix + ".run.json").read_text())["model"]
rates = {k: m["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")}
(out / "rates.json").write_text(json.dumps(rates) + "\n")
dna = m["substitution"] == "GTR+R4"
args = [binary, "infer", "--species-tree", d / "species.nwk",
        "--gene-tree", prefix + ".gene_tree.nwk", "--mapping", d / "mapping.tsv",
        "--alignment", d / "alignment.fa", "--datatype", "dna" if dna else "aa",
        "--model", m["substitution"]]
args += """--reconciliation DTLX --parameter-mode ml --threads 8 --seed 0
           --root-search all --root-support off --traceback-mode off
           --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive
           --spr-batching on --nni-batching positive-start --sequence-seed off
           --x-rate auto""".split()
args += ["--max-evaluations", cap, "--max-rounds", "100000"]
if int(seconds):
    args += ["--max-wall-seconds", seconds, "--dtlx-boundary-wall-fraction", "1e-15"]
args += ["--profile-timing", out / "timing.json", "--prefix", out / "aioi",
         "--progress-log", out / "progress.jsonl", "--progress-interval", "10",
         "--freerate-scale-step", "off", "--dtl-parameters", out / "rates.json"]
fields = [("free-rate-rates", "category_rates"), ("free-rate-weights", "category_weights")]
if dna:
    fields += [("frequencies", "frequencies"), ("exchangeabilities", "exchangeabilities")]
for flag, field in fields:
    args += ["--" + flag, ",".join(format(x, ".17g") for x in m[field])]
with (out / "stdout").open("w") as log, (out / "stderr").open("w") as err:
    start = time.monotonic()
    proc = subprocess.Popen(args, stdout=log, stderr=err)
    _, status, usage = os.wait4(proc.pid, 0)
    wall = time.monotonic() - start
    proc.returncode = os.waitstatus_to_exitcode(status)
print(proc.returncode, wall, usage.ru_utime + usage.ru_stime, usage.ru_maxrss)
assert proc.returncode == 6
j = json.loads((out / "aioi.run.json").read_text())
assert j == json.loads((out / "stdout").read_text())
assert abs(j["final_reconciliation_log_difference"]) <= 1e-6
assert sum(s["evaluations"] for s in j["search_budget"]["stages"]) == j["search"]["evaluations"]
if int(seconds):
    b = j["dtlx_boundary_wall"]
    assert b["reached"] and b["boundary_evaluations"] == 1 and b["main_started"]
    assert b["profile"]["complete"] and b["profile"]["accepted"]
```

## Verification and limits

The patch applied with `patch -p1 -F0` in an independent scratch copy.
All six patched files compared byte for byte with the trial sources.
No offset, fuzz, rejected hunk or trailing whitespace was present.
The Release builds succeeded. The full scratch builds before and after
the change each emitted 100 compiler warnings with matching messages
and source filenames after ignoring line numbers, plus 15 summary
lines. The warnings primarily concern signedness, shadowed variables
and integer-to-floating-point conversions. No new compiler warning was found.

**27/27 focused native tests passed** on the fresh patched build in
58.04 s with no skips. The new tests exercise generation changes and
revisits, ascertainment, detection at 0.93,
penalties, cache and worker limits, allocation failure, deadline and
main-reserve stops, exact charges, backend ownership and the independently
recomputed score. On a repeated 4,096-tip, 257-species tree the graph
performed 1,285 raw joins against 20,471 for each of five uncached dense
evaluations. Both log scores agreed within 10⁻⁸ and corrections were
equal. These counts describe this synthetic fixture only.

An initial test used an optimized comparison that still deduplicated
raw joins. Its score matched but its work assertion failed with 1,285
joins on both sides. Using the independent dense backend retained the
work assertion. Both batched dense and an additional scalar dense check
passed. A simulated stop after two trials spent exactly two charges and
installed no unverified gain. With one more charge a full check accepted
an improvement. An injected allocation failure on a worker discarded
the private graph and left the ordinary cache usable.

**2/4 supplementary Python references passed** in the specified Python
3.12.16 environment with NumPy 2.3.5. Exact X1 through six leaves and
model transfer passed. CTest returned 8 because both AA CLI and FreeRate
independent references stopped on missing `jsonschema` during import.
Their shared pruning module also imports SciPy, absent here. Neither
oracle reached its numerical checks. No network installation was used.
Rerun the four references below in the provisioned development
environment. The two missing results remain open.

```sh
focus='^(model_start_correctness|cpu_budget_correctness|memory_budget_correctness|'\
'memory_budget_contract|dtlx_cache_failure|progress_correctness|progress_contract|'\
'inside_reuse_correctness|spr_stream_correctness|reconciliation_gradient|'\
'rate_reuse_correctness|timing_correctness|timing_contract|'\
'reconciliation_reuse_correctness|msc_eta_contract|terminal_nni_contract|'\
'mad_rooting_contract|analysis_contract|spr_public_compatibility|'\
'parameter_bounds_correctness|ml_bounds_contract|optimizer_workspace_correctness|'\
'x1_scope_correctness|tree_transfer_correctness|positive_recipients_correctness|'\
'paired_recipients_correctness|recipient_ranges_correctness)$'
"$CT" --test-dir BB --parallel 4 --no-tests=error --output-on-failure -R "$focus"
"$CM" -S B -B BB -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
"$CM" --build BB --parallel 4
refs='^(model_transfer_reference|aa_cli_independent_reference|free_rate_independent_reference|x1_exact_reference)$'
"$CT" --test-dir BB --parallel 2 --no-tests=error --output-on-failure -R "$refs"
```

The full suite, Linux comparisons, five-method comparison and
implementation status belong to the parent run. No sanitizer or cluster
runs were made here. Keep this a candidate pending the independent
references and live validation.

## Handoff for independent verification

The patch digest above is unchanged. A fresh scratch application with
`patch -p1 -F0` matched all six files reconstructed from the hunk positions
and contents. Use a separate clean copy for A. In a scratch rollback check,
the local `patch -R` exited successfully but moved the timing session
declaration in `undated.cpp` below the join count loop.

The Release rebuild produced 100 warnings and no errors. All 27 focused
native tests passed again in 102.03 s with no skips. The four Python
references again returned CTest exit 8 with two passes and the same two
import failures. Independent AA and FreeRate checks still require
`jsonschema` and SciPy.

The handoff check confirmed the plan digest prefix, all 30 input hashes,
20 matching input copies, four archive digests and 80 member hashes.
The eight reported J differences and median resource changes agree with
the rounded tables. The timed runs were not repeated. The live one-hour
effect remains unknown.
