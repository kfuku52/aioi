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

+I adds a zero-rate category with fixed weight p (default 0.1); variable weights
are multiplied by 1-p and rates divided by 1-p, retaining overall mean one.
p is in [0,1) in fixed mode and optimized within [0,.99] in ML. Category
rates/weights, optimization bounds and boundary flags are output. Full optimized
parameter profiles/confidence intervals remain pending. FreeRate is rejected
for likelihood evaluation. ML GTR fixes GT=1 and estimates five relative rates,
removing the common scale already absorbed into branch lengths; frequency
coordinates are logratios to T. See [bounds and semantics](file_formats.md).

AA LG/WAG/JTT and codon GY94/MG94 likelihoods remain pending, including numeric
table provenance and model parameter estimation. Their input syntax is recognized
but they cannot produce sequence scores. No empirical AA table or GPL/AGPL model
source has been imported into product code.
