# DTLX support from a fitted tree

Use constant species branch weights and undated DTLX. The alignment can
use a supported site-rate mixture. Inference estimates the fit. Sampling
conditions on that fit and integrates over latent histories. A Viterbi
history gives one independently checked representative.

| Goal | Command or control | Read |
| --- | --- | --- |
| Fit and sample together | `infer` or `evaluate` with `--event-support dtx --memory-limit 2GiB` | `outputs` in the run record |
| Save a fit for later | `--support-draws 0` | `.run.json`, including the ordered fixed state |
| Sample an existing fit | `support --run fit.run.json --prefix calls --event-support dtx` | `calls.support.json` |
| Recover a representative | `reconcile --run fit.run.json --prefix history` | `history.reconciliation.json` and `history.completed.json` |
| Use a verified partial fit | `support --allow-partial` with the saved run and a fresh prefix | `source.status` and `source.exit_code` |

## Sampling conditions

- `dx` calls duplications and X1. `dtx` also calls T2, a transfer with
  observed descendants on both sides. `off` keeps only empty-boundary
  support. In ordinary analysis zero draws disable both reports.
  `support` requires 1–65,536 draws. The seed range is 0–4,294,967,295.
  On models without these reports, `--event-support off` is a valid
  disablement. The seed can also control a separate X posterior.
- The default mixed mode uses weights over feasible root edges of the
  returned unrooted gene tree. The search option `--root-search fixed`
  does not request fixed-root sampling. Use `--support-roots fixed` for
  that. The two sampling modes condition on different quantities.
- Equal or MAD prior weights combine with reconciliation likelihood.
  Automatic sequence profiles can affect root diagnostics while event
  sampling retains the reconciliation weights. Explicit `sequence` uses
  sequence evidence restricted to feasible roots. `joint` uses both.
  Keep the saved event weights separate from diagnostic `weight`.
- Mixed sampling uses one systematic allocation across all roots. The
  allocation generator uses `2026112005 XOR seed`. The history generator
  uses `seed`. Both use `mt19937_64`. Traversal starts from the ordered
  fitted tree. Sorting a display Newick or changing child order can
  change a seeded realization. Compare like builds and numerical settings.
- The call threshold is 0.35. Each visible feature votes at most once per
  history. A loss call for occurrence `j` counts draws containing at least
  `j` empty sides at that boundary. Hidden T1 cycles can repeat. Empty
  observation includes failure to detect extant copies. Sample means are
  based on unthresholded counts. X1 describes a local topology change,
  with no assignment to duplication, transfer or incomplete lineage sorting.

A missing call can have support below threshold. Read the report status
and `support_sampling` before interpreting an empty list. Sampled zero means
zero observations in the stated denominator. `analytical_empty` uses zero
draws for that projection, even when another projection sampled histories.
`disabled` and `unavailable` convey no estimate. A representative event has
no sampling probability in the branch table.
If default event sampling reaches a resource limit, zero loss with complete
detection still gives an analytically empty loss report. In a retained
directional profile this gives `loss_method=analytical_empty`,
`event_method=unavailable` and zero histories. An explicit request to
sample those events fails with exit 5.

## Fit validation and cost

The source must be an aioi schema 0.1.0 scored run, with a feasible verified
state and consistent status. `success` is accepted by default. Explicit
`--allow-partial` also admits a scored `budget_exhausted` or `interrupted`
state. Replay checks the command, stop reason and search budget. In a
multi-stage inference, the main search, later full restarts and terminal
NNI determine completion. Replay reconciles the stages with the evaluation
ledger, including seed reuse, terminal eligibility, scans and the charged
rescore of a selected tree. Successful searches require completed rounds
and neighborhoods. A single fixed-parameter or ML search that accepted
a move in every completed round cannot claim either a final round without
improvement or a FreeRate plateau. A plateau allows a small parameter
gain but no discrete move. This check uses the total move count only when
one stage accounts for it and there are no possible pre-round SPR probes.
Replay checks a lower bound on branch trials from
the returned internal lengths. A first-sweep topology improvement requires
a rescan and a second sweep. An exhausted terminal pass can stop after
a neighbor's reconciliation scan and before its sequence score. A local limit
on a seed probe or the initial η = 0 search can coexist with a completed
fit. Global CPU and wall stops
persist across every stage, including the final sequence seed and probe.
Failed, unscored or contradictory records are refused even with
`--allow-partial`. A successful replay leaves the source status unchanged.

