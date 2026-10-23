# CI efficiency and Linux repairs — 2026-10-18

Push/PR coverage remains Linux and macOS native Release, Linux Debug ASan/UBSan,
and the separate Python mathematical reference job. CTest runs at most two tests
at once; builds remain two-way. Compiler caches are isolated by OS, architecture,
compiler identity, build role and audited dependency configuration. Superseded
runs are cancelled per event/ref. No untrusted PR executes on a self-hosted runner.
The native install/version smoke and all finding/assertion gates remain.

## Verified failures and fixes

- Linux `paired_recipients_correctness` used an 80-byte-per-node bound assuming
  macOS arm64 long doubles. The bound now derives from the actual six long-double
  scratch lanes and exception-vector capacity, retaining a linear-memory check.
  Scalar bitwise/counter comparisons and independent recipient oracles remain.
- BEAGLE `PluginInfo` leaked on optional missing-plugin probes. A SHA-verified
  generated overlay keeps it in a unique owner until map insertion succeeds.
  A dedicated 32-probe regression checks exception propagation under LSan.
- BEAGLE's CPU destructor freed frequency/weight rows but omitted their two owning
  pointer arrays. A second SHA-verified overlay releases them after the rows.
  Existing sequence preparation/branch and MSC tests exercise repeated lifetimes.
  Original sources and the pinned archive remain unchanged. No likelihood equation
  or inference/search setting changes. The dependency lock records both overlays.
- The reference job omitted DendroPy, and the eta oracle replay hardcoded a local
  development build path. `reference/requirements-ci.txt` supplies the existing
  development-only DendroPy pin; every replay now uses its explicit `--executable`.
- Introducing a previously absent include overlay can leave Ninja and ccache's
  old direct-mode manifest on the upstream header. An explicit object dependency
  and extra-file cache input bind the generated header without disabling caching.

## Local evidence and measurement

macOS arm64, 12 logical CPUs, AppleClang and CMake 3.31.8: native Release plus all
reference/benchmark-enabled tests passed **58/58**. Linux x86-64 Ubuntu 24.04/GCC
13 in a dedicated container capped at two CPUs and 8 GiB reproduced the old
paired-workspace and leak failures. The repaired focused LSan/ASan/UBSan checks
passed **4/4**, with `detect_leaks=1:halt_on_error=1` and UBSan halt-on-error.
The GitHub matrix remains the exact platform integration check.

On the same fixed Release build, after a full warmup, three alternating trials
per setting all passed the same 58 test names and assertions:

| CTest concurrency | Median wall seconds | Range seconds |
| --- | ---: | ---: |
| 1 | 47.23 | 45.56–52.29 |
| 2 | 26.68 | 22.72–26.78 |

The median test wall time decreased **43.5%**. This measures scheduling on
macOS, not monthly Actions billing or the Linux sanitizer speed. Two concurrent
tests can increase peak memory; no aggregate-RSS reduction is claimed.
Reproduce with `ctest --test-dir BUILD --output-on-failure --parallel 1` and
`--parallel 2` on the same unchanged reference-enabled build. Dependency/compiler
setup and build/cache transfer time are outside this test-only measurement.
