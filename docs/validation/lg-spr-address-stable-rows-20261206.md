# Address-stable LG SPR site backing held after direct replay

The scratch prototype keeps the original NodeId addresses and arithmetic for the large Linux radius-four LG+R4 scorer under the ordinary projection and memory policy. It allocates the trivial half and source-outside Site arrays in private anonymous mappings and commits pages on first write. It advises away only the half array at fill boundaries after workers have joined. Bounded source-outside storage reuses its mapping without a discard. Failed map or huge-page advice uses the vector; failed discard keeps valid pages that the next fill overwrites before reading. The existing half matrix pool and worker scratch are unchanged. The change stays experimental.

The 10,000-tip, 472-pattern signed replay produced the same 239,110 ordered placements, 1,451 infeasible scores and top-16 rank in every measured arm. The native audit separately reproduced all 590 block and 19,996 cut role-specific scaling-exponent digests. Explicit memory, short caps, active deadline/cancellation, reopen, and injected map, huge-page-advice and discard refusals passed. The independent four-KiB-page geometry projects 26.688 MiB peak mapped payload and 27,989 half-page refault opportunities across all ten fills. Dense backing in the separate observer had added 148.309 MiB resident.

HC014 job 134485696 completed the exact controls and omitted both orders before timing. Its two preview windows in each order exceeded the 1.5 busy-core limit. The one authorized placement-only alternate, native job 134486045, used HC010, GCC 13.2.0 and eight single-NUMA CPUs 3, 4, 6, 11, 14, 17, 19 and 22 with four scorer workers. Both executable and two library SHA-256 identities matched the exact-control job. Both alternate previews qualified. The table shows raw direct results.

| Order | GNU wall s | GNU CPU s | GNU peak RSS MiB | Peak relief MiB | External occupancy on 8 cores | Gap |
|---|---:|---:|---:|---:|---:|---:|
| Baseline first | 33.83 → 33.54 | 129.34 → 128.12 | 667.14 → 542.51 | 124.63 | 0.51% → 6.29% | 5.78 pp |
| Candidate first | 33.49 → 33.51 | 128.10 → 128.07 | 667.14 → 538.16 | 128.97 | 7.90% → 1.94% | 5.96 pp |

The observed within-pair occupancy differences exceeded the registered 5 percentage point gap in both orders. Both orders therefore fail admission for a timing claim. The direct observed RSS improvements are preserved. Candidate minor faults rose from 33,020 to 99,223 and from 33,528 to 99,412, measured process-wide. No arm had major faults. The prototype remains held after this alternate; there is no measured whole-process effect for this implementation. Historical dynamic row-remapping remains a separate experiment with mixed whole-wall results.

The best captured placement score was −580437.30358412291. The complete score/rank SHA-256 is `17e01417322eefc4a19d8aa0c83b569bdef0adc9361b0b65f0c70734168c65f0`. The per-role exponent digest file SHA-256 is `68890fecaeb98c17d375bb2fae8161570a76f1d66846ba9a4bfc729cb075e79f`.

Both replay ELFs and shared libraries verified against `timing.runtime.sha256`. The source archive and translation-unit hashes are in `sources.sha256`. The private prototype patch SHA-256 is `2f4d13ac4be0e5d26fcafdc7b0bb8f57b53281c2995dc11a3f355e45abbac1c6`. The two direct timing pairs did not sample PSS. The separate dense observer had measured +98.875 MiB half and +49.434 MiB source-outside allocation in both RSS and PSS, as sealed in its independent receipt.

[Machine-readable evidence](lg-spr-address-stable-rows-20261206.json.gz)
