# Proposal 8: canonical Newick

The candidate removes recursive `std::function` dispatch and uses two local
strings for binary children. Other arities retain the original vector/sort path.
Child evaluation/output order, quoting, root handling, precision 17 and global
locale remain unchanged. It is an isolated complete `likelihood.cpp` overlay,
linked by replacing that one object in the frozen production archive.

Three retained series each completed all 28 cells with identical strings,
candidate order, visited counts, emitted bytes and output hashes: initial,
independent confirmation, and a further duration confirmation. Each has one
warmup and seven alternating pairs. Allocation counting runs in a separate
untimed invocation, disabled for the measured loop. The duration confirmation
uses fixed multipliers derived only from initial baseline median durations,
targeting 0.5 seconds per baseline cell; its plan/hashes were frozen beforehand.

| Duration-confirmation workload | Candidate/baseline median kernel wall ratio |
|---|---:|
| Canonical, no lengths, balanced/comb 10–10000 leaves | 0.506–0.757 |
| Canonical, lengths, same shapes/sizes | 0.914–1.014 |
| Complete NNI/root streams **plus explicit output serialization**, 10/50/100 leaves, unique/repeated labels | 0.532–0.579 |

The no-length canonical cases improve by 24–49% on this panel. Branch-length
formatting often dominates the length cases; these do not support a blanket
speedup claim. Every duration-confirmation cell stays below the unchanged 3%
regression threshold. The first series' tiny 10-leaf unique NNI cell had ratio
1.113; it remains in the data. Its independent confirmation ratio is 0.609 and
the longer confirmation is 0.578. The longer series resolves that uncertainty
without dropping the case or changing the gate. Both full independent
confirmations have no cell above 3% regression.

The exact-output harness passed single-leaf, arbitrary-arity and unrooted public
trees; exhaustive child permutations through arity 4 and seeded arity-17
permutations; empty/long/quoted/Unicode/duplicate labels; ignored internal labels;
missing, signed zero, denormal, extreme and nonfinite lengths; custom global
number punctuation; invalid root/descendant indices; object edits, root/whole-tree
replacement, actual candidate streams and NNI rollback. Allocation-failure
sweeps without lengths preserve source trees and recover after each exception.
Both old and candidate recursion completed the registered comb-10000 probes;
this is not an unbounded-depth support guarantee.

The initial mixed sanitized/unsanitized archive check failed on libc++ vector
container annotations inside unchanged `CandidateTraversal`. That failure is
retained. A consistent full-core **and BEAGLE** ASan/UBSan build passed the
canonical/fault harness and all four native root-stream, SPR-stream, perturbation
and model tests with container-overflow checks enabled. An initial full-build
invocation named a nonexistent NNI test target; its failure/logs are retained,
and the corrected invocation uses the existing model tests for NNI coverage.
No sanitizer checks were disabled.

The first CLI panel retained 32/32 rejected processes: both binaries reject
`--sequence-seed off` with fixed parameter mode. A recorded premeasurement
correction removes only that invalid option, preserving fixed-mode workloads,
models, inputs, limits and all other arguments. The fresh corrected panel
completed all 32 processes (DNA approximately 0.05 s, AA approximately 0.41 s).
It does not establish a whole-inference speedup. The parent's final aggregation
completed under the shared lock: all three series retain 28/28 cells with exact
outputs/work, both independent confirmations satisfy the unchanged regression
gate, and corrected CLI science/tree/trace is identical in both models. DNA and
AA CLI median paired wall ratios are 1.00203 and 0.99927; CPU medians are unchanged,
with peak RSS approximately unchanged. The initial tiny-NNI regression remains
in the audit. The proposal is ready for the parent's combined integration gates.
The subagent's earlier waiting audit wrapper was cancelled at parent request
(exit 143); the parent completed the saved command successfully, preserving that
history and all earlier failures.

The completed aggregation is reproducible with this command into a separately
preserved result directory when repeating the full study:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/08_canonical_newick/audit.py
```

Reproduction scripts, exact commands, source/binary/input hashes, every raw
sample, protocol amendments and retained failures are under
`benchmarks/performance_round2_20261023/08_canonical_newick/` and
`benchmarks/results/performance-round2-20261023/08_canonical_newick/`.
The shared Apple M2 Max host has possible OS/user activity; study execution was
serialized. Timed results include hashing overhead; candidate-stream results
include public serialization and do not measure generation alone. Process RSS
includes setup and the untimed allocation probe.

No production/shared sources or Git history were changed by this subagent.
Integration, full native/reference checks, five-method comparison, implementation
status and any local commit belong to the parent agent.
