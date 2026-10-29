# Benchmark evidence publication, 0.1.28-dev (2026-10-29)

This publication preserves the six-method simulation studies, the 200-family
real-yeast comparison, their figures and verification records, and the later
T/X diagnosis. The measurements used **0.1.24-dev**. They are not reruns of
0.1.28-dev. Inputs, timings, failures, denominators and historical versions remain
in the original reports and machine-readable records.

The publication is integrated with main `bfb5a0a70ae60f486699951509bde0deac7a5533`
(0.1.27-dev). Native inference differs only in software-version metadata; no new
optimizer/model behavior or runtime improvement is claimed. The latest completed
standing five-method comparison remains the 0.1.27-dev study linked below.

| Evidence | Scope and retained limits |
|---|---|
| [48-family refresh](dtlx_event_stability_20261027_n48.md) | One DTLX setting; original exact-key GeneRax timing reuse is explicit. |
| [Independent RF comparison](rf_power_benchmark_20261027.md) | 120 independent families, paired 50/100-site profiles, all six methods measured fresh. |
| [Mean DCS](rf_power_mean_dcs_20261027.md) | Matched D-positive denominators; DCS is support, not event accuracy. |
| [Real yeast](real_yeast_benchmark_20261027.md) | 200 families; synteny agreement is external evidence, not complete event truth. Nine strict prediction failures remain visible. |
| [T/X diagnosis](real_yeast_diagnosis_20261027.md) | Post hoc H/G/decoder sensitivity and 388 fixed evaluations. Proposed DL-boundary retention is not implemented here. |
| [Current standing panel](efficiency_publication_20261029.md) | Previously measured 0.1.27-dev all-five comparison; no 0.1.28 timing claim. |

Box plots preserve observations in their statistics while hiding individual and
outlier marks. Visible-whisker ranges, linear wall-time axes, better directions,
point/error-bar alternatives and scientific interpretation remain documented in
the study reports. Figure bytes and their recorded verification hashes are
preserved; this publication does not regenerate or relabel them.

Publication checks passed locally: Release native **79/79**, reference-enabled
**99/99**, scalar native **79/79**, macOS arm64 ASan/UBSan **79/79**, and the
installed version contract with `PATH=/nonexistent`. Development benchmark
checks passed **18/18**, including exact reuse rejection, undefined metrics,
paired bootstrap, simulator orientation and nonextracting archive boundaries.
The review also checked 44 Python sources, 87 JSON files, 108,546 CSV rows,
615 internal links, two delivery hash inventories (40 and 28 files), and all
21 original specification files. Linux/native, Linux LeakSanitizer and hosted
reference checks are separate post-push CI results.

The existing [CMake/CTest delivery entrypoint](../benchmarks/large_aa_full_20261023/delivery.py)
ran through the shared serial gateway. The macOS sanitizer path follows the
existing delivery wrappers with LeakSanitizer disabled on macOS; hosted Ubuntu
retains leak detection. No workflow or required check was weakened.

[Publication receipt, exact source closure and commands](validation/benchmark-publication-20261029/summary.json)
include the fixed pre-push main revision, dependency source, binary hash,
compressed logs and runnable validation drivers. Cold shared-storage data and
complete recovery archives stay in their recorded locations; no cluster jobs or
new small-file workloads were submitted for this publication.
