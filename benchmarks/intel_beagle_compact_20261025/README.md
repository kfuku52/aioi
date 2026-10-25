# Intel compact-tip experiment, 2026-10-25

The frozen source is `0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f`.
`protocol.json` registers 24 deterministic fixed-work conditions; `cli_protocol.json`
registers five complete-inference controls. Inputs and methods were fixed before
candidate timing. Each has one warmup pair and five alternating measured pairs,
one pinned Intel CPU, and a 120-second process ceiling. Every planned attempt is
retained, including failures or unrun rows. No new biological accuracy cohort is
introduced. Full [results and limits](../../docs/intel_beagle_compact_20261025.md).

The dated shell scripts use an isolated SSH workspace and SGE allocations. They
are execution records, not portable cluster setup scripts. Source/dependency
archives and numbered variants are immutable. `intel_build.sh` preserves the
original RHEL loader failure; `intel_build_v3.sh` adds the same thread-linkage
prerequisite to both engines. `intel_measure.sh` retains the rejected compact-only
variant. `intel_build_v4.sh` adds the exact AVX state/partial kernel and builds
both fixed-work drivers from the same amended loop counts. `intel_measure_v4.sh`
runs all fixed-work and whole-command controls sequentially. Build/test jobs use
a different compute host from timing. Other users' shared-node/filesystem load
is uncontrolled.

`measure.py` and `whole_pairs.py` reject non-Intel timing, pin one allocated CPU,
record executable and transitive library hashes before/after, clear loader
injection variables, and retain command, output, wall/CPU/RSS and exact work
checks. Run them with `--help` for the explicit engine/protocol/output arguments.
The shortened AA32/AA100 NNI loops in V4 are prospective and symmetric; V3/V4
absolute times must not be compared or their speed ratios multiplied.

`intel_safety_v4.sh` is a **historical interrupted** sanitizer attempt: SGE killed
its virtual ASan shadow mapping (exit152). A retry with unequal physical/virtual
resource requests was rejected at submission; no scheduler policy was bypassed.
`intel_scalar_v4.sh` separately runs the Intel compact-OFF/SIMD-OFF control.
`linux_safety_v4.sh` runs affected ASan/UBSan/LSan checks on an auxiliary Ubuntu
x86_64 host, without performance claims. CMake3.31.8 there is an isolated official
Kitware binary with the published SHA-256 verified.

Normal native builds require no Python. The Python drivers, independent
`audit_five.py`, and five-method collector are development tools. The five-method
refresh uses the actual installed candidate and the existing standing/AA suites
on macOS for scientific regression only; those timings are not Intel estimates.
`audit_five.py` verifies the existing collector source hash before invoking the
recorded independent audit helper.
