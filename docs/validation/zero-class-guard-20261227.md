# Zero-rate classes in wide LG+R4 SPR

27 December 2026 JST · supplied `a4ab215c` · aioi 0.1.65-dev ·
[Standalone patch](../../benchmarks/streamed_spr/zero_class_guard.patch)

**Both previously inactive panels now reject early.** Fitted Mosaic
rejected 819,275 of 1,120,000 SPR positions before the exact pass.
Across three matched pairs the median CPU saving was **7.27%** and
peak RSS fell **29.25%**. The trees, search traces and scores matched.
The late Mosaic and Skew returns passed independent pruning at 10⁻⁷ nat
with the production transition code in both builds.

## Matched Mosaic prefix

A is the supplied snapshot. B adds only the patch. Both use 10,000 tips
in 1,000 species and 768 gapped AA columns with 768 distinct patterns.
Root, branches and η = 0 are fixed. We combined the 18-evaluation
start-tree fit (weight 0.25254 at rate zero) with final D/T/L
(0.141458, 0.008328, 0.023018 rounded). This controlled replay makes
no assumption about intermediate parameters in the six-hour ML run.

Eight workers on a shared Mac, one process at a time. Entries are A / B.
Wall runs through exit, CPU sums user and system time and midpoint is
inclusive `spr_midpoint_scoring` wall. Savings use 100 × (1 − median
paired B/A), excluding only the warm pair.

| Order | Wall s | CPU s | Midpoint s | Peak RSS GiB |
| --- | ---: | ---: | ---: | ---: |
| AB warm | 52.28 / 56.67 | 159.29 / 150.66 | 31.33 / 32.93 | 15.88 / 11.71 |
| BA | 74.26 / 51.03 | 168.39 / 153.76 | 47.39 / 28.38 | 12.38 / 11.71 |
| AB | 90.98 / 53.96 | 162.45 / 151.10 | 58.68 / 29.55 | 17.35 / 11.71 |
| BA | 54.25 / 55.50 | 157.44 / 146.00 | 33.21 / 32.24 | 16.55 / 11.71 |

Midpoint wall fell 40.10% by paired median. CPU, midpoint and peak
RSS improved in all three measured pairs. Total wall fell 31.28% by
paired median but rose 1.25 s in the last pair and 4.39 s at warm-up.
The variation on this shared host limits wall-time attribution.
This short prefix gives no estimate of full-search speed or convergence.

All eight returned verified partials (exit 6) at **1,139,997 charges**.
Setup and NNI used 19,997 and seven panels used 160,000 each. Multiple
cursors generated 3,360,001 candidate visits. Only readout charges SPR
positions. Early counts overlap dominated bounds. A / B recorded 0 /
819,275 early and 1,119,960 / 1,073,880 dominated. B kept 46,080 more
positions open. Both made 62 sequence evaluation calls.

The tree, raw trace, model, Q, reconciliation state, scores, search fields
and quality TSV matched across all eight. One NNI and no SPR moves were
accepted. J was −5383887.860527972, the sequence term −5355856.319969799
plus log summed reconciliation with zero prior. Final reconciliation
difference was −9.09e−11. Tree and trace SHA-256 prefixes were
`f72c79b6a03410a7` and `40f1bd76e31f8b97`. SciPy, uniformization
and eigensystem errors on the emitted sequence score were +3.73e−9,
+3.73e−9 and −4.66e−9 nat.

**Deadline control** with 35 s and a 6,419,997 cap gave the same verified
incumbent. A / B stopped on wall time at 819,997 / 979,997 charges
(exit 6). Wall through exit was 41.55 / 41.51 s, CPU 130.19 / 148.44 s
and peak RSS 19.33 / 11.71 GiB. The traces and work differ. No speed
ratio applies. The 819,275 B early targets include speculative measurement
ahead of readout.

## What made screening safe

For rate zero every branch transition is the identity. The class adds
w times the sum of π over the intersection of **all** tip masks before
taking the log. Disjoint observations give zero, constant A gives wπ_A,
B with N gives wπ_N and an all-ambiguous site gives w. Gaps impose no
constraint. Every Mosaic column here has an empty intersection.

1. Require actual identity matrices for a zero class on positive full
   and half edges, including the fused sibling. Zero-length edges
   already give identities. A tiny positive rate still needs every
   positive projection check. Retain the actual zero-rate stem row
   in the residual join. Its three factors intersect exactly those
   masks. Any common state stays one throughout the subtrees and
   prevents rescaling there. Count this mass in the penalty denominator
   with zero reduction. Select a variable class for tightening.
   Ordinary midpoints still evaluate all four classes.
2. Identity handling alone gave **zero** early targets on Mosaic.
   In the first 160,000 placements, patterns 567, 625 and 684 reached
   losses of 221.914, 191.193 and 200.232 bits respectively. Every
   cut had an uncertain path. When the [190-bit test](clade-zero-20261224.md)
   fails for a cut with usable mass W, B repeats the **same inequality**
   on actual target paths. Sum off-path sister peak exponents from
   the root. At the endpoint add the larger of its projected peak
   exponent and the sum for its children (zero for an unprojected
   tip). Add the stem peak exponent. This bounds log₂ P for that
   placement, using changed rows on the suppression path. Every drop
   still needs W > 2⁻¹⁹⁰ P on every pattern. Uncertain positions stay
   open. Unusable mass protects the whole cut.
