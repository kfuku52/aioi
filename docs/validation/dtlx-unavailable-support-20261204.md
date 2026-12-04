# DTLX support above the sampler's expression limit

The sampler checks its current size before insertion with strict greater-than.
Its existing 8,000,000-cell limit therefore permits
`floor(8,000,000 / species_nodes) + 1` expressions. Each reachable node
in a validated binary gene tree needs its own inside expression. Rerooting
preserves that count. If the gene-tree node count alone exceeds the expression
capacity, every candidate root reaches the limit.

For feasible constant undated DTLX within the existing species and memory
gates, the CLI can skip internal mixed-root weights when sampling is needed,
every root would exceed the limit, and root diagnostics and evidence are
unrequested. It still calls the sampler, which emits its existing
unavailable reason. The analytic-empty loss fallback preserves mixed-root
conditioning if only event sampling fails.

## Stage A versus both changes

The [eta-zero directional scoring change](dtlx-eta-zero-roots-20261204.md)
is the comparison baseline at `7ff9e4a4`. Shirokane job `134386000` used
GCC 13.2.0 Release builds and identical eight-physical-core allocations
within pairs. The large GTR+R4 DTLX panels used simulation A with 10,000
gene copies, 1,000 species and 768 sites, fixed parameters, a fixed search
root, branch optimization off and a one-evaluation ceiling. The default
panels enabled 256 mixed-root draws and DX event reporting. The event-only
panel used a compatible tree, zero transfer and loss, complete detection
and eta=.5.

| Panel and host | Stage A → combined process wall s | Stage A → combined peak RSS MiB |
| --- | ---: | ---: |
| Default support at eta=0, node-af65d | 37.61 → 9.99 | 2164.34 → 2164.33 |
| Default support at eta=.5, node-abe13 | ≥180.10 → 30.96 | 2164.34 censored → 2164.34 |
| Event-only with no loss, node-7d3d7 | ≥180.10 → 25.55 | 2165.83 censored → 2165.83 |
| Zero draws at eta=.5, node-ec424 | 30.45 → 30.07 | 2164.34 → 2164.34 |

The complete eta-zero pair returned identical scores, model, tree, trace,
reconciliation state and support objects, with an independent reconciliation
difference of 2.21917 × 10⁻¹⁰ in both arms. Root-diagnostic wall time fell
from 27.533 seconds to zero. Both support reports preserved
`Event decision expression ceiling exceeded`. The zero-draw pair also
matched exactly.

For eta=.5 and event-only support, the Stage A mixed runs reached the
external 180-second watchdog while still computing root weights. They spent
at least 148.65 and 154.48 seconds in that phase based on progress samples.
The process times are lower bounds and RSS values are censored. These runs
have no final reports. The combined runs finished at the evaluation ceiling
with verified native reports and zero root-diagnostic calls. Separate Stage A
fixed-root controls completed in 30.82 and 25.69 seconds and matched the
tree, trace, reconciliation state, scores and existing unavailable reason.
The event-only loss fallback additionally kept equal-root conditioning.
The fixed-root control carried rooted conditioning.

## Boundary and requested diagnostics

On a 1,999-node species tree the allowance is 4,003 expressions. With
fixed-root support at eta=0, 1,335 copies require exactly 4,003 F and B
expressions and both builds completed their draws. Both runs at 1,336
copies returned the existing unavailable reason. At 2,003 copies, the F
count alone is 4,005. The mixed-root runs returned identical unavailable
reports, with elapsed time falling from 6.06 to 2.16 seconds and RSS
from 195.66 to 124.64 MiB.

On the same 2,003-copy fixture, explicit conditional root support retained
all 4,003 diagnostic roots and identical reports at 6.24→6.29 seconds.
Explicit reconciliation root evidence with diagnostics off also retained
root-weight computation and exact outputs at 5.99→5.91 seconds. Both
requested controls used one root-diagnostic phase in both arms. These are
single crossovers. Small mixed-support, analytic-empty and requested
conditional controls matched, as did the 2,049-node species-limit case.

Before Stage A, separate scratch legacy mixed runs at 10,000 copies
reached the 180-second watchdog at eta=0, eta=.5 and in the event-only
case. The isolated preflight finished in 10.59, 30.65 and 25.59 seconds.
The complete eta-zero pair above isolates the preflight's added effect
after directional scoring.

## Reproduction and checks

The [execution receipt](dtlx-unavailable-support-20261204.json) gives input
hashes, exact arguments and executable identities. The source archive is
the registered simulation A `large.input.tar.gz`. Use the same allocation
within each pair, one-second progress samples, GNU time and an external
180-second watchdog for the affected large mixed protocols. Use
`--support-roots fixed` as a separate sampler-reason control. For the
synthetic boundary fixtures, recursively bisect ordered species and gene
labels into balanced trees with branch lengths .1, map every gene copy
to the first species, and give each the aligned sequence `ACGTACGT`.

The combined macOS Release passed 111/111 CTests with benchmarks and
reference oracles enabled. The existing event-decision test passed again
after adding the compile-time cap, cap+1, cap+2 and empty-species checks.
Each Linux build passed all three focused tests. The fresh
[standing comparison](../five_method_comparison.md) matched all 560
scientific records, and the independent audit recalculated 1,120 RF values.
