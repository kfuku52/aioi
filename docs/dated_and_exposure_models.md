# Experimental dated inference and species substitution exposure

This experimental extension implements the dated model in specification v0.3.0
§4.3/A.2. The downloaded specification bundle and manifest remain immutable.
The native CLI supports DNA JC/HKY/GTR with its existing Gamma/+I combinations,
and dated DL, DTL, and DTLX in fixed-parameter `evaluate` and bounded ML `infer`.
The species tree, species ages, sampling probabilities and origin prior stay
fixed. Gene substitution lengths are independent of species time.

## Closeout decision and restart conditions (2026-10-14)

The user has closed this dated/species-exposure investigation at the current
checkpoint. Ordinary **constant-undated DL/DTL/DTLX remains the default and
comparison baseline**. The CLI defaults remain species units `topology`, DTL
mode `auto` (undated for those units), and branch model `constant`.
Dated mode selected by time inputs and explicit scaled-undated exposure remain
implemented **experimental features**. Their code, tests, options, numerical
contracts and saved results are retained; their experimental status does not
mean that they are unimplemented. No default promotion or model fallback is
introduced. Further expansion of this investigation stops at this checkpoint;
this decision does not close ordinary undated development.

The [72-family budget ladder](dated_budget_ladder_evaluation.md) completed1944
new runs at6000/20000/60000 counted ceilings, with300s and200 rounds per start.
Operational normal termination increased from32/648 to344/648 to581/648.
Extra computation did improve DTLX RF on some families, so this is not a finding
that extra evaluations never help. It does not establish the additional value
of dated or scaled exposure over ordinary undated:

- Dated DTLX improved RF on44 both-output6k/60k pairs, while output coverage
  declined from60/72 to44/72. The full-cohort missing-output bounds do not
  determine the improvement's sign. At60k, its RF difference from ordinary
  undated is−0.00024 on44/72 pairs, with exploratory95% interval including0.
  Some root gains coexist with other models' root losses. All108 numerical
  failures and three300s timeouts were dated. The ladder consumed3.49h total
  inference wall and reached958.77MiB RSS; no stable accuracy/cost advantage
  justifies default adoption.
- Scaled DTLX−ordinary DTLX at60k is−0.00044 RF across all72 pairs, with
  exploratory95% interval including0. Effects differ across models/species;
  the [input-error study](dated_exposure_expanded_evaluation.md) also records
  losses under heterogeneous species rates and length errors. Its incremental
  value and biological calibration remain unestablished.
- `DTLX-s16-06` has worse RF and joint objective at60k than20k for both ordinary
  and scaled DTLX. All four outputs are partial and fixed-state replay confirms
  the scores. Adaptive boundary allocation and independent starts can change
  the path; larger caps do not carry forward the lower-cap best-so-far state. This
  optimizer issue also concerns ordinary undated, not only the extensions.

There is insufficient support for more of the same large comparisons without
a specific change addressing these limits. The findings concern the measured
cohort, settings and ceilings; they do not prove that dated or exposure models
cannot be useful on other data. Normal termination is not global convergence,
and returned-pair improvements are not evidence about all missing trees.

Restart begins with a bounded, reproducible investigation of a concrete change:

1. **Dated numerical stability.** Reproduce and address the saved negative/
   nonfinite-inside and final-score verification counterexamples. Include the
   high-transfer probe, near-zero/zero-duration edges and demanding copy/rate
   cases. Validate against independent numerical references and actual finer
   grids: halving the configured maximum must not masquerade as refinement
   when the hazard ceiling leaves both grids identical. Record remaining rate/
   copy-domain limits and failure phases. A finer-grid diagnostic must not
   silently replace a failed primary run.
2. **DTLX allocation and incumbent handling.** Investigate the saved20k→60k
   regressions before treating a larger cap as an accuracy remedy. Test a
   consistent initialization/allocation or incumbent-preservation change with
   counted budgets, final-state replay, within-run traces and root/RF checks.
   This requires evidence on ordinary and scaled paths as well as dated;
   simply increasing caps or assuming optimizer resume is not a fix.
3. **Exposure under rate/length error.** Supply a concrete modelling rationale
   or correction for substitution-rate heterogeneity and branch estimation
   error, then test the saved counterexamples and frozen perturbations. Keep
   time and substitution units distinct; favorable correct-input cases alone
   do not establish robustness or calibrated event rates.

Once the relevant targeted checks support the proposed change, register a new
comparison suite before inspecting accuracy. Retain the frozen72-family panel
as a regression set and add independently generated families for confirmation;
the new draws, methods, budgets, perturbations and practical accuracy/resource
criteria must be specified in advance. Include correct inputs, age errors,
species-rate differences and length errors as relevant to the change. Report
all scheduled statuses and denominators, completion separately from RF/root,
wall/RSS and actual consumed evaluations, and paired-family uncertainty plus
missing-output bounds. Default adoption requires reproducible practical benefit
over ordinary undated with acceptable coverage and resource costs; restarting
an experiment does not itself meet that criterion.

