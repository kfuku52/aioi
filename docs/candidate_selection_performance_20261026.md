# Candidate selection performance (0.1.19-dev)

Refinement and rescue now rank only the prefixes consumed by search: K/4/4 and 32/8/8 entries, respectively. `std::partial_sort` replaces full stable sorting; full prefixes use `std::sort`. The index array remains O(N), while bounded sorting takes O(N log K) comparisons without stable-sort scratch storage.

Explicit descending tie keys preserve the inherited stable-sort transcript: objective/ordinal; sequence/objective/ordinal; reconciliation/sequence/objective/ordinal. Original ordinals sort ascending. Each score comparison checks both directions before proceeding, preserving ties, signed zero, and infinities. Ordered union, deduplication, and exploration are unchanged. Local-MSC retains its separate stable-sort path. Every helper call validates all three scores before changing indices, including zero-entry requests; NaN produces numerical error exit 4. Scientific objectives, model mathematics, likelihood, and reconciliation are unchanged.

## Delivered correctness

Publication predecessor: `4d037f7f52777900b8e9d5dc4838647b144e23b8`. Version: `0.1.19-dev`. Release verification completed 2026-10-26T11:56:29.070035+00:00. Installed binary SHA-256: `a09245e5cd0b35d39d49e56ede751a4518d21ff1225d63ea6e901e505e442960`. Native C++20 builds remain independent of Python at runtime; Python reference checks are development-only.

The paired timing baseline is the published 0.1.18-dev source **plus two shared correctness repairs**: the CPU factory function type and sequence-parameter best-state retention. Candidate and control share identical repaired CMake, optimizer, and regression-test files. It is a matched corrected control, not a byte-identical build of published main. The paired comparison isolates prefix ranking and version metadata under those common repairs ([control record](validation/candidate-selection-20261026/control-repairs.json), [publication scope](validation/candidate-selection-20261026/publication-scope.json)). The [three-file repair patch](../benchmarks/candidate_selection_20261026/common_repairs.patch) reconstructs that control from `4d037f7f52777900b8e9d5dc4838647b144e23b8`.

Sequence fitting now retains every strictly better evaluated state in its two best-state callbacks. Previously a `+1e-8` retention threshold could discard a valid 2.883837169e-09 endpoint gain even though the bounded optimizer selected that better state. The added near-bound regression has a strict gain below `1e-8`; it fails with the previous retention logic and passes with the repair. Bounds, stopping tolerances, update-count thresholds, budgets, and input assertions are unchanged. The [two-condition patch](validation/candidate-selection-20261026/strict-best-fix.patch), [before/after proof](validation/candidate-selection-20261026/strict-best-proof.json), and [exact final-source unit proof](validation/candidate-selection-20261026/strict-best-final-unit.json) preserve that distinction.

release/native-tests: 66/66 passed; release/reference-tests: 81/81 passed; safety/native-tests: 65/65 passed; scalar/native-tests: 66/66 passed. Release/scalar installation and version contracts passed. The Linux Clang safety build passed with AddressSanitizer leak detection and UndefinedBehaviorSanitizer halt-on-error enabled. These establish the recorded build/test coverage; performance timing used Apple M2 Max; macOS-27.0.1-arm64-arm-64bit; one worker.

The portable regression covers 5,762 ordered-prefix/union comparisons and 180 NaN rejection cases. The standalone driver passed 361,782 ordered-prefix/union comparisons and 180 NaN checks, including ties, signed zero, infinities, empty/full/oversized prefixes, rescue, and exploration. All 24 fresh paired CLI controls, including warmups, preserved scientific run records, tree bytes, and complete search transcripts after removing version/timing metadata.

[Delivery evidence](validation/candidate-selection-20261026/delivery-summary.json) retains source fingerprints, command results, test counts, binary/library fingerprints, and timing start dates. The [standing audit](validation/candidate-selection-20261026/five-audit.json) and [AA audit](validation/candidate-selection-20261026/five-aa-audit.json) verify exact execution keys, complete output inventories, independent RF, model/rate contracts, native schemas and evaluation budgets, independent sequence likelihoods, fresh fixed-state replay, and the unchanged original bundle.

Earlier configurations remain unsuccessful and excluded from this delivery: A was an abandoned GNU/Linux arm64 composite with a 60-second `ml_bounds_contract` timeout; B failed Clang function-type UBSan checks in the CPU plugin factory (29/65 passed, 36 failed); C18 included the factory repair but failed `parameter_bounds_correctness` (64/65 passed, one failed). Their results are retained in [validation history](validation/candidate-selection-20261026/validation-history.json) and do not contribute to the current pass counts. Current completion is established only by the fresh 0.1.19-dev receipts above. No predecessor CI success is asserted here.

The first post-timing C19 analysis attempt also failed: a missing development-only import stopped it before any row checks. The auditor was repaired to use the existing published independent AA pruning helper and the same SciPy Gamma/+I calculation; numerical acceptance criteria were retained. Binaries, libraries, inputs, and timing rows were unchanged. The [original failed ledger](validation/candidate-selection-20261026/delivery-steps-before-audit-repair.json), [import log](validation/candidate-selection-20261026/audit-import-failure.log), [original auditor](validation/candidate-selection-20261026/audit-before-import-repair.py), and [repair receipt](validation/candidate-selection-20261026/audit-import-repair.json) preserve that unsuccessful attempt. Successful retry receipts use auditor SHA-256 `d7b31e52485db4dd6536bff1b4984c3f5d7218bc513e02e2b8fd66c0f1bf9734` and a separate log; the failed preflight is not counted as a passed audit.

