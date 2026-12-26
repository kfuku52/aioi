# Reusing outside messages in positive-transfer SPR

26 December 2026 JST · aioi 0.1.65-dev · supplied snapshot `89289708` · M4/M6
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3–4, 6, 8, 12–13, 15–16 and A.1 · RQ-04–06, RQ-09–12, RQ-16–18, RQ-20

[Standalone patch](../../benchmarks/streamed_spr/transfer_graft_work.patch) · SHA-256
`825548d87efc1f8e0579b40e08e4f9211e9c02523ca15e19fb0b3cc15d8f3643`

**All eight measured pairs used less wall time and CPU at the
same 2,581,000 evaluations.** Median paired wall savings were
50.53% and 38.62% on Mosaic and Skew DNA, and 17.32% and 14.87%
on Mosaic and Skew AA. All 24 returns matched within each case on
scientific outputs and work. The patch reuses exact outside messages
at the cost of extra memory. These are local eight-thread endpoint
prefixes. Linux performance and six-hour ML effects remain open.

## Where the time went

The [Linux handoff](handoff-linux-20261225.md) and [six completed searches](handoff-endpoints-20261226.md)
describe historical 0.1.62-dev snapshots. The separate four gapped
21,600 s Shirokane searches in `deep26-summary.json` all returned partial
incumbents after handoff. Their final η was zero with positive transfer
and loss. The historical label `4001ccfb` was revised to `d3125649`.
These returns supply fitted endpoints. The intermediate boundary rounds'
parameters cannot be recovered from them.

On Mosaic and Skew DNA the records show 1.232 and 1.361 billion
topology candidates with 1,280.06 and 1,233.67 s in `spr_midpoint_scoring`.
AA spent 9,247.47 and 8,964.07 s there and recorded 219,473,969 and
196,696,876 dominated positions. The separate GCC 13.2, Xeon 6966P-C
eight-core `cold26b-summary.json` A medians after warm-up were 47.14
and 48.50 s wall on DNA (6.27 and 5.41 s midpoint) and 162.09 and
161.00 s wall on AA (90.19 and 92.18 s midpoint). None of those times
enters a local speed ratio. Subtracting midpoint time also leaves setup,
NNI, verification and other work in the difference.

For these fixed replays, `scan_spr` in `src/search/nni.cpp` constructs
`large` on the unfiltered, full-pattern four-category FreeRate path.
The tree is binary with 10,000 genes, default inside limits, 1,999
species states, η = 0, no MAD rooting and no explicit memory plan.
`SprDtlNeighborhood::supports` requires optimized undated DTL with
inside reuse, a nontriangular factor and tree elimination. Here the
positive transfer rate selects this factor. The cap permits the broad
`screen_large` path. With fixed parameters and branches, the search
uses the incumbent comparison. It requests a reconciliation score
from `SprNeighborhoodStream::next` before filtering sequence work.
An absent score leaves the floor open. A contender in the existing
recheck band still faces the ordinary evaluation.

The `dtl_graft_scoring` scope for the separate graft scorer misses
this stream. In a scratch-only trace of A on Mosaic DNA I timed all
313 refills with the monotonic clock. They took 33.92 s, including
1.50 s to copy and advance the trial cursor and 0.53 s to prepare the
workspace. Of 270 nonempty distinct-score blocks, 241 used eight
workers. Summed across lanes, 158.73 elapsed seconds included 33.37
assembling outside sources, 98.94 in `solve_graft_transposed`, 8.58
normalizing outside results and 14.85 evaluating the target source
and ordered dot product. The rebuilt inside paths and target marking
used 1.70 lane seconds. Lane times overlap and include scheduling
delays. Instrumentation was absent from the measured binaries.

## Exact reuse and its limits

On a separate diagnostic pass I compared every distinct target's
normalized outside vector to the original tree at the same node.
**1,911,623 of 1,957,871** matched byte for byte on Mosaic DNA and
**1,750,535 of 1,811,867** on Skew DNA. A pruned path can recover
the same normalized vector while retaining a different log scale.
This observation motivated caching the result of a certified solve.

* The patch leaves the solver and sequence code untouched. On the
  first successful workspace construction, an unrestricted binary
  stream needs a remaining allowance of at least 32 times the number
  of gene-tree nodes to justify setup. This is an amortization choice.
  Shorter budgets, radius scans, NNI, triangular models and explicit
  memory plans get no new table.
