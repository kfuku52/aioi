# Experimental coalescent integration — version 2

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
Dimensions follow canonical species postorder, ordering children by their
smallest descendant label; equivalent Newick child order gives the same prior.
Average rooted topology probabilities over that prior and sum over gene roots.
One sample per species makes terminal coalescent lengths irrelevant.

Independent coalescent units need not be ultrametric: physical ages can be
ultrametric while different population sizes produce different edge units.
Search retains the existing JC branch fitting and SPR shortlist. No true
species lengths or true genealogies enter the unknown-branch score. Prior means
are separate sensitivity conditions; never choose a mean using evaluation truth.

## Stages 2 and 3: locus-history DL/DTL plus founder-conditioned MSC

Start with one ancestral locus at the species crown. Above it is an infinite
ancestral coalescent population without D/T/L. A fixed, dated, rooted species
tree supplies contemporary recipient populations and speciation times. Successful
duplication or nonreplacement transfer creates a daughter locus with one founder;
the donor/mother locus remains. Loss terminates a locus lineage. Each surviving
present species/locus contributes one sampled gene. Complete detection initially.
The single population-size scale defines each coalescent edge as elapsed time
divided by that scale. Species times, population size and D/T/L rates are fixed
inputs. A nonzero Newick root stem is explicitly unsupported.

### Exact finite reference

Enumerate histories on a stated finite time lattice, with at most one competing
locus event per step. No-event mass is exp(-total_hazard * step); event choice
mass is (1-exp(-total_hazard * step))*event_hazard/total_hazard. Events occur at
step midpoints. Speciations are exact lattice boundaries and copy each ancestral
locus into both child populations. An explicit finite event limit stops further
D/T/L after that count; this is a defined **event-stopped model**, not an exact
unbounded continuous-time birth/death/transfer likelihood. Finer lattices and
larger event limits require separate convergence checks.

### Continuous-time Monte Carlo backend

An independent native backend samples the unbounded continuous-time locus
process with exact exponential waiting times and exact speciation boundaries.
Per-copy D/T/L hazards compete; transfer chooses uniformly among all other
contemporary species populations, including populations with no surviving loci.
There is no event-count truncation. Each complete sampled history has weight 1/N.
Conditional coalescent probabilities and anonymous-label assignments are
integrated exactly within that history, giving a Rao–Blackwell Monte Carlo
likelihood approximation. All candidate genealogies share those same histories.

For at-least-one ascertainment the estimate is a ratio of sample means. Report
its delta-method standard error and the number of matching histories. These are
Monte Carlo errors at fixed parameters, not demographic/topology uncertainty.
An empty numerator estimate fails with exit 5 rather than asserting a true zero
likelihood. Any history exceeding resource limits aborts the entire calculation;
there is no sample censoring, rejection of large histories or selective
renormalization. Default maximum resources are 200,000 retained histories,
8,192 nodes or 1,024 active copies in any draw, and one million label assignments
per score. These limits are computational failures, not parts of the model.

### Shared coalescent and labelling rule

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

The finite backend supports 2..3 species, <=4 sampled genes, 1..32 steps/epoch
and <=2 locus events. The continuous backend supports 2..8 species, <=8 genes
for scoring, and 128..200,000 histories. Inference enumerates all rooted
topologies for <=4 genes; JC branches are fitted locally on [0,10], for at most
30 coordinate passes. All roots are maximized, not summed. Unsupported
scales/configurations return exit 3. A resource limit
must fail explicitly; never silently drop histories or renormalize a selected
subset. Likelihood scoring/search and simulation must expose lattice/event
limits and fixed demography. Research output is a separate partial JSON record,
not the production run schema or checkpoint/resume contract. Generic DTL+MSC,
parameter identifiability,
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
