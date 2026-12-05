# Two site bands for shorter fixed-branch GTR fits

The nonshared x86 GTR+R4 fixed-branch fitter can use two independent BEAGLE bands at even pattern counts from 512 through 766 when eight workers are requested. Admission uses the existing compact-tip payload check. The site likelihoods are combined in their original global order, with the original pattern weights. The native controls exercised the four-band cases at 768 and 1,414 patterns and the existing two- and four-requested-worker gates.

## Native empirical fit measurements

Both loci come from the registered Kew release 4.0 controls with 10,000 species. Locus 4757 contains 585 DNA columns and 584 distinct patterns, with one pattern of weight two. TL17 (4691) contains 552 DNA columns and patterns. Both models used the supplied tree, fixed branches and root, and sequence-only GTR+R4. Each pair used the same eight physical Intel cores on one socket. Both builds report Aioi 0.1.47-dev.

| Locus, job and order | Whole wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| TL17, 134414885, baseline first | 20.67 → 12.26 | 20.49 → 21.12 | 1520.39 → 1526.39 | 2.13% → 0.36% |
| TL17, 134414885, two bands first | 20.38 → 11.92 | 20.25 → 20.47 | 1520.39 → 1526.39 | 4.00% → 0.37% |
| 4757, 134414882, baseline first | 21.16 → 12.22 | 21.02 → 21.60 | 1606.83 → 1612.84 | 1.52% → 2.04% |
| 4757, 134414920, two bands first | 22.50 → 12.91 | 22.30 → 22.70 | 1606.83 → 1612.83 | 7.40% → 0.40% |

Arrows read from the ordinary one-scorer fit to two bands. Both orders on both loci completed 100 logical evaluations with exit 6 at the evaluation ceiling. The paired fitted model, Q, likelihood, tree and raw trace matched. The independent final likelihood was −698,390.9303544053 on TL17 and −760,527.7483123564 on 4757. The cached score matched fresh verification in every run. The effective fitting worker count rose from one to two. Physical matrix uploads rose from 2,059,794 to 4,039,596 and partial updates from 1,029,897 to 2,019,798.

The initial 4757 reverse candidate completed at 12.20 seconds and passed the same scientific checks. Its following baseline exhausted the quiet preview. The fresh reverse job used the same verified runtime and supplied both arms of its comparison.

## Native boundaries and owner recovery

Both GCC Release builds passed 78/78 CTests. Direct controls compared every site and the ordered total on the original alignments and stress weights. They exercised the 510, 511, 512, 514, 766, 767, 768 and 1,414 boundaries, including odd-width bands and worker requests above eight. Fault checks covered BEAGLE allocation, launch, root scoring and model installation. The owner re-used the ordinary exact scoring path after recovering resources and preserved scientific failures.

The integrated macOS Release/reference build passed 111/111 CTests. The same executable completed 560 fresh standing fits with all scientific records equal to the preceding panel. Independent verification checked every fit inventory and peak RSS, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](gtr-shorter-fixed-fit-site-bands-20261205.json.gz)
