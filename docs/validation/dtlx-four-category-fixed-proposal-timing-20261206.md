# Native four-category fixed-proposal replay timings

Four-category replay matched all 512 score and floating-point flag checks in the 16 measured processes. Observed elapsed for the GTR+R4 fitting interval fell by 68.32–68.81% and for LG+R4 by 74.21–74.60%. GNU process peak RSS changed by −4 to 0 KiB on DNA and rose 2.00–2.01% on protein. The measurements cover the saved first 32 proposals per D/E panel, with zero qualifying timing pairs under the registered activity gates.

## Work and resource comparisons

Each run replayed one signed stream from the ordinary branch-on DTLX eta-zero boundary fit in a fresh process with GCC 13.2. One or four workers used one full pattern band. The interval started before model installation and included workspace construction, model installs, all 32 scores and workspace destruction. Input parsing, independent full root-payload auditing and tree search were outside that interval. GNU maximum RSS covers the replay process.

| Panel | Native job | Serial fit s | Four-worker fit s | Measured reduction | Actual competing activity | Qualified pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D DNA | 134493885 | 4.86–4.86 | 1.51–1.54 | 68.32–68.81% | 11.24–13.24% | 0/4 |
| D protein | 134493886 | 19.19–19.20 | 4.89–4.91 | 74.44–74.49% | 1.47–13.76% | 0/4 |
| E DNA | 134493887 | 4.75–4.76 | 1.50–1.50 | 68.52–68.53% | 0.42–12.76% | 0/4 |
| E protein | 134493888 | 19.11–19.17 | 4.87–4.93 | 74.21–74.60% | 10.04–12.85% | 0/4 |

The instrumented build passed 78 native CTests. Each panel planned eight arms in two adjacent opposite-order blocks. All first blocks returned exact scores. The second block in each panel failed its quiet preview, omitting 16 arms and eight pairs. All eight measured pairs exceeded the 10% actual competing-activity maximum in at least one arm. The recorded requirement also capped a paired activity difference at five percentage points. These results motivate checking corrected ordinary CLI admission separately. Whole-program elapsed and memory effects remain pending.

[Machine-readable evidence](dtlx-four-category-fixed-proposal-timing-20261206.json.gz) · [First completed fit experiment](dtlx-branch-on-four-category-first-fit-20261206.md)
