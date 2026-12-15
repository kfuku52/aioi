# Numerical substitution baseline

Canonical definitions: AIOI_SPEC.md section 7. DNA state order is A,C,G,T.
Parameters are recorded. Explicit fixed mode preserves them; default ML estimates
the applicable DNA parameters together with branches during inference. JC has
no free substitution parameter. No hidden parameter prior is used.

JC uses pi=(1/4,1/4,1/4,1/4) and common exchangeability one. HKY uses
q_ij=r_ij*pi_j, with r_AG=r_CT=kappa and other r=1. GTR uses six positive
exchangeabilities ordered AC,AG,AT,CG,CT,GT with q_ij=r_ij*pi_j. Fixed defaults:
pi=(.25,.25,.25,.25), kappa=2, six exchangeabilities all one. Diagonals are negative
row sums; Q is divided by -sum pi_i*Q_ii. The actual Q is output. Kappa applies to
HKY; the exchangeability vector applies to GTR. JC fixes its frequencies.

A symmetric eigensystem of diag(sqrt(pi))*Q*diag(1/sqrt(pi)) supplies P(t), with
the stationary zero eigenvalue enforced within numerical precision. Independent
uniformization checks the exponential; JC has analytic transition tests. Native
scaled pruning and CPU BEAGLE share P matrices but use separate pruning code.
Re-root invariance, ambiguity masks, pattern weights and repeated scale resets
are tested.

Gamma has shape alpha, rate alpha and mean one, split into k equal-probability
bins. If x_i is the unit-scale Gamma(alpha) quantile at i/k, rate_i is
k*[CDF_Gamma(alpha+1)(x_i)-CDF_Gamma(alpha+1)(x_(i-1))]. Last boundary: infinity.
Quantile bisection uses log x to resolve small-shape tails. Baseline supported
alpha is [0.01,100], default 1. +G means +G4. Conditional means are checked
analytically at alpha=1 and numerically at supported extreme shapes.

FreeRate (+Rk) fits k variable rates and weights. +R means +R4. The weights
are normalized to sum to one, and the weighted mean rate is set to one to
identify the branch length scale. Rates are nonnegative and output in ascending
order. The ML fit uses an anchor category and bounded relative coordinates;
zero or tied rates can make fitted categories indistinguishable. See the
[FreeRate flags and diagnostics](model.md) and [validation](free_rate_benchmark.md).

+I adds a zero-rate category with fixed weight p (default 0.1); variable weights
are multiplied by 1-p and rates divided by 1-p, retaining overall mean one.
p is in [0,1) in fixed mode and optimized within [0,.99] in ML. Category
rates/weights, optimization bounds and boundary flags are output. Full optimized
parameter profiles/confidence intervals remain pending. ML GTR fixes GT=1 and estimates five relative rates,
removing the common scale already absorbed into branch lengths; frequency
coordinates are logratios to T. See [bounds and semantics](file_formats.md).

AA LG and WAG likelihoods use audited empirical frequencies and exchangeabilities
in ARNDCQEGHILKMFPSTWYV order, with unit-mean Q and the DNA Gamma, FreeRate and +I conventions.
ML estimates branches and applicable rate mixture parameters; empirical Q stays fixed.
The 20-state native pruning, BEAGLE CPU, cached edge likelihood and derivative
paths are checked against independent uniformization and scaled pruning.
Numerical tables come from BSD-2-Clause Pyvolve commit
6145db82049941d559c9d7ba9756525fa6419ea1; the data hash is in
`include/aioi/detail/empirical_aa.hpp` and its license is installed with aioi.
JTT and AA +F/+FO remain unsupported (exit 3).

## Starting models from GeneGalleon

Use `--initial-model-file` with the one-line output of GeneGalleon's
`workflow/support/sequence_model_start.py`. The helper extracts the fitted
IQ-TREE AliSim model or translates the last numeric GeneRax family checkpoint.
The native executable reads the line without invoking either program, Python
or NWKIT. An inline string can also be supplied with `--initial-model`.