The [standing five-method comparison](five_method_comparison.md) continues with
GeneRax DL/DTL and aioi DL/DTL/DTLX on every registered input. Its current560/560
success observations are verified exact-key/inventory reuse of the14 Oct10:58
JST measurement session, not fresh timing. Future inference/optimizer/performance
changes refresh it with the actual changed binary under the existing protocol;
all methods, failure rows, ceilings and historical timing provenance remain.
The standing suite is separate from the72-family extension study. Historical
protocols, raw data, outputs, summaries, checksums and the original specification
bundle remain preserved.

This closeout is a documentation decision. No native change, rebuild, CTest or
additional inference is performed to record it; the measured evidence and its
limitations below remain historical evidence.

## Time input

Declare `--species-units time`. An explicit `--species-metadata` age table takes
precedence over Newick lengths; every internal node must be named and assigned
an age. Tips have age zero. Without ages, all non-root time lengths are required
and root-to-tip distances must agree within the existing validation tolerance
1e-8. No fitted ultrametricization or coalescent-unit conversion is performed.
A deterministic maximum descendant height resolves only accepted path roundoff.
Node ages, original and normalized units, source, stable descendant-leaf-set
branch IDs, and epoch endpoints are written in `time_metadata`. `--time-unit`
is a descriptive label (default `relative-time`), not a conversion operation.

The stem is finite: `--stem-length` overrides the root Newick length, which
otherwise overrides the default crown height. Zero crown requires a positive
stem. Internal time is original time divided by crown height, or by positive
stem when crown is zero. Input parameters are **rates per original time unit**;
internal rates multiply by this scale. Time multiplied by c and rates divided
by c leave probabilities invariant, including the same scaled stem.

Distinct ages define positive-duration epochs. Their active branches exclude
zero-duration edges and never contain an ancestor and descendant together.
The younger endpoint of a branch is included for its boundary condition; its
older endpoint is integrated as a limit. Transfer occurs only in an open
positive-duration epoch, uniformly among the other active branches. At a single
active branch tau is exactly zero. Binary splits at the same time are folded
in postorder, with no epsilon durations, including chains of zero-length edges.

## Continuous likelihood and X1

Extinction E starts at 1-rho. A separate E_ext starts at zero (complete biological
sampling). They solve A.2, including all unobserved continuous-time branching
histories. Finite nonnegative rates and a finite species horizon give a
nonexplosive linear branching process; undated subcritical constraints are not
applied. Species forks inherit both descendants; empty descendants propagate
with E, and binary observed sources include both labelled assignments.

Leaf and raw join inside values are entire time functions. Classical RK4 stores
values and derivatives per epoch. Cubic Hermite interpolation evaluates child
functions and E at the **same stage time**. Boundary sources use younger-side
child values. Integrated cubic Hermite functions give the branch-time origin
integral. `uniform` is normalized over all positive branch durations, including
the finite stem; `crown` is a point origin just older than the crown split.
Ascertainment uses the same origin q: Z = integral q(1-E). No conditioning on
observed per-species copy counts is added.

Every raw B combines species copy counts using log(c(a)c(b)/c(a union b)).
The final probability has no second factorial correction. Each inside function
has a shared log scale, applying also to its derivatives. Substantial negative
or nonfinite probabilities fail explicitly. Only roundoff within 1e-12 is
clamped at the probability boundaries.

DTLX uses the specification's inverse X1 recurrence on these functions. Raw B
and channel-applied F are separate objects; an inner virtual B is never passed
through X again. The denominator counts eligible children in latent H, and eta
zero nests the same dated DTL process. All latent **observed** H are enumerated
only in small tests; unobserved continuous histories are integrated through the
ODE, not replaced by a finite history list.

## Numerical and search contract

`--dated-max-step` (default .005) is an upper step in internal time units. Each
rate generation also restricts (lambda+tau+mu)*step <= .025. Individual epochs
are subdivided exactly to their endpoints. One million samples and 200,000 steps
per epoch are explicit resource guards (exit 5), not biological truncations.
`numerical_reconciliation` records sample counts, active and stored state counts,
internal rates, epochs and actual stepping policy. Inactive endpoint slots are
retained for boundary calculations; stored and active states differ.

The common backend interface connects DatedDL/DTL/DTLX to the existing DNA, rate,
eta, root, NNI and SPR optimizers. Dated fitting uses normalized rates in [0,100],
with zero and eta endpoints included. Returned parameters use original time.
A final uncached BEAGLE evaluation and independently constructed dated backend
with the configured maximum step halved check the returned state; feasibility and objective must agree within
1e-7, or the run fails with guidance to reduce the step. The emitted score uses
the verification evaluation. `final_reconciliation_log_difference` records the change.
Half-step differences are empirical convergence checks, **not rigorous error
bounds**, and do not certify every search ranking or a global optimum. Users
should repeat demanding analyses at smaller steps. Large-copy/rate/near-zero
ascertainment numerical acceptance is not established by the small tests.

