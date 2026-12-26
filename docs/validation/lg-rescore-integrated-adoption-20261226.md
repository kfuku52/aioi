# LG+R4 screening with isolated zero edges adopted

26 December 2026 JST · aioi 0.1.62-dev · base `8d396cdd` · M4/M6

[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§6–8, 12–13, 15–16 · RQ-04–05, RQ-08–12, RQ-16–18, RQ-20

`/usr/bin/patch -p1 -F0` applied all 13 hunks of the
[integrated patch](../../benchmarks/streamed_spr/lg_rescore_integrated.patch)
over [DNA panel reuse](dna-rescore-work-adoption-20261226.md) without offsets.
Reversing the patch in scratch restored the four input files byte for byte.

| File | Adopted SHA-256 |
| --- | --- |
| `include/aioi/detail/zero_length_spr.hpp` | `25599c623c57c8ca83eb276175667daa8c8dff7cd4cca054be375e29c87f4e37` |
| `src/search/spr_clade.hpp` | `b42b1021367275942cbbae9a4f8851c9f348a1a23620095c72d7687a05d9f64b` |
| `src/sequence/spr_likelihood.cpp` | `c417b30a7243d54a7da04422a3b28307792a97c6ed3d1cfb0f0da17b54aa7604` |
| `tests/unit/spr_boundary_tests.cpp` | `0f92b9ca14ce5742fafa8439e276b2120a3ca721183bc462041a1e593d3a3b1c` |

## Scope and safeguards

The [integrated trial](lg-rescore-integrated-20261226.md#what-changes) extends
subtree reuse and early rejection to independent lossless LG ranking.
An impossible reconciliation can still win a sequence slot. Reuse starts
at 120,000 selected moves with eight requested workers and no CPU or memory
cap. Each isolated zero protects cuts and targets incident to either
endpoint, including edges involved in suppression and fusion. Unsafe source
matrices or missing guards disable rejection for the panel. Unsafe fusion
or one uncertain pattern protects the entire cut. All four rates contribute
to scores. High-rate DNA still requires positive edges.

Workers finish disjoint subtrees before processing their ancestors. Each
cut has one owner. Only complete tables carry over. Matrix validation
polls every 256 nodes and ordered readout charges at most 1,024 placements
between polls. The summed X1 objective and contender checks are unchanged.

## Local verification

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 · CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412` · Release · `--parallel 4`.
The [archive, plan and inventory](handoff-linux-20261225.md#audit-and-limits)
matched. After digest verification, safe extraction reproduced 30/30 files
and the ordered digest. All 21 preserved specification files matched.

| [Focused checks](lg-rescore-integrated-20261226.md#reproduction) | Passed | Elapsed s |
| --- | --- | --- |
| Native Release | 41/41 | 158.75 |
| Reference-enabled Release, same native selection | 41/41 | 228.05 |
| Python references including mixture roots | 5/5 | 30.10 |
| ASan and UBSan, `ctest -R spr` at `-O1 -DNDEBUG` | 5/5 | 513.96 |
| ASan and UBSan, ordered Arm LG scorer | 1/1 | 88 |
| TSan, generic and ordered Arm LG scorers | 2/2 | 319 and 218 |

No skips or sanitizer findings. The separate probes ran
`lg_certificates` on 8,192 tips with an instrumented core. They cover
macOS arm64 only. All 51 core, CLI and boundary test objects matched
between Release builds. Each build repeated the baseline's 100 compiler
warnings. The baseline passed `spr_boundary` but failed the new LG
activation check as expected.

The references used Python 3.12.16 with NumPy 2.5.4, SciPy 1.18.1
and jsonschema 4.26.0. They covered model transfer, mixture roots, AA,
FreeRate and 4,280 exact X1 cases. Maximum absolute errors were
1.42 × 10⁻¹⁴ for AA and 1.88 × 10⁻⁹ across 15 fixed FreeRate cases.

Scratch checks matched edge incidence for all 16,384 zero sets on eight
tips and all 16,382 single zeros on 8,192 tips. Only the two root edges
failed single-zero admission. Flush-to-zero, directed rounding, subnormal
lengths and LG rates above 100 failed admission. All 16 incident scores
and 34 exact or one-ULP ties matched bitwise. The boundary test retained
true −∞ and reopened a cut on an uncertain last pattern.

Scratch tests denied allocations for the mask, scales, a partially built
traversal and padded sums in turn. Each retried the same 160,000 moves.
With a further retry after a deadline between passes, all 1,440,000
decisions preserved survivor bits and dropped only scores below the floor.
Independent scaled pruning on three materialized trees agreed within
7.28 × 10⁻¹² log units.

### Fixed boundary controls

The [two CLI controls](wide-spr-certificates-20261225.md#bounded-linux-reproduction)
used the original 10,000-tip starts with T = η = 0 and positive loss.
One local pair per case checked the existing boundary path. All four
returned feasible partial results at the evaluation cap (exit 6) with zero
final reconciliation difference. CLI output matched the schema-validated
run records. Within pairs, scores, model, search, ledger, tree, ordered
trace, quality, all 78 counters and all 1,005 warnings matched. Builds
and tests overlapped, so these runs supply no timing comparison.

| Case | Evaluations | J | Early LG targets | Reused DNA blocks |
| --- | --- | --- | --- | --- |
| X1-A LG+R4 | 1,619,997 | −4368839.401830725 | 1,561,463 | 0 |
| X1-B high-rate GTR+R4 | 1,939,997 | −6990942.630230608 | 0 | 480 |

## Earlier standalone Linux comparison

The parent reported two eight-core pairs on the saved
[X1-A endpoint](handoff-endpoints-20261226.md) with LG+R4, D ≈ 0.81826,
T = L = 0 and η ≈ 0.54565. Both arms optimized branches at a fixed root
with one round and a 500 million evaluation cap. A was the baseline and
B the [standalone LG trial](lg-rescore-work-20261226.md).

| Job | Order | Wall s A / B | Wall saved |
| --- | --- | --- | --- |
| 137292063.1 | AB | 4,601.09 / 517.53 | 88.75% |
| 137292063.2 | BA | 4,749.32 / 532.28 | 88.79% |

All four returns were partial (exit 6). Scores, trees, ordered traces,
rates and evaluation ledgers matched. The
[local integrated replay](lg-rescore-integrated-20261226.md#process-measurements)
saved 37.81% wall time at 1.6 million placements and took 9.97% longer
at 280,000. The paired integrated Linux measurement is pending. No
full-search speedup is inferred. The parent owns Linux verification,
full suites, the five-method comparison and implementation status.
