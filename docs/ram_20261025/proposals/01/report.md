# RAM proposal 01 — compact native tip partials

Decision: **promising but defer adoption pending a kernel-aware prototype and serial measurements**. Do not merge a superficial slab-only patch. Analysis uses immutable published revision `2814e623f442e142275b6ba9ccd88cc2b7c87614`; no current dirty source was used. This is a static storage analysis, not an RSS or throughput claim. No builds or timed work were run, and no shared source was modified.

## Verified allocation and use

`src/sequence/likelihood.cpp:445–473` allocates full `nodes × patterns × categories × states` double partials and `nodes × patterns × categories` double scales, with one uniform span per node. `:542–582` fills each leaf's identical 0/1 mask expansion separately for every category; all its scales remain zero. The immutable masks already live in `Impl::patterns.masks` as one uint64 per pattern/taxon (`:289–310`). Native storage is lazy: ordinary BEAGLE-only evaluate does not allocate it; edge profiles (`:733`) and the >=1000-tip shared-root path (`:872–895`) do.

Every hot consumer expects full category-major-in-site indexing: generic inside at `:550–562`, fixed-row inside `:41–71`, generic and fixed sibling messages `:616–645`, and both incremental/nonincremental edge assembly `:752–787`. The native root row also uses this indexing. This is why changing allocation sizes without updating accessors is incorrect.

## Storage opportunity

Let T be tips, N=2T-1 nodes, P retained global patterns, C rate categories, K states. Current partial+scale payload is `8 N P C (K+1)` bytes. Replacing native tip partial reads with exact mask expansion and zero-scale reads saves `8 T P C (K+1)` bytes, apart from O(N) metadata. It preserves the existing input masks; it must not create another T×P mask copy. Matrices, outside messages, edge profiles, BEAGLE and all other allocations remain additional.

For P=1000 (model payload MiB, not RSS):

| Model | Tips | Current native partial+scale MiB | Potential reduction MiB | Payload reduction |
|---|---:|---:|---:|---:|
| DNA G4 | 100 | 30.365 | 15.259 | 50.25% |
| DNA G4 | 1000 | 305.023 | 152.588 | 50.03% |
| AA G4+I | 100 | 159.416 | 80.109 | 50.25% |
| AA G4+I | 1000 | 1601.372 | 801.086 | 50.03% |

A less invasive first stage is category-compacted native tip rows, with one `P×K` double row per leaf, shared zero scales, and explicit leaf strides in consumers. This saves `8TP(C-1)K + 8(T-1)PC` bytes; it does not eliminate state-expanded leaf memory. At T=1000, P=1000, AA G4+I this theoretical reduction is 648.460 MiB. Shared zero scales alone save `8(T-1)PC` (38.109 MiB in that AA example).

## Correctness-preserving implementation scope

1. Pack only internal-node partial/scale slabs and keep an explicit NodeId→row layout. Leaf state lookup reads `(patterns.masks[site][taxon] >> state) & 1`, and leaf log scales read as exact zero.
2. Specialize outside hot loops for leaf/internal children once per child, not once per floating-point multiply. Preserve every input-state summation and normalization order. Skipping matrix additions for zero mask bits could change rounding and should be a separate proposal.
3. Update both fixed 4/20-state kernels and generic ARM path. The ARM build intentionally uses the generic kernel; only changing template kernels would miss this host.
4. For profiles, continue to copy an owned full inside/outside snapshot. Directly borrowing an input mask or a workspace span violates the current snapshot contract.
5. Treat a same-node-count NodeId permutation as a layout change. The existing tests explicitly move leaves into old internal NodeIds, so relying on initial leaf identities is wrong. Rebind all spans and invalidate keys transactionally on changed leaf/internal layout, model/category updates, and release/recreate.
6. Keep representative tokens distinct from the new compact row ids. AA repeated-site classes and zero-rate categories must retain their existing arithmetic.
7. Leave independent BEAGLE final verification unchanged. Do not claim the full theoretical saving on <1000-tip search while BEAGLE and outside-message allocations still coexist.

No candidate patch was emitted because the smallest safe implementation crosses all these consumers; a fake minimal allocation patch would be unsafe. This proposal is suitable for a dedicated follow-up if lower-risk proposals do not achieve the target RAM reduction.

## Concrete acceptance plan

Use the published baseline and candidate, identical Release compiler/dependency/model/thread configuration, and serial alternating runs with one warmup plus at least five repeats. Freeze balanced and ladder trees at 100 and 1000 tips, 1000 globally distinct patterns, JC/GTR+G4+I and LG+G4+I/WAG+G8+I. Measure setup, first edge preparation, a complete branch sweep, release/recreate, and 1000-tip shared-root evaluate separately; report peak RSS and wall times plus exact allocation payload. Include uniform/ambiguous/missing masks, zero-length/very short/long branches, invariant weights 0/.3/.9, relabel, NNI, root changes, arbitrary NodeId permutations and rejected-move rollback.

Run native_workspace, sequence_preparation, sequence_branch, edge_exact, sequence_allocation, sequence_transaction and AA checks, the full native/reference CTest entrypoint and ASan/UBSan. Preserve independent pruning and BEAGLE final check, and compare full profiles/derivatives as well as total scores. Expand allocation-failure injection to layout construction and same-size permutations. Refresh the mandated complete five-method standing comparison with the actual candidate binary; do not infer maximum 10000-tip acceptance from smaller cases.
