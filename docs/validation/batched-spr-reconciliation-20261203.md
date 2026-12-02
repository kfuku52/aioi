# Reusing DTL messages across neighboring SPR candidates

Eight physical cores completed two GTR+R4 searches in 218.72 and 217.46 seconds, down from 249.94 and 247.15 seconds on the same allocations. The LG+R4 pairs also finished earlier. The method keeps the sequence search settings and fully scores the same scheduled SPR moves. [Individual runs, complete source delta, input hashes, matched returns and tests](batched-spr-reconciliation-20261203.json.gz)

Candidate placements that prune the same subtree share inside messages along unchanged branches. A transposed transfer solve propagates the contribution from the rest of the tree to the attachment region. A stream prepares up to 8,192 candidates and delivers scores in the original order. Interrupted or ineligible blocks use the existing search behavior.

The search enables this path for fully cached, binary four-category FreeRate searches with 4,096–10,000 gene copies, at least 511 species-tree nodes, positive transfer, eta zero, a supported undated tree solver, default inside-cache limits and at least 1,024 remaining evaluations. It skips filtered candidates, an explicit memory plan and MAD rooting. The retained inside-row estimate is capped at 384 MiB. Peak process memory in the table also includes other search structures.

## Eight physical cores on a 10,000-copy simulated family

C has 1,000 species, 768 DNA sites and 256 protein sites. Both arms used the adaptive radius-four to unrestricted SPR setting, joint DTL inference, all-root search, and independent final verification. The DNA cap was 656,000 evaluations and the protein cap was 610,000. All eight processes returned their independently verified best state at the cap, with the same scores, model, ordered tree with lengths, work and accepted-move trace in each pair. The endpoint RF distance to the generating genealogy was 74.

| Data / repeat | Host | Previous / current wall s | Previous / current CPU s | Previous / current peak GiB | Speedup |
|---|---|---:|---:|---:|---:|
| DNA / 1 | node-2fdb1 | 249.94 / 218.72 | 534.15 / 507.85 | 1.72 / 1.74 | 1.143× |
| AA / 1 | node-b4530 | 319.54 / 283.14 | 1004.51 / 967.03 | 2.50 / 2.50 | 1.129× |
| DNA / 2 | node-bc30b | 247.15 / 217.46 | 538.77 / 507.16 | 1.72 / 1.74 | 1.137× |
| AA / 2 | node-b4530 | 344.20 / 311.58 | 998.01 / 970.86 | 2.50 / 2.50 | 1.105× |

With two allocated cores and the ordered dense verifier in both arms, DNA took 332.57 / 302.57 seconds and protein took 469.34 / 438.10 seconds. Four additional shared-Mac comparisons across two simulated families and both alphabets also reproduced the scientific outputs. On that host wall times improved by 11–30%, with the individual CPU times in the archive.

## Correctness and scope

Regression checks include DL and dense fallback, positive transfer under several rate regimes, ascertainment, alternative origins, multiple worker counts, interrupted blocks, short remaining budgets and stream cursor recovery across the 8,192-candidate boundary. The 111 release/reference tests, 87 sanitizer tests and 78 GCC tests passed. All 560 common method fits reproduced the previous scientific outputs and 1,120 independent RF checks completed. [Five-method comparison](../five_method_comparison.md)

## Ordinary search policy follow-up

The additional default-policy jobs used the same limit of 1.1 million evaluations on eight allocated physical cores. The executable chose its normal worker count.

| Case | Old / new wall seconds | State |
|---|---:|---|
| A DNA | 352.36 / 354.92 | Same fitted state and work at the cap |
| C protein | — | 1/2 archived |

The complete A DNA default-policy pair showed no wall-time gain. The earlier four positive eight-core pairs used the explicitly selected adaptive SPR policy.

The remaining registered comparisons were closed at the December 3 weekly-usage stop (06:36:48 JST). Missing endpoints and interrupted processes carry no final likelihood or convergence claim.
