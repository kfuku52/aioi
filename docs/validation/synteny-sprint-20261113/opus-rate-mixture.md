# Two-rate JC69 quartet fits: interpretation

## What improved
- **Inconsistency is gone in the critical cell.** In the cell with short internal edge (.04) and unequal pendants:
  - With the single-rate fit, mixture data gave 99–120 false calls and 0–3 detections, worsening as sites increased.
  - With the two-rate fit, false calls are 3/120 (two-rate generator) and 0/120 (Gamma generator). Detection rises from 50 and 47 at 800 sites to 105 and 110 at 3200.
  - Errors that fall as sites increase indicate a consistent, power-limited regime rather than an inconsistent one.
- **The gain extends to an unnested generator.** Continuous Gamma(.6) data were fit with a two-point mixture, so the result is not confined to the model's own family.
- **The scope is limited.** This holds for this JC69 grid only; it is not a general robustness proof.
- **Constant data lose little.** Detection on constant data is 74 at 800 sites (the previous single-rate fit gave 76).
- **One flag:** two-rate false calls stay at 3/120 at both 800 and 3200 sites instead of declining.
  - That is within the ≤6 limit, but a flat false rate could reflect a small residual bias, local optima, or fits at the δ boundary rather than chance.
  - Check it with per-family repeats or more starts. It should not be used to argue anything.

## Weak information at 800 sites
- **The gate fails only through detection in one cell:** 47–74 per 120 at 800 sites, internal .04, unequal pendants.
- **Little topological signal is available there.** A short internal edge beside near-saturated .90 pendants carries little information.
- **The extra parameter costs power.** Estimating δ per topology trades bias for variance: detection falls to 47–50 on heterogeneous data at the same length.
- **This is finite-sample power, not misspecification.** False calls are low and detection reaches 105–120 at 3200 sites.
- **The appropriate response is an a-priori abstention zone, not a weaker gate.** The pre-registered all-cell gate stays failed.

## Do the boundary rates (δ ≈ .98) support biological interpretation?
- **No.** Boundary fits occur under every generator:

  | Generator | Boundary fits (of 2880) |
  |---|---|
  | Constant | 350 (12%) |
  | Two-rate (true δ = .75) | 747 (26%) |
  | Gamma(.6) | 1363 (47%) |

- **Under the constant generator they are spurious by definition,** because no rate heterogeneity exists there. At four taxa, δ trades off with long, saturated branches.
- **Under Gamma, δ → .98 makes the two-point mixture imitate a near-invariant class plus a fast class.** That is a crude approximation, not a measured biological fraction.
- **δ is fitted separately for each topology,** so it partly acts as topology-specific compensation.
- **The .98 cap truncates the estimate.** Results may depend on the cap, and a δ profile would show how flat the likelihood is.
- **So δ is a nuisance parameter absorbing misfit.** It is not an estimate of rate variation, invariant-site fraction or selection.

## Limits
- These numerical diagnostics come from JC69 generators shared in form with the fits. They cannot establish:
  - performance on real data;
  - independence from the generator family;
  - the cause of any conflict between sequence and synteny. Conflict is not transfer.
- **The gate stays unchanged and failed.** The result supports at most an abstention-aware design for any future guard, to be tested on a separately written generator that includes heterotachy, compositional shifts and alignment-error arms.
