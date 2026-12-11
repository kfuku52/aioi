# Batched topology scoring with fixed FreeRate parameters and branches

Large tree searches with branch optimization disabled can use the existing
four-category batched topology scorer when the FreeRate parameters are
already fixed. The scorer uses the original candidate order and existing
checks of promising placements. The existing binary-tree, full-pattern,
memory and reconciliation requirements still govern eligibility. The
change enables batched scoring for the fixed-parameter mode.

## Shirokane fixed-work CLI comparison

Both arms pinned the same eight physical cores and used the same starting
tree, FreeRate model and fixed branches. Each returned a verified endpoint
at 40,000 evaluations. The X1 channel was inactive. Both Simulation B
trees retained RF 118 to the simulated reference. The Kew results had
paired RF zero. The trees, traces, full likelihood components and fixed
state matched within each pair.

| Job | 10,000-tip input | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135267730 | Simulation B GTR+R4, 768 nt, installed change | 554.74 → 45.78 | 561.06 → 78.09 | 2181.00 → 2606.69 |
| 135267363 | Simulation B LG+R4, 256 aa, prototype | 483.08 → 97.89 | 492.07 → 133.28 | 3558.38 → 4534.62 |
| 135267731 | Simulation B LG+R4, 256 aa, installed change | 1498.09 → 292.82 | 508.20 → 130.91 | 3558.19 → 4534.56 |
| 135267364 | Kew 4.0 locus 4471 LG+R4, 472 aa, prototype | 657.47 → 179.82 | 656.28 → 179.18 | 6169.94 → 6906.56 |
| 135269010 | Kew 4.0 locus 4471 LG+R4, 472 aa, installed change | 740.66 → 180.75 | 740.10 → 180.06 | 6170.06 → 6906.50 |

Competing activity on the pinned cores was approximately 5.2 core
equivalents in both arms of 135267731. The installed Kew repeat ran
candidate-first, with competing activity of 0.21 and 1.27 equivalent
cores in the candidate and baseline. Other pairs stayed below 0.2.
The table covers fixed branches and parameters at matched work. The
4,096-tip, 128-nt NNI-only comparison is job 135267389.

## Ordinary stop on a smaller NNI-only input

The registered Simulation B subset has 4,096 tips and 128 nucleotide
columns. Both arms used the same fixed GTR+R4 and DTL parameters and a
3,500-second search ceiling. The baseline reached the wall ceiling.
The batch-scoring arm reached its ordinary `no-improving-tested-move`
stop after 284 rounds. The table reports both verified endpoints.

| Arm | Stop | Evaluations | Joint log-likelihood | RF to truth | Process wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Prior scorer | Wall ceiling | 628316 | −277515.7780155256 | 236 | 3508.35 | 328.19 |
| Batched scorer | Ordinary stop | 2325393 | −277323.79131865845 | 604 | 1560.17 | 396.88 |

The batch-scoring arm returned a higher likelihood and a greater RF after
substantially more search work. At the baseline's 628,316 evaluations,
the installed batch scorer (135269951) reproduced the tree, ordered trace,
full likelihood and RF 236 exactly in 598.72 seconds, with 398.06 MiB peak
RSS. It ran on a separate Shirokane allocation with about 0.91 competing
core equivalents, versus 0.09 in the original baseline.

The extended baseline in job 135269950 used the same binary and the
same eight pinned physical cores on pca18. It reached the ordinary
stop after 284 rounds and 2,325,393 evaluations. The extended baseline
and the batched arm in 135267389 had identical verified scores,
models, rooted trees with branch lengths and ordered traces.
This includes RF 604 to simulation truth and RF zero between the
two trees. The longer search from the shared starting point reached
a higher likelihood with more splits differing from simulation truth.

| Metric at ordinary stop | Prior scorer (135269950) | Batched scorer (135267389) | Installed repeat (135278973) |
| --- | ---: | ---: | ---: |
| Process wall s | 13456.16 | 1560.17 | 1941.22 |
| Process CPU s | 13460.25 | 2845.32 | 2198.75 |
| GNU peak RSS MiB | 330.00 | 396.88 | 397.81 |
| Other busy core equivalents | 1.98 | 0.16 | 2.35 |

The earlier batched arm had a 3,500-second safety ceiling and the
extended baseline had 16,000 seconds. Neither reached its safety
ceiling. These are separate run windows, with less competing
activity in the batched arm. Independent verification checked each
archive and compared the complete fitted states and traces.

The repeat used the installed GNU AArch64 build `135278578` with a
16,000-second ceiling. It reproduced ordinary stop, evaluation and round
counts, all likelihood components, the rooted tree with branch lengths,
RF and the ordered trace. The repeat ran on pca18 with cores 56–63.
The first two runs used cores 184–191 on the same node.

The installed GNU AArch64 executable passed 78 native CTests and all 560
standing rows in job 135267732. The integrated macOS executable passed
111 Release/reference CTests and all 560 standing rows. Independent
audits matched 336 paired fitted states, diagnostics and search traces
on each platform.
[Standing five-method comparison](../five_method_comparison.md)
