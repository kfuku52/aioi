# Paired transfer-recipient aggregation in one downward traversal

The paired transfer-recipient workspace now completes each child row
as soon as the parent supplies its ancestor sum. Internal children
retain that sum for their own descendants. Every accepted row retains
the parent-to-child ancestor sum, subtree subtraction order and final
division. The existing positive sibling sums handle cancellation.

The GNU 13.2 Release comparisons use the signed 253-gene, 125-species
DTL simulations with 768 DNA or 256 amino-acid columns. Both arms fit
DTLX with η fixed at 0.2, eight pinned physical EPYC 9654 cores, all
eligible roots and adaptive SPR. Both pairs stopped normally before
their 1,700,000-evaluation ceiling. Within each pair the joint and
component scores, model, rooted tree with branch lengths, trace, RF,
evaluation count and paired recipient call count agreed exactly.

| Model | Job | Work | Whole wall s | Process CPU s | Recipient phase s | Peak RSS MiB | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135198059 | 1,423,909 | 413.89 → 373.30 | 1312.37 → 1157.51 | 428.31 → 302.12 | 394.82 → 384.02 | 22 |
| LG+R4 | 135198061 | 1,584,555 | 580.98 → 564.13 | 1533.44 → 1422.71 | 503.85 → 379.62 | 497.14 → 495.09 | 24 |

The joint log-likelihoods were −118,513.84082530596 and
−77,872.41923485193. The recipient phase includes timings from several
workers. Other activity averaged 1.88 → 1.72 and 2.92 → 3.03 equivalent
pinned cores. The DNA pair ran baseline first and the LG pair ran
candidate first.

With η fitted automatically, the 253-copy DNA pair (135202419)
stopped normally after 4,115,932 evaluations in both arms. It returned
the same objective −118,486.93821461417, model, branch-labelled tree,
trace and unrooted RF 18 to truth. Wall was 823.40 → 789.92 seconds,
process CPU was 3035.98 → 2804.58 seconds and the recipient phase was
1033.39 → 731.65 aggregate seconds. Peak RSS was 499.49 → 499.57 MiB
and other pinned-core activity was 1.77 → 1.59. This pair ran candidate
first. The matched LG+R4 fitted-η pair (135202424) ran baseline first
and stopped normally after 4,317,117 evaluations per arm. Both arms
returned objective −77,830.2756472904 and RF 18, with the same model,
branch-labelled tree and trace. Wall was 1147.95 → 1078.29 seconds,
CPU was 4166.91 → 3803.48 seconds and the recipient phase was
1361.83 → 978.70 aggregate seconds. Peak RSS was 602.67 → 604.74 MiB
and other pinned-core activity was 2.13 → 2.20.

The integrated path passed the GNU paired-recipient and tree-transfer
tests, both focused sanitizer tests, and 111 macOS Release/reference
tests. The paired oracle checks all returned bits and the number of
cancellation decisions, including identical operands, zero rows and
tiny inputs. The 560-row standing comparison agreed with the preceding
scientific outputs. [Standing verification](../five_method_comparison.md)

The integrated 10,000-copy LG+R4/DTL control (135202834) reached
479,001 evaluations in both arms with exact results, RF 120 to the
generating tree and 87,794 paired recipient calls. Whole wall was
129.38 → 113.96 seconds, recipient time was 5.83 → 4.52 seconds and
peak RSS was 1725.30 → 1705.57 MiB. Other pinned-core activity was
1.90 → 1.51 cores.

The registered commands, signed inputs, cores, timings, sealed output
archives and audit records are under
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
