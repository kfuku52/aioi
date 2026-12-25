# Default DTLX boundary deadline

25 December 2026 JST · snapshot `526ada38` · 0.1.61-dev to 0.1.62-dev

AIOI_SPEC v0.3.0 · M4/M6 · RQ-11, RQ-12, RQ-14, RQ-20, RQ-21

Eligible [DTLX ML searches](../file_formats.md#experimental-dtlx-boundary-handoff)
now use the existing `0.975` schedule. The CLI and `run_analysis` share
the decision. An explicit fraction takes precedence. To retain the former
schedule, use `--dtlx-boundary-wall-fraction off`. Library callers can set
`use_default_dtlx_boundary_wall_fraction` to false in `AnalysisOptions`
and leave the fraction unset.

## Local checks

macOS 27.0.1 arm64, AppleClang 21.0.0 and CMake 3.31.8 with offline
BEAGLE `615c85312953c7febffc0d79b213d060e5302412`. Both versions used
separate temporary Release builds. Python 3.12.16 compared receipts.

```sh
cmake -S . -B "$build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$beagle" \
  -DFETCHCONTENT_FULLY_DISCONNECTED=ON
cmake --build "$build" --parallel 4
ctest --test-dir "$build" --output-on-failure
cmake --install "$build" --prefix "$stage"
```

The baseline passed six focused contracts. The candidate passed **86/86
native tests** in 329.75 s with no skips. The installed binary also passed
the version, CLI and analysis contracts. Both builds emitted the same
100 compiler warnings, mostly conversions and shadowing. The version
contract emitted a CMP0054 developer warning. All 21 preserved
specification files matched their SHA-256 manifest.

The [analysis contract](../../tests/integration/analysis_contract.cmake)
uses a 60 s nonbinding limit and deterministic work caps. On
[`seed_eta/gain.fa`](../../tests/fixtures/seed_eta/gain.fa) with JC, one round,
seeds off and 200 trials, the default and explicit `0.975` targeted 58.5 s.
Both charged 150 boundary and 50 main evaluations. No joint fit started.
`eta_estimated` was false. With `off` the legacy flag was true and the
verified objective stayed at −374.2194363410422. Forcing `1e-15` charged
one initial score, 16 η trials, one verification and 182 main evaluations.
The global evaluation stop remained exit 6.

Both MSC guide modes charged 22 trials on the 12-tip fixture. With 221
total, the default left 199 for ordinary search and explicit `0.975`
returned exit 3. With 222, the handoff policy applied. Global CPU and
wall expiry before scoring returned exit 6 with zero evaluations and
both handoff flags false when eligible. In 15 output replacements, the
receipt and progress log agreed and no stale tree survived. Wall expiry
took priority when both limits expired. The README example completed in 37,830
evaluations with a 3,510 s target. Thirteen direct library cases matched
the CLI, including four invalid inputs and one unsupported combination.

## Compatibility and limits

In 12 eligible settings the new default matched explicit `0.975` on both
binaries. Explicit `0.7` and `1e-15` matched across versions. Across all
22 settings `off` matched the former default. All ten ineligible defaults
were unchanged. Checks covered automatic and fixed ceilings through 10¹²,
screened seeds, fixed and optimized branches, MAD, guidance, memory limits,
DNA and AA. Models, scores, trees with lengths, ordered trace actions,
stage budgets and verification differences matched exactly within each
comparison. Elapsed times, version strings and command lines can differ.
Of 138 runs, nine succeeded, 111 stopped on evaluations and 18 on rounds.
No unexpected exits. Absolute final reconciliation differences were at
most 1.78 × 10⁻¹⁵. The 1,306 run warnings matched across paired policies.
The comparison initially flagged the memory planner's diagnostic. The
full rerun checked the reported cache sizes against each run's own receipt
because resident memory varies.

The [prior Linux comparison](refine-linux-20261225.md) used a 3,600 s
ceiling with a nominal 90 s left. Five of six cases reached the target.
All five profiles finished, but no joint fit started in those five.
Likelihood improved, tied or fell in 4/1/1 cases. Robinson–Foulds distance
improved, tied or worsened in 2/2/2. At 1,200 s with `0.96`, three of six
profiles ran out of time. Equal ceilings allow unequal work. These results
do not guarantee convergence, accuracy or speed. Cluster runs, the full
delivery suite, five-method comparison and integrated status are separate.
