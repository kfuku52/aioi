# Twelve inference-accuracy proposals, 2026-10-25

Requested scope: assess twelve proposals independently, investigate the promising
ones, and push only demonstrated improvements to main. Baseline main is
`2814e623f442e142275b6ba9ccd88cc2b7c87614` (0.1.6-dev), identical to freshly
fetched origin/main at registration. The original checkout has 548 modified or
untracked entries and is preserved. This study uses a separate managed worktree.

| ID | Proposal |
|---|---|
| 01 | Refine all five local NNI branches before candidate selection |
| 02 | Improve alternating tree, branch and model-parameter convergence |
| 03 | Profile root and eta consistently on topology candidates |
| 04 | Improve deterministic restart allocation and starting-tree diversity |
| 05 | Escape local optima with a progressive SPR neighborhood |
| 06 | Improve substitution/ASRV optimization without changing the model |
| 07 | Reduce detection-probability and loss-rate confounding |
| 08 | Correct rate-boundary optimization and zero-rate escape |
| 09 | Improve branch-likelihood numerical accuracy and boundary handling |
| 10 | Improve eta endpoint and multimodal profile searches |
| 11 | Preserve the best evaluated candidate at budget interruption |
| 12 | Audit likelihood-cache invalidation across model/tree changes |

Each proposal receives a distinct subagent assessment. Assessments distinguish
source evidence, historical experiments and new measurements. Agents initially
perform read-only review; builds and inference are coordinated by the parent.

Follow-up registered before generating outcomes: the local-branch proposal uses
fresh seed `2026102519`, four pure-X1, eight DTLX, four MSC and four DL families,
eta `{0,.15,.3,.6}` where defined, paired 100/500-site prefixes (112 inputs,
20 biological families). Reuse the existing independent generators and
metadata-only admission rules. All five methods receive every input, 60-second
ceilings, 500000 counted native evaluations, SPR5/K24 and seed0. Compare baseline
and the local-branch candidate, including the boundary repair (which does not
affect JC), using the same registered epoch/cache; external exact-key results
may be reused and must be identified. Do not tune on this new cohort. Adopt only
with a verified complete-output improvement, no newly failed inputs, at least one
strictly improved native-model family RF mean, and no mean family RF regression
for any native model. Otherwise preserve the experiment
and omit the candidate from the delivered product.

Adoption requires a minimal reproducible problem, an affected regression that
fails before the change and passes afterward, independent score verification,
and a paired comparison against the immutable baseline. Higher likelihood is
an optimization improvement, not by itself improved true-tree accuracy. Tree
accuracy is normalized unrooted RF against simulation truth; report rooted RF
separately where relevant. A new accuracy claim requires an explicitly recorded
cohort selected before outcomes, all proposed variants on the same inputs, all
failures/partials/timeouts/missing rows, and family-level denominators. Historical
cohorts are regression data, never relabeled as held-out confirmation.

Run the actual final binary through the standing five-method protocol: GeneRax
DL/DTL and aioi DL/DTL/DTLX, all 112 existing inputs/20 families. Preserve exact
execution keys and complete inventories; reuse only verified exact keys. Equal
wall ceilings do not imply equal consumed work or equal likelihood evaluations.
Timings are descriptive; this is primarily an accuracy study. A pre-existing
unrelated 10,000-gene inference (PID 7913) was observed using one CPU on this Mac;
it is not interrupted or used to support a speed claim. Do not overlap this
study's inference with its own builds/tests/audits.

Delivery uses repository CMake/CTest entrypoints: Release native, mathematical
references, full ASan/UBSan and install/version contracts. Native build and runtime
remain independent of Python/Rust/nwkit. Original specification bundle and manifest
remain unchanged. Follow the existing version scheme before push, review the
outgoing diff, and compare against the fixed remote base. No release/tag or new
remote is authorized.
