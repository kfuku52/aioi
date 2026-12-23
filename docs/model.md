# Scientific contract

The file-only visualization scope and the A0 representative derivation
measurement/proof are recorded in [representative derivations](representative_derivation.md).
A0 did not implement native traceback. [A1](dl_representative_derivation.md) now provides
opt-in undated DL representative derivations, independently re-scored; summed
inference is unchanged. Constant-undated DLX, DTL and DTLX now support
representative traceback and saved-state restoration as well.

The canonical definition is AIOI_SPEC.md §§3–7 and Appendix A. The native
CLI computes DNA sequence and dated/undated DL/DTL/DTLX likelihoods.
Ordinary constant-undated remains the default and comparison baseline. Dated
inference and scaled species exposure are retained experimental features;
their investigation is closed at the2026-10-14 checkpoint under the
[recorded conclusion and restart conditions](dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14).
Other sequence state spaces remain pending; syntax validation is broader.
The [dated and experimental exposure contract](dated_and_exposure_models.md)
defines time normalization, ODE functions, stem/origin and numerical evidence.

The objective is log_sequence + log_summed_reconciliation. DTL histories R and
observed latent copy trees H are summed; a maximum derivation is not the marginal
likelihood. X1 maps the detected, suppressed copy tree H to G by the normalized
nonoverlapping NNI channel. X1 is cause-unspecified discordance, not proof of ILS.
Raw bilinear DTL join B and channel-applied inside F must remain separate.
Inverse coefficients use latent eligible internal-child counts. A consumed block
must not receive X again at its inner B.

The X1 kernel works on copy labels. Even if every copy maps to one
species, rotations can change the probability of a labelled gene tree.
DLX and DTLX ML fit eta for any family with `--x-rate auto` or its
`auto-copy` alias. Fixed-eta evaluation and saved-run restoration preserve
the supplied model. A positive fit can arise from the balance of the tree
even under a pure duplication process.

