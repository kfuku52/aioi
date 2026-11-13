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
JTT, AA +F/+FO and codon likelihoods remain unsupported (exit 3).
