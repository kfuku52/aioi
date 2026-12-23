<!-- BEGIN KF AGENT POLICY: source=https://github.com/kfuku52/kf-agent-policy; version=15; sha256=5b1ab97e403fd5da6de89933816e78c124a0d6d6cfc52d395f8639cf4d33824d -->
# Common agent policy

Repository-specific instructions refine or override these defaults.

## Goal and deliverables

Identify the requested outcome, deliverables and observable acceptance criteria.
Use relevant examples and contracts to choose a check that could fail. For a review,
investigation or plan, deliver that analysis. For implementation, keep working
through verification within the authorized scope. Resolve routine choices
without asking for approval of intermediate steps.

## Execution and verification

- Choose the simplest approach that meets the criteria. For long work, check
  progress against them and resume unfinished items after interruptions.
- Exercise affected behavior in the actual target. Use the repository's checks
  for the change and phase. On failure, diagnose the cause, correct it within
  scope and rerun affected checks. Change approach if progress stalls. Never
  weaken checks or hide errors to get a pass.
- If a decision, permission or dependency blocks one part, finish independent
  work. Verify the outcome of an uncertain external write before retrying.
  Stop at verified completion, an explicit limit or a concrete blocker
  with no authorized way forward.
- Finish by checking each deliverable and reviewing the diff. Report results,
  evidence and any unmet criteria, including skipped checks and blockers.

## Document editing

In Word and similar editors, use the application's default user name for new
tracked changes and comments, with configured initials as-is where supported,
unless explicitly directed otherwise. Never guess missing values or use the
assistant's name as a fallback. Preserve attribution for the original creator
and existing reviewers. Verify attribution in the saved document.

## Repository constraints

- Inspect the worktree and preserve unrelated edits. Keep the task branch or
  use the default branch for new work unless directed otherwise.
- Preserve public APIs, formats and saved data unless a breaking change is
  authorized. Update affected consumers, tests and docs together.
- Validate at trust boundaries and after relevant mutation. Reuse internal
  guarantees. Add runtime checks for concrete failure modes or requirements.
  Keep one-off audits out of normal runs.
- Require demonstrated incompatibility for library pins or upper bounds.
  Keep reproducibility locks separate.

Use the matching skill in `.agents/skills/` for the work in scope.

| Work | Skill | Acceptance |
| --- | --- | --- |
| GitHub push or release | `prepare-github-push` | Version bumped for push, protections and scope preserved |
| Software performance | `benchmark-performance` | Comparable measurements and equivalent results |
| GitHub Actions | `optimize-github-actions` | Required coverage retained, no untrusted PR code on self-hosted runners |
<!-- END KF AGENT POLICY -->

# aioi development

For implementation, use the relevant requirements in `AIOI_SPEC.md` v0.3.0
and [the implementation brief](CODEX_PROMPT.md). Preserve the original
bundle in aioi_codex_spec_v0.3.0/ and its SHA-256 manifest. Do not alter it.

Use C++20 and CMake with aioi/aioi_core targets and include/aioi/ namespace.
Keep native builds independent of Python, Rust and nwkit. Mathematical Python
oracles are development-only, behind AIOI_ENABLE_REFERENCE_TESTS.
Never replace an unimplemented likelihood/reconciliation with a dummy score.
Keep unsupported commands/options explicit (exit 3). No implicit model fallback.
Distinguish M0 syntax/input validation from an implemented inference model.
Record implemented requirement IDs, build and test results, and unresolved
limits in `docs/implementation_status.md`. See [README](README.md) for native
CMake and CTest commands.
Push to main only when explicitly requested. Creating remotes or publishing
releases requires separate explicit authorization.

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
