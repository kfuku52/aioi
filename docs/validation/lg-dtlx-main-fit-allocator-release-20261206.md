# Early allocator reclaim in the stock LG+R4 main fit

Job 134488937 passed the registered immediate memory gate. The only trim reclaimed 4,004.80 MiB in VmRSS, rollup RSS, PSS and anonymous memory in 457.528 ms. It returned 1 with six minor faults and zero major faults. Actual BEAGLE_SUCCESS followed release of dense AVX20 handle 3. The branch and pruning owners were closed before the call, with exactly two threads remaining including the original progress logger.

| Checkpoint | Rollup RSS | Rollup PSS | GNU rusage HWM |
| --- | ---: | ---: | ---: |
| Dense boundary owner still live | 4,336,268 KiB | 4,332,011 KiB | 4,332,884 KiB |
| After finalizer and before trim | 4,336,268 KiB | 4,332,011 KiB | 4,332,884 KiB |
| After trim | 235,352 KiB | 231,095 KiB | 4,332,884 KiB |
| Two main fit lanes allocated | 1,298,796 KiB | 1,294,539 KiB | 4,332,884 KiB |
| First main fit score | 3,201,944 KiB | 3,197,687 KiB | 4,332,884 KiB |
| Main fit closed | 3,195,528 KiB | 3,191,270 KiB | 4,332,884 KiB |
| Main NNI before dense owner creation | 3,287,160 KiB | 3,282,901 KiB | 4,332,884 KiB |
| Main NNI after dense tips imported | 4,924,768 KiB | 4,920,509 KiB | 4,917,348 KiB |
| First exact main NNI recheck | 5,394,872 KiB | 5,390,613 KiB | 5,387,364 KiB |
| Before terminal owner release | 5,426,664 KiB | 5,422,405 KiB | 5,419,312 KiB |
| After terminal release without trim | 5,426,664 KiB | 5,422,405 KiB | 5,419,312 KiB |
| Fresh sequence owner destroyed | 5,490,724 KiB | 5,486,465 KiB | 5,485,360 KiB |
| After parameter diagnostics | 5,544,600 KiB | 5,540,279 KiB | 5,740,736 KiB |

The trim ran at the natural release inside the first normal BeagleBands constructor, after the warm initial main score and before the two private 128-pattern fit lanes were allocated. The final natural release left RSS unchanged and invoked no trim. The earlier raw proc-status VmHWM read 4,336,268 and 4,332,884 KiB. GNU rusage HWM stayed at 4,332,884 KiB across the call.

Both actual signed captures are byte-identical, including 276 weighted rechecks, 70,656 site likelihoods, the original candidate order and fitted raw coefficients. The endpoint matched at 81,089 charges, 39,994 roots, 39,992 NNI proposals, two moves, zero branch updates, identical Q/tree/trace and fresh objective −1322412.9725300674. The unaffected solver and cache fields also matched. The raw structured solver statistic was 216,714 versus 215,887 in the original stock observer.

The observed early-probe process consumed 548.46 s GNU wall and 1275.85 s GNU CPU, and peaked at 5,740,736 KiB. The historical unchanged stock observer independently reported 537.20 s wall, 1,259.43 s CPU and 6,306,984 KiB GNU peak. The runs occurred under different timing conditions. A matched whole-process comparison remains pending.

The runtime reused byte-identical BEAGLE libraries. All 29 archive members passed their stored checksums, and a separate local pass over the archived outputs regenerated the same complete native verification receipt. The observer was built in scratch and is separate from the product executable.

[Machine-readable evidence](lg-dtlx-main-fit-allocator-release-20261206.json.gz)
