# Guarded DNA SPR panel reuse adopted

26 December 2026 JST · aioi 0.1.62-dev · base `67cdf545` · M4/M6

[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · RQ-08–12, RQ-18, RQ-20

`/usr/bin/patch -p1 -F0` applied the [trial patch](../../benchmarks/streamed_spr/dna_rescore_work.patch)
in 23 hunks without offsets or rejects. All four measured SHA-256 values
and all 21 preserved specification files matched.

| File | Adopted SHA-256 |
| --- | --- |
| `include/aioi/detail/spr_likelihood.hpp` | `8b6305be711fc04c0a88153914e064720595431863b724477a36e64562f0fe28` |
| `src/search/nni.cpp` | `27be05ca3082198564ac7b0ac863c6148fbd3efdc43d7023ebf8490ed9c40c27` |
| `src/sequence/spr_likelihood.cpp` | `2662de8964afeba09b43c579ad75be3e777359c000506816cd938bf02b27051e` |
| `tests/unit/spr_boundary_tests.cpp` | `92233c42bb5a37ab69967a25638d43d92b17ff802573be6b3a52eaf7105e33c9` |

## Scope and safety

The [trial](dna-rescore-work-20261226.md#change-and-safety) targets sequence
ranking even when reconciliation is impossible. Reuse requires guarded
positive edges, eight workers, a rate above 100, ≤1,536 patterns, ≥960,000
funded placements and no explicit CPU or memory cap. Projections can use
8 GiB from the seed and source scales up to 256 MiB.

Workers fill disjoint ranges before dependent nodes. Only complete scale
and target tables carry over within a source generation. One class tightens
the bound. Each cut recomputes fusion, path and all four weights. Uncertain
scales prevent rejection. Score order, fitted positions, contender checks,
deadline polls and charges in runs of at most 1,024 remain intact.

## Linux pairs reported by the parent

Shirokane `mjobs` used eight pinned Xeon 6966P-C cores and GCC 13.2 Release.
The [replay](dna-rescore-work-20261226.md#short-linux-cli-probes) fixed
the [X1-B endpoint](handoff-endpoints-20261226.md) root and fitted GTR+R4
model with T = L = 0, η ≈ 0.495435 and branches optimized. Baseline A
and patched B allowed one round, 500 million evaluations and 25,200 s.

| Job | Order | Wall s A / B | Wall saved | CPU s A / B | CPU saved |
| --- | --- | --- | --- | --- | --- |
| 137290601.1 | AB | 941.39 / 115.85 | 87.69% | 4,433.90 / 445.83 | 89.94% |
| 137290601.2 | BA | 919.61 / 128.20 | 86.06% | 4,260.51 / 444.58 | 89.57% |

All four stopped at the evaluation cap (partial, exit 6). Model, rates,
scores, ledger, ordered trace, Newick and RF matched. Final reconciliation
differences were zero. The 120 s control `137290601.4` reached 51,663,974
versus 500 million evaluations. The incompatible η = L = 0 control
`137290601.3` was cancelled and replaced after a nonfinite result.
Boundary jobs `137291572.1–3` matched and ran faster in 9/9 measured pairs.
These timings cover capped work. The parent handles Linux verification
including normal stops, the full suite, five-method comparison and status.

## Local checks

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 · CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412` · `--parallel 4`.
All CMake builds matched the baseline's 100 compiler warnings.

| Check | Passed | Scope |
| --- | --- | --- |
| [Release selection](dna-rescore-work-20261226.md#verification-and-limits) | 32/32 | 70.92 s |
| ASan/UBSan, `-O1 -DNDEBUG` | 32/32 | SPR 5/5 in 216.42 s, remaining 27/27 in 467.11 s, verbose SPR repeat 5/5 |
| Python 3.12 references | 4/4 | Model transfer, mixture roots, FreeRate, exact X1 |
| `high_rate_guards` and `dna_panel_reuse` | 6/6 | TSan generic and ordered Arm, ASan/UBSan ordered Arm |

The two routines cover 240,000 placements, ties, interruption and retry,
unsafe fusion and a nonfinite last site. No skips, suppressions or
sanitizer findings. Local checks exclude x86 AVX.

The [archive and plan](handoff-linux-20261225.md#audit-and-limits)
hashes matched before safe extraction. All 30 inputs verified. Both
[X1-B boundary CLIs](wide-spr-certificates-20261225.md#matched-production-prefixes)
returned exit 6 at 1,939,997 evaluations with J = −6990942.630230608,
480 reused blocks and zero reconciliation difference. Model, scores,
ledger, ordered trace, Newick, quality and all 1,005 warnings matched.

Four panels on the X1-B start and first 65 sites spanned rates
0.0001–63,330.3667 and lengths 0.0000021–10. Against unfiltered scoring,
19,824 survivors matched bitwise and 620,176 drops fell strictly below
their floors. Independent pruning on 12 materialized trees agreed within
1.17 × 10⁻¹⁰ log units. Denying projections, scales, hints, partition marks
or padded penalties separately gave 1,200,000 valid decisions including
retries. Some fallbacks pruned eight fewer placements.

Three synthetic 8,192-tip positive-η searches per build matched bytewise
on scores, ledger, trace and tree at a simulated deadline after 1,120,000
charged SPR placements. Two initial probes missed their activation checks.
All 48-site scores tied and the 129-site fit produced 12 zero branches.
With 385 sites, B reused 25 blocks and rejected 959,777 placements versus
959,774 on A. Both stopped at 1,548,536 evaluations before shortlist selection.
