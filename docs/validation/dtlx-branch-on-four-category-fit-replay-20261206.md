# Four-category model-fit replay in ordinary DTLX search

All 128 actual model proposals from the four 10,000-copy, 1,000-species D/E panels matched bit for bit. Each captured proposal was replayed in three fresh modes, with serial fitting, category-separated fitting on one worker and four category workers. The matching checks covered the full score, the ordered root-class partial and scale payload, node log masks and floating-point exception flags.

The scratch observer used Aioi source b77285d7, GCC 13.2 and the paired CPU BEAGLE runtime. The ordinary capture kept branch optimization, automatic eta, all roots, SPR and the original large evaluation cap. It intercepted the first 32 actual proposals and ended with the registered capture status. The four-category path retained one full pattern band and the same ordered root accumulation.

| Panel | Corrected native job | Charged proposal interval | Four-worker exact matches |
| --- | ---: | ---: | ---: |
| D DNA, GTR+R4 | 134491590 | 679,942–679,973 | 32/32 |
| D protein, LG+R4 | 134491596 | 625,419–625,450 | 32/32 |
| E DNA, GTR+R4 | 134491597 | 670,327–670,358 | 32/32 |
| E protein, LG+R4 | 134491602 | 601,991–602,022 | 32/32 |

The observer build passed 78 native tests. Initial jobs 134491499, 134491500, 134491502 and 134491503 stopped at setup. Their wrapper expected the scheduler's delivered rank mask itself to contain eight cores. Each corrected job reused the sealed observer and original command, chose eight distinct physical cores within one NUMA node of that mask, and verified the actual process affinity before inference. Each completed archive provided 52 independently verified file checks.

These are equivalence checks over fixed proposal streams. Same-work elapsed, process peak RSS and the complete fitted endpoint remain to be compared under the registered resource rules.

[Machine-readable evidence](dtlx-branch-on-four-category-fit-replay-20261206.json.gz) · [Held-out search and attribution](dtlx-10k-heldout-start-diversity-20261206.md)
