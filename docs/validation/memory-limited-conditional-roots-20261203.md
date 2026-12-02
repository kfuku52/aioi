# Conditional-root likelihoods under an explicit memory limit

The independent verifier can reuse directional likelihoods when the remaining analysis budget covers all of the additional messages. It bounds the optional workspace by the smaller of the caller allowance, uncommitted space in the complete memory plan, and the observed resident headroom after reserving the safety margin. It checks the RSS limit between batches. When the observed working set is unknown or space is insufficient, the verifier scores roots individually. [Code, case definitions, input hashes, individual measurements and output checks](memory-limited-conditional-roots-20261203.json.gz)

## 10,000-copy simulated DNA family

Family C has 1,000 species and 768 sites. Both executables used one physical Shirokane core, GTR+R4/DTL and an explicit 8 GiB Aioi budget. We timed the entire fixed-tree process, including the 2.20 GB report. The external watchdog allowed 180 seconds per executable on both allocations.

| Output | Host | Previous wall s / status | Current wall s | Current peak GiB | Verified roots |
|---|---|---:|---:|---:|---:|
| Output only | node-09ae2 | 180.19 / timeout | 73.33 | 2.75 | 19,997 |
| Output and two JSON sidecars | node-09ae2 | 180.22 / timeout | 77.18 | 2.75 | 19,997 |

The two timed-out controls produced zero bytes on stdout. Each completed run matched the earlier unbounded report on all root likelihoods and weights, every Newick in order, the returned edge and the scientific projection of the run. Baseline completion time under this memory budget remains unknown. The two sidecar files also matched stdout byte for byte in the prefixed run.

## 502-copy empirical plant family

On Triphyophyllum OG0000042, three alternating pairs per cell scored all 1,001 roots. Both programs produced identical scientific outputs on every comparison. Each cell reports the median over three whole-process measurements. All 48 processes finished.

| Model | Reconciliation | Memory limit | Previous / current wall s | Previous / current peak MiB |
|---|---|---:|---:|---:|
| GTR+R4 | DL | 256MiB | 2.207 / 0.182 | 125.3 / 125.3 |
| GTR+R4 | DL | 2GiB | 2.204 / 0.198 | 217.1 / 217.1 |
| GTR+R4 | DTL | 256MiB | 2.231 / 0.192 | 125.3 / 125.3 |
| GTR+R4 | DTL | 2GiB | 2.201 / 0.206 | 217.2 / 217.1 |
| LG+R4 | DL | 256MiB | 2.393 / 0.395 | 131.7 / 131.8 |
| LG+R4 | DL | 2GiB | 2.443 / 0.473 | 336.7 / 336.7 |
| LG+R4 | DTL | 256MiB | 2.368 / 0.395 | 131.9 / 131.8 |
| LG+R4 | DTL | 2GiB | 2.454 / 0.476 | 336.8 / 336.9 |

An initial harness reused a timing filename and stopped after one fit. An unbound retry stopped before any measurement. The final 48-process run used fresh timing filenames and a single bound core. Separate unit checks cover an already committed budget, the safety reserve, sufficient room, and a caller-provided workspace limit. The local reference and sanitizer suites passed 110 and 86 tests, respectively. GCC passed 77 tests. All 560 common five-method executions and 1,120 independent RF checks matched the preceding build. [Five-method results](../five_method_comparison.md)
