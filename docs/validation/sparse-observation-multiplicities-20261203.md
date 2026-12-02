# Skipping exactly zero label-multiplicity corrections

When joining two gene clades, the independent DTL reference pass accounts for the number of leaf labels from each species. If either count is zero, the two nonzero-argument log factorials cancel and the third term is log(0!) = 0. The new code still stores the combined count and computes all overlap terms in the original order. In the 10,000-copy simulations, more than 99.9% of these species terms were zero. [Census, real and simulated input hashes, timings and scientific output checks](sparse-observation-multiplicities-20261203.json.gz)

All paired commands evaluate the same 10,000-copy GTR+R4/DTL fixed tree, with 1,000 species and 768 nucleotide columns, on one physical core and write 19,997 conditional roots. Every verified pair has identical scientific hashes and work counters.

| Build / host | Earlier wall s | Current wall s | Status |
|---|---:|---:|---|
| standalone / node-bc30b | 46.92 | 43.57 | complete |
| standalone / node-78718 | 40.44 | 37.84 | complete |
| standalone / node-bc30b | 43.00 | 41.46 | complete |
| standalone / node-ec424 | 40.25 | 38.50 | complete |
| combined / node-9ee04 | 38.31 | 36.58 | complete |
| combined / node-aaa52 | 42.08 | 38.31 | complete |

The integrated build passed 111 release/reference and 78 GCC checks. All 560 common scientific outputs matched the previous implementation and all 1,120 independent RF comparisons passed. [Five-method comparison](../five_method_comparison.md)
