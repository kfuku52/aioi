# Ancestral conversion after copy loss

**Development result, 23 December 2026.** At the prespecified tenfold cutoff,
integrating over undated duplication and loss histories increased detection
from 194 to **262 of 384** planted tracts compared with representative expansion.
It also increased false ancestral calls from 256 to **320 of 384** terminal
controls. The sequence data cannot establish when the copies coexisted.
Keep the prototype out of the default model.

[Design recorded before evaluation](../../benchmarks/generax/xc_opportunity_20261223.json)
· [Numeric results](xc-opportunity-20261223.csv)
· [Python study](../../benchmarks/generax/xc_opportunity.py)
· [Independent checks](../../benchmarks/generax/xc_opportunity_tests.py)

## What changed in the comparison

All methods use a known rooted, mapped gene tree with known substitution
lengths. The only difference in the ancestral score is how a single directed
midpoint graft is proposed.

- **lca** uses the native uniform distribution on incomparable internal gene
  edges with the same internal species LCA.
- **expanded** uses the native union of these pairs and pairs that share an
  internal species state in one representative traceback. This can include
  leaf edges via one-survivor paths. The representative maximizes an ordered
  derivation weight with unseen side trees integrated out.
- **weighted** sums over histories conditional on that mapped tree. It averages
  uniformly over distinct eligible directed pairs *within* each history.
  Histories with no opportunity contribute the unchanged sequence likelihood.
  This uniform choice given a history is a modeling assumption. No minimum
  occupancy filter or extra LCA votes are used.

Both native baselines come from the pinned executable. All truth labels, tract
coordinates and explicit simulated grafts are kept out of the scoring functions.
There is no parameter estimation, topology search, direction training, model
selection across priors or threshold tuning.

## The probability being computed

Use undated DTLX restricted to T = η = 0, full detection, constant propensities,
uniform origin over all species nodes including the root, conditioned on at
least one observation. Thus the latent and observed gene trees coincide.
Write (s,d,l) = (1,D,L)/(1+D+L) for speciation or sampling, duplication and
loss probabilities. All settings have 2d < 1. In state i with daughters j,k
the probability Eᵢ of no observed descendants is the smaller root of

    Eᵢ = l + d Eᵢ² + s Eⱼ Eₖ

with the final term omitted at a leaf. This follows by conditioning on the
first event. For constant term b use 2b/(1+√(1−4db)). One surviving child
of a hidden duplication can be in either slot and returns to i. Sum any
number of these loops with multiplier 1/(1−2dEᵢ) on every visit. They add
no new visited states. The remaining alternatives have the following weights.

| Event | Factor and continuation |
|---|---|
| Sampling | s at the mapped species leaf |
| One observed side of speciation | s Eₖ, continue the same gene edge in j, and conversely |
| Observed speciation | s for each compatible child assignment into j,k |
| Observed duplication | 2d, both gene children in i, summing the two orders |

Multiply daughter contributions. Let wₕ be the resulting weight for a
collapsed history, with its specified origin. With Z = Σₕ wₕ, its conditional
probability is wₕ/Z. The tree probability checked against native reconciliation
is Z / [(∏ₓ nₓ!) Σᵢ(1−Eᵢ)], where nₓ counts observed copies of species x.
Exchangeable labeling within species and ascertainment are common to every
history of this tree. The uniform origin factor cancels in the latter ratio.
The max traceback check instead uses one d per ordering and omits self-loops,
which could only reduce a path weight.

For each nonroot gene edge collect internal species states visited from entry
through its terminating event, including hidden speciations. Let Kₕ contain
ordered pairs with disjoint descendant sets and a nonempty intersection of
those visits. Count a pair once even if it shares multiple states. This is a
joint event within a history. Multiplication of marginal edge occupancies
would lose their dependence.

$$
\begin{aligned}
\mathrm{inclusion}(p) &= \sum_{h:\,p\in K_h} w_h/Z \\
\mathrm{share}(p) &= \sum_{h:\,p\in K_h} \frac{w_h}{Z\,|K_h|} \\
\mathrm{empty} &= \sum_{h:\,K_h=\varnothing} w_h/Z \\
\mathrm{empty} + \sum_p \mathrm{share}(p) &= 1
\end{aligned}
$$

Inclusion is a probability of shared undated states. Several pairs may occur
together. Only the shares enter the likelihood. The empty component retains
ratio 1 even when a very small fraction of histories admits a graft.

