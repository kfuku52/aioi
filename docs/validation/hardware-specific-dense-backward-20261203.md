# Two-tile backward substitution on EPYC and Xeon

Two eight-column right-hand-side tiles can share each upper-triangular coefficient load. The captured 1,999-dimensional solve ran 1.19× faster on EPYC. Each column retains its original operation order and independent residual test. On Xeon the unrestricted two-tile algorithm slowed the complete 10,000-copy output. The guarded trial therefore restricts it to AMD family 25, model 17 with AVX-512F. [Source delta, processor signatures, numerical probes, process archives and common suite](hardware-specific-dense-backward-20261203.json.gz)

## Native whole-process measurements

Every process below evaluates the same GTR+R4/DTL tree on one physical core and writes all 19,997 roots. Each complete pair has identical scientific records, rooted Newicks and work counters. The two allocations per platform in the second set were registered after observing the first set. Processes writing additional JSON sidecars are marked in the table.

| Trial | Node | Extra files | Earlier / trial wall s | Earlier / trial backward s |
|---|---|---|---:|---:|
| Unrestricted EPYC | node-09ae2 | no | 48.30 / 44.67 | 19.70 / 16.12 |
| Unrestricted EPYC | node-09ae2 | yes | 50.33 / 46.71 | 19.77 / 15.97 |
| Unrestricted Xeon | node-2565d | no | 39.53 / 42.37 | 13.86 / 17.11 |
| Unrestricted Xeon | node-ec424 | yes | 40.23 / 44.90 | 13.28 / 16.75 |
| epyc | node-bc30b | no | 46.25 / 42.90 | 19.22 / 15.61 |
| epyc | node-f3eaa | yes | 55.12 / 47.80 | 21.58 / 16.37 |
| xeon | node-9ee04 | no | 39.28 / 44.78 | 13.17 / 16.25 |
| xeon | node-e9e14 | yes | 40.86 / 40.31 | 13.47 / 13.22 |
| epyc-replicate | node-bc30b | no | 45.81 / 43.12 | 18.55 / 15.35 |
| epyc-replicate | node-e0a17 | yes | 50.70 / 47.17 | 19.57 / 16.13 |
| xeon-replicate | node-f0a71 | no | 37.82 / 37.71 | 13.23 / 13.15 |
| xeon-replicate | node-78718 | yes | 40.20 / 40.01 | 13.57 / 13.30 |

The captured correctness checks cover one to 65 right-hand sides, one/two/four workers and nonfinite inputs at tile boundaries. The guarded full build passed 111 release/reference and 78 GCC tests. The earlier unrestricted two-tile build also passed 86 Mac sanitizer tests. The guarded binary preserved all 560 common scientific results. The allocation timings in this table are independent of the shared-Mac five-method timings.

Across the final four EPYC pairs the reduction in elapsed time ranged from 5.9% to 13.3%, with a paired median of 7.1%. On Xeon the paired median was 0.4% shorter. One Xeon allocation ran 14.0% slower and three differed by at most 1.4%. The same Xeon allocation also took longer in forward substitution, which is shared by the two builds. The x86-64 Apple Clang compile check passed.
