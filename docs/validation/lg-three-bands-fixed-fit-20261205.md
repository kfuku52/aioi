# Three site bands in the 256-pattern LG fit

The x86 LG+R4 fixed-branch fitter can use three independent synchronous CPU-AVX20 double BEAGLE bands of 85, 85 and 86 patterns on 10,000-taxon inputs with eight requested workers. Each band uses two numerical workers for transition preparation. The fit preserves the original globally ordered sum of site log likelihoods. The admission check uses the actual width-weighted number of compact observations. It allows up to 1 MiB of additional modeled compact-tip and transition-matrix payload over the two-band configuration.

## Native equal-work Simulation A fit

The archived protein alignment has 10,000 gene copies from 1,000 species and 256 distinct patterns. Both Aioi 0.1.47-dev builds used sequence-only LG+R4, fixed branches and root, and eight pinned physical Intel cores on one socket. Both orders used the same input, initial model, evaluation and wall ceilings. The columns below read from two to three bands within each pair.

| Job and order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| 134413772, two bands first | 48.28 → 40.51 | 44.410 → 36.519 | 112.11 → 130.75 | 1957.43 → 1966.43 | 1.75% → 0.93% |
| 134413772, three bands first | 48.09 → 40.10 | 44.227 → 36.168 | 111.89 → 129.99 | 1957.43 → 1966.43 | 0.68% → 2.67% |

All four completed fits returned exit 6 at 100 logical evaluations. The fitted model and Q, tree, search trace and independent objective matched, with a final log likelihood of −1,299,514.6145100496. Each arm made 99 parameter-fit likelihood calls. The additional private band raised physical matrix uploads from 4,059,594 to 6,039,396 and partial updates from 2,029,797 to 3,019,698. Effective fitting workers fell from eight to six. Sampled fit PSS rose 8.28 MiB in both orders. Jobs 134413689 and 134413742 stopped during correctness-control setup before launching timed arms.

## Independently verified site scores and owner recovery

Separate direct replays of Simulations A and B matched all 256 site bits and the ordered total, including ambiguous states at both new cuts and nonuniform weights. Each qualified order saved 68–70 ms per warm fit score in Simulation A and 76–78 ms in Simulation B. Direct peak RSS rose 7.5–9.0 MiB. Injected third-band allocation and second outer-worker launch failures drained private work before restoring the ordinary scorer. A modified 256-pattern fixture exceeded the modeled payload limit and reproduced the two-band site and total scores. The ordinary fixed-root workspace also matched after NNI and restoration.

## Integrated executable confirmation

The final source uses the pattern iterator difference type for the four fixed interval positions. A same-directory GCC 13.2 comparison localized the executable code change to the constructor that contains the one-time capacity check. Both native measurement arms used the same archived BEAGLE libraries. Job 134413949 re-ran the registered forward comparison with the final source and matched all scientific results at 100 evaluations. Whole wall was 48.15 → 40.16 seconds, fitting wall 44.151 → 36.256 seconds, CPU 111.96 → 129.87 seconds and GNU peak RSS 1957.43 → 1966.43 MiB. Residual selected-core activity was 0.63% → 0.67%.

The integrated native build passed 78/78 CTests and the data admission and recovery controls. The macOS Release/reference build passed 111/111 CTests. The same executable completed 560 fresh standing fits, all scientifically equal to the preceding panel. The independent audit checked every output inventory and peak RSS, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](lg-three-bands-fixed-fit-20261205.json.gz)
