# Medium SPR ranking and BEAGLE partial reuse

26 December 2026 JST · aioi 0.1.63-dev · snapshot `b7f20c6e` · M1/M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · RQ-04–06, 08–12, 16–18, 20

Applied [the successor](../../benchmarks/streamed_spr/sparse_conflict_rescue.patch)
once with `/usr/bin/patch -p1 -F0`. It includes [medium ranking](mid-spr-ranking-20261226.md).
All 31 hunks and six target SHA-256 digests matched despite line offsets in
`nni.cpp` and `likelihood.cpp`. Scratch reversal restored all six originals
byte for byte. The [timed handoff](verified-handoff-refine-adoption-20261226.md)
and [FreeRate fits](freerate-sweep-work-adoption-20261226.md) remain intact.

The [trial](sparse-conflict-rescue-20261226.md#dispatch-and-correctness)
found rounding differences even on neutral moves. Single DNA moves keep
their own scores. Only exact zero paths with incompatible masks prove
conflicts. Ranking protects all three shortlists, exploratory positions,
fitted placements and contender checks.

Eligible 500–999-tip DNA R4 rechecks skip ancestors only after a byte match
on all 16 doubles per pattern at the pivot. Mismatches run the suffix.
Both paths rebuild subtree scale totals. Cursor, model or kernel changes
invalidate reuse. Releasing the workspace frees both buffers. Streaming,
resource exclusions and uncached final verification retain ordinary pruning.

## Local verification

Darwin arm64 · AppleClang 21 · CMake 3.31.8 Release · `--parallel 4` ·
benchmark tests on · CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
API and MIT license checks passed. All builds retained the same 100 compiler
warnings. No CTest failures, skips or sanitizer findings.

| Focused CTest selection | Passed | Seconds |
| --- | ---: | ---: |
| [Native trial tests](sparse-conflict-rescue-20261226.md#verification) plus workspace, shared root, recipient NNI, parameter bounds and reconciliation reuse | 52/52 | 93.21 |
| Trial references plus model transfer and directional codons, Python 3.12.16 | 5/5 | 10.06 |
| ASan and UBSan including SPR, candidate, BEAGLE, budget and recovery tests | 24/24 | 389.67 |

* Standard Apple sanitizer builds disable ordered reuse. Separate ASan/UBSan
  and TSan probes with `AIOI_ORDERED_APPLE_TRANSITION=1` each passed 151,954
  checks. All 294 finite and two impossible scores matched ordinary pruning
  bitwise. Reuse saved 13,949 updates and occurred on three placements
  whose scores differed from the previous score by more than 10⁻⁶.
* The local CLI uses serial CPU-4State-Double rechecks. Under TSan, direct
  eight-lane pruning matched every serial partial and root score on 12 hits
  and 12 misses across dense and mixed tips. Linux x86 dispatch remains
  a separate integration check.
* Both reuse buffers recovered from injected allocation failures with
  296/296 scores unchanged per run. At 400 tips, injected `bad_alloc` and
  `resource_unavailable_try_again` during
  lookahead preserved the 537,541-charge DNA search. Simulated deadlines
  matched capped scores, traces and trees at 19,785 charges during DNA
  panel preparation and 28,512 during positive-η LG readout, including retries.

## Local fixed work

On the [512-tip deep fixture](sparse-conflict-rescue-20261226.md#reproduction)
both builds requested eight threads and used four. Reports and diagnostics
matched except for executable path, time and peak RSS. Tree, ordered trace
and quality files matched byte for byte.

| Limit | Charges | J | BEAGLE updates before → after | Proved conflicts |
| --- | ---: | ---: | ---: | ---: |
| One round per stage | 116,128 | −4334.995818154 | 1,964,765 → 761,950 | 3,800 |
| Shared evaluation cap | 240,000 | −5045.952088064 | 5,762,608 → 2,143,724 | 11,132 |

All four runs returned feasible partials (exit 6), six matching warnings each
and valid reports. Maximum absolute differences were 1.39 × 10⁻¹¹ against
[independent pruning](../../benchmarks/generax/edge_speed_aa_verify.py)
and 1.78 × 10⁻¹¹ in final reconciliation. These single pairs measure work
only. The trial saved no updates on its balanced control.

## Linux evidence at the cutoff

Supplied Shirokane job `137312099` used GCC 13.2 Release on eight bound
cores. The historical 0.1.62-dev candidate predates `1b476938` and
`3c1b7249` and used the same medium algorithm.

Of 20 paired real Triphyophyllum ML cases, 15 stopped normally, two reached
28 rounds per stage and three were pending. All 17 completed pairs matched
on final J, model, rates, search counters, ordered trace and tree. Wall and
CPU each improved in 16/17 pairs, with median paired savings of about 7.4%
and 16.1%. On the 600-tip OG35 DNA prefix, wall time fell from 3,695.14
to 2,559.69 s and CPU time fell 51.7%. RF to truth and speed at normal
stop on difficult families remain unknown.

The [Linux handoff](handoff-linux-20261225.md) and [six endpoints](handoff-endpoints-20261226.md)
cover 10,000-tip searches outside this dispatch. The archive, 30 files,
etahour plan and receipts matched their digests. The parent run tracks
0.1.63-dev Linux controls and long pairs, full suite, five-method comparison
and implementation status separately.