The reader reparses the original arguments without executing them.
It reads the recorded absolute input paths, including optional model,
rate, quality, metadata and prior files, and compares physical SHA-256
digests before parsing the verified buffers. Recompressing a file can
change that digest. Use trusted source records. The digests detect
accidental changes. They cannot authenticate the producer or exclude
coordinated changes to a record and its evidence. The reader
reconstructs detection and mapping, checks the ordered tree against the
returned topology and lengths, checks the fitted model and re-evaluates
both likelihoods. For `evaluate`, the original rooted tree must reproduce
the ordered fitted state with explicit lengths. For a single inference
stage with no accepted move or terminal selection, replay
uses the same missing-length initialization, zero-edge repair and first
rooting as the search. A branch update can change edge lengths while
preserving the ordered rooted topology. Without a recorded update the
initialized lengths must also match. Disabling branch optimization
precludes branch updates.
Both paths check the original model options even if
an incompatible parameter would leave the rate matrix unchanged. The
recorded event-inference and search controls must pass the producer's
compatibility checks. Replay keeps the requested `auto-copy` spelling
while applying the effective automatic rate policy. An ML
starting rate can differ from the fitted value. Replay checks the optimizer's
start bounds only for ML. A fixed rate must match the supplied rate file.
For ML evaluation and single-stage searches, replay uses the retained
estimator's trial and backend build counts. A branch derivative costs an
evaluation but cannot change HKY κ or the DTL rates. If the estimator
made no parameter trials, its normalized starting model must match.
If it built no alternative DTL backend, its starting rates must match.
These checks do not infer the original start from a replacement estimator
in a multi-stage search. Interrupted records omit optional diagnostics
and carry the fit checksum.
The absolute score tolerance is
1e-8 for reconciliation and 1e-7 for sequence and objective.

Compatible earlier 0.1.x development runs through 0.1.75 need the ordered
fixed state and its checksum, original inputs, configuration and fitted
model fields. Inference also needs the search stages and terminal status.
Earlier records lack a checksum tying these fields to the fit. Replay
checks their consistency with the saved outcome and fitted state. It
cannot independently certify an optimizer trajectory, every diagnostic
counter or the original sample means. It draws fresh histories.
Before applying replay overrides, the reader checks the original root
diagnostics and the expected status of each report, including disabled
and unavailable reports. Through 0.1.75-dev, a budgeted run with
`--event-support off` and default draws omitted loss sampling. The
reader accepts its disabled event and unavailable loss reports. The earlier
producer could also retain an unbudgeted fit after a recognized sampling
resource error, even for explicit event requests. For example, a retained
X1 feature can repeat a long label in several clades and exceed the 32 MiB
JSON parser limit. Use `--event-support off` to request just the loss
projection from such a fit. The event estimate remains unavailable in the
source. Replay rejects unknown failure reasons.

Both 0.1.76-dev and 0.1.77-dev require the same fit checksum. The
0.1.77-dev reader verifies it for either producer, including partial
fits, and preserves the producer version in `source.software_version`.
A missing or damaged checksum is an input error (exit 2). A newer
producer version is unsupported (exit 3). In both versions explicit
sampling fails on resource exhaustion. Active reports must agree with the recorded
conditioning, directional evidence, event set, seed and draw counts.
The reader derives the expected profile from the original datatype,
site model, memory mode and root controls. It matches diagnostic rows
to the fitted edges by rooted topology and recomputes the reconciliation
and directional sequence evidence from the fitted tree and original data.
Circulation uses the recorded cycle count. UNREST uses the fitted rates
for each edge. Both diagnostic and sampling weights are checked against
these scores. A sorted output tree alone
cannot recover the saved ordering.
The fit checksum binds those conditions, the sampling
inventory, search stages, accepted moves, branch updates and terminal
NNI outcome. Replay checks the ordered edges and regenerates systematic
allocations with the original seed. Mixed replay reuses verified sampling
weights when present. Without them, the reconciliation root scan can be
repeated at the fixed parameters. Explicit directional profiles need a
bound weight inventory or complete diagnostics with per-edge
`event_sampling_weight`, even if the original request used zero draws.
With diagnostics off, only the bound inventory records that distribution.
In particular, without per-edge UNREST rates, verification of that profile
relies on the fit checksum and the recorded allocation.
Replay never fits directional parameters. MSC-guided eta and
conversion-selected fits are unsupported. MAD requires an unbudgeted run.

