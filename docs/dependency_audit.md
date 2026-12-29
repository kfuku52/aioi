# Native dependency audit, 2026-10-11

BEAGLE is pinned to commit 615c85312953c7febffc0d79b213d060e5302412, source
version 4.1.0 (PRE-RELEASE). Archive SHA-256 is in dependencies.lock.json.
Source: https://github.com/beagle-dev/beagle-lib/tree/615c85312953c7febffc0d79b213d060e5302412
License: MIT, copyright 2025 Phylogenetic Likelihood Working Group, preserved
in dependencies/beagle-LICENSE.txt and installed with the binary.

Compiled subset: beagle.cpp, plugin/Plugin.cpp, plugin/UnixSharedLibrary.cpp,
CPU/BeagleCPUPlugin.cpp and generic CPU headers. No CUDA/OpenCL/JNI/OpenMP/SSE/AVX
plugin target, libtool, third-party Eigen, Python or Rust dependency is compiled.
CPU eigen headers consume supplied eigensystems; aioi defines its own DNA Q and constructs AA Q from audited numerical tables.

Further review found MrBayes/PAUP provenance notes in upstream benchmark/linalg.cpp.
**That file, BeagleBenchmark.cpp, its include and the resource-benchmark API
beagleGetBenchmarkedResourceList are excluded.** Ordinary likelihood APIs remain.
cmake/Beagle.cmake generates an explicit core-source overlay; original pinned
sources stay unchanged. Initial preliminary measurements used a broader build;
retained final performance evidence uses this CPU subset. The provenance-noted
source is not compiled or packaged in the final subset.

Upstream CMake forces native CPU tuning and a universal macOS build. aioi defines
minimal targets with no -march=native and no forced architecture. A generated
loader-header overlay resolves plugins beside the core library via dladdr, without
development-library-path environment variables. API/core/license hashes are
checked at configure time. FetchContent verifies the archive when downloaded;
a source-directory option permits offline builds. Compiled source/overlay hashes
are recorded in validation/beagle-built-files.json. This is an internal modified
subset, not a general-purpose BEAGLE SDK/replacement distribution.

beagleCreateInstance requires CPU, double, manual log scaling and no threading.
Returned CPU/double flags are checked. Observed resource: CPU (arm64),
CPU-4State-Double; effective threads=1. RAII releases instances on exception and
normal paths. Both aioi and BEAGLE targets are ASan/UBSan-instrumented for tests.
Native pruning independently checks CPU likelihoods.

Before gzip support, aioi, libhmsbeagle.1.dylib and libhmsbeagle-cpu.41.so depended only on
the pinned subset, libc++ and libSystem. A relocated install is smoke-tested with
a cleared environment and unusable PATH. This is macOS arm64 evidence, not a clean
OS or other-platform acceptance test. 20/61 states, SIMD, Linux/Windows packaging,
and full inference/traceback/resume distribution remain pending.

CMake 3.31.8 is a development tool and is not shipped. Runtime is offline.
No remote repository, publication or push was performed.

## 2026-10-11 search follow-up

The generated `beagle.cpp` overlay additionally changes `scoreFlags`'s mask to
`unsigned long`. Its 64-bit scan otherwise shifts a negative signed value, as
reported by UBSan. The pinned upstream source remains unchanged. Both aioi and
BEAGLE are instrumented; the follow-up CTest uses `UBSAN_OPTIONS=halt_on_error=1`
and `ASAN_OPTIONS=halt_on_error=1`, so recovery cannot hide a sanitizer error.
The active source closure and generated overlays are recorded separately in
`validation/beagle-search-built-files.json`; baseline manifests remain historical.

GeneRax 2.1.3/AGPL and its dependencies are fetched only under `.bench-deps/`
for independent executable comparison. They are not included in aioi CMake,
linked, installed, or copied into product implementation. AsymmeTree 2.3.2/MIT
and its Python dependencies are likewise confined to the development benchmark
environment. No runtime Python dependency or binding has been added. The
benchmark environment has its own lock/provenance and reproduction instructions.

DTLX validation additionally uses development-only msprime 1.4.4 / tskit 1.0.3
and the external GPL-3.0 MLMSC checkout at
6efa679add6a429ae5fbe98c56f56366b0922449. These are isolated in .bench-deps and
neither copied, translated nor linked into aioi/aioi_core or its installed
runtime. The independent benchmark wrapper for the scikit-bio API rename
contains no MLMSC scientific code. The original simulator source and license
hashes are recorded in the DTLX study's provenance. A transfer-path regression
in that pinned simulator invalidates its joint DTL+ILS cohort; logs are
retained and that cohort is excluded. A separate MLMSC-II checkout at
d4b364521f1a3a67d02edda68a6209912afe6c9e successfully supplies the later
independent DTL+ILS benchmark. Its GPL code remains external and unchanged;
the zero-DTL MSC limit is independently audited, with full joint normalization
explicitly not certified. Native product runtime dependencies remain
BEAGLE's audited CPU subset, system zlib, the C++ standard library and OS libraries.

## System zlib

CMake requires the system zlib headers and library (`ZLIB::ZLIB`). The platform
supplies the version and updates. aioi links the library under the zlib
license and ships no copy. The CLI uses zlib directly for gzip framing,
integrity checks and compression. It requires no external gzip executable.
The macOS Release build linked `/usr/lib/libz.1.dylib` (1.2.12).

## Empirical AA numerical data

