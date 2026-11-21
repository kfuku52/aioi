# Input and validation contract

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

`--parameter-mode ml` is now the default. Native ML estimates shared dated rates or undated propensities
D/L/T (DL fixes T=0), X1 eta with `--x-rate auto`, HKY/GTR frequencies and relative
exchangeabilities, Gamma shape and invariant fraction. `--x-rate fixed:VALUE`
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
