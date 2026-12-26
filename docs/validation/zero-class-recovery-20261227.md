# Recovering zero-rate LG+R4 pruning on both gapped starts

27 December 2026 JST · aioi 0.1.65-dev · supplied `09b36360` ·
[Standalone experiment](../../benchmarks/streamed_spr/zero_class_recovery.patch)

**Both starts recovered production's 1,119,960 dominated placements out
of 1,120,000.** The change closed 537,823 extra positions on Skew and
46,080 on Mosaic compared with [G20](zero-class-guard-20261227.md).
Using the stored stem peak to bound rounding error cut median paired
wall time by **43.08% on Skew** and **44.11% on Mosaic** against
production. The trees, traces and scores matched. This patch is for
independent testing only.

## Matched Mac prefixes

A is production, G adds only [G20](../../benchmarks/streamed_spr/zero_class_guard.patch)
and B adds only recovery to A. Each case has 1,000 species, 10,000 genes
and 768 distinct gapped AA patterns across 768 columns. Both starts
used the **same incomplete 18-evaluation Mosaic fit** and fixed η = 0.
Only D/T/L came from the respective six-hour returns. Those parameters
describe the final states. Intermediate values are unknown.

| Start | D | T | L |
| --- | ---: | ---: | ---: |
| Mosaic | 0.14145822649632428 | 0.008327958977679089 | 0.023017876734029653 |
| Skew | 0.38633564315124397 | 0.00018408011272787436 | 0.01643276457326817 |

One eight-thread process ran at a time on a shared Mac without affinity.
Entries are **A / G / B**. Wall runs through exit, CPU sums user and
system time, RSS is process peak and midpoint is inclusive
`spr_midpoint_scoring` wall.

| Case | Order | Wall s | CPU s | Peak GiB | Midpoint s |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AGB warm | 45.50 / 38.55 / 28.13 | 150.54 / 147.49 / 86.34 | 19.33 / 11.71 / 11.71 | 26.28 / 19.22 / 8.89 |
| Mosaic | BGA | 50.32 / 40.82 / 27.97 | 158.38 / 150.65 / 87.32 | 19.33 / 11.71 / 11.70 | 28.98 / 20.80 / 9.13 |
| Mosaic | GAB | 46.05 / 37.03 / 29.63 | 150.72 / 143.84 / 88.71 | 19.34 / 11.71 / 11.71 | 26.35 / 17.86 / 9.25 |
| Mosaic | ABG | 51.10 / 38.61 / 28.56 | 162.91 / 143.28 / 87.07 | 19.33 / 11.71 / 11.70 | 31.49 / 20.46 / 9.62 |
| Skew | BGA warm | 57.09 / 84.98 / 32.84 | 164.75 / 290.42 / 88.42 | 19.19 / 11.90 / 11.84 | 36.34 / 63.41 / 13.26 |
| Skew | AGB | 53.78 / 67.33 / 32.56 | 159.31 / 281.92 / 86.31 | 19.76 / 11.90 / 11.84 | 34.02 / 48.69 / 13.42 |
| Skew | BAG | 51.45 / 67.43 / 27.36 | 156.77 / 287.58 / 81.97 | 19.76 / 11.90 / 11.84 | 33.44 / 47.65 / 10.41 |
| Skew | GBA | 51.14 / 78.55 / 29.11 | 158.23 / 297.98 / 85.44 | 19.77 / 11.91 / 11.83 | 32.52 / 58.25 / 10.86 |

Savings use 100 × (1 − median of the three within-round B/control
ratios), excluding only the warm-up. Each arm occupied each position
once in measured rounds. Cases alternated first position across rounds.

| Case | B against | Wall | CPU | Peak RSS | Midpoint |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | A | 44.11% | 44.87% | 39.49% | 68.50% |
| Mosaic | G | 26.02% | 39.23% | 0.09% | 52.99% |
| Skew | A | 43.08% | 46.00% | 40.09% | 66.61% |
| Skew | G | 59.43% | 71.33% | 0.53% | 78.16% |

