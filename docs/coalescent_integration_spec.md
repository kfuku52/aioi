# Experimental coalescent integration — version 1

This is an explicitly authorized research extension beyond AIOI_SPEC.md v0.3.0.
The original specification and bundle remain unchanged. These models are native
C++20 research targets, not installed production CLI features.

## Stage 1: unknown coalescent edges

Keep the rooted species topology fixed and discard all its numerical lengths.
For each internal edge, specify an exponential length prior with mean 0.1, 1 or
10 coalescent units. Six-dimensional Halton nodes (bases 2/3/5/7/11/13, indices
1..16) transformed through the exponential quantile define a **finite equal-mass
joint prior**. This finite prior is exactly normalized; it is an approximation to
continuous independent exponential priors, not an inferred demographic model.
Average rooted topology probabilities over that prior and sum over gene roots.
One sample per species makes terminal coalescent lengths irrelevant.

Independent coalescent units need not be ultrametric: physical ages can be
ultrametric while different population sizes produce different edge units.
Search retains the existing JC branch fitting and SPR shortlist. No true
species lengths or true genealogies enter the unknown-branch score. Prior means
are separate sensitivity conditions; never choose a mean using evaluation truth.

## Stages 2 and 3: finite locus-history DL/DTL plus founder-conditioned MSC

Start with one ancestral locus at the species crown. Above it is an infinite
ancestral coalescent population without D/T/L. A fixed, dated, rooted species
tree supplies contemporary recipient populations and speciation times. Successful
duplication or nonreplacement transfer creates a daughter locus with one founder;
the donor/mother locus remains. Loss terminates a locus lineage. Each surviving
present species/locus contributes one sampled gene. Complete detection initially.

Enumerate histories on a stated finite time lattice, with at most one competing
locus event per step. No-event mass is exp(-total_hazard * step); event choice
mass is (1-exp(-total_hazard * step))*event_hazard/total_hazard. Events occur at
step midpoints. Speciations are exact lattice boundaries and copy each ancestral
locus into both child populations. An explicit finite event limit stops further
D/T/L after that count; this is a defined **event-stopped model**, not an exact
unbounded continuous-time birth/death/transfer likelihood. Finer lattices and
larger event limits require separate convergence checks.

For each dated locus history, construct its population tree. Daughter edges are
marked to require no more than one ancestral sampled lineage at their birth.
Compute compatible gene-tree mass using a killed coalescent CTMC, and independently
compute the probability of all founder constraints with an unrestricted lineage-
count CTMC. Their ratio is the normalized conditional genealogy probability.
Nested daughter constraints are conditioned jointly. This is our explicit
founder-conditioned model; it is not asserted to reproduce every DLCoal/MLMSC
assumption or copy-number hemiplasy.

Sum conditional genealogy probabilities over locus histories with their event
probabilities. For anonymous within-species copies, average all labelled sample
assignments uniformly. Copy counts carry their history probability; optional
at-least-one ascertainment divides by nonextinction probability. DL is the T=0
restriction of the same model; D=T=L=0 recovers ordinary MSC. It is not a product
of a DTL score and an unrelated MSC score.

Initial limits: 2..3 species, <=4 sampled genes, <=2 locus events and finite
histories. Unsupported scales/configurations return exit 3. A resource limit
must fail explicitly; never silently drop histories or renormalize a selected
subset. Likelihood scoring/search and simulation must expose lattice/event
limits and fixed demography. Generic DTL+MSC, parameter identifiability,
unknown demographic estimation, time-integrated sequence likelihoods and
large-scale product integration remain separate unmet requirements.

## Validation gates

1. Dense-matrix independent coalescent calculations, founder normalization,
   multiple/empty samples and zero-founder-probability rejection.
2. Prior mixture normalization, invariance to discarded input lengths, and a
   frozen fresh unknown-edge comparison including sequence/known-MSC controls.
3. DL history probability sum and extinction/copy-count masses; no-D/L MSC limit;
   exhaustive gene topology sums; independent simulation.
4. T=0 equality with DL; contemporaneous transfer recipients, transfer+MSC
   histories, exhaustive topology normalization and independent simulation.
5. Full recomputation, native contract tests, sanitizers and explicit scope logs.

Model rationale: [DLCoal](https://doi.org/10.1101/gr.123901.111) introduces locus
histories and bounded coalescence; [MLMSC](https://doi.org/10.1093/sysbio/syaa084)
shows D/T/L and coalescence interact. No external GPL/AGPL implementation is
copied, translated, or linked into these native research models.
