# Capacity-gated uninterned site bands for short LG+R4 fits

The GNU x86 fixed-branch LG+R4 fitter can split eligible 10,000-tip inputs with 176–255 compressed patterns into two uninterned bands. It requires the fixed-root certificate, eight requested workers and at least 128 MiB of modeled compact-tip savings after charging the extra matrix bank. Odd widths use their actual left and right widths in the capacity test. The existing 195-pattern interned route retains its own admission rule. Each band uses four workers and the final weighted sum follows the original pattern order.

## Native comparison

The registered test used a 176-column slice starting at column index 148 of the Kew Tree of Life release 4.0 locus 4471 with 10,000 species. It retained the supplied gene tree and used sequence-only LG+R4 with branches and root fixed. The ordinary and two-band processes loaded the same sealed BEAGLE libraries and used the same eight pinned Intel physical cores. Job 134421917 passed 78 native CTests per arm and all 22 linked controls.

| Job 134421921, candidate first | Ordinary | Two bands |
| --- | ---: | ---: |
| Whole-process wall (s) | 74.47 | 42.41 |
| Model fitting (s) | 71.409 | 39.550 |
| Process CPU (s) | 84.47 | 89.94 |
| GNU peak RSS (MiB) | 1577.03 | 1498.68 |
| Sampled fit peak PSS (MiB) | 1446.43 | 1496.47 |
| Sampled independent verification peak PSS (MiB) | 1573.51 | 1496.47 |
| Other selected-core activity | 3.72% | 3.92% |

Both reached the fixed 100-evaluation cap and returned verified outputs with exit 6. The model, Q, search work, trace and tree matched exactly. The independently verified sequence log likelihood was −221,982.2915190647. Two 88-pattern bands reduced the elapsed time by 32.06 seconds. The whole-process peak RSS fell by 78.36 MiB while sampled fit PSS rose by 50.04 MiB. The ordinary run reached its highest sampled peak during independent verification.

The preceding broader candidate reproduced the 176 improvement in both orders of job 134421180. Elapsed was 67.51 → 42.21 and 67.53 → 42.13 seconds, with exact scientific results and GNU peak RSS lower by 48.71 and 79.96 MiB. Its separate 255-column slice of the same locus triggered an experimental interned fallback. This increased whole peak RSS by 100.50 MiB in both orders of job 134421181. Both 255 comparisons exceeded the registered competing-activity gap and supplied exactness and memory evidence. Two earlier shared-build attempts produced no timed arms after a control fixture path error and a shell-wrapper error, respectively.

The final uninterned rule keeps the 255-pattern fixture on its original full-width fit. A candidate-only native safety check at eight counted evaluations measured 1279.38 MiB against a preregistered 1305.375 MiB ceiling. The linked controls covered ordinary and banded weighted scores, retained the prior 184, 195, 256 and 472 LG layouts and registered GTR layouts, and exercised allocation and active-worker failure recovery. The safety run uses a shorter evaluation cap than the earlier 255 comparison.

## Integrated build

The integrated macOS Release/reference binary passed 111 CTests and completed all 560 fresh standing five-method fits. All scientific records matched the preceding panel. The audit verified 560 command and output inventories and process peaks, 336 native search contracts and 1,120 RF values. [Standing comparison](../five_method_comparison.md) · [Machine-readable verification record](lg-narrow-uninterned-fit-site-bands-20261205.json.gz)
