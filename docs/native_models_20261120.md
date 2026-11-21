# Native UNREST, NQ.PFAM and codon likelihoods

DNA UNREST reproduced IQ-TREE's highest-scoring root in every one of 660
simulated families. Reconciliation plus UNREST recovered the true root in
499 families. The default three-cycle model recovered it in 503. On the 120
families generated under general UNREST, the corresponding counts were 97 and
94. This supports offering UNREST as an option while retaining the three-cycle
default. Protein and codon experiments below test numerical correctness and
CLI integration. They do not estimate accuracy on a protein or codon cohort.

![Correct joint roots and measured wall time](validation/native-models-20261120/root-models.png)

[Native UNREST versus native three-cycle wall time after optimization](native_root_speed_20261120.md).

## Selecting the model

Add these flags to the ordinary single-family input command for a compatible
constant undated DL, DLX, DTL or DTLX reconciliation.

| Input | Example flags | What changes |
|---|---|---|
| Nucleotides | `--datatype dna --model GTR --root-model unrest --root-evidence joint` | Profile 11 directional rate ratios independently at each root of the final unrooted tree. |
| Proteins | `--datatype aa --model LG --root-model nq.pfam --root-evidence joint` | Score each midpoint with the fixed empirical directional protein matrix. |
| Coding DNA | `--datatype codon --model GY94+F3X4+G4` or `--datatype codon --model MG94+F1X4` | Use a 61-state codon process throughout sequence likelihood evaluation, tree search and branch fitting. |

Use `--root-evidence sequence` to rank root splits by sequence alone. With
`joint`, the log root score includes the reconciliation likelihood. Primary
tree search uses the selected ordinary substitution model and, when eligible,
the existing terminal DNA circulation NNI. Only the root report and explicitly
selected mixed-root event evidence use the new directional scores. Read the
split with maximum `root_support.roots[].weight` for the preferred root.
The final-tree comparison fixes edge lengths and places each root at the edge
midpoint. In this November 20 benchmark the directional root models required constant rates.
The subsequent [rate-mixture study](rate_mixture_roots_20261121.md) extends final root
scoring to DNA and protein site-rate mixtures and adds a synonymous codon cycle. The original codon models
are reversible and support ordinary reconciliation-based root search.
[Parameter definitions, frequency conventions and sources](substitution_models.md).

## Matched DNA root profiles

The original 540-family panel contains 108 families each under reversibility,
three different circulation histories, and a GC shift. The separate general
UNREST panel contains 120 families. The unrooted NJ starting tree and branch
lengths, alignment, root midpoints and rootwise DTLX reconciliation scores were
identical for both implementations. Every input and the archived IQ-TREE
result was matched by checksum and every split was checked. Both arms used
one CPU thread per family and a 180-second family ceiling. Accuracy uses all
families and gives tied best roots equal fractional credit within 1e−6 nat.

| Panel | Families | Correct, sequence only, aioi / IQ-TREE UNREST | Correct, joint, aioi / IQ-TREE UNREST | Correct, joint, aioi three-cycle |
|---|---:|---:|---:|---:|
| Original five conditions | 540 | 238 / 238 | 402 / 402 | 409 |
| General UNREST | 120 | 63 / 63 | 97 / 97 | 94 |
| All | 660 | 301 / 301 | 499 / 499 | 503 |

The set of top splits agreed exactly for both rankings on all 660 families.
Across 20,362 candidate midpoints the median native minus IQ-TREE profile
log likelihood was +0.0000123 nat, with range −0.000000012 to +0.02294.
One native fit retained a projected gradient above 1e−4 (maximum 0.0094).
These are bounded, family-local fits from an equal-rates start. The weights
do not integrate over rate, root-position or topology uncertainty.

Median wall time per family was 0.083 s for native UNREST and 2.423 s for the
archived IQ-TREE workflow. Median CPU time was 0.078 s and 2.278 s, and median
peak process RSS was 6.40 MiB and 11.28 MiB, respectively. The native program
profiles every edge in one process. The measured IQ-TREE workflow started a
process for each root, then computed reconciliation separately. These times
include the respective startup and I/O costs and were collected on separate runs.
The linear-time-axis boxplot shows 1.5-IQR whiskers, with individual observations
and fliers hidden. Statistics include every family.

## Protein and codon checks

* Fixed NQ.PFAM agreed with IQ-TREE 3.1.4 to 4.6e−11 nat on all seven roots
  of the five-tip fixture. Independent SciPy exponentiation/pruning, including
  ambiguous observations, agreed to 7.2e−15 nat. Re-evaluating the protein
  topology returned by `infer` reproduced all seven root likelihoods.
* SciPy pruning also reproduced all seven DNA likelihoods at the reported
  UNREST rate matrices to 5.7e−14 nat. Reprofiling after reading the Newick
  emitted by DNA `infer` agreed to 2.4e−8 nat.
* All five combinations of GY94/MG94 and F1X4/F3X4/F61 were checked against
  independently constructed generators, stationary frequencies and likelihoods.
  Maximum sequence log likelihood difference was 9.0e−12 nat using Gamma plus
  invariant sites, nonuniform compositions, ambiguous codons and gaps.
  GY94+F61 is supported. MG94 uses F1X4 or F3X4.
* With five tips and twelve codons, full ML search estimated κ and ω for
  GY94+F3X4 and MG94+F1X4. Replaying the two returned trees with their reported
  parameter values reproduced both scores. Fixed-rate codon tree search and
  traceback completed with DL, DLX, DTL and DTLX. This fixture is too small
  to establish the accuracy of inferred ω or any gain in event recovery.
* Codon input currently uses the standard genetic code. The CLI estimates
  compositions from unambiguous observations or accepts supplied frequencies.
  Branches and κ/ω are optimized in ML mode. The composition is held fixed.

[Design](../benchmarks/native_models_20261120/design.md) ·
[Root profile summary](validation/native-models-20261120/summary.json) ·
[IQ-TREE and inference checks](validation/native-models-20261120/qualification.json) ·
[Original IQ-TREE comparison](unrest_root_20261120.md).

## Regression and reproducibility

The release build passed 82 native tests and 105 tests with mathematical
references enabled. The separate ASan/UBSan build passed all 82 native tests.
The standing five-method suite ran fresh on 112 inputs (20 underlying
families), with one thread, 60 s wall ceilings and 500,000 evaluations for
aioi. All 560 runs succeeded. Trees, objectives and accuracy metrics matched
the earlier build on all 560 rows. All 336 aioi rows also matched in fitted
parameters, evaluation count and stopping reason. The opt-in UNREST study
and this ordinary-model regression answer different questions.
[Verification](validation/native-models-20261120/checks.json) ·
[Independent pruning](validation/native-models-20261120/independent-pruning.json) ·
[Standing suite](validation/native-models-20261120/standing-verification.json).
