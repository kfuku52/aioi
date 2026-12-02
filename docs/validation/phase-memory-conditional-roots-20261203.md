# Using the released sequence workspace budget during conditional-root scoring

A reversible joint fit releases its sequence pruning workspace after topology search. Its independent sequence verifier is also destroyed before conditional-root scoring begins. During that scoring phase the memory planner can reuse the allowance for the released sequence buffers. It continues to reserve space for fixed data, caches, and the process safety margin and to check observed RSS. [Inputs, memory limits, per-process resources, all-root output hashes and work](phase-memory-conditional-roots-20261203.json.gz)

## Fixed 10,000-copy GTR+R4/DTL evaluation

One physical Shirokane core evaluated a simulated family with 1,000 species and 768 nucleotide sites. Each completed command wrote 19,997 root records, including scores, weights and rooted Newicks. Under each tested cap the new program reproduced the same scientific records as the completed unrestricted reference. The previous build had already enabled directional reuse when the original plan left enough space. Its four processes hit the 180-second watchdog at these lower budgets.

| Memory limit | Extra JSON files | Previous wall s | Current wall s | Previous / current peak GiB |
|---|---|---:|---:|---:|
| 6GiB | no | ≥180 | 62.92 | 2.697 / 2.697 |
| 6GiB | yes | ≥180 | 70.52 | 2.696 / 2.697 |
| 4GiB | no | ≥180 | 58.93 | 1.144 / 1.144 |
| 5GiB | yes | ≥180 | 70.08 | 1.467 / 1.467 |

The 4 and 5 GiB cases each have one allocation. At 6 GiB the two allocations reverse execution order and differ in sidecar output. The measured process includes fixed-topology verification and all-root output. No topology proposals were scheduled in these commands. The candidate passed 111 release/reference, 87 sanitizer and 78 GCC tests. The common five-method suite reproduced all 560 prior scientific outputs and 1,120 independent RF checks. [Five-method comparison](../five_method_comparison.md)
