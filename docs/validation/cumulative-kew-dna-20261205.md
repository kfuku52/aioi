# Cumulative first-round performance on 10,000 Kew DNA sequences

This eight-core Shirokane pair compares the start of the optimization cycle, `aff12cd5`, with `fd38edff`. Both Aioi 0.1.47-dev binaries were freshly compiled with GCC 13.2 Release and the same BEAGLE source. Each passed 78/78 native CTests. The checkpoint ran first on the same eight physical cores.

The empirical Kew 4471 D2HGDH alignment has 10,000 sequences, 1,416 nucleotide columns and 1,414 distinct patterns. Both arms used the same starting tree, sequence-only GTR+R4, a fixed root and adaptive radius-four SPR staging. Each completed the initial topology round and the independent final verification. Both hit the requested round limit at exactly 1,318,709 evaluations and returned exit 6. The common 2,000,000-evaluation and 900-second wall ceilings allowed both arms to reach that endpoint.

| Measurement, job 134408745 | Goal start | Checkpoint |
| --- | ---: | ---: |
| Process wall s | 325.71 | 215.30 |
| Process CPU s | 531.19 | 549.27 |
| GNU peak RSS MiB | 2,856.75 | 2,666.76 |
| Other busy core equivalents | 0.563 | 0.383 |
| Branch coordinate verification s | 165.776 | 55.354 |
| Edge outside s | 20.125 | 12.158 |
| Sequence parameter fitting s | 52.335 | 52.286 |

Both arms ran 56,938 branch verifications, 56,935 branch updates and 259,094 topology proposals. The model, final tree and branch lengths, search trace, score and search work matched. The independent final sequence log likelihood was −1,523,428.9719694522. All shared counters matched. The two new DTL root counters were zero in the checkpoint's sequence-only run.

Observed wall fell by 33.90%, peak RSS by 189.99 MiB and process CPU rose by 3.40%. Branch coordinate verification fell 66.61%. Both arms met their occupancy preview. The selected cores had lower activity from other jobs in the checkpoint window. This single order measures the same first-round work for two Aioi versions. The independent multi-method runs use a separate protocol.

The receipt records the exact source, executable and input hashes, the command, the affinity, the status and scientific verification, and the process and phase metrics. [Machine-readable receipt](cumulative-kew-dna-20261205.json.gz)