* One original-tree traversal builds immutable rows in breadth-first
  order using the existing adjoint source, transposed factor, residual
  checks and normalization. Each row stores its own log normalization
  increment, starting from scale zero. The table belongs to one tree
  and model generation. Workers read it only after construction.
* A fresh adjoint can enter reuse only on an exact byte comparison
  against a full reference vector. An already reused step supplies
  the same guarantee by induction. To cross an edge, its child must
  be unchanged and the opposite child must still use its original
  inside row and recipient means. Suppression, a rebuilt opposite
  subtree, a missing entry or a failed match takes the ordinary step.
  These tests ensure the identical inputs to the linear solve. They
  require no assumption about how often exact matches occur.
* Reapply `(parent log scale + sibling log scale) + log normalization`
  in that order. The zero vector retains negative infinity. Copying
  a cumulative scale from the original tree would change the result.
  The target source, ordered dot product, log, copy-count correction
  and ascertainment still execute as before. All histories remain
  summed. Candidate enumeration, 8,192-position blocks, tie order,
  screening margins, budget charges, incumbent checks and independent
  final verification are unchanged.
* The original 384 MiB admission test remains. The extra table uses
  the unused part of that row allowance after counting actual inside,
  recipient and retained count capacities, row objects and the new
  table slots. A matching last binary64 word only suggests a base
  row. Fewer than 32 differences can be recorded as exact index and
  value pairs against one full row. Every word is checked before
  storing a delta. Larger differences retain a full row. A full
  allowance stops insertion, leaving the remainder uncached. The
  allowance excludes temporary work, allocation overhead and the
  rest of the search. Process RSS can rise.
* Setup polls the existing deadline per node. Allocation or numerical
  failure in optional preparation discards the table. A scoring
  allocation failure frees optional storage and propagates, keeping
  the original cursor available for retry. The usual numerical and
  short-block fallbacks remain. An early prototype incorrectly retried
  a failed worker inside the scorer. The fault test exposed this and
  the final patch propagates the error. No timing claims use that build.

### Observed work on the DNA endpoints

Scratch instrumentation counted worker calls below the group anchors
in the full fixed CLI runs. A step is one outside child, including
intermediate nodes traversed for a target. Setup and anchor work are
separate. These counts exclude work to construct the diagnostic reference tree.

| Case | A worker solves | B reused steps | B worker solves | B table rows / 19,999 | B replays from deltas |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 1,987,633 | 1,813,287 | 174,346 | 18,517 | 548,420 |
| Skew | 1,841,789 | 1,776,804 | 64,985 | 19,999 | 824,440 |

Mosaic exercised the capacity fallback, with 124,226 fresh steps
at uncached children. To repeat the score audit, append each
`block_.values` as native doubles just after publishing the block in
`SprNeighborhoodStream::next`. Compare the concatenated files from
A and B byte for byte, without sorting. Both 20,488,024-byte streams
per case matched, including duplicate cut and target scores. SHA-256
prefixes were `deacfb65aae5d113` and `04e350411393d50b`, respectively.
These are 2,561,003 reconciliation values per case, before sequence
screening. The AA checks below compare returned results and work.

## Matched endpoint prefixes

A is the supplied source. B adds only this patch. Each process used
eight aioi threads on the same shared machine. Runs were serial and
unbound. The four cases ran in table order in each of three passes,
one warm-up and two measured passes in opposite orders. Each entry
shows A / B regardless of launch order. Wall spans process launch to
exit. CPU is user plus system. Peak is Darwin child maximum RSS in
GiB. Midpoint is the inclusive `spr_midpoint_scoring` time.