B used less wall and CPU than both controls in all six measured rounds.
RSS was close to G, slightly higher once on Mosaic. Shared load and the
short prefix limit extrapolation to full searches and deadlines.
Shirokane's supplied G20 counts of 820,579 and 383,966 early targets
are separate. The [Linux handoff](handoff-linux-20261225.md) and
[endpoints](handoff-endpoints-20261226.md) use historical 0.1.62-dev
labels. The former `4001ccfb` label became `d3125649`.

## Decisions and accuracy

| Case | Early A / G / B | Dominated A / G / B |
| --- | ---: | ---: |
| Mosaic | 0 / 819,275 / 853,764 | 1,119,960 / 1,073,880 / 1,119,960 |
| Skew | 0 / 383,313 / 752,106 | 1,119,960 / 582,137 / 1,119,960 |

Early counts overlap dominated placements. All cursors together made
3,360,001 SPR visits. Readout charged seven panels of 160,000 after
19,997 setup and NNI evaluations. A and B each left 40 positions.
Counts alone cannot establish identical survivor sets. Each run
made 62 sequence evaluation calls.

All 24 matched runs, including warm-ups, returned verified partials
at exactly 1,139,997 charges (exit 6). None failed, went missing or
timed out. Each stdout matched its run JSON. Within each case, the raw
tree, ordered trace, species quality TSV, scores, model, Q, reconciliation
state, search fields and warnings matched. Each accepted one NNI and
no SPR. Each reported 1,005 warnings covering heuristic search, traceback,
refinement, assumed complete detection and unused species lengths.

J is the sequence term plus log summed reconciliation with zero prior.
RF is raw unrooted distance to truth and to start. Start RF to truth
was 602 and 626 respectively. Hashes show SHA-256 prefixes.

| Case | J | Sequence | Final reconciliation difference | RF | Tree | Trace |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Mosaic | −5383887.860527972 | −5355856.319969799 | −9.09e−11 | 600 / 2 | `f72c79b6a03410a7` | `40f1bd76e31f8b97` |
| Skew | −5308705.637242486 | −5275156.035975439 | −5.09e−11 | 624 / 2 | `6897690a123d4bbc` | `456150dd758e1df8` |

## Why the guard can recover placements

The [existing scale test](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection)
compares each site's measured residual ceiling W with the product P of
unscaled peak bounds on a placement path. P includes the off-path sisters,
the target and the projected cut stem. A single uncertain pattern keeps
the placement open for every block. A scratch G20 probe on the Skew
prefix found 816 failing whole-cut tests across 57 cuts and 15 patterns.
Logging the root path exponent plus the stem peak exponent minus
site / ln 2 gave a maximum loss of 269.41 bits. Minimum stored stem
power was −66. Two initial 179,997-charge probes missed the activation
gate. All three probes returned verified partials outside the timings.

B keeps G20's exact invariant mass. It checks identity matrices on each
exactly zero category, including positive full and half edges and the
fused sibling. A zero length already gives identity. The product of
actual residual and stem masks gives the intersection over all tips.
Any common state remains one throughout and prevents rescaling. Its
mass contributes to the penalty denominator with zero reduction.
Variable classes alone can tighten the bound. Every midpoint uses all
four classes, including on ambiguous and constant columns.

### Error allowance

Every placement of a cut shares the same stem projection. Let m be
its maximum **stored** entry before undoing scaling, e its `frexp`
power and E the row's binary scaling exponent. The saved peak exponent
is e + E. For positive finite W the stem is nonzero. B requires

```text
b = clamp(255 + e − 1, 0, 128)
log W > (log₂ P − 190 − b) log 2
```

The 255-bit reference rounds log₂(10⁷⁷) down from the generic
projected-stem allowance in the 190-bit test. The 128-bit cap
reserves margin for earlier products. This leaves G20's likelihood
ceiling, matrix allowances, penalties and decision thresholds intact.
The same rule applies to the worst path and then, if needed, each
actual path using the changed projections after suppression.

