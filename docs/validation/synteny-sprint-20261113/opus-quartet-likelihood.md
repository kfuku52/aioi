# Focal quartet likelihood test: interpretation

## What the wrong-sign limiting criterion establishes (short internal edge, rate mixture)
- **What the four post-hoc numbers are.** Each is the expected per-site log-likelihood difference between the crossed topology and the true one, computed from exact expected pattern weights — i.e. the infinite-site limit.

  | Generator | Internal edge | Crossed − true (per site) | Meaning |
  |---|---|---|---|
  | Matched | .04 | −.0035 | Correct sign, small margin |
  | Rate mixture | .04 | +.0085 | Wrong sign |
  | Matched | .16 | −.0199 | Correct sign |
  | Rate mixture | .16 | −.0077 | Correct sign, smaller margin |

- **Short internal edge with rate mixture.** The wrong sign means that, in this cell, fitting a single-rate JC69 model to data generated from a two-point rate mixture (.25/1.75) is inconsistent. The false calls at 3200 sites (120/120) are its limiting behavior, not noise. No length and no threshold fixes it.
- **Its scope is narrow.** It holds:
  - only for this generator: JC69, this mixture, pendants .02/.90, internal .04;
  - only if each topology's expected-pattern optimum is global (two starts is a modest check);
  - independently of the 2-nat threshold, which is irrelevant in the limit.

  It says nothing about other forms of heterogeneity.

## Telling low finite-site power from misspecification
**Inside this simulation, the limit sign plus the trend with length separates them:**
- **Power-limited:** the sign is correct and errors shrink as sites increase.
  - Matched .04: the expected margin is about 2.8 nats at 800 sites, right at the 2-nat threshold, consistent with 76/120 detected. At 3200 sites it is about 11 nats, giving 119–120.
  - Mixture .16: false calls go 10 → 5 and detections 87 → 113.
- **Misspecified (inconsistent):** the sign is wrong and errors grow with sites. Mixture .04: false calls go 108 → 120 and detections 4 → 0.

**On real data the limit is not computable, so use:**
- model adequacy checks, such as a likelihood-ratio comparison of single-rate against heterogeneous models, or a posterior predictive check of the site-pattern spectrum and the constant-site fraction;
- whether the topology call flips between models;
- a parametric bootstrap (SOWH-type) under the fitted models of both topologies, to calibrate the statistic;
- subsampling curves. These show convergence, but not toward which topology, without adequacy evidence.

## What a fitted rate-heterogeneity model must still pass before serving as a safety guard
1. **Consistency in the limit across the whole pre-registered grid,** including Felsenstein-zone cells. This must include generators outside the fitted family (Γ fitted to two-point or free-rate data, invariant sites, heterotachy, compositional shifts, alignment error), because a guard has to survive misspecification it does not model.
2. **Identifiability at four taxa.** Heterogeneity parameters trade off against long or saturated branches, so report profile flatness and boundary fits, for example α → 0 or ∞.
3. **A calibrated decision with an a-priori abstention zone.**
   - Use three outcomes: concordant, conflict, undecided.
   - Define "undecided" by a parametric bootstrap, not by a fixed nat cutoff.
   - The original gate (false ≤ 6 and detection ≥ 96 per 120, in every condition) stays unchanged.
4. **Robustness to partial or mosaic exchange.** The quarter-exchange arm must not trigger false alarms.
5. **A separately written, independent generator.** This avoids shared JC69 code and shared assumptions.
6. **Both error types matter for a guard.** A missed conflict leaves a wrong link in place; a false conflict blocks a correct one.

## Scope
- These results describe conflict between the sequence topology and the synteny pairing, under stated models.
- They do not identify transfer, conversion or any other event.
- The gate failed, and nothing here supports adopting the candidate.