An optional [conditional X1 profile](validation/x1-scope-profile-20261223.md)
chooses the rate by the union of mapped species at the rotating parent.
One species uses the within rate. Two or more use the mixed rate, including
overlapping sets of species. This union is invariant to the local rotation,
so the no-rotation and rotation terms use the same rate and their forward
probabilities still sum to one. The more detailed
[event counts](validation/x1-species-20261223.md#counting) describe the
reported blocks.

T adds a lineage on another species branch while retaining the donor.
[Conversion between paralogs](https://pmc.ncbi.nlm.nih.gov/articles/PMC2828729/)
can homogenize part of an existing sequence and change the inferred
genealogy without creating a copy. X1 can accommodate some resulting
topology changes. It has no donor, recipient or tract coordinates and
cannot identify conversions or estimate their frequency.

The optional [terminal conversion experiment](validation/terminal-conversion-20261223.md)
adds a separate DNA emission model to the summed DTLX reconciliation.
It compares zero or one recent copy tract conditional on the fitted
gene tree. This keeps the original X1 process cause-unspecified.
It neither converts existing X blocks into C calls nor refits T.

The optional local-MSC guide is separate from that likelihood. It marginalizes
an explicit exponential prior on effective quartet coalescent length, then
normalizes the product with locally profiled JC sequence likelihoods across
three quartet topologies. These are diagnostic/search weights, with correlated
windows and one representative gene per species, not integrated topology or
ILS/T/X event posteriors. Candidate acceptance always uses the original DTLX
objective. See [local diagnostic and candidate selection](local_msc_guidance.md)
for the initial negative comparison and scope.

Local MSC may also supply an eta proposal from excess sequence-profile quartet
discordance over an unknown-edge MSC prior. A single-edge symmetric NNI
approximation supplies the anchor; it is not sampling-consistent with family
rooted X1. Proposal mode preserves ML. Explicit regularized mode adds a fixed,
data-dependent quadratic eta penalty, with precision scaled by mean sequence
information and the surrogate slope squared. Correlated window count does not
multiply precision. All score/fit/root/branch/verification paths use the same
criterion. This is an empirical penalized estimator, not a Bayesian posterior,
MSC likelihood addition, or event classifier. See [eta assistance](msc_eta_assistance.md).

Sampling rho is the probability that an extant copy is included. BUSCO C=S+D is
an uncalibrated detection proxy, not a loss penalty. Direct detection probability
has priority; all values stay in [0,1], including exact zero and one. Species
without sequences remain in the species tree.

The default ascertainment condition is at least one detected copy. Its correction
Z_C averages 1-E over the same origin distribution used by the numerator, and is
independent of eta. Ordered offspring label assignments require the specification's
copy factorial conversion, preferably at each raw join; never apply it twice.

Undated D/T/L are event propensities, not rates per time. The finite-process region
requires spectral radius of the mean progeny matrix below one. Empty observations
and inside equations must use minimal nonnegative/residual-checked solutions.
Dated rates use the declared time scale and finite stem; contemporaneous recipient
constraints and integration convergence require separate verification in M5.

The input grammar recognizes DNA JC/HKY/GTR, AA LG/WAG/JTT with +F/+FO,
and CODON GY94/MG94 with specified codon-frequency combinations. Numerical
likelihoods implement DNA JC/HKY/GTR, AA LG/WAG and codon GY94/MG94, with conditional-mean Gamma,
FreeRate and an optional invariant component. All retain overall weighted rate one.
LG/WAG empirical frequencies and exchangeabilities stay fixed during ML fitting.
JTT and AA +F/+FO reject explicitly with exit 3. Codon compositions, κ and ω
follow the [codon model definitions](substitution_models.md#codon-likelihood).
Sequence branches have expected-substitution units, separate from species time.

`--model 'GTR+R4'` fits four FreeRate categories; `+R` is shorthand for `+R4`.
`+R4+I` adds a separate zero-rate invariant component. `+R` and `+G` are mutually
exclusive. In fixed mode, give one rate and weight per FreeRate category:

```text
--model 'GTR+R4+I' --parameter-mode fixed \
  --free-rate-rates 0.2,0.8,1.3,2 --free-rate-weights 0.2,0.3,0.4,0.1 \
  --invariant-fraction 0.15
```

Rates may be zero; at least one must be positive, and all weights must be positive.
The lists can be given on any common scale. The variable mixture is normalized
before applying `+I`. In ML mode, the lists are optional starting values; the
default start uses equal weights and conditional means from a shape-1 Gamma.
ML optimizes rate ratios in `[0,10000]` and log weight ratios in `[-16,16]`, relative
to one category. The fit uses the existing budget and is a local optimum.
`model.category_rates` and `model.category_weights` report the effective mixture
in rate order; with `+I`, omit the first entry of each list when replaying a fit in
fixed mode and pass the recorded invariant fraction separately. A variable
category at zero is indistinguishable from the invariant component, and near ties
can make individual category estimates unstable. ML reports these cases in
`parameter_diagnostics.free_rate`. The model is opt-in.

References: Morel et al. (2020), DOI 10.1093/molbev/msaa141;
BEAGLE official repository https://github.com/beagle-dev/beagle-lib;
BUSCO user guide https://busco.ezlab.org/busco_userguide.html.
X1 is the proposal in this specification, not an algorithm attributed to those
sources. The bundled Fraction oracle verifies abstract channel algebra only.
Native tests additionally compare real undated DTLX inside scores against all
latent labelled trees for 1–6 leaves, with paralogs and species sampling.


Undated implementation: minimal E by monotone iteration from zero, residual-checked
pivoted LU for (I-A_E), and a positive weighted-norm certificate for spectral
radius(M)<1. With exact zero transfer, species postorder makes M triangular.
The diagonal determines its spectral radius. A shifted postorder system supplies
the positive weighted-norm witness, whose bound is checked with outward rounding.
The independent final likelihood still uses dense LU. With positive transfer,
dense LU can propose a finite positive h, then outward-rounded
products, sums and division certify M*h < (1-1e-12)*h, including uncertainty in
the stored I-M diagonal. This certificate does not require an absolute residual
against the auxiliary unit RHS; ordinary likelihood scalar/batched LU residual
checks remain unchanged. The certificate is an upper bound, not an eigenvalue estimate. Every
raw join applies the inverse copy-count binomial factor, including virtual X1
clades. Vectors carry log scales. Production does not enumerate latent trees or
truncate hidden histories. Dense species matrices and explicit recipient lists
remain an independent reference; the exact accelerations below provide the current
search path.

## Exact numerical accelerations (2026-10-11)

The probability model is unchanged. At zero transfer, the hidden linear system
is triangular in species postorder: each value is its source plus the two child
contributions, divided by its positive diagonal. The mean-progeny certificate
is obtained by the same postorder recurrence. The uncached dense LU path remains
available to native tests and to the fresh final command verification.

At exactly zero transfer, internal normalized joins also omit the recipient
means multiplied by the zero transfer probability. The transfer derivative
uses the full recipient operator, including at zero. When every species tip has
detection probability exactly one, observed and biological extinction have the
same terminal values and recurrence. The optimized solver copies the converged
observed solution to the biological one. The dense verification solves both.

For nonzero transfer, recipient means are the total species-node mass minus the
inclusive descendant-subtree mass and the exclusive ancestor mass, divided by
the eligible-recipient count. If subtraction would leave less than 1e-10 of the
total, an explicit positive recipient sum avoids cancellation. Recipient rules,
probability normalization and the subcritical parameter domain are unchanged.

For at least 31 species nodes, the hidden system `(I-H)x=b` may use positive
Neumann iteration. The positive mean-progeny certificate h also bounds H:
`c=max_i (Hh)_i/h_i`. Iteration is used only with `c<0.95`. If delta is the last
update in the h-weighted infinity norm, the remaining tail is bounded by
`c*delta/(1-c)`. Each component must satisfy relative tolerance 1e-12, and the
returned residual must be at most 1e-12 times the source infinity norm. Failure
to meet these checks within 128 iterations invokes pivoted dense LU for the
same matrix and the same probability model. Final verification always uses
uncached dense LU. This is a numerical-solver fallback, not a model fallback.

Sequence partial dependencies contain labels, topology and the exact bits of
child substitution lengths. Q/ASRV updates invalidate all model-dependent data.
BEAGLE buffers have stable node assignments; a changed assignment invalidates the
entire partial cache. Per-node logarithmic scalers are accumulated explicitly on
every root calculation, including reused partials. Native edge partials use the
same dependency keys. Analytic first/second edge derivatives are checked by
finite differences. Safeguarded Newton checks exact branch endpoints and uses
Brent when it fails to converge; neither solver certifies a global mixture peak.

Reconciliation cache entries are X-applied F values keyed by mapped-species
subtree topology and the exact eta bits, owned by a single fixed DTL/rho/origin
model instance. Equal-species gene permutations have identical inside values,
including copy-label factors. Substitution lengths do not enter these keys.
Virtual joins always use raw B and never apply X again. The table is cleared at
the next evaluation after it exceeds 4096 entries; it is not a byte-level memory
limit or an on-disk checkpoint. Parameter-model replacement discards the table.

DNA frequencies, exchangeabilities, Gamma shape and invariant fraction are fitted
jointly with projected inverse BFGS and central finite differences, followed by a
Brent coordinate pass. An initial DNA fit precedes fixed-DTL topology warmup.
Broader candidate refinement follows convergence on the current tree. A short
fixed-parameter NNI probe tests the extra sequence start; if it returns to the
primary unrooted topology, a duplicate full ML start is skipped. This is a
heuristic allocation rule, not a certification that every parameter basin was
explored. Every evaluated improving incumbent is retained; trial caps are shared.


Single-edge profiles precompute left/right eigen bases and the category scaling
center/factors for each compressed pattern. Most branch trials therefore need
one logarithm per pattern rather than a category log-sum-exp. If the scaled
mixture is at most 1e-200, evaluation uses the full category log-sum-exp; the
analytic derivative path explicitly requests derivative-free Brent. This retains
finite probabilities when a zero-probability invariant category has a much
larger scale than the variable categories. Full BEAGLE and unprepared edge
profiles remain independent checks.

Before launching an optional full joint start, its remaining shared trial
budget is compared with min(10,000, the measured primary trial count).
If it is below this minimum pilot and the fixed-parameter probe found no gain,
the optional start is skipped and reported as
`optional_joint_start_skipped_for_budget_estimate`. Primary convergence and
all actual started full-search exhaustion keep their original success/partial
semantics. This is a heuristic budget estimate: skipping a start cannot certify
that its parameter basin contains no better solution.

DTLX ML now fits D/T/L/eta in one bounded simplex, encoding rates as log1p
and eta linearly on the same numerical interval. The first fit uses the current
eta plus .2/.5 starts; subsequent Brent passes test exact eta=0/1 boundaries.
Consecutive eta-only trials reuse a DTL backend because extinction, hidden
propagation, origin and ascertainment are independent of eta. The backend's
X-applied subtree keys still contain exact eta bits. Parameter diagnostics report
actual backend construction/reuse counts; no extinction system or raw B is
silently substituted with an X-applied value.

Auto-DTLX inference first optimizes its eta=0 boundary (all D/T/L free), including
the internal sequence start, using at most 3/4 of the total trial cap. Unused
budget passes to coupled DTLX from that state. The arbitrary 100,000 ceiling
has been removed.
When sufficient shared budget remains, a separate eta=.2 search starts from the
supplied tree and original D/T/L starts, retaining the best actual joint
objective and matching parameter state. That optional start is skipped when the
remaining cap is smaller than the completed boundary+X work, or a positive eta
basin has already been found. Boundary, positive
and existing sequence-start work are all charged to one evaluation cap. The
boundary incumbent is a feasible DTLX state, not an implicit model fallback;
returned model identifiers remain DTLX when eta=0. This guarantees retention of
the achieved boundary objective, not RF/root accuracy, a completed full-budget
standalone DTL search, or global optimality. Incomplete boundary work is recorded;
any started positive/X full search that exhausts its cap remains partial.

For auto-eta DTLX with constant-rate JC, the boundary and final stages can
request the same sequence-only search from the supplied tree. When their
sequence-search budgets match, the final stage reuses the fitted tree and
charges the same logical evaluations to its budget. The seed diagnostic
`sequence_seed_physical_evaluations` counts evaluations actually performed in
that stage. An explicit memory limit or progress log requires a fresh search.

For auto-DTLX inference, `--root-eta-profile on` (default) evaluates current-tree
root candidates with fixed D/T/L and locally profiles eta. Exact eta=0/1 and
.2/.5 grid points precede Brent refinement. The best candidate carries its eta
alongside its tree and score, including on budget interruption; every actual
trial counts against the shared cap. Branch-shortlisted topology candidates
still use fixed-eta root scans. Thus all edges are considered, but continuous
eta/global tree optimality is not certified. `--root-eta-profile off` provides
an explicit search ablation; fixed eta is never silently changed.

`--x-penalty LAMBDA` explicitly adds `-LAMBDA*eta` to the summed log likelihood.
Default lambda=0 preserves the ML criterion. Positive lambda is a labelled
penalized criterion (`penalized_joint_tree`), with the contribution exposed as
`scores.log_parameter_prior`; its prior normalization constant is omitted.
This is not a complete MAP interface or an implicit switch to DTL. It is applied
consistently to rate/eta, root, branch and DNA trials and fresh final verification.
Experimental calibration on conditional eta-zero sequence draws is separate
from production fitting and is not a universal false-positive guarantee.

`--root-support conditional` (default when reconciliation is available) reports
all root positions on the returned unrooted topology at fixed fitted D/T/L/eta.
By default it normalizes reconciliation likelihoods with equal prior weight per
root edge. It also reports entropy and the weight of the returned root.
They do not integrate parameter or topology uncertainty and are not bootstrap
support. These full diagnostic evaluations occur after final score verification,
are counted separately in the root-support object and are included in end-to-end
runtime. For a one-tip gene tree, the sole root has weight one and entropy zero.
`--root-support off` disables their cost explicitly.

`--mad-rooting` uses gene branch lengths to weight root edges for DL, DLX, DTL
and DTLX. For an edge, find the position that minimizes the sum of squared
relative deviations for tip pairs separated by that edge. With minimized
deviation `m`, the raw weight is `(m + 0.01)^-2` as in GeneRax 2.1.3. Normalize
the edge weights to mean one. Coincident tips contribute no relative-distance
information. Computing the weights uses quadratic time and linear working
space in the number of tips per phylogram.

`infer` adds the log weight of the candidate root edge to its joint objective.
Branch-length trials recompute the normalized root weight for the trial
phylogram. For up to 64 tips they reuse a traversal plan and working buffers
while the topology is fixed, and compute only the selected edge's log weight.
Larger trees use the full weight calculation. When Brent revisits the two
branch-length bounds, it can use the scores already computed for that
coordinate while counting the same logical trials. `evaluate` scores the
supplied root. The run reports the contribution separately in
`scores.log_mad_root_weight`, with objective kind `penalized_joint_tree`.
Conditional root support normalizes the product of the MAD weight and the
reconciliation likelihood for each root on the returned tree. Use MAD with
`--event-inference off` and omit `--memory-limit`.

For constant undated reconciliation, `infer --mad-rooting` defaults to a
safeguarded Newton branch search using derivatives of the sequence likelihood
and the normalized MAD term. It checks both bounds and an interior probe, then
verifies the accepted candidate with the full likelihood. Brent is used when
the derivative or convergence checks fail, on trees with more than 64 tips,
and for other reconciliation modes. Pass `--mad-branch-brent` to select Brent
explicitly. `--mad-branch-newton` remains an explicit selection on supported
inputs.

The optional AIOI_BUILD_BENCHMARKS target aioi_dtlx_profile evaluates a fixed-tree
T/eta grid while locally optimizing D and L with three simplex starts and Brent
passes, using the same bounds, rho=1, uniform origin and ascertainment. These are
local reoptimized grid values, not globally certified profile maxima or
confidence intervals. Normal CLI conditional slices keep other parameters
fixed; they remain explicitly labelled as such. X1 is still a nonoverlapping
local NNI channel, not a full multispecies coalescent or an ILS rate estimator.


## DLX and experimental event decisions

`--reconciliation DLX` uses the same X1 channel as DTLX with transfer fixed exactly
to zero, in undated and dated evaluation/inference. Fixed positive transfer is
rejected. ML estimates D/L and optional eta; both legacy and analytic optimizers
keep T=0. DLX at eta0 is DL, and DLX is DTLX at fixed T=0. Undated saved-history
restoration preserves the DLX label and X1 transformations.

`--event-inference conditional|marginal` is an opt-in companion to primary ML,
limited to constant-undated reconciliation with explicit Viterbi traceback. It
holds one shared fitted parameter vector across all roots of the returned
unrooted G. Marginal mode first refits D/T/L/eta on that fixed topology against
`log(sum_root L)-lambda*eta`; it is not root-marginal topology search.

`--event-draws` (default512) and `--event-seed` (default0) estimate conditional
D2/T2/X occurrence supports. Parameters and unrooted-topology uncertainty are not
integrated. A sample probability0 is not a structural zero. The X signature's
last component is outer H minus the actual target G join: G=((a,b),c),
H=((a,c),b) gives X({a,b,c},{a,c},{a,b},{c}).

The optional stage also reports `transfer_split_supports` for latent daughter
splits sampled as T2. Each split has mutually exclusive transfer, duplication,
speciation and absent draw counts. The last count includes root or X choices
that remove that split from the sampled history. Divide the transfer count by
`draws` for existence support. Divide a directed T2 count in `supports` by its
split's transfer count for conditional support of the donor branch, recipient
branch and recipient daughter together. T2 represents transfers with two
observed daughters. These counts refer to visible binary splits.

The default `--event-decoder viterbi` selects among rootwise Viterbi histories.
`sampled` adds `--event-candidates` independent conditional histories (default128,
range1..4096), with a separate RNG domain. It maximizes sample mean macro F-beta
(D/T beta1; X controlled by `--event-x-beta` in1..4). Joint event/total histograms
make the selected utility auditable. Hidden cycles are removed only when making
a legal representative; draws are never discarded. Features are checked and
the chosen history is independently replayed. No global Bayes optimum is claimed.

`--event-stability 0..1` additionally constrains D and T posterior-Dice separately
relative to the rootwise Viterbi candidate maximizing their sum. Each must stay
within the specified margin. The reference is always feasible; this protects
estimated utility, not unknown true recall. It is disabled when omitted.

Primary scores/state remain unchanged. The selected history is explicitly stored
in `event_inference.reconciliation_document`, with its own rooted G and parameters.
`aioi reconcile --run` restores the primary state. Unsupported dated/scaled
companion modes fail explicitly. Bounds are128 genes,2048 species nodes,8million
retained expression cells,100000 path steps/draw and65536 support draws. Limits
abort. Use an external whole-command deadline; all extra work belongs in timing.
Auxiliary root likelihood evaluations and candidate histories are reported apart
from the primary search allowance.

The experimental choices have not met all independent recall/selectivity guards
and remain off by default. See [results and limits](dtlx_event_stability_20261027_historical.md)
and [publication validation](event_inference_publication_20261027.md).

## Nonreversible DNA evidence for the root

For an eligible DNA family, take its fitted reversible rate matrix
`Q` and stationary base frequencies `π`. For each ordered pair of distinct bases
write its stationary flux as `F[i,j] = π[i] Q[i,j]`. Detailed balance means
`F[i,j] = F[j,i]`. The generator can already have unequal reverse entries
when the base frequencies differ. Each diagonal is the negative sum of the
other entries in its row.

For each four-base cycle, let `f` be the smallest forward flux along its edges.
Add `a f` to each forward flux and subtract the same amount from its reverse,
then divide each row by its base frequency to recover the generator. Inflow
and outflow cancel at each base. The stationary frequencies, diagonal rates
and mean substitution rate are preserved. The five amplitudes
`a ∈ {0, −0.4, +0.4, −0.8, +0.8}` keep off-diagonal rates nonnegative.

The final root report gives equal prior mass to A–C–G–T–A, A–C–T–G–A and
A–G–C–T–A. At each candidate edge midpoint it averages the **whole-alignment
likelihoods** over the three cycles and five amplitudes. Zero circulation has
total prior probability 1/5. A single family is scored under each component
before averaging. The substitution process can traverse any permitted edge of
its rate matrix. The cycles specify which directional fluxes vary together.

In eligible undated DTLX inference, terminal NNI uses one cycle. The final
report integrates all three on its fitted topology and branch lengths.
`root_support.circulation_cycles` identifies the report's model and
`roots[].returned_root` marks the primary tree. The default uses joint
sequence and reconciliation evidence for `weight` and reconciliation evidence
for `event_sampling_weight`, with the configured MAD prior where applicable.
`--root-cycles 1` selects the historical one-cycle report. Explicit
`--root-evidence joint` applies the same sequence information to event draws.

For unrestricted directional DNA rates see [Minh et al. (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7182206/).
The stationary detailed-balance condition is given by [Yap and Speed (2005)](https://pmc.ncbi.nlm.nih.gov/articles/PMC544347/).

The probability-flux construction has precedents in closed-cycle decompositions
of stationary mutation generators and in four-base cycles used to represent DNA
substitutions. aioi chooses a discrete family-level likelihood mixture over three
orders and five amplitudes. [Burden and Tang (2016)](https://arxiv.org/abs/1607.00104) · [Fischer et al. (2012)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3558369/) · [Comparison with general UNREST](unrest_root_20261120.md)


### Alternative directional evidence on the final tree

For constant-rate DNA, select `--root-model unrest --root-evidence joint` to
profile 11 stationary-model rates independently at each possible root. For
LG or WAG protein input, use `--root-model nq.pfam` with the same
evidence flag to score each root using the published directional protein matrix.
`--root-evidence sequence` omits the reconciliation term from root ranking.
For GY94 and MG94 codons, select `--root-model synonymous-cycle` to add a
shared directional circulation to synonymous substitutions in fourfold boxes.
DNA circulation, protein NQ.PFAM and the synonymous codon cycle support
FreeRate, Gamma and invariant sites. All three mix fitted rates per site.
These options use the midpoint of every edge of the returned unrooted tree and
require constant undated reconciliation and mixed roots. Read the largest
`root_support.roots[].weight` to obtain the preferred split. The primary
tree, search objective and terminal NNI retain their existing meanings.
The 3-cycle DNA report remains the default for eligible DTLX runs.
[Original constant-rate study](native_models_20261120.md) ·
[Rate-mixture benchmark and model definitions](rate_mixture_roots_20261121.md).

## Search and transfer options from the development prototype

| Prototype option | Current behavior and migration |
|---|---|
| `--time-limit` | Use `--max-wall-seconds` for the elapsed-time search budget. Final verification is timed separately. The prototype reserved part of its limit for verification, so the same numeric limit can stop at a different point. |
| `--spr-schedule` | Use `--spr-radius` for a fixed neighborhood. Eligible four-category FreeRate ML searches can use `--spr-staging radius4-then-full` with radius 0 to expand from radius four to unrestricted SPR after a stall. The prototype's radius-by-radius schedule has no direct equivalent. |
| `--search-perturbations`, `--perturbation-seed` | Current inference uses deterministic starts. `--sequence-seed on` or `screened` offers a sequence-based alternative. Random NNI starts and a seed for them belong to the prototype. |
| `--dtl-rate-floor`, `--rate-boundary-restarts` | ML includes zero in the domain for free D/T/L rates. Use `--dtl-parameters` to supply a starting point for ML or supply fixed rates with `--parameter-mode fixed`. A positive floor would change the fitted model, and forced restarts would change the evaluation budget allocation. |
| `--transfer-recipients` | The undated model in spec v0.3.0 permits transfer between incomparable species branches. Omit the flag for that model. Allowing descendants would change the recipient set and the normalization of every affected transfer probability. |

All seven prototype option names return exit 3. [Model specification](../AIOI_SPEC.md)
