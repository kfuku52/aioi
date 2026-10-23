# Rejected scalar DenseLu experiment

Both candidates failed the unchanged strict numerical gate before timing.
Do not integrate `candidate.patch`. See
`docs/performance_round2_20261023/10_dense_scalar/report.md` and the preserved
attempts/results. The current candidate patch is the second, residual-only
implementation; both that patch and the first local-accumulator implementation
have explicit reproducible counterexamples. No speed claim was measured.

The original timing driver is retained for investigation provenance, not as a
successful benchmark. Any future redesign requires a new preregistration and fresh
output directory; do not overwrite the preserved failed attempts.
