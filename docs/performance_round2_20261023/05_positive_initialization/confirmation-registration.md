# Proposal 05 deeper validation registration

Registered after the favorable first series, before any confirmation measurement
or new reference-model validation. The original driver, production sources,
registration, build scripts, run scripts, binaries, and first-series samples stay
unchanged. This adds validation scope; the original adoption gate is unchanged.

Confirmation: all original 28 cells, original deterministic values and binaries,
one warmup pair plus seven alternating pairs. Multiply EVERY first-series loop
count by five, equally for baseline and candidate, targeting about 0.5 s per
kernel sample. This improves duration without choosing cells from their observed
speedups. Keep every row, CPU/RSS/allocation probe and exit. The same bitwise output
and zero-warmed-allocation assertions apply. The operator needs reproducible >=5%
affected-path wall reduction under the original gate before adoption; no broad
whole-CLI speed claim follows.

Additional fixed public reference-model cohort: species tips {4,16,50}, balanced
and comb, both descendant-transfer modes, origins {uniform,crown}, ascertainment
{false,true}, detection {1e-6,.8}, DL {.02,0,.3} and DTL {.08,.04,.3}, eta {0,.3,1}.
These 576 configurations use a six-gene tree and deterministic root/NNI variants.
Construct `UndatedDtl` with optimization/cache disabled and positive-subtree
aggregation, batched reference solve; record all three score fields, operation
counts, all four analytic gradients and gradient score fields, ascertainment,
extinction residuals, finite-process certificates, extinction vectors, clone-rate
updates and repeated-call scores. Baseline and candidate complete records must be
bit identical. Analytic gradients have their own signed aggregation implementation;
they are affected-state compatibility controls, not a gradient speedup claim.

Additional ML fixture: native public `ParameterEstimator` on the existing small
JC/six-gene alignment pattern, initialized with the complete positive-subtree
reference backend. Use analytic rates {false,true}, budgets {20,100}, eta .3,
fixed branches, and record fitted rates/eta, scores, accepted update result and
charged evaluation count. Baseline and candidate records must be bit identical,
fit must respect its budget and preserve monotonicity. This intentionally uses the
public reference backend as an optimizer compatibility test; default search/ML
continues to use its existing optimized backend.

Run the original positive-recipient reference unit test with baseline/candidate
complete production libraries and compare output. Run the unchanged standalone
operator harness with ALL translation units consistently compiled with ASan/UBSan
(it has no core/newick/timing dependency). Build a full isolated Debug sanitized
core AND pinned BEAGLE consistently, then run the original positive-recipient unit
test and this new complete public reference/ML driver. Do not mix sanitized libc++
vector code with uninstrumented frozen library objects. Only these affected tests
run here; the parent owns final combined sanitizer/native/reference/CLI/five-method
validation after any integration.

CLI scope: no user-facing aggregation switch is invented. Existing final
verification already uses this operator: `src/cli/analysis.cpp` calls
`make_reconciliation(...,true)` and `src/reconciliation/dated.cpp` chooses
`positive_subtrees` with batched dense solve for final undated verification. A
kernel gain can reduce this final phase; it does not alter search-score work or
ML trajectories, and whole-CLI gains require the parent's measured evidence.
