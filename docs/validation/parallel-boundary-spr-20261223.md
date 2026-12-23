# Sharing eight workers in unrestricted SPR

December 23, 2026 JST · aioi 0.1.60-dev · RQ-06, RQ-08–12, RQ-17, RQ-20

On 319,000 ordered unrestricted SPR moves from each 10,000-tip X1 start,
median paired wall time fell **32.0% for DNA** and **26.6% for AA**.
Process CPU rose 18.4% and 5.6%. All four pairs per alphabet matched
exactly. These measurements include the NNI pass and use reduced sites.

The supplied main snapshot has no Git metadata. Its original `nni.cpp` SHA-256
matches the [record for 9faf7367](spr_revisit-20261223.md). Both probe builds used
AppleClang 21.0.0, CMake 3.31.8, Release, macOS 27.0.1 arm64 on a shared Apple
M2 Max and BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`.
The installed binary reports `commit=unversioned`.

## Dispatch and safeguards

The unfiltered `scan_spr` path now overlaps ordinary reconciliation with
midpoint scoring. It requires the existing full-pattern FreeRate R4 batch
(4,096–10,000 tips, DNA or LG with at least 128 protein patterns), an exact
unrestricted count, eight requested workers, a finite incumbent, default
caches and the optimized triangular backend with inside reuse and 511–2,047
species nodes. At T = η = 0, positive biological extinction distinguishes
L > 0 even with incomplete detection. The same backend at this boundary
has the same schedule regardless of the model label. Explicit CPU or
memory limits, local or filtered scans, MAD and local MSC stay on their
existing paths. A wall cap permits sharing.

Four independent reconciliation cursors divide up to 320,000 consecutive
moves. Each uses a clone of the current rates and a 16 MiB, 4,096-entry
inside cache. The original backend remains available. Cursor copies, rows
and private solver storage cost extra memory. The caller and up to three
other sequence workers keep the original cut batches, projection policy
and site order. After the four companions join, the next block can use
all eight. An ordinary sequence fallback or contender recheck first
drains the team. Zero edges use the existing placement checks.

Only the search cursor charges, ranks and commits. It checks endpoints
and reads ready prefixes in order. Lookahead stops at the neighborhood,
evaluation limit or next fitted ordinal. Gaps shorter than the source node
count use ordinary scoring. Replay rebuilds the team after a fit and scores
stored trees in place. A partial launch stops and joins before serial retry.
Scoring errors surface in order. Workers check a monotonic deadline and
stop requests during seeks and between evaluations. The caller polls its
own clock and progress during waits. Interruption discards speculative
work. Physical joins and the prefix reached in a fixed time can change.

## Integrated prefix measurements

The [portable probe](../../benchmarks/streamed_spr/boundary_profile.cpp)
calls `search_nni` → `search_joint` with fixed parameters, fixed root,
branch fitting off and one round. The clock covers the whole search,
including the incumbent, 19,996 NNIs, workspace setup, rechecks,
commit and teardown. It excludes parsing and construction of the
likelihood objects. COUNT limits SPR through the real evaluation budget
of 19,997 + COUNT. The search attempts one more candidate before stopping.
All paired searches must stop at that count within 180 s.

Use two disposable sources, the supplied snapshot and the changed copy.
Place the same driver in each. Append only these lines to each scratch
CMake file and build `probe` with Release and the stated BEAGLE source.

```cmake
add_executable(probe benchmarks/streamed_spr/boundary_profile.cpp)
target_link_libraries(probe PRIVATE aioi_core)
```

```sh
cmake -S "$COPY" -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$B" --target probe -j4
"$B/probe" --self-test
"$B/probe" "$FIX/large-x1-b-dna" dna 319000 8 512 180
"$B/probe" "$FIX/large-x1-a-aa" aa 319000 8 192 180
"$B/probe" "$FIX/large-x1-b-dna" dna 1000000 8 256 180
```

For the four-worker control use `dna 65536 4 256 180`.
For fitted starts append the corresponding `resume-large-x1-*/start.nwk`
after 180. For full-site Linux runs omit SITES and WALL_SECONDS
(defaults 0 and 3,600) on a host with room for the unblocked workspace.
The full commands for the next Linux check are

```sh
"$B/probe" "$FIX/large-x1-b-dna" dna 319000 8
"$B/probe" "$FIX/large-x1-a-aa" aa 319000 8
```

Append `--profile` for a separate timing breakdown. The Mac guards are
512 DNA or 192 AA sites. The probe exits nonzero on a short readout.

The [10,000-tip inputs and SHA-256 values](spr_balance-20261223.md)
matched under `aioi-positive-transfer-20261223.htlanRGz`. Fitted trees
came from `aioi-spr-revisit-20261223.DbEMcSQV`. Sites are leading columns
before compression. Fitted starts replace the tree only, retaining the original mapping and alignment.
Their SHA-256 values were
`4f63430e60ccc58d2a126b0d60b2ac966876b00bf0ee6dd959b66e24e3e47f74`
(DNA) and
`4e3940f192caff77b5aa31d9cc841201b42e5f4913c38ecbd6bda3bebad4dd72`
(AA, four zero edges). Both use complete detection, uniform origin,
at-least-one ascertainment and T = η = 0. Native initial GTR+R4 uses
D = 1.84687 and L = 1.1681. LG+R4 uses D = 2.20077 and L = 1.564.
No earlier substitution fit or checkpoint state was assumed.

Each condition has one excluded warm-up pair (new first). Measured pairs
alternate old first and new first. Each process runs once, with profiling
off and no concurrent test or benchmark launched by this task. Wall and
process CPU are in seconds. The percentage is the median paired change.
RSS is the maximum measured process peak in MiB. Rows show old / new.

| Start and sites | SPR count | Pairs | Median wall | Wall change | Median CPU | CPU change | Peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| DNA start 512 | 319,000 | 4 | 7.040 / 4.790 | -32.0% | 15.168 / 18.954 | +18.4% | 1546 / 1607 |
| AA start 192 | 319,000 | 4 | 12.469 / 9.055 | -26.6% | 36.163 / 37.925 | +5.6% | 3186 / 3254 |
| DNA fitted 512 | 319,000 | 2 | 7.173 / 3.782 | -47.3% | 15.450 / 16.722 | +8.2% | 1546 / 1608 |
| AA fitted 192 | 319,000 | 2 | 12.440 / 9.239 | -25.7% | 35.807 / 38.282 | +6.9% | 3185 / 3246 |
| DNA start 256 | 1,000,000 | 2 | 16.009 / 6.846 | -57.2% | 28.764 / 29.934 | +4.2% | 2454 / 2534 |
| DNA start 256 (4 workers) | 65,536 | 2 | 2.106 / 2.147 | +1.9% | 2.681 / 2.738 | +2.1% | 1017 / 1023 |

| Start and sites | SPR count | Wall seconds in pair order | Accepted move | Objective |
|---|---:|---|---|---:|
| DNA start 512 | 319,000 | 6.980/3.737, 7.559/5.429, 6.997/4.862, 7.084/4.718 | NNI | -2384011.0304532531 |
| AA start 192 | 319,000 | 12.288/9.047, 12.559/8.881, 12.388/9.062, 12.550/9.470 | NNI | -1041329.4616513487 |
| DNA fitted 512 | 319,000 | 7.210/3.828, 7.136/3.737 | NNI | -2292515.2223394779 |
| AA fitted 192 | 319,000 | 12.338/9.226, 12.541/9.252 | NNI | -1004365.426525516 |
| DNA start 256 | 1,000,000 | 16.235/6.784, 15.783/6.907 | NNI | -1204729.8662988353 |
| DNA start 256 (4 workers) | 65,536 | 2.113/2.164, 2.098/2.129 | NNI | -1204729.8662988353 |

### Output comparison

The 16 measured pairs and six warm-up pairs ran 20:52:41–20:58:43 JST.
All 44 processes reached their requested prefix. Each pair and repeat
matched on the ordered tree, unrounded lengths, score components, entire
trace, evaluations, candidates, moves, rounds and stopping reason.
For 319,000 placements each search counted 338,997 evaluations. The
initial DNA and AA starts each selected an NNI. The self-test below
separately checks an accepted SPR.

Both arms reported eight workers in every eight-worker case. On the
initial 319,000 moves, joins on the original backend fell from 5,517,010
to 243,155 for DNA and from 5,330,763 to 247,455 for AA. The private
workers now do the intervening reconciliation. Their cold caches,
seeks and duplicated state cost CPU and memory. The million-row DNA
prefix crosses four panels.

The initial four-worker fallback was 1.9% slower. A separate repeat
(20:58:50–20:59:23 JST, one warm-up pair then six alternating pairs)
gave 2.134 / 2.123 s median wall, −0.03% paired, and 2.728 / 2.713 s CPU,
−0.38% paired. All 14 processes matched the original digest and used
three scoring workers and 1,325,898 joins on the original backend.
The first difference did not persist.

The machine was shared, without affinity. Individual wall times varied,
especially for DNA. These prefixes cover at most 0.26% of a neighborhood.
They cannot establish sustained throughput, convergence, full-site Linux
performance or end-to-end ML speed. A wall-limited search can reach a
different prefix even with identical scores at every shared ordinal.

Matched result SHA-256 values in table order

```text
dna-initial-512-319000     ff9573eb2b42a1652d3b8b7524ef7c8dd837cc116dfbdd766fde5b14f857a8e7
aa-initial-192-319000      fd4d4874566b8ccb29192b328b1765c18b7baf3c4ed170b2f23f475883ca075d
dna-fit-512-319000         dbb3131be49705016a807db40c0651d10a1c359be3a7e4caf7b2b7acd9aded1c
aa-fit-192-319000          080c5bbc240ea2e0dc11c081e09cec87578ead5374e9d25004754f99d1b653da
dna-initial-256-1000000    d5a63d9a5a2a5beb60d4297b0f11a8d1514694ad2ffb9d5c57ef3b777d33d8a7
dna-initial-256-65536      03499e71bdb949eca676c4e8f18b702e757529e1770efe014a2a6de8d74a8ef2
```

## Correctness and interruption

- A separate reconciliation check warmed the serial model with the
  incumbent and NNI views, then compared two consecutive 320,000-row
  panels against ordinary evaluation at each canonical move. Endpoints,
  unconditional log probability, correction and log likelihood matched
  bitwise for 2,560,000/2,560,000 rows across the four starts.
- Both revisions passed the probe self-test. Four and eight workers
  accepted one SPR on 4,096 tips, with objective −337904.78641336743
  at evaluation 26,512. Unit tests cover 60,000 midpoint values,
  four-to-eight growth, two fitted gaps, three stable heaps, worker
  bounds, admission, a failed second cursor allocation, worker errors,
  repeated commits and synthetic deadline stops at 0 and 317 placements.
- An intentional 2 s profiled wall stop on 256-site DNA returned in
  2.010 s. Four clones started. The search charged 45,568 SPR positions
  and stopped with 65,565 total evaluations. The old search capped there
  gave the same score components and accepted counts. A 1 s check on
  fitted AA with 128 sites stopped before the first NNI. Both probes
  exited 1 as designed for incomplete prefixes. Unfinished worker rows
  do not count as evaluations. Cancellation is cooperative and can run
  past the nominal deadline while a kernel or recheck finishes.

### Compact replay

A separate integrated plateau control used balanced 4,096-tip and
256-species trees (recursively halve consecutive labels), gene i mapped
to species i modulo 256, one conserved A column, zero gene lengths,
GTR+R4, D = L = 0.01 and T = η = 0. Both searches used eight workers,
one round, fixed root, branch optimization, K = 4 and a fit callback
that rebuilt the same rate generation and charged one whole-tree score.
This tests refresh and ties without an ML rate change.

Both builds completed 8,188 NNIs and all 66,945,052 SPR moves. The
refresh began at 66,969,687. The second branch sweep ended at 66,986,068,
followed by 8,188 NNIs and 958,985 replayed SPR positions before the
67,953,241 cap. Both retained the initial tree at −8078.9024649399789,
with identical traces, components, evaluation counts and no moves or
branch updates. Five-second progress records were monotone. They used
the SPR denominator on the first scan and 66,953,240 on replay, with
completed work at most one behind the charged prefix. The two runs
overlapped and had different nonbinding wall limits (960 / 300 s).
They used 243 / 406 MiB peak RSS and 719 / 278 s elapsed. They are
excluded from the paired speed comparisons.

## Build and audit

Both Release builds enabled benchmarks in private scratch storage.
The native build passed 91/91 CTests in 76.65 s. With references
enabled the final build passed 116/116 in 67.54 s, including all 25
references. The installed version contract passed. All 21 files matched
the preserved v0.3.0 manifest. Separate -O1 builds passed
`spr_boundary` and `parallel_spr_reconciliation` under ThreadSanitizer
(170.60 s) and ASan with UBSan (20.33 s).

```sh
cmake -S . -B "$S/release" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$S/release" -j4
cmake --install "$S/release"
ctest --test-dir "$S/release" -j3 --output-on-failure
"$PY" -B "$S/runner/benchmarks/generax/fair_compare.py" --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" \
  --cache "$S/cache" --no-import
