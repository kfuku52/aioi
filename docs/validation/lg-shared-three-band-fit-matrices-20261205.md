# Shared transition preparation in three-band LG+R4 fits

The native fixed-branch LG+R4 fit can compute one tile of transition matrices for its existing three private BEAGLE bands at 256 patterns. The shared calculation uses the same ordered transition keys and floating-point kernel. It requires matching private fixed-root certificates, handle implementations, model generation, dirty lengths and cache keys. One immutable tile of at most 128 edges is published to the three handles in their original per-handle order. It occupies 1.5625 MiB. All publishers finish before the next tile is reused. Scale operations, pruning, category weighting and the final ordered site sum retain their existing layouts.

## Native equal-work comparisons

Simulations A and B each contain 10,000 protein copies from 1,000 species and use 256 columns and patterns. The GNU Release products in job 134428598 both passed 78 native CTests and loaded the same sealed BEAGLE images. Native timed binaries contain the ordinary application paths. Every qualifying pair used eight identical pinned physical Intel cores, the supplied tree, fixed branches and root, and the same sequence-only LG+R4 fit. All processes reached exactly 100 evaluations and returned verified outputs with exit 6.

| Dataset and order | Whole wall s | Process CPU s | GNU peak RSS MiB |
| --- | ---: | ---: | ---: |
| Sim A 134428598, original first | 40.19 → 34.54 | 130.16 → 96.90 | 1966.434 → 1966.434 |
| Sim A 134428598, shared first | 39.96 → 34.50 | 129.35 → 96.76 | 1964.934 → 1966.434 |
| Sim B 134429486, original first | 39.08 → 34.84 | 127.11 → 95.84 | 1967.934 → 1966.434 |
| Sim B 134429486, shared first | 40.01 → 35.10 | 128.26 → 96.21 | 1966.434 → 1966.430 |

Arrows compare independent preparation with shared preparation. Whole elapsed fell by 4.24–5.65 seconds and CPU fell by 31.27–33.26 seconds in all qualified orders. GNU peak RSS changed by −1.50 to +1.50 MiB. Fitted models, Q, scores, tree, trace, independent fresh verification and physical work matched for each dataset. All comparisons retained 6,039,396 matrix uploads and 3,019,698 partial operations. The earlier Sim B panel and attempted relaunches retain their measured or omitted arms and activity results.

The original direct pilot evaluated two prototypes and kept one bounded tile. The final direct prototype saved 33.25–36.53 ms per changed score across four qualified orders. Two orders fell below the original 35 ms screening threshold. The ordinary fitted cases saved 55.16–59.27 ms in all four orders, CPU fell and memory stayed equal. These results motivated a separate prospective whole-process study. The table reports the qualified full-product timings from that study.

## Actual-product and recovery checks

Untimed native job 134428928 read back 99 × 256 site scores per fixture from the separately sealed timed products. All 50,688 binary64 comparisons matched. The bands remained 85, 85 and 86 patterns. Each shared lane used its ordinary initial generation and then completed 98 generations of shared ordered publication.

Job 134429469 exercised an allocation failure during the second tile after all three handles had finished the first one. Active publishers joined before private handles were finalized. The ordinary owner recreated its matrices and partials and reproduced the 256 exact site scores. A serious BEAGLE error drained the same workers and propagated with the original error and exit 4. The main native release binaries used for timing ran independently of the readback and fault tools.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-shared-three-band-fit-matrices-20261205.json.gz)