| Case | Order | Wall s | CPU s | Midpoint s | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic DNA | AB warm | 52.43 / 31.23 | 171.00 / 65.26 | 6.39 / 6.87 | 12.71 / 12.91 |
| Mosaic DNA | BA | 51.22 / 24.70 | 169.21 / 65.00 | 5.17 / 5.59 | 12.71 / 12.91 |
| Mosaic DNA | AB | 59.06 / 29.96 | 162.74 / 66.08 | 7.18 / 6.26 | 12.71 / 12.91 |
| Skew DNA | BA warm | 43.34 / 26.62 | 158.98 / 58.46 | 5.85 / 6.32 | 12.69 / 12.83 |
| Skew DNA | AB | 55.90 / 40.95 | 153.05 / 58.07 | 8.11 / 9.36 | 12.68 / 12.84 |
| Skew DNA | BA | 58.94 / 29.18 | 155.59 / 58.48 | 8.25 / 6.35 | 12.68 / 12.84 |
| Mosaic AA | AB warm | 219.97 / 162.60 | 424.80 / 308.99 | 135.19 / 113.52 | 14.01 / 16.21 |
| Mosaic AA | BA | 257.35 / 240.90 | 413.97 / 317.73 | 155.71 / 170.00 | 15.35 / 13.11 |
| Mosaic AA | AB | 221.17 / 158.67 | 409.93 / 308.53 | 139.06 / 111.71 | 19.59 / 19.79 |
| Skew AA | BA warm | 173.49 / 155.72 | 415.69 / 300.51 | 107.11 / 104.23 | 11.40 / 19.70 |
| Skew AA | AB | 231.67 / 197.37 | 406.21 / 313.62 | 141.64 / 137.45 | 19.53 / 18.42 |
| Skew AA | BA | 143.02 / 121.67 | 389.65 / 295.12 | 85.41 / 84.34 | 19.55 / 19.71 |

The summary shows arm medians excluding warm-ups. Saved is
100 × (1 − median within-pair B/A), calculated before rounding.
Outside is the median of each process's wall time less its inclusive
midpoint time. It includes verification and is an imperfect proxy
for the interval of interest.

| Case | Wall s | Wall saved | CPU s | CPU saved | Outside s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 55.14 / 27.33 | 50.53% | 165.97 / 65.54 | 60.49% | 48.96 / 21.40 |
| Skew DNA | 57.42 / 35.06 | 38.62% | 154.32 / 58.28 | 62.24% | 49.24 / 27.21 |
| Mosaic AA | 239.26 / 199.79 | 17.32% | 411.95 / 313.13 | 23.99% | 91.88 / 58.93 |
| Skew AA | 187.34 / 159.52 | 14.87% | 397.93 / 304.37 | 23.53% | 73.81 / 48.63 |

CPU was more stable than wall time. For example, on Mosaic AA the
first measured B process spent 14.29 s longer in midpoint than A.
In the other order it spent 27.35 s less. No change to sequence
dispatch or sequence work accounts for this variability. Treat the
two paired measurements as local observations.

The main tradeoff is additional resident storage and one serial
setup pass. DNA peak RSS rose by about 0.20 GiB on Mosaic and
0.16 GiB on Skew. The warm Skew AA pair reported 11.40 / 19.70
GiB and the first measured pair 19.53 / 18.42 GiB. Even within
one B process on Mosaic AA, periodic SPR RSS samples ranged from
4.65 to 12.39 GiB. The second measured B process stayed between
19.77 and 19.79 GiB in those samples. Sequence work counters matched.
The within-arm variation exceeds the entire row allowance, so these
data cannot isolate the patch's contribution to AA peak RSS.

### Correctness

All 24 processes returned feasible partial incumbents at the
evaluation cap (exit 6). None failed, went missing, timed out or
hit the wall ceiling. Each recorded one round, 2,581,000 evaluations,
19,996 NNIs, 2,561,003 streamed SPR scores, no branch updates, no
root candidates and one final verification. No full neighborhood
finished. The profile's 7,683,010 SPR cursor emissions include
lookahead and readout. They are distinct from evaluation charges.

| Case | Sister reuses | Dominated | Final J | Verification Δ | Tree SHA-256 | Trace SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Mosaic DNA | 603,132 | 2,561,001 | -4897232.820889207 | -3.42e-10 | `d416f5c63f4b` | `7af754f1c499` |
| Skew DNA | 749,136 | 2,561,002 | -4839816.25628699 | -2.91e-11 | `b7b94231308b` | `6b51d6118030` |
| Mosaic AA | 601,896 | 2,559,126 | -4247386.085968378 | -8.73e-11 | `32e2b0899be3` | `09f35ec05a18` |
| Skew AA | 785,493 | 2,558,896 | -4184095.3687132937 | -3.27e-11 | `6d0b21724afb` | `0369b173ed96` |

