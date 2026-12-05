# Kew LG+R4 two-site original-full SPR projection

The original-full two-site projection missed the 5% first-fill gate. On the alternate native placement, the first quiet exact pair increased the inclusive fill from 3.425704 to 3.501998 s, or 2.227%. The registered controller withheld the reverse order. The aggregate roles, full 239,110-placement replay, and whole-inference comparisons were never enrolled.

| HC008 native AB, job 134479092 | Ordinary | Two-site |
|---|---:|---:|
| Inclusive first fill, s | 3.425704 | 3.501998 |
| GNU elapsed, s | 3.85 | 3.94 |
| GNU CPU, s | 13.64 | 13.95 |
| GNU peak RSS, KiB | 671,848 | 671,844 |
| Competing activity | 13.105% | 13.132% |

The sealed binaries ran on Xeon 6966P-C CPUs 8, 10, 11, 12, 19, 21, 24, and 29 on the same socket. Both two-second core-selection windows recorded zero outside activity. Each timed arm independently passed its preview and actual activity limits. Both reproduced the signed 24,271 ordered scores and stable top-16 rank for 2,048 cuts, including the 208 negative-infinite scores. Score-file SHA-256 was `e44f70889c2ae413c6c623c188d1509c41ab91212da58b75ffe10c6aed8a3683`. The paired kernel writes results directly to the existing original full rows. Half-edge projections and placement arithmetic use their existing paths.

## Arithmetic and code-generation evidence

Corrected GNU 13.2 job 134478603 emitted five matrix loads for each initialization and state-loop body, and fed both sites from those registers. It emitted no YMM stack spills, memory-form multiplications or fused multiply-add. All 7,391,992 nonidentity original-full rows matched the two separate ordered projections at all 80 binary64 values and the exponent. The independent primitive matched 40 signed-zero, subnormal, separate exponent and sticky-status cases. Identical FTZ/DAZ controls at MXCSR `9fc0`, explicit memory, and four requested workers all matched their ordinary arms and recorded zero paired rows. The timed run used the signed binaries from this job and did not run the checker.

Initial job 134478232 matched the full-row and placement arithmetic, but GNU emitted two memory-form multiplications per coefficient quarter. A separate FE_UPWARD control stopped the untouched baseline during short-time matrix construction. The gate rejected that build before timing. The single correction retained the same arithmetic and added a GNU AVX register constraint. The corrected fallback control used FTZ/DAZ under round-to-nearest.

## Placement omissions and prior singleton result

HC012 job 134478853 verified both exact warmup outputs, then all 12 two-window admissions failed on its fixed CPUs 0–7. The best paired-window maximum was 59.71% against 15%. None of the four timed observations ran. HC008 was the sole alternate and stopped when the first quiet pair missed the speed gate.

The earlier singleton-column experiment remains held separately. Its untimed check matched 32,169,860 full and 3,384,712 half singleton rows and 239,110 ordered placements. Two eligible direct full-cut orders saved 4.227 and 5.950 s, while the qualified first-round CLI grew from 358.01 to 374.24 s and its midpoint phase grew from 31.563 to 36.086 s. The old and current SPR implementation share git blob `ce1ce2a9bef65061c0b6c82f0ac49123baf3cede`. The two-site candidate changes dense projection coefficient reuse and is a separate experiment.

[Machine-readable evidence](lg-spr-two-site-projection-20261206.json.gz)