* Under the production nearest-rounding and gradual-underflow checks,
  a nonzero product has stored maximum at least 10⁻⁶⁵ after rescaling.
  Every checked positive matrix has diagonal at least 10⁻⁵. An identity
  preserves the maximum. Thus a projected nonzero row has stored peak
  above 2⁻²³³. A zero row first formed on a path is covered by the error
  bound on the operation that produced it.
* In units of P, undoing scales on the two non-stem factors costs at
  most 2⁴⁶⁶ apart from row sums and rounding. The stem costs at most
  `1/m ≤ 2^(255 − b)`, since `m ≥ 2^(e − 1)`. This bounds either three-way
  join by a scale multiplier of `2^(721 − b)`. Earlier two-row products
  need at most 2⁴⁶⁶, still below that allowance even at b = 128.
  Off-path stored rows are shared. The remaining sister peaks complete
  P when an error propagates along a path.
* A dot product propagates maximum absolute error by at most its row
  sum. The product of the row-sum bounds is below 1.03 over 20,000
  edges. Even allowing 2³⁰ elementary operations per pattern and path
  for both directions and joins, one 2⁻¹⁰⁷⁴ absolute unit per operation
  and a factor of eight for propagation and summation give at most
  `2^(−320 − b) P` in additive error. Binary rescaling is exact.
* Reversal retains at least exp(−0.5) before rounding. On a positive
  target the peak stem state alone has frequency at least 10⁻⁵ and
  both half entries at least 10⁻¹² against a forward entry at most
  1.000001. An identity target needs a positive stem, retaining at
  least 10⁻¹² / 1.000001 of its class peak. Two identities stay open.
  Zero-rate mass is exact. Thus a passing W leaves more than
  `2^(−289 − b) P` before rounding, well above the additive error.
  The original relative padding, libm assumptions, strict comparisons,
  ordered block sums and contender verification still apply.

### Dispatch and fallback

