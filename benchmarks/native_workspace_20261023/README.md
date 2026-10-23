# Native workspace replay

The [protocol and evidence](../../docs/native_workspace_performance_20261023.md)
separate exact branch/site-repeat changes, changed root arithmetic, external
library kernels and complete inference. This replay diagnoses duplicated root
and edge work. It does not replace the standing five-method comparison.

Compile the same `branch_replay.cpp` separately against each immutable Release
library, using the same compiler and flags:

```sh
c++ -std=c++20 -O3 -I /absolute/SOURCE/include branch_replay.cpp \
  /absolute/BUILD/libaioi_core.a -L /absolute/BUILD/lib -lhmsbeagle \
  -Wl,-rpath,/absolute/BUILD/lib -ldl -pthread -o NEW_REPLAY
./NEW_REPLAY DATA_DIRECTORY dna JC > NEW_DNA.json
./NEW_REPLAY DATA_DIRECTORY aa LG+G4+I > NEW_AA.json
```

The directory contains `gene.nwk` and `alignment.fasta`. Gamma shape.45 and
invariant fraction.3 are fixed for the AA replay. Every process performs one
warmup plus three measured rounds of the same16 branch edits, whole-tree scores,
edge profiles and first/second derivatives. Workspaces are released between
rounds. The program checks finite root/edge agreement and emits every numeric
result; compare all values in addition to median measured seconds.

The source detects the additive four-argument constructor and requests shared
root/edge partials when that API is present. Older controls use their original
constructor. This keeps the operation schedule identical across both libraries.
`frozen_replay.cpp` preserves the earlier pilot source verbatim; its original
constructor keeps whole-tree BEAGLE behavior in the final library and therefore
does not opt into final root sharing.

Use three alternating before/after process pairs on one allocated CPU. Record
process wall/CPU/peak RSS, compiler/build/input/binary/library hashes and all
exit statuses. Keep inner replay time separate from construction/teardown and
from complete inference. The preserved study uses GCC13.3 on NIG; measurements
on another environment are a new epoch. Do not rebuild an old control in place.

The external coraxlib executable remains a separate experiment and is never
linked into the product. The product build and runtime require no Python/Rust/nwkit.
