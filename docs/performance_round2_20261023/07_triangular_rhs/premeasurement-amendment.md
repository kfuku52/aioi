# P07 premeasurement amendment

Recorded before the first P07 build, execution audit or timing. Workloads and
adoption gates are unchanged. Original runner/driver/registration snapshots and
SHA-256 values are retained under this experiment's `premeasurement-original/`;
the new hashes are in `premeasurement-amendment.json`.

The runner now obtains the exact compiler, definitions, include paths and flags
from the common baseline's `CMakeFiles/aioi_core.dir/flags.make`, and linker flags
and library identities from `CMakeFiles/aioi.dir/link.txt`. This preserves the
baseline's arm64 architecture, SDK, warning flags and pinned BEAGLE includes.
The selected candidate TU is compiled once for public-test overlays and linked
ahead of the unchanged baseline archive; baseline public tests use that archive
directly. The private-access timed driver still compiles the complete selected
original or candidate TU, using exactly the same flags in both variants.

The old mixed-instrumentation sanitizer mode is disabled before use: mixing
libc++ container annotations across instrumented and uninstrumented archive
objects is invalid here. A consistent full core+BEAGLE sanitizer build or the
root's full affected validation is required for a promising candidate.

Source review found every `Impl::solve` call in `leaf`, `join`, extinction
derivatives and the dual-value/derivative helper moves a fresh local vector or a
local derivative-array element. No caller moves `solve_next`; there is no nested
or recursive solve, and `solve_next` is touched only by a solve invocation and
working-memory accounting. The triangular and iterative branches are mutually
exclusive for an immutable rate generation. The direct harness restores its own
returned work vector each time and explicitly asserts the return storage differs
from the mutable scratch; held outputs are checked again after another solve.
The original RHS remains an independent copy throughout every residual and norm
check. No producer, ownership or residual weakening was introduced.

Allocation tracing is enabled only in the separate `allocations` process mode;
`time` explicitly assigns `tracking=false` and every sample reports zero tracked
allocations. Setup/kernel wall and CPU times and peak RSS remain separate.
