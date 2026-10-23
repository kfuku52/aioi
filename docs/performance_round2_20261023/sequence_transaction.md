# Sequence cache recovery found during performance validation

The allocation-failure checks for proposals 3 and 4 exposed a pre-existing cache
transaction defect. The frozen baseline and proposal 3 both returned incorrect
likelihoods after 168 of 421 injected failures. Their error transcripts were
byte-identical. All failures were in the unchanged BEAGLE `evaluate()` path;
the native preparation recovery cases passed. The source test previously existed
as an untracked development fixture but was not registered in CMake, so the
baseline's 57/57 CTests did not exercise it.

`SequenceLikelihood::evaluate()` published each node's `beagle_keys` token while
building its operation list. A later transition-matrix allocation could throw
before `beagleUpdatePartials()` updated that node. Retrying the interrupted tree
then mistook the old partial for the new value. Rolling back to the original
tree first could conceal this defect.

The independent safety patch clears the partial-certification keys and rethrows
when an exception interrupts matrix/partial/root updates. A retry recomputes the
uncertified partials. The original exception is preserved; the mathematical
model, normalization, residual checks, successful arithmetic and output order
are unchanged. This is separate from the proposed direct transition-buffer fill.

Proposal 4 measured its optimization against an identically corrected baseline,
so it cannot attribute the safety repair to transition-buffer performance. The
original failed artifacts, original/guarded/optimized sources and their SHA-256
inventories remain in its numbered evidence directory. The guarded baseline
passes all 421 injected recoveries at both the 160- and 800-position sweep limits;
the initial optimized variant's 48 incorrect recoveries among 141 failures also
disappear with the guard. All 21,160 fixed-work checks preserve their output
digest. These are affected-translation-unit checks; final integrated validation
is recorded separately in the main report.

The new native `sequence_transaction_recovery` CTest injects ordinary C++ `new`
failures into BEAGLE evaluation and native edge preparation for JC, GTR+G4+I and
HKY+G8+I. It retries the interrupted topology/branches first, checks an independently
scaled native pruning likelihood, checks the edge profile, then checks rollback
and a subsequent update. It uses DNA models available in the committed baseline;
AA failure controls remain separately recorded against the pre-existing dirty
working-tree implementation. External `malloc` failures are not claimed covered.

The reproduction command is:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/performance_round2_20261023/transaction_check.py
```

The actual original archive exits 1 with a stale likelihood; the identically
compiled guarded archive exits 0 and recovers all 432 injected interruptions
against independent pruning. Both binaries, commands, logs and SHA-256 hashes
are retained in `sequence-transaction-regression/results.json` under the raw
study directory. Final integrated CTest/sanitizer evidence is recorded separately
in the main report.
