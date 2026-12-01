<!-- BEGIN KF AGENT POLICY: source=https://github.com/kfuku52/kf-agent-policy; version=13; sha256=c4e693d554caf8e11446521ca3b75656028ab8adc226283eb9de400e044941cf -->
# Common agent policy

Repository-specific instructions override these defaults.

- Follow the user's task scope within higher-priority instructions and execution
  permissions. Complete implementation through affected verification and a result
  report; a plan or investigation ends with its requested deliverable. Continue
  authorized work without repeated approval; identify actual blocking boundaries.
- Inspect the worktree and preserve unrelated changes. Refresh remote information
  when needed; do not merge, rebase, or switch branches merely to inspect it.
- Prefer the default branch when starting work without an established branch.
  Preserve an existing task branch; follow explicit user branch instructions.
  Never create or switch branches solely for a commit, push, release, or PR.
- Change or recommend branch protection only when explicitly asked. Honor explicit
  repository-specific direct-push exceptions; otherwise report a rejected push
  without bypassing protection or inventing a branch or PR.
- Prefer the simplest design that meets established requirements. Avoid
  complexity for speculative needs; extract helpers when they improve clarity
  or enable reuse.
- Unpublished implementation details may be redesigned; preserve existing public
  APIs, file formats, and saved-data compatibility unless a breaking change is
  authorized. Update affected producers, consumers, tests, examples, and docs.
- Validate untrusted input at the responsible boundary; rely on established
  invariants internally. Revalidate when mutation or a new trust boundary
  invalidates those guarantees. Add runtime checks only for an established
  requirement or a concrete failure the normal operation would otherwise miss.
  Use the least costly effective check. Reserve full-file scans, checksums, and
  audit records for cases that require them. Keep one-off audits out of routine runs.
- Fix verified root causes; do not hide failures with fallbacks or weaker checks.
  Document unavoidable workarounds and their removal conditions.
- Read relevant docs and run the repository's check entrypoint for the change and
  phase. Verify affected behavior; report checks run and omitted. Repeat or broaden
  successful checks only for new changes, failures, or unresolved concerns.
- For library metadata, require demonstrated incompatibility for exact pins or
  upper bounds; keep reproducibility locks separate.
- When editing READMEs, keep them concise with useful visuals inline; put extended
  guides in linked documentation.
- For GitHub push/release work, use `prepare-github-push` in `.agents/skills/`.
  Local-only commits need no version bump; GitHub pushes require one.
- Optimize bottlenecks in RAM usage or CPU time whenever found. For software
  performance work, use `benchmark-performance` in `.agents/skills/`.
  Performance claims require comparable measurements and equivalent output.
- For GitHub Actions edits, use `optimize-github-actions` in `.agents/skills/`.
  Preserve required coverage; never run untrusted PR code on self-hosted runners.
<!-- END KF AGENT POLICY -->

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