The fixed hazard ceiling is not halved. With default maximum .005 and final
.0025, internal hazard >=10 gives the **same actual time grid** in both backends.
Such a comparison cannot demonstrate mesh refinement; even a reported zero
difference can be vacuous. A fixed balanced8-species T=100 probe fails at
.005/.0025/.00125 and succeeds at .0001/.00005, below that hazard ceiling.
No primary benchmark failures are replaced by these diagnostic refinements.
The expanded72-family study records this numerical limit, six final-verification
failures and143 inside failures, along with their missing accuracy denominators.

There is no dated inside/root-direction cache yet. Native rate memoization and
sequence caches retain their original ownership and generation boundaries.
Traceback, event posteriors, resume, AA/codon/FreeRate, maximum-target inference
and the full completed-output contract remain separate pending requirements.
Local MSC guidance/selection is explicitly unsupported in dated runs (exit 3).

## Experimental undated exposure

Select both `--species-units substitutions` and
`--undated-branch-model scaled`. This is an independent dimensionless model,
not a conversion of substitutions/site into time. Default `constant` retains
the existing undated process and ignores species lengths.

All non-root lengths are required and nonnegative. Let mean b be their arithmetic
mean, including zero-length edges, and w_e = b_e / mean b. A nonpositive mean is
rejected. The synthetic ancestral root branch has w_root = 1 and ignores the
Newick root length; a single-species tree has only this unit root exposure.
Zeros stay zero, so D/T/L vanish locally and the next S event is deterministic.
A missing non-root value is rejected rather than imputed. Rescaling every
substitution length by the same positive constant preserves weights.

Local propensities are d_e=d*w_e, t_e=t*w_e and l_e=l*w_e, with event probabilities
renormalized using 1+d_e+t_e+l_e. t_e is zero when the original undated recipient
set is empty. Its ancestor/descendant exclusions and lack of global time
consistency are unchanged. The existing mean-progeny spectral-radius certificate
is recomputed for **these local probabilities**; invalid parameters fail or are
rejected during ML. All w=1 recovers the old model exactly.

The interpretation is substitution exposure as an event-opportunity proxy under
unknown species rates. Rate heterogeneity and branch estimation errors can bias
it. Root exposure and arithmetic normalization are explicit modelling choices,
not estimated quantities. No accuracy gain or biological calibration is implied.
The JSON records weights and the experimental model choice separately from
`undated_propensities`; dated uses `rates_per_time`. The worktree minimum run
schema adds `substitutions` to its species-units enum; the original bundle schema
remains unchanged. Existing schema0.1.0 records remain valid.

## Evidence and replication

The separate [72-family8/16/32-species evidence](dated_exposure_expanded_evaluation.md)
and [chronology supplement](dated_chronology_evaluation.md) retain every scheduled
row and all statuses. Their bounded-ML results do not establish general dated or
scaled accuracy gains, complete fitting, all-rate numerical acceptance or global
optimization. Species substitution-rate and age-error losses are reported with
paired-family denominators/intervals. The4-family pilot below remains archived.

Native `dated_correctness` covers analytic pure-birth and birth-death copy-count
laws, Bernoulli thinning at rho=0/.4/1, origin integration, conditional sampling,
labelled-tree mass through five copies, all latent-H X1 sums through five leaves,
eta=0/.25/.7/1, time rescaling, grid convergence, simultaneous/zero edges, zero
recipient hazard, direct noncontemporaneous transfer source zero, and w=1 nesting.
The independent development-only `reference/dated_ode_verify.py` integrates E and
all ordinary clades simultaneously using DOP853 plus augmented origin quadrature;
it does not use raw B, RK4, Hermite interpolation or the inverse X recurrence.
DTLX reference sums independent latent-H likelihoods through four leaves under
the forward channel. SciPy/Numpy are required only with explicit reference tests.

The new `dated-exposure-pilot-v1` suite is frozen before generation in
`benchmarks/generax/dated_exposure_study.py`. Its 4 independent families cover
DL, DTL, DTLX and MSC; five conditions share each alignment/start: correct dates,
younger and older internal ages, heterogeneous species substitution rates and
species length errors. Nine explicit models run on every input. One family per
regime is a descriptive pilot, not population-level calibration. Histories and
all sampling attempts are preserved. Only empty observed families are redrawn;
small-copy families remain, with undefined RF denominators reported as missing.
The MSC generator has a separate analytic quartet-frequency audit. The standing
five-method GeneRax/undated suite remains separate and uses its unchanged protocol.

```sh
python3 benchmarks/generax/dated_exposure_study.py setup \
  --directory benchmarks/results/dated-exposure-new --aioi build-dated/aioi
python3 benchmarks/generax/dated_exposure_study.py run \
  --directory benchmarks/results/dated-exposure-new --aioi build-dated/aioi
python3 benchmarks/generax/fair_compare.py --aioi build-dated/aioi
```

Run primary measurements serially without concurrent builds/tests/audits.
Preserve old result directories. Exact engine, libraries, OS/CPU/environment,
collector, input bytes, arguments, deadlines and verified output inventories
are required for timing reuse. Equal ceilings do not imply equal consumed wall
time or equal evaluations. RF/root recovery, status, time and memory are reported;
raw likelihood differences between models are not accuracy comparisons.
