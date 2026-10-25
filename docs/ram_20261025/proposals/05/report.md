# Proposal 05: compact site-repeat representatives

Decision: defer behind the much larger directional-message and tip-partial
opportunities. A 32-bit prototype is small and scientifically low risk, but its
maximum payload saving is modest relative to numerical workspace. No performance
measurement or production edit was made.

Baseline inspected: published `2814e623f442e142275b6ba9ccd88cc2b7c87614`, using
`git show`; local uncommitted changes are excluded. Followed the repository
AGENTS.md and benchmark-performance skill.

## Evidence and size

`src/sequence/likelihood.cpp:376` stores one `vector<size_t>` per node.
Lines 475–477 allocate empty row metadata and key/token arrays for every native
workspace, even for DNA; lines 497–533 fill representative rows only when
`states==20 && patterns>=64`. The fixed kernel takes a `const size_t*` at line44.
Model/workspace invalidation and allocation-failure guards already drop/rebuild
this storage (lines345–350,681–688).

With a rooted binary tree, N=2T−1 nodes and P unique global patterns. Once all
AA rows are built, representative payload is 8NP bytes on this 64-bit host.
Using uint32_t saves 4NP bytes; vector capacities can make actual values larger.

| Tips | Patterns | size_t payload MiB | uint32_t payload MiB | saving MiB |
|---:|---:|---:|---:|---:|
|100|1000|1.518|0.759|0.759|
|1000|1000|15.251|7.626|7.626|
|10000|1000|152.580|76.290|76.290|

AA G4+I native values/scales alone cost 840NP bytes. Thus shrinking IDs saves
only 0.472% of native values/scales plus old IDs, and a smaller fraction of total
RSS including directions, BEAGLE, matrices, inputs and allocator overhead. With
one AA category the corresponding fraction is 2.273%. These are analytical
payload calculations, not measured process RSS.

## Smallest safe implementation

Use `uint32_t` row entries and map values, change the fixed-kernel pointer type,
and cast `site` only after establishing P−1<=UINT32_MAX. A practical checked
large-pattern path can disable only the repeat optimization when P exceeds the
range and retain exact pruning; this is an implementation-policy change, never
a model fallback. Alternatively keep both 32/64-bit containers/kernel overloads,
but that is disproportionate complexity for an unreachable multi-billion-pattern
workload. Pair-map keys can also use uint32_t, reducing transient hash nodes.

Lazily allocating row/key/token metadata for DNA or AA P<64 saves approximately
72N bytes (24-byte vector +40-byte Key +8-byte token), only about0.137MiB at
1000tips or1.373MiB at10000tips. Avoid taking `native_representatives[id]` before
the eligibility branch; preserve scalar/fixed paths and reset logic.

## More ambitious identity-row compression

Rows whose representatives are exactly site IDs need no stored array. Keep a
certified token/key while an empty vector denotes identity; parent map reads use
`empty ? site : row[site]`, and kernels already accept nullptr for no repeats.
Track identity while building to avoid a second scan. This often helps the
upper portion of random AA trees, but leaves/small clades still have repeats.
Actual benefit is data dependent. Free capacity explicitly rather than clear(),
otherwise no retained-memory reduction occurs. Building and then freeing an
identity array can add allocation churn on topology changes; prototype before
adoption. Run-length encoding is less promising: hash-assigned representatives
need not form long runs, and hot random accesses would become more expensive.

## Required validation

Freeze AA LG/WAG constant,G4,G4+I cells with63/64/65 and1000 unique patterns,
both repeated and random masks, balanced/ladder trees and100/1000tips. Include
DNA and non-incremental controls. Compare exact profiles, likelihoods and
derivatives against baseline; independent BEAGLE/reference pruning; branch
updates, topology/node-ID permutations, model changes, rollback and repeated
release/reinitialize. Retain allocation-failure recovery tests. Run x86 fixed
kernel and ARM generic kernel coverage separately. Measure alternating warmup
and five paired full edge sweeps and complete CLI runs, peak RSS and time under
the shared execution lock. Apply Release/native, development mathematical
references, ASan/UBSan and the standing all-five comparison before publication.
