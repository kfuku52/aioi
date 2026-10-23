# P06 completed-inference CLI audit

Registered before CLI compilation or measurement and before first kernel-series
results. Run the actual native `aioi infer` CLI for all DL, DTL and DTLX methods
on one deterministic additional audit cohort: four balanced species, eight genes
(two per species), 96 DNA columns from seed 2026102306, JC substitution, fixed
rates duplication=.02, loss=.3 and transfer=0 for DL / .01 for DTL and DTLX.
DTLX eta=.37; DL/DTL eta=0. Keep root search all, root support off, ordered NNI,
one thread, seed=0, max 100 rounds and 100000 evaluations. A nonzero exit,
budget-exhausted status or 120-second timeout stays partial/failed in denominators.

Run one warmup pair and seven alternating measured pairs per model: 48 expected
processes, 21 measured pairs. Use the existing `fair_compare.execute` process
wall/CPU/RSS and inventory collector. Require exact matching scientific run JSON,
excluding runtime, arguments, outputs, git_commit and explicit local-profile
seconds; require byte identity of final tree and search trace. Report whole-CLI
timings separately without claiming speed for short/noisy processes. Save every
sample, input/object/binary/source hashes and the exact toolchain/link commands.
Do not add P04's unrelated BEAGLE guard to this isolated source. The common
five-method suite on the integrated binary remains a parent gate.
