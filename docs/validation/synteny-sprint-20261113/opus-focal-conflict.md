# Pre-registered conflict-statistic test: interpretation

## Why bootstrapping or more sites cannot fix this statistic
- **Under unequal pendants the statistic is biased, not noisy.** With pendants (.02, .90, .90, .02) and no exchange, the exact expected frequencies favour the crossed split by about 7×:

  | Internal edge | Concordant | Crossed | Same-species |
  |---|---|---|---|
  | .04 | .0117 | .0847 | .0043 |
  | .16 | .0344 | .0756 | .0071 |

  This is the Felsenstein zone. The two long branches sit in different cherries, and counting 2:2 site patterns is statistically inconsistent there.
- **More sites make it confidently wrong.** The counts converge to the biased expectation, which is why 115–120/120 false calls appear at ≥800 sites.
- **Bootstrapping cannot help.** Resampling sites only measures sampling variation around that same biased expectation. It cannot detect or remove the bias.
- **The binomial null (p = .5 between crossed and synteny-matched) is wrong under unequal branch lengths.** Its p-values therefore become more extreme as length grows, without becoming more correct.

## What swapping the B sequences does to rate placement
- **The exchange moves branch lengths too.** Swapping the B sequences between slots carries their pendant lengths with them. After a full exchange:
  - the long pendant moves from slot B0 to slot B1;
  - the long branches are then A1 and B1, which form the synteny-matched pair.
- **So the counting statistic follows whichever slots hold the long branches, not the topology.**
  - With no exchange, long-branch attraction produces a false crossed signal.
  - With full exchange, attraction pulls toward the synteny pair, so the true crossed signal is hidden (0/120 detections).
- **Balanced profiles confirm it.** Without long-branch attraction, the same statistic is correct (0 false calls, 120 detections).
- **This failure mode belongs to the statistic, not to the data.**

## What a site-pattern likelihood optimized per topology could and could not establish
**Could establish:**
- **The unrooted topology relative to the synteny pairing, under the generating model.**
  - Maximum likelihood with free branch lengths under JC69, compared across the three quartets, is consistent when the model is correct. With enough sites, it should recover "concordant" with no exchange and "crossed" with full exchange, even inside the Felsenstein zone.
  - Support should come from a proper topology test (likelihood differences calibrated by a parametric bootstrap or AU/SH-type procedure), not a binomial count.

**Could not establish:**
1. **The cause of the conflict.** Exchange, gene conversion, hidden paralogy, transfer and ILS all yield the same quartet conflict. A topology is not an event.
2. **Partial exchange.** First-quarter exchange is a mosaic. A single-topology fit reports the dominant topology or a compromise; it needs a model with breakpoints or a topology mixture.
3. **Robustness to misspecification.** Here the generating and fitting models are both JC69, so consistency holds by construction. Unmodelled variation in site rates or composition, or heterotachy, can bring back long-branch attraction.
4. **Power with a short internal edge (.04) and near-saturated long pendants (.90).** The topological signal is thin, so 800 sites may still be insufficient. That has to be measured, not assumed.

## Conclusion
- The gate failed correctly: in the unequal-branch settings, false calls and missed detections both far exceed the fixed limits.
- The counting statistic should be dropped, not tuned.
- A likelihood replacement could at most report topological conflict relative to synteny, under stated model assumptions. It would need its own pre-registered test that includes model-misspecification arms.
- It would not support any inference about what caused the conflict.
