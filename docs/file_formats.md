# Input and validation contract

Every CLI file input accepts a case-sensitive `.gz` suffix, including
optional tables, parameter and prior JSON, initial models and saved runs.
Other names select plain input. aioi joins consecutive gzip members before
parsing. Missing or incomplete members, corrupt headers or trailers, CRC
errors and trailing bytes are input errors (exit 2). The 384 MiB saved-run
ceiling applies to the combined decompressed bytes, including the BOM
(exit 5 if exceeded). Above 32 MiB the saved-run reader also limits
the sum of opening arrays, opening objects and separating commas to
16,000,000. It skips quoted text, including escaped quotes and the
commas in each conditional root's Newick. Individual JSON tokens must
still fit the 32 MiB parser limit.

With `--memory-limit`, `infer` and `evaluate` reserve 16 MiB plus the initial
resident memory, then allow one decoded input byte per 24 remaining bytes.
The allowance is shared across the two trees, alignment, mapping and any
quality, metadata, DTL parameter and initial-model files. It includes text
headers, whitespace and each file's BOM. Gzip framing contributes no decoded
bytes. Known plain file sizes can trigger an early refusal. During loading,
aioi counts the bytes actually read or inflated across all members and exits
5 as soon as they exceed the allowance. The later workspace plan and RSS
checks still apply. This is a soft process budget.

Input provenance records the absolute path as supplied, including `.gz`,
and the SHA-256 of the bytes read from disk before decoding or BOM removal.
Restoration reports `saved_run_path` and `saved_run_sha256` the same way.
Recompressing an input can invalidate a legacy run's recorded digest even
when the decoded text is identical. Compression leaves schema versions unchanged.

UTF-8 text, optional UTF-8 BOM, LF or CRLF. Binary/NUL/invalid UTF-8 input is rejected.
Newick requires exactly one semicolon-terminated tree; nested comments and quoted
labels with doubled single quotes are supported. Every leaf has a unique nonempty
ID; duplicate nonempty internal node IDs are rejected as ambiguous. Branch lengths
must be finite and nonnegative, including exact zero. Species trees are rooted and
binary. Gene trees can be rooted binary or an unrooted binary tree represented by
a trifurcating root. An explicit [&U] marker is rejected for species trees and
preserved for gene trees; [&R] must not conflict with a trifurcating gene root.
Other polytomies return 3. The recursive parser has a nesting
limit of 512 (exit 5); deep-tree production-scale parsing remains future work.

