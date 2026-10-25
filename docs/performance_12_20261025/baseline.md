# Baseline and isolation

Published main `2814e623f442e142275b6ba9ccd88cc2b7c87614`, version0.1.6-dev,
is exported by `git archive` before any production edit. Release native checks
pass **55/55**. Baseline executable SHA-256:
`a78e43810322071d4a22233716bd2bda42d58629f4cdd180ec11fb4ddaf0edd7`.

Apple M2 Max, macOS27.0.1 arm64, Apple Clang21.0.0; C++20, `-O3 -DNDEBUG`,
no fast math. Exact compiler flags, pinned BEAGLE paths, commands and file/binary
identities are retained in the raw study's `baseline.json`, source manifest and
`build.json`. Each isolated candidate replaces one translation unit; all other
archive members are checked unchanged. Timing executables have no replacement
`operator new`; separate ordinary builds measure C++ allocations.

The original checkout has extensive unrelated uncommitted work. This study uses
a separate managed worktree and excludes those changes from implementation and
publication. The downloaded specification bundle and its manifest stay intact.

Builds/tests/timing series share the existing local execution lock with other
studies. Waiting is not measured as runtime. A pre-existing long-running
inference and OS/user jobs remain outside this lock: this is a shared-host
experiment, not an exclusive CPU allocation. Noisy differences are insufficient
evidence of improvement.

Raw sources, binaries, failed attempts and process records remain in
`benchmarks/results/performance-12-20261025/` (ignored local evidence). The final
tracked report/evidence retain decisions, denominators and measured limits.
