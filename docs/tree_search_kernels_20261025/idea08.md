# Idea08: Compact root adjacency and old-root copy

Recommendation: benchmark the one-line old-root vector to array replacement first; defer the complete fixed-degree adjacency rewrite. No product edits, build, or performance measurements were performed.

The current next() copies a two-element children vector after the first root candidate. This normally allocates/frees a heap object per root. After construction and root suppression, the reusable root always has two children. Every use of old is old[0] or old[1]. Copying those values into array<NodeId,2> removes the allocation while preserving independent storage; replacing with a reference would risk aliasing. search.hpp already includes array. No branch arithmetic, adjacency order, candidate order, deduplication, frontier, or view invalidation changes. The materialized reference stays unchanged.

The CLI parser enforces binary non-root nodes, so adjacency degree is at most three. A fixed array<Edge,3> plus count removes O(N) small allocations and may improve locality. On LP64, Edge is 16 bytes, giving about 56N bytes including count. The old vectors use 24N metadata plus approximately 32N actual edge payload, with additional capacity/allocator overhead. Fixed slots therefore do not guarantee dramatic payload savings, especially at leaves.

Suppression must remove the root edge stably then append the joined a-b edge. That exact order controls legacy DFS child ordering. An unrooted degree-three root receives a fresh root at the end; the old root remains a degree-three adjacency node. All arithmetic and child order must remain bitwise compatible.

Native RootCandidates accepts hand-built Trees and does not validate every non-root degree. A fixed-three array can narrow behavior or overflow unless it has overflow support. General-degree CSR preserves behavior and normally uses about 40N payload bytes, but needs two-pass construction and careful suppression ordering. Given scope and risk, prefer the one-line array patch now.

Verification: root_stream_correctness covers 2000 NNI/SPR/root/reparse sequences, rooted/unrooted inputs, zero/missing/arbitrary lengths, duplicate labels, borrowed-object reuse, 1000-gene prefixes, exact ordered nodes and length bits. Also run candidate_dp_correctness and directional_root_correctness for views/cache/likelihoods.

Measure identical Release builds serially, alternating before/after for aioi_root_stream_benchmark stream {100,1000} {balanced,ladder} {prefix,all} 7. Compare exact count/checksum, wall time and RSS. The full-tree checksum is O(N) and can hide a constant allocation improvement. Supplement with a light checksum if needed, but validate full CLI all-root DL/DTL/DTLX and the standing five methods. Do not equate generation speed with inference speed.
