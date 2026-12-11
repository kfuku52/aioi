# DTLX throughput across Triphyophyllum orthogroups

The panel uses ten Triphyophyllum orthogroups with 400–600 gene
copies. DNA spans 1,389–2,889 columns and protein spans 463–963.
Each orthogroup contributes one GTR+R4 analysis and one LG+R4
analysis. The installed aioi 0.1.56-dev executable from GNU build
135253961 used the same input trees, model options and seed for all
schedules.

Each Shirokane job pinned eight physical cores on one socket.
A submitted analysis received one, two, four or eight workers, and
the next analysis launched as soon as its group's cores became free.
Each fit used automatic η, ML reconciliation rates, branch
optimization and radius-four adaptive SPR. The evaluation ceiling
was 45,000 and the per-fit wall ceiling was 600 seconds. Each
schedule returned 20 verified partial results at the evaluation
ceiling, with zero normal stops, failures or timeouts.

| Host and job | Workers per fit | Concurrent fits | Batch wall s | Total process CPU s | Concurrent peak RSS GiB | Other equivalent pinned cores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Xeon 6966P-C, 135256115 | 1 | 8 | 298.05 | 1565.23 | 7.17 | 0.56 |
| Xeon 6966P-C, 135256115 | 2 | 4 | 429.90 | 1533.00 | 6.07 | 2.06 |
| Xeon 6966P-C, 135256115 | 4 | 2 | 460.83 | 1374.01 | 5.10 | 1.60 |
| Xeon 6966P-C, 135256115 | 8 | 1 | 793.47 | 1372.14 | 3.57 | 2.99 |
| EPYC 9654, 135256111 | 1 | 8 | 404.73 | 2196.51 | 6.74 | 1.73 |
| EPYC 9654, 135256111 | 2 | 4 | 548.31 | 1942.38 | 6.07 | 3.47 |
| EPYC 9654, 135256111 | 4 | 2 | 634.57 | 1743.20 | 5.10 | 3.95 |
| EPYC 9654, 135256111 | 8 | 1 | 1090.08 | 1648.21 | 3.57 | 5.35 |

The audit paired outputs by orthogroup and model, verified their
inventories and independently computed unrooted RF. All 20
comparisons at each width matched the eight-worker baseline on
each host for joint log-likelihood, fitted parameters, evaluation
count. All corresponding unrooted trees had RF zero and identical
branch lengths.

Using one worker per fit cut observed batch wall time by 62.4% on
Xeon and 62.9% on EPYC compared with one fit using all eight cores.
Each schedule ran once per host and background CPU activity varied.
Peak RSS is the largest concurrent total sampled every 250 ms.
These measurements apply to capped batch throughput. A 16-core
allocation and repeated queue-order comparison are pending.

Signed commands, per-fit output inventories, binding masks and
measurements are stored in the study archive
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
