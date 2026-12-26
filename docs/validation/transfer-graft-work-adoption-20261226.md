# Joint adoption of transfer graft reuse and LG panels

26 December 2026 JST · aioi 0.1.65-dev · snapshot `3c809607` · M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§6–8, 12–13, 15–16 · RQ-04–06, 08–12, 16–18, 20

Applied [transfer_graft_work](../../benchmarks/streamed_spr/transfer_graft_work.patch)
then [layered_lg_panels](../../benchmarks/streamed_spr/layered_lg_panels.patch)
with `/usr/bin/patch -p1 -F0`. The patches touched three and five disjoint
files without offsets or rejects. All eight SHA-256 digests matched and
scratch reversal restored the originals. The second patch already includes
[gapped_transfer_lg](gapped-transfer-lg-20261226.md)
and [wide_lg_stream_reuse](wide-lg-stream-reuse-20261226.md).

## Where the paths overlap

* [Transfer graft reuse](transfer-graft-work-20261226.md#exact-reuse-and-its-limits)
  builds immutable outside rows before scoring. Reuse requires an exact
  normalized vector, unchanged edge and original sibling row. Each step
  reapplies the current log scales in order. Missing rows use ordinary solves.
  Short budgets, radius scans and explicit memory plans skip setup.
* [Layered LG screening](layered-lg-panels-20261226.md#which-scorer-runs)
  can consume those scores on broad positive-transfer scans at η = 0 with
  positive biological extinction. Uncertain projections and identity pairs
  stay open. Only fully funded clade or lossless scans with unambiguous
  tips can share measured paths and sequence outside rows. Workers finish
  disjoint site ranges before scoring separate cuts. Deadlines discard
  uncommitted work. Rechecks and final verification remain.
* Limits include 384 MiB for reconciliation rows including the table,
  64 MiB for transfer penalties and 160 MiB for measured LG paths.
  Setup and worker scratch can raise RSS beyond these separate limits.

## Local verification

Darwin arm64 · AppleClang 21 · CMake/CTest 3.31.8 · CPU BEAGLE 4.1.0
at `615c85312953c7febffc0d79b213d060e5302412`. Scratch Release builds used
`BUILD_TESTING=ON`, local `AIOI_BEAGLE_SOURCE_DIR` and `--parallel 4`.
All 21 bundle files and the [archive, 30 members and six-case plan](handoff-linux-20261225.md#audit-and-limits)
matched their hashes.

| Focused checks | Passed | Seconds |
| --- | --- | --- |
| Native union of both trial selections, references off | 65/65 | 459.05 |
| Model transfer, directional/codon, X1, AA and FreeRate references | 5/5 | 32.83 |
| ASan/UBSan, inside, neighborhood, boundary, sequence candidates, parallel SPR, CPU/memory budgets and two allocation tests | 9/9 | 1,726.53 |
| TSan, parallel SPR reconciliation and DTL neighborhood | 2/2 | 443.07 |
| TSan, [wide and transfer LG driver](layered-lg-panels-20261226.md#additional-checks) | 2/2 groups | ~1,831 |

Enabling `AIOI_ENABLE_REFERENCE_TESTS` with Python 3.12.16 and NumPy 2.5.4
preserved the CLI SHA-256 (`8a15f8362c4c` prefix). Separate builds used
`AIOI_ENABLE_SANITIZERS=ON` or `-fsanitize=thread` throughout the core and
drivers. No CTest failure, skip or sanitizer finding. Each clean build emitted
100 compiler warnings including 51 sign conversions and 23 shadowed names.
Runs overlapped. Durations are for verification only.

* Release and ASan/UBSan each passed 92,630 inside checks including 10,000
  move/rollback sequences and 6,120 signed SPR inspections. Only ordinary
  Release enabled the ordered Apple specialization. Sequence checks totaled
  2,072,343 and 1,964,397 respectively. Both covered medium LG admission at
  399, 400, 999 and 1,000 tips and 8,192-tip boundary tests for allocation
  limits, interrupted panels, retries and NNI-only charges.
* A separate eight-worker Release probe compared 8,192 graft scores per
  case on 256 tips. All eight blocks matched ordinary scoring byte for byte
  after normal setup, three injected setup failures, explicit memory
  planning, setup expiry and retries after owner and worker failures.
  Its scratch wrapper emitted one return warning for the unused renamed
  test entry point.
* The [408-tip LG+R4 control](mid-spr-ranking-20261226.md#reproduction)
  at η = 0.4 stopped at seven rounds (exit 6), 857,577 evaluations and
  J = −59818.082719294005. Final reconciliation difference was zero.
  Schema and stdout checks passed with 28 expected warnings and empty
  stderr. The tree hash prefix matched. The raw trace prefix `9f71201b612a`
  differed from `199dc784e2da`. Restoring only the 0.1.62-dev label in all
  23 records in memory reproduced the historical prefix.
  [Independent pruning](../../benchmarks/generax/edge_speed_aa_verify.py)
  differed by −1.32 × 10⁻⁹ nat.

Two eight-worker scratch probes used the 10,000-tip AA starts, LG+R4,
complete detection and D/T/L = 0.14/0.008/0.023. Ordered graft scores
matched bitwise with first-refill budgets of 8,192 and 1,000,000.

* Mosaic matched all 120,000 sequence scores and ranks. Floors from
  the first 1,024 moves rejected nothing, failing the activity check.
* Skew used 160,000 moves with zero floors except for 1,650 exact ties and
  1,790 open positions including known leaders. All 3,440 survivors matched bitwise and
  all 156,560 drops were strict, including 156,280 early targets.
  The initial joint heap comparison failed on internal positions.
  Both heaps had the same cutoff. Sorting independently confirmed the
  8/4/4 rankings and all 12 unique candidates in restored scan order.

**Separate LG precision limit.** The [earlier independent checks](layered-lg-panels-20261226.md#independent-numerical-limit)
missed the 10⁻⁷ nat tolerance in 4/7 comparisons. Independent minus reported
was −1.59256160 × 10⁻⁷ on Mosaic AA and −1.47614628 × 10⁻⁷ on Skew AA
in both arms. Transition matrices are unchanged. Retest those fitted states
in separate [matrix work](lg-matrix-stability-20261226.md).

## Supplied Linux evidence

Shirokane · GCC 13.2 · eight physical cores · baseline → candidate wall
seconds. Mosaic precedes Skew. The [Linux handoff](handoff-linux-20261225.md)
and [completed endpoints](handoff-endpoints-20261226.md) describe historical
0.1.62-dev snapshots with separate revision labels and timings.

| Job | Scope and work | Result |
| --- | --- | --- |
| `137346717` | Graft alone, 2.581M evaluations | 3/3 wall wins per case. DNA saved 36.8% and 39.1%, AA 12.0% and 12.0%. |
| `137346717` | Graft alone, 32.021M DNA | 406.29 → 133.93 s and 318.73 → 112.46 s (67.0% and 64.7% less). |
| `137340171` | Gapped LG alone, 32.021M AA | 1,569.09 → 978.14 s and 1,577.41 → 1,122.04 s (37.7% and 28.9% less). Results unchanged. |
| `137326538` | Wide LG alone, two normal X1-A finishes | 5,737.70 → 4,800.82 s and 5,810.48 → 4,778.74 s (16.3% and 17.8% less). J and RF unchanged. |
| `137347596` | Joint 0.1.65-dev, 2.581M, Mosaic and Skew DNA and Mosaic AA | 6/6 measured pairs used less wall and CPU time after excluding one warm-up pair per case. |

The first six graft jobs and first three completed joint controls matched
exactly on tree, model, ordered trace, search, J and RF. J sums sequence
log likelihood and log summed reconciliation likelihood. RF is raw unrooted
Robinson–Foulds distance. Fixed evaluation prefixes are partial searches.
Their savings cannot establish a whole-ML gain or be added across trials.
The remaining joint controls, full suites, five-method comparison and
implementation status belong to the parent run.
