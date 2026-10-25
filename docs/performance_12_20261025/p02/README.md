# Sequence kernels for the 12-proposal study

This development harness has not been compiled or executed by its author. Link the **same source** to baseline and candidate `aioi_core`/BEAGLE artifacts with identical C++20 Release flags. Record source/binary SHA-256 and actual linked dependencies. Serialize process timing under the main study lock.

```
sequence_kernel shared JC 1000 100
sequence_kernel shared GTR+G4+I 1000 100
sequence_kernel shared LG+G4+I 1000 100
sequence_kernel profile JC 1000 100
sequence_kernel profile GTR+G4+I 1000 100
sequence_kernel profile LG+G4+I 1000 100
sequence_kernel transition JC 1 1000
sequence_kernel transition LG+G4+I 1 1000
```

Four arguments: mode, model, sites, loops. Datatype follows model. `sites` is recorded but unused in transition mode. Tune loops before freezing the final protocol. Use at least one warmup process and seven alternating baseline/candidate pairs. A kernel benefit does not establish full-inference speedup.

- `shared` directly assembles a 1000-taxon balanced rooted tree and fixed-seed masks, asserts the shared-native backend, initializes once, and times repeated cached evaluations of the same tree. Scores from **all** timed iterations are retained in a preallocated vector and fingerprinted afterward. Branch edits need separate correctness/integration coverage.
- `profile` creates 16 taxa, initializes likelihood and one reused owned edge profile, then times only `prepare_edge_likelihood` on the same root-child edge. After timing it fingerprints all substitution/profile vectors, `evaluate`, and all three derivative results at 32 lengths including signed zero, tiny and long lengths. Derivative calls are outside timing/counting.
- `transition` initializes the model outside timing, warms all 32 lengths, then times `loops*32` complete returning `transition` calls. Every double bit of the final 32 matrices is fingerprinted afterward; each identical loop uses immutable substitution data. Transition allocation costs are timed, checksum work is excluded.

Build timing binaries with `-DAIOI_DISABLE_ALLOCATION_COUNT`. This disables **all** global new/delete overrides, avoiding probe effects on timing. Such JSON has `allocation_count_supported:false`; zero counts mean unavailable, not zero allocations. Build separate counting binaries without that macro. They count global C++ new/array/aligned requests in one untimed warmed round, with counting disabled during the timed loop. Direct C malloc (including some BEAGLE allocations) is not counted. `allocation_probe_operations` is 1 for shared/profile and 32 for transition; normalize appropriately.

Common JSON names are `inner_seconds`, `cpu_seconds`, `peak_rss_bytes`, `correctness_fingerprint`, `allocation_count`, and `operations_per_loop`. `input_sha256` covers complete model numeric vectors, seed/sites/mode, tree/alignment or transition lengths. Output fingerprints are SHA-256 over length-framed little-endian binary64 bits, preserving signed zero and NaN payloads. Compare only identical arguments/input identities. Cryptographic digests do not replace independent scientific checks.

Wall/CPU cover only the repeated loop. `peak_rss_bytes` is the process high-water mark read at timing end, including setup/warmup; it is not kernel-exclusive. Hash construction and JSON serialization occur afterward. The harness retains input-serialization bytes during timing equally in both binaries, so report RSS as this harness's process metric.

Affected native shared-root/workspace/model-update/release/transaction/sequence tests remain required. Error lengths and changing models are outside timed workloads. Do not modify product APIs or existing tests merely to satisfy this harness.