J is the sequence log likelihood plus the log of the summed
reconciliation likelihood, with zero prior. Δ is the reported final
reconciliation log difference against a fresh uncached batched
dense LU verification. Hashes show the first 12 hex digits of the
complete Newick with branch lengths and raw `search.jsonl`.
The search counts matched each case's historical fixed-work plan.
Skew AA accepted one SPR move. Each other case accepted one NNI
move. A preliminary audit had assumed zero accepted SPR moves on
all four cases. Checking the Skew AA receipt resolved the discrepancy
and the corrected audit compares every case to its own recorded counts.

Within each case the audit compared tree bytes, trace bytes, species
quality, full scores, search, budget stages, model, substitution matrix,
reconciliation state, verification difference and all SPR and NNI
counters across both arms and repeats. Each run's stdout, diagnostics
and run JSON agreed. Each emitted the same 1,005 run warnings, including
1,000 species-specific notices for complete detection, and no stderr.
Run paths, time and RSS vary. Thread-local timing and model counters
also depend on which cut groups the caller takes from the shared
queue. The structured solve count on the caller's model and the
recipient and tree-solve timing counters varied. These counters do
not count consumed placements.

## Reproduction

Use clean copies A and B of the supplied source in scratch, an empty
output directory OUT, CMake and CTest 3.31.8 and the local pinned
BEAGLE source BG at `615c85312953c7febffc0d79b213d060e5302412`.
The native build needs no Python. The comparison used AppleClang
21.0.0 C++20 Release on shared macOS 27.3.1 arm64, unpinned, with
CPU BEAGLE 4.1.0. The hardware model and per-core load were unavailable.

```sh
patch -d "$B" -p1 -F0 < "$A/benchmarks/streamed_spr/transfer_graft_work.patch"
cmake -S "$A" -B "$OUT/base" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$OUT/base" --parallel 4 --target aioi
cmake -S "$B" -B "$OUT/B" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$OUT/B" --parallel 4
```

Verify the full SHA-256 values before reading the endpoint files.

| File | SHA-256 |
| --- | --- |
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `deep-return.tar.gz` | `4009ae3daef0806e86a530a2d43d7d09bab85e70a6adb1c57eff9c422f8184d8` |
| `deep-return.json` | `c22ba6216aff8bf64ad2187b0845cdc4b31103b444c88b9aa681c979a47db16a` |

Use a fresh private inputs directory. Reject absolute, noncanonical,
traversing, repeated, nonregular and oversized members. With Python
3.12 tarfile's data filter extract only `species.nwk`, `alignment.fa`
and `mapping.tsv` from the first archive and `deep.nwk` and `deep.json`
from the second in each of `mosaic-dna`, `skew-dna`, `mosaic-aa` and
`skew-aa`. These 12 input files matched the
[Linux inventory](handoff-linux-20261225.json). Trees matched
`deep26-summary.json` with SHA-256 prefixes `860c6c5b0621`,
`be371d8fe740`, `30b7ea501d17` and `92a40ffd24cc`, respectively.
D, T and L in each `deep.json` and all passed model arrays matched
the final return. Approximate T was 0.00833 on Mosaic and 0.000184
on Skew. Keep full precision.

Run in that inputs directory. BIN, META and DEST are absolute paths
to the arm executable, verified `deep-return.json` and a fresh output
directory. Set CASE to a directory name above and PY to Python 3.12.
This reconstructs the `cold26b-summary.json` first command per case
with fresh paths. The wrapper checks the expected partial result.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$PY" - "$BIN" "$CASE" "$META" "$DEST" <<'PY'
from pathlib import Path
import json, os, subprocess, sys, time

binary, case, meta, dest = sys.argv[1:]
d, out = Path(case), Path(dest)
out.mkdir()
m = json.loads(Path(meta).read_text())[case]["model"]
cmd = [binary, "infer", "--species-tree", d/"species.nwk",
       "--gene-tree", d/"deep.nwk", "--alignment", d/"alignment.fa",
       "--mapping", d/"mapping.tsv", "--datatype", m["datatype"],
       "--model", m["substitution"], "--reconciliation", "DTLX",
       "--parameter-mode", "fixed", "--threads", "8", "--seed", "0",
       "--root-search", "fixed", "--root-support", "off",
       "--traceback-mode", "off", "--topology-moves", "spr",
       "--spr-radius", "0", "--spr-staging", "off", "--spr-batching", "off",
       "--nni-batching", "off", "--max-evaluations", "2581000",
       "--max-rounds", "1", "--max-wall-seconds", "3600",
       "--profile-timing", out/"0.timing.json", "--prefix", out/"0.aioi",
       "--progress-log", out/"0.progress.jsonl", "--progress-interval", "30",
       "--x-rate", "fixed:0", "--dtl-parameters", d/"deep.json",
       "--branch-optimization", "off"]