For site t, rₚₜ is the JC likelihood on the graft divided by the ordinary JC
likelihood. Integrate the donor midpoint base, leave both halves of the donor
edge, drop the recipient's original attachment, and attach its subtree at
that midpoint with length half its former edge plus 0.01. The root is uniform.
Each extra site in a nonempty inclusive interval multiplies its prior
weight by q = 0.99. For N = 384 the normalized ratios are

$$
R_p = \frac{\sum_{1\le a\le b\le N} q^{b-a}\prod_{t=a}^{b} r_{pt}}
           {\sum_{k=0}^{N-1}(N-k)q^k},
\qquad R = \mathrm{empty} + \sum_p \mathrm{share}(p) R_p.
$$

Thus the same pair and tract apply across sites. The code sums log weights
using prefix sums. R compares an attempted ancestral tract to no tract. It is
a likelihood ratio, with no fitted prevalence or posterior event probability.
An ineligible baseline is assigned R = 1 for comparison and cannot call.

## Paired experiment

Six configurations of four observed copies a,b,c,d on ((A,B),C), each with
64 independent JC sequence backgrounds. Each background contributes an
unchanged null, an ancestral graft on columns 81–240, and an observed-tip
copy in the same species on the same interval with JC distance 0.01.
Outside the tract the data agree exactly. Inside the ancestral tract we
simulate the full explicit graft genealogy independently. We chose the
histories to represent feasible event orderings independently of their
probabilities under each prior. Substitution lengths carry no clock information.

| Case | Species of abcd | Planted ancestral direction and history | Tip control |
|---|---|---|---|
| single | AABC | a → bc after duplication in AB, with B lost on the a side | a → b |
| complementary | ABAC | ab → c in AB after duplication in ABC, with C lost on ab and B on cd | a → c |
| recent | AABC | a → b in AB after two older duplications with losses, contrasted with recent duplication in A | a → b |
| nested | AAAB | a → cd after duplicating ab in AB and losing B twice, contrasted with later duplication in A | a → c |
| split | AABB | ab → cd in AB before reciprocal losses and later duplications, contrasted with ordinary speciation | a → b |
| retained | ABAB | ab → cd before both paralogs split into A and B, positive LCA control | a → c |

The first three use the exact trees, mappings and midpoint grafts from
[conversion_survivors.py](../../benchmarks/generax/conversion_survivors.py)
with a fresh seed. In **recent**, the same a → b midpoint graft could occur
entirely within A. We score those exact same 64 alignments under this
alternative truth label as a separate negative control, `recent_mid`.
They add no independent data and are excluded from the pooled totals.
The matched terminal arm always uses the observed tip kernel, including in
this case.

Primary calls require R > 10, fixed in advance following the earlier
[survivor comparison](conversion-extensions-20261223.md). This is a descriptive
evidence cutoff without independent calibration. The secondary rule also
requires R strictly greater than the native terminal ratio. For each call
take the pair maximizing share × Rₚ, then its highest-weight interval.
Directed ties within 10⁻⁹ log units are unresolved. Localization requires
inclusive intersection over union ≥ 0.5 for every winning pair. Joint recovery
requires an unambiguous exact ordered clade match and localization. A tied
direction never gets credit by label order.

## Baseline results

The base propensities are D = 0.1, L = 0.2. All counts below include
ineligible families. Each column has 384 backgrounds, with the same 64 per
case across conditions and methods.

| Method | Ancestral calls | Correct direction | Localized | Joint | Direction ties | Null calls | Terminal calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| lca | 52 | 0 | 52 | 0 | 52 | 0 | 64 |
| expanded | 194 | 106 | 189 | 103 | 73 | 0 | 256 |
| weighted | 262 | 167 | 257 | 164 | 66 | 0 | 320 |

Relative to expanded, weighted gained 68 ancestral calls with no losses
(50.5% to 68.2% sensitivity) and 61 joint recoveries. Terminal false calls
increased by 64 (66.7% to 83.3%). The same cutoff made no calls on the
unmodified data. Zero observed errors in this small panel does not establish
a zero false positive rate.

| Case, each /64 | Calls lca / expanded / weighted | Joint lca / expanded / weighted | Weighted localized | Weighted terminal false calls |
|---|---:|---:|---:|---:|
| single | 0 / 57 / 57 | 0 / 39 / 39 | 52 | 64 |
| complementary | 0 / 64 / 64 | 0 / 64 / 64 | 64 | 64 |
| recent, old history | 0 / 0 / 14 | 0 / 0 / 12 | 14 | 64 |
| nested | 0 / 21 / 60 | 0 / 0 / 49 | 60 | 64 |
| split | 0 / 0 / 15 | 0 / 0 / 0 | 15 | 0 |
| retained | 52 / 52 / 52 | 0 / 0 / 0 | 52 | 64 |

