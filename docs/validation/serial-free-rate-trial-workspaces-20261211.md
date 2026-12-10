# Parallel trials for serial FreeRate workspaces

An eligible first GTR+R4 or LG+R4 fit with at least 8,192 tips can use four
independent finite-difference trials when the shared native pattern-class
workspace has one active worker and at least eight were requested. Every
workspace owns its pruning buffers and mutable model. It fits the same
immutable tree and applies the original per-pattern arithmetic. The optimizer
consumes trials in stencil order, with the same limit checks and odd tail.
The established choices for 16 or more requested workers remain in effect.

The GNU 13.2 pairs ran on eight pinned physical cores, with the same
BEAGLE library in each arm. Simulation B has 10,000 gene copies, 1,000
species and 768 DNA or 256 protein columns. Each arm optimized branches,
fit the model and completed one topology round. Both pairs reproduced
the objective, fitted model, branch-labelled tree, trace, evaluation count
and independently calculated RF exactly.

| Model | Shirokane job | Time s | Sequence model fit s | Peak RSS MiB | Evaluations | Joint log-likelihood | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135175022 | 325.96 → 209.30 | 213.25 → 88.48 | 1868.72 → 1928.17 | 1,994,125 | −2818408.0020239474 | 112 |
| LG+R4 | 135175025 | 599.21 → 423.68 | 310.34 → 160.82 | 2538.95 → 2539.21 | 1,720,519 | −1307804.776714849 | 112 |

The DNA pair ran baseline first on Xeon 6966P-C. The protein pair ran
candidate first on EPYC 9654. The gradient took 166.89 → 42.11 seconds
and 204.18 → 53.05 seconds, respectively. Other work used the equivalent
of 2.57 → 2.24 and 4.54 → 3.88 pinned cores across the full processes.
These are fixed-round elapsed results. The normal-stop and empirical
benefits depend on the fraction of time spent in the initial fit.

The shorter same-allocation GTR+R4 check (135175029) stopped at 562,001
evaluations and reproduced RF 120 with one, two and four model trials.
Model fitting took 53.36, 31.32 and 20.60 seconds. Peak RSS was 1483.75,
1486.20 and 1546.09 MiB. The separate Kew 4471 first-round job 135175026
compares the same variants on the 472-column empirical alignment.

The GNU build passed both focused sequence and parallel-search tests.
The integrated Apple Clang Release/reference build passed 111 CTests.
The fresh 336 aioi fits and 224 verified GeneRax records matched the
previous scientific results in the standing audit.
[Standing five-method results](../five_method_comparison.md)
