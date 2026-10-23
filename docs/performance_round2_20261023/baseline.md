# Frozen baseline and environment

Initial HEAD: `493453e2d3b872087fce01bea299d658a0b4baa7`. The existing dirty source is separately frozen in
`benchmarks/results/performance-round2-20261023/baseline-source/`, with a
SHA-256 source manifest and initial tracked/index/untracked Git inventory.
The initial index diff is empty. No historical result/source is overwritten.

Host: Apple M2 Max; macOS-27.0.1-arm64-arm-64bit; C++ compiler:

```text
Apple clang version 21.0.0 (clang-2100.3.34.2)
Target: arm64-apple-darwin27.0.0
Thread model: posix
InstalledDir: /Library/Developer/CommandLineTools/usr/bin
```

Build uses C++20 Release and the existing immutable BEAGLE source at
`.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412`.
Native configure/build/tests use the repository CMake/CTest entrypoint,
`BUILD_TESTING=ON`, `AIOI_BUILD_BENCHMARKS=ON`, reference tests OFF.
Actual commands and outcomes are stored in `baseline-validation.json`.

This is a shared host. At baseline collection, an unrelated long-running
1000-species/10000-gene inference and other user tasks were active. Study builds, tests, audits and
entire paired timing series acquire the common lock and do not overlap each
other or the preceding delivery comparison. No dedicated-host or multi-platform
performance claim is made. Kernel results do not imply whole-inference speedups.

## Actual baseline result

Configure/build exit0. Release native CTest **57/57 pass**, 75.88 seconds reported
by CTest (75.95 seconds process wall time),
reference tests OFF. Build uses two jobs (128.59 seconds); all commands and logs
are preserved in `baseline-validation.json` and `baseline-{configure,build,ctest}.log`.
This certifies the frozen dirty baseline, not any proposed optimization.
