# Experimental DTLX boundary handoff · 25 December 2026 JST

aioi 0.1.61-dev · snapshot `d7b5e6d0` · M1/M4/M6 ·
[AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3, 6, 8, 10–13, 16 ·
RQ-06, RQ-09–12, RQ-16–18, RQ-20

Applied the [measured patch](../../benchmarks/streamed_spr/dtlx_boundary_share.patch)
with `patch -p1 -F0`. Its SHA-256 is
`a11356cff4ebec2fd06e88a41a89f1cfa83ec26c7a5401158c36b49b50910f0d`.
All 38 hunks applied cleanly, all seven target hashes matched and all 21
specification files matched the preserved manifest. No default changed.
See [usage and receipt fields](../file_formats.md#experimental-dtlx-boundary-handoff).

## When to try it

Use a paired run if the wall limit repeatedly prevents an η trial.
Keep inputs, threads and ceilings fixed and compare the verified objective,
topology and work. The [earlier local trial](dtlx-boundary-share-20261225.md)
reached main search in only one of two measured 90 s Mosaic runs with
`.4`. Both lost likelihood against the default.

The separately reported Linux comparison used `08c625a9` plus this patch
on six 10,000-tip cases with a 1,200 s search ceiling. Incumbent profiles
finished in 12/12 runs with `.4` or `.7` and 0/6 defaults. On large-x1-b
DNA at T = 0, both gained about 917.775 in joint log likelihood J and
retained RF 4. All eight Mosaic and Skew comparisons lost J and worsened
RF. On X1 AA, `.7` gained 334.47 in J while RF worsened from 8 to 10.
These are supplied results pending separate receipts. Matched ceilings
allow unequal elapsed time and evaluation counts. No fraction is generally
recommended. Profile completion establishes neither joint convergence
nor a biological cause for X1.

## Review and local checks

The analysis thread owns the deadline. Worker planning uses the local
remainder. The progress writer reads synchronized global snapshots.
Polling starts after the first score for the local target. Global wall
and CPU stops take priority, in that order. Releasing the boundary
preserves both clocks. Work in flight can overrun. An expired boundary
seed bypasses caching. A winning screened profile takes precedence.

The extra profile keeps the committed tree, substitution model, D/T/L,
MAD weight and η penalties or guidance. A positive improvement must exceed
10⁻⁸ before and after the charged full-tree check. A nonfinite check or
discrepancy above 10⁻⁷ raises a numerical error. The final independent
verification remains outside search. Returning η = 0 keeps the DTLX model.

**Compatibility.** Tested 16 settings each on pristine, patched default,
nonbinding `.7` and forced `1e-15` with 60 s allowed. Each arm had five
successes, ten evaluation stops and one round stop. Patched defaults
matched pristine scores, models, trees with lengths, traces, ledgers and
verification exactly. Nonbinding scientific outputs and charges matched.
The opted-in screened η probe records a round ceiling of one instead of
zero. Coverage included automatic budgets, screened and cached seeds,
`auto-copy`, dated scoring, memory limits, MAD, MSC guidance and GTR+R4.
The README example passed. Conversion search and insufficient work after
guide charges returned exit 3. Three pre-score stops returned exit 6
with zero evaluations and no tree.

**Accounting and topology.** On [seed_eta](../../tests/fixtures/seed_eta)
with JC, `gain.fa`, all roots, seeds off and one round, forced handoff
charged 1 initial score + 16 trials + 1 check + 182 main = 200. It accepted
η = 1. A penalty of 10,000 kept zero after 17 trials without a check.
With 100 rounds and two million evaluations allowed, both arms completed
terminal NNI. Their trees differed by four nontrivial unrooted splits.

| JC run | Evaluations | Returned η | J |
| --- | --- | --- | --- |
| Default | 25,953 | 0.070088 | −335.305887 |
| Forced, two main fits and positive restart | 37,874 | 0 | −335.624297 |

**Clock interruptions.** Requested four threads on 128 tips, JC, 32 DNA
sites. Balanced trees had lengths .05 and one gene per species. Swap the
middle genes in each consecutive quartet and draw each alignment row with
`rng.choices("ACGT", k=32)` from one Python `random.Random(25)` generator.
Of 22 runs, 13 wall and six CPU stops interrupted improving profiles.
One wall stop followed a complete gain before its check. All 20 kept
the boundary score, η = 0 and `eta_estimated=false`. Two verified gains
reached main. At 18 ms with `1e-15`, η = .2 scored −9466.944037 after
two trials but J stayed −9474.036533. Fourteen first-score rollbacks
matched input trees, lengths, rates and scores exactly. Poll positions vary.

**SIGINT.** Interrupted the pristine boundary and patched `dtlx_handoff_eta`
on 256 tips with `--force`. Both processes terminated by signal 2. All five
pre-existing prefix files remained byte-identical. The separate live logs
ended without a completion event. Neither run wrote a new checkpoint.

**Audit.** Among 106 scored CLI receipts, 34 exited 0 and 72 exited 6.
Stdout, run and diagnostics agreed. Checked score sums, splits, trace order,
guide, cached and terminal charges and 102 progress logs. Each result had
one final verification with absolute reconciliation difference below
2.28 × 10⁻¹³. Of 4,009 warnings, 3,538 concerned complete detection.
Pristine fixed `evaluate` replays of 50 returns reproduced the Newick and
matched sequence, reconciliation and objective within 1.82 × 10⁻¹².

## Diagnostic issues and proposed corrections

1. **A partial fit can change η while `eta_estimated` is false.** Use the
   [four-species fixture](../../tests/integration/msc_eta_contract.cmake)
   without MSC guidance. Run JC DTLX ML with automatic η, all roots,
   `--sequence-seed off --branch-optimization off --topology-moves nni`,
   400 evaluations, 100 rounds, 60 s and `.7`. Boundary and main spent
   300 and 100. Main started one fit and completed none. The optimizer
   committed η = 0.3854219605 before returning incomplete. The verified J
   was −76.8734305561. The default returned identical values with the flag
   true. Track committed η updates separately from completed fitting and
   expose partial status. A discarded trial must never count as an update.
2. **A seed deadline can leave an earlier stop reason.** In five of twelve
   screened JC timing probes, `sequence_seed` stopped locally while
   `boundary_stop_reason` remained `no-improving-tested-move`. One more
   deadline fell between stages. Use `reached` and the stage ledger.
   Record the stage or between-stage poll that observed the local deadline
   separately from the incumbent stop reason.

Both findings remain in the exact measured code. Neither required a score
or budget correction in these checks.

## Build and remaining scope

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8, offline BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Used separate build directories,
`BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF`, `AIOI_BEAGLE_SOURCE_DIR`
and `cmake --build "$BUILD" --parallel 4`. Python 3.12.16 drove external checks.

| Focused native CTests | Passed |
| --- | --- |
| Release including CPU, progress, analysis, topology, model, budget, verification and CLI contracts | 32/32 |
| RelWithDebInfo with `AIOI_ENABLE_SANITIZERS=ON` for ASan and UBSan | 15/15 |
| RelWithDebInfo with `-fsanitize=thread -fno-omit-frame-pointer` for CPU, progress and analysis | 4/4 |

Each build emitted 100 compiler warnings, mainly conversions and shadowing.
Release version checking emitted one CMP0054 developer warning. No sanitizer
findings in the tested paths. These runs do not cover every scheduling
interleaving. Full CTest, the five-method comparison, long Linux runs and
integrated reporting are separate work. No speed or convergence claim.
