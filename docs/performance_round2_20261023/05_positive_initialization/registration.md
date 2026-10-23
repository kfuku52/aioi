# Proposal 05: remove redundant positive-recipient initialization

Registered 2026-10-23 before compilation, correctness tests, or timing.

Scope: only `detail::PositiveRecipients::means` in the frozen round-two source.
The independent positive-subtree reference remains independent of the optimized
recipient implementation. Preserve every subtree addition, sibling addition,
descendant addition, long-double division, and traversal order. Replace clearing
all incomparable scratch with resizing plus an explicit root boundary zero, and
replace clearing output plus conditional assignments with resizing plus an
unconditional assignment of the same division or positive zero. No public API,
model/search default, or scientific arithmetic is changed.

Expected effect: fewer scratch/output stores in repeated positive-recipient calls.
This operator is a reference-verification path; kernel improvement alone establishes
no default inference/whole-CLI speed claim. Constructors and fresh-call allocation
are measured separately from warmed repeated calls.

Correctness gate, fixed seed 2026102305: compare the actual frozen and candidate
production operators bit for bit, including counts, for every tip count 1..1000,
balanced and comb binary trees, shuffled node IDs (including nonzero roots), and
both descendant modes. Inputs cover positive/negative zero, tiny values, large
values, unequal magnitude, and deterministic positive random values. Exercise
repeated calls, empty/reused/oversized output, public values/output alias, incorrect
input lengths with numerical exit code/message, recovery after that exception,
and fresh-call allocation failures at each allocation followed by retry. Check
small cases additionally with explicit recipient membership, independent counts,
and compensated positive sums. Run ASan/UBSan on the same harness if available.
All fixed outputs and errors must agree before timing.

Timing cells: balanced/comb, tips {1,2,8,50,100,500,1000}, descendants {false,true};
28 cells with deterministic seed above. Each uses the actual production operator,
reused vectors and unequal positive magnitudes. Kernel loops are calibrated using
the frozen baseline toward 0.10 seconds per process, then held equal for both
versions. Record one warmup pair and seven alternating baseline/candidate pairs,
all raw samples, command, source/binary SHA-256, kernel wall and process CPU, process
wall and total CPU, peak RSS, and warmed allocations. Record fresh construction
and first invocation separately. Compare median paired kernel wall ratios; a
candidate needs >=5% reproducible affected-cell reduction, or >=1 hot allocation
removed with no representative regression >3%, as required by the common protocol.
Report all cells, including no benefit/regression/tiny-input noise. A second
independent seven-pair series is required before adoption. Driver hash output and
checksums must match exactly for every pair. No timing-based input/cell selection.

All study compilation, verification, sanitizer tests, audits, and timing commands
use the common `run_serial.py` lock, at most two compile jobs, without nested
locking. This shared host has other user/OS activity. Integrated inference tests,
reference tests, and the five-method comparison are owned by the parent task after
any proposed integration. This agent does not edit product files or Git history.
