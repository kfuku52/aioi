# Store native DNA internal site representatives in a compact slab

The bounded native four-state FreeRate workspace stores exact internal site representatives as 16-bit indices in one contiguous slab. The maximum supported row has 65,536 patterns and a largest index of 65,535. Tips keep their mask representation. The current wide layout handles larger pattern counts and the other likelihood paths. Native pruning receives its existing full-width indices after widening into one scalar buffer or a stable per-row branch-worker buffer. The site class equivalences, representative order, partials and scales remain unchanged.

## Same-work measurements on eight Shirokane cores

The registered simulation contains 10,000 gene copies from 1,000 species. The GTR+R4/DTL input has 768 DNA patterns. All full GTR runs reached the 1,050,000-evaluation limit and returned independently verified exit-6 endpoints. The LG+R4/DTL guard reached 295,000. Scores, fitted models, tree, traces and scientific search work matched. Opportunistic DTL recipient and solve counters varied in the GTR runs.

| Model and job | First arm | Process wall s | Process CPU s | GNU peak RSS MiB | Matched first branch RSS change MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4, 134395123 pair 1, `bd47a706` | Baseline | 150.61 → 129.96 | 450.00 → 451.95 | 2041.12 → 1888.49 | −44.25 |
| GTR+R4, 134395123 pair 2, `bd47a706` | Candidate | 155.98 → 160.94 | 450.84 → 453.33 | 1918.68 → 1890.00 | −44.25 |
| GTR+R4, 134395714, `d165a2e3` | Baseline | 145.61 → 126.16 | 451.24 → 451.97 | 2036.43 → 1872.59 | −44.13 |
| LG+R4, 134395715, `d165a2e3` | Baseline | 93.92 → 90.49 | 382.56 → 381.15 | 1701.77 → 1701.79 | +0.13 |

Values run from baseline to candidate. Both orders and the composed run saved approximately 44 MiB at the matched first DNA branch checkpoint. Whole peak RSS fell by 28.68–163.84 MiB. The unmodified builds showed about 120 MiB of late peak variation between repeated GTR runs. GTR CPU rose by 0.16–0.55%. Wall fell in two pairs and rose in the reverse pair. In the composed run the estimated non-idle core capacity beyond the tested process fell from 23.00% to 14.47%. Whole-wall changes remain sensitive to run order and background activity. The matched branch checkpoint provides the repeatable memory estimate.

## Exactness and boundary controls

The early slab version hit an assertion on an ordinary GTR edge profile because the helper indexed a wide representative row before its LG eligibility gate. The selected patch reads that wide row only within the eligible LG profile path. Native Release and GCC UBSan with `_GLIBCXX_ASSERTIONS` reproduced the state and branch results, including the previously failing call. The exact checks include 63, 64, 65,535, 65,536 and 65,537 patterns, shape rebuild, model and topology rollback, portable and bounded fallbacks, and branch dispatch at one through eight workers. Both latest x86 Release builds passed 78/78 CTests. Independent ordered coefficient probes on packed and dense edges matched for both parsed LG+R4 and LG+R3+I.

The integrated macOS Release/reference build passed 111/111 CTests. The 560 fresh standing fits reproduced the preceding verified scientific records. The standing suite covers 112 inputs and the independent audit checked 1,120 RF values and the process peak RSS of every fit.

## Reproduction

Build the registered baseline and candidate with the same compiler and BEAGLE dependencies. Use the frozen alignments, tree, mapping and CLI arguments and preserve the recorded physical-core placement per pair. The receipt contains the original bounds-failure identity, checked controls, large-run phases, matched-RSS checkpoints, selected-core activity and standing verification. [Machine-readable receipt](dna-narrow-native-representatives-20261205.json.gz)