"$PY" -B benchmarks/generax/fair_compare_verify.py --directory "$S/standing" \
  --cache "$S/cache" --output docs/validation/parallel-boundary-spr-20261223.json
```

## Fresh five-method comparison

The installed Release and GeneRax 2.1.3 completed 560/560 new fits
on December 23, 2026, 20:47:36–20:50:35 JST (179.91 s). The private
cache started empty with imports disabled. Missing, unavailable, failed,
partial, timed out, late, output error, cache error, reuse, import and
resource fallback counts were each 0/560.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1787 | 11.270 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1849 | 11.320 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2524 | 7.533 | 12.14 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2351 | 7.807 | 12.30 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5812 | 9.850 | 15.36 | 42,007–272,374 |

The unchanged `fair-current-relocated-suite.json` selects 104 inside-reuse
and eight archived DL cases (32 pure X1, 64 DTLX, eight MSC and eight DL
in total). All methods ran on every case in one cyclic rotation, seed 0.
Means of normalized unrooted RF, process peak RSS and wall time give
equal weight to each of 20 families after averaging within family. All
five RF means match the preceding ordinary results to four decimals.

Each ML fit used the same JC DNA alignment, mapping, species tree and
NJ start per case, D = 0.1, L = 0.2, T = 0.1 (zero in DL), nominal SPR
radius five, one worker and a 60 s wall ceiling. GeneRax used its native
stop with history reconstruction off. aioi disabled root support and
allowed 100 rounds, K = 24 and 500,000 evaluations including 29 reserved.
Consumed time and evaluation counts differ. These checks cover ordinary
inference. The eight-worker timings above use separate inputs.

The [independent verification](parallel-boundary-spr-20261223.json)
ran 20:50:42–20:51:05 JST (23.13 s) for session
`20261223T204736-337ba1c8`. It verified 560 complete inventories,
commands and peak RSS records, 224 GeneRax rate contracts, 336 native
budget and trace checks, 1,120 RF distances and five family means.
All 560 execution keys were distinct.

The first runner invocation stopped before creating any rows or cache
because the archived DL manifest referred to an old checkout. Following
the [prior relocation procedure](adaptive-root-screen-20261223.md),
byte-identical copies of `fair_compare.py`, `conditions_metrics.py` and
`trees.py` ran under `$S/runner` with a `benchmarks/results/generax-ml-heldout`
link to the suite's immutable cohort. All 112 inputs passed the runner's
hash checks. The verifier ran from the provided project copy.

## SHA-256 identities

| File | SHA-256 |
|---|---|
| Original nni.cpp | `4cdc00595046701f3dee332b03a304a2a167c8db256949754af3c448c0413a06` |
| Changed nni.cpp | `f21f975ec61adb06da4b8474ddbb8dd541e1195ef9310d64f953a7b012504f5f` |
| spr_boundary.hpp | `63832b0c536c42256f78f6cf928d6c6f6dac7701f4e7bd78b9639c2b09c69d46` |
| Probe source | `89bafc6f0f400e0b7a9e9c839d6bb9ce1164424a6342041c8a31284c79c50208` |
| Original probe | `891798cc6eefef342e9372f0215784029234fbc39a8d3c98b96e2592bd25e8ce` |
| Changed probe | `c4a6a81018e49c86b928be0b1939cfa9e3ab4306937969fc406614ac9abefe7a` |
| Installed aioi | `348e57120a851bec902054d5f8acf86dc346c28c7ef93d1e3bb52ee8cc0e8358` |
| GeneRax | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Runner | `44d3303fa70d8978b842285ae211caa26e5323103646763e68260c739a1ca049` |
| Verifier | `51e12106471c12f3f0ef39c9e1b4936501a5622c09dceb4f123a7cb72cf14453` |
| Protocol | `bc4b1e4d88b60e87838c1e8c4f3a6002b435aed937183975bb912532c7d21037` |
| Results | `86772b19371cc6e5b18c1125a48d4616a3809af7e6e4c40bf25299a4aa3c43ec` |
| Summary | `ab30d045ee335b818680144bd7db3d9df2a609a70edfac107ad6c00ae3bc5e73` |
| Verification | `1b4f70cc8710c157fa743fd4a0e6d83a97b8735bec760e88b678706214c8d661` |
