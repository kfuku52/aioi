# Equal site bands for larger fixed-branch LG fits

The private native x86 LG FreeRate fitter can divide even alignments from 256 to 512 distinct patterns into equal contiguous bands. The previous 256-pattern case remains eligible under the same compact-observation, model, memory, and worker gates. Both band widths are determined from the input, and per-site score storage is bounded by 256 values per band. The original ordered weighted sum, handle ownership and fallback rules apply.

## Kew 472-pattern qualification

The empirical Kew 4471 D2HGDH protein alignment has 10,000 sequences and 472 distinct patterns. Each pair used the frozen initial tree and sequence-only LG+R4 with fixed branches and root. The direct native split compared the full fit with equal 236-pattern and uneven 254/218-pattern bands on the same eight physical cores, in both execution orders. All 472 site values and original weighted totals matched in each of the three model states. The production change uses equal bands. The uneven diagnostic comparison showed a small warmed wall difference alongside different other-core activity, and both split layouts had identical peak RSS in the one-process lifecycle check.

In that lifecycle check, the full owner scored first and released its workspace before private band creation. Both band handles were destroyed before the ordinary full owner was recreated and rescored. All scores and per-site values matched, and the handle ownership log showed no overlap. The full control peaked at 6,146.23 MiB and each split lifecycle peaked at 6,152.23 MiB. Standalone band-only scores had a smaller resident set than the full control, while allocator retention during the complete lifecycle kept peak RSS close to that of the full run.

The source-matched x86 builds passed 78/78 native CTests in both arms. Direct controls exercised Kew 472, retained the Sim A 256 case, and kept odd 471-pattern inputs on their original route. The even 470-pattern control entered 235-pattern half bands and matched all site values, weighted totals and the restored incumbent score. An injected second-handle allocation failure selected the original path and recovered the same independently scored model. These controls exercised the existing owner-side cleanup.

## Matched 100-evaluation Kew fit

The source-matched production pair ran on the same eight Shirokane physical cores with the parent first. Both Aioi 0.1.47-dev binaries reached 100 evaluations, returned exit 6 at `max-evaluations`, and independently verified the same sequence score of −590,825.2029493616. The fitted model and Q, scores, tree, branch lengths and search trace matched exactly. The branch and root were fixed.

| Measurement, job 134410473 | Parent | Candidate |
| --- | ---: | ---: |
| Process wall s | 186.92 | 107.62 |
| Sequence parameter fit s | 178.611 | 98.547 |
| Process CPU s | 195.75 | 199.82 |
| GNU peak RSS MiB | 6,161.21 | 6,167.19 |
| Sampled fit PSS median MiB | 6,159.31 | 6,166.18 |
| Estimated other busy core equivalents | 1.003 | 1.338 |

Observed wall fell by 42.42% in this order, process CPU rose by 2.08%, and GNU peak RSS rose by 5.98 MiB. Both previews reached their window ceiling. Measured other-core activity was higher in the candidate window. Each process reported eight numerical workers and sampled up to nine tasks with progress logging. The additional band made 99 extra physical pruning calls, adding 1,979,802 matrix uploads and 989,901 partial operations. Logical fit and search work counts matched.

The recompiled macOS Release/reference build passed all 111 CTests, and the independent audit verified all 560 fresh standing runs, 336 native search contracts, and 1,120 RF checks. Scientific outputs matched the previous panel. [Machine-readable receipt](lg-larger-fixed-fit-site-bands-20261205.json.gz)