3. An early prototype using only restored roots gave inconsistent replay
   activity. The walk needs interior scales. B uses the existing
   optional 256 MiB scale cache (117.2 MiB here). If unavailable,
   an uncertain cut stays open on sparse replay. The walk borrows
   worker-local outside exponents, polls every 256 steps and restores
   changed slots on cancellation. Exact scoring rebuilds outside rows.

Only the [wide transfer path](layered-lg-panels-20261226.md#which-scorer-runs)
changes screening. The undated stream needs η = 0, positive biological
extinction for this opt-in, default inside limits, at least 511 extinction
entries, a finite incumbent, compact or no ranking and at least 1,000,000
remaining charges. Active root η profiling, MAD, local MSC, CPU limits
and explicit memory plans exclude it. Wall deadlines remain active.

The scorer requires unrestricted binary full-pattern LG+R4, eight workers
after sizing, 8,192–10,000 tips and 128–8,192 patterns within the 128 MiB
padded table. Shared activity, prior certificate opt-in or ordinary site
cache exclude it. Region storage starts at 120,000 positions. The penalty
cap stays at 64 MiB. Medium, clade and independent ranking admission stay
unchanged.

Positive projections retain minima 10⁻¹² per entry and 10⁻⁵ on the
diagonal, sums ≤ 1.000001 and also ≥ 0.999999 without zero edges.
Weights and frequencies stay in [10⁻⁵, 1]. Nearest rounding, gradual
underflow, path slack below 0.5, double-identity protection, padded
strict comparisons, ordered sums and contender rechecks still apply.

## Direct decision audit

For both [inactive checks](weekend-integrated-20261227.md#wide-lg-and-positive-transfer)
we scored the first 160,000 legal moves ordinarily and filtered twice on
one workspace. Each retained score matched by bits. Each dropped score
was finite and strictly below its floor even one double toward zero.
Counts are per pass. Reopenings are on pass two. Artificial floors give
correctness evidence only.

| Start and arm | Admitted | Early 1 / 2 | Dropped 1 / 2 | Kept 1 / 2 | Reopened |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic fitted A | No | 0 / 0 | 156571 / 156571 | 3429 / 3429 | 3392 |
| Mosaic fitted B | Yes | 149863 / 149868 | 150309 / 150311 | 9691 / 9689 | 3259 |
| Skew fixed A | Yes | 0 / 0 | 0 / 0 | 160000 / 160000 | 0 |
| Skew fixed B | Yes | 155032 / 155034 | 155319 / 155320 | 4681 / 4680 | 3364 |

Both A activity checks exited 1 after all comparisons. The two B
checks exited 0. All 1,280,000 decisions passed the score checks.
A on Mosaic illustrates that ordinary block filtering can still reject
placements when the extra guard declines admission.

## Matched late returns

The six-hour returns have **four positive rates** and T = 0.00832796
and 0.00018408 respectively, rounded. To recheck the [four historical
misses](layered-lg-panels-20261226.md#independent-numerical-limit), we
ran the same fixed prefix from each `deep.nwk` with its own final model
and rescored the emitted tree after one NNI. Tree hash prefixes match
the earlier receipt. Both arms share each row. Errors are independent
minus reported sequence log likelihood in nats.

| Return | Tree | Sequence | SciPy Padé | Uniformization | Symmetric eigensystem |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | `32e2b0899be3050e` | −4222382.213989183 | −3.73e−9 | −3.73e−9 | −6.52e−9 |
| Skew | `1908211cebd71e27` | −4152612.263977788 | −3.73e−9 | −3.73e−9 | −6.98e−9 |

The earlier SciPy discrepancies were −1.59e−7 and −1.48e−7. All four
current runs returned verified partials at 1,139,997 charges (exit 6)
with matching trees, traces, models, scores and search fields per case.
All 12 comparisons passed at 10⁻⁷ absolute error. Early targets stayed
at 961,786 and 940,573 respectively. These positive-rate controls
overlapped other work and give no timing comparison. A already includes
the transition fix.

Across all 14 reported CLI runs there were no missing results, external
timeouts or failed verifications. Each had 1,005 warnings on search,
traceback, refinement, complete detection and unused species lengths.

## Verification

M4/M6 experiment under [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8,
12–13 and 15–16, RQ-08–12, 16–18 and 20. The [Linux handoff](handoff-linux-20261225.md)
and [endpoints](handoff-endpoints-20261226.md) use historical 0.1.62-dev
labels. The former `4001ccfb` label became `d3125649`.

The patch has 30 hunks and SHA-256
`f457a0811cbb5b72e85ef9439916aaea700ccfe299c2858a872e7098d787e696`.
Forward, reverse and forward application reproduced all 229 files
under `src`, `include` and `tests` with no offsets, fuzz or rejects.
All 21 preserved bundle hashes matched.

Release passed **59/59 native** and **5/5 development** checks selected
by the [layered panel filters](layered-lg-panels-20261226.md#reproduction)
in 94.70 and 16.70 s, with zero skips or test warnings. Native and
reference SPR objects matched. Compiling the core and CLI in each build gave the
same 100 compiler warnings including 51 signedness and 23 shadowing
warnings. SPR rebuilds repeated one existing shadow warning each.

The 8,192-tip regression runs 120,000 placements with real transfer
scores under the original positive model and a second model with
weight ¼ on rate zero. Its 137 columns include a repeated constant,
B, B with N, all ambiguous, a lone conflict and disjoint masks.
It checks survivors, drops, ties, 8/4/4 shortlists, refusal of a
positive 10⁻¹⁵ rate, denied allocations, resource limits and retry.
Forced expiry after measurement preserved the NNI-only incumbent
and charge count.

An initial conflicting fixture failed the activity assertion after
967.38 s. Fault injection needed the compressed count of 136 patterns.
A shared fake clock caused a 58/59 result. Resetting it for each
model preserved the assertion. The full selection then passed.
Linux, sanitizers, full-suite and five-method runs are outside this
experiment. Integration and status remain separate.

## Reproduction

Use scratch outside the source. The [Release commands and input
hashes](layered-lg-panels-20261226.md#reproduction) apply with this
patch in place of the historical one, benchmarks on in both native
arms, and the additional `aioi_r4_model_fit_probe` target. Use
`patch -d "$B" -p1 -F0` with the patch on stdin. We used macOS 27.3.1
arm64, AppleClang 21, C++20, CMake/CTest 3.31.8, four build jobs,
CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`, Python 3.12.16,
NumPy 2.5.4 and SciPy 1.18.1.

Verify SHA-256 before opening either archive. All 30 original files
matched the inventory. Extract only alignment, mapping, species and
start files plus deep trees and D/T/L for Mosaic and Skew AA, using
the linked safe extraction rules. Tree hashes matched `deep26-summary.json`
and D/T/L matched each final model. The hour plan matched for provenance.

Set DIR to `mosaic-aa`, OUT to scratch and BIN to each executable.
Use the incomplete fit below. The CLI normalizes
the supplied rates and weights on input. Run each BIN in a fresh directory.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
"$OUT/base/aioi_r4_model_fit_probe" "$DIR/alignment.fa" "$DIR/start.nwk" \
    aa 18 8 classes > "$OUT/fit.json"
TREE="$DIR/start.nwk"
RATES=0,0.17511999194922429,1.079375350701851,2.770965117452276
WEIGHTS=0.2525378351479497,0.250846127781636,0.24830718157748807,0.24830885549292622
CAP=1139997
set --
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$TREE" \
    --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
    --datatype aa --model LG+R4 --reconciliation DTLX --parameter-mode fixed \
    --threads 8 --seed 0 --branch-optimization off --root-search fixed \
    --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
    --spr-staging off --spr-batching off --nni-batching off --x-rate fixed:0 \
    --dtl-parameters "$DIR/deep.json" --free-rate-rates "$RATES" --free-rate-weights "$WEIGHTS" \
    --max-evaluations "$CAP" --max-rounds 1 --profile-timing timing.json --prefix aioi \
    --progress-log progress.jsonl --progress-interval 10 "$@" > stdout 2> stderr
```

* For the deadline use CAP 6419997 and `set -- --max-wall-seconds 35`.
  For late controls use the [deep assignments](layered-lg-panels-20261226.md#fixed-cli-prefixes).
  Measure wall through exit with `time.perf_counter` and user plus system
  CPU and Darwin peak RSS in bytes with `os.wait4`. An initial
  `time -l` wrapper failed on the clock tick query, exited 1 and was
  replaced by the direct child measurement on a fresh run.
* In the [two-pass driver](layered-lg-panels-20261226.md#additional-checks)
  use `start.nwk` and the Mosaic fit or the fixed X1-A rates and weights
  from the CLI recipe for Skew. Record admission and evaluate activity
  after both passes. Require early count growth each pass, drops and
  reopening. For pass p = 0, 1 use the ordinary score at j mod 97 = p,
  otherwise −∞ at j mod 89 = p and zero elsewhere. Check every drop
  with `std::nextafter(exact[j],0.)`.
* Run [fasta and independent](../../benchmarks/generax/edge_speed_aa_verify.py)
  on the emitted Newick, alignment and model. Use the [compensated
  pruner](protein-transition-speed-20261226.md#independent-fixed-tree-checks)
  with that Newick, reported Q, frequencies, rates and weights. Use
  Poisson orders 0–32 with maximum μt below 2 and separately `eigh`
  with `expm1`. Compare with `scores.log_sequence`.
* Use the [native and reference filters](layered-lg-panels-20261226.md#reproduction)
  with four jobs, 1,500 s per test, both output limits 100000000,
  `--no-tests=error --output-on-failure` and JUnit output. Use a separate
  Release build with references on and benchmarks off for Python checks.
