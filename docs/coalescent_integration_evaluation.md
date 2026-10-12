# Unknown coalescent branches, DL+MSC and DTL+MSC

The three authorized research stages now have native implementations and
numerical validation. Unknown-branch MSC is sensitive to its prior. DL+MSC and
DTL+MSC have a normalized locus-history/founder-coalescent model, with an exact
finite reference and a continuous-time Monte Carlo backend. These are research
targets; this does not complete the production specification or establish
superiority over DTLX.

## 1. Evaluation without known coalescent branches

All numerical species lengths are discarded. The rooted species topology stays
fixed. A 16-point, equal-weight Halton joint prior supplies internal coalescent
lengths through exponential quantiles. Means 0.1, 1 and 10 were declared before
generation and evaluated separately. This integrates a **finite branch prior**;
it does not estimate population sizes or demographic history. It approximates
continuous independent exponential priors, whose quadrature convergence has
not been established. Terminal lengths do not affect single-copy topology
probabilities. Gene roots are summed; JC substitution branches are fitted.

Seed2026101501 generates 48 fresh msprime genealogies: 24 each at four/eight
species, balanced/ladder shapes, internal intervals .05/.5/2, four draws per
cell. Two alignment lengths and two starts give 192 inputs. All five methods
complete their **960/960 executions** within the fixed budget. Known-edge MSC
and the matched sequence control use the preserved prior binary. Unknown-edge
MSC receives a topology-only species file.

Mean normalized unrooted RF, lower is better:

| Species | Sites | Sequence | Known edges | Prior .1 | Prior 1 | Prior 10 |
|---|---:|---:|---:|---:|---:|---:|
| 4 | 100 | .0833 | .0417 | .0417 | .0833 | .1667 |
| 4 | 500 | .0000 | .0000 | .0000 | .0000 | .0000 |
| 8 | 100 | .3000 | .2042 | .2417 | .2333 | .2917 |
| 8 | 500 | .0958 | .0792 | .1000 | .0875 | .1417 |

At eight species/100 sites, prior mean1 changes RF by -.0667; its pooled paired
genealogy bootstrap 95% interval is **[-.1625,.0292]**. Mean.1 changes RF by
-.0583, interval[-.1042,-.0125]. The latter sampled improvement is specific to
that prior and condition, and is not a reason to select it using the evaluation
truth. At 500 sites, prior mean1 changes RF by -.0083, interval[-.1042,.0625];
all unknown-prior intervals include zero. Starts are averaged within each
genealogy, rather than treated as independent replicates.

![Prior sensitivity, paired pooled 95% genealogy intervals](figures/msc-unknown-prior-sensitivity.png)

Independent dense matrices check 108 rooted prior scores, maximum log error
2.31e-13. All 960 objective/budget/trace records pass. Reintroducing the true
input lengths leaves scores and root weights unchanged. A subsequent canonical
species-postorder convention removes sensitivity to Newick child order, and
the native contract tests equivalent serializations. All 48 study families
already used that order, so every archived prior vector remains unchanged.

Evidence: [protocol](validation/msc-unknown-protocol.json),
[summary](validation/msc-unknown-summary.json),
[verification](validation/msc-unknown-verification.json). Raw inputs and outputs
remain under `benchmarks/results/msc-unknown-branches/`. The frozen source is
Git2ebec1f and its executable is preserved. Historical protocols are checked
against their source version, not rewritten to match newer CMake files.

## 2. Shared locus-history/coalescent model

A single ancestral locus begins at the species crown. Duplication or
nonreplacement transfer creates a founded daughter locus; the mother remains.
Loss removes a locus. Speciation copies every surviving locus into each child
population. Each surviving present locus contributes one sampled gene.
Transfers choose among other contemporary species populations, including ones
whose loci have been lost. A rooted, ultrametric species tree supplies fixed
event times. The supplied population-size scale converts elapsed time to
coalescent units. D/T/L rates and that scale are fixed.

For each locus history H, the native coalescent CTMC computes compatible gene
topology mass. Daughter birth requires at most one ancestral sampled lineage in
that daughter. An independent unrestricted lineage-count CTMC computes the
probability of **all** founder constraints, including nested constraints.
Dividing the compatible mass by this probability gives a normalized genealogy
distribution conditional on H. An infinite ancestral coalescent completes the
tree above the crown. Nonzero root stems are unsupported.

With n the observed counts and pi a within-species copy-label assignment:

```text
P(G,n) = integral over H:
  1[count(H)=n] × average_pi P_MSC(G | population(H,pi), all founder constraints)
  dP_DTL(H)
```

Optional at-least-one ascertainment divides by P(total present copies>0).
Copy-count mass is retained. Uniform label averaging uses the product of
within-species factorials. The objective adds this log probability to JC
sequence likelihood with separately fitted substitution branches. It does not
integrate coalescent gene times jointly with the sequence likelihood. This is
our explicit founded-locus model, with immediate successful locus fixation;
copy-number hemiplasy is excluded. It is not asserted to reproduce all
DLCoal/MLMSC assumptions. See the [versioned model](coalescent_integration_spec.md).

The finite reference exactly sums an event-stopped lattice: one competing event
per step at its midpoint, with an explicit maximum of two events. It is a
different finite model, not a silent truncation of the continuous process.
The continuous backend samples full exponential D/T/L histories, with exact
speciation boundaries and **no event-count cap**. It integrates genealogies and
labels within each history and reports a Monte Carlo standard error. All gene
topologies use the same sampled histories. Rare or unrepresented count/topology
events fail with exit5; a zero estimate is not called a true zero likelihood.
Resource overflow aborts the entire calculation without censoring any draw.

## 3. DL, then DTL validation

