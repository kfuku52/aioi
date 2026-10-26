# Traversal locality performance (0.1.20-dev)

Four loop interchanges align sequence message/profile traversal with existing site/category/state storage. Against published base `2d65b50f211d09d337326bb9383f6f226c685f3b`, the best fixed branch-profile workload (GTR+G4+I, 64 leaves/512 sites, balanced) has wall/CPU ratios 0.91929/0.91932, 8.07% shorter wall time. JC local kernels can regress by 3.13%. Complete standing inference timings remain descriptive; general or maximum-scale inference speedup is not established.

Release native 66/66, reference-enabled 81/81 (including 15 development references), SIMD-OFF 66/66, Debug-O1 ASan/UBSan 66/66 pass. macOS LeakSanitizer is unavailable; Linux/x86 safety and timing are separate. Install/version contracts pass. All 21 original bundle files and the manifest match the publication predecessor byte-for-byte.

State sums and normalization retain their original arithmetic order. The x86 fixed-row category dispatch, public APIs, formats, search settings and model scope are unchanged. The isolated control replaces only the sequence translation unit, retaining candidate version metadata, compiler flags, core archive and BEAGLE libraries; its link map excludes the candidate object.

The exact IEEE audit completes 48/48 processes; all cached/full profiles, coefficients, scales, likelihoods and derivatives agree, including changed parameters, workspace release and zero/short edges. Every one of 84 measured kernel pairs and 35 measured CLI pairs has matching scientific output and work.

Apple M2 Max/macOS, AppleClang Release, one CPU worker, shared host. Build/test/timing series use the common execution gateway. Each kernel excludes a process warmup; all comparisons exclude one outer warmup pair and retain seven alternating pairs. Ratios are candidate/control paired medians; peak RSS does not measure retained owned bytes. CPU time rounded to zero does not establish a speedup.

| Model | Leaves/sites | Shape | Wall ratio | CPU ratio | Peak RSS ratio |
|---|---:|---|---:|---:|---:|
| JC | 16/256 | balanced | 1.02120 | 1.02442 | 0.99095 |
| JC | 16/256 | ladder | 1.02790 | 1.02811 | 0.99545 |
| JC | 64/512 | balanced | 1.03131 | 1.03111 | 0.99840 |
| JC | 64/512 | ladder | 1.01101 | 1.01012 | 0.99401 |
| GTR+G4+I | 16/256 | balanced | 0.94396 | 0.94439 | 1.00220 |
| GTR+G4+I | 16/256 | ladder | 0.96197 | 0.96216 | 1.00222 |
| GTR+G4+I | 64/512 | balanced | 0.91929 | 0.91932 | 1.00050 |
| GTR+G4+I | 64/512 | ladder | 0.93653 | 0.93666 | 1.00046 |
| LG+G4+I | 16/256 | balanced | 0.98520 | 0.98488 | 1.00075 |
| LG+G4+I | 16/256 | ladder | 0.98529 | 0.98483 | 1.00075 |
| LG+G4+I | 64/512 | balanced | 0.95658 | 0.95662 | 1.00000 |
| LG+G4+I | 64/512 | ladder | 0.97215 | 0.97150 | 0.99988 |

| Whole CLI | Exact measured pairs | Wall ratio | Status including warmup |
|---|---:|---:|---|
| aioi_DL | 7/7 | 0.99453 | {'success': 16} |
| aioi_DTL | 7/7 | 1.00907 | {'success': 16} |
| aioi_DTLX | 7/7 | 1.00005 | {'success': 16} |
| bounded GTR+G4+I | 7/7 | 0.98178 | {'baseline': {'partial': 8}, 'candidate': {'partial': 8}} |
| bounded LG+G4+I | 7/7 | 1.00125 | {'baseline': {'partial': 8}, 'candidate': {'partial': 8}} |

The bounded DNA/AA fixtures have 32 species/64 genes/512 sites, fixed parameters, one round and 300 evaluations. All 32 commands retain exit6/budget_exhausted status. These are matched partial prefixes, not converged ML inference or a new accuracy cohort. Whole-command wall regressions must stay within 3% and supplemental median peak RSS within 10%; all registered gates pass. No RAM saving is claimed.

The actual 0.1.20-dev executable refreshes all five methods: 560/560 success, 112/112 common inputs, 20 existing families, reuse/import0. Status denominators: `{'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}`. All methods were fixed before outcomes. The panel has one repeat and 60s whole-command ceilings, 500000 native evaluations, 100 rounds/K24/SPR5/seed0. Family means receive equal weight. Equal wall ceilings do not match consumed CPU or evaluation counts and tool-specific stopping rules remain distinct. No cross-tool speed superiority or new accuracy cohort is claimed.

| Method | Success/planned | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.12999 | 0.17474 | 11.2607 |
| GeneRax_DTL | 112/112 | 0.09807 | 0.18138 | 11.3098 |
| aioi_DL | 112/112 | 0.13355 | 0.29985 | 6.5646 |
| aioi_DTL | 112/112 | 0.10458 | 0.30289 | 6.5890 |
| aioi_DTLX | 112/112 | 0.08661 | 0.91872 | 8.1285 |

Independent audit checks: `{'planned_slot': 560, 'execution_key_inventory_row': 560, 'resource_receipt': 560, 'independent_RF': 1120, 'GeneRax_output_contract': 224, 'native_schema_default_ML_JC_final_DTL': 336}`; maximum independent JC error 1.18e-11.

[Delivery receipt](validation/traversal-locality-20261026/receipt.json) · [Exact source difference](validation/traversal-locality-20261026/control.json) · [Five-method audit](validation/traversal-locality-20261026/five-audit.json) · [Evidence inventory](validation/traversal-locality-20261026/manifest.json) · [Reproduction protocol](../benchmarks/traversal_locality_20261026/README.md)
