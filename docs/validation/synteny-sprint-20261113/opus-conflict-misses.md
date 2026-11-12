# Two-rate quartet detector: anatomy of the misses

## What separates weak margins from misranking
**Weak margin (146 of 189 misses).**
- The true crossed topology ranks first, but by less than 2 nats.
- The estimate points the right way; only the strength of evidence falls short.
- Detection at 3200 sites (120/105/110) shows most of these turn into detections as sites increase, i.e. power limitation.
- Under-margin counts rise with heterogeneity (42 constant / 47 two-rate / 57 Gamma). That fits estimating δ per topology, which leaves less information per site.

**Misranking (43 of 189).**
- Here the maximum-likelihood topology is wrong.
- **Possible sources:**
  - sampling fluctuation around a small expected margin of the right sign;
  - a residual limiting bias (wrong sign).
- **Telling them apart:**
  - If the misranking rate falls toward zero as sites increase, it is sampling. High detection at 3200 suggests that for most of these cells.
  - If it persists at large n, it is bias.
- Misranking is also generator-dependent (4 constant / 23 two-rate / 16 Gamma). Heterogeneity raises variance at 800 sites.

**The no-exchange arm mirrors this.**
- Rank-only false calls (3/15/8) are misrankings in which crossed beats the syntenic topology.
- The 2-nat margin removes most of them.
- The two-rate generator keeps 3 false calls at both 800 and 3200 sites. Those are confident wrong calls, so a small residual bias or local optima cannot be excluded.
- No boundary δ ≈ .98 and no ties appear in the selected crossed fits, so these misses are not artefacts of the boundary or of ties.

## Why the two tested rules do not show that no operating point exists
- **Only two points on a continuous trade-off were tested.** Rank-only is a threshold of 0 nats; the other rule is 2 nats.
  - Detection and false calls both fall monotonically as the threshold rises.
  - Whether some threshold c gives false ≤ 6 and detection ≥ 96 depends on the joint distribution of margins across the paired arms, which two points do not reveal.
- **Two-rate generator:** at c = 0, detection is 97 and false calls 15.
  - A threshold that works would have to remove at least 9 false calls while losing at most 1 detection.
  - That is possible only if the false margins sit near zero and the true margins do not. It is unlikely, but not excluded.
- **Gamma generator:** going from 104/8 to 47/0 leaves more room, but is equally unresolved.
- **A fixed nat cutoff is not the only possible statistic.**
  - Margins are not comparable across families, because information content and branch-length profiles differ.
  - A calibration per family, such as a parametric-bootstrap p-value, could have a better trade-off than any global cutoff. It was not tested.
- **Counting noise is large near the boundary.** At 120 families, binomial noise of about ±4–5 swamps a 97-vs-96 comparison.
- **Any operating point must satisfy the gate in every cell at once,** not just this one.

## Conclusion
- The archive shows that the misses here are mainly an evidence-strength problem, not a ranking problem.
- It neither establishes nor rules out a working operating point.
- Searching for c on these data would be in-sample tuning. The rejection stands, and existence would have to be settled by a new pre-registered experiment.