The two original copy-loss positives had **identical call sets** under
expanded and weighted. Most additional calls came from nested, where the
representative has ab ↔ cd and misses a → cd. In retained and split the
target edges are sisters at the root. By JC reversibility the grafted path
between the two clades has length (length₁ + length₂)/2 + 0.01 in either
direction. Even a strong, well-localized signal there cannot orient this pair.

| Case | Directed pairs lca / expanded / weighted | Weighted empty | Target inclusion | Target share |
|---|---:|---:|---:|---:|
| single | 0 / 2 / 18 | 0 | 1 | 0.497865 |
| complementary | 0 / 4 / 22 | 0 | 0.999629 | 0.249031 |
| recent | 0 / 0 / 18 | 0.993224 | 0.000373 | 0.0000466 |
| nested | 0 / 2 / 22 | 0 | 0.110054 | 0.013730 |
| split | 0 / 0 / 22 | 0.996137 | 0.003863 | 0.001626 |
| retained | 2 / 2 / 22 | 0 | 1 | 0.497733 |

### What the score discriminates

For each case compare all 64 × 64 ancestral and control scores, half credit
for ties (AUC). Also compare only the 64 matched backgrounds. The table
averages these six within-case fractions with equal weight. Comparisons
reuse data and are descriptive. The 4,096 pairs in each AUC are dependent.

| Method | Null AUC | Null matched | Terminal AUC | Terminal matched | Secondary ancestral calls /384 | Secondary terminal calls /384 |
|---|---:|---:|---:|---:|---:|---:|
| lca | 0.583 | 0.581 | 0.417 | 0.417 | 52 | 0 |
| expanded | 0.823 | 0.823 | 0.168 | 0.169 | 189 | 0 |
| weighted | 0.983 | 0.979 | 0.166 | 0.167 | 260 | 0 |

An ancestral-versus-null ratio can be larger on a terminal copy than on
a genuine ancestral graft. The terminal simulation directly copies the
observed base with little noise. The weighted support admits even unlikely
tip pairs, and a long run of similar bases can overwhelm their small shares.
For example, in single the mean weighted log ratio is 210.41 on terminal
copies against 7.61 on ancestral copies. The secondary comparison works
well here with the exact generating tip kernel. Its performance under model
error is unknown.

**Timing counterexample.** In recent, moving the duplication from AB into A
while preserving the mapped tree and sequence lengths changes which side of
speciation contains the midpoint. Both histories give exactly the same
graft and background distribution. The weighted calls on the within-A
midpoint negatives are therefore also 14/64, including 12/64 that still beat
the terminal score. Each native baseline calls 0/64. All three have AUC 0.5
against this identical alternative. A shared state need not mean the two
midpoints were contemporaneous. These observations alone cannot distinguish
an old surviving copy from a recent duplicate with the same emissions.

### History sensitivity

Varying both propensities tests the distribution over loss and duplication
paths. The sequence model, data and call rule stay fixed.

| Setting (D, L) | Weighted calls /384 | Gained / lost vs expanded | Joint /384 | Recent old /64 | Nested /64 | Split /64 | Recent within-A midpoint /64 |
|---|---:|---:|---:|---:|---:|---:|---:|
| low (0.1, 0.02) | 229 | 35 / 0 | 147 | 1 | 53 | 2 | 1 |
| base (0.1, 0.2) | 262 | 68 / 0 | 164 | 14 | 60 | 15 | 14 |
| high (0.45, 0.8) | 299 | 106 / 1 | 180 | 32 | 62 | 33 | 32 |

For recent, the prior on histories conditional on the mapped tree puts
0.999896, 0.993224 and 0.908910 on no opportunity. The directed share
for a → b rises from 1.03×10⁻⁷ to 4.66×10⁻⁵ to 1.03×10⁻³. This moves
the decision on both timing labels. At high propensities one previously
detected single tract dropped below threshold. Neither native baseline
changed its call totals across settings. Weighted null and tip false calls
remained 0 and 320 of 384 throughout. These sensitivity settings are
deliberately fixed alternatives. There is no evidence here to choose one
for real families.

