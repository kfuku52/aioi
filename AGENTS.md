# aioi development

Follow AIOI_SPEC.md v0.3.0 and CODEX_PROMPT.md. Preserve the downloaded original
bundle in aioi_codex_spec_v0.3.0/ and its SHA-256 manifest. Do not alter it.

Use C++20 and CMake with aioi/aioi_core targets and include/aioi/ namespace.
Keep native builds independent of Python, Rust and nwkit. Mathematical Python
oracles are development-only, behind AIOI_ENABLE_REFERENCE_TESTS.
Never replace an unimplemented likelihood/reconciliation with a dummy score.
Keep unsupported commands/options explicit (exit 3). No implicit model fallback.
Distinguish M0 syntax/input validation from an implemented inference model.
Update docs/implementation_status.md with actual build/test evidence and limits.
No publication, remote repository creation or pushes are authorized.

## Standing five-method benchmark

For future inference/optimizer/performance changes, refresh the common five-method
comparison with `benchmarks/generax/fair_compare.py --aioi <actual-new-binary>`
and include GeneRax DL/DTL and aioi DL/DTL/DTLX in the readout. Follow the reusable
protocol in `benchmarks/generax/README.md`; do not choose methods based on observed
accuracy. Reuse only exact execution keys with verified output inventories.
Preserve historical runs and identify reused timing dates/conditions. Always show
missing/failed/partial/timeout rows, limits and denominators. Keep matched wall
ceilings distinct from matched consumed time or likelihood evaluation counts.
Update `docs/five_method_comparison.md` and implementation status with actual
evidence; new cohort/model scope needs an explicit recorded suite.

# Memory lookup and maintenance

When a task needs saved memory, first locate relevant entries with targeted search
or metadata, then reread only the small source passages needed. Do not load the
entire index by default. Expand the search when evidence is insufficient.

Before changing formal memory, locate and follow its existing write gateway and
check for open transactions. If another task owns an affected transaction, pause
that portion and continue independent work; never take over or overwrite it.
If the gateway or transaction status cannot be established, stop the memory write
and report what is missing. These rules do not authorize creating memory stores.