```sh
build/aioi infer --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment examples/family.dna.fasta \
  --mapping examples/gene_to_species.tsv --datatype dna --model GTR+R4 \
  --initial-model 'GTR{1,2,1,1,2}+F+R4{.2,.1,.3,.6,.3,1.2,.2,2.2}' \
  --initial-model-mode screen --reconciliation DTLX --threads 8 \
  --prefix result/family --write-model result/family.model
```

Both `evaluate` and `infer` require ML mode for transfer. Keep the inference
model in `--model`. Its base, rate family and category count must match.
The supported forms use GTR or LG with 2–1024 gamma or FreeRate categories.
Use one input method, without separate substitution-parameter overrides.
The program rejects incompatible models, invalid values and multiple lines.
It leaves the ordinary start unchanged when no start is supplied.

* In `GTR{AC,AG,AT,CG,CT,GT}`, GT defaults to 1 when omitted. All six
  values are divided by GT. Ratios must be in [0.0001, 10000].
  Optional `+F` and `+F{A,C,G,T}` are accepted in the input line.
  A supplied vector is checked for four positive values. As in the
  GeneGalleon handoff, the new alignment supplies starting frequencies.
  Aioi counts unambiguous bases, adds a half count to each absent base
  and re-estimates frequencies during ML. LG keeps its empirical matrix.
* `+Rk` takes k interleaved weight, rate pairs. Normalize the weights to
  sum to one and the weighted rate to mean one. `+Gk` takes one shape in
  [0.01, 100], e.g. `LG+G4{0.8}`. All transferred numbers must be finite
  and positive. Native ML bounds still apply.
* `direct` (default) starts ML at the supplied estimates. `screen` scores
  both starts with the same tree, branches and reconciliation parameters.
  For each start it also tests two spreads, raising relative rates to
  powers 0.75 and 1.25, or dividing gamma shape by the squared power
  within its bounds. This costs up to five additional sequence evaluations,
  charged once to the search budget. The best scored state continues.
  A tie retains the earlier state. This short comparison gives no guarantee
  about the final tree or objective.
* `initial_model` records the received text, frequency policy, selected
  start and any screening scores. File input adds a SHA-256 entry to
  `inputs`. The fitted values remain in `model`. For exact rescoring use
  those values, the final tree and the recorded reconciliation parameters.
* `--write-model FILE` exports a new starting model. It uses GT-normalized
  GTR with five entries and `+F`, and the fitted normalized mixture or
  gamma shape. It omits the fitted DNA frequency vector. With `--prefix`,
  choose the same directory. Check both the run exit code and
  `model_export.status` before reuse. A feasible budget-limited run
  (exit 6) can still export its best state. A native FreeRate estimate
  with a zero rate cannot be passed to NWKIT. With a prefix, the native
  result is preserved, the status is `zero_category_rate` and no model
  is published. Standalone export of that estimate exits 3.
  GeneRax checkpoints are supported as a source. Its fixed numeric
  parameter syntax has different semantics from an ML starting value.

## Codon likelihood

