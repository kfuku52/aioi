# Proposal 05 third-series registration

Registered after the second-series audit and before any third-series timing.
All original registration/driver/build/run/confirmation scripts, binaries,
first/second samples, commands, and assessments remain unchanged.

The second series did not pass the existing no->3%-regression gate: comb, eight
species tips, descendants enabled has median paired kernel wall ratio
1.030145088894787. Its paired CPU median is 0.9612974429001664; individual paired
wall ratios range 0.80499–1.42326. This is unresolved shared-host wall variability,
not evidence to waive the wall gate or substitute CPU for the registered metric.
No sanitizer or complete public-reference/ML stage ran after the early stop.

Run one final independent series on ALL original 28 cells, with unchanged inputs,
seed 2026102305, actual original Release binaries and driver, one warmup pair and
seven alternating measured pairs. Every loop count is ten times its ORIGINAL
BASELINE-ONLY series-one calibration, equally for baseline/candidate. This targets
about one second per kernel, without selecting cells or deriving duration from
candidate performance. No cell is dropped, no pair trimmed, and no environment
assumption changes. Keep all wall/CPU/RSS/allocation data and exact output gates.

The original adoption gates remain: all third-series representative cells must
have median paired wall ratio <=1.03 and at least one original affected cell must
reproduce >=5% median wall reduction across all three independent series. Every
scientific digest and working-memory estimate must match and warm allocations
must stay zero. If this final series fails either gate, reject P05; do not keep
repeating until acceptance. If both pass, run the previously registered unchanged
standalone consistent ASan/UBSan harness and complete native/sanitized public
reference score/gradient/clone/ML validation. Passing these is still not final
adoption: parent combined integration/native/reference/CLI/five-method evidence
remains required. Kernel results apply to the reference/final-verification path.