The CPU plugin factory declaration and definition now match the loader function type, with a compile-time type assertion. The [actual build closure](validation/candidate-selection-20261026/beagle-built-files.json) verifies the generated header was compiled.

The pre-timing [input equivalence proof](validation/candidate-selection-20261026/input-equivalence.json) passed all 570 input-role byte/hash comparisons across 114 registered inputs. Complete ordered dataset rows matched the published collector without normalization; registered manifests, input inventories, and inference contracts were preserved.

## Historical isolated selection kernel

The recorded 2026-10-26 JST experiment used Apple M2 Max, macOS-27.0.1-arm64-arm-64bit, C++20 `-O3 -DNDEBUG`, one worker, one harness warmup pair and seven alternating measured pairs per cell. Each driver process also performs an untimed local warmup. Baseline-only calibration selected fixed loop counts before comparing variants. All 24 cells completed: N=100/1,000/10,000/100,000; K=4/24/32; tied and dense random scores. Timed work includes NaN validation, prefix ranking, ordered union, and checksum; score generation is excluded.

Candidate/baseline median ratios were 0.0221–0.4936, or **50.6–97.8% shorter isolated selection-kernel time**. This is historical kernel evidence matching the delivered helper, not a whole-inference timing or a measurement of this publication binary. [Kernel results](validation/candidate-selection-20261026/kernel.json). Benchmark cohorts use symlinks to the original files; no input or metadata manifest was copied or rewritten ([source mapping](validation/candidate-selection-20261026/input-relocation.json)).

## Fresh paired whole-command control

The prespecified input `inside:dtlx-03-eta0-n100` has 20 genes and 100 sites. It was selected by maximum gene count among inherited 100-site inputs, breaking ties by lexical ID, before timing. All three native models used identical work budgets, one warmup pair, and seven measured alternating pairs.

Here, “baseline” means published 0.1.18-dev plus the shared CPU-factory and strict-best retention repairs described above. These ratios do not measure the effect of those repairs against unmodified published main.

| Native model | Measured pairs | Median candidate/baseline wall ratio | Pair ratio range |
|---|---:|---:|---:|
| aioi DL | 7 | 1.0019 | 0.9873–1.0381 |
| aioi DTL | 7 | 1.0019 | 0.9825–1.0152 |
| aioi DTLX | 7 | 0.9992 | 0.9860–1.0019 |

Ratios below one mean less wall time on this input. This small control does not establish a general whole-inference speedup. [Protocol](validation/candidate-selection-20261026/cli-protocol.json), [paired summary](validation/candidate-selection-20261026/cli-summary.json), and [all attempts](validation/candidate-selection-20261026/cli-attempts.json) retain individual measurements.

## Refreshed five-method standing comparison

Timing host: Apple M2 Max; macOS-27.0.1-arm64-arm-64bit; one worker. Timing start dates are preserved in the delivery summary.

112 inputs / 20 families, 560 planned slots. States: success=560, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0. Reused rows=0. Common eligible input/repetition pairs=112 across 20 families; all-success pairs=112.

| Method | Success / partial / other / planned | Reused | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 0 / 0 / 112 | 0 | 0.1300 | 0.1757 | 11.265 |
| GeneRax DTL | 112 / 0 / 0 / 112 | 0 | 0.0981 | 0.1819 | 11.308 |
| aioi DL | 112 / 0 / 0 / 112 | 0 | 0.1336 | 0.2987 | 6.645 |
| aioi DTL | 112 / 0 / 0 / 112 | 0 | 0.1046 | 0.3048 | 6.642 |
| aioi DTLX | 112 / 0 / 0 / 112 | 0 | 0.0866 | 0.9199 | 8.254 |

[Protocol](validation/candidate-selection-20261026/five-protocol.json), [all rows](validation/candidate-selection-20261026/five-results.json), [full summary](validation/candidate-selection-20261026/five-summary.json), [independent audit](validation/candidate-selection-20261026/five-audit.json).

## Existing AA controls

Both registered LG+G4+I inputs and all ten method/input slots are retained. This run completed 10/10 successfully; timeout=0.

2 inputs / 2 families, 10 planned slots. States: success=10, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0. Reused rows=0. Common eligible input/repetition pairs=2 across 2 families; all-success pairs=2.

| Method | Success / partial / other / planned | Reused | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 18.1934 | 19.242 |
| GeneRax DTL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 17.9607 | 19.719 |
| aioi DL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 15.9669 | 62.008 |
| aioi DTL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 16.1970 | 61.789 |
| aioi DTLX | 2 / 0 / 0 / 2 | 0 | 0.0000 | 35.3378 | 65.320 |

[Protocol](validation/candidate-selection-20261026/five-aa-protocol.json), [all rows](validation/candidate-selection-20261026/five-aa-results.json), [full summary](validation/candidate-selection-20261026/five-aa-summary.json), [independent audit](validation/candidate-selection-20261026/five-aa-audit.json).

One worker; a common 60-second whole-command wall ceiling; aioi total counted-evaluation cap 500,000, 100 rounds, K=24, SPR radius=5, seed=0; one repeat per input. RF, wall time, and per-command peak RSS first average within each family on the common eligible set, then weight families equally. A common wall ceiling does not match consumed wall time, CPU time, or likelihood-evaluation counts. Every status and denominator is retained; verified partial outputs are explicit, while killed/late outputs are excluded from metrics. These inherited cohorts are regression/control comparisons, not a new independent accuracy cohort. Common eligible sets can include verified partial output; all-success denominators are shown separately. One-repeat panels do not establish a general speed ranking between methods. No maximum-scale or cross-platform performance claim follows from these local timings.

Reproduction commands and driver descriptions: [benchmark README](../benchmarks/candidate_selection_20261026/README.md).
