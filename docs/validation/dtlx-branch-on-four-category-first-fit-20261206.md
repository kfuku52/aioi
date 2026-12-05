# First completed model-fit comparison with four category workers

Two of eight registered D arms returned independently verified checkpoints. Both executed serial model fitting. Six arms were omitted at their quiet previews. Zero comparisons qualified, and the conditional E timing panels stayed unenrolled.

| Panel and job | Executed arm | Charged evaluations | GNU wall, s | GNU peak RSS, KiB | Estimated competing CPU |
| --- | --- | ---: | ---: | ---: | ---: |
| D DNA, 134492533 | Baseline, one fit worker | 681,929 | 358.42 | 1,465,064 | 32.70% |
| D protein, 134492534 | Candidate-labelled arm, one fit worker | 626,053 | 435.75 | 1,928,316 | 24.95% |

The D protein arm returned a verified endpoint but its new four-worker route was disabled. The scratch eligibility required sequence seeding to be off. The original ordinary command uses the standard sequence-seeding setting, which is on. The candidate eligibility needs to cover the ordinary search and preserve its sequence-seeding behavior. The prior 128-proposal replay checked the workspaces directly and did not exercise this CLI admission.

The native GCC 13.2 build passed 78 tests. The scratch benchmark kept the original branch-on DTLX ML setup and stopped at the first completed model fit. Both returned exit 6 after the normal independent verifier and export. The measured durations include the work before the fit and final verification. Four-worker elapsed, process peak memory and complete paired fitted-state equivalence remain unmeasured in this study.

[Machine-readable evidence](dtlx-branch-on-four-category-first-fit-20261206.json.gz) · [Earlier native replay](dtlx-branch-on-four-category-fit-replay-20261206.md)

## Corrected entry in the ordinary search

The scratch candidate now requests four category workers once, at the initial model fit of the ordinary eta-zero boundary search. The input command retains the standard sequence seed setting.

The native observer reached actual four-worker execution with one full pattern band for both D jobs. D DNA job 134494724 observed its first score at evaluation 679,942. D protein job 134494725 observed its first score at evaluation 625,419. The ordered tree, root classes, partials and scales, binary64 score, and floating-point flags matched the signed serial captures. Each process reported that the one-shot request had been consumed, and the likelihood owner had cleared it. The scratch observer stopped immediately at that score. The later seed and main stages remained outside this diagnostic.

The candidate-only GNU build passed 78 native CTests. Both result archives supplied 21 independently verified members with the expected eight-core process affinity. Complete-fit equivalence and whole elapsed remain separate questions.

[Native first-score receipt](dtlx-branch-on-four-category-first-fit-20261206-admission.json.gz)

## Complete first-fit equivalence with the corrected entry

Two candidate-only native jobs completed the original first fit with four category workers. Every installed model and scored proposal matched the independently sealed one-worker reference for the same panel. The compute path retained one whole pattern band, and both jobs returned through the ordinary independent likelihood and reconciliation verifier.

| Panel | Four-worker job | Serial science reference | Charged evaluations | Ordered installs | Scored proposals |
| --- | ---: | ---: | ---: | ---: | ---: |
| D DNA | 134495633 | 134492533 | 681,929 | 2,004 | 1,988 |
| D protein | 134495634 | 134492534 | 626,053 | 643 | 635 |

The model, Q, verified score components, rooted tree with branch lengths, trace, and fitted work counts all matched. The default sequence-seed option remained enabled, and the one-shot scope was cleared before the checkpoint return. The two later search calls remained outside the checkpoint. The actual GNU build passed 78 native CTests. This comparison covers scientific equivalence against stored outputs. The candidate and reference were timed in separate registrations, so matched elapsed and peak RSS remain pending.

[Complete native first-fit science](dtlx-branch-on-four-category-first-fit-20261206-science.json.gz)