FASTA ID is the first whitespace-delimited header token. Sequence whitespace is
removed and ASCII letters uppercased. Sequences must be nonempty, aligned, unique
and exactly match gene-tree and mapping IDs. At least one informative state mask
is required in every sequence. DNA uses A/C/G/T and IUPAC; '-'/'?' are missing.
AA uses ARNDCQEGHILKMFPSTWYV, B=D/N, Z=E/Q, J=I/L, X/'-'/'?'=all; U/O/* are rejected.
Codon nucleotide FASTA must have length divisible by three. Sense states are the
61 standard-code codons in lexical A/C/G/T order. '---' is missing, partial gaps
and stop-only codons are errors. Ambiguity maps to all compatible sense codons.
No terminal-stop deletion or alternative genetic-code option is implemented.

Mapping header is exactly `gene<TAB>species`; each gene appears once and every
species exists in the species tree. TSV trailing blank cells are preserved; column
counts and headers must be consistent. Quality columns follow §5.2. Missing values
are blank or NA. Unknown columns are unsupported. C and S+D agree within .002;
when C/F/M are complete their sum is checked within the same tolerance. Numeric
source values are always validated, even when a higher-priority value is selected.

Detection priority: direct > completeness > C > S+D > explicit default. Fragmented
weight is applied only to a BUSCO-derived value, with no clipping or double-counting.
Without a quality file rho=1 is recorded as an assumption, unless an explicit default
is supplied. Partial quality requires an explicit default. Rho=0 plus observed copies
is impossible. The JSON records the source and all supplied values, and warnings
about strict rho=1, complete assumptions and uncalibrated proxies.

Species lengths default to topology, not time. Time requires --species-units time
and ultrametric lengths, or an explicit node-age table. With explicit ages, every
internal node must be named and assigned an age; omitted extant-tip ages are zero.
Nonzero tip ages are currently unsupported. Explicit ages override Newick lengths.
Parent ages must be at least child ages. Coalescent metadata is validated, but does
not parameterize common-eta X1 or become absolute time. A root Newick branch is
the supplied stem; --stem-length overrides it, otherwise crown height is the recorded
computational default. A zero-height dated tree needs positive stem.

`validate` resolves model syntax rather than evaluating a likelihood. Its syntax
catalogue is broader than the numerical DNA JC/HKY/GTR, AA LG/WAG and codon GY94/MG94 support
in evaluate/infer. See [implemented models](substitution_models.md).
See implementation_status.md for supported analysis models and limits.
All unused/unknown CLI options return 3 rather than being silently ignored.
`validation_json` is a separate report type from schemas/run.schema.json.


## Numerical search controls (partial implementation)

`infer` accepts rooted binary or unrooted binary input. `--root-search all` and
`adaptive` both scan all edges; `fixed` requires an explicitly rooted input.
`--topology-moves nni|spr` defaults to spr (NNI plus rooted SPR);
`--spr-radius` defaults to 4 for sequence-only SPR and 0 for reconciliation
searches. An explicit `--spr-radius 0` scans all distances. SPR preserves the
root node, while NNI can
change its child bipartition; fixed is not a constraint that fixes taxon sides of
the root. Root relocation is explicitly controlled by root-search.
NNI batching is on by default for FreeRate ML inference with SPR and branch
optimization, for both sequence-only and reconciliation searches. Use
`--nni-batching off` to disable it. MAD rooting and local MSC selection disable
batching automatically. Explicit `--nni-batching on` requires an eligible search.

For FreeRate inference with `--parameter-mode fixed` and
`--branch-optimization off`, grouping is **off by default**. Use
`--nni-batching on` with `--topology-moves nni` to
[group fixed NNIs](validation/fixed-nni-batches-20261220.md).
With `--topology-moves spr`, the same option first
[completes the SPR scan](validation/fixed-spr-nni-groups-20261220.md)
and tries a group only when an NNI is the best single proposal.
Both settings require ordinary candidate and root scoring. The `positive-start`
policy and `--nni-prefit on` remain specific to ML. Grouping can
change the search path and the final result.

At the beginning of a round, aioi scores the individual NNIs, orders improving
moves by objective and groups moves with disjoint five-node neighborhoods. It
scores the combined tree on the full objective and accepts it only when it
improves on the best single proposal or root found so far. If necessary it
retries the higher-ranked half of the group. A successful batch starts the next
round after any enabled continuous optimization. When no group is accepted,
an ML SPR search continues with its usual scan. A fixed SPR search
keeps its best single proposal without repeating the scan.
Each accepted group counts as one decision and its `nni-batch`
trace gives the number of NNIs. The run report records the effective setting in
`search.nni_batching_enabled`.

Use `--nni-batching positive-start` with DLX or DTLX and `--x-rate auto`
to reserve NNI groups for the extra search starting at η = 0.2.
The η = 0 boundary, the main search and sequence seeds still try single
NNIs. SPR batching remains a separate choice. For example,
`--spr-staging radius4-adaptive --spr-batching on --nni-batching positive-start`
lets SPR groups compete from the first round of the primary search.
The usual rules decide whether to run the independent start and whether
to keep its result. If it is skipped, no stage batches NNIs. This option
requires an eligible search and a budget of at least 200 evaluations.
`search.nni_batching_policy` records `positive-start` and
`search_budget.stages[].nni_batching_enabled` records the setting for
each stage. The same restriction applies to `--nni-prefit on`.

For DTLX ML inference with automatic η, `--positive-start-tree input` (default)
starts that search from the original gene tree. `--positive-start-tree fitted`
uses the current best tree and its fitted branch lengths. Both choices reuse
the fitted substitution parameters and reset D/T/L to their initial values.
They use the same shared budget, regardless of NNI batching. The option
requires at least 200 available evaluations. It does not force a restart.
If the restart runs, only a better objective replaces the incumbent.
When specified, the choice appears in `dtlx_initialization.positive_start_tree`
alongside the actual restart evaluation count. Keeping an independent
starting tree can help escape local optima.

With DTLX, `--nni-batching positive-start` can end a losing extra start
early. This requires unrestricted adaptive SPR, a positive
`--spr-stop-gain`, at least four requested threads, no CPU or memory
limit and no MAD weighting. Three consecutive improving rounds must
each gain less than the threshold. The last round must scan unrestricted
SPR and the start must still trail the incumbent by more than four
times that threshold. A larger gain resets the count. This heuristic can
miss a later recovery. The extra start records its stop reason in
`dtlx_initialization.positive_start_stop_reason` when this rule is enabled.
An early release reports `uncompetitive-positive-restart` and retains the
incumbent. It does not exhaust the search budget.

`--nni-prefit on` refines the center branch of up to eight top-ranked single
NNI candidates before forming a batch. It also refines the incident branches
when that first fit leaves the candidate within one log unit of the incumbent
or improves it. The batch inherits the refined branch lengths and is scored on
its full objective. This option requires four-category FreeRate ML with NNI
batching enabled. It defaults to `off` and is recorded in
`search.nni_prefit_enabled`.

`--spr-staging on` starts the SPR part of a round at radius 2 for four-category
FreeRate ML inference with branch optimization. If this pass finds no SPR that
beats the best proposal so far, aioi tries radius 4. That pass retains a sample
of directions whose best radius-2 score trails the incumbent by more than two
log units. If it also fails to find a better SPR, aioi scans at the requested
radius with no directional filter. Use radius 0 or at least 4 with staging.
The default is `off`. The run report records `search.spr_staging_enabled`.

With 500–10,000 tips, eligible four-category FreeRate ML scans share sequence
likelihoods for both NNI exchanges at each internal edge. With 500–999 tips
the search also shares likelihoods across SPR grafts at radii 2, 4 and
unrestricted. From 1,000 through 2,000 tips, unrestricted SPR can also
share graft likelihoods for DNA and for proteins with at least as many
distinct site patterns as tips. Bounded neighborhoods at these sizes use
the ordinary scorer. Likelihoods use the current branch lengths and rate model.
The ordinary scorer verifies contenders near the incumbent, and the search
still evaluates the reconciliation for each tested rearrangement. Site-blocked
and explicitly memory-limited analyses retain the streaming scorer.
Below 500 tips, adaptive four-category FreeRate DNA searches with at
least four workers can share sequence partials when at least 2,048
placements and 2,048 evaluations remain. This applies to unfiltered
scans through radius four and unrestricted scans at η = 0, as well as
radius four and unrestricted rescoring at positive η. Proposals with
fitted branches or roots are rescored individually. At positive η,
eligible initial unrestricted DTLX scans can split work between
sequence and reconciliation workers with at least eight threads,
8,192 placements and 8,192 remaining evaluations. The additional
workspaces can increase peak memory. Explicit memory limits retain
the existing streaming behavior for these sizes.

In adaptive batched SPR scans with full-pattern four-category FreeRate
scoring, [zero-length components](validation/zero-length-spr-20261219.md)
can avoid redundant sequence rechecks. The timing counter
`spr_impossible_sequences` counts negative infinite sequence scores
confirmed by incompatible observations across zero edges.
`spr_neutral_sequences` counts moves which preserve the sequence
likelihood within one such component. Reconciliation scores can still
change. Positive lengths, however short, always separate components.
The optional mask table is limited to 64 MiB and disabled under
an explicit memory limit.

For positive η and transfer, eligible unrestricted four-category
FreeRate DTLX scans at 8,192–10,000 tips can share
[reconciliation calculations across a cut](validation/factored-x1-spr-20261219.md).
This requires more than 511 species-tree nodes, at least eight workers,
the default inside cache and no explicit CPU or memory limit.
The optional scorer has a separate workspace ceiling of 4 GiB.
Eligible [radius-four scans with positive η](validation/local-x1-grafts-20261220.md)
can share outside messages above the cut neighborhood at
4,096–10,000 tips and eight scoring workers. This requires a supported
four-category sequence batch, a factored solver for more than 511
species-tree nodes, default cache limits, no MAD or local MSC and
no explicit memory or CPU time limit. Each local cut keeps its own
targets, including the last cuts before an evaluation limit.
With at least 640,000 evaluations left in an eligible scan, the
scorer can [stop evaluating sites](validation/positive-eta-spr-filter-20261219.md)
when the placement cannot affect the result or a refinement list.
The timing counter `spr_dominated_bounds` includes these placements.
The panel and site buffers can increase peak memory.
On eligible Linux ARM builds, placement scores at zero or positive η
can use [residual-checked binary64 solves](validation/arm-graft-solve-20261219.md).
If a trial misses the original tolerance, aioi repeats the solve
in extended precision.

For undated analyses with complete detection and exactly zero transfer
and loss, aioi can identify impossible SPR placements from the mapped
species, including all permitted X1 rotations. This requires at least
511 species-tree nodes, at least 8,191 gene-tree nodes, inside reuse
and no explicit memory budget. The optional timing counters
`dtl_lossless_spr_checks` and `dtl_lossless_spr_zero` report how often
the test ran and how often it proved a zero likelihood. Eligible
unrestricted FreeRate scans can also share sequence partials at
positive η in this case. See the [fixed-model measurements](validation/lossless-x1-spr-20261219.md).
An unrestricted scan that ranks moves for branch refinement also
keeps candidates that are strong under the sequence model alone.
Once all three lists have finite cutoffs, a placement with zero
reconciliation probability can be [eliminated by its sequence
bound](validation/sequence-only-spr-ranks-20261220.md) outside the
exploratory positions. The timing counter `spr_dominated_bounds`
includes these placements.
On supported ARM builds, filters for repeated large panels can
[sum conservative reductions for 16 targets at a time](validation/arm-target-bounds-20261220.md).
Only the bound uses rounded values. Surviving placements keep their
ordinary double-precision scores.
When a pass cannot supply a refinement shortlist, the joint score
alone can eliminate a placement with zero reconciliation likelihood.
The counter `spr_zero_skipped_sequence` counts the sequence evaluations
avoided this way. An unrestricted pass can also
[defer tree construction](validation/sparse-lossless-spr-20261219.md)
until the mapped clades pass a species-ancestor check. At 8,192 tips
or more, [sparse batches](validation/sparse-spr-panels-20261219.md)
can share the sequence setup across up to 128 cuts with surviving
placements. On repeated sparse panels a parallel scan can retain up
to 8 GiB of [site projections](validation/sparse-projections-20261219.md)
when no explicit memory limit is set. When the remaining evaluation
budget admits the full scan, [outside messages for sparse panels](validation/sparse-outside-20261220.md)
can start a cut below the root. The same cache allowance can also
hold protein midpoint projections if all three sets of rows fit.
A scan can
[advance past incompatible placements](validation/sparse-spr-cursor-20261219.md)
in groups of up to 1,024 between time checks. Every placement still
counts toward the evaluation budget.
For these scans with complete detection and zero extinction, each
surviving clade needs [just its species LCA](validation/lossless-single-state-20261219.md)
to evaluate the reconciliation proposal. In a ranked scan the
[finite scores](validation/ranked-lossless-reconciliation-20261220.md)
also inform the joint and reconciliation bounds. The search reuses
these scores when a proposal survives sequence screening.
After a flat parameter update, a [second unrestricted pass](validation/streamed-rescoring-20261220.md)
can use the same screening rules under the updated model. It scores
individually refined trees with their fitted lengths in the original
order. Rescoring uses the evaluation budget without adding new
topology candidates.
The [same calculation for NNI](validation/single-state-nni-20261220.md)
applies to cached scans of at least 4,096 tips with positive fixed η,
at least four scoring workers, standard cache limits, and no MAD,
memory or CPU limit. The selection rules for NNI moves are unchanged.

For eligible FreeRate SPR scans with 4,096–10,000 tips, a fixed
substitution model can use the same sequence batches when
[branch optimization is enabled](validation/fixed-freerate-branches-20261219.md).
Branch fitting takes place outside each scan.

On supported ARM builds, LG+R4 searches with at least 4,096 tips can
use [vectorized radius-four SPR](validation/local-arm-lg-20261219.md).
With eight or more threads and no explicit memory limit, the search
can process 16 patterns at a time and up to 8,192 cuts per batch.
These batches can increase peak memory during a local scan.
With eight workers, compatible Linux ARM builds can also compute
[fixed-width branch profiles](validation/arm-branch-rows-20261220.md)
on large DNA and LG FreeRate trees. This requires at least 4,096
tips, 128 patterns, four rate categories, a shared full-pattern
branch workspace and no explicit memory budget.

With `--threads N`, unrestricted DNA SPR scans on 500–999 tips can score up to
eight cuts concurrently. With requests above eight workers, eligible large
FreeRate searches can divide the NNI score table by site pattern and radius-four
SPR by cut across up to 64 workers. Eligible medium DTLX searches also use
additional workers for positive-eta SPR and root profiles. With at least
four threads and 128 root candidates, eligible automatic-η DTLX searches
can also parallelize root profiles below 253 gene tips. This requires the
default cache settings and no explicit memory or CPU-time limit. Where
the [η bounds](validation/auto-eta-root-envelope-20261211.md) apply,
the search charges nine samples per root and fully profiles competitive
roots. The sampling charge can change evaluation counts and the
result at a fixed cap. Eligible positive-transfer scans on
[31–62 species-tree nodes](validation/small-species-eta-20261215.md)
use up to four workers when screening is possible. If the contraction
bound is at least 0.8, screening is disabled. With at least 512 root
positions, these scans can use [up to eight workers](validation/wide-roots-20261215.md)
to evaluate full profiles in parallel. Root selection still follows
the original candidate order.
Effective widths
depend on the stage, available candidate work, and cache and memory limits.
`runtime.spr_scoring_workers` records the largest candidate scoring width
used. The evaluation budget counts each candidate once across all workers.

With positive η, eligible FreeRate scans on at least 8,192 tips and
more than 511 species-tree nodes can [share NNI reconciliation
scores](validation/parallel-x1-nni-20261219.md) across up to eight
workers. This path requires at least eight threads, the default inside
cache and no explicit memory or CPU-time limit. It affects scoring
even when `--nni-batching off` restricts acceptance to one NNI.
With a wall limit, aioi can use the measured time of a completed table
to skip the next 32-move timing pilot. A fixed single-move NNI scan
can restrict direct rechecks to moves that could still win, including
[near ties](validation/fixed-nni-checks-20261220.md).
An exchange between [matching mapped clades](validation/mapped-x1-exchanges-20261219.md)
preserves the reconciliation likelihood. Corresponding targets in
unchanged sister clades can also share an SPR reconciliation score. Each candidate
retains its own sequence score and position.

For adaptive FreeRate SPR with 500–999 gene tips, up to 32 leaves in the
species tree and at least eight requested threads, aioi can share undated DTL
likelihoods across attachment sites of the same pruned subtree. DNA searches
use this path with either SPR batching setting. Protein searches use it with
`--spr-batching on`. This applies
to full scans and eligible radius-two and radius-four neighborhoods at zero
eta, with standard or larger inside caches. It propagates the outside weights
from the current root and verifies contenders using the ordinary DTL scorer.
The timing profile reports `dtl_graft_scoring`, `dtl_graft_cuts` and
`dtl_graft_scores`.

`--spr-staging radius4-then-full` uses radius 4 with the ordinary branch and
model refinement. Once a round stalls, it tries the unrestricted SPR
neighborhood. An improvement returns the search to radius 4. A completed
unrestricted round can trigger ordinary termination. Search budgets apply
throughout, including when the unrestricted scan has yet to start. This mode
requires radius 0 and the same FreeRate ML constraints as `on`. The run report
records `search.spr_staging_mode`, and the search trace records `spr-broaden`
when expansion is scheduled. Use `--spr-radius 0` explicitly in sequence-only
inference, which defaults to radius 4.

`--spr-staging radius4-adaptive` accepts the same inputs. It makes one
all-branch sweep on each side of the initial sequence-model fit. After an
improving move it makes one sweep and refits active parameters every third
improving round. With active parameters it also tries unrestricted SPR after
two local gains below one log unit, or at the end of round six on trees
with fewer than 4,096 tips. A local
stall triggers expansion as well. At a stall it refits the incumbent, makes up to three branch
sweeps, and tests the union of the best eight joint, three sequence and
three reconciliation candidates before an ordinary unrestricted stop. The
continuous-gain tolerance is 0.03 log units. As in other modes, reaching a
time or evaluation limit returns a partial result with its stop reason.

For constant undated DTLX ML with GTR+R4 or LG+R4, at least 4,096 tips,
at least 32 allowed rounds, zero SPR stop gain and no explicit memory
limit, a stalled topology can trigger extra fitting. If the first refit
and branch sweeps gain more than 0.03 but less than one log unit, aioi
restarts the count of small local gains and tries up to two more cycles
on that tree. If both gain more than 0.03, it tests up to eight extensions
of the last change in branch lengths and substitution parameters. Each
trial consumes an evaluation. The trace records `line-lengths-rates` only
when a finite joint score improves by more than 1e-8. A rejection or
interruption preserves the last accepted state. The next round checks
topology moves again if the budget permits.

This mode groups identical subtree patterns during eligible fixed-branch
model trials. LG+R4 can use these groups from 500 tips. Below 500 tips
GTR+R4 requires at least 64 compressed patterns, shared incremental
pruning and no pattern blocking or explicit memory budget. Branch sweeps
can defer ancestor updates while profiling an edge and retain BEAGLE
verification.
Eligible AVX protein sweeps with a shared native root, at least 4,096 tips
and 192 compressed patterns can reuse projected rows within the existing
12 MiB data limit. Rounding during model fitting can change fitted
parameters and subsequent moves.
The model fit divides four rate categories across up to four requested workers on
supported native builds. With at least 8,192 tips and 128 compressed patterns,
eight requested workers can divide the patterns into two contiguous groups and
process all four rate categories in each group. With 1,000 or more tips, the large-tree workspace
uses this parallel path for at least 64 compressed patterns. Supported arm64
builds also accept 16 compressed patterns at 8,192 or more tips. The run records
actual use in `runtime.model_fit_pattern_classes` and `runtime.model_fit_workers`.

`--spr-batching on` groups improving SPR proposals when the cut-to-graft
paths and their immediate neighborhoods are disjoint. It tries at most eight
moves per group. The combined tree must improve on the best single proposal
under the full objective. If necessary aioi tries the higher-ranked half.
This applies to SPR rounds for four-category FreeRate ML with branch
optimization and an explicit positive radius when the default is zero. The
default setting is `off`. The run report records `search.spr_batching_enabled`.
With `--spr-staging radius4-adaptive`, batching also supports radius zero.
It considers improving cuts in descending joint-score order, skips overlapping
attachment sites, and checks that regrafting is valid on the combined tree.
It tests at most 64 additions and retains at most 16 moves. Each addition
must improve the full objective. A group must also beat the best single
proposal. The report records the policy in `search.spr_batching_policy`.
An accepted `spr-batch` is one search decision and its trace records the
individual move count in `spr_count`.

For 400–999 tips, an unrestricted adaptive FreeRate scan with SPR batching
can stop scoring a placement before the last site block. This needs η = 0,
branch optimization, candidate refinement, a usable DTL graft scorer and
no explicit memory budget. The placement must lose on sequence,
reconciliation and joint rankings and be outside the batch and exploratory
sets. Below 500 tips, the scorer also keeps near ties for the ordinary
shortlist recheck and uses the original exploratory positions. Each
rejected placement still counts as one evaluation. The timing
counter `spr_dominated_bounds` records the number skipped. Site projections
can use up to 1 GiB of additional cache. See the
[bound and validation](validation/spr-bounds-20261216.md).

The larger DTL scorer also uses this bound for unrestricted SPR scans
at η = 0 when at least one million evaluations remain. A pass that
cannot form a shortlist keeps the incumbent's recheck range. A ranked
pass also protects all three lists and the exploratory choices. With
at least 8,192 tips, repeated large panels can reuse up to 8 GiB of
site projections. The optimization requires the full-pattern sequence
workspace and no explicit memory budget. See the
[10,000-tip checks](validation/spr-large-bounds-20261219.md).

With 8,192 or more tips, a parallel unrestricted scan can process
[informative blocks first](validation/ordered-spr-blocks-20261220.md).
Sampled tip frequencies guide block order only. The scorer keeps
the original summation order for surviving edges. This requires at
least four blocks, a finite cutoff, no explicit memory budget and
a dense size estimate of at most 384 MiB for block scores. Only
[active targets](validation/sparse-ranked-sums-20261220.md)
need score columns. Ancestors needed solely to reach those targets
still propagate the outside messages.

During batched DTL scoring of large SPR neighborhoods, two sister tips
mapped to the same species can share reconciliation scores as pruned
subtrees or as targets. At zero η this reuse can extend to
[mapped cuts](validation/zero-eta-mapped-cuts-20261219.md) with matching
removed and residual clades, including child reversals. The optional
timing counter `spr_sister_reuses` counts placements served by this
reuse. Each move keeps its own sequence
score, evaluation charge and rank. An explicit memory budget disables
this extra cache. See the [paired checks](validation/spr-sister-reuse-20261219.md).

The optional `--spr-stop-gain LOG_UNITS` is an absolute threshold on the
native objective for adaptive staging. A positive value allows practical
termination after two fully scanned unrestricted SPR rounds with gains below
the threshold. Any intervening improving round with a gain at or above the
threshold resets the count. A final model refit and up to three whole-tree
branch sweeps must also gain less than the threshold. The run reports
`two-small-unrestricted-spr-rounds` for this stop. Zero (the default)
continues the ordinary adaptive search. An exhausted budget still yields
a partial result.

`--candidate-refinements 8` selects the top eight fully scored joint candidates,
plus up to four each by sequence and reconciliation score and four evenly spaced
exploratory candidates (duplicates removed). Zero disables candidate refinements.
Roots are scanned on these shortlisted candidates when root search is enabled.
`--branch-optimization on|off` controls bounded continuous coordinate sweeps,
with trial lengths [0,10], explicit endpoints and a 1e-8 objective improvement
threshold. Existing input lengths outside trial bounds can be retained. This is
a heuristic local optimizer, not an assurance of a multivariate/global maximum.
Single-edge spectral profiles accelerate branch trials. Any selected branch length
is verified by full CPU BEAGLE before adoption. Near-zero probability cancellation
uses positive transition products. Transition matrices are reused only for an
unchanged substitution model, node index and length; Q/ASRV updates invalidate them.
Every accepted topology/root has an all-site joint score. Reconciliation
is reused during substitution-branch trials because it does not depend on
those lengths. `branch_updates` includes coordinate improvements within candidate
refinements, even for candidates later discarded. Full tree copies replace move
rollback; no incremental reconciliation cache has been introduced.

### Experimental FreeRate scale step

`infer --freerate-scale-step on|off` defaults to `off`. Only `on` enables
the step. It requires constant undated DTLX, ML, DNA GTR+R4 or protein LG+R4
without +I, and branch optimization. It is incompatible with MAD rooting,
local MSC selection, conversion search, `--memory-limit` and
`--max-cpu-seconds`. Only `infer` accepts the option, even with `off`.
Invalid values return exit 2. Unsupported combinations return exit 3.

After a completed joint parameter fit and before branch sweeps, the search
can reduce the fastest class's effective distance and weight together.
Rescaling the branches preserves the other three rate × length products.
All four classes remain in the likelihood. Initial sequence fitting and
topology warm-up are unchanged. Each scored trial uses one evaluation
under the current allowance and wall deadline, up to five per fit.
The first finite objective gain above 1e-8 records `line-lengths-rates`
in the search trace, the same action used for the adaptive SPR extensions.
Rejected or interrupted trials restore the incumbent. Scored runs record
the supplied option in `arguments` even if no step is accepted.
Search work, stopping point and tree accuracy can change. See the
[validation results](validation/freerate-scale-option-20261224.md).

### Inference budgets

An optional `infer --max-wall-seconds 60` sets a monotonic elapsed-time allowance shared by all search stages and threads. It accepts positive fractional seconds and can be combined with `--max-cpu-seconds` and a work ceiling. The first detected limit governs the stop. If both clocks expire at the same poll, the wall limit takes priority. A running scoring operation can finish before the next poll. Final verification and output take additional time. The `wall_budget` record includes the limit, elapsed search time, overshoot, verification time and elapsed time through reporting. A binding elapsed-time allowance records `max-wall-seconds` as the stopping reason, including a `no-scored-state` receipt if it expires before the first score.

An optional `infer --max-cpu-seconds 60` limits the process CPU time used by
initialization and search. Positive fractional seconds are valid. The clock
includes user and system time across process threads and starts at analysis
entry. Branch, root, topology, model, seed and terminal searches share it.
The first binding work or time limit stops the corresponding search. A trial
already in flight can finish, and restoring the committed state can take
additional CPU. On a feasible timed partial, the program returns exit 6 and
`search.stop_reason = "max-cpu-seconds"` and independently verifies the
returned tree with its fitted parameters. A limit reached during setup before
the first score returns exit 6 with `output_contract = "no-scored-state"`,
zero search evaluations, and a run receipt and diagnostics with no tree or
scores. With `--force` a fresh unscored receipt supersedes older fit files.

The optional `cpu_budget` records the allowance, charged search CPU, overshoot,
verification CPU, and CPU through construction of the report in seconds.
Scored fits also report search wall time and post-verification CPU through
report construction. Prefix writes, standard output and shutdown follow that
measurement. Root support, event summaries and parameter diagnostics run
outside the search allowance. An external deadline or scheduler measures the
whole job. In progress JSONL, `snapshot_cpu_seconds` timestamps the captured
state relative to analysis entry. A periodic writer can repeat that snapshot.

Omitting `--max-evaluations` on `infer` selects an automatic evaluation budget.
For a gene tree with *n* leaves, the round allowance starts from
`B = max(10000, 2048*n + U)`, where `U = 4*n*n` for unrestricted SPR and zero
for NNI or radius-limited SPR. The shared hard ceiling is
`B * max(32, 2*n)`, capped at the smaller of 10¹² and one quarter of the
platform's maximum size_t. The same platform cap applies to B. These are
heuristic work allowances. Reconciliation, root scans, branch lengths and
model fitting all draw on the evaluation budget.

In a full search stage the initialization and first round may use that stage's
entire share of the hard ceiling to measure one complete neighborhood. After
each improving round the next allowance is the evaluations already consumed
plus the larger of B and four times the most expensive completed improving
round. The stage ceiling always binds. An unexpected later round that consumes
its entire allowance returns the best available result with exit 6 and stop
reason `automatic-round-allowance`. At the hard limit the reason is
`max-evaluations`. The existing likelihood-based stopping rules apply throughout.

Omitting `--max-rounds` selects `max(100, 2*n)` rounds per full search stage,
up to 100 million. The extra sequence start and its NNI probe keep their
smaller internal caps. Either numeric CLI flag fixes its own limit
independently. For the former CLI limits, supply both
`--max-evaluations 10000` and `--max-rounds 10`. Fixed-tree `evaluate` keeps its existing limits.

The `search_budget` object records the two modes, overall ceiling and per-stage
work. In a stage with `completed_neighborhoods = 0`, the scan of the enabled
root, NNI and SPR candidates never finished. A completed neighborhood may
still be followed by a partial branch or model refinement. `completed_rounds`
counts only fully finished rounds. A cached seed has no additional physical
search stage in this list. The usual `search.evaluations` remains the total
charged to the fit.

### Experimental DTLX boundary handoff

`--dtlx-boundary-wall-fraction F` defaults to `0.975` for DTLX ML `infer`
with an explicit finite `--max-wall-seconds W`, `--x-rate auto` or `auto-copy`,
`--root-eta-profile on`, `--conversion-search off` and at least 200 search
evaluations remaining after guide work. Other runs have no local deadline.
Use `--dtlx-boundary-wall-fraction off` to restore the former schedule.
An explicit numeric F must be finite with `0 < F < 1` (exit 2 for invalid
input). A valid number outside the supported settings exits 3.

The target is F × W on the monotonic clock from analysis entry, including
setup. The η-zero search scores its first tree before polling the local
deadline. The window includes boundary seeds and refits. At a shared poll,
global wall and CPU limits take precedence in that order. Work in flight
can overrun either deadline. The local stop frees the remaining allowance
without resetting clocks or adding evaluations. Time can run out before
a profile or joint fit. Final verification and output take additional time.

In progress JSONL and `search_budget.stages`, look for `dtlx_eta0_boundary`,
optional seed stages, `dtlx_handoff_eta`, optional `dtlx_handoff_rates`
and `dtlx_main` when started. A local stop reports `dtlx-boundary-wall-fraction` with
`budget_exhausted=false` in progress. `search_wall_budget_remaining_seconds`
tracks the global limit. A winning `sequence_seed_eta_probe` takes priority
over a new profile. The trace action for the new profile is `dtlx-handoff-eta`.

Both the default and an explicit fraction produce `dtlx_boundary_wall`,
including on early budget expiry. The `arguments` list, when present,
retains the actual command line. Disabled and ineligible runs omit the object.

| Fields | Interpretation |
| --- | --- |
| `fraction`, `deadline_seconds`, `reached`, `main_started` | Effective share, target from entry, local stop observed and main search entered. Both flags are false on a `no-scored-state` receipt. |
| `elapsed_seconds`, `boundary_evaluations`, `boundary_objective`, `boundary_stop_reason` | Elapsed time at boundary exit, charged work including seeds, η-zero objective and incumbent stop reason. A seed can trigger the deadline after the primary search stops. Use `reached` to detect this. |
| Optional `profile` | `evaluations` counts η trials. `positive_eta_tested`, `complete`, `best_eta`, `best_objective`, `verification_evaluations` and `accepted` distinguish trials from a committed change. |
| Optional `rate_refinement` | `trials` plus `verification_evaluations` gives charged work. `workers` records the worker count. `accepted` reports a verified change. `objective` and `eta` describe the incumbent at stage exit. |
| `main_fits_started`, `main_fits_completed` | Joint optimizer calls within `dtlx_main` only. These counts appear when main starts. Earlier global expiry can leave `dtlx_initialization` null. |

The handoff profiles the committed root at fixed topology, lengths and
D/T/L, retaining penalties, MAD weights and MSC guidance. Its stage charges
trials plus at most one full-tree check, capped at 100 evaluations while
reserving one for main. Only a complete positive η gain above 10⁻⁸ that
passes the check can replace the incumbent. Partial trials can report a
better score without changing the tree or η. The independent final check
is separate. Read `model.eta` and `scores.objective_value` for the return.

With or without a local deadline, `x1_diagnostics.eta_estimated` reflects completed fitting
or profiling. It can be true at zero or false after an interrupted joint
fit that changed η. Check `search.stop_reason` and the exit code. Exit 6
still means a budget stop even if the profile completed. Earlier handoff
can worsen likelihood and topology. At 3,600 s the default targets 3,510 s.
The remaining 90 s are nominal. See the [one-hour comparison](validation/refine-linux-20261225.md)
and the [review and examples](validation/dtlx-boundary-share-adoption-20261225.md).

**Rate refinement** can follow a timed handoff when the complete profile
passes verification and aioi accepts 0 < η < 1 with positive transfer.
At least 30 seconds and 200 evaluations must remain. The run must request
at least eight threads and use eight root η workers. Both default and
explicit fractions qualify. There is no new flag. Runs without a wall
limit are unchanged.

* The run uses constant undated DTLX ML, GTR+R4 or LG+R4 without +I,
  legacy rate optimization, branch optimization, all roots and batched SPR
  with radius zero and `--spr-staging radius4-adaptive`. Sequence seeding,
  MAD rooting, local MSC selection, initial substitution screening, CPU or
  memory limits and explicit root or inside cache options exclude this step.
* The eight-worker plan requires a rooted gene tree with 8,191–32,767 nodes,
  512–2,047 species-tree nodes, default caches, round-to-nearest, tree
  elimination with hidden contraction bound below 0.95, positive recipient
  exceptions, scalar reference solves and no active root reuse.

With the tree, lengths and sequence model fixed, aioi tries T, D, L, η,
T and L in order. It starts up to 18 trials, stopping new trials after
12 seconds or 15% of the wall time left at stage entry, whichever comes
first. One reserved full-tree check can start while at least 80% of that
initial remainder is available. The check uses a fresh scalar backend and
retains any η penalty. A nonfinite check or disagreement above 10⁻⁷ is
a numerical error. Only a verified gain above 10⁻⁸ replaces the incumbent.

Progress can show a stage that exits before its first charge. Charged work
adds a row in `search_budget.stages` with a ceiling of 19, the
`dtlx_boundary_wall.rate_refinement` object and a `dtlx-handoff-rates`
trace entry with the cumulative evaluation count and retained objective.
The stage can stop at `main-reserve` and still accept a checked gain.
Main fit counts exclude this step. Main charges its own initial score.
Read `model.dtl_parameters`, `model.eta` and `scores.objective_value` for
the final state. See the [matched comparisons and limits](validation/verified-handoff-refine-adoption-20261226.md).

### Optional X1 scope profile

`evaluate` and `infer` accept `--x-scope-profile on|nni|off` (default off)
for constant undated DLX and DTLX. Combining it with an explicit
`--memory-limit` is unsupported. The extra fixed-tree evaluations run
after final verification, outside search budgets. They can be expensive.
The primary estimates, history, support calculations and saved state
continue to use one eta.

When enabled, `x1_scope_profile.status` is `infeasible` for an infeasible
primary fit. Otherwise it is `ok`. At the returned root and D/T/L
parameters, the diagnostic reports unpenalized reconciliation log
likelihoods for no X, one re-estimated eta, within-only, mixed-only and
separate eta fits (`log_no_x`, `log_shared`, `log_within_only`,
`log_mixed_only`, `log_split`). In each restricted fit the other eta is
zero. An impossible score and gains relative to it are JSON null.
`gain_over_shared` and `gain_over_within_only` subtract the named score
from `log_split`. `evaluations` counts distinct rate pairs scored.

`eta_shared` belongs to the one-rate profile. `eta_within` and
`eta_mixed` belong to the two-rate profile. An absent or numerically
flat coordinate is null. A zero is an estimated boundary.
The [profile and controls](validation/x1-scope-profile-20261223.md)
describe the optimizer and scope definitions.

The `nni` mode adds `x1_scope_nni`. It compares one complete sweep of the
same rooted nearest-neighbor interchanges at the profiled rates.
Both arms keep the starting tree eligible. Substitution parameters,
branch lengths and D/T/L stay fixed. `shared_point`, `within_point` and
`mixed_point` give the numerical coordinates used to score neighbors.
Flat coordinates retain the profiler's working value. Consult the
corresponding nullable estimates before interpreting these values.
`neighbors` counts proposals, excluding the incumbent. Each arm records
its winning Newick tree, unpenalized scores and joint gain over its
own starting score. The diagnostic leaves the output tree unchanged.

### Conditional DNA conversion

Use `--conversion-profile on` with `evaluate` or `infer` for constant
undated DNA DTLX without an explicit memory limit. It defaults to off.
`--conversion-mean-length` sets the geometric length scale in alignment
columns (default 100, greater than one). `--conversion-distance` sets the
residual substitution distance after copying (default 0.01, positive).
Both options require the profile to be on. The profile uses the primary
tree even when a separate NNI comparison is requested. Its additional
work runs after verification and falls outside the search limits.

`conversion_profile.status` is `infeasible`, `no_same_species_pair` or `ok`.
For a feasible family with eligible pairs, the profile reports the
number of ordered same-species pairs and the fixed settings. The fields
`log_sequence_no_c`, `log_sequence_one_c`, `log_joint_no_c` and
`log_joint_one_c` give natural log likelihoods. The joint scores include
the original summed reconciliation without penalties or root weights.
`log_likelihood_ratio` subtracts the no-copy score from the one-tract
score. `log_whole_over_no_c` uses copying throughout the alignment.
`log_tract_over_whole` compares the tract and full-alignment models after
averaging over ordered pairs.

`candidate` describes the pair with greatest interval-averaged evidence.
It is null if no pair exceeds the no-copy likelihood by 1e-9 log units.
A candidate can appear even when averaging over all pairs favors no C.
`donor` and `recipient` are gene IDs. `species` gives their common mapped
species. `start` and `end` are **one-based inclusive alignment columns**
of the highest-weight interval on that pair. `matches` and `callable_sites`
count identical bases and jointly unambiguous positions in this interval.
Prefixes `left_` and `right_` give the same counts outside the interval
on each side. `log_tract_over_whole_pair` compares the two copy models
for this pair. `pair_weight` and `reverse_pair_weight` condition on
exactly one tract. `interval_weight_given_pair` also conditions on that
direction. None of these weights gives the probability that a conversion
occurred. See the [model and controls](validation/terminal-conversion-20261223.md).

### Model and starting-tree optimization

`--parameter-mode ml` is now the default. Native ML estimates shared dated rates or undated propensities
D/L/T (DL fixes T=0), HKY/GTR frequencies and relative exchangeabilities,
Gamma shape and invariant fraction. For DLX and DTLX, `--x-rate auto`
estimates eta regardless of species count. `--x-rate auto-copy` is a
compatible synonym for ML. Older runs may record `single_species_zero`.
The run's `x1_diagnostics` records the requested setting, effective policy,
species count and boundary flags. See [event outputs](validation/x1-species-20261223.md).
`--x-rate fixed:VALUE`
holds eta fixed even in ML mode. DTL JSON and DNA flags are initial values in ML;
they are preserved in fixed mode. Fixed reconciliation requires DTL JSON and fixed
DTLX requires explicit eta. ML without a DTL file starts at d=.1,l=.2,t=.1 (DL t=0).
`evaluate` ML updates model parameters on the supplied topology/branch lengths;
it does not search roots or optimize branches. `infer` performs a fixed-model
positive-rate warmup of at most five rounds, then alternates tree/branch and
parameter optimization. This prevents tiny warmup improvements from indefinitely
delaying model estimation.

ML inference defaults to `--sequence-seed on`. It preserves the full result from
the input tree and also generates a short sequence-only internal start (up to
three rounds, shortlist four, at most 10000 trials). A distinct unrooted topology
receives a separate full joint/ML search from the original parameter starts.
The returned tree **and its parameter state** are whichever has the higher full
joint likelihood; the input-start incumbent is retained on a tie or a worse
alternate. Both starts and the short sequence search share the evaluation cap.
`--sequence-seed off` disables the extra start. The joint round limit is per start;
reported joint rounds/candidate/move counts include both starts. `seed_diagnostics`
records extra work, topology distinctness and whether the incumbent improved.

`--sequence-seed screened` uses the same sequence-only start. It then tries
up to two root and NNI sweeps at the incumbent model and with fixed branch
lengths. After a complete probe, a start can continue into full joint search
if its gap to the incumbent is at most the larger of one log unit and twice
the improvement during the probe. An interrupted probe cannot reject a start
on its score gap. `seed_diagnostics` records the gap, margin and decision.
The screen is heuristic. A start can improve after branch or model fitting
even when its fixed-model score is low.

Under a wall limit, a completed screened probe can return negative infinity
at the automatic DTLX boundary when transfer and loss are both zero.
For constant undated DTLX with root η profiling and ordinary root scoring,
aioi then checks η on the finite incumbent at fixed rates. This requires
100 spare evaluations beyond the minimum alternate-start allowance.
Only a completed profile with a positive η and a higher objective gives
the main search priority over the boundary alternate. The post-search
sequence seed remains eligible under the shared budget. The boundary
objective still reports η = 0. A profile with no gain leaves the alternate
eligible because refitting rates can make it feasible.

The boundary seed record reports `prioritized_main_search` and
`incumbent_eta_evaluations` when this check runs. The latter is included
in `joint_probe_evaluations` and appears as a separate
`sequence_seed_eta_probe` stage. The search trace records an accepted
profile as `sequence-seed-eta-profile`.

The main trace records input-start progress plus the best final seed result, not
the alternate start's lower intermediate values. Model diagnostics describe the
selected parameter fit; search evaluations include work from both fits.

All optimization is local, without hidden priors: bounded simplex plus coordinate
Brent for correlated DTL rates, projected quasi-Newton and coordinate Brent for
applicable substitution/ASRV parameters, several initial rate vectors and eta
values, and exact zero/one axes. Trial propensities are [0,20]
with the subcritical finite-process condition taking priority. DNA bounds are
frequency logratios to T [-11.5,11.5], five GTR rates relative to fixed GT=1
[1e-4,1e4], HKY kappa [.01,100], Gamma shape [.01,100], +I fraction [0,.99].
Bounds and boundary flags are reported. Starting values outside ML bounds fail
explicitly; fixed values preserve their existing wider valid domain.
The reported DTL/eta conditional slices hold other parameters and the tree fixed;
they are not optimized profile likelihoods or confidence intervals. Search budgets
count parameter and spectral-edge likelihood trials, including infeasible rate
proposals. One final full-score verification and separately counted diagnostic
slice evaluations are outside the search cap. Budget interruption retains a
matching best parameter/tree/score state. AA LG/WAG keep empirical frequencies
and exchangeabilities fixed while fitting applicable Gamma, FreeRate and +I parameters.
Legacy diagnostic names containing `DNA` are retained for compatibility. For
FreeRate, `model.gamma_shape` is null and `model.category_rates` and
`model.category_weights` include the optional invariant component as their first
entry. ML diagnostics add `parameter_diagnostics.free_rate` with bounds and
boundary and identifiability indicators. A FreeRate ML search that stops after
a continuous gain of at most 0.001 nat and a completed candidate check reports
`search.stop_reason` as `free-rate-small-continuous-gain`.
MAP, JTT, AA +F/+FO and resume
explicitly return 3. Undated representative traceback
is opt-in and independently re-scored. Prefix
outputs remain baseline-partial, without a full-contract completed marker.

Dated rates, full validated node ages, original/internal time units, finite stem,
epochs, solver state counts and final half-step difference are recorded in run
JSON. `--dated-max-step` is in internal normalized time. Experimental scaled
undated inference requires `--species-units substitutions` and records normalized
non-root species lengths and root weight1. Details: [model contract](dated_and_exposure_models.md).

### Root-averaged X count

`--x-root-mixture on` adds `x1_root_mixture` in evaluate or infer with
constant undated DLX/DTLX and no memory limit. It conditions on the returned
unrooted topology, mapping and DTL parameters. It sums reconciliation
probabilities over all root edges and weights eta 0 by 0.5 and each of
0.1, 0.2, …, 1 by 0.05. No MAD or directional sequence information enters
this calculation. The primary estimate, event support and saved history
are unchanged, including with an explicitly fixed primary eta.

`eta_weights` follows that grid in ascending order. `mean_eta` and
`mean_X` average over the posterior grid weights. The latter is an expected
count over all roots and histories. It does not locate individual events.
`log_marginal_reconciliation` includes the configured ascertainment
correction. An infeasible mixture reports only its status. See the
[calibration study](validation/root-mixture-20261223.md).

### Family-level X posterior

`--x-posterior PRIOR.json` adds `x1_posterior` under the same conditions
as the root average. It uses all root edges of the final unrooted tree.
This optional report leaves the ordinary search, ML rates, tree,
saved history and event calls intact. It can run with or without
`--x-root-mixture`. No conversion emission, branch length, MAD weighting
or directionality term enters the conditional X calculation.

* A prior has a `background` and a nonempty array of `components`.
  [dtl.json](../examples/x1/dtl.json) uses the fitted DL or DTL
  reconciliation kernel, including ascertainment.
  [beta.json](../examples/x1/beta.json) requires one represented species
  and conditions on the labelled copy count. Each component then also
  requires a `beta` in [−1.95, 3]. Compare evidence only within the same
  background and conditioning. Both examples are illustrative.
* One component applies to the entire family. Its positive `weight`
  contributes to a total of one. At each eligible parent of n tips the
  X probability is given by `logit(eta) = logit(q) + slope * log2(n / 4)`.
  The finite `slope` is shared across clades. The baseline q is `within`
  if all mapped tips of this clade share a species and `mixed` otherwise.
  Both are required in [0,1]. Zero and one remain fixed. This classification
  describes mapped descendants and does not identify a donor or date.
* The report includes component prior weights, posterior weights and
  log evidence. Impossible components report null evidence and zero
  posterior mass. An impossible mixture reports only `status: infeasible`.
  `expected_X` and `probability_any_X` sum over histories exactly.
  Even a positive rate can produce no realized X. `primary_representative_X`
  gives the count from the ordinary Viterbi history, or null without it.
* `--x-draws` accepts 0–65536 (default 256). Zero sets `sample` to null
  and retains both exact summaries. Positive values use `--support-seed`
  (default 0) for a separate sample of components, roots and histories.
  `histogram` stores nonempty count bins and `count_interval_95` gives
  empirical 2.5% and 97.5% quantiles. `supported_X` counts the `calls`
  with at least 35% support. Each reports votes, support and an X feature
  with sorted tip sets for the parent, latent joined pair, observed joined
  pair and observed other child. This threshold has no guaranteed error
  rate. Near it, monitor sampling variability. `--support-draws` controls
  ordinary support separately.

For an empirical prior, run the same example prior with `--x-draws 0`
once per independent training OG. Fit weights on those documents and
supply the resulting file with `--x-posterior` on held-out families.

```sh
python3 benchmarks/generax/x1_fit_prior.py --output trained.json train/*.run.json
```

The development utility uses a Dirichlet prior with parameters
`1 + strength * initial_weight` (default strength 2) and holds the
component grid fixed. Keep related OGs and repeated fits together when
splitting training and validation sets. The report conditions on fitted
weights, the chosen topology and the D/T/L parameters. See the
[power and calibration results](validation/x1-hierarchy-20261223.md).

### Ancestral DNA conversion

`--conversion-profile ancestral` emits `ancestral_conversion_profile`
under the same conditions as terminal conversion. `both` requests both
reports separately. The status is `ok`, `infeasible` or
`no_ancestral_pair`. The latter includes single-species inputs.
By default the model conditions on one tract between disjoint internal gene edges
mapping to the same internal species LCA. All ordered pairs are averaged.
`log_likelihood_ratio` and `log_whole_over_no_c` compare the tract and
whole-copy alternatives to the background. Donor and recipient arrays
identify the gene descendants. The species array identifies all reference
species below the mapped ancestor. Columns are 1-based and inclusive.
A null candidate means no pair improved on the background.
See [model assumptions and validation](validation/ancestral-conversion-20261223.md).

With `--conversion-ancestry expanded`, ancestral, both and recurrent
profiles or searches retain these pairs and add disjoint gene edges
that visit a shared internal species state in one representative
Viterbi history. This includes paths with losses and a single surviving
gene. An edge in the latent history contributes only if its descendants
exactly match a non-root clade on the observed tree. For each direction
the emission uses a midpoint graft once, even for several shared states.
The species annotation retains the original LCA where applicable or
selects the deepest shared state, breaking ties by species postorder.

Successful profiles give `ancestry` (`lca` by default) and `added_pairs`
(the number of new directed pairs). Ancestral donor and recipient lists
can now be singletons. The representative history defines extra
opportunities only. DTLX still sums over histories. This approximation
does not establish temporal overlap or integrate uncertainty in pair
eligibility. See [copy-loss controls](validation/conversion-extensions-20261223.md).

### Recurrent DNA conversion

`--conversion-profile recurrent` allows zero or more nonoverlapping copy
tracts, including switches between terminal and ancestral pairs. It emits
`recurrent_conversion_profile` with status `ok`, `no_eligible_pair`, or
`infeasible`. The ratio includes the no-tract component. The eligible
pair counts are directed. `mean_tracts` and `probability_no_c` summarize
all paths conditional on the fitted tree. `map_tracts` is one maximum
posterior path. Each entry has a scope, donor, recipient and species
clade as lists of descendant labels, plus one-based inclusive alignment
coordinates. Adjacent tracts have at least one background column between
them. See [transitions and controls](validation/recurrent-conversion-20261223.md).

### Conversion-aware rooted NNI

Use `infer --conversion-search both` with constant undated DNA DTLX,
`--parameter-mode fixed --root-search fixed --topology-moves nni
--branch-optimization off`, a rooted gene tree and fixed X and DTL
rates. This mode requires a positive `--candidate-refinements` value
(default 8). It excludes MAD, X penalties, NNI batching and memory caps.
`off` preserves existing inference. `control` uses the matched search
with ordinary joint likelihood. `terminal` and `ancestral` each mix
zero and one tract with equal weights. `both` uses weights 1/2, 1/4,
1/4 for no tract, one terminal tract and one ancestral tract. Unavailable
components emit the background with their original weight.
`recurrent` uses the multi-tract marginal instead. For example, given
the normal fixed DNA DTLX inputs and a rooted gene tree, add these options
to fit lengths and select rooted SPR moves with the recurrent objective.

```sh
--parameter-mode fixed --root-search fixed --conversion-search recurrent \
  --topology-moves spr --spr-radius 4 --branch-optimization on \
  --candidate-refinements 4 --conversion-guide on --conversion-profile recurrent
```

For recurrent selection, optional `--conversion-guide on` retains the
ordinary top K proposals and adds any missing members of a second top K
using the same reconciliation and the sequence likelihood with current
MAP recipient observations masked within the tracts. All descendants
of an ancestral recipient are masked. `guide_trials` counts masked
proposal scores, `guide_extra` counts additional shortlisted moves and
`guide_moves` counts accepted additions. All admissions use full data.

All selection modes also accept `--topology-moves spr` with the specified
radius (0 is unrestricted) and `--branch-optimization on`. With fitting on,
each topology round is followed by a postorder sweep, including when
no move improved the score. Each edge uses bounded scalar optimization
on [0, min(10, 4 × current length + 0.1)] with the incumbent retained.
A sweep with no move and total branch gain at most 1e-5 ends the local
search. The topology screen scores moves with their inherited lengths.
The root has no independent search. DTL and X rates are fixed unless
`--conversion-refit on` is used. Substitution and tract parameters stay
fixed. Large families can be costly because
each edge trial reevaluates the tract model.

The main gene tree and its derived outputs use the selected topology.
`scores` retains the ordinary DTLX score for verification on that tree.
`conversion_search.selection_joint` gives the actual selection score,
the ordinary joint score plus `log_mixture_ratio`. `initial_joint`
uses the same mixture on the input tree. `rescored_neighbors` counts
second-stage trials. One evaluation is charged for initialization, one
per screened move, one per shortlist rescore, one per guide construction
and masked proposal, and one per scalar branch trial (`branch_trials`).
A partial topology scan commits no move. A partial edge optimization
restores that edge while retaining completed updates. The final verification
replays the ordinary score and mixture outside the search budget.
The existing conversion profiles, support and root-average diagnostics
remain optional. Their conditioning stays as documented above.

### Continuous split profile

For one represented species, `--x-root-mixture beta` adds
`x1_beta_profile`. The 56-point surface sums over all roots and
histories on the fixed unrooted topology. Alternating bounded
refinement estimates beta in [−1.95,3] and eta in [0,1]. Flat slices
report null. The no-X score has its own beta fit. The gain is
descriptive. A global optimum is not certified. This count-conditioned
topology likelihood does not replace the DTL likelihood.

### Single-species duplication backgrounds

For a single represented species `--x-root-mixture shape` adds
`x1_copy_background` alongside the usual DTL-based root average.
The three models condition on the observed number of labelled copies.
They average over all possible roots, the same eta grid and all X1
histories. Each gets prior weight 1/3. The output includes the conditional
log probability of the unrooted topology, model weights, mean eta and
mean X. These conditional probabilities cannot be compared directly
with the full DTL likelihood. The primary fit stays unchanged.
[Equations and checks](validation/copy-background-20261223.md)

### Direct NNI scoring near conversion tracts

For recurrent selection, `--conversion-local-nni on` takes the current
MAP donor and recipient clades for every tract. For each endpoint the
incoming internal edge and the edge above its attachment (when present)
supply both rooted NNIs. For a terminal copy only the latter edge is
internal. With SPR, this selects adjacent regrafts within the configured
radius, using the SPR cursor's representative lengths. This supplements
ordinary and optional masked top K without removing any proposal.
Candidates shared across rankings get one full-data score. The report
counts feasible local proposals, additions and accepted additions as
`local_nni_trials`, `local_nni_extra` and `local_nni_moves`. The option
defaults to off. Constructing the shared guide/endpoint profile uses
one evaluation per round even if the MAP path contains no tract.

### Alternating D/T/L and X fitting during conversion selection

Use `--conversion-refit on --parameter-mode ml --x-rate auto` for a
separate conditional ML search with `--root-search fixed` and a conversion
search mode. D/T/L begin at the input rates (or ordinary ML starts).
Eta starts at 0.05. The input substitution and tract parameters remain
fixed throughout. Supply the intended sequence parameters explicitly.
Sequence seed searches, model screening and MSC guidance are unavailable
in this mode. Ordinary conversion search continues to require fixed rates.

Each round selects one improving topology if available and optionally
fits the branches on all columns. The rate step reuses the summed DTLX
optimizer on the current tree. It runs after the first scan, after a
move, or when the previous rate step still gained more than 1e-5.
The usual branch sweep stopping test includes the rate gain. Rate
evaluations count against the shared ceiling. `rate_sweeps` counts
attempted fits and `rate_trials` counts the evaluations charged.
The search reports its `ancestry` setting. In expanded mode a rate
proposal can change which pairs are eligible. The search charges one
more evaluation to check the full mixture after a rate change. When
the gain is at most 1e-8 or no budget remains for this check, the
search restores the preceding rates and score. `rate_rollbacks` counts
these reversions.

## Saved-fit support

`aioi support --run fit.run.json --prefix calls --event-support dtx`
writes `calls.support.json` and the same record to stdout. With `--gzip`
the file ends in `.json.gz`. Its atomic publication is the success marker
for this one-file operation. No `.completed.json` or new inference run is
produced. Resolve [support.schema.json](../schemas/support.schema.json)
with the local [run schema](../schemas/run.schema.json) registered under
`urn:aioi:schema:run:0.1.0`. The existing run schema version stays 0.1.0.

| Field | Meaning |
| --- | --- |
| `source.saved_run_path`, `source.saved_run_sha256` | Absolute path and digest of the physical source, including gzip framing |
| `source.reconciliation_state`, `source.state_sha256` | Fitted ordered S and G, mapping, detection, D/T/L, η, origin, conditioning and reconciliation score, with the native JSON digest |
| `source.status`, `source.exit_code`, `source.stop_reason` | Original fit outcome, retained even if replay succeeds |
| `source.arguments`, `source.inputs`, `source.model`, `source.scores` | Original command and input digests, fitted settings and verified scores |
| `source.fit_checksum_verified` | True if the additional `support_fit_sha256` was verified. Earlier compatible development runs have only the fixed-state checksum |
| `arguments`, `output_path`, `status`, `exit_code` | Replay invocation, destination and replay outcome |
| `root_weight_source` | `fixed`, `saved` or `recomputed`. Recomputed weights use the fitted reconciliation model at each possible root |
| `outputs.observable_event_support`, `outputs.observable_loss_support` | Same objects as ordinary sampling, including thresholded calls, votes and conditioning |

For 0.1.76-dev the fit checksum binds the ordered state digest, model ID,
exit code, stop reason, evaluation count, accepted moves, branch updates,
search stages, terminal NNI outcome, inputs, arguments, model, scores,
substitution matrix and sampling inventory. The complete source file
has a separate SHA-256 digest. Neither digest authenticates an untrusted
producer. Preserve the original run, including numerical representations.

For earlier records without a fit checksum, retain the source search and
support reports, including `parameter_diagnostics` for ML. For a single
start, zero `trials` means the substitution model still has its normalized
starting values. Zero `DTL_backend_builds` means the estimator could not
have installed a different rate vector. A later estimator can inherit a
fit from an earlier stage, so its counters alone cannot establish either
condition for the whole search.

A prior budgeted run with `--event-support off` and
default draws has `observable_event_support.status=disabled` and
`observable_loss_support.status=unavailable` with reason
`sampling_workspace_outside_memory_plan`. Its 0.1.76-dev counterpart
samples losses. Earlier unbudgeted runs could retain an unavailable
projection after a recognized resource error even for an explicit request.
For example, a retained event feature can exceed the 32 MiB JSON limit
when a long label occurs in several clades. A run with this event error
can still supply the fitted state for `support --event-support off`.
Unknown failure reasons are rejected.
Replay checks the source policy before applying overrides.
A `success` label with a global wall or CPU stop in
any search stage is inconsistent, including a final sequence seed or
probe. Local round and evaluation caps on these probes can coexist
with a completed main search. Replay checks stage limits and total
charged evaluations. Both `no-improving-tested-move` and
`free-rate-small-continuous-gain` require a completed final round without
an accepted discrete move. The latter allows a small continuous gain.
The total move count can establish a contradiction only when all moves
belong to rounds of the same stage. The source digest identifies the
supplied file. Earlier
records leave optimizer counters and sample summaries unbound, and
replay cannot independently certify the search path. A completed
terminal NNI pass requires an eligible
tree, a selection, the recorded scans, branch trials and its final charged
rescore. A topology move in the first sweep requires a second sweep.
The original `conditioning` and `root_evidence` must agree with the source
arguments and root diagnostics. Automatic directional diagnostics may
coexist with reconciliation-only event weights. For each diagnostic row,
`gene_tree_newick` identifies the canonical rooted topology of one edge.
Replay re-evaluates reconciliation and directional sequence scores at
the fitted edges before deriving both weights. It uses the original
circulation setting or the selected alternative model, including per-edge
fitted UNREST rates when available. On older directional
runs, a complete verified `event_sampling_weight` column supplies the
distribution in the absence of an allocation table. A profile label alone
is insufficient. Change sampling controls on the replay command line and
leave the source record intact.

For a prefixed ordinary analysis the final `.run.json` is the publication
record. `.interrupted.run.json` is a separate verified partial record
paired with `.interrupted.gene_tree.nwk`. `--gzip` appends `.gz` to both.
`status` is `interrupted` and `exit_code` is 130 or 143. See
[DTLX support](dtlx_support.md) for eligibility and safe retries.

### Sample allocation and denominators

On direct and saved sampling, `outputs.support_sampling` gives `seed`,
`draws_requested`, `histories_drawn`, `roots`, `allocation` and
`root_allocations`. Use `event_denominator` or `loss_denominator` for that
projection only. The two readouts share histories. Do not add the two
denominators. For example, 40 votes in 100 draws gives 0.4, regardless
of the number of roots receiving draws. `event_method` and `loss_method`
distinguish `sampled` from `analytical_empty`. Disabled or unavailable
readouts may have no sampling object. A null probability, disabled report,
missing thresholded call or zero denominator cannot establish sampled zero.

For `systematic_preorder_v1` each row is `[endpoint_a, endpoint_b,
probability, allocated_draws]`. Indices are zero-based preorder in
`reconciliation_state.gene_tree` with the two edges at the root joined.
A singleton uses `[0,0,1,N]`. The zero-weight edges remain present.
`weights_only_preorder_v1` saves a directional profile with zero allocated
draws. This includes analytical projections and unavailable default sampling.
Check both method fields before interpreting zero denominators.
`returned_root` uses the fitted root and an empty edge list.
`none` indicates no sampled histories. These local indices apply only to
the ordered tree with that state digest. Do not join them to a sorted
display tree, the diagnostics array order or another run. Replay checks
edge identities, probabilities and the systematic draw counts generated
by the recorded seed before applying any new root or draw settings.

## Representative branch correspondence

The table is `annotations.branch_correspondence` inside the reconciliation
document. Read `outputs.reconciliation_document` from a traced analysis
or the `.reconciliation.json` produced by `reconcile`. The annotation has
its own [schema](../schemas/branch_correspondence.schema.json) and fits
the existing document contract. `history` is `representative`, `support`
is `not_evaluated` and every `conditional_probability` is null.

- `rows` contains one row per `H_to_S` event including origin, then a row
  for each G-only clade. An H node can repeat over a hidden path and at
  its visible termination. Count unique event IDs within the document.
- `S`, `H` and `G` are node IDs in their respective `trees[].nodes`.
  `*_position` is `root` or `edge`. An edge runs from `*_parent` to the
  named child. A root has no parent. A missing side has null ID and
  position. S root refers to the model's ancestral root state.
- `exact_descendants` requires identical sets of gene tips. The parent
  clades can still differ. `H_only_X1` and `G_only_X1` identify the local
  clades replaced by an X1 rotation. For example, changing `((a,b),c)`
  on H to `((a,c),b)` on G matches the three-tip root and the tips.
  The H pair `{a,b}` and G pair `{a,c}` have separate unmatched rows.
  A G-only row has no event or species assignment.
- Follow `x1_block` to `transformations[id=H_to_G].blocks[].id` for both
  local resolutions and the three boundary pairs. The matched block root
  also references the block. Count each block once. X1 supplies no D, T,
  ILS or loss event.
- Join `event_id` to `reconciliations[id=H_to_S].events[].id` for ordered
  children. `event_type` distinguishes `origin`, `leaf`, `duplication`,
  `speciation`, `speciation_one_observed`, `T1` and `T2`. Both transfer
  subtypes give `donor_S` → `recipient_S`. T2 gives observed `donor_H`
  and `recipient_H` children. T1 continues on `recipient_H` with an
  unobserved donor side, so `donor_H` is null. `empty_S` references an
  integrated side at T1 or a one-observed speciation. Its interpretation
  depends on extinction and detection. `empty_observation_is_loss` is false.
- Scope joins to the source digest and history document. For sample calls,
  compare the full feature, including oriented daughter and species clades
  where applicable. Matching an H clade alone does not establish a sampled
  event or a probability for that representative branch.

## Publication and safe retries

Use a new prefix for each support report. A prefix reserves both plain
and gzip variants. The output writer rejects existing paths, nonregular
files and aliases of inputs. `--force` on ordinary analysis or `reconcile`
allows replacing regular output files within that operation. It cannot
replace an input, bypass a writer lock or replace an interrupted fit
during signal recovery.

For recovery from prefix `p`, inspect
`p.interrupted.completed.json.writer-lock`. The destination is shared
with ordinary writers using `--prefix p.interrupted`. Recovery refuses
other members under that prefix, including opposite compression variants.
The recovery inventory lists the tree first and the partial run last.
Fresh installs use exclusive rename where available. The fallback creates
a hard link without replacing an existing destination. The final successful
rename or link publishes the bundle. Cleanup of staging links and backups
happens afterward. A cleanup error returns exit 5 and leaves the published
generation in place.

Before changing a prefix with `.completed.json.writer-lock`, verify that
the writer is no longer active. Preserve the directory and all current
output files for inspection. A fresh prefix avoids changing that evidence.

1. Files are staged in `files/` under the lock. A failure before publication
   normally removes this scratch space and leaves existing results untouched.
2. `pending.json` lists members in publication order, starting at index
   zero, with `name`, `had_original` and `write`. The writer withdraws
   the old record first. `files/N.old` can hold the only copy of an old
   member. `files/N.new` is a staged member. Never edit one in place.
   It may be a hard link to the published file.
3. The final record is installed last. With a pending receipt, the writer
   may have stopped before or after that install. If the staged marker
   remains, compare its device and inode with the destination. Matching
   identities show that the link succeeded. A different file at the
   destination could belong to another writer. A missing staged marker
   can indicate a completed rename. A `committed.json` receipt means
   the writer reached cleanup. Check the published record, its source
   identity and all required members before removing any lock. For
   history bundles verify physical digests against `.completed.json`.
   Support has one member, `.support.json` or `.support.json.gz`.
4. On rollback failure, keep every backup. For an uncertain generation,
   recover a consistent set in a separate directory or regenerate from a
   verified source using a fresh prefix. Never assume a stale lock alone
   proves success or failure.
