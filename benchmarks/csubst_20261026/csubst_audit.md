# CSUBST implementation audit for aioi optimization, 2026-10-26

This is an implementation audit and a source for experiments, not a performance
claim. The separate experiment readout decides which changes belong in aioi.

## Source identity and scope

Read-only checkout: `/opt/benchmark/user/repos/csubst`, version `1.17.0`, clean working tree,
commit `a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478`, origin
`https://github.com/kfuku52/csubst.git`. `LICENSE` is MIT, copyright 2017 Kenji
Fukushima. No CSUBST product source, dependencies, fixtures, or reports were changed.
The transfer is of implementation ideas to independent C++20 code; Python,
NumPy/SciPy, optional Cython, and CSUBST's inference estimators are not aioi runtime
dependencies. Existing aioi changes in the shared worktree are the baseline.

Relevant CSUBST methods have different scientific purposes. Endpoint joint
probabilities are not CTMC jump counts (`endpoint.py:1–6`), and grouping a full
finite-time transition after exponentiation is not equivalent to exponentiating
a grouped generator (`scan_endpoint.py:1–6`). This investigation changes data
movement and arithmetic scheduling, not the statistical model or estimator.

## Findings and concrete transfers

| CSUBST implementation | Mechanism | aioi mapping / proposed experiment |
|---|---|---|
| [`endpoint.py:169–193`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/endpoint.py#L169) and [`:220–228`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/endpoint.py#L220) | Retained `(category,node,site,state)` buffers, final state axis contiguous; pruning uses `inside @ transition.T`, forward messages use `left @ transition`. | `src/sequence/likelihood.cpp`, `Impl::propagated_message`: keep each output's ascending input-state reduction but schedule input-state outside output-state, traversing each row of the transition matrix contiguously. Avoid changing reduction order or adding BLAS/runtime dependencies. |
| The same endpoint blocked contractions, plus [`substitution.py:1572–1580`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/substitution.py#L1572) | Layout and iteration match the dense matrix rows; one reusable `weighted` buffer supports repeated contractions. | aioi arrays use `(site,category,state)`, whereas several outer loops visit category then site. Trial site-then-category in independent `sibling_message`, `propagated_message`, and edge preparation rows. Arithmetic inside each row and final likelihood accumulation must remain unchanged. |
| [`scan_endpoint.py:98–106`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/scan_endpoint.py#L98), [`substitution_sparse.py:364–419`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/substitution_sparse.py#L364) | Project once to the downstream state groups; projected and pairwise summaries omit individual events when consumers do not require them. | `SequenceLikelihood::prepare_edge_likelihood` already projects boundary messages into spectral coefficients. Trial loop layout of this existing projection: visit contiguous input-state/eigenvector rows while keeping each eigencomponent's ascending state additions. Do not materialize a larger tensor or change public profile ownership. |
| [`endpoint.py:79–139`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/endpoint.py#L79), [`scan_endpoint.py:98–106`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/scan_endpoint.py#L98) | Bounded transition LRU keyed by exact effective time; repeated branch lengths are deduplicated with inverse indices. Uniformization powers have a separately bounded cache. | Additional candidate: reuse equal effective-time transitions within a native/BEAGLE update. aioi already retains per-node matrices and tracks lengths, so benefit is limited to several newly changed nodes with identical lengths/rates. Test homogeneous and heterogeneous lengths; a lookup that slows ordinary single-edge updates is unacceptable. Persistent cache invalidation must include complete substitution identity. |
| [`substitution_sparse.py:31–41`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/substitution_sparse.py#L31), [`:148–158`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/substitution_sparse.py#L148), [`:183–190`](https://github.com/kfuku52/csubst/blob/a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478/csubst/substitution_sparse.py#L183) | One packed CSR removes per-event object/offset overhead, lazy compatibility views avoid eager materialization, coordinates decode one branch at a time. | aioi already packs its native partial/scale/matrix workspaces into contiguous storage and retains span views. Broadly copying a sparse tensor abstraction would add complexity without demonstrated sparsity in sequence partials. Reserve this idea for a measured reconciliation/output allocation bottleneck. |

The first three rows are separate layout hypotheses and can be timed independently
against the same frozen baseline. Their effects cannot be added to predict a
combined improvement. Exact comparisons should include complete edge profiles,
sequence scores, first/second derivatives, cache/work counters, and full CLI
scientific outputs. The common five-method cohort supplies the required inference
regression comparison; a local kernel improvement does not imply an end-to-end
improvement across all methods or all input sizes.

## Techniques already present, and reasons not to copy blindly

* **Bounded workspaces and cache lifetime.** CSUBST reuses block buffers and then
  overwrites child pruning storage with posteriors (`endpoint.py:169–178,194–196`).
  aioi already retains sequence workspace capacities and dependency-keyed incoming
  and outgoing messages (`likelihood.cpp`, `Impl::prepare_native`,
  `root_message`, `sibling_message`, `propagated_message`), plus bounded inside
  and directional reconciliation caches (`src/reconciliation/undated.cpp`).
  Deleting a child buffer after one consumer would break aioi's repeated edge
  optimization/candidate reuse unless liveness across all consumers were proved.
* **Demand-driven work.** CSUBST creates detailed joints only for selected branches
  and can emit reduced transforms instead (`endpoint.py:214–245`). aioi already
  builds requested edge profiles and reuses directional messages. The previous
  all-edge batching experiment regressed sparse sequential branch work by 7–54×:
  archived local report `docs/performance_proposals_20261022/08_edge_derivatives/report.md`
  (the original workspace record is not included in this publication).
* **Density/coverage-dependent contractions.** CSUBST tests projection density and
  requested pair coverage before computing a full Gram matrix
  (`substitution.py:1637–1707`); nonfinite values retain the established propagation
  path (`:1432–1436`). The transferable principle is to amortize preparation only
  over observed reuse. Its specific thresholds and Python/BLAS choices do not
  establish thresholds for aioi or justify changing its numerical failure behavior.
* **Bounded caches have competition costs.** CSUBST's round-three report rejected
  an exposure cache that displaced useful vectors, and rejected transition-reference
  reuse because actual CLI gains were unstable
  (`reports/performance_round3_20261023/README.md`, proposals 01 and 06). A cache
  hit count alone is not proof of improved performance.
* **Shorter lifetime is workload-dependent.** CSUBST releases consumed child
  polynomials (`combination.py:1454–1466`), reducing tree-DP memory. aioi's gradient
  calculation has temporary tree states, but its reconciliation inference uses
  shared owners and caches intentionally. Any liveness change needs independent
  memory measurement and must retain states needed by reverse/event consumers.
* **Persistent workers.** `parallel.py:182–209` keeps one executor/process pool
  across batches. This does not by itself justify new parallelism in aioi; worker
  setup, independence of evaluations, determinism, and actual thread-scaling must
  first be established under the requested workload.

## Prior failed ideas explicitly excluded from this experiment

The initially tempting derivative-rate product hoist and bounded edge scratch
have already been tried in aioi. They are not fresh candidates here:

* [Derivative products](../../docs/performance_round2_20261023/02_derivative_products/report.md)
  failed the registered bit-identity gate on LG uncached/full preparation with a
  denormal edge; the report identifies an 8-ULP gradient difference and a 34-ULP
  Hessian difference. No timing can rescue that actual patch.
* [Edge scratch](../../docs/performance_round2_20261023/01_edge_scratch/report.md)
  removed allocations in common cases, but longer confirmation still showed
  regressions (including LG32 derivatives ratio 1.138). Fewer allocations do not
  establish reduced runtime.

The proposed layout trials preserve the arithmetic expression and each output's
reduction order. Compiler vectorization/FMA effects still require actual binary
comparisons. An experiment failing output equivalence is rejected before timing;
one passing equivalence still needs repeated, isolated timing and representative
CLI controls before adoption.

## Audit limits

This source audit did not benchmark CSUBST or claim its kernels would be faster in
C++. The relevant distinction is scientific and representational: CSUBST's finite
endpoint/statistic workloads and aioi's repeated joint sequence/reconciliation
optimization have different reuse patterns. No CSUBST numerical thresholds,
scientific defaults, model fallback, or external dependency are proposed for aioi.
Detailed numerical review of any candidate patch is recorded separately when the
actual patch is available.