The standard genetic code supplies the 61 sense codons in lexicographic A,C,G,T
order. For codons i,j differing at a single position p, set
m = κ^[transition] ω^[amino acids differ]. GY94 uses q_ij = m π_j and
MG94 uses q_ij = m f_(p,j[p]). Multiple simultaneous changes have zero rate.
F1X4 shares one nucleotide composition across positions, F3X4 uses three;
π is the product conditioned on sense codons. GY94+F61 uses 61 codon
frequencies directly. Row sums are zero and the stationary mean rate is one
substitution per codon. These are the transition/transversion and single-ω
variants specified in section 7.2. See [Goldman and Yang
(1994)](https://doi.org/10.1093/oxfordjournals.molbev.a040153) and
[Muse and Gaut (1994)](https://doi.org/10.1093/oxfordjournals.molbev.a040152).

The CLI counts unambiguous sense codons with an additive half-count per
frequency cell, pools across positions for F1X4, and records the resulting
composition in `model.codon_composition`. Ambiguous observations and gaps still
contribute their full state masks to the likelihood. Supply `--codon-frequencies`
to replace this estimate with 4, 12 or 61 positive frequencies. Each nucleotide
group, or the whole F61 vector, must sum to one. ML keeps the empirical or
supplied composition fixed, fits κ in [0.01,100] and ω in [0.001,100], and
optimizes branches and applicable rate mixtures. Fixed mode uses the specified
κ and ω (defaults 2 and 1).

## Directional root profiles

UNREST parameterizes the 12 ordered nucleotide changes in row-major A,C,G,T
order. Set T→G to one, optimize the other log rates within [−9.21,9.21],
solve πQ=0 with sum(π)=1, and rescale the stationary mean rate to one.
Each candidate midpoint starts independently from equal rates. The projected
BFGS search uses one scaled pruning pass and its reverse derivative, plus
matrix-exponential derivatives for the edges. Each root reports the relative
rates, number of forward likelihood evaluations and maximum absolute projected gradient.
Repeated gradient requests at identical rates reuse the cached calculation.
[Paired timings for UNREST and three-cycle](native_root_speed_20261120.md).
Normalized profile weights condition on this tree and do not integrate parameter
uncertainty. [Yang (1994)](https://pubmed.ncbi.nlm.nih.gov/8064867/).

NQ.PFAM uses the published 20-state rate table in ARNDCQEGHILKMFPSTWYV order.
The table contains six-decimal entries. Restore zero row sums from its
off-diagonals, solve for the stationary distribution, and normalize the mean
rate. All roots of the family use the same matrix. The numerical data are
from the CC0 dataset, tabulated in the IQ-TREE 3.1.4 distribution.
[Dang et al. (2022)](https://doi.org/10.1093/sysbio/syac007) ·
[Dryad data](https://doi.org/10.5061/dryad.3tx95x6hx) ·
[Tabulated matrix](https://github.com/iqtree/iqtree3/blob/v3.1.4/model/modelprotein.cpp).
The source NQ.PFAM numeric block (20 matrix rows and the frequency row,
between the model header newline and the semicolon) has SHA-256
`3962e60cd2599e74765bf8461375f0abcac4b766918afc88cd4a3b30897e3c81`.


For conditional midpoint-root evidence, `infer` first runs its ordinary tree
search and `evaluate` uses the input tree. Supply the following switches with
constant undated reconciliation and mixed-root support.

| Input and example sequence model | Directional root model | Site rates supported |
|---|---|---|
| DNA, `GTR+R4` | `--root-model circulation --root-evidence joint` | Constant, Gamma, FreeRate, invariant sites |
| Protein, `LG+R4` or `WAG+G4+I` | `--root-model nq.pfam --root-evidence joint` | Same |
| Standard-code sense codons, `GY94+F3X4+R4` or `MG94+F3X4+G4` | `--root-model synonymous-cycle --root-evidence joint` | Same |
| DNA, `GTR` | `--root-model unrest --root-evidence joint` | Constant |

For site pattern *s*, a root edge receives the probability
Σₖ wₖ Lₛ(Q, rₖ), using one rate category for all branches at that site.
The likelihood integrates sites before averaging over family-wide circulation
components. A zero-rate category contributes the stationary mass of the states
compatible with all tips. The root is at the midpoint of the unrooted edge.
Category rates, weights and ordinary branch lengths come from the fitted
substitution model. Protein profiles use the stationary distribution of NQ.PFAM.

The codon option adds directional flow around the A–C–G–T–A wobble-base cycle
in each of the eight fourfold-degenerate boxes of the standard code. Each box
scales the same signed amplitude by its smallest forward equilibrium flow. The
five amplitudes 0, ±0.4 and ±0.8 have equal family-level weights. This preserves
the original stationary codon frequencies, mean rate, nonsynonymous rates and
single-nucleotide connectivity. DNA averages the three cyclic orders by default.

Use `--root-evidence sequence` for a sequence-only ranking or `joint` to
include reconciliation and use the resulting weights for supported event calls.
The highest-weight edge is in `root_support.roots`. The profile itself does
not replace the returned gene tree. These extensions require explicit selection.
The established automatic terminal NNI applies to eligible constant-rate DNA
DTLX. A user-specified memory limit excludes directional root diagnostics.
[Accuracy, runtime and scope of the validation](rate_mixture_roots_20261121.md).
