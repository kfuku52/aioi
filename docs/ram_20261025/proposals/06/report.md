# Proposal 06: implicit ordered transfer-recipient ranges

Recommendation: **measure for adoption**, with a small-species threshold available
if scanning membership harms hot explicit/fallback loops. Candidate is against
published `2814e623f442e142275b6ba9ccd88cc2b7c87614`, not the primary checkout's
uncommitted changes. No production edits, builds, timing, commit or push occurred.

## Root cause and candidate

`src/reconciliation/undated.cpp:62,73,90–98` materializes an ascending NodeId list
for every species branch, even in the optimized tree-elimination path and in DL
where transfer is disabled. `Context` is shared by rate clones, so duplication
across clones is already avoided; each family still retains quadratic lists.

The patch adds `detail::RecipientRanges`, with three size_t fields per species
node: DFS begin/end intervals and incomparable-recipient count. For a valid
rooted tree, count = N − subtree-node-count − proper-ancestor-count. A range
iterator scans original NodeIds in ascending order and applies exactly the old
two ancestor-interval predicates. It exposes only `begin/end/size/empty`, all the
operations actual consumers require. Construction uses an iterative DFS and
linear metadata; final storage no longer includes any recipient lists.

All consumers were audited: explicit reference means (line395), optimized
cancellation fallback (415), dense hidden-system setup (451), positive reference
count check (526), zero-recipient transfer gating (532), and dense certificate
setup (566). Each arithmetic loop and denominator remains unchanged. Optimized
gradient means use `recipient_count` (1070) and keep their existing sibling-sum
algorithm. `with_parameters` continues sharing the immutable Context.

The positive reference count check now explicitly enumerates each implicit
membership range and checks both its advertised count and independently built
PositiveRecipients counts. Its independently traversed sibling-subtree operator
remains untouched. A separate parent-chain membership oracle should directly
test all returned ordered recipient IDs, including permuted NodeIds.

## Calculated storage and work (not RSS measurements)

On 64-bit hosts, existing row metadata is 24N bytes and the new metadata is also
24N bytes. Therefore saved recipient **payload** is at least 8E bytes, where
E = N(N−1) − 2 sum(depth). Existing vector growth capacities can be larger.

| Leaves | Shape | Removed payload MiB | New metadata KiB |
|---:|---|---:|---:|
| 100 | balanced | 0.283 | 4.664 |
| 100 | ladder | 0.150 | 4.664 |
| 1000 | balanced | 30.2 | 46.852 |
| 1000 | ladder | 15.228 | 46.852 |
| 10000 | balanced | about3047 | 468.727 |
| 10000 | ladder | 1525.574 | 468.727 |

Exact values are recorded in storage-estimates.json. Existing construction does
N² membership checks, allocations and E appends. Candidate construction is O(N).
Iterator traversal scans up to N candidates for each nonempty donor row instead
of visiting only E entries. Total checks/member ratio tends to 1 for balanced
trees and 2 for ladder trees; branch and interval loads can still cost CPU.
Dense arithmetic itself stays O(N²) and might obscure construction gains.

If explicit-loop regression is material, preserve the old materialized lists for
N<63. This keeps existing small species arithmetic and list traversal unchanged
while bounding their memory, and still removes the large-family quadratic cost.
Do not silently replace exact explicit summation with subtractive aggregation.

## Required evaluation

Freeze baseline and candidate, then test balanced/ladder 4,16,50,100,1000 species,
DL/DTL/DTLX eta0,.3,1, positive/dense/scalar/batched verifiers, crown/uniform,
rho1e-6,.7,1, rates near subcritical boundaries, branch exposures, clones, and
full inference with exact evaluation budgets. Compare scores and ordered
floating-point sums to baseline; compare membership vectors to independent
parent-chain ancestor walks on random trees and arbitrary NodeId permutations.

Measure context-only startup, optimized evaluation, dense verification and full
CLI separately, using alternating serial repetitions and external peak RSS.
Include cold construction and rate clones; shared immutable context is excluded
from working_memory_bytes, so that API alone cannot demonstrate this saving.
Run native/reference/sanitizer CMake/CTest and the standing all-five comparison.
