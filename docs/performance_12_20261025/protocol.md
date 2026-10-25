# Twelve runtime proposals, 2026-10-25

The user requested twelve proposals, one separate subagent assessment per
proposal, deeper investigation of promising changes, and a push of validated
improvements to main. Baseline: published main
`2814e623f442e142275b6ba9ccd88cc2b7c87614` (0.1.6-dev). The original checkout's
unrelated dirty changes are excluded and preserved. Original spec files do not change.

Registered proposals, before measurement:

1. Borrow root partial/scaling arrays instead of copying them.
2. Compute category log weights once per shared-root evaluation.
3. Cache zero-rate category dot products across edge-length trials.
4. Hoist repeated eigenbasis square roots in edge-profile preparation.
5. Use bounded transition-decay scratch for 20-state models.
6. Skip recipient aggregation in zero-transfer DL joins.
7. Reuse recipient means for repeated inside operands.
8. Precompute tree-transfer division reciprocals.
9. Traverse SPR neighbors without copying adjacency vectors.
10. Snapshot the two old-root children without a heap allocation.
11. Reserve exact binary canonical-Newick output capacity.
12. Reuse quasi-Newton iteration work vectors.

Each numbered assessment may reject its premise or identify a compatibility
problem. Static rejection does not require a benchmark or imply a speed result.
Agents prepare isolated patches; only the coordinator changes production.

## Measurement and adoption gates

Use Apple M2 Max, Apple Clang 21, C++20 Release `-O3 -DNDEBUG`, pinned BEAGLE
and one inference worker. Builds/tests/timing series use the existing shared
local execution lock. An unrelated long-running inference continues; no
exclusive-machine claim. No study builds/tests/audits overlap its timings.
Compile candidates against an immutable baseline; retain failures and raw results.

Use affected kernels with small/medium/large inputs and balanced/ladder trees
where relevant. Warm up, then use seven alternating before/after pairs. Make
each process long enough to avoid startup-only conclusions. Record wall, CPU,
peak RSS, commands, source/binary/input identities and all outcomes. Compare
full outputs/work counts, with exact floating-point records for unchanged
arithmetic. Changed arithmetic requires independent boundary validation.

Adopt repeatable benefits: at least 5% median paired affected-kernel wall
reduction with at least 6/7 improving pairs in a representative cell, or a proven
allocation reduction with repeatable measured wall benefit. Reject representative
regressions above 3%; noisy/short results require confirmation, not a speed claim.
Kernel and full-inference benefits are separate. Preserve public mutable-data
behavior, errors, candidate order, certificates, ownership and budgets.

Selected changes receive combined exact-work inference controls, repository
CMake/CTest native/reference/ASan+UBSan checks, install/version contracts, and a
fresh standing five-method refresh using the actual final binary. Retain every
GeneRax DL/DTL and aioi DL/DTL/DTLX row/status/denominator. Equal wall ceilings
are not equal consumed time or evaluation counts. Kernel fixtures imply no new
accuracy cohort/model scope.

Before push, bump the development patch version, review intended changes,
refresh remote main, and retain its fixed pre-push SHA for verification.
Do not force-push, create remotes, publish releases or include unrelated work.

## Duration confirmation amendment

The initial37-cell series completes with exact paired fingerprints throughout.
Short-cell wall variation and occasional control regressions prevent adoption
from that series alone. P02/P09/P10/P11/P12 have at least one qualifying benefit
cell and receive an independent confirmation with the same panels and binaries,
seven alternating pairs, and a1.0s baseline-only calibration target (initial0.4s).
Raise the iteration cap from200000 to20000000 so small cells reach that target.
Preserve the initial driver bytes and SHA; do not replace initial results.

P04 fails representative timing/control gates; P05 has a DNA regression and
only5/7 improving AA pairs. Neither advances. Static rejections remain unrun.
The3% regression gate and6/7 repeatability requirement are unchanged. Compare
the separate ordinary-allocation probe fingerprints/work counts as a post-run
audit; the first driver checked their exits but did not compare these probes.
All probe outputs are already saved, so this audit needs no inference rerun.

The final local safety gate retains every native CTest and instruments both
the core and BEAGLE in Debug with `-O1 -g`, assertions enabled, ASan and UBSan.
This is recorded separately from the unmodified hosted Debug workflow. No test,
sanitizer, numerical certificate or assertion is disabled to shorten validation.

## Historical published-main integration attempt

After screening and confirmation, main advanced to
`3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` (0.1.7-dev), adding certified
sequence-candidate frontiers. Preserve that implementation and its tests. The
four selected changes are integrated on this fixed revision and advance the
software to0.1.8-dev. Original2814e62 screening/control binaries remain intact.

Before publication, build/test a fresh3d825c9 Release control. Rerun all23
selected kernel conditions against the actual final combined binary, with the
same inputs, seven alternating pairs and1s baseline-only duration calibration.
Require exact output/work fingerprints, no representative wall median above
1.03, and a qualifying benefit for each selected proposal. Full-inference
controls compare the fresh published-main executable against the combined
executable; they do not mix the older screening base with the integration.
The standing112-input/all-five refresh uses the actual final combined binary.

## Coordinated final integration amendment

Before the historical attempt completed, published main advanced again to
`0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f` (0.1.8-dev). It already contains
the exact P10 fixed two-child snapshot. The new local commit adds only P02,
P11 and P12 on that base. It leaves software metadata at the base version;
the coordinated publication updates it once to0.1.9-dev.

Preserve and complete the already running historical23-cell combined kernel
measurement. Its native/reference/safety/install results remain evidence for
that historical source. Stop its unstarted inference and five-method work.
Do not reuse those checks as final-source results.

The accuracy coordinator integrates the selected speed and RAM commits plus
the HKY/GTR boundary fix, performs native/reference/full safety/install checks
and a fresh actual-final-binary five-method560-slot comparison once, records
all statuses/limits, and pushes the coordinated source to main. The speed
commit supplies `shared_kernel_check.py`: compare actual0ac8c26 and final
Release libraries with17 conditions (P02/P11/P12), seven alternating pairs,
one warmup pair,1s baseline-only calibration, and independent272-process/
17-allocation-probe audit. Keep the same3% wall-regression ceiling and each
proposal's registered benefit gate. Report mixed-build effects as combined
results. P10 remains upstream and is excluded from the new patch denominator.
