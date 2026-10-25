# Twelve inference-accuracy proposals

[Decisions, evidence and limits](../../docs/accuracy_12_20261025/report.md).
These are development-only tools. Product builds and execution do not use Python.

The recorded Mac study uses the bundled Python 3.12 runtime and the original
checkout's `.bench-deps/dtlx-python` and `.bench-deps/python` on `PYTHONPATH`.
Every build, test, timed series and audit uses the shared execution lock through
`benchmarks/performance_round2_20261023/run_serial.py` from that checkout. Do not
rebuild the baseline or intermediate bounds engine in place. Preserve partial
attempts and use a new output directory for retries.

1. `prepare.py NEW_RESULT_DIRECTORY ORIGINAL_CHECKOUT` records design before
   generation, generates 20 new families/112 inputs, and copies the unchanged
   standing 112 inputs/20 families with source/copy inventories. It writes explicit
   all-five suites. The new result directory must be under this checkout's
   ignored `benchmarks/results/`.
2. Build and test immutable baseline commit `2814e62`. Build the bounds-only
   intermediate state separately. `local_branches.cpp` compares the two local
   branch sets using that baseline library; its likelihood differences are not
   full-search RF evidence.
3. `local_variant.py FROZEN_BOUNDS_BUILD NEW_VARIANT_DIRECTORY` compiles one
   experimental search translation unit and links it before the frozen archive.
   The recorded intermediate main object and core use 0.1.6-dev plus the bounds
   repair. Their hashes are saved. All libraries are copied, and no product source
   is edited. This is an isolated experiment, not an installed inference option.
4. Run `benchmarks/generax/fair_compare.py --suite SUITE --aioi ACTUAL_BINARY
   --generax ACTUAL_GENERAX --cache CACHE --directory NEW_PANEL --no-import` for
   baseline and candidate. Use the same registered fresh suite and cache. Only
   verified exact keys can reuse external results; keep reuse counts/dates.
5. `compare.py BEFORE_PANEL AFTER_PANEL NEW_COMPARISON_JSON` reports paired
   objective and RF differences separately, complete denominators, family means,
   exploratory bootstrap intervals and the registered adoption gate.
6. `delivery.py release NEW_OUTPUT ORIGINAL_CHECKOUT --version VERSION` runs
   native Release, install/version, mathematical-reference entrypoints and the
   standing all-five refresh using its actual newly built binary. `delivery.py
   safety NEW_OUTPUT ORIGINAL_CHECKOUT --version VERSION` runs the full native
   ASan/UBSan suite in assert-enabled Debug with `-g -O1`.
   Both freeze product/test source hashes and stop on failed checks. macOS leak
   detection is disabled; do not describe this as Linux leak validation.
7. After all timed commands finish, `audit.py --panel PANEL --output NEW_JSON`
   independently checks exact identities/inventories/commands, RF, schema,
   budgets/trace, DNA pruning and every completed native fixed-state replay.
   Keep its replay directory and checksum inventory.
8. `verify_recovery.py ACTUAL_BINARY NEW_DIRECTORY --installed INSTALLED_BINARY
   --cmake ABSOLUTE_CMAKE` checks the known GTR/HKY input with independent DNA
   pruning and fixed-state replays, then runs the installed version/output
   contract with an empty PATH and no loader overrides. These two numerical
   regressions are not an independent accuracy cohort.

The first local-variant compile failed because the experimental parent index
needed an optional dereference. Its directory/log is retained; the second
attempt contains that correction without changing the proposed branch set.
Final publication must use the product source and actual final binary, not a
successful intermediate experiment. Common wall ceilings are not matched
consumed time, CPU or likelihood-evaluation counts. All timings are descriptive.