B adds this test only on the [wide transfer path](layered-lg-panels-20261226.md#which-scorer-runs)
with an exact zero class. The optimized nontriangular undated tree
elimination stream requires inside reuse, default inside limits, at
least 511 extinction entries, η = 0 and positive biological extinction
for screening. It needs a finite incumbent, compact or no ranking and
at least a million remaining charges. Root η profiling, local MSC,
MAD, CPU limits and explicit memory plans exclude it. Wall deadlines
remain active.

The unrestricted binary LG+R4 scorer needs full patterns, eight workers
after sizing, 8,192–10,000 tips and 128–8,192 patterns within the
padded 128 MiB hint table. Shared activity, previous certificate
admission and the ordinary site cache exclude it. Region storage
starts at 120,000 targets. The 64 MiB penalty limit remains.
Only zero-class transfer panels request the extra scale cache
(256 MiB cap, about 117.2 MiB here) and per-placement walk.
Without interior scales, an uncertain cut on sparse replay stays open.
An unusable ceiling protects the cut. The walk polls every 256 steps,
restores changed slots on cancellation and borrows worker-local
exponents overwritten before exact scoring. All-positive models retain
the production whole-cut guard. No input identity, fitted constants,
machine speed or prior panel timing enters dispatch.

## Verification

The [specification](../../AIOI_SPEC.md) scope is M4/M6, §§7–8, 12–13
and 15–16, RQ-08–12, 16–18 and 20. The 29-hunk patch has SHA-256
`0c1d796b9943261d51e3078638bf6f0408f137e34e983a203386e63784e2f4bb`.
Forward, reverse and forward applications with `-p1 -F0` reproduced
all 229 files under `src`, `include` and `tests` without offsets, fuzz or
rejects. All 21 bundle manifest hashes matched.

Release passed 59/59 selected native tests in 87.78 s and 5/5 selected
development references in 5.82 s with no skips or test warnings.
Production passed `spr_boundary` separately in 41.70 s. Rebuilding after
clean application reproduced the timed B executable byte for byte.
Native and reference SPR objects also matched. A, G and the fresh
reference build each had 100 compiler warnings, including 51 signedness
and 23 shadowing warnings. The B rebuild repeated one existing shadow
warning. Timed binary SHA-256 prefixes were `12e5953fbca5` (A),
`3ab662b1b087` (G) and `ecf616c2cc97` (B).

The 8,192-tip transfer test compares 120,000 ordinary placements with
filtered passes, changed floors and 8/4/4 rank prefixes. It covers
zero chains, ties, conflicting joins, a repeated constant, ambiguous
masks and the refusal of a positive 10⁻¹⁵ rate. It checks the all-positive
model without the extra scale cache, denied allocations, explicit
resource limits, interrupted retries and expiry after measurement.
The last check preserves the verified NNI-only incumbent and charges.

A focused replay of cut tip 2 with floor zero distinguishes B from G.
Use the test's postorder tip indices and log the path exponent plus
the stem peak exponent minus site / ln 2 in G's per-target walk.
The lone A among W masks at tip 2500 lost 231.3201 bits. The lone
A among B masks at tip 5000 lost 322.2776 bits. Both stored stem
powers were 1, giving a 318-bit limit. G kept both. B dropped only
the first and reproduced the second score by bits. An initial scratch
probe stopped because 50,000 moves did not include the requested pair.
The full 120,000-move fixture includes it.

Independent SciPy pruning of the two distinct emitted trees with their
models differed from the sequence scores by +3.73e−9 and +2.79e−9 nat
respectively (tolerance 10⁻⁷). On each start, we also scored the first
160,000 legal moves ordinarily and filtered them twice with changed
artificial floors on a single B workspace. All 640,000 decisions passed.
Retained scores matched by bits. Drops were finite and strictly below
their floors even one double toward zero.

| Start | Early pass 1 / 2 | Drops per pass | Kept per pass | Reopened on pass 2 |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 156125 / 156128 | 156571 | 3429 | 3392 |
| Skew | 156284 / 156285 | 156571 | 3429 | 3392 |

### All-positive controls

For a separate check use each [late tree and model](layered-lg-panels-20261226.md#fixed-cli-prefixes)
in the inference command below. All eight runs returned verified partials at the
same cap. A and B matched on each case's scores, search, model, tree,
trace, reconciliation and counters shown. Neither reused scale blocks.
Values are A / B from two opposite-order pairs per case, no warm-up.
On Skew, B took 2.00 and 0.72 s longer with 0.46 and 1.00 s more CPU.
Midpoint wall rose 0.12 and 0.11 s. Most of the wall difference was
outside that phase. Small positive-rate overhead remains possible.
Two pairs on a shared host cannot isolate the cause.

| Case and order | Wall s | CPU s | Peak GiB | Early | Dominated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic AB | 27.12 / 24.97 | 74.46 / 72.14 | 11.81 / 11.81 | 961,786 | 1,120,000 |
| Skew BA | 34.42 / 36.41 | 88.07 / 88.53 | 11.73 / 11.73 | 940,573 | 1,118,700 |
| Skew AB | 31.04 / 31.76 | 84.20 / 85.20 | 11.72 / 11.73 | 940,573 | 1,118,700 |
| Mosaic BA | 26.88 / 25.73 | 74.48 / 73.08 | 11.81 / 11.80 | 961,786 | 1,120,000 |

Across 35 inference runs (24 matched, eight all-positive and three
diagnostic), all returned feasible, verified partials with 1,005 warnings
each. None were missing, failed or externally timed out.

Linux comparison, sanitizers, the full suite, the five-method benchmark,
status edits and production integration are outside this experiment.

## Reproduction

We used macOS 27.3.1 arm64, AppleClang 21.0.0.21000503, C++20 Release,
CMake/CTest 3.31.8 and CPU double BEAGLE 4.1.0 at
`615c85312953c7febffc0d79b213d060e5302412`. Development checks used
Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1 and jsonschema. Set SRC to
the clean snapshot, OUT to empty private scratch, CM to the CMake bin
directory, BG to that source dependency and PY to the interpreter.
The commands separate the three build directories. For measurement
we saved the G executable before rebuilding the same scratch tree
for B. G and B shared BEAGLE libraries. A and B had byte-identical
BEAGLE core libraries. Their CPU plugins differed only in the build
directory in LC_RPATH, LC_UUID and code signature.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
cp -R "$SRC" "$OUT/G-src"
cp -R "$SRC" "$OUT/B-src"
patch -d "$OUT/G-src" -p1 -F0 < "$SRC/benchmarks/streamed_spr/zero_class_guard.patch"
patch -d "$OUT/B-src" -p1 -F0 < "$SRC/benchmarks/streamed_spr/zero_class_recovery.patch"
build_arm() {
    "$CM/cmake" -S "$1" -B "$OUT/$2" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BUILD_BENCHMARKS=ON \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
    "$CM/cmake" --build "$OUT/$2" --parallel 4 --target aioi aioi_spr_boundary_tests
}
build_arm "$SRC" A
build_arm "$OUT/G-src" G
build_arm "$OUT/B-src" B
"$CM/cmake" --build "$OUT/A" --parallel 4 --target aioi_r4_model_fit_probe
"$CM/cmake" --build "$OUT/B" --parallel 4
```

Use the [input hashes and safe extraction rules](layered-lg-panels-20261226.md#inputs)
for `inputs.tar.gz`, the hour plan and both deep-return files. Verify
before opening. All 30 inputs matched the Linux inventory. Extract only
the two AA cases’ alignment, species, mapping, start and truth files
plus `deep.json` and `deep.nwk` for `mosaic-aa` and `skew-aa`. The deep tree
hashes and rates matched `deep26-summary.json` and the final models. Use
truth only to count the symmetric difference of nontrivial unrooted
split sets with the same 10,000 labels.

The fit probe reproduced the arguments below before CLI normalization.
Run it once from OUT with the Mosaic start.

```sh
"$OUT/A/aioi_r4_model_fit_probe" "$OUT/mosaic-aa/alignment.fa" \
    "$OUT/mosaic-aa/start.nwk" aa 18 8 classes > "$OUT/fit.json"
```

For each launch set DIR to the case, BIN to the arm executable and use
an empty working directory. Run the rounds in table order within each
case, beginning with Mosaic in the warm-up and alternating the first
case. Measure wall with
`time.perf_counter` around spawn through `os.wait4`. Use that child's
user plus system seconds and Darwin peak bytes divided by 2³⁰.

```sh
RATES=0,0.17511999194922429,1.079375350701851,2.770965117452276
WEIGHTS=0.2525378351479497,0.250846127781636,0.24830718157748807,0.24830885549292622
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
    --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
    --datatype aa --model LG+R4 --reconciliation DTLX --parameter-mode fixed \
    --threads 8 --seed 0 --branch-optimization off --root-search fixed \
    --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
    --spr-staging off --spr-batching off --nni-batching off --x-rate fixed:0 \
    --dtl-parameters "$DIR/deep.json" --free-rate-rates "$RATES" --free-rate-weights "$WEIGHTS" \
    --max-evaluations 1139997 --max-rounds 1 --profile-timing timing.json --prefix aioi \
    --progress-log progress.jsonl --progress-interval 10 > stdout 2> stderr
```

Use the [native and reference filters](layered-lg-panels-20261226.md#reproduction)
including A's `spr_boundary`. Build R separately from B's source with
benchmarks off and references on. Run CTest with four jobs, 1,500 s per
test, both output limits 100000000, `--output-on-failure`,
`--no-tests=error` and JUnit output. For each distinct emitted tree and
model use the [independent SciPy check](layered-lg-panels-20261226.md#additional-checks).
Use that section's two-pass driver on B with `start.nwk`, the same
Mosaic vector on both starts and the [G20 assertions](zero-class-guard-20261227.md#reproduction).
