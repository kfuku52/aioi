# Small-tree raw join reuse · 23 December 2026

**Keep for ordinary root profiling.** CPU time fell in 12/12 measured
pairs and wall time in 11/12. Peak RSS rose in 6/12, by up to 31.4%.
Shared host load limits timing precision.

## Full OG0000042 comparison

A was the supplied `9faf7367` snapshot (0.1.60-dev). B changed only the
`undated.cpp` core object (source SHA-256 prefix `1ca3ee91dbe818fe`).
Both used the [original driver and fixtures](root_buffers-20261223.md#reproduction)
on macOS 27.0.1 arm64, AppleClang 21, CMake 3.31.8 Release, `-j3`.

`probe DIR dna|aa 8 2000000 plain` ran all 1,001 edges of the 502-tip,
24-species family with four active workers. Each input had one excluded
warm-up pair and six alternating AB/BA pairs in fresh processes. Cells show
A / B medians and median paired change. Times span root work through
teardown. RSS includes setup.

| Input | Wall s | CPU s | Peak RSS MiB |
|---|---:|---:|---:|
| GTR+R4 DNA | 6.620 / 5.486 (−7.5%) | 22.235 / 19.249 (−13.6%) | 432.2 / 440.1 (−4.1%) |
| LG+R4 AA | 7.282 / 6.173 (−17.2%) | 22.816 / 19.401 (−14.0%) | 557.4 / 607.3 (+5.4%) |

All 12,012 measured rows matched byte for byte. Edge 424 won on both
inputs. DNA charged 23,687 trials and skipped ordinals 360 and 361.
AA charged 23,499 with no skips. Scalar replay confirmed all 2,000
retained fits after removing nine grid charges each and ruled out both
skips as improvements. Budgets 1, 421, 41,040 and 41,041 also matched.

Separate instrumented passes counted 9,305,219 DNA and 9,032,883 AA
refills. Join and hit counts matched. Each worker matched A at teardown
on cache bytes, evictions and estimated working storage, with 3,840
inside/raw entries, 256 projection slots and 8,192 directions.

## Safety and checks

Only private workers on certified free-η root scans qualify, with positive
transfer and η, 31–62 species nodes, 127–1,997 gene nodes, default cache
limits and no memory plan. Pool dispatch is unchanged. A full LRU can
recycle its first row if raw and solely owned. Live terms prevent reuse.
Dense dimensions preserve the charge. The join overwrites every count
and right-hand side entry before solving and assigns a fresh token.

The new test checked 480 evaluations at two rate settings against uncached
scores and ordinary cache accounting across limit changes. Scratch checks
counted 23,258 refills, verified overwrite of poisoned rows and caught
a deliberately stale token. An extra owner blocked all 4,591 attempts.
Failed refills dropped the row and charge. Retrying on the same worker
matched cold scores. At budget 421, injected allocation failure replayed
all 29 scalar rows per input. Numerical failure propagated without output.

Release passed 85 native and 20 reference CTests. ASan/UBSan passed
`inside_reuse`, `root_stream`, `directional_root`, `model` and the scratch
failure checks. The scaled `probe --self-test` passed under ASan/UBSan
and separately under TSan (AppleClang, `-O1 -DNDEBUG`).

Linux, 10,000-tip runs and end-to-end speed remain unverified here.
Integration owns the five-method comparison and shared status updates
for M4/M6 and RQ-06, RQ-09, RQ-11, RQ-17, RQ-20.
