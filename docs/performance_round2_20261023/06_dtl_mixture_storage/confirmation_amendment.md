# P06 confirmation and added cold control

Recorded after the original first series and before any confirmation or added
control measurement. All original results and seven cells are retained.

The first series passed exact successful trace/score/counter equivalence, all
small-case allocation-failure recoveries and six native unit executions, with
49/49 measured pairs and 0/112 timing-process failures. Its kernel medians were
2–26 milliseconds. This is too short to establish small timing differences.

The original `large_dtlx` cell retains a complete root after its first evaluation,
despite severe cache eviction during that first computation: its four calls
produce only one cold mixture traversal. Keep this behavior exactly as registered.
The original seven-cell confirmation uses the same binaries and the preregistered
baseline-only integer call multipliers; one second is a duration target, not a
claim that every cell scales linearly or spends one second in cold mixtures.
Report actual measured durations and the warm-cache interpretation explicitly.

Add one separate eighth control cell, `large_cold`, with 128 species, 128 genes,
rates .02/.01/.3, eta=.37, four evaluations per initial process and cache limits
0 bytes / 0 entries. This causes an actual optimized cold traversal per call,
without switching to the independent numerical backend. Use the original driver
source unchanged as a template, replacing only this additional cell's name and
cache limits in an isolated generated driver. Preserve the original first-series
binary/source hashes. The original audit matrix already includes this exact
species/gene/rate/eta/cache configuration; additionally require exact output hash
and work counters in its own allocation probes and both timing panels.

The added cell has a separate initial panel and independent confirmation, each
one warmup pair plus seven alternating measured pairs: 14 new measured pairs and
32 expected processes. Derive its confirmation integer call multiplier only from
its own initial baseline median, `max(1,ceil(1 / baseline_seconds))`, and freeze it
before confirmation. Keep original numerical/allocation/adoption gates, including
no >3% median regression, and report this new denominator separately from the
original seven-cell confirmation (49 pairs / 112 processes).

After complete passing confirmation, build the full core and BEAGLE consistently
with ASan/UBSan, run the exact/fault/cache driver and five affected native tests,
exercise the added cold control under ASan, then run the separately preregistered
completed DL/DTL/DTLX CLI audit. No container-check suppression or production-source
write is authorized by this amendment. The integrated five-method suite remains
the parent task's gate.

Before any CLI measurement, explicitly require each model's seven-pair actual
process-wall median candidate/baseline ratio (`median_paired_wall_ratio`) <=1.03,
in addition to exact science/tree/trace and completion gates. A larger ratio is
preserved and stops the continuation with an unresolved/rejected status; the
pipeline must not label that proposal as having passed all gates. Short/noisy CLI
timings still do not establish a speedup, even when the regression gate passes.