Replay still reads and verifies the alignment, checks the root scan when
needed, builds the sampler for each selected root and aggregates votes
across roots. It avoids topology moves, sequence seeds and parameter
optimization.
On long runs use `--progress-log` and reserve time outside the search
limit for verification. The [memory policy](memory_budget.md) applies
separately to each process.

## Interruption and retries

The CLI monitors SIGINT and SIGTERM during prefixed constant undated
DTLX inference from search preparation through final verification, excluding
MSC guidance, local MSC and conversion search. A handler records the first
signal. Existing deadline checks stop work at a safe point. This can take
time during long numerical kernels or worker passes. After verification
the interrupted tree is staged first and the interrupted run record last.
Post-search diagnostics and event sampling are omitted. The normal bundle
and previous interrupted files are preserved even with `--force`. A
collision or failed save returns an error. Without a scored feasible
incumbent there is no recoverable fit. If the initial fixed-zero stage
alone completed, the recovered record reports `eta_estimated=false`.

During reporting, a pending signal discards optional reports at the next
safe check, including the last check before replacing ordinary files.
The handler stays active while the recovery writer publishes and cleans
up. A second signal leaves the first status intact. Once ordinary commit
begins, the writer finishes the transaction. A signal then can leave a
complete ordinary record and a signal exit code. Inspect the files and
diagnostic before retrying. There is no guarantee of a partial fit before
monitoring begins, on SIGKILL, or on a process or machine crash. Interrupted
directional fits lack the final weights needed for directional support.
`reconcile` retains its original success or scored budget-stop contract.
Use the saved tree for a new search. The FreeRate restart option is a
within-search proposal. Exact resume would require validated search queues,
stage state, counters, RNG state and dependency versions.