## Verification and reproduction

The executable identified by the supplied da99e8cb label reports aioi
0.1.59-dev, unversioned. SHA-256
`ff7735624c6c412325cb7a3826aecce7c9cdf1dd7f45942a2cba5e7ef16c5656`
is enforced, as is the survivor suite digest. The design SHA-256 was
`c1510f761b8b8b962e00c2de30ef65b8c86281b6772d1f780678120084021e9b`.
Ran on macOS 27.0.1 arm64, Python 3.12.16 with NumPy 2.3.5, one worker,
one native thread, one small temporary directory under the working copy.
The seed is 2026122359 with separate case and replicate indices.

From the copy root with PYTHON and AIOI pointing to the specified executables,
the following commands check the delivered CSV, run the mathematical and CLI
tests and reproduce the study without replacing the saved evidence.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
"$PYTHON" -B benchmarks/generax/xc_opportunity_tests.py --aioi "$AIOI"
"$PYTHON" -B benchmarks/generax/xc_opportunity.py --aioi "$AIOI" |
  cmp - docs/validation/xc-opportunity-20261223.csv
```

- **Seven tests passed**, including 72 native evaluations. The independent DL
  test assigns visible events by Cartesian product, routes edges backwards,
  iterates extinction from zero and sums 100 loop terms. It checks all 18
  case/prior combinations, including an example with multiple shared states,
  plus separate completely empty and impossible examples. Across 123 distinct
  pair sets counted within settings, maximum absolute errors were 1.12×10⁻¹⁶
  or less for set and empty probabilities, 2.23×10⁻¹⁶ for inclusion and
  5.56×10⁻¹⁷ for shares (tolerance 10⁻¹⁰).
- The sequence check sums explicit base assignments on rewired trees and
  enumerates all 36 intervals of eight columns for 124 directed grafts across
  cases. Maximum absolute log errors were below 1.01×10⁻¹⁴ per site,
  6.5×10⁻¹⁵ for pair ratios and 6×10⁻¹⁵ for full weighted mixtures with
  the null component. All 256 four-base patterns also passed the explicit
  planted graft checks for every case. Initial interval checks found two
  JC-equivalent columns whose rankings differed at roundoff. Both checks
  now choose earliest end then earliest start within 10⁻¹² log units of
  the maximum. The rerun produced byte-identical aggregates.
- **6,912/6,912 native evaluations per pass** (1,152 alignments × three priors
  × two ancestry modes, each also computing the terminal profile). No missing,
  failed, partial or timed-out rows. The per-call limit was 60 seconds.
  Ordinary scores and terminal ratios matched exactly between modes. Native
  pair counts, added counts, called winners and coordinates agreed with the
  reconstruction, allowing tied directions. Maximum absolute log differences
  were 2.28×10⁻¹² or less for background sequence, 1.78×10⁻¹⁵ for DL,
  1.17×10⁻¹² for ancestral profiles and 6.12×10⁻¹³ for whole-alignment
  graft ratios (tolerance 10⁻⁸). Elapsed through the last case was 74.31 s
  initially and 61.46 s on rerun, including process startup. These are run
  costs only. The study makes no speed comparison.

The CSV has **171 rows** and SHA-256
`a2e536e4dc83820cc66b72a42811dab60ce9ff5fb57e5a93754ceab16c271d46`.
Keys are case, prior, method and condition. `c=1` denotes a planted ancestral
tract. For `c=0` keep null, terminal and recent_mid separate. `n` counts
backgrounds, `calls` the primary decisions, `beat_tip` the secondary subset.
`gain` and `lost` count discordant primary decisions against expanded on the
same backgrounds. `ties`, `direction`, `local` and `joint` count called families.
Direction and localization are undefined on controls. `pairs` counts distinct
directions with positive support. `empty`, `inclusion` and `share` summarize the
tree-only distribution with the target direction used solely for reporting,
including on matched controls. For deterministic baselines these are the
empty indicator, membership indicator and uniform share. `mean_log_lr` is the
mean natural log ratio across all n. `auc` and `paired` on each control row
compare the corresponding ancestral row to that control.

This is an isolated development oracle under the small-enumeration and
summed-history scope of RQ-17/18/20. No production changes, build, default
change or five-method inference refresh. Enumeration scales poorly. The
results are conditional on six fixed configurations and a single tract length.
Temporal overlap, calibration outside these simulations, uncertain trees,
transfer and nonzero X remain unresolved.