The coalescent engine matches an independent SciPy dense-matrix/exhaustive
oracle on 51 genealogies, including multiple alleles, nonultrametric coalescent
units, nested founders and empty mother populations: maximum probability error
4.44e-16. Zero-probability founder conditioning is explicitly rejected.

For each finite DL/DTL model, 56 enumerated gene topologies normalize to the
independent copy-count Markov distribution and at-least-one probability.
Maximum absolute discrepancies are 2.78e-17 (DL) and 6.94e-17 (DTL).
No-D/T/L recovers analytic three-species MSC. T=0 agrees with DL, including
identical continuous histories at the same seed. Transfer-only three-copy
histories have conditional expected T=1; transfer plus loss can repopulate
an emptied population. Pure-loss lattice error decreases from .02324 to .01133
to .00559 at 4/8/16 steps.

The continuous pure-birth model matches independent geometric count laws in
32,768 draws (maximum bin discrepancy2.36 standard deviations). Histories with
more than three copies occur, confirming absence of the finite event cap.
Pure loss matches its analytic survival/extinction law and reported sampling
error. Three-gene topology sums equal empirical copy-count mass.

A separately written Python simulator uses competing D/T/L clocks and dense
conditional genealogy sampling. Four prespecified DL/DTL × two/three-species
cells each contain **20,000 independent histories**, compared with 32,768 native
history draws per cell. All copy-count bins and selected joint topology
probabilities pass the six-combined-standard-error threshold; maximum count
discrepancy3.36, topology discrepancy1.43. This includes transfer before and
after the three-species split, where the recipient set changes.

Twelve generated JC alignments run through native inference and independent
score replay. Maximum independent sequence log-likelihood difference is
2.27e-13; objectives, final reconciliation scores, monotone traces and input
hashes pass. These triplets are inference/score smoke tests, not an accuracy
benchmark. Separate four-gene DL/DTL examples and a native contract enumerate
all 15 rooted topologies.

Evidence: [coalescent oracle](validation/coalescent-dense.json),
[DL finite](validation/dlmsc-verification.json),
[DTL finite](validation/dtlmsc-verification.json),
[DL continuous](validation/dlmsc-mc.json),
[DTL continuous](validation/dtlmsc-mc.json),
[independent simulation protocol](validation/locus-joint-protocol.json),
[simulation and inference results](validation/locus-joint-summary.json).
The frozen full source/binary/library checks and result manifest pass; bulk
files remain under `benchmarks/results/locus-joint-verified/`.
Preliminary generator/validator development attempts are retained separately
under `.validation/`, including a sparse-bin variance-estimator correction.

## Build, run and current limits

```sh
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build-research --parallel
ctest --test-dir build-research --output-on-failure
mkdir -p results
build-research/aioi_locus_msc infer examples/coalescent/species.nwk \
  DTLMSC_MC 0.25 0.2 0.2 0.5 8192 7 \
  examples/coalescent/mapping.tsv examples/coalescent/alignment.fasta \
  results/example-dtl at-least-one
```

`DLMSC_MC` requires T=0. Controls are samples/seed. `DLMSC` and `DTLMSC` select
the exact finite reference, where controls are steps-per-epoch/event-cap.
`probabilities` uses the same parameters, replacing the alignment/prefix by a
two-column candidate TSV (`id<TAB>rooted Newick`). It prints model metadata
and scores with copy-count mass, matching histories, conditional event means
and Monte Carlo errors. Inference writes `.gene_tree.nwk` and `.run.json`,
protects existing outputs, and records D/T/L, population size, ascertainment
and input SHA-256 hashes. Its research JSON is separate from the production
run schema; no production completion/checkpoint/resume contract is claimed.

The finite model supports 2..3 species and <=4 genes. Continuous scoring supports
2..8 species and <=8 genes, subject to explicit resource limits; inference
enumerates <=4 genes. JC branch fitting is bounded local optimization, not a
global continuous optimum. Initial end-to-end stochastic validation covers
2..3 species/three genes; four-gene inference and finite normalization also
pass. Large-scale and maximum permitted coalescent-copy cases remain unverified.

Local release/reference CTest passes **18/18**; final ASan/UBSan native CTest
passes **12/12**. See `validation/locus-msc-reference-ctest.log` and
`validation/locus-msc-sanitize-final-ctest.log`. Native sanitizer configure does
not search for Python. A new DTL+MSC score runs with an empty environment and
unavailable PATH; link inspection confirms no Python/Rust/nwkit dependency.
Python numerical oracles are enabled only by `AIOI_ENABLE_REFERENCE_TESTS`;
optional study dependencies are in `reference/requirements-coalescent-dev.txt`.

Reproduce independent stochastic validation in a development environment with
NumPy/SciPy:

```sh
python benchmarks/generax/locus_joint_study.py \
  --executable build-research/aioi_locus_msc \
  --output new-joint-validation --draws 20000
python benchmarks/generax/coalescent_integrity.py
```

Original bundle21/21 and ZIP22/22 byte checks pass. Archived expanded/unknown
studies preserve 32/8 source hashes, 6/4 binaries, and 51,370/530 input/result
hash entries. [Integrity record](validation/coalescent-integrity.json).
The [final audit](validation/coalescent-final-audit.json) verifies 35 current
joint-model source files, three native libraries and154 result files; both
four-gene examples independently match JC likelihood within1.42e-14.
No external GPL/AGPL code is copied/translated/linked into the native model;
no publication, remote creation or push occurred.

Unknown demography inside DL/DTL+MSC, rate estimation/identifiability, incomplete
detection, replacement transfer, copy-number hemiplasy, gene-time/sequence
integration, larger searches and fair accuracy comparisons against DTL/DTLX
remain open. The unknown-branch prior experiment alone does not validate
unknown-demography joint DL/DTL inference or justify changing the production
default model.
