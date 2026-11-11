# Compact tip partials for large native likelihood workspaces

aioi 0.1.30-dev stores a single partial vector per tip and site in the shared
native root workspace for alignments with at least 1,000 tips and multiple rate
categories, with the default memory policy. The tip vectors expand the observed
state masks and all tips share a zero log-scale row. Internal-node partials, transition
matrices, and the full branch profile still have one entry per rate category.
Public node permutations that change which IDs are tips cause the workspace
layout to be rebuilt.

The paired benchmark compares published main `8ae79ba4` and the delivered
0.1.30-dev binary, both built in Release with AppleClang and the same pinned
BEAGLE. An Apple M2 Max ran the [probe](../benchmarks/ram_20261025/native_tip_compaction.cpp)
serially with one CPU, a 90-second cap and a 6 GiB measured peak RSS limit. Each
cell has one warmup pair and five measured pairs in alternating order. Each
process evaluates the root and three edges and hashes the profile arrays, scores,
and derivatives at four lengths. All 42 pairs, including warmups, succeeded
and matched bit for bit. This benchmark measures sequence-likelihood work.

| Workload | Before peak MiB ↓ | After peak MiB ↓ | Paired RSS ratio ↓ | Paired wall ratio ↓ | Paired CPU ratio ↓ |
|---|---:|---:|---:|---:|---:|
| LG+G4+I, 1,000 tips, 768 sites | 1,284.0 | 801.6 | 0.624 | 0.758 | 0.831 |
| GTR+G4+I, 1,000 tips, 1,536 sites | 615.4 | 377.4 | 0.613 | 0.861 | 0.847 |
| WAG+G8+I, 1,000 tips, 1,056 sites | 3,118.3 | 1,802.2 | 0.578 | 0.899 | 0.898 |
| GTR+G4+I, 1,200 tips, 1,104 sites | 531.2 | 325.8 | 0.613 | 0.829 | 0.834 |
| LG+G4+I, 1,000 tips, 480 sites, joined ladders | 1,000.5 | 699.0 | 0.699 | 0.957 | 0.945 |
| LG+G4+I, 300 tips, 768 sites, control | 684.1 | 683.7 | 1.000 | 1.010 | 0.967 |
| JC, 1,000 tips, 512 sites, control | 51.9 | 52.1 | 1.003 | 1.018 | 1.005 |

The previous sprint's JC control was 1.053× on wall time. This delivery reran
both versions from the published baseline and observed 1.018× on that short
control. The pure 1,000-tip ladder in the initial delivery attempt exceeded the
parser nesting limit of 512 in both versions. The completed study uses a balanced
backbone that joins four 250-tip ladders. The failed attempts and the replacement
fixture are recorded. [All paired timings and transcripts](validation/native-tip-compaction-20261111/paired.json) · [Initial ladder attempts](validation/native-tip-compaction-20261111/ladder-preflight.json).

To reproduce a cell, build Release in both revisions with the same pinned
BEAGLE and link the same probe against each build. On macOS with a build directory
called `build`, run the following commands.

```sh
c++ -std=c++20 -O3 -DNDEBUG -Iinclude benchmarks/ram_20261025/native_tip_compaction.cpp \
  build/libaioi_core.a build/lib/libhmsbeagle.1.dylib -Wl,-rpath,"$PWD/build/lib" -o tip-probe
/usr/bin/time -l ./tip-probe 1000 768 LG+G4+I balanced 2026111101
```

The 1,000-tip CLI check used fixed HKY+G4+I parameters, default branch
optimization, and a 200-evaluation budget. Both runs reached the budget
with the same scores, branch-length tree, search trace and evaluation count.
The existing large workspace transcript also matched across builds.
[CLI and regression checks](validation/native-tip-compaction-20261111/verification.json).