fields = [("free-rate-rates", "category_rates"),
          ("free-rate-weights", "category_weights")]
if m["datatype"] == "dna":
    fields += [("exchangeabilities", "exchangeabilities"),
               ("frequencies", "frequencies")]
for flag, key in fields:
    cmd += ["--" + flag, ",".join(format(x, ".17g") for x in m[key])]
with (out/"stdout").open("wb") as stdout, (out/"stderr").open("wb") as stderr:
    start = time.monotonic()
    p = subprocess.Popen(cmd, stdout=stdout, stderr=stderr)
    _, status, use = os.wait4(p.pid, 0)
    wall = time.monotonic() - start
    p.returncode = os.waitstatus_to_exitcode(status)
print(p.returncode, wall, use.ru_utime + use.ru_stime, use.ru_maxrss)
r = json.loads((out/"0.aioi.run.json").read_text())
assert p.returncode == r["exit_code"] == 6
assert r["search"]["stop_reason"] == "max-evaluations"
assert r["search"]["evaluations"] == 2581000
PY
```

## Verification and follow-up

The patch applied, reversed and reapplied with `patch -p1 -F0` without
offsets, fuzz or rejects. All three comparisons of `src`, `include` and
`tests` matched the expected trees. The preserved bundle passed all
21 manifest checks. Native executable SHA-256 prefixes were
`569ad1761b10` and `b45f0b696f88`. Both native builds, the reference
build and the focused sanitizer build each emitted 100 compiler
warnings, including sign conversions and shadowed names, with zero
errors. Native warning counts by category were unchanged.

The new test compares three 8,192-position blocks under two D/T/L
vectors on 256 genes in 32 species. It uses the ordinary single-worker
stream as a control, compares every ordered result with one and eight
workers, samples a dense full recomputation and checks that later
single-worker refills allocate less often. Existing tests inject owner
and worker failures, expire a refill, retry the cursor, check dense
and triangular dispatch and exercise repeated species and mapped cuts.
An initial fixture mapped sister tips together and did not reach eight
workers. Cycling through 32 species exercises all eight without
relaxing that assertion.

```sh
checks='spr|candidate|cpu_budget|memory_budget|streaming_allocation|tree_transfer|tree_workspace|dtl_graft|dtlx_cache|reconciliation|recipient|inside_reuse|rate_reuse|progress|timing|analysis_contract|model_correctness|aa_correctness|x1_|cli_contract|ml_bounds|parameter_bounds|optimizer_workspace|subcritical|solver_layout|lu_batch|root_stream|terminal_nni|dlx_contract'
ctest --test-dir "$OUT/B" --output-on-failure --no-tests=error -j 4 -R "$checks"
cmake -S "$B" -B "$OUT/ref" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$PY"
cmake --build "$OUT/ref" --parallel 4 --target aioi
ctest --test-dir "$OUT/ref" --output-on-failure --no-tests=error \
  -R '^(model_transfer|aa_cli_independent|free_rate_independent|x1_exact)_reference$'
cmake -S "$B" -B "$OUT/san" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$OUT/san" --parallel 4 --target aioi_spr_dtl_neighborhood_tests
ctest --test-dir "$OUT/san" --output-on-failure --no-tests=error \
  -R '^spr_dtl_neighborhood$'
```

* Native Release passed 42/42 selected tests in 113.07 s.
* Reference Release passed 4/4 in 13.94 s using Python 3.12.16,
  NumPy 2.5.4 and SciPy 1.18.1.
* The focused ASan and UBSan run passed 1/1 in 5.00 s.

All three CTest commands exited 0 with no skipped tests or test warnings.
The full suite, pinned Linux pairs, five-method comparison and
implementation status are assigned to the parent run. This patch
stands alone. No combined result with the two LG experiments, long ML
search, cross-platform equality guarantee or adoption decision follows
from these prefixes.