LG/WAG frequencies and190 exchangeabilities are embedded from Pyvolve commit
6145db82049941d559c9d7ba9756525fa6419ea1, empirical_matrices.py SHA-256
0b87d6735b5d5e344fe98de3f5c8ab33430aa62a8cb26e0b7a54b154aeaa0ab2.
Only numerical arrays, permuted to ARNDCQEGHILKMFPSTWYV, enter the C++ header.
No Pyvolve code or Python runtime is linked. Its BSD-2-Clause notice is installed;
trailing whitespace in the source license copy is normalized without changing
the terms. Independent uniformization/pruning tests cover both models.

## Runtime guarded AA kernel (2026-10-23)

The existing CPU plugin additionally registers aioi's MIT-licensed20-state
AVX implementation on x86-64 GCC/Clang when both compiler and runtime CPU
support are present. Only its partial/partial override has an AVX function
target; generic code retains the baseline ISA. AIOI_ENABLE_CPU_SIMD=OFF keeps
the generic build. ARM excludes this translation unit. The kernel preserves
the pinned scalar even/odd accumulation order and delegates aliased buffers
to that implementation. Pinned class and dispatch hashes are configure guards.
No upstream AVX/SSE target or external GeneRax implementation is imported.

The SIMD-only prototype passed45/45 Linux native tests and15,091,200 scalar/AVX
bit comparisons. Allocation-recovery and object ISA audits pass after fixing
value initialization and restricting the function target. All96 small-data
processes completed with exact scientific records/tree/trace; paired inference
wall ratio0.610411 on NIG EPYC9654. Large-data and final delivery verification
remain pending; this result does not establish a universal speedup.

The second shortcut detects exact identity transition pairs and computes the
partial product directly, preserving the original positive-zero result and
all category integration/scaling. It retains scalar behavior for aliases and
nonidentity matrices. The generated generic header and own AVX override both
apply it; +I is still a separate likelihood category with unchanged weights.
The combined Linux prototype passes46/46 native tests and18,864,000 exact
scalar/AVX comparisons, including near identity matrices, signed zero, both
aliases and partition ranges. Final delivery evidence is recorded separately.

## Final0.1.4 ownership and closure verification (2026-10-23)

The generated CPU header also repairs pinned setPatternPartitions ownership:
four replacement derivative buffers use scoped owners, allocation is checked,
then old buffers are freed and replacements committed. Original upstream files
remain immutable. The full GNU sanitizer run exposed792,288 leaked bytes in96
allocations despite18,864,000 matching numerical values; repeated partition
configuration now passes the affected strict LeakSanitizer/ASan/UBSan tests.
This cold API is unused by normal native THREADING_NONE inference.

Actual-final Mac Release+references65/65 and full ASan/UBSan52/52 pass (no macOS
LSan claim). GNU Release+references64/64, full SIMD-OFF native46/46 and four
affected strict sanitizer tests pass; original50/51 full sanitizer and failed
logs are preserved. No fresh full GNU51/51 is claimed.3,360 native profile hashes
and48 phase hashes match the same-platform scalar baseline on both platforms;
GNU object auditing confines AVX to the guarded hot function. ARM excludes that
translation unit, with identical active numeric source/dispatch and effective
compiler SDK to the independently timed identity-only prototype. Earlier whole
library text equality applies only before the cold ownership fix.

The final [source/overlay/library manifest](validation/beagle-sequence-kernels-built-files-20261023.json)
replaces the historical build-manifest pointer in dependencies.lock.json. Runtime
installed binaries pass DNA/AA analyses with unusable tool PATH and no loader
overrides on Mac/GNU; this is not a fresh-OS test. No Python/Rust/nwkit runtime,
new external license boundary, upstream SIMD target or GeneRax product source is
introduced. [Final performance and delivery evidence](sequence_kernel_performance_20261023.md)
records successful huge-data confirmation and both refreshed five-method panels;
previous pending paragraphs describe their earlier snapshots.

## 2026-10-25 compact tips and Intel AVX state/partial

The pinned MIT subset is unchanged. aioi now supplies compact states for tips
whose every compressed pattern is one in-range state; ambiguous tips retain
partials. The generated `setTipStates` overlay allocates before replacing its
owner, returns `BEAGLE_ERROR_OUT_OF_MEMORY`, and frees replaced states. The
original downloaded source stays intact. A leaf used as a root materializes
partials for the BEAGLE root integrator.

The existing runtime-guarded 20-state AVX plugin now also implements state/partial
updates, preserving the generic even/odd sum order and disabling FMA. Overlapping
updates retain the generic implementation. No AVX-512 or global ISA requirement
is added. The CPU plugin links `Threads::Threads` itself: this fixes a verified
RHEL8 `pthread_create` loader failure. The same linkage prerequisite is applied
to the frozen timing baseline. No external likelihood-library code is copied
or linked. See the [Intel report](intel_beagle_compact_20261025.md) for source
hashes, measurements, validation and platform limits.


## CPU plugin factory type (2026-10-26)

The generated CPU plugin header and implementation both return
`beagle::plugin::Plugin*` from `plugin_init(void)`, matching the pinned loader's
`plugin_init_func` type. A compile-time type assertion guards the declaration
and definition. The original header SHA-256 is checked before generating the
overlay; the original pinned archive is unchanged. The generated header is an
explicit object dependency and an additional ccache input.

The current source/object/overlay/library closure is recorded in
`validation/beagle-candidate-selection-built-files-20261026.json`. Its reducer
checks that the generated header, rather than the original declaration, appears
in active compiler dependencies. It records actual Darwin arm64 Release and
Linux aarch64 Clang18 ASan/UBSan phases; historical x86 builds are not evidence
for this publication.