A support replay stages one file and installs it exclusively. No overwrite
option is accepted. If interrupted, prefer another fresh prefix. Keep
any existing writer lock and backups until the writer has stopped and
the [publication inventory](file_formats.md#publication-and-safe-retries) has been inspected.
After a cleanup error check the published file and its source digest
before retrying.

## Local verification for 0.1.76-dev

This work covers parts of M4 and M6, RQ-05–07, RQ-10–12, RQ-14, RQ-17
and RQ-20–21 in specification v0.3.0. It leaves exact resume and the
large-scale performance targets open.

On 30 December 2026 JST a fresh Darwin arm64 Release build used Ninja,
the supplied local BEAGLE source, six build jobs, `BUILD_TESTING=ON`
and `AIOI_ENABLE_REFERENCE_TESTS=OFF`. All 96 native tests passed in
208.30 s with four CTest workers and no skips. The 93 compiler warnings
matched the initial build after normalizing line numbers.

- A paused recovery competed with ordinary writers at the same destination
  with and without `--force`, in plain and gzip modes. Tests also covered
  an install collision, retry, a signal after staging and a second signal
  during recovery. SIGTERM during the scored automatic η boundary saved
  η = 0 with `eta_estimated=false` and allowed explicit partial replay.
- Fault injection forced the hard-link fallback on Darwin for 48 combinations
  of writer, compression and failure. Install errors and collisions rolled
  back. A kill after the final link left a pending receipt and complete
  generation. Failure to unlink the staged marker left a committed receipt
  and complete generation. The Linux-specific rename path was not run.
- Real seed and probe searches stopped on an injected process CPU deadline.
  A delayed probe reached a wall deadline. Promoting those outcomes to
  success failed validation. Compatibility tests projected the earlier
  0.1.75-dev layout from native runs. No archived earlier executable or
  historical run was available in this copy.
- The history suite exercised 16,176 derivations and 300 additional
  boundary cases. Direct serializer tests covered invalid tree references
  and both in-range and out-of-range empty-side IDs on visible leaves.
- A saved `JC` argument with 2.8 million plus signs was rejected before
  token expansion or publication. At a 96 MiB budget the process peaked
  at 21.77 MiB. A 61-state, 96-category fit failed admission at 96 MiB
  and replayed at 512 MiB with identical support.
- A 157-tip time tree repeated a 220,000-byte label in its ancestor IDs.
  At 96 MiB preflight rejected the job at an 8.56 MiB peak and left
  the prefix free. Retrying at 512 MiB succeeded at 152.80 MiB.
- A synthetic 3,000-tip evaluation produced 5,997 conditional roots with
  17,985,003 commas inside Newick strings. The 174,297,846-byte record
  replayed from plain and gzip files. The gzip input failed admission at
  96 MiB and replayed without a budget at the same fresh prefix.
- Both fixed and ML searches stopped at the first branch derivative
  with two charged evaluations. Replay rejected a changed input length
  even after its input digest was updated. The next larger fixed budget
  permitted a verified branch update. Replay still rejected exchanging
  two tips between clades or disabling branch optimization in that record.
- A three-evaluation HKY run retained κ = 3 with zero parameter trials.
  The earlier-layout replay rejected changing the argument to 4 or
  substituting a different starting rate vector. An actual κ = 4 fit
  replayed successfully. With branch optimization off, the same budget
  permitted a sequence update. A sweep of 238 HKY fits preserved the
  model, scores, ordered state digest, search summary and sampling outputs
  across the reader correction.
- One-round improving NNI searches with fixed parameters and ML each
  required partial consent. The JC+R1 fit accepted one move in seven
  evaluations. Changing both stop reasons and the overall result to
  claim either convergence or a FreeRate plateau failed, even with
  partial consent. A genuine GTR+R4 plateau replayed in both layouts.
  The producer and replay reader also rejected unknown
  topology moves and conversion refitting without conversion search.
- The native contract rejected a one-score search promoted to success,
  a changed input length with a revised input digest and two premature
  terminal completions. The five-tip cases stopped after 51 of 52
  evaluations and after an improving first sweep without a rescan.
  Genuine partial fits replayed with explicit consent.
- Exchanging two nonreturned edges' sequence scores and both probabilities
  together preserved totals and entropy. Fixed-edge rescoring rejected
  that record and another with a changed cycle count and matching label.
  Tests covered UNREST, NQ.pfam, synonymous-cycle, one and three circulation
  cycles, and directional weights with zero sampled histories.
- The 2,049-species-node fixture retained analytical empty loss support
  when default event sampling was unavailable. An explicit sampling
  request failed and left the same prefix available for a loss-only retry.
  The earlier layout with explicit `dx` and an unavailable event report
  allowed loss-only replay. The earlier budgeted loss omission also replayed.
- A three-tip X1 case with a 12 MiB outer sister label exceeded the
  feature parser limit. The earlier fixed-root layout and a native mixed
  run both replayed with events off, preserving their respective analytical
  loss reports and zero histories. Unknown reasons failed validation.
- A repeat comparison of 240 synthetic fits against the preceding build
  covered fixed and free roots, seed probes, alternate starts and local
  stops. Models, scores, ordered state digests, search results, root evidence
  and sampling outputs matched. Of 74 completed fits, 18 reached a FreeRate
  plateau. All 240 current records and 240 projected earlier records
  replayed with identical support. The 166 budget stops required consent
  in both layouts, with 332 successful retries at the same prefixes.
- The bundled DNA, protein and codon examples matched across ordinary,
  budgeted and replayed sampling at 80 draws each. Their representative
  branch tables matched after history restoration. Offline validation
  passed for 726 run records, 483 support reports, six reconciliation
  documents and six branch tables. All eight schemas passed schema checks.
  All three shared digests matched the manifest.
