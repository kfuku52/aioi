# §27 follow-up: checking the bounds and the calibration options

## Is the algebra correct?
- **Rooted bound:** t ≤ min(l_D, l_R)/m is correct.
  - It follows from l_D = t·r_D ≥ t·m, and the same for R.
  - On an unrooted tree it still holds, provided the root sits on the outgroup's pendant edge. Then l_D and l_R are pendant lengths.
- **Unrooted bound:** if "l_combined" means the observed outgroup pendant length l_O, the bound is correct.
  - From l_O = (t_O − t)·r_stem + t_O·r_O ≤ (2t_O − t)·M, we get t ≤ 2t_O − l_O/M.
  - It needs three things:
    - an externally dated t_O in the same time units as m and M;
    - an M that bounds both r_stem and r_O;
    - outgroup rooting.
  - If l_combined meant something else, the inequality does not follow.
- **Both bounds are one-sided and conditional.** They can only reject deep ancestry (t above the duplication or split age).
- **They cannot give direction.** Everything is symmetric in D and R.
- **§27 agrees.** Rescaling rates per locus reproduces any three pendant lengths exactly, so three-taxon divergence alone identifies nothing.

## Is there an independent tract-scale calibration?
**1. A recombination clock (population data only): the only input independent of mutation rate.**
- **Why it works:**
  - Recombination shortens a recent replacement tract with each generation, so its length scales as roughly 1/(ρ·T).
  - With a genetic map (or LD-based ρ) and multiple individuals of the recipient species, tract-length distributions date the tract without any substitution rate.
  - Ancestral D plus reciprocal loss, or ILS, leaves only short, old tracts.
- **Where it fails:**
  - **Bacteria:** tract length there reflects the recombination machinery's own length distribution, not time.
  - **Selfing or low-recombination taxa.**
  - **No population samples or no recombination map.**
  - **Selection near the focal gene,** which distorts tract length.
  - **Fixed old tracts,** which the clock cannot date.
- None of the current cohorts has these data.

**2. Strong rate structure: a probabilistic bound, not an independent one.**
- **How it would work:**
  - Measure the spread of local, lineage-specific rate ratios across genomic windows of known vertical history.
  - That gives the probability of a locus-specific rate deviation like §27's (about 2.25× between D and R).
  - From it, derive m and M with quantified violation rates.
- **Why it is not independent:**
  - It is the same divergence data taken from other windows.
  - It assumes the focal regions are not special. HGT hotspots, regional mutational variation (GC, replication timing) and transposon density all violate that.
  - It can only lower the probability of false deep-ancestry rejections; it cannot calibrate the tract itself.

**3. More taxa: constraints, but no independence.**
- Adding sisters of the donor or recipient forces a rate-only explanation to be locus-specific and lineage-specific in several lineages at once.
- Hidden paralogy can still reproduce the discordant topology. Only age then separates the cases, and age is again rate-dependent.

## Recommendation
- The existing data contain no independent tract-scale calibration.
- **Strict analytical result:** the bounds above give conditional rejection of deep ancestry only, with no direction.
- **Stop flank-divergence calibration as a precision candidate.**
- Reopen only if a recombination clock can be applied: population sequencing of the recipient species plus a genetic map. In that case, test it first on a separately written synthetic generator, with truth taken from the event log.
