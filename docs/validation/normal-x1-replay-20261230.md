# Normal stops with reconstruction on the two 10k X1 simulations

30 December 2026 JST · Shirokane · aioi 0.1.74-dev · M4/M6 · parts of RQ-06, RQ-08–12 and RQ-14

## Search and reconstruction

Job 137599457 ran X1-B (10,000 tips × 1,536 DNA sites, GTR+R4) and
X1-A (10,000 tips × 768 amino acid sites, LG+R4). These are the
[two simulated families](normal-search-timing-20261229.md).
Here both arms also requested `viterbi_derivation` for the returned
tree and fitted parameters. The DTLX ML searches used all roots,
automatic η, seed 0, no root support, no sequence seed, no FreeRate
scale step, unrestricted SPR with radius-four adaptive staging,
SPR batching on and positive-start NNI batching. Each arm had
eight pinned cores, ceilings of 10¹² evaluations and 100,000 rounds,
and a 30,000 s external timeout. All 8/8 fits stopped normally at
`free-rate-small-continuous-gain`. Zero were partial, missing,
failed or timed out.

A is the published `1e727af1` and B is the intermediate source tree
`6ae00bf7` from builds 137586275 and 137599420. This predates the
latest CPU optimizations. Each task ran both arms sequentially on
the same allocation. The two tasks per family used opposite orders.
Each cell gives A / B unless the values are shared. The first η = 0
search is measured between the corresponding progress updates.
RF to truth is an unnormalized split distance.

| Task | Data | Order | Wall s | CPU s | Peak GiB | η = 0 search s | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599457.1 | X1-B DNA | AB | 1833.74 / 1914.28 | 5435.75 / 5446.75 | 11.432 / 11.450 | 1278.95 / 1393.99 | -6647158.920293 | 4 |
| 137599457.2 | X1-B DNA | BA | 3799.45 / 3353.66 | 7977.75 / 7936.78 | 11.434 / 11.411 | 2944.84 / 2542.82 | -6647158.920293 | 4 |
| 137599457.3 | X1-A protein | AB | 5010.71 / 4725.61 | 15774.88 / 15817.94 | 16.464 / 16.271 | 3089.33 / 2910.72 | -4208431.124183 | 16 |
| 137599457.4 | X1-A protein | BA | 5847.86 / 4967.25 | 16127.52 / 15760.15 | 16.366 / 16.396 | 3663.17 / 2917.21 | -4208431.124183 | 16 |

| Family | Rounds | Evaluations | η | Duplications | Transfers | X blocks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| X1-B | 17 | 2,415,356,086 | 0.495435 | 9,000 | 0 | 310 |
| X1-A | 22 | 2,816,353,812 | 0.545655 | 9,000 | 0 | 2,249 |

All four pairs had mutual RF zero. Each pair had equal tree and
trace hashes, substitution parameters, model, reconciliation state,
scores and output documents. The representative reconciliations
contained 999 speciation events each. X counts refer to transformation
blocks in the document. Unobserved sides integrated in the extinction
term do not give an explicit total loss count. Independent replay
differed by at most 7.28 × 10⁻¹². The only differing field of the
traceback metadata was its duration, 1.22–1.49 s. These histories
are Viterbi reconstructions without posterior support.

## Timing limits

Combined wall time fell 6.48% on X1-B and 10.74% on X1-A. CPU time
fell only 0.22% and 1.02%. The first η = 0 search used 3,936.81 of
5,267.94 s in B on DNA and 5,827.93 of 9,692.86 s on protein. The
opposite orders disagree about the DNA wall-time change. With one
family per model, shared nodes and small CPU differences, these
measurements do not establish a general speedup.

The checks covered source and runtime inventories, pinning, input
checksums, commands, returned archives, individual files and
recomputed mutual RF. Early process samples saw the expected main
BEAGLE library in each arm. They did not capture a CPU plugin.
This leaves plugin attribution unresolved for this panel. Follow-up
array 137602670 compares the published build with source tree
`8b28cbd1` on the same four tasks with loader logs through process
exit. Its four outcomes were pending at this checkpoint.
