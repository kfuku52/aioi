# GTR and LG starting values in DTLX inference

## Registered comparison

[The suite](suite.json) freezes 26 alignment/model combinations, input
SHA-256 hashes, search ceilings and order for `96b6443d` (0.1.57-dev).
Each task runs all three starts sequentially on the same eight physical
cores with one executable. Input alignments remain in the study workspace.

| Data | Tips | Sites DNA / AA | Cases | Root search | Ceiling per start |
| --- | ---: | --- | ---: | --- | ---: |
| DTL + ILS simulation | 247 | 768 / 256 | 2 | All | 6,800 s |
| DTL simulation | 253 | 768 / 256 | 2 | All | 6,800 s |
| Triphyophyllum/Ancistrocladus 24-species OrthoFinder project, 10 OGs | 400–600 | 1,389–2,889 / 463–963 | 20 | All | 21,600 s |
| Simulation B, 1,000 species | 10,000 | 768 / 256 | 2 | Fixed | 86,400 s |

IQ-TREE 3 fits GTR+R4 or LG+R4 on the supplied topology with `-te`.
All aioi starts share the original tree and branch lengths. Only the
initial substitution parameters can differ. The ordinary run uses
no input model. The direct run takes the IQ-TREE estimates. The screen
run tests both starts with two spread adjustments per start. Each run
fits DTLX with automatic η, branch optimization, adaptive radius-four
SPR expansion, SPR batching and positive-start NNI batching. The two
large cases use a fixed root and no secondary sequence seed. The other
cases use all-edge rooting and a screened sequence seed.

Report whole-process wall time, peak RSS, cumulative sequence parameter
fit time, final sequence, reconciliation and joint log likelihood and
unrooted RF. RF to truth measures simulation error. On the real OGs,
RF to the ordinary run measures change in topology only. Report IQ-TREE
wall time separately and add it for comparisons where the donor must be
computed. The fixed-tree donor allows an isolated test of parameter
transfer. Its time excludes IQ-TREE topology search.

Always retain failed, timed-out and budget-limited runs. Compare
ordinary stops separately from partial runs. One triplet per condition
does not measure timing variance. A screen win on the initial tree
does not establish a better final likelihood.

## Reproduction and verification

The Linux SGE driver [measure.py](measure.py) takes the study directory
and build job ID. Run it in a fresh scratch directory with the registered
`data/<dataset>` files, `runtime/base`, `runtime/lib`, `runtime/source.commit`
and `audit-extra/iqtree/bin/iqtree3_intel`. It uses DendroPy, GNU time,
timeout and the scheduler's binding. Set `AIOI_REQUIRE_PLACEMENT=1`
and `OMP_TOOL=disabled`. The latter avoids a [known IQ-TREE startup
stall](../../docs/validation/large-freerate-workers-20261202.md) on this
cluster.
The study directory contains `suite.json` and a writable `results/`.
Every receipt records the command lines, executable and input hashes,
core assignment, outcomes and archive inventory.

Use Python 3.10+ with DendroPy and NWKIT to verify a finished task,
passing the separate reference binary and GeneGalleon helper.

```sh
python benchmarks/model_transfer/verify.py results/JOB.TASK.json data \
  /path/to/previous/bin/aioi /path/to/workflow/support/sequence_model_start.py
```

The verifier checks the IQ-TREE model against GeneGalleon's conversion,
recomputes RF and replays each fitted tree with all sequence and DTLX
parameters fixed. It requires absolute differences below 1e-6 for each
likelihood. The screen's `selected` field identifies the winning start,
and `model_fit_s` includes every sequence parameter fit in the search.

## Local handoff validation on December 15, 2026

The actual GeneGalleon helper from `a8f9fcd6` and NWKIT parser from
`c7e47eb` translated 12 IQ-TREE 3.1.4 reports and 11 GeneRax 2.1.3
checkpoint series. Aioi completed all 23 available fixed-tree ML fits.
The separate GeneRax GTR+F+R5 run had aborted upstream without a
checkpoint. It contributes no result.

| Model in upstream run | IQ-TREE / GeneRax inputs | Positive exports | Zero-rate outcomes |
| --- | ---: | ---: | ---: |
| GTR+G4, GTR+G6 | 2 / 2 | 4 | 0 |
| LG+G4, LG+G5 | 2 / 2 | 4 | 0 |
| GTR+R4 | 1 / 1 | 2 | 0 |
| LG+R4 | 2 / 2 | 2 | 2 |
| GTR+R5, GTR+R6, GTR+F+R5 | 3 / 2 | 0 | 5 |
| LG+R5, LG+R6 | 2 / 2 | 4 | 0 |

The [handoff ledger](interop.tsv) includes donor digests and each starting line.
NWKIT recovered all 16 exported estimates at full precision. IQ-TREE
2.4.0 accepted each with `-optfromgiven` on the original topology.
The free parameter count matched the original unconstrained model in
all 16 refits.
For seven boundary estimates aioi retained the exact zero in the run
record and withheld the incompatible transfer file. GeneRax was tested
as an input producer only.

A separate eight-thread local smoke test used IQ-TREE 2.4.0 donors on
247, 253 and 502 tips with both models and all three starts. Each search
had a 200-evaluation ceiling. All 18 reached the budget (199–200 evaluations).
Replaying each final tree with the pre-change binary from `15663411`
gave a maximum absolute log-likelihood difference of 5.83e-11 or less.
The screen chose the ordinary start on the 253-tip protein input and
the external start on the other five. The updated run schema validated
these 18 records and the 23 fixed-tree fits.

## SHIROKANE launch on December 15, 2026

Build 135938176 passed all 79 native tests. Its archive was checked
against the native source digests for the recorded commit. The
initial four simulation tasks (135938422 and 135938601) and two
preflight tasks (135938922) stopped during IQ-TREE startup before
any aioi run. Their receipts are retained separately from the
comparison. The corrected environment was applied to all tasks.

| Array job | Tasks | Inputs | Starts planned |
| --- | --- | --- | ---: |
| 135939315 | 1–4 | 247 and 253 tips, both alphabets | 12 |
| 135938605 | 5–24 | 10 OGs, both alphabets | 60 |
| 135938606 | 25–26 | Simulation B, both alphabets | 6 |

Preflight 135939313 ran tasks 1 and 2 separately with two cores and
200 evaluations per arm. All six reached the evaluation limit. Both
donor lines matched GeneGalleon. Independent verification of the six
trees reproduced RF and the fitted scores to within 5.83e-11.
These partial runs are excluded from the 78 planned measurements.
