# A fitted DTLX start under a wall limit

25 December 2026 JST · aioi 0.1.62-dev · M1/M4/M6 · AIOI_SPEC v0.3.0 §§3, 6–9, 12–13, 15–16 · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20

**Keep this as a trial for independent verification.** Starting from
the same fitted 10,000-tip state, the candidate finished 170.687 log
units higher in one local pair with a 20 s search ceiling. Under a
separate evaluation cap, the extra joint start improved J by 178.916
using the same 199 charges overall.
That gain cost substantially more time. A simulated wall interruption
retained 86.417 of that improvement. J is the sequence log likelihood
plus the log of the summed reconciliation likelihood and any parameter
penalty. The benchmark runs used zero penalty.

In the live 640 s search the candidate completed **one early joint fit**
and gained 222.603 during that fit. The baseline started no main
fits. The searches handed off different trees. The candidate entered
main 623.463 behind and finished 1,009.368 below baseline. The baseline
gained more during main search on its own tree. The live pair cannot
isolate the effect of changing the order of work.

[Candidate patch](../../benchmarks/streamed_spr/dtlx_fitted_handoff.patch)
SHA-256 `db75c41b31f13a600f3d5c749ec5f97ab7f2950e3247329f9af12a7046f36d75`.
A is snapshot `d835a181` with [transfer_handoff_eta.patch](../../benchmarks/streamed_spr/transfer_handoff_eta.patch)
applied. B adds only the candidate. The [earlier Linux schedules](refine-linux-20261225.md#etahour--3600-s--integrated-probe)
motivated the experiment. All measurements below are local. The final
review used the saved timings and repeated the builds and focused checks.

## What changes

The CLI already carries the best rooted tree, lengths, substitution model
and D/T/L owner through the boundary. It profiles η first. In A, main
charges another initial score, then starts branch sweeps, proposal screening
and sequence fitting. Five improving rounds can precede joint estimation.

B uses the following additional conditions for the early start.

* The existing automatic DTLX ML wall policy must actually stop the primary
  η-zero search. In this snapshot eligible timed searches default to
  `0.975`. A numeric fraction can override it. Explicit `off` and runs
  without a wall limit bypass the new start. The primary search must
  have completed at least one full estimator call. A sequence fit alone
  is insufficient. A later interrupted fit can
  leave a newer committed incumbent. A deadline reached during an alternate
  seed cannot inherit the primary fit flag.
* The incumbent is finite with T > 0. The existing handoff profile must
  have completed with a checked improvement or retained the incumbent.
  This admits η = 0. The sequence-seed profile has its original priority.
* Dispatch requires constant undated GTR+R4 or LG+R4, eight or more
  requested threads, branch optimization, adaptive SPR, all roots and the
  legacy rate optimizer. MAD, local MSC selection, an initial substitution
  screen callback, explicit cache settings, CPU limits and memory limits
  keep the previous path. There must be at least 200 main evaluations and
  10 seconds left **after** profiling. These are admission heuristics.
  They cannot guarantee completion.

The new `dtlx_main` start reuses the committed joint score at zero charge.
The sequence likelihood, branches, topology and root stay fixed during
a four-dimensional Nelder–Mead fit of D, T, L and η. The start is the
origin in local coordinates bounded by ±1. Each axis scales with its
incumbent value floored at 0.001. The first T step points down to explore
a trade with η. The initial simplex step is 0.15. Rates stay in [0,20]
and η in [0,1]. The limit is 24 iterations, with the existing simplex
stopping rules. Trials use the ordinary estimator's exact score, penalties,
mapped topology and rate keys, bounded cache, parallel eligibility and
serial resource fallback.

A pending gain above 1e−8 gets a separate charged full-tree check after
trials 8 and 24, at completion, or when one charge remains. Each check
uses a freshly constructed reconciliation backend without trial memo or
worker rows. The unchanged sequence kernel can reuse valid data. A
nonfinite check or disagreement over 1e−7 is a numerical error. Only a
checked gain above 1e−8 installs the backend, rates, η and score together.
Every trial and check polls the budget first. In-flight work may overrun.
An interrupted fit returns the last checked state. Later search must retain
its objective within 1e−8. The ordinary final verification still uses fresh
sequence pruning and independent dense reconciliation outside the search cap.

`dtlx_boundary_wall.joint_handoff` records trials, charged checks, accepted
updates, starting and returned J and completion. Main fit counts include
this bounded joint call. Its completion does **not** certify convergence or
completion of the ordinary multi-start ML fit. Progress marks each
`dtlx-joint-verified`. The main trace records `dtlx-joint-fit` or
`dtlx-joint-budget` with cumulative charges, including earlier stages. A
subsequent interrupted sequence fit records `sequence-parameters-budget`.
The existing `search.parameter_schedule` label describes the ordinary
schedule. Use the joint record and trace to identify the extra start.

The fit has a cost. B leaves the normal branch, proposal, substitution,
multi-start, endpoint and topology schedule in place after the joint
start. In particular, the first ordinary multi-start remains available.
This matters when the boundary stopped mid-refinement. A short wall tail
can lose branch or topology work. No result here establishes an optimal
order, a faster likelihood kernel, better topology accuracy or a general
wall-limited win.

## Matched fitted-state replay

The standalone probe in the patch loads A's final Mosaic DNA tree and
model from the CLI run below, including the returned η. This is a
controlled replay of **main initialization** on a fitted positive-T
incumbent. It does not reconstruct the earlier Linux tree or the exact
instant of the live handoff. Both probes first reproduce the saved J to
1e−7. Each runs the actual main search with a 200-evaluation cap, a
nonbinding 120 s ceiling and eight requested threads. The next branch
trial reserves a verification slot. Both stop at 199 charges, four
accepted branch updates and zero completed neighborhoods.

| Arm | First action and cost | Checked final J | D | T | L | η |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | initial, 1 | −4901976.739338736 | 0.158448001 | 0.009145068 | 0.063518047 | 0.034611134 |
| B | joint, 47 trials + 3 checks | −4901797.823584237 | 0.143657670 | 0.008057001 | 0.024731437 | 0.037011279 |

The common initial J was −4901976.739338825. B accepted all three checks
and finished its joint start at −4901797.823584327. The two endpoints
agreed with fresh pruning and independent dense reconciliation to 1e−9.
The two schedules spent their charges on different operations. A spent
198 charges on branches and B spent 149. A rate trial can involve the
entire reconciliation, while a branch trial can use a single edge.

Each probe ran in a fresh process. An excluded AB warm-up preceded AB
and BA measured pairs. The replays ran serially with no other job from
this experiment active. Within each arm the warm-up and both repeats
had byte-identical stdout including scores, parameters and traces.
Main excludes setup and final verification. Process columns include both.
Times are seconds. Peak is whole-process MiB and includes simultaneous
live and reference sequence kernels in the standalone probe.

| Pair | Arm | Main wall | Main CPU | Process wall | Process CPU | Peak |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | A | 0.0104 | 0.0137 | 21.86 | 31.74 | 7132.0 |
| 1 | B | 27.2585 | 129.2739 | 49.24 | 161.14 | 7194.2 |
| 2 | B | 27.2291 | 129.0239 | 49.40 | 161.23 | 7200.4 |
| 2 | A | 0.0099 | 0.0133 | 22.26 | 32.27 | 7120.8 |

### Common wall ceiling on the same fitted state

After the capped replays I used the same fixture for one AB pair with
a 20 s main limit and 10¹² evaluations. Both stopped on wall time.
Only the search stage runs on that clock. Final reference checks still
run in full. The charge counts and time in flight can differ.

| Arm | Charges | Main wall | Main CPU | Process wall | Process CPU | Peak | Verified J | ΔJ from start |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 200,865 | 20.0146 | 95.4057 | 42.53 | 127.56 | 7146.2 | −4901974.603262 | +2.136077 |
| B | 37 | 20.2181 | 94.2768 | 42.56 | 126.34 | 7149.8 | −4901803.915923 | +172.823416 |

A gained 2.136. Its last trace entry at 200,285 preceded the stop by
580 further charges. B interrupted the joint fit after 35 trials and two
checks. It returned the last verified gain of 172.823 with
`dtlx-joint-budget` at 37. This single pair isolates the order of work
on one saved state. It gives no estimate of variation across families.

A separate B replay made the wall clock expire at the poll after trial 16.
It emitted one `dtlx-joint-budget` action at 17, with one check and zero
branch updates. The independently checked J was −4901890.322547450.
Measured main wall was 10.173 s, CPU 43.562 s and process peak 7333.6 MiB.
An earlier concurrent run returned the identical score, parameters and
trace. The injected stop tests retention and accounting only.

## Live CLI runs

On macOS 27.3.1 arm64 with AppleClang 21.0.0, A and B used the same
Release flags and pinned BEAGLE sources. Each process requested eight
threads. Whole-process wall includes startup, post-search verification,
diagnostics and output. CPU is user plus system seconds. RSS is peak bytes
divided by 2²⁰. A and B ran sequentially within a pair, once each without
warm-up. Builds, checks and smaller experiments overlapped parts of the
large searches. There was no affinity control. These are feasibility and
scheduling observations under equal ceilings. Different boundary progress
precludes attributing endpoint differences to the change alone.

### Mosaic DNA with all 10,000 tips

The full input has 1,000 species and 1,536 GTR+R4 sites. I used the
etahour explicit policy command with 640 s and fraction 0.875. This
targets 560 s from analysis entry and leaves a nominal 80 s. Both
searches used a 10¹² evaluation ceiling and 100,000 rounds per start.
Both exited 6 on the global wall limit.

| Arm | Wall s | CPU s | Peak MiB | Boundary | Profile + check | Main | Total charges | Main fits started/completed | Final verified J |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| A | 673.68 | 2480.29 | 4337.8 | 6,218,173 | 17 + 1 | 810,641 | 7,028,832 | 0/0 | −4901976.739339 |
| B | 672.31 | 2348.63 | 4271.7 | 6,055,293 | 18 + 1 | 636,066 | 6,691,378 | 1/1 | −4902986.106957 |

A completed two boundary fits and interrupted a third. Its η-zero J was
−4903523.027359. The handoff accepted η = 0.034611134 at J =
−4902693.833926. Main entered at the same score. Its first sweep gained
564.038 and its sequence fit 0.013. The second branch sweep gained
153.043. Accounting for the root change, main gained 717.095 without
a joint fit. Search used 641.167 s, including 1.167 s of in-flight
overrun, followed by 19.514 s of independent verification.

The first 25 ordered trace entries matched through evaluation 5,933,380
and J = −4904231.753000. Both had completed joint boundary fits at
3,596,596 and 4,517,481. A then committed another SPR batch and began
the interrupted fit. B stopped after a single SPR at J = −4904161.690019.
The candidate entered main at −4903317.296842 and η = 0.036823931,
623.463 units behind A before the new schedule could act.

B's first three checked states arrived at main charges 9, 26 and 46,
respectively 6.89, 15.79 and 26.05 s after main entry. Their J values
were −4903212.630378, −4903098.539399 and −4903094.693717.
The 43 trials and three checks put `dtlx-joint-fit` at cumulative
evaluation 6,055,358. The two branch passes, sequence fit and root update
gained a further 108.587. B returned T = 0.007639821 and η = 0.046623395.
It used 641.641 search seconds and 18.441 verification seconds.
Both processes reported eight threads. The two searches accepted 146
and 131 SPR moves respectively. Their different workloads leave both
end-to-end speed and the effect on final J unresolved.

### Smaller live controls

I also used deterministic induced subtrees. For each input retain species
whose numeric suffix is divisible by 32, all their genes and the first
192 alignment columns. Preserve child order and names, remove empty
subtrees, contract unary paths by adding lengths, and write retained
edges to six decimal places. Discard the incoming gene root edge and
keep any explicit species stem. Run the same plan with 40 s and
fraction 0.70. The pairs ran AB, BA and AB in table order. Actual thread
counts below are the reported runtime maxima.

| Case, genes | Arm | Threads | Wall s | CPU s | Peak MiB | Charges | Main fits | Verified J |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Skew AA, 272 | A | 4 | 40.36 | 67.58 | 658.8 | 566,444 | 1/0 | −48407.280184 |
| | B | 4 | 40.44 | 64.70 | 715.2 | 532,752 | 1/1 | −48407.280953 |
| X1-A AA, 349 | A | 6 | 40.36 | 69.63 | 780.4 | 463,693 | 1/1 | −40755.003475 |
| | B | 8 | 40.37 | 63.47 | 750.4 | 348,456 | 1/1 | −40755.000582 |
| Mosaic DNA, 286 | A | 8 | 40.29 | 90.63 | 484.2 | 3,352,925 | 2/2 | −34748.385716 |
| | B | 8 | 40.31 | 108.83 | 442.0 | 3,621,249 | 2/2 | −34748.385716 |

* Both Skew searches completed two boundary fits and retained η = 0 at
  J = −48408.379899. B charged 42 joint trials and two checks, accepted
  both and reached −48408.365308. The next trace included branch and
  substitution work. A ended 0.000769 higher after an interrupted
  ordinary fit. A better checked start does not guarantee a better endpoint.
* Both X1-A searches had two completed boundary fits. Both returned T = 0,
  η = 0.133814273. B used ordinary initialization. Both Mosaic boundaries
  stopped naturally at 2,468,421 evaluations and J = −34748.397421.
  They took the ordinary main path and attempted positive restarts.
* An earlier pilot retained suffixes divisible by eight. On 1,381-gene
  Skew AA (55 s, 0.75, AB) and 1,184-gene Mosaic DNA (40 s, 0.70, BA),
  none of the four searches completed a boundary fit. They used ordinary
  initialization with T = 0.1. A/B wall, CPU and peak MiB were
  61.22/63.34, 94.82/94.88, 567.2/529.6 and 43.71/46.47, 47.38/45.33,
  150.1/133.3 respectively. These pilots preceded the final downstream
  monotonicity check and interrupted sequence trace. All four took the
  ungated path. No timing or accuracy claim uses the pilots.

## Verification and limits

On the 286-gene Mosaic input I compared A and the final B with an
evaluation ceiling of 10,000 and a 90 s nonbinding wall. I used explicit
`off`, omitted both timing options, forced a one-score boundary with
`1e-15`, and set a nonbinding `0.975`. A fifth control used 199
evaluations, omitted the fraction and used `--nni-batching off`.
The first 199-cap invocation with `positive-start` correctly exited 3
in both arms with identical diagnostics. All five supported pairs matched
exactly on model, scores, search, budget stages, DTLX initialization,
X1 diagnostics, warnings, verification difference, Newick, ordered search
trace and species quality. No extra joint start appeared. The forced
profile accepted positive η but had no prior full fit.

All 22 supported CLI runs in the comparisons returned feasible exit 6.
Twelve stopped on wall and ten on evaluations. Four earlier invocations
repeated the `off` and untimed controls and matched their corresponding
results. Counting those repeats gives 26 feasible returns in the saved
records, with 14 evaluation stops. None failed or timed out externally.
Each stage respected its cap. Stage sums, search totals and final progress
counts matched. Traces stayed within the ledger and monotone to 1e−7.
The last acceptance can precede exhaustion. Both new live joint traces
matched their profile offsets plus every trial and verification. All
stdout records matched the saved run JSON. The maximum absolute final
reconciliation difference was 3.602 × 10⁻¹⁰. Stderr was empty.
Each result included one complete-detection notice per species plus
five warnings on the search heuristic, traceback and output scope,
shortlists, assumed detection and unused species branch lengths.

For the final check I applied both patches in order to fresh scratch
copies with `patch -p1 -F0`. Both integrated source hashes below matched.
The candidate changed nine files under `src`, `include` and `tests`,
including two new files. There were no rejects or trailing spaces.
Both production trees matched the corresponding measured sources.
The archive and plan matched their SHA-256 digests and all 30 extracted
files matched both the Linux inventory and the earlier local inputs.
I checked the saved replay scores, charges, repeated stdout and fixture
hashes and rebuilt all five replay binaries. I did not repeat the long
searches. The five supported control pairs on the rebuilt CLIs matched
each other and the original results on the fields listed above. Both
199-evaluation `positive-start` checks again returned exit 3.

The final Release builds each passed 22/22 focused native tests with
zero skips. CTest took 74.09 s on A and 72.76 s on B. The new rate
reuse regression checks fit eligibility, tiny budgets, penalized scoring,
a corrupt cached score, wall expiry just before and after a check, trace
cost, dense reconciliation, independent sequence pruning and continuation
through later branch, sequence and multi-start work. Both clean builds
reported the same 100 compiler warnings, mainly conversions and shadowing.
An initial development build failed when moving the search body separated
it from its private access grants. The patch moves the corresponding
friend declarations with the implementation.

The final development reference run with Python 3.12.16 and NumPy 2.3.5
passed 2/4 in 2.27 s and returned CTest exit 8. Model transfer and
exact X1 passed on all three attempts. The first scratch tree lacked
the AA helper. With the repository helpers present, AA CLI and FreeRate
both stopped at import time on missing `jsonschema`. Their shared helper
also imports SciPy, absent from the supplied offline runtime. Both
numerical checks remain open.

The standalone replay initially assumed every branch scan consumed all
200 charges. Both traces showed the reserved, unused last slot. The final
probe checks the legal reservation, last action, exact trace charge,
joint ledger and independent score. The measured pairs additionally
require exactly 199 in each arm.

The parent run owns the full suite, Linux comparisons, five-method
refresh and implementation status. For independent verification, compare
both orders from identical positive-T handoffs, including a tree just
after an SPR batch where branch work may be especially valuable. At
the existing 3,600 s ceiling record the boundary J, main entry J, first
checked gain, final J, RF and work displaced by the joint fit. Retain
zero-T and ungated controls. The two dependency-blocked references also
remain for integration. This trial includes no sanitizer or cluster runs.

## Reproduction

Use fresh private scratch directories. Set `SRC` to the supplied snapshot
containing both patch files, `BG` to the pinned BEAGLE source at
`615c85312953c7febffc0d79b213d060e5302412`, `CM` and `CT` to CMake and
CTest 3.31.8, `PY` to the supplied Python and `ARCHIVE` and `PLAN` to the
approved archive and etahour plan. Use absolute paths in those variables.
Keep the snapshot read-only. The input inventory is in
[the Linux receipt](refine-linux-20261225.json).

```sh
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
P="$SRC/benchmarks/streamed_spr"
(cd "$P" && shasum -a 256 -c - <<'HASH'
0a08b8959b9d5085a137c147c7a73fac6ca41f1c68e511b22367c4a1719cc725  transfer_handoff_eta.patch
db75c41b31f13a600f3d5c749ec5f97ab7f2950e3247329f9af12a7046f36d75  dtlx_fitted_handoff.patch
HASH
)
mkdir A
for name in CMakeLists.txt CMakePresets.json cmake include src tests assets schemas \
            examples licenses dependencies.lock.json README.md LICENSE THIRD_PARTY_NOTICES
do
  cp -R "$SRC/$name" A/
done
(cd A && patch -p1 -F0 < "$P/transfer_handoff_eta.patch")
(cd A && shasum -a 256 -c - <<'HASH'
bb91932a8414d59e2fd148fc1ceb6ea791f3d6a1ddb9a45f68349e6c54753149  src/search/nni.cpp
9dd73e143e162758942acd5deba37c97c453d9115b5a17f6affa0d9fe26cec01  src/cli/analysis.cpp
HASH
)
cp -R A B
(cd B && patch -p1 -F0 < "$P/dtlx_fitted_handoff.patch")
(cd B && shasum -a 256 -c - <<'HASH'
6236e84ce9c42bf5ba2e348d248a198c444fc0527930b1d580d997fcd2c4dbb1  src/search/nni.cpp
a118f71a21e711852d1b62aaadc0283f1f87229e712c45170bacb4a7e0180b8f  src/search/parameters.cpp
f2371369ec63e27c199fd64c6f36c13f1431a5834466ab6954a0d39313472148  src/cli/analysis.cpp
HASH
)
cp -R "$SRC/reference" B/
mkdir -p B/benchmarks/generax
cp "$SRC/benchmarks/generax/edge_speed_aa_verify.py" "$SRC/benchmarks/generax/trees.py" B/benchmarks/generax/
"$CM" -S A -B BA -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$CM" -S B -B BB -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BEAGLE_SOURCE_DIR="$BG" \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
for d in BA BB
do
  "$CM" --build "$d" --parallel 4
done
"$PY" - "$ARCHIVE" "$PLAN" "$SRC/docs/validation/refine-linux-20261225.json" <<'PY'
import hashlib, json, pathlib, sys, tarfile
archive, plan, receipt = map(pathlib.Path, sys.argv[1:])
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(plan) == "cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6"
assert digest(archive) == "fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0"
files = {f"{case}/{name}": sha for case, info in json.loads(receipt.read_text())["inputs"].items()
         for name, sha in info["inventory"].items()}
with tarfile.open(archive, "r:gz") as t:
    assert len(t.getmembers()) == len(files) == 30 and set(t.getnames()) == set(files)
    for m in t.getmembers():
        p = pathlib.PurePosixPath(m.name)
        assert m.isfile() and not p.is_absolute() and ".." not in p.parts
    t.extractall("data", filter="data")
for name, sha in files.items():
    assert digest(pathlib.Path("data") / name) == sha
PY
```

The CLI reproduction uses macOS time reporting. The measurements used
Python's monotonic elapsed time and child resource usage. Use fresh output
prefixes. The main fixture uses `mosaic-dna`. For the smaller runs select
the matching data, type, model, time and fraction from the description above.

```sh
set -eu
D=data/mosaic-dna
for arm in A B
do
  mkdir "run$arm"
  rc=0
  /usr/bin/time -l "B$arm/aioi" infer --species-tree "$D/species.nwk" \
    --gene-tree "$D/start.nwk" --alignment "$D/alignment.fa" --mapping "$D/mapping.tsv" \
    --datatype dna --model GTR+R4 --reconciliation DTLX --parameter-mode ml \
    --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
    --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
    --nni-batching positive-start --sequence-seed off --x-rate auto \
    --max-evaluations 1000000000000 --max-rounds 100000 --max-wall-seconds 640 \
    --profile-timing "run$arm/timing.json" --prefix "run$arm/out" \
    --progress-log "run$arm/progress.jsonl" --progress-interval 10 \
    --freerate-scale-step off --dtlx-boundary-wall-fraction 0.875 \
    > "run$arm/receipt.json" 2> "run$arm/time.log" || rc=$?
  test "$rc" = 6
done
```

Use a POSIX shell such as `sh` for the command blocks.
The replay needs both CLI files under the common A prefix. The measured
`out.gene_tree.nwk` SHA-256 was
`a1c633619947e59147eb5586d2eea2d0794de2535e9bf0cf667d81552e7112e2`.
The `model` object hashed to
`f202daa72d759fff1898d33a0242ac6bf860e2f5e81357c4924cf071eb618523`
with Python sorted-key JSON, UTF-8 and compact separators. A fresh wall
run can give a different start. Verify positive transfer, the input J,
the two actual charges and the independently verified return before
comparing. The injected stop expects a gain at the first checkpoint.

```sh
set -eu
for tag in A B cut wallA wallB
do
  arm=B
  flag=
  if test "$tag" = A
  then
    arm=A
    flag=-DAIOI_FITTED_BASELINE
  elif test "$tag" = cut
  then
    flag=-DAIOI_FITTED_INTERRUPTION
  elif test "$tag" = wallA
  then
    arm=A
    flag="-DAIOI_FITTED_BASELINE -DAIOI_FITTED_TIMED"
  elif test "$tag" = wallB
  then
    flag=-DAIOI_FITTED_TIMED
  fi
  c++ -O3 -DNDEBUG -std=c++20 $flag -I"$arm/include" \
    B/tests/unit/fitted_handoff_replay.cpp "B$arm/libaioi_core.a" \
    -L"B$arm/lib" -lhmsbeagle -Wl,-rpath,"$PWD/B$arm/lib" -o "probe$tag"
done
for i in 0 1 2
do
  order="A B"
  if test "$i" = 2
  then
    order="B A"
  fi
  for arm in $order
  do
    ./probe"$arm" data/mosaic-dna runA/out > "$arm$i.out" 2> "$arm$i.err"
    cmp "$arm$i.out" "${arm}0.out"
  done
done
for tag in wallA wallB cut
do
  ./probe"$tag" data/mosaic-dna runA/out > "$tag.out" 2> "$tag.err"
done
```

Each stderr record gives main wall seconds, main CPU seconds and process
peak bytes. Run all three check groups and preserve the first failure.

```sh
rc=0
check_group() {
  "$CT" --test-dir "$1" --no-tests=error --output-on-failure -R "$2" || {
    status_code=$?
    if test "$rc" = 0
    then
      rc=$status_code
    fi
  }
}
focus='^(model_start_correctness|cpu_budget_correctness|memory_budget_correctness|'\
'memory_budget_contract|dtlx_cache_failure|progress_correctness|progress_contract|'\
'inside_reuse_correctness|spr_stream_correctness|reconciliation_gradient|rate_reuse_correctness|'\
'timing_correctness|timing_contract|reconciliation_reuse_correctness|msc_eta_contract|'\
'terminal_nni_contract|mad_rooting_contract|analysis_contract|spr_public_compatibility|'\
'parameter_bounds_correctness|ml_bounds_contract|optimizer_workspace_correctness)$'
check_group BA "$focus"
check_group BB "$focus"
check_group BB '^(model_transfer_reference|aa_cli_independent_reference|free_rate_independent_reference|x1_exact_reference)$'
exit "$rc"
```
