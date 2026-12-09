# Unrestricted SPR with large R4 alignments

The unrestricted SPR sequence path uses the existing midpoint scorer
with bounded cut and site batches when there are 4,096 to 10,000
tips and at least four requested workers. It covers four-state R4
and LG+R4 with at least 128 distinct patterns. The large path
requires eta zero, a full unblocked pattern band and no explicit
memory plan. The existing scorer remains available for ineligible
scans and for a nonfinite midpoint score.

The DNA path prepares at most eight cuts and 16 patterns per site
block. The LG path uses eight patterns per site block and
reconstructs unprojected sibling partials from the original child
partials. It keeps the ordinary sequence workspace available for
rechecks and subsequent search operations. The SPR cursor,
reconciliation scorer and charged evaluation order are unchanged.

## Fixed-work inference on SHIROKANE

Each pair used the same eight physical cores with GCC 13.2 Release on
a Xeon 6966P-C. The baseline was source `5fd8d6ad` (aioi 0.1.53-dev).
Both signed simulations have 10,000 gene copies from 1,000 species.
DNA has 768 columns and protein has 256. The CLI replays used
unrestricted SPR with fixed rooting, branch optimization off,
ordinary ML fitting and a 160,000-evaluation cap. The DTLX arms ran
in the eta-zero stage. All eight runs reached the same evaluation
limit with verified outputs. Within each pair, the tree including
branches, search trace, fitted model, scientific scores and
topology candidate counts matched byte for byte or exactly as
parsed from the native records.

| Input | Model | Baseline wall s | Batch wall s | Baseline peak RSS MiB | Batch peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| B DNA | GTR+R4 DTLX | 711.57 | 299.18 | 4,114.52 | 4,131.20 |
| C DNA | GTR+R4 DTL | 660.01 | 223.41 | 2,635.20 | 2,679.25 |
| B protein | LG+R4 DTL | 854.82 | 361.82 | 3,995.53 | 4,693.25 |
| C protein | LG+R4 DTLX | 1,011.68 | 662.03 | 5,810.38 | 5,811.66 |

The DNA pairs came from job 134894032 and the protein pairs from
134897429. Each timing represents one pair. Independent final
reconciliation checks differed from the fitted score by less
than 1e-8 log units in every arm. The additional LG workspace
release trial took 356.13 and 666.88 seconds, with peaks of
7,511.57 and 4,758.05 MiB. The two memory effects differed in
direction. Release had no clear elapsed benefit in the two cases.

The ordinary adaptive searches can spend substantial time in model
fitting and local SPR before entering the optimized phase. Two
earlier 1.4-million-evaluation adaptive DNA crossovers had mixed
whole-process elapsed results. This comparison measures the effect
of performing the same unrestricted work. It does not establish
time to convergence.

## Verification of the integrated source

The delivered candidate uses the same midpoint workspaces, with
the large protein route limited to LG and the large route checked
at eta zero before each setup. The Mac fixed-work harness reaches
65,536 evaluations on the signed B and C models with fixed
substitution and DTL parameters, roots and branches. The baseline
and integrated variants matched their trees, branches, traces and
scores in both alphabets. The ordinary scorer reproduced their
final scores in a separate evaluation.

Job 134947348 repeats current and integrated DTLX on the B DNA and C
protein cases with the adaptive search, eight cores and 45-minute
search ceilings. Job 134947730 compares a pair of unrestricted
sequence-only searches per alphabet on the 10,000-tip Kew 4471
empirical panel. The benchmark record and its checksums are in
`/opt/benchmark/user/local-benchmarks/aioi-r4-spr-adoption-20261209.535MM0sq`.

The standing five-method panel is a JC DNA regression check.
It exercises the rest of inference outside the new large-R4
workspace. [Standing comparison](../five_method_comparison.md)
