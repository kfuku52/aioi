# Candidate root scans at positive transfer and η = 0

25 December 2026 JST · aioi 0.1.61-dev · snapshot `4d9ca2ba` · M4/M6

AIOI_SPEC v0.3.0 §§3–6, 8, 12–13 · RQ-04–07, 09–12, 16–18, 20

Applied all 25 [patch hunks](../../benchmarks/streamed_spr/complex_rescore.patch)
at exact coordinates, including zero-context insertions. The
[repeat extension](complex-repeat-adoption-20261225.md) shifted all 19
`undated.cpp` hunks by 118 lines. Its test changes follow both insertions.
Reversing the delta recovered all four input files byte for byte.
All four independent merge hashes and 21 specification hashes matched.

| Adopted file | SHA-256 |
|---|---|
| `include/aioi/reconciliation.hpp` | `9aaa88c30b2727a8a9a715a03d1691fff7ae606a8240e69064504bf476d3856b` |
| `src/reconciliation/undated.cpp` | `37ada854037b2ed516980dd67e04a0e2f7aa88acb72aea689bb3f6c3d0cf130c` |
| `src/search/nni.cpp` | `1c6f053e433a06d5cd56f4b4f4fab0263f5f36201ea356ef6df57d6521feb4a0` |
| `tests/unit/inside_reuse_tests.cpp` | `38366ac2c34d856dc05a8bb135aa3dfc8dd255d34dc90b41f7b03f042d27d7a3` |

## Fixed work on this snapshot

A is the supplied snapshot. B adds only this delta. A temporary C++20
driver repeated the [trial](complex-rescore-20261225.md#fixed-work)
on four [regenerated folders](complex-inputs-20261225.md). All four
metadata hashes and 20 file hashes matched. DNA and AA share the trees
and mappings used here.

Each process requested eight threads and scanned SPR positions 0, 49157, 98314 and
147471 with radius four, 10,000 tips, 1,000 species, complete detection,
uniform origin, ascertainment on, D = 0.1 and L = 0.2. Timings include
worker setup, cursor, ordinary rechecks and teardown. After two warmup
placements per arm and folder, three pairs alternated AB and BA per
folder. Values are medians of six processes per arm and shape.

| Shape and T | Wall s A / B | Wall A / B | Paired range | CPU s A / B | Peak RSS MiB A / B |
|---|---|---|---|---|---|
| Mosaic 0.0088 | 7.78 / 4.99 | 1.56× | 1.11–2.53× | 15.38 / 11.90 | 348 / 599 |
| Skew 0.0000831 | 5.18 / 3.68 | 1.41× | 1.30–1.70× | 12.40 / 10.42 | 341 / 586 |

All 959,856 ordered scores per arm matched bytewise across 48 measured
tables. All 816 rechecks, leader scores and winners matched with zero
root changes. B made 166,443 and 167,575 table joins per process, matching
the trial. B used less CPU and wall time in all 12 pairs. Median gains
fell below the earlier 1.94× and 2.32×. Shared host load varied and the
baselines differ. These scans do not establish end-to-end ML speed.

## Review and failure checks

* Only fully funded candidate tables enter the new path. The CLI requires
  default caches and excludes CPU and memory limits. The worker requires
  eight requested threads, nearest rounding, at least 8,191 edges,
  511–2,047 species nodes and a hidden contraction bound below 0.95.
  Incumbents, prefixes, positive η, zero transfer and MAD keep their paths.
* One worker serves a fixed-rate shortlist. Mapped species and ordered
  child tokens identify immutable normalized rows, scales, copy counts
  and recipient means. A missing token blocks reuse above that child.
  Projection preserves subtree and ancestor addition order and exceptional
  sibling sums. The summed join, copy factors, solver, origin and
  ascertainment stay intact. Zero detection gave 16,398 identical
  negative infinities.
* Each lane owns its solver and scratch and writes distinct batch slots.
  Futures finish before the caller publishes rows or releases operands.
  Duplicate keys keep the first row and discard the extra projection.
  Uncached rows expire at last use.
  The 384 MiB retained join target sits inside the 1 GiB table allowance.
  The live check includes observations, transient projections and the
  next batch, with space reserved for schedule and scratch. Process RSS
  also includes the backends and allocator overhead.
* A failed batch discards the window. Unless time expires, search can
  retry the usual table and then score roots individually. Twelve cold
  and warm allocation faults on caller and helper threads withheld the
  table. All 98,292 retry scores matched bitwise. At 12,700 tips and
  1,024 species the workspace gate declined, the ordinary table returned
  25,397 finite scores and ten sampled roots matched ordinary evaluation.
  The caller checks expiry before consuming results and retains the
  best evaluated candidate on exit. Wall deadlines can change the prefix.
* Cursor order and one charge per placement remain intact. Scores at or
  above the leader minus 1e-6 receive ordinary evaluation. Replacement
  requires improvement greater than 1e-8. Two rerooted 4,097-tip scans
  matched all 16,382 ordinary scores. The same 58 rechecks produced
  four exact ties and two leader changes.

## Search and build checks

One NNI round used balanced trees, 4,097 genes mapped modulo 256,
eight DNA sites from the low two bits of `mt19937(20261225)`, fixed
GTR+R4 with a charged full recheck, T = 0.0088, all roots, two branch
iterations and NNI batching off. Trees with lengths, traces, scores,
stops and counts matched A at all four caps. Each final objective also
passed a fresh evaluation within 1e-7.

| Cap | Charges | Roots visited | B root lanes |
|---|---|---|---|
| 268602 | 268602 | 16382 | 1 |
| 268603 | 268603 | 16382 | 8 |
| 300000 | 300000 | 47687 | 8 |
| 2000000 | 515940 | 139247 | 8 |

The first two caps straddle the first funded table. The last run
reached the one-round limit with the same accepted NNI.

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake/CTest 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. All five builds emitted
the same 102 compiler warnings. No selected test failed or skipped.

```sh
cmake -S . -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BE"
cmake --build "$R" --parallel 4
tests='cpu_budget|memory_budget|x1_scope|recipient_ranges|paired_recipients|positive_recipients|solver_layout'
tests="$tests|root_stream|root_output|mad_rooting|inside_reuse|directional_root|recipient_nni|rate_reuse|timing"
tests="$tests|reconciliation_reuse|shared_root|candidate_selection|spr_stream|candidate_dp"
extra='memory_budget_contract|dtlx_cache_failure|parallel_spr_reconciliation|spr_boundary|spr_dtl_neighborhood|timing_contract'
ctest --test-dir "$R" --output-on-failure --no-tests=error -R "^(($tests)_correctness|$extra)$"
```

* Release passed 26/26 in 114.97 s. Inside reuse passed 92,572 checks
  including 10,000 move and rollback sequences. A passed 92,561 checks.
* A separate reference build with Python 3.12.16 and NumPy 2.3.5 passed
  2/2 with `AIOI_ENABLE_REFERENCE_TESTS=ON`, covering model transfer
  and 4,280 exact X1 checks.
* With `-O1 -DNDEBUG` and `AIOI_ENABLE_SANITIZERS=ON`, ASan and UBSan
  passed 2/2 for root stream and CPU budget. An eight-lane probe also ran
  under ASan/UBSan and separately under ThreadSanitizer. Both matched
  32,764 scores bitwise across NNI, interruption, retry and η changes
  without diagnostics. The probe checked rounding, team size, edge
  count, CPU and memory guards.

No concrete defect surfaced. Full CTest, cluster ML, the five-method
comparison and integrated status remain with the parent run.
