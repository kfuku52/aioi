# Profiling DTLX roots on smaller species trees

## Scope

Apply the existing [nine-point η bound](auto-eta-root-envelope-20261211.md)
to eligible positive-transfer scans with 31–62 species-tree nodes.
The four-worker ceiling and contraction check below 0.8 remain in
force. No probability cutoff or approximate likelihood is used for
acceptance. The screen compares an upper bound with a feasible score
and keeps the one-log-unit margin. Competitive roots still use the
original profile and cursor order. The search charges nine additional
evaluations for each screened root position, including any that
require subsequent full trials. Different evaluation indices or a
different endpoint near a budget limit are possible.

The control is aioi 0.1.57-dev at `00554354`. A regression test on
24 species compares full scans to a serial reference for the root,
fitted η and objective. It also exercises short allowances, zero
transfer and the fallback for an incomplete batch.

## Replay from fitted trees

Two empirical Triphyophyllum orthogroups have 24 species. OG0000068
has 400 gene copies and 1,389 nucleotide sites. OG0000042 has 502 and
1,503. The corresponding saved starts were the grouped SPR,
positive-start NNI results from 135799027.11 and 135798535.1.
For each input we supplied its rooted tree, branch lengths, D/T/L
parameters, nucleotide frequencies, exchangeabilities and FreeRate
rates and weights. We estimated η automatically, with branch fitting
off to isolate the root workload. Both installed AppleClang 21
Release executables used eight threads on the same Apple M2 Max.

```sh
aioi infer --species-tree species.nwk --gene-tree fitted.nwk --mapping mapping.tsv \
  --alignment alignment.fa --datatype dna --model GTR+R4 --reconciliation DTLX \
  --parameter-mode ml --x-rate auto --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves nni --nni-batching off \
  --branch-optimization off --sequence-seed off --max-evaluations 5000000 \
  --max-rounds 6 --max-wall-seconds 900 --dtl-parameters dtl.json \
  --frequencies "$frequencies" --exchangeabilities "$exchangeabilities" \
  --free-rate-rates "$rates" --free-rate-weights "$weights" \
  --profile-timing timing.json --progress-log progress.jsonl --progress-interval 10 --prefix aioi
```

The [run table](small-species-eta-20261215.tsv) includes both execution
orders and the initial one-round controls. Wall and CPU are process
seconds, and memory is maximum process RSS in MiB.

| Copies and order | Wall s | CPU s | Peak MiB | Root time s | Charged evaluations | Skipped profiles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 400, candidate first | 31.93 → 19.55 | 75.66 → 26.88 | 1199 → 1070 | 13.49 → 1.22 | 51,134 → 37,507 | 2,256 |
| 400, control first | 33.40 → 20.82 | 78.00 → 28.32 | 1243 → 1072 | 13.78 → 1.22 | 51,134 → 37,507 | 2,256 |
| 502, candidate first | 29.96 → 29.17 | 40.21 → 39.23 | 1465 → 1459 | 1.52 → 1.52 | 56,727 → 56,727 | 0 |

All four six-round 400-copy runs stopped with no improving tested
move. The mean elapsed time fell by 38.2%. Each screened run sampled
21,519 scores over 2,391 positions and avoided full profiles on
94.4% of them. The fitted joint log likelihood was −75570.14673022,
η was 0.12827183, and RF was 2 to the supplied fitted start. This
measures a restart with NNI. It does not establish a 38.2% reduction
in a complete SPR analysis.

Both six-round 502-copy runs stopped at the positive-start round cap
with joint log likelihood −154238.98003272 and η zero. The screen
was inactive. The four one-round controls also stopped at their caps,
with no screened roots. The one-round 400-copy test used more peak
RSS in the candidate, 618 → 1035 MiB. These six partial results
provide no evidence of a speedup. No run failed or timed out.

Across all five pairs, fitted parameters, rooted trees with lengths,
scores and ordered trace entries excluding evaluation indices
matched. Pairwise unrooted RF was zero. These empirical datasets
have no known true tree. A separate fixed-parameter replay with
`26e6209a` reproduced each score component within 2 × 10⁻¹¹.

## Full SPR searches from panel starting trees

Shirokane job 135889100.11 ran both builds on the same eight pinned
Xeon 6966P-C cores on node-732cd, control first. We used GCC 13.2 Release
build 135889098, the original alignment, species tree, mapping and
gene tree, and the [adaptive SPR command](dna-search-20261214.md#design).
The safety limits were 21,600 seconds, 10¹² evaluations and 100,000
rounds per run. Each arm refitted branches and model parameters.

| OG0000068 | Wall s | CPU s | Max RSS MiB | Other cores | Root s | Root η evaluations | Total evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 319.75 | 911.63 | 761.30 | 1.73 | 43.79 | 99,572 | 5,965,769 |
| Screen | 285.15 | 772.09 | 758.54 | 1.73 | 10.70 | 63,050 | 5,929,247 |

Both searches reached ordinary stopping after 50 rounds. The screen
charged 57,384 samples and skipped 6,016 full profiles. Wall time
fell by 10.8% and CPU time by 15.3%. Competing core equivalents were
measured from other work on the assigned logical CPUs. This is one
sequential pair on one empirical family.

The joint log likelihood was −75570.1467386301 at η 0.1282663512.
Both likelihood terms, fitted parameters and rooted tree with lengths
matched exactly. Only charged evaluation indices differed in the
ordered trace. Between-build RF was zero and RF to the original
starting tree was 344. We checked the input hashes, archive and
member digests, leaf sets, RF and fixed-parameter scores independently.
The maximum absolute replay error was below 3 × 10⁻¹¹.

Job 135889100.9 repeated the same protocol on node-700f1 with OG0000057
(431 copies, 2,094 DNA sites). Both runs reached the ordinary continuous
gain stop at 55 rounds. Neither sampled any bounds. The fitted transfer
rate was zero at the endpoint. Wall time was 468.32 → 469.98 s, CPU
895.25 → 904.29 s, peak RSS 715.02 → 740.32 MiB, root scoring
83.10 → 83.27 s and competing activity 2.56 → 2.84 core equivalents.
There is no measured speedup on this input. Both performed 7,958,166
evaluations and returned joint log likelihood −97633.30633342582,
identical parameters, tree with lengths and raw trace. Between-build
RF was zero and RF to the panel start was 274. The separate replay
agreed within 2 × 10⁻¹¹.

All 4/4 full searches in these two pairs completed without a failure
or timeout. The separate 502-copy DNA and protein full searches
finished later and are reported in the
[follow-up](wide-roots-20261215.md#previous-screen-on-the-same-family).

All 111 Apple Release tests and 78 Linux Release tests passed.
The installed Mac build passed the [standing audit](../five_method_comparison.md)
with 560/560 verified results.
