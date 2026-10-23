# Premeasurement methodology amendment 01

2026-10-23, before any compilation, audit or timing. No previous measurement exists.
The queued preparation invocation did not run; its sources and original driver
are preserved in `benchmarks/results/performance-round2-20261023/10_dense_scalar/attempt00_pre_review/`.

Coordinator review identified two preventable methodology risks. Direct compilation
must reproduce the actual common baseline compiler, architecture, SDK, include
paths, defines and warning/FP flags from CMakeCache.txt and aioi_core flags.make.
The timing executable must retain the normal allocator. Global allocation counting
and fault injection are now compiled only into separate `_probe` binaries; their
allocation/failure audits are untimed. Release and sanitizer audits cover both
allocator forms. The timed executable emits `allocations:null` explicitly; the
independent allocation probe supplies the counts. Setup/kernel timing stays split.

No scope, workload, seed, sixteen cells, warmup/pair count, equivalence rule or
adoption gate changed. Old and amended script/driver hashes are preserved beside
this amendment before any build/timing.
