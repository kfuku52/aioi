## 1 January 2027 JST · aioi 0.1.79-dev push check

The installed Release build at `9f68072f` and GeneRax 2.1.3 ran the
[registered five-method control](../benchmarks/generax/README.md).
All 112 frozen inputs in 20 families completed for every method.
Each row has zero missing, failed, partial, timed-out or reused fits.
All 560 tree digests, objectives, η fields and accuracy records agreed
with the 0.1.78-dev check below. The independent verifier checked all
560 inventories, commands and process peaks, recomputed RF distances
and family means, and checked the 336 native budgets and traces.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2123 | 11.0295 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2201 | 11.0901 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2948 | 7.7621 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2754 | 7.9902 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6769 | 9.8739 | 0.1716 |

Each family has equal weight. RF is normalized and unrooted. η MAE
covers the 104 inputs with known η. All fits used one worker on the
shared Apple M2 Max, DNA JC, ML, NJ starts, seed 0 and nominal SPR
radius five. Each process had a 60 s wall ceiling. Actual time and
likelihood counts differ. aioi allowed 500,000 evaluations including
a reserve of 29, 100 rounds and K = 24. GeneRax used its own stopping
rule. All five wall means were higher than in the previous run.
These separate runs on a shared machine do not isolate a version
effect. See the [alternating comparisons](validation/release-079-20270101.md)
for the targeted FreeRate and reconciliation workloads.

Run with a new output directory and empty cache.

```sh
python3 benchmarks/generax/fair_compare.py --aioi "$INSTALL/bin/aioi" \
  --generax "$GENERAX" --no-import --directory "$OUT" --cache "$CACHE"
python3 benchmarks/generax/fair_compare_verify.py --directory "$OUT" \
  --cache "$CACHE" --output "$VERIFIED"
```

SHA-256 digests for this check

- aioi `e309cc7b35c72c9460c4aac9fe70c8eab0d4af9670db7fe04a9a87106b9a59ee`
- CPU plugin `8bf9cfe88d359910fd75658a9791efae85da0ca900b5e21c1549a0675f5a457c`
- GeneRax `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7`
- Protocol `1dc69698d364e6f00429c4ba328ae7984176853cdb9e80b11c879e3a3d45e509`

## 1 January 2027 JST · aioi 0.1.78-dev push check

The candidate includes the 31 December SPR, X1 and FreeRate search changes
and the ordered AVX-512 dot product. The
[registered five-method control](../benchmarks/generax/README.md)
ran on the installed Mac Release binary with GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
used an empty cache. The 112 frozen inputs in 20 families produced 560
fresh successes. Each method had zero reused, missing, failed, partial or
timed-out fits. The independent verifier checked the output inventories,
commands, process peaks, RF distances, family means and native budgets.
All 560 tree hashes, objectives, η fields and accuracy records matched the
0.1.76-dev control below. Every timing here comes from the new run, which
shared the machine with other work.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2012 | 11.0252 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2094 | 11.0793 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2837 | 7.7302 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2692 | 7.9006 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6572 | 9.8979 | 0.1716 |

Family-weighted means use the same Apple M2 Max, one worker, DNA JC,
ML, NJ starts, seed 0 and nominal SPR radius five. RF is normalized and
unrooted. η MAE covers the 104 inputs with known η. Each fit had a 60 s
wall ceiling. Consumed time and likelihood counts can differ. aioi used
up to 500,000 evaluations including a reserve of 29, 100 rounds and
K = 24. This regression suite measures small JC searches. It does not
exercise the large-tree paths changed in this version.

SHA-256 digests for this check

- aioi `f04cc3d42854cba96963f5137bb1ca83fc6b9f61a1a82eaa54aea6835740bbd8`
- CPU plugin `74e36c87767aaada1328f339a504e56414da9ef68f99ddb19c8465d250f89f24`
- GeneRax `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7`
- Protocol `b4aaeaa462e9a0a9928da39c4255af2cdd6be9897aaf593ce97155c334a059c4`

## 30 December 2026 JST · aioi 0.1.76-dev with DTLX support replay

The [registered five-method control](../benchmarks/generax/README.md)
ran on the installed Mac Release binary with GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
used an empty cache. The 112 frozen inputs in 20 families produced 560
fresh successes. Each method had zero reused, missing, failed, partial or
timed-out fits. The independent verifier checked the output inventories,
commands, process peaks, RF distances, family means and native budgets.
All 560 tree hashes, objectives, η fields and accuracy records matched the
0.1.75-dev control below. Every timing here comes from the new run.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1832 | 11.0144 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.1898 | 11.0675 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2734 | 7.6731 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2567 | 7.8875 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6412 | 9.7647 | 0.1716 |

Family-weighted means use the same Apple M2 Max, one worker, DNA JC,
ML, NJ starts, seed 0 and nominal SPR radius five. RF is normalized and
unrooted. η MAE covers the 104 inputs with known η. Each fit had a 60 s
wall ceiling. Consumed time and likelihood counts can differ. aioi used
up to 500,000 evaluations including a reserve of 29, 100 rounds and
K = 24. This regression suite measures small JC searches.

After timing, `aioi support --run <fit> --prefix <fresh> --memory-limit 512MiB`
reproduced the two support reports and sampling allocations for 112/112
DTLX records with the expected source digests. The registered fits used
their usual event policy. Separate [directed-transfer checks](implementation_status.md)
exercise `dtx`.

SHA-256 digests for this check

- aioi `3c6f458d7abcc45d041e97d98f269a7dc50ba5d4d01b49f87e9651742b81a3f2`
- CPU plugin `cb5b6efefeab8803d684895bc79c78c2644a1738705e485e8811a03bd983ea81`
- GeneRax `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7`
- Protocol `9cd7147f1a6bc40566bbe92a5164752c63a7de502cc1937a6561cd618e296a85`

## 30 December 2026 JST · aioi 0.1.75-dev push check

The final build after the [Arm DNA SPR change](validation/arm-dna-products-20261230.md) used the
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.75-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2013 | 11.0319 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2060 | 11.0813 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2923 | 7.4796 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2728 | 7.7082 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6800 | 9.8063 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The 112-input control covers small JC searches. See the [10-OG panel](validation/triphy-first-round-20261230.md) and [10k histories](validation/combined-10k-paths-20261230.md) for separate R4 comparisons of the indicated snapshots.

SHA-256 digests for this check

- aioi `04fd6f6c4ae04d4cdff62fbd30716df946482a28cd0c196c3e040e0eb9c45f4e`
- CPU plugin `4be5c85f8ddf041c7bd4e17d7f8d2898ef473af78bf90cdec05410a2fc124b6b`
- Protocol `0fbf7383dab07009f8463a2b4d009dc24c08f92f429ccc022fd3567f20636810`

## 30 December 2026 JST · Four-rate DNA products on Arm

The [paired validation](validation/arm-dna-products-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2048 | 11.0283 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2139 | 11.0854 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2891 | 7.4772 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2718 | 7.7092 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6522 | 9.7503 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The separate 10k GTR+R4 scorer runs check the optimized SPR path.

SHA-256 digests for this check

- aioi `3d8557a1b0dde6ea68848b788b9bce1040e04c67e59e6b5c162e5eead431d776`
- CPU plugin `d579d28f69a426d53014821aebdaf0adc9487d34210161dd0c8a3fd1cc0c28b6`
- Protocol `268329d39ca257d9f345f1f390bf89890187c826accd21519bb735f8927d6cc7`

## 30 December 2026 JST · Four-site AVX DNA normalization

The [paired validation](validation/avx-site-normalization-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1934 | 11.0252 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2061 | 11.0796 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2837 | 7.5539 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2688 | 7.6972 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6685 | 9.7155 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac fallback and full integration control used the installed plugin. Shirokane exercised the AVX path.

SHA-256 digests for this check

- aioi `29d9375670623723163cceeed8721bace0a88ddf4c20e939a1f2a3a1a48ba74e`
- CPU plugin `e56dc2519c3dfa772d5421f7dbefcafb54536a3447fd04417148b87c63d23bd9`
- Protocol `f7273fa18793d5331d8ee919042f65fbff6b2854891253c209956e1cd2fc8d2c`

## 30 December 2026 JST · Two-site LG projections at unscored ancestors

The [paired validation](validation/paired-protein-ancestors-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2941 | 11.0456 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3056 | 11.0952 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3876 | 7.6063 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3712 | 7.7519 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.9460 | 9.7549 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac fallback is a regression control. The AVX-512 time comparison uses Shirokane.

SHA-256 digests for this check

- aioi `01c41ea82c997a6f79075ba791998b68edb1dda096446eeb748bfa38bc6eab4f`
- CPU plugin `06778f90a485836a896f1996e711fd7192309ba98cc5a98ae19f664ffccd4394`
- Protocol `74ed256909bf7990e9a4d889a062c844eb6e85a549120c2bd3df2cd5332058e4`

## 30 December 2026 JST · DNA identity pairs in CPU4 on NEON

The [paired validation](validation/dna-identity-neon-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2161 | 11.0309 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2113 | 11.0791 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2951 | 7.5639 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2775 | 7.8911 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6829 | 9.7854 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This check used the installed NEON plugin. Shared timing is a regression control.

SHA-256 digests for this check

- aioi `c4032d4d0635e5faf8be09335adc7326227458380a56999ac7c9dfc7e7909039`
- CPU plugin `7854a2e3043bc9fde17b9bc53fa991e16bd8e46d1ea96379be1e6b49dd5187e5`
- Protocol `20ca69d04ea967c3d55343f5980ed5da81305058bba1865f9c4f4ef3444d5a79`

## 30 December 2026 JST · AVX identity projections for DNA partials

The [paired validation](validation/dna-identity-pairs-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2513 | 11.0370 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2539 | 11.0985 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3259 | 7.5645 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3187 | 7.8443 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.7602 | 9.7807 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The CPU4 AVX path runs on x86. This Mac result exercises the fallback and common inference code.

SHA-256 digests for this check

- aioi `983510488015c663bca44d41d9cbcc7b41c7357deac9b8dd38b78cff15bc12d3`
- CPU plugin `7eea3fc4fba907b924b2a6c643491d8187a42b24b292442fd6d0cba05528326d`
- Protocol `ad120b99f110f555e2def37b90832254ecbcc5d9bc298cf1b07d6c456c4a4e4e`

## 30 December 2026 JST · Protein partials with one zero-length edge

The [paired validation](validation/single-identity-protein-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3944 | 11.0437 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3976 | 11.0946 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4958 | 7.5854 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4530 | 7.8121 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0751 | 9.6283 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The paired measurements use the same CPU plugin as the candidate here. Shared timing affects both runners.

SHA-256 digests for this check

- aioi `73248ce152054c8102ece7e0befc7cecbf0201e2fec540e89b0bdb79998081a8`
- CPU plugin `f4e2c59fdb08d745b6e3378c2f4b5d1ff0f701764abdb83cfe9857bf2642a95b`
- Protocol `7bce63a320e28db9d083f4923b6c199f787fcf76869daff5d4ac0acfb3434552`

## 30 December 2026 JST · Four independent BEAGLE protein maxima

The [paired validation](validation/protein-site-maxima-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3226 | 11.0443 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3330 | 11.0961 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4153 | 7.5997 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3878 | 7.8394 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.8971 | 9.7339 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Timing reflects shared load and is a regression control.

SHA-256 digests for this check

- aioi `73248ce152054c8102ece7e0befc7cecbf0201e2fec540e89b0bdb79998081a8`
- CPU plugin `42b64b754d1078c136c0db26452befe8e3c0caea38f9db415170cedd97a94cec`
- Protocol `765c55388ffad3a8c9745fd30359c00a52e9b0c1f06f70331c3436332e51b826`

## 30 December 2026 JST · Reusing the cumulative scale slot

The [paired validation](validation/subtree-scale-storage-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3520 | 11.0465 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3632 | 11.0949 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5057 | 7.5766 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4286 | 7.8140 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1170 | 9.7159 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The timing control uses shared hardware and small inputs.

SHA-256 digests for this check

- aioi `73248ce152054c8102ece7e0befc7cecbf0201e2fec540e89b0bdb79998081a8`
- CPU plugin `345da25511dadd98e7f5695b6bbf5f8ee4552396a9d51e9f41ce2796d7af0c9e`
- Protocol `ff60426d59430b894a9d046a73dd0bde905c89164bcafaeb8e3e48cf2118b128`

## 30 December 2026 JST · Wide protein SPR projections

The [paired validation](validation/wide-protein-spr-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3682 | 11.0449 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3643 | 11.0972 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.7733 | 7.5853 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.6274 | 7.8858 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.7259 | 9.7498 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Shared load. The x86-specific change is inactive on Mac.

SHA-256 digests for this check

- aioi `c7f7c5a8175a957de67df1600f5a522bdaa696bc285d7b9df21b299e7a23fdf0`
- CPU plugin `345da25511dadd98e7f5695b6bbf5f8ee4552396a9d51e9f41ce2796d7af0c9e`
- Protocol `71ee6baac256fe9e4c9bc73d8a556373bb758efc18fe53002ada01249b8ec47f`

## 30 December 2026 JST · Transposed residual checks on child pairs

The [paired validation](validation/dtl-early-residual-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3178 | 11.0411 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3312 | 11.0901 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.6387 | 7.5666 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5442 | 7.8057 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.5306 | 9.9117 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Timing reflects shared load and is only a regression control.

SHA-256 digests for this check

- aioi `d2cf01da38737e625d62c977db208b2944ba53d459ce5ab9a17f623417e32e7f`
- CPU plugin `345da25511dadd98e7f5695b6bbf5f8ee4552396a9d51e9f41ce2796d7af0c9e`
- Protocol `6c5dfbe49096575f9c76a656bf3263a3721fd4b002dbdb642f52f6cd6b2e19c9`

## 30 December 2026 JST · Residual check for transfer graft adjoints

The [paired validation](validation/dtl-adjoint-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3131 | 11.0370 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3150 | 11.0932 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.6360 | 7.6005 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5876 | 7.8298 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.5252 | 9.6681 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Concurrent runs affected these timings. The Mac DNA controls use the ordinary solver.

SHA-256 digests for this check

- aioi `f47d8c772522dafc93901e18b2d40aac59a5a77d5df7999620f25473445b6c08`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `ba9fda63d0e1f0febb4caca79c9b09633df0016f0fb87346a723ccb1f09b6d28`

## 30 December 2026 JST · Avoid redundant transfer edge replay for bounded rounding error

The [paired validation](validation/dtl-adjoint-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3487 | 11.0423 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3627 | 11.0962 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4859 | 7.5714 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4591 | 7.7846 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1522 | 9.8598 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other local builds, sanitizer runs and measurements overlapped these timings. The small control tests the fallback.

SHA-256 digests for this check

- aioi `245c020dc525b623ec4c71d7378d31e587b7c26c94568c28e6c1eac90f96d974`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `e04f501a896b40a270c959274f0db9c9ff4837630d8b5cc900e96782e7bdc472`

## 30 December 2026 JST · Known protein states on zero-length tips

The [paired validation](validation/lg-identity-tips-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3313 | 11.0460 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3318 | 11.0944 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4763 | 7.5705 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4781 | 7.8852 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1335 | 9.7689 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other fits and tests overlapped on the Mac. Only the CPU plugin changed in this check. The JC controls use DNA.

SHA-256 digests for this check

- aioi `c7f7c5a8175a957de67df1600f5a522bdaa696bc285d7b9df21b299e7a23fdf0`
- CPU plugin `345da25511dadd98e7f5695b6bbf5f8ee4552396a9d51e9f41ce2796d7af0c9e`
- Protocol `23973c68855fcf777efc51316c190c5a56ba12d5e19635ef2ca12b9b0f8ceb63`

## 30 December 2026 JST · Arm64 protein SPR products

The [paired validation](validation/arm-protein-products-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2958 | 11.0445 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2978 | 11.1000 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3646 | 7.5802 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3272 | 7.8566 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.8197 | 9.7816 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other local fits, tests and sanitizer runs overlapped. The small JC inputs use the DNA fallback.

SHA-256 digests for this check

- aioi `c7f7c5a8175a957de67df1600f5a522bdaa696bc285d7b9df21b299e7a23fdf0`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `7f582c3dbc44d568bd1f0e013f49a3efea90d9c1da56b61f71d8319ff8285d72`

## 30 December 2026 JST · Container-aware workspace estimates

The [paired validation](validation/workspace-headroom-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3586 | 11.0400 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3707 | 11.0996 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5469 | 7.5845 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5108 | 7.8842 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.2814 | 9.7586 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other fits and tests overlapped. The Mac does not read Linux cgroups.

SHA-256 digests for this check

- aioi `c7f7c5a8175a957de67df1600f5a522bdaa696bc285d7b9df21b299e7a23fdf0`
- CPU plugin `345da25511dadd98e7f5695b6bbf5f8ee4552396a9d51e9f41ce2796d7af0c9e`
- Protocol `45477ec590ca81708f2ab2c6af83ffe4ecc800da116b582361bd75941803a088`

## 30 December 2026 JST · Complete warm LG transfer blocks

The [paired validation](validation/lg-full-source-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3160 | 11.0460 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3099 | 11.1011 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4148 | 7.5922 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3882 | 7.8216 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.9732 | 9.5959 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other builds, sanitizer runs and timed checks overlapped on this Mac. These small controls used the fallback.

SHA-256 digests for this check

- aioi `c0cb9482eab7305861b2553f3f2a2091b7baa0b6ebf7bfcc80c8e6da859b9398`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `e863a85e953b3d7f0741c4aee2fd2bfd10c041bd489bba36aa02bab1cb2fc474`

## 30 December 2026 JST · Compact protein tips beside identity edges

The [paired validation](validation/lg-identity-partials-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3750 | 11.0462 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3546 | 11.0987 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4710 | 7.5854 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4605 | 7.8977 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.2393 | 9.8087 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Timing includes overlapping jobs. The change affects the CPU plugin.
The JC controls use DNA.

SHA-256 digests for this check

- aioi `c7f7c5a8175a957de67df1600f5a522bdaa696bc285d7b9df21b299e7a23fdf0`
- CPU plugin `60e8c6df2a6075e06c404434f91cafeabe1fe87d3da0cf9705c4933ed0d7f9db`
- Protocol `416973a39fb55fea2ccecc5384b1a2dc1acd4f4ea915017b33f8fb7532a2089f`

## 30 December 2026 JST · Fast zero-length branch endpoints

The [paired validation](validation/zero-branch-endpoint-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2851 | 11.0440 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2970 | 11.0961 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3688 | 7.5813 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3363 | 7.8480 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.8217 | 9.6959 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other local builds, sanitizer runs and measurements overlapped. The JC fits use the fallback.

SHA-256 digests for this check

- aioi `3f9002ab6f6d91f49b28ef9928ce61b95dec4b9c30a99f5ae731fb0ad8eaddab`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `901dccac1036cc0cbb3ac6a3d33f2cf1b1dd3ab1bec8663205758bb90860f74e`

## 30 December 2026 JST · Parallel scoring near the cut

The [paired validation](validation/dtl-cut-scheduling-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3113 | 11.0392 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3106 | 11.0935 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4554 | 7.6146 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4388 | 7.7832 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1052 | 9.6288 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This is the integrated build, including the LG and endpoint changes.
The eight-worker path is inactive on the small controls.

SHA-256 digests for this check

- aioi `61a8dc1deb90fedf43320074cf5e740af3dc920a239b38854de96051894a83c5`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `4c02c6bb98955ad39e5eca67100d12af364a20ded736e8d184e805796cc33a2c`

## 30 December 2026 JST · DTL coefficient storage order

The [paired validation](validation/dtl-cut-scheduling-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3221 | 11.0408 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3300 | 11.0950 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5067 | 7.6189 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4607 | 7.8319 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1959 | 9.8064 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The installed build includes the sequence and cursor trials. The
large coefficient table stays inactive in this small-tree control.

SHA-256 digests for this check

- aioi `7ffb4d035ebce49f116f016c28bddb7b45f6909659d8989e77dbf07222f6f085`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `adfc292947b96acbd8335b99f4e5e555c006e48463a75d0dca02502abbd4dad4`

## 30 December 2026 JST · AVX-512 graft products in the original eight lanes

The [paired validation](validation/dtl-ordered-avx512-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2952 | 11.0381 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3139 | 11.0947 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4438 | 7.5855 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4040 | 7.8322 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0213 | 9.7737 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The generic Mac run checks the fallback. The paired Shirokane runs exercise x86 AVX-512.

SHA-256 digests for this check

- aioi `703f88c1f679f3cfd8a67f95666a0d3436ee407daaa867f28baa05778c4ce552`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `b0ea5a425d6a5cd81f4e371c2632acbaff1cc1b11b4ac86f0054e82480201a96`

## 30 December 2026 JST · Bounded outside reuse on unchanged SPR subtrees

The [paired validation](validation/dtl-outside-rejoin-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3070 | 11.0403 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3151 | 11.0872 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4901 | 7.5933 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4606 | 7.8602 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1216 | 9.7627 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
These small DNA controls use one worker. The positive-transfer score checks cover the eight-worker path.

SHA-256 digests for this check

- aioi `2b3da93de88f31fd0de5876409a3ce3f43ef223b0b81d6fcf4b6a322cea74e76`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `cc57ee70515b37f9d7db2c296723103f077ea6dc7fe36d47160c32b8fb468675`

## 30 December 2026 JST · Bulk endpoint delivery to the sequence screen

The [paired validation](validation/spr-screen-endpoints-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2875 | 11.0418 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2857 | 11.0902 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3932 | 7.5705 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3871 | 7.8835 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.9684 | 9.7336 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
These fits cover ordinary small neighborhoods. See the paired
10k measurements for the lookahead cursor in large DTL scans.

SHA-256 digests for this check

- aioi `378bfe2bff2e00288d067b343964f7a3e5beeaab63a5e8f22501d9ee544b0ff8`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `04c5756d46fab2734e43f2eed203f50749d158abebc95ac9b67659006c0f0515`

## 30 December 2026 JST · Skip inactive LG source subtrees with a saved projection

The [paired validation](validation/lg-inactive-source-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3315 | 11.0415 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3442 | 11.0985 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4642 | 7.6063 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4352 | 7.9166 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1050 | 9.8715 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The small DNA fits exercise fallback paths. Other local validation
and shared jobs affected their timings.

SHA-256 digests for this check

- aioi `96b89d493e4bedf29311b5ab5bc545f8c9d2db7889fb1b3c6e6fada52ebc3e36`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `7847710673725bf33e6e1994fc134f9fb079e64f19d2b4d2fc46bab2a324cf18`

## 30 December 2026 JST · Reuse path scales on repeated positive-rate LG panels

The [paired validation](validation/lg-inactive-source-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3100 | 11.0430 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3164 | 11.0955 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4568 | 7.5970 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4731 | 7.8100 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1750 | 9.9533 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
These small DNA fits do not use the LG change. Local benchmarks
and validation shared the machine.

SHA-256 digests for this check

- aioi `72fb7b947c27cf903bf2626db2aed571d70aa655b92b0569c68e0798974f13fd`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `a17df36a2f1b20d3ec15f46297ebe7bbd9cf777f74b1a2893170fb9e31792a84`

## 30 December 2026 JST · Extending outside coverage for positive transfer

The [paired validation](validation/dtl-coverage-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2946 | 11.0365 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2989 | 11.0989 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4439 | 7.5560 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4329 | 7.8082 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1149 | 9.6940 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
These small one-worker cases follow the existing scorer. See the
paired 10k measurements for the expanded outside and correction tables.

SHA-256 digests for this check

- aioi `c61ef0c59b2405ed975b42c6d6e587b17868a6abebfe0719027b686aafffdfa5`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `d625881afd83d5e43704237cb193cb30003351842740851ce4d3f2f625e282b2`

## 30 December 2026 JST · Larger blocks for long DTL streams

The [paired validation](validation/dtl-refill-size-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2819 | 11.0351 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3057 | 11.0936 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4737 | 7.5682 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4433 | 7.7834 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.1688 | 9.8206 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The one-worker fits cover the ordinary block and small-tree cases.
The paired tests exercise the eight-worker stream.

SHA-256 digests for this check

- aioi `911c76d982b49d5b2f45a2e084da032af11892683f29c073eaf530c7b8173ae6`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `0ae8c594f48d121ffc09ca625ed0ff701ed1a1b518c392fb2a6441c00dbbeb74`

## 30 December 2026 JST · Reusing the transfer contribution at graft targets

The [paired validation](validation/dtl-weighted-targets-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3145 | 11.0436 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3302 | 11.0935 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5310 | 7.5431 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5046 | 7.7588 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.2522 | 9.7612 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
These small fits exercise the existing scorer. The validation uses
large positive-transfer scans for the new weighted dot products.

SHA-256 digests for this check

- aioi `cc845dc2fe2852ddd50a0ac84a075bc7845ea17dffebced1d7693b0f69dcf8aa`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `72ce7b61ce893a71ae41743a9f614a56d5e5dcc4a616bdb00adfa74a991fcdd3`

## 30 December 2026 JST · Explicit construction of the DTL gap buffer

The [paired validation](validation/dtl-gap-portability-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3455 | 11.0415 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3516 | 11.0958 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5661 | 7.5780 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5252 | 7.8334 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.3374 | 9.7667 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This integrated build includes the large-stream and LG experiments.
Their size gates stay closed for this control.

SHA-256 digests for this check

- aioi `703f88c1f679f3cfd8a67f95666a0d3436ee407daaa867f28baa05778c4ce552`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `1c4fc302d46e474106ce3433c92615b26a5bd0bd8a3216aaed527416b38b98af`

## 30 December 2026 JST · Direct LG tip writes on the two instruction sets

The [paired validation](validation/lg-tip-writes-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2970 | 11.0415 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3031 | 11.0919 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4680 | 7.6094 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3928 | 7.8708 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0283 | 9.8217 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This isolated arm uses its matched CPU plugin. JC does not exercise the protein projection. Compare the paired protein runs separately.

SHA-256 digests for this check

- aioi `04825c7015eb8ae85f5cfd42666759e9316054a1555af7d21cd68b5872a12124`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `22f00c6fe479b10f0700c8677ff4c74cf8f288ae4168fa7ee1863e34bed055d7`

## 30 December 2026 JST · Screening neutral single-move DNA SPR placements

The [paired validation](validation/neutral-spr-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2836 | 11.0421 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2859 | 11.0961 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4516 | 7.5924 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4170 | 7.8251 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0629 | 9.6282 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac binary also includes the DTL worker, LG source and cached branch trials. The JC controls use the fallback.

SHA-256 digests for this check

- aioi `63dce5adba13032656dcf701413e272decef7f4f7ef56b89fe29a2cd6d3fb015`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `71544c19c653360487ec0101734670bf28b5d6453d34af02000e7b670426b09e`

## 30 December 2026 JST · Contiguous binary SPR emission

The [paired validation](validation/binary-spr-runs-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2813 | 11.0414 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2846 | 11.0984 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4479 | 7.6016 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3974 | 7.8185 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.9983 | 9.7251 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The common control checks the integrated binary. Large-stream throughput and complete move identities are checked separately.

SHA-256 digests for this check

- aioi `7eb3b93218b1288bd74103b3fdc8e434506f06eca1c1dfebb405cf94bd4dfcae`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `3e4dfb22cc6d89527dc9b4a66e9fcfb0cbedc131b3213830d7ea31bb28e2d910`

## 30 December 2026 JST · DTL updates over skipped SPR views

The [paired validation](validation/dtl-gap-frontier-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2899 | 11.0416 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2948 | 11.0951 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4324 | 7.5867 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3907 | 7.6525 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0128 | 9.3962 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The binary includes the neutral DNA, DTL saved-slot and source-row trials. The JC controls use smaller trees.

SHA-256 digests for this check

- aioi `95965a0556b7e5bf5c34982e8727637067d5f723dde47444ee7d1a392bd68acb`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `2fef16922b81202fb7b55c11808eb9465f0c30ddaf29f70e6f1fd79e6ef0fbf0`

## 30 December 2026 JST · Reuse the DTL source for a fixed cut

The [paired validation](validation/dtl-source-rows-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2877 | 11.0374 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2940 | 11.0891 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4721 | 7.5861 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4298 | 7.8380 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0916 | 9.6114 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac binary includes the saved-slot, neutral DNA and LG source view trials. The small JC controls exercise fallback.

SHA-256 digests for this check

- aioi `481f9599c8cc9bd4a2843b3bbddcb143c8c2e2aa630ffa28fe6195206e7947a1`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `76fd7fde311205ce61ebd3afa1a1ce9bf9dc1efa4c680e9ce17c8561a1ebf8fa`

## 30 December 2026 JST · Route duplicate SPR targets through the saved slots

The [paired validation](validation/dtl-slot-routing-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3114 | 11.0418 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3095 | 11.0938 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5638 | 7.5934 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5602 | 7.8581 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.4326 | 9.9500 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac control includes the DNA branch, neutral SPR and LG source view trials. These single-worker JC runs exercise the fallback.

SHA-256 digests for this check

- aioi `44b24ea66875267ba64a4375a949840b8c7b8b921b53d1772e3c6bdd41c87b0d`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `7a78cb0e5349fe3505727a124b3acaf142d07b874de85ad8911d4fb9f18d1bc5`

## 30 December 2026 JST · Direct reads of retained LG projections

The [paired validation](validation/lg-source-views-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3289 | 11.0458 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3348 | 11.0945 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4477 | 7.6059 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4207 | 7.7733 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0566 | 9.7935 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac build includes trials of DTL workers, DNA neutral rechecks and cached DNA branch verification. The JC controls exercise the fallback.

SHA-256 digests for this check

- aioi `084c50b5dce078b06e095a4c08bcefa144dc40b8d459173bbfc14c164242b3fe`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `d2c8b3a33f539b646b6208cb9bbc6d9325e43d23c1be8fde3980f8fd1022ede6`

## 29 December 2026 JST · Cached DNA branch checks on eight workers

The [paired validation](validation/cached-dna-branches-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2167 | 11.0289 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2254 | 11.0824 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2967 | 7.6058 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2772 | 7.7074 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6842 | 9.6928 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Mac suite exercises the serial path. Shirokane exercises the
GCC 13 x86 CPU dispatch on empirical alignments.

SHA-256 digests for this check

- aioi `b5ff97eae25c9bba43bbc9208741c65e4aa4daa23ce85602eeb55846afe26f0c`
- CPU plugin `d73a30d78a95166176423008d763e22ba01939912b02418e4c48488a7681666b`
- Protocol `1d2a170789dd3963ba716a9a8bd4f41f9d6bb3a977a51f01fce8552f38e1c09d`

## 30 December 2026 JST · Reusing DTL workers for large unrestricted SPR searches

The [paired validation](validation/dtl-worker-reuse-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2983 | 11.0357 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3092 | 11.0836 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.7078 | 7.6237 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.6193 | 7.8106 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.7446 | 9.6530 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The build also includes the cached DNA branch and LG source
projection trials. These small JC controls use the ordinary paths.
The Mac was shared and heavily loaded.

SHA-256 digests for this check

- aioi `9b8e0c1ebda68b3ca02b8035f2aebd9f913c212da055fa30a2b2bac3e825f034`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `561d671f9de34bf9dc8fbae7eeb6c8507365ca169a06cf7cc573f04bac474a93`

## 30 December 2026 JST · Retaining LG source projections

The [paired validation](validation/lg-source-bank-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2881 | 11.0350 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3035 | 11.0871 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4230 | 7.5090 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4072 | 7.8052 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.9980 | 9.6878 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The build also includes the DNA branch trial. The small JC cases
exercise fallback. The shared Mac times serve only as run records.

SHA-256 digests for this check

- aioi `8dd42b09c4b5f8897289ac318a65ef9ca36999fc4dd74f0c163202b30a7d0c3a`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `5f0ee5135abf6d594b69c2f52975c6b7af202f578651f5088ac51dd6b613d571`

## 30 December 2026 JST · Rollback of large SPR cursors

The [paired validation](validation/spr-cursor-rollback-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3034 | 11.0329 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3131 | 11.0855 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4596 | 7.5807 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4533 | 7.6885 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0972 | 9.6389 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The tested build includes the trial branch dispatch and compact-tip kernel.
Shared Mac timing is useful only for tracking these individual runs.

SHA-256 digests for this check

- aioi `f514d6783fb0d18c9fc2fb2f271af177d15c1896b9e23defbc515e547e49d7ec`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `d5b5b37eb2142de63b6f82f00102568855480739399bbc3daf48b79053426a0b`

## 29–30 December 2026 JST · Exact identity projections for compact DNA states

The [paired validation](validation/identity-dna-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2771 | 11.0542 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2827 | 11.1044 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4753 | 7.6283 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5078 | 7.7810 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.2167 | 9.5987 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The paired draft contains the branch trial and dot cache. A and B
used the same executable with separate CPU plugins. The short timings
reflect shared load and serve only as run records.

SHA-256 digests for this check

- aioi `7f9b16e3830d98b81ad6697cfc6edd158946546040823585ab6cc894b6c89699`
- CPU plugin `20d8d9e0afed5980ef3903b31552b81958bcd9319922e805c48dc9ae8501ac43`
- Protocol `2cee916658f07802f54c53fc6eb7192501acc3becbd35a48e4a89c2c6485238c`

## 30 December 2026 JST · Deferred SPR endpoints

The [paired validation](validation/deferred-dtl-moves-20261230.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3359 | 11.0361 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3447 | 11.0909 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.8322 | 7.5763 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.7504 | 7.7631 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 2.1060 | 9.8046 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The Release build isolates the endpoint change. A second run with the
DNA branch and identity kernel trials also matched across all 560 fits.
The timings include shared load and serve only as run records.

SHA-256 digests for this check

- aioi `46b9ee284af7653a5737e46d4c795035a0e10cf9a2be3ae268e455289efbe014`
- CPU plugin `00fe33fa3e0599f100bdd34d85b118c5012345068b5db21419cd96cf9b5dc469`
- Protocol `5dd7e8c6533afc3604ba24cb466d48881f30fe388daf7ef11ffc9bbdf03a822f`

## 29 December 2026 JST · Reusing identical graft dot products

The [paired validation](validation/graft-dots-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2916 | 11.0526 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2946 | 11.1142 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4294 | 7.6274 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4259 | 7.8779 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0824 | 9.9468 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This binary isolates the dot cache. The small suite does not represent
long, unrestricted positive-transfer scans on 10,000 tips.

SHA-256 digests for this check

- aioi `1414b90fb4a7b15e79bc9c561b1b0dad1e02a00366f0b1111c4cba9aa1b8ede1`
- CPU plugin `158a1a8673a8ee47f75e81cbad04e5e0ec86420b67676b6e7de02f8a8b497738`
- Protocol `4c06c44fe3b3a8cb326df8f249900c132cb2571ef0cce3d306a6bfc6cf1c7140`

## 29 December 2026 JST · DTL vectors in unrestricted SPR

The [paired validation](validation/graft-vectors-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.3161 | 11.0385 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.3221 | 11.0914 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.4419 | 7.6199 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.4220 | 7.8535 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 1.0517 | 9.9204 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
This shared-machine control checks the final fits on the small suite.
The long positive-transfer scans use separate 10,000-tip inputs.

SHA-256 digests for this check

- aioi `d77339101e756d8c94187c47708c085ca9eedc0f754c5e57eab375ca759be9c3`
- CPU plugin `d73a30d78a95166176423008d763e22ba01939912b02418e4c48488a7681666b`
- Protocol `d6e09628b73b56977e91a9e5857dffba9dd70b4743c0feebe54e8ee423e969e5`

## 29 December 2026 JST · Partitioned log scaling

The [paired validation](validation/partition-log-scaling-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2471 | 11.0373 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2491 | 11.0834 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3196 | 7.5894 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2981 | 7.8616 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.7525 | 9.8607 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
The executable is unchanged from the preceding cut-balancing check.
The installed CPU plugin changed. Concurrent builds and diagnostic work
limit interpretation of elapsed time. This single-worker control does
not exercise the site partitions.

SHA-256 digests for this check

- aioi `9cb1ba1445c02e8dbe3f6fd99df36e963ab7d9d2c832cd9d59cd277c0b568e25`
- CPU plugin `d73a30d78a95166176423008d763e22ba01939912b02418e4c48488a7681666b`
- Protocol `c58720467262411e38e83f81298c9fec52ffa9e7b36f7fd9703ac36eacc5573a`

## 29 December 2026 JST · Eight-worker LG+R4 cut balancing

The [paired validation](validation/lg-cut-balance-20261229.md) used a separate
[registered five-method control](../benchmarks/generax/README.md)
with the installed Mac Release aioi 0.1.74-dev and GeneRax 2.1.3.
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
completed 560/560 fresh fits on 112 common inputs in 20 families.
Reused, missing, failed, partial and timed-out fits were all zero.
All saved trees matched their recorded hashes. All 560 tree hashes,
objectives, fitted η values and accuracy records matched the 0.1.74-dev
decoded-input control.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2651 | 11.0393 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2743 | 11.0968 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3668 | 7.5604 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.3277 | 7.8634 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.8449 | 9.8093 | 0.1716 |

These family-weighted means use shared Apple M2 Max hardware, DNA JC,
ML, common NJ starts, nominal SPR radius five and one worker. RF is
normalized and unrooted. η MAE covers cases with known truth. The
60 s wall ceilings per fit allow different work and elapsed time.
aioi has 500,000 evaluations, up to 100 rounds and K = 24.
Other tests and inference overlapped the control. Only the paired
large-tree runs test the eight-worker change.

SHA-256 digests for this check

- aioi `9cb1ba1445c02e8dbe3f6fd99df36e963ab7d9d2c832cd9d59cd277c0b568e25`
- CPU plugin `f66a7d96bce6cc591c4fb21d2017663f7c8a14f3d7bbf9f729fb65dc6724d143`
- Protocol `0395d365872cc3394385aca1fae3887f66d97b91fca583881c2bbfd90b8c8611`

## 29 December 2026 JST · Decoded input budget and gzip output

The [file I/O revision](validation/gzip-memory-20261229.md) was checked
with the installed Mac Release aioi 0.1.74-dev executable (SHA-256
`7e55194146567e8bf4df99d7e3adf33176d6ce86d670886c3198b26a22e1daf1`)
and GeneRax 2.1.3. `benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
used a new cache. The [registered five-method suite](../benchmarks/generax/README.md)
completed 560/560 fresh fits across all 112 inputs in 20 families.
There were no reused, missing, partial, failed or timed-out fits.
We checked the tree hashes against the saved trees. All 560 hashes,
objectives, η values and accuracy records matched the 0.1.72-dev
scope control below.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2138 | 11.0281 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2219 | 11.0796 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2978 | 7.4777 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2919 | 7.7889 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.7033 | 9.8294 | 0.1716 |

These are family-weighted means for DNA JC with ML, common NJ starts,
nominal SPR radius five, one worker and a 60 s ceiling per fit. aioi
uses a 500,000 evaluation limit, at most 100 rounds and K = 24. The
methods consume different amounts of work and time. RF is normalized
and unrooted. η error uses cases with known truth. These plain-file
controls ran on a shared Apple M2 Max overlapping CTest and some
sanitizer checks. Use the paired measurements for gzip performance.

## 29 December 2026 JST · Scope-specific X1 traceback

For the [within-species selection experiment](validation/within-selection-20261229.md),
the installed Mac Release aioi 0.1.72-dev binary (SHA-256
`8a31270d4ef09e1fcba132002df08d9dd3cbf5bce42b6a1d8e95e72cdfa8be4c`)
and GeneRax 2.1.3 completed 560/560 fresh fits in 112 common groups
from 20 families. Reuse, partial, failed, timed-out and missing counts
were all zero. Every fitted objective, η, accuracy metric and output
tree digest matched the `20223369` controls below.

We used `benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`
with a fresh cache. The [standing suite](../benchmarks/generax/README.md)
uses DNA JC, ML, a shared NJ start, nominal SPR radius five, one worker
and a 60 s ceiling per process. Aioi allows 500,000 evaluations and
100 rounds with K = 24. Consumed time and evaluation counts differ.
Each family has equal weight. RF is normalized and unrooted. η MAE
uses only known truth. Wall and RSS on the shared M2 Max are descriptive
because testing overlapped these runs. These are default search controls.
The diagnostic compares histories separately at a fixed gene tree.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1935 | 11.0205 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2027 | 11.0679 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2774 | 7.5055 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2563 | 7.7013 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6394 | 9.5786 | 0.1716 |

## 29 December 2026 JST · Representative histories at 10,000 tips

The installed Mac Release build at `20223369` (aioi 0.1.72-dev,
SHA-256 `62cf41983cf41a7050e64d97ac83bd24321d27fda1ac9bd13ef19a952e263381`)
ran the [standing comparison](../benchmarks/generax/README.md) with
GeneRax 2.1.3 in a new directory using
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`.
All 560 fits succeeded before their deadlines in all 112 common groups
from 20 families. Reused, partial, failed, timed out and missing fits
each totaled zero. Each output tree passed its digest check. Every
tree digest, objective, metric and η matched the integrated
`b4ed5c34` control below.

The JC DNA suite uses shared NJ starts, ML, nominal SPR radius five,
one worker and a common 60 s ceiling per process. Consumed time and
evaluation counts vary by method. Aioi allows 500,000 evaluations,
100 rounds and K = 24. Each family has equal weight. RF is normalized
and unrooted. η MAE uses only known truth. Timing on the shared M2 Max
is descriptive. This comparison checks inference with traceback off.
The [10,000-tip experiments](validation/history-10k-20261229.md) exercise
event output directly.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1850 | 11.0236 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.1862 | 11.0773 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2707 | 7.5446 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2538 | 7.7100 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6298 | 9.7116 | 0.1716 |

## 29 December 2026 JST · Ordered refinement and SPR path reuse

The [paired validation](validation/spr-paths-rescue-20261229.md) used
aioi 0.1.71-dev at `4c66de80` and GeneRax 2.1.3. A second run covered
the wide-panel and FreeRate changes at source tree `c41039a5`.
Its code and tests match the integrated revision `b4ed5c34`. Both runs
used the installed Mac Release executables and fresh directories with
`benchmarks/generax/fair_compare.py --aioi <installed> --generax <2.1.3> --no-import`.
Each finished 560/560 fits in 112 common groups from 20 families,
with zero reuse, failures, partial results, timeouts or missing outputs.
Every fit reproduced the corresponding tree digest, metrics, objective
and η from the `79d2c88c` reference. The second executable SHA-256 was
`d8a16e4e964951fe4925160140669e1e5e0d06f765788ca1d5fb0ed49d20dd63`.

The standing JC DNA suite uses a shared NJ start, ML, nominal SPR radius
five, one worker and a 60 s ceiling per process. Each program applies its
own stopping rule. Aioi allows 500,000 evaluations and 100 rounds with
K = 24. Neither consumed time nor evaluation counts are matched. The
table gives equal weight to each family. RF is normalized and unrooted.
η MAE uses only known truth. Timing on the shared M2 Max is descriptive.
These cases exercise the unchanged control path.

| Method | Success per run | RF | Quartet error | Wall s, combined / trials | Peak RSS MiB, combined / trials | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.2323 / 0.1794 | 11.0313 / 11.0074 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.2419 / 0.1825 | 11.0849 / 11.0619 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.3032 / 0.2595 | 7.4842 / 7.4854 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2916 / 0.2430 | 7.8107 / 7.5967 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6907 / 0.6063 | 9.6357 / 9.5678 | 0.1716 |

## 29 December 2026 JST · GeneRax 2.1.3 and aioi 0.1.71-dev

The [fresh comparison](validation/lg-ml-panels-20261229.md) used the
installed build of `79d2c88c` on the shared M2 Max. All 560/560 fits
succeeded across 112 common groups from 20 families. Counts for reuse,
partial results, timeouts, failures and missing runs were all zero.
A sanitizer test ran concurrently, so timings are descriptive only.

JC DNA searches shared the NJ start, ML, SPR radius 5, one worker and
a 60 s wall ceiling per fit. Stopping rules differed. aioi allowed 500,000
evaluations and 100 rounds with K = 24. The protocol did not match consumed
time or likelihood evaluation counts. Means weight families equally.
RF is normalized and unrooted. η MAE uses known truth only.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1868 | 11.0196 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.1911 | 11.0765 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2833 | 7.4353 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2565 | 7.6381 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6304 | 9.6021 | 0.1716 |

Fresh runs on 28 December JST at `eeddd769`, `38a673bf` and `8ee86c89`
each succeeded on 560/560 fits and matched the merged run on tree digests,
accuracy metrics, η and objectives. JC cannot exercise protein LG+R4.

## 27 December 2026 JST · FreeRate restart and LG+R4 screening · 0.1.65-dev

**GeneRax 2.1.3 and aioi 0.1.65-dev completed 560/560 fresh fits in each
run.** Model results, tree digests and accuracy matched across the two
builds. The JC DNA suite cannot exercise LG or R4. The new
`--freerate-restart` flag defaults to off and stayed off in both runs.
See the
[paired LG+R4 and restart experiments](validation/continued-improvements-20261227.md).

### Binaries and verification

Both independent runs used `benchmarks/generax/fair_compare.py --aioi`
with the indicated binary and `--no-import` on an Apple M2 Max (macOS
arm64) on 27 December 2026 JST. The binaries came from working copies built
before commit. Each snapshot was source-equivalent to the listed revision.
CMake recorded the commit label `unversioned` for both.

| Run | Source | Time (JST) | Binary SHA-256 prefix | Mac Release CTest | Linux GCC 13.2 CTest |
| --- | --- | --- | --- | ---: | ---: |
| A | `a8defb4b` | 15:00:02–15:04:40 | `cf1c2b51d1c2` | 88/88 (250.47 s) | 84/84 |
| B | `54aaa39e` | 20:29:48–20:46:39 | `f6805c2c8abf` | 88/88 (690.86 s) | 84/84 |

Both native Mac C++20 Release builds used pinned BEAGLE with reference
tests off. Full binary and protocol SHA-256 digests follow in that order.

* A binary `cf1c2b51d1c2d13c88cb1fb779b38f3102076705b06c10dcb941339055ff620f`
* A protocol `e6ca1d2541ec6f54e1b10dbc8196d661d3e0f34b3ae8b054c3e24824cae328de`
* B binary `f6805c2c8abf638c9b0753bff92835634afe1915a08588cb3258d1b60220d001`
* B protocol `104e2eeee1c83eaf808716b70c7174dcbcb55a6c58f68b66323a5df188b797c4`

### Common protocol

The [standing suite](../benchmarks/generax/README.md#reusable-five-method-report)
used the same 112 inputs from 20 families as the zero-rate recovery run.
It includes 104 inside-reuse inputs and both prefixes of the first four
DL families. All methods ran on every input in one serial cycle per run,
rotating order by dataset with no warm-up. They shared one thread, seed
0, the species tree, mapping, JC alignment, NJ start with lengths,
initial D/L = 0.1/0.2, T = 0.1 when enabled and nominal SPR radius five.

The external wall ceiling was **60 s per process**. Each search used its
own stopping rules. GeneRax optimized reconciliation rates and omitted
post-search traceback. It has no comparable trial counter. aioi used all
roots, support off, K = 24, 100 rounds and a **500,000** trial cap
(499,971 search, up to 28 diagnostics and one final verification).
No internal wall deadline or η handoff applied. The runs did not match
consumed wall time, search work or likelihood evaluation counts.
Concurrent load varied sharply. These runs support no cross-build speed
claim.

### Equal-family means

The common and all-success sets each contain 112/112 inputs per run.
For each metric we averaged within families, then weighted families
equally. Normalized unrooted RF divides the split distance by
2 × (genes − 3). RF and quartet error are lower for closer trees.
η MAE applies only to aioi DTLX where η truth is known. The accuracy
columns apply to both runs. Peak RSS is the mean of process peaks.

| Method | Success A | Success B | Normalized RF | Quartet error | A wall s | A peak MiB | B wall s | B peak MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 112/112 | 0.1300 | 0.0628 | 0.2445 | 11.0338 | 0.5163 | 11.0557 | — |
| GeneRax DTL | 112/112 | 112/112 | 0.0981 | 0.0466 | 0.2534 | 11.0810 | 0.5250 | 11.1035 | — |
| aioi DL | 112/112 | 112/112 | 0.1336 | 0.0667 | 0.3991 | 7.5286 | 1.7575 | 7.5792 | — |
| aioi DTL | 112/112 | 112/112 | 0.1046 | 0.0510 | 0.3608 | 7.6233 | 1.6128 | 7.7985 | — |
| aioi DTLX | 112/112 | 112/112 | 0.0866 | 0.0426 | 0.9893 | 9.6800 | 4.1693 | 9.5026 | 0.1716 |

Both runs had **0/560** reused, imported, missing, partial, failed or
timeout rows. Per run, verification covered 560 output inventories, 560
peak RSS values, 560 commands, 224 GeneRax contracts, 1,120 RF checks,
336 aioi checks and all five family means.

## 27 December 2026 JST · Zero-rate recovery · 0.1.65-dev

**560/560 fresh fits succeeded.** Installed aioi and GeneRax 2.1.3
ran on macOS arm64 from 02:26:12.269–02:29:53.958 JST. The prior
[415c5962 run](validation/weekend-integrated-20261227.json) was on
26 December 23:56:03.127–23:59:26.853 JST. See the [validation report](validation/weekend-recovery-20261227.md)
and [audit JSON](validation/weekend-recovery-20261227.json).

The frozen JC DNA suite retains 104 inside-reuse inputs plus both
prefixes for the first four DL families, 20 families total. Every method ran on every
input in one serial cycle, rotating by dataset with no warm-up.
The M2 Max host, suite `0e9804ecd03d`, inputs and truth
matched. The protocol changed from `f6eff352bcca` to
`2dacec1624f7` with the fresh install `f352ec2d1ba6`.

The common 60 s external ceiling per process permits unequal time and work.
One thread, seed 0, common NJ starts with lengths, species trees and
mappings, D/L = 0.1/0.2, T = 0.1 when enabled and nominal SPR radius
five were shared. GeneRax optimized reconciliation rates and omitted
post-search traceback. aioi used all roots, support off, K = 24,
100 rounds and 500,000 total trials (499,971 search, up to 28 diagnostics
and one final verification). No internal wall deadline or η handoff
applied. GeneRax has no comparable evaluation counter.

All 560 fits were fresh under `--no-import`. Each method succeeded on
112/112 inputs. Common and all-success sets both cover 112/112.
Missing, unavailable, failed, partial, timeout, late, censored, cache
error, output error, resource fallback, imported and reused counts
were each 0/560. The longest fit took 3.247 s.
All 336 aioi searches stopped on `no-improving-tested-move`.

| Method | Success | Wall s, prior → new | Wall change | CPU s, prior → new | Peak RSS MiB, prior → new | Mean nRF | aioi evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.207 → 0.244 | +17.9% | 0.177 → 0.193 | 11.06 → 11.07 | 0.129993 | — |
| GeneRax DTL | 112/112 | 0.217 → 0.259 | +19.0% | 0.187 → 0.202 | 11.12 → 11.12 | 0.098071 | — |
| aioi DL | 112/112 | 0.285 → 0.323 | +13.4% | 0.259 → 0.273 | 7.59 → 7.61 | 0.133551 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.265 → 0.281 | +6.0% | 0.240 → 0.251 | 7.81 → 7.82 | 0.104577 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.659 → 0.714 | +8.3% | 0.618 → 0.638 | 9.76 → 9.76 | 0.086614 | 42,007–272,374 |

Each cell below gives **normalized unrooted RF / wall seconds / peak
RSS MiB** for the new run. Means weight families equally after averaging
within each family. RF uses 2 × (genes − 3) as denominator. Lower is
better. Each method succeeded on every listed input.

| Generating regime | Inputs / families | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pure-X1 | 32 / 4 | 0.05288 / 0.211 / 11.28 | 0.05288 / 0.221 / 11.34 | 0.05048 / 0.275 / 7.96 | 0.05288 / 0.290 / 8.40 | 0.02644 / 0.651 / 10.26 |
| DTLX | 64 / 8 | 0.13412 / 0.273 / 11.31 | 0.06393 / 0.289 / 11.37 | 0.13796 / 0.391 / 7.80 | 0.06914 / 0.297 / 7.83 | 0.04995 / 0.742 / 10.06 |
| MSC | 8 / 4 | 0.30385 / 0.209 / 10.31 | 0.28462 / 0.216 / 10.36 | 0.30385 / 0.359 / 8.07 | 0.29423 / 0.321 / 8.46 | 0.26923 / 0.943 / 10.22 |
| DL | 8 / 4 | 0.02500 / 0.252 / 11.13 | 0.02500 / 0.278 / 11.17 | 0.03750 / 0.199 / 6.44 | 0.03750 / 0.200 / 6.57 | 0.03750 / 0.491 / 8.21 |

Against [415c5962](validation/weekend-integrated-20261227.json), all 560 tree
hashes and accuracy records matched. All 336 aioi models, raw traces,
sequence and reconciliation scores, objectives, stops and evaluation
counts matched. All 224 GeneRax keys matched. All 336 aioi keys changed.
The independent verifier confirmed 560 cache inventories, commands
and peak RSS values, 1,120 RF distances, 224 GeneRax model and rate
contracts, 336 native schema, budget and trace checks and all five
family means.

Mean wall time rose for all five methods, including the unchanged GeneRax
executable. Median one-minute host load rose from 22.95 to 25.61. One
cycle cannot isolate the cause. This suite has no wide LG+R4 panels,
matched-time trajectory or common likelihood evaluation count.
The [Linux pairs](validation/weekend-recovery-20261227.md#linux-paired-evidence)
measure a separate fixed-work simulation.

## 26 December 2026 JST — Integrated validation · 415c5962 · 0.1.65-dev

[Installed aioi 0.1.65-dev](validation/weekend-integrated-20261227.md) and GeneRax
2.1.3 completed **560/560 fresh JC DNA fits** on 26 December
from 23:56:03.127 to 23:59:26.853 JST. All five methods succeeded on
every input. The [0.1.62-dev handoff](validation/handoff-final-20261225.json)
ran on 25 December 2026 22:10:59.913–22:14:05.815 JST. All 560 tree hashes and RF
values matched that run, along with all 336 aioi scores, evaluation
counts and models. Ordered traces matched after replacing only the
embedded software version in memory.

| Method | Success | Mean RF | Mean wall s | Wall vs 25 Dec | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.12999 | 0.2067 | +10.2% | 11.064 | 12.031 | unavailable |
| GeneRax DTL | 112/112 | 0.09807 | 0.2173 | +11.7% | 11.119 | 12.172 | unavailable |
| aioi DL | 112/112 | 0.13355 | 0.2850 | +8.6% | 7.587 | 12.359 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.10458 | 0.2650 | +7.6% | 7.811 | 12.219 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.08661 | 0.6587 | +8.5% | 9.758 | 15.406 | 42,007–272,374 |

RF is normalized unrooted Robinson–Foulds distance to truth. Means
weight families equally after averaging within family. Peak memory is
process RSS. Ranges and maxima cover individual fits. Mean RF by
generating regime follows.

| Regime | Families | Inputs per method | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pure-X1 | 4 | 32 | 0.05288 | 0.05288 | 0.05048 | 0.05288 | 0.02644 |
| DTLX | 8 | 64 | 0.13412 | 0.06393 | 0.13796 | 0.06914 | 0.04995 |
| MSC | 4 | 8 | 0.30385 | 0.28462 | 0.30385 | 0.29423 | 0.26923 |
| DL | 4 | 8 | 0.02500 | 0.02500 | 0.03750 | 0.03750 | 0.03750 |

The [frozen suite](../benchmarks/generax/README.md#reusable-five-method-report)
uses 104 inside-reuse and eight GeneRax ML inputs across 20 families,
6–20 genes, 8 or 16 species, 100 or 500 sites and 14–499 distinct
columns. All methods ran once per input in cyclic order with the same
NJ start, seed 0, SPR radius five, one worker and a **60 s external
ceiling**. The longest fit took 2.779 s. GeneRax used native stopping.
aioi allowed 100 rounds, K = 24 and 500,000 evaluations including 29
reserved. Consumed time and evaluation counts were unmatched. η reached
its upper bound on 10/112 aioi DTLX fits.

The empty cache and `--no-import` forced fresh runs. The
[independent audit](validation/weekend-integrated-20261227.json) verified
560 inventories and 1,120 RF distances. Missing, unavailable, failed,
partial, timed out, late, censored, cache error, output error, resource
fallback, reused and imported rows each totaled **0/560**. Suite SHA-256
starts `0e9804ecd03d` in both runs. The new protocol starts
`f6eff352bcca` and identifies the installed binary.
All five mean wall times rose, including both unchanged GeneRax methods.
Median one-minute load was 22.95 versus 6.59. This shared-host cycle
cannot isolate a software effect or assess large LG searches.

## December 26, 2026 JST — Interim validation · 45a1a85e · 0.1.62-dev

The [installed build](validation/weekend-first-20261226.md) and GeneRax 2.1.3
finished **560/560 fresh JC DNA fits** at 16:09:59.745–16:14:06.926 JST.
All 560 tree hashes and RF results matched the [25 December run](validation/handoff-final-20261225.json)
of `0e412dae` at 22:10:59–22:14:05 JST. All 336 aioi scores, evaluation
counts, models and ordered traces matched. Production code is at `f7490b23`.
The [10,000-tip checks](validation/weekend-first-20261226.md#funded-10000-tip-checks)
are separate from this small regression.

| Method | Success | Mean RF | Mean wall s | Wall vs Dec 25 | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2614 | +39.3% | 11.0698 | 11.98 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.2730 | +40.3% | 11.1268 | 12.12 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.3347 | +27.6% | 7.5338 | 12.34 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2957 | +20.1% | 7.7812 | 12.20 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.7555 | +24.4% | 9.5518 | 15.38 | 42,007–272,374 |

Mean RF is normalized unrooted Robinson–Foulds distance to truth.
The table below groups it by generating regime.

| Regime | Families | Inputs | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pure-X1 | 4 | 32 | 0.0529 | 0.0529 | 0.0505 | 0.0529 | 0.0264 |
| DTLX | 8 | 64 | 0.1341 | 0.0639 | 0.1380 | 0.0691 | 0.0499 |
| MSC | 4 | 8 | 0.3038 | 0.2846 | 0.3038 | 0.2942 | 0.2692 |
| DL | 4 | 8 | 0.0250 | 0.0250 | 0.0375 | 0.0375 | 0.0375 |

Means weight families equally after averaging within each family.
Maxima and evaluation ranges cover individual fits. The [frozen suite](../benchmarks/generax/README.md#reusable-five-method-report)
uses 104 inside-reuse and eight GeneRax ML inputs across 20 families,
with 6–20 genes, 8 or 16 species, 100 or 500 sites and 14–499 distinct
columns. All five methods ran
once per input in cyclic order with one worker, the same NJ start,
seed 0, SPR radius five and a **60 s external ceiling**. GeneRax used
native stopping. aioi allowed 100 rounds, K = 24 and 500,000 evaluations
including 29 reserved. Consumed time and work differed. No internal wall
limit applied. η reached its upper bound on 10/112 DTLX fits.

An empty cache and `--no-import` forced fresh measurements. The
[independent verification](validation/weekend-first-20261226.json)
covered all 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, censored, output error, cache error,
resource fallback, imported and reused each totaled **0/560**.
Median one-minute load was 33.10 versus 6.59 on 25 December.
Wall time rose for every method, including unchanged GeneRax. A single
shared-host run cannot isolate the effect of the production changes.

## December 25, 2026 JST — Integrated handoff · 0e412dae · 0.1.62-dev

The [installed Release](validation/handoff-final-20261225.md) and GeneRax 2.1.3
completed **560/560 fresh fits** at 22:10:59.913–22:14:05.815 JST. The
[independent audit](validation/handoff-final-20261225.json) covered all
560 inventories and 1,120 RF distances. Each method finished 112/112 before
the deadline. Missing, unavailable, failed, partial, timed out, late,
censored, output error, cache error, resource fallback, imported and reused
rows each totaled **0/560**.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1876 | 11.0477 | 12.03 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1946 | 11.1011 | 12.09 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2623 | 7.4915 | 12.17 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2463 | 7.7447 | 12.08 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6072 | 9.7636 | 15.25 | 42,007–272,374 |

RF is normalized unrooted Robinson–Foulds distance to truth. Means give
each of 20 families equal weight after averaging within family. Wall is
mean process time. Peak RSS maxima and evaluation ranges cover individual
fits. The next table gives mean RF by generating regime. aioi DTLX
had the lowest mean RF overall and the longest mean wall time.

| Regime | Families | Inputs | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pure-X1 | 4 | 32 | 0.0529 | 0.0529 | 0.0505 | 0.0529 | 0.0264 |
| DTLX | 8 | 64 | 0.1341 | 0.0639 | 0.1380 | 0.0691 | 0.0499 |
| MSC | 4 | 8 | 0.3038 | 0.2846 | 0.3038 | 0.2942 | 0.2692 |
| DL | 4 | 8 | 0.0250 | 0.0250 | 0.0375 | 0.0375 | 0.0375 |

The [frozen regression](../benchmarks/generax/README.md#reusable-five-method-report)
ran every method once per JC DNA input in cyclic order with a shared NJ
start, one worker, seed 0, SPR radius five and an external **60 s** ceiling.
GeneRax used native stopping. aioi allowed 100 rounds, K = 24 and 500,000
evaluations including 29 reserved. Actual time and work differed. The
runner set no internal wall limit, so no timed η handoff occurred. The
[large-case checks](validation/handoff-final-20261225.md#large-case-checks)
exercise that path separately.

All 560 tree hashes and RF results matched [c9875f02](validation/main-delivery-062-20261225.json)
from 15:53:30.072–15:57:34.629 JST the same day. All 336 aioi evaluation
counts, scores, models and traces agreed. Median one-minute load was
6.59 versus 51.95 previously. Mean wall time fell 15.10–19.55% for
aioi and 27.12–28.11% for unchanged GeneRax. The OS also changed.
One repetition per session on a shared Mac cannot isolate a patch effect.

Independent verification confirmed that the previous comparison retains
all 742,639 bytes, including its heading. Its SHA-256 checksum and those
of the suite, GeneRax executable, runner and verifier matched the records
in the audits.

## December 25, 2026 JST — Main delivery · c9875f02 · 0.1.62-dev

The [installed Release](validation/main-delivery-062-20261225.md) and GeneRax
2.1.3 completed **560/560 fresh fits** at 15:53:30.072–15:57:34.629 JST. All five
methods finished all 112 inputs. The [independent audit](validation/main-delivery-062-20261225.json)
verified 560 output inventories, 560 commands and 1,120 RF distances.
Missing, unavailable, failed, partial, timed out, late, censored, output
error, cache error, resource fallback, imported and reused rows each
numbered 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2609 | 11.3021 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.2670 | 11.3517 | 12.38 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.3139 | 7.6907 | 12.12 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.3061 | 7.9639 | 12.30 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.7152 | 9.8539 | 15.30 | 42,007–272,374 |

All 560 tree hashes and RF results matched the
[prior Release](validation/refine-final-20261225.json) at 0.1.61-dev.
All 336 native evaluation counts, models and scores agreed. The
trace digest matched after substituting the prior version in memory
and indexing by paired prior keys.

The [registered suite](../benchmarks/generax/README.md#reusable-five-method-report)
uses an **external 60 s deadline**. All 336 aioi commands omitted
`--max-wall-seconds` and `--dtlx-boundary-wall-fraction`. None of the
112 DTLX fits activated the [new default](validation/default-boundary-20261225.md).
Separate CLI checks confirmed a 58.5 s target at `0.975` with a 60 s
internal budget. See the [handoff study](validation/dtlx-boundary-share-adoption-20261225.md)
for diagnostic limits.

Means weight 20 families equally. RF is normalized unrooted
Robinson–Foulds distance to truth. Each JC DNA input used a common NJ
start, one worker, seed 0 and nominal SPR radius five. GeneRax used
native stopping. aioi allowed 100 rounds, K = 24 and 500,000 evaluations
including 29 reserved. Consumed time and work differed. Mean wall times
rose 21.97–28.80% for aioi and 40.25–42.93% for unchanged GeneRax.
Median one-minute load rose from 10.59 to 51.95. One cyclic repetition
on a shared host cannot isolate a speed change.

## December 25, 2026 — Apple protein O1 fix · 32e48f84 · 0.1.61-dev

The [installed Release](validation/refine-final-20261225.md) and GeneRax
2.1.3 completed **560/560 fresh fits** at 14:10:54–14:13:56 JST.
The [independent verification](validation/refine-final-20261225.json)
covered 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, censored, output error, cache error,
resource fallback, imported and reused rows were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1826 | 11.2784 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1904 | 11.3243 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2535 | 7.6256 | 12.33 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2377 | 7.8474 | 12.16 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5863 | 9.6172 | 15.28 | 42,007–272,374 |

All 560 tree hashes and RF results matched the [13:20 run](validation/refine-checks-20261225.json).
All 336 aioi traces, evaluation counts and joint scores matched.
Means weight 20 families equally. Each JC DNA case used a common NJ
start, seed 0, SPR radius five, one worker and a 60 s ceiling. GeneRax
used native stopping. aioi allowed 100 rounds, K = 24 and 500,000
evaluations including 29 reserved. Actual work and time varied.
One cyclic repetition on a shared host limits timing conclusions.
The separate uninstrumented O1 workspace checks improved from 0/3
to 3/3 passes, including the run with FP contraction disabled.

## December 25, 2026 — LG midpoints, DNA FreeRate and opt-in DTLX handoff · 6d9153ef · 0.1.61-dev

The [installed Release](validation/refine-checks-20261225.md) and
GeneRax 2.1.3 completed **560/560 fresh fits** at 13:20:28–13:23:34 JST.
The [independent verification](validation/refine-checks-20261225.json)
covered 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, censored, output error, cache error,
resource fallback, imported and reused counts were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1952 | 11.2856 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1984 | 11.3333 | 12.36 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2584 | 7.6311 | 12.17 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2406 | 7.9401 | 12.31 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6331 | 10.0068 | 15.27 | 42,007–272,374 |

All 560 trees and RF results matched the morning run. All 336 aioi
search traces, evaluation counts and joint scores matched exactly.
Means weight the 20 families equally. Each method ran once per JC DNA
input in cyclic order with a shared NJ start, seed 0, SPR radius five,
one worker and a 60 s ceiling. GeneRax used native stopping. aioi allowed
100 rounds, K = 24 and 500,000 evaluations including 29 reserved.
Time and work varied. Shared load and one repetition limit timing
comparisons. The JC suite leaves the new LG and DNA FreeRate paths
inactive. The handoff stayed off. Production Release passed the large
workspace test. A [separate uninstrumented O1 diagnostic](validation/refine-checks-20261225.md#additional-workspace-diagnostic-after-measurement)
failed the WAG+R4+I arithmetic check in 3/3 attempts.

## December 25, 2026 — Integrated 10,000-tip changes · fc6f4930 · 0.1.61-dev

The [installed Release](validation/complex-checks-20261225.md) and
GeneRax 2.1.3 completed **560/560 fresh fits** at 09:37:27–09:40:23 JST.
The [independent verifier](validation/complex-checks-20261225.json)
checked 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, censored, output error, cache error,
resource fallback, imported and reused counts were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1788 | 11.2680 | 12.23 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1852 | 11.3147 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2450 | 7.5566 | 12.05 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2293 | 7.8608 | 12.22 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5669 | 9.7665 | 15.47 | 42,007–272,374 |

All 560 tree hashes and RF distances matched December 24. All 336 aioi
search traces, evaluation counts and joint scores matched exactly.
Means weight 20 families equally. Each method ran once per JC DNA input
in cyclic order with a shared NJ start, seed 0, SPR radius five, one
worker and a 60 s ceiling. GeneRax used native stopping. aioi allowed
100 rounds, K = 24 and 500,000 evaluations including 29 reserved.
Consumed time and work varied. These small inputs and changing shared
load leave the performance of the 10,000-tip changes open.

## December 24, 2026 — FreeRate scale step off by default · 07568a43 · 0.1.61-dev

The [installed Release](validation/scale-step-checks-20261224.md) and
GeneRax 2.1.3 completed **560/560 fresh fits** at 22:21:10–22:24:06 JST.
The [independent verification](validation/scale-step-checks-20261224.json)
covered all 560 inventories and 1,120 RF distances. All five methods
succeeded on every input. Missing, unavailable, failed, partial, timed
out, late, output error, cache error, resource fallback, imported and
reused counts were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1741 | 11.2653 | 12.19 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1803 | 11.3104 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2464 | 7.5072 | 12.00 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2295 | 7.7761 | 12.11 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5719 | 9.7312 | 15.02 | 42,007–272,374 |

All 560 tree hashes and RF distances matched the interval release below.
All 336 aioi search traces, evaluation counts and joint scores matched
exactly. Means weight 20 families equally. Each method ran once per JC
DNA input in cyclic order with a shared NJ start, seed 0, SPR radius
five, one worker and a 60 s ceiling. GeneRax used native stopping.
aioi allowed 100 rounds, K = 24 and 500,000 evaluations including 29
reserved. Consumed time and work varied. Shared load was lower in this
run. These timings cannot establish a speed change. The JC suite leaves
the opt-in step inactive.

## December 24, 2026 — SPR intervals, LG survivors and DTLX root/η sharing · 6d795836 · 0.1.61-dev

The [installed Release](validation/interval-checks-20261224.md) and
GeneRax 2.1.3 completed **560/560 fresh fits** at 14:28:47–14:31:51 JST.
All five methods succeeded on all 112 inputs. The [independent verification](validation/interval-checks-20261224.json)
covered 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, output error, cache error, resource
fallback, imported and reused counts were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1868 | 11.2821 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1938 | 11.3291 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2571 | 7.6496 | 12.34 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2413 | 7.8609 | 12.11 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5977 | 9.8230 | 15.34 | 42,007–272,374 |

Each mean weights 20 families equally. All 560 tree hashes and normalized
unrooted RF values matched the matrix release below, as did all 336 aioi
evaluation counts. Each method ran once per JC DNA case in cyclic order
with a shared NJ start, seed 0, SPR radius five, one worker and a 60 s
ceiling. GeneRax used native stopping. aioi allowed 100 rounds, K = 24
and 500,000 evaluations including 29 reserved. Elapsed time and work
varied. This shared-host regression does not exercise the large-tree
optimizations.

## December 24, 2026 — Matrix screening above rate 100 · a75a1723 · 0.1.61-dev

The [installed Release](validation/matrix-checks-20261224.md) and GeneRax
2.1.3 completed **560/560 fresh fits** from 11:02:26 to 11:05:27 JST.
All five methods succeeded on every case. The [independent audit](validation/matrix-checks-20261224.json)
verified 560 inventories and 1,120 RF distances. Missing, unavailable,
failed, partial, timed out, late, output error, cache error, resource
fallback, imported and reused counts were each 0/560.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1844 | 11.2745 | 12.23 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1923 | 11.3312 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2550 | 7.5840 | 12.33 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2385 | 7.8164 | 12.09 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5921 | 9.8571 | 15.36 | 42,007–272,374 |

Means weight 20 families equally. All 560 final tree hashes and normalized
unrooted RF values matched the preceding run. Each method ran once per
case in cyclic order with JC DNA, a common NJ start, seed 0, SPR radius
five, one worker and a 60 s ceiling. GeneRax used native stopping.
aioi allowed 100 rounds, K = 24 and 500,000 evaluations including 29
reserved. Elapsed time and work varied. This shared-host comparison
does not exercise the eight-worker screen.

## December 24, 2026 — Integrated clade SPR · 8bce7815 · 0.1.61-dev

The [installed Release](validation/clade-followup-checks-20261224.md) and
GeneRax 2.1.3 completed **560/560 fresh fits** from 08:27:58 to 08:31:03 JST.
All 112 cases succeeded across all five methods. Missing, unavailable,
failed, partial, timed out, late, output error, cache error, resource
fallback, imported and reused counts were each 0/560. The
[independent audit](validation/clade-followup-checks-20261224.json)
verified all 560 inventories and 1,120 RF distances.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1876 | 11.2737 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1942 | 11.3300 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2609 | 7.5769 | 12.28 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2448 | 7.6938 | 12.03 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6051 | 9.7391 | 15.19 | 42,007–272,374 |

Normalized unrooted RF, wall and peak RSS means weight 20 families
equally. All five RF means matched the earlier December 24 run.
Each method ran once per case in cyclic order with JC DNA, a common
NJ start, seed 0, SPR radius five, one worker and a 60 s ceiling.
GeneRax used native stopping. aioi allowed 100 rounds, K = 24 and
500,000 evaluations including 29 reserved. Actual time and work varied.
This shared-host regression does not measure the eight-worker screen.

## December 24, 2026 — Clade SPR candidate · 0.1.61-dev

The installed Release from the [candidate based on 0dacff59](validation/clade-screen-production-20261223.md)
and GeneRax 2.1.3 completed **560/560 fresh fits** at 00:10:34–00:13:54 JST.
Missing, unavailable, failed, partial, timed out, late, error, resource
fallback, imported and reused counts were each 0/560. All five normalized
unrooted RF means matched the December 23 delivery to four decimals.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2321 | 11.2839 | 12.20 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.2307 | 11.3337 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2767 | 7.5829 | 12.14 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2578 | 7.8604 | 12.16 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6304 | 9.7255 | 15.30 | 42,007–272,374 |

Means give each of 20 families equal weight after averaging within family.
The [verification receipt](validation/clade-screen-production-20261223.json)
covers 560 output inventories, commands and process peaks, 224 GeneRax
model and rate checks, 336 aioi schema, evaluation budget and trace checks,
1,120 independent RF distances and five means.

Each method ran once per case in rotating order on 104 inside-reuse and
eight archived DL inputs with JC DNA, NJ starts, seed 0, radius five,
one worker and a common 60 s wall ceiling. GeneRax used native stopping.
aioi allowed 100 rounds, K = 24 and 500,000 evaluations including 29
reserved. Consumed time and evaluation counts differ. This single-worker
run on a shared M2 Max does not exercise the eight-worker screen.

## December 23 — 0.1.61-dev local delivery comparison

The installed Release and GeneRax 2.1.3 completed **560/560 fresh fits**
on December 23, 2026, 22:45:51–22:48:58 JST (186.95 s). Missing,
unavailable, failed, partial, timed out, late, error, imported and reused
rows were each 0/560. All five RF means matched the prior ordinary
comparison to four decimals.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations per fit |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1918 | 11.2795 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1981 | 11.3215 | 12.38 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2615 | 7.5973 | 12.25 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2449 | 7.8503 | 12.30 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6034 | 9.8647 | 15.23 | 42,007–272,374 |

Means for normalized unrooted RF, wall time and process peak RSS give
each of 20 families equal weight after averaging within family. The
[verification receipt](validation/main-delivery-061-20261223.json) covers
560 inventories, commands and process peaks, 224 GeneRax rate checks,
336 aioi schema, budget and trace checks, 1,120 independent RF distances
and five family means.

All methods ran once in rotating order on the same 104 inside-reuse
and eight archived DL inputs with JC DNA, NJ starts, seed 0, SPR radius
five, one worker and a 60 s wall ceiling. GeneRax used native stopping.
aioi allowed 100 rounds, K = 24 and 500,000 evaluations including 29
reserved for diagnostics and verification. Consumed time and work varied.
One run on a shared M2 Max cannot establish a speed change.

## December 23 — Combined η workers, small-join reuse and SPR · 0.1.60-dev

The installed combined Release and GeneRax 2.1.3 completed all 560 fresh
fits on December 23, 2026, 21:10:49–21:13:49 JST (179.83 s).
Missing, unavailable, failed, partial, timed out, late, error, imported
and reused rows were each 0/560. The [verification receipt](validation/combined-eta-workers-20261223.json)
covers 560 inventories, commands and peaks, 1,120 independent RF
distances and five means. All RF means match the previous ordinary
comparison to four decimals.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1818 | 11.268 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1871 | 11.317 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2550 | 7.585 | 12.38 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2371 | 7.708 | 12.38 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5860 | 9.540 | 14.86 | 42,007–272,374 |

Normalized unrooted RF, elapsed time and peak RSS give each of 20
families equal weight after averaging within family. All methods ran
on the same 104 inside-reuse and eight archived DL inputs with JC DNA,
NJ starts, seed 0, SPR radius five, one worker and a 60 s wall ceiling
in one cyclic rotation. GeneRax used its own stopping rules. aioi allowed
100 rounds, K = 24 and 500,000 evaluations including 29 reserved.
Consumed time and evaluation counts differed.

[Combined validation](validation/combined-eta-workers-20261223.md)
separates the eight-worker replay from these ordinary fits and links the
[small-join](validation/small-join-reuse-20261223.md),
[Linux reuse](validation/reuse-linux-20261223.csv),
[SPR](validation/parallel-boundary-spr-20261223.md),
[η](validation/eta_workers-20261223.md) and
[Shirokane trials](validation/spr-root-trials-20261223/README.md).
Release passed 116/116 CTests with references and benchmarks enabled,
the installed version contract and all 21 preserved spec hashes.

## December 23 — Unrestricted SPR worker sharing, 0.1.60-dev

The installed Release and GeneRax 2.1.3 ran all 112 cases per method
on December 23, 2026, 20:47:36–20:50:35 JST (179.91 s). All 560 fits
succeeded in a fresh cache. Missing, unavailable, failed, partial,
timed out, late, error, import and reuse counts were each 0/560.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1787 | 11.270 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1849 | 11.320 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2524 | 7.533 | 12.14 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2351 | 7.807 | 12.30 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5812 | 9.850 | 15.36 | 42,007–272,374 |

Normalized unrooted RF, wall time and peak RSS were averaged within
family and equally across 20 families. All RF means match the previous
ordinary run to four decimals. [Verification](validation/parallel-boundary-spr-20261223.json)
covered all 560 inventories and commands, 1,120 RF distances and five means.

The 104 inside-reuse and eight archived DL cases shared JC DNA, NJ starts,
seed 0, radius five, one worker and a 60 s ceiling in one cyclic repetition.
GeneRax used native stopping. aioi allowed 100 rounds, K = 24 and 500,000
evaluations including 29 reserved. Time consumed and counts differed.
[Validation](validation/parallel-boundary-spr-20261223.md) records the
protocol, executable hashes and separate eight-worker measurements.

## December 23 — Adaptive root screening, 0.1.60-dev

The installed Release and GeneRax 2.1.3 completed 560/560 fresh fits on
December 23, 2026, 17:57:38–18:00:39 JST (181.28 s). Each method ran
on every input. Reused, imported, missing, failed, partial, timed out,
late and error counts were each 0/560.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1783 | 11.265 | 12.20 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1855 | 11.318 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2548 | 7.458 | 12.12 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2389 | 7.680 | 11.94 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6011 | 9.464 | 15.03 | 42,007–272,374 |

Normalized unrooted RF, wall time and process peak RSS were averaged
within families, then equally across 20 families. All five RF means
match the previous ordinary comparison to four decimals. The
[independent audit](validation/adaptive-root-screen-20261223.json)
verified 560 inventories and commands, 1,120 RF distances and five means.

The 104 inside-reuse and eight DL cases shared JC DNA, NJ starts,
seed 0, SPR radius five, one worker and a 60 s wall ceiling per fit.
GeneRax used native stopping. aioi allowed 100 rounds, K=24 and
500,000 counted evaluations including 29 reserved. Actual time and work
differed. The single cyclic repetition checks ordinary inference.
[Separate eight-worker measurements](validation/adaptive-root-screen-20261223.md)
exercise the adaptive screen.

## December 23 — 0.1.60-dev delivery comparison

Installed aioi 0.1.60-dev and GeneRax 2.1.3 completed all 560 fits
on December 23, 2026, 16:44:03–16:47:14 JST (190.96 s).
All 112 cases succeeded across all five methods. Reused, imported,
missing, failed, partial, timed out, late and error counts were each 0/560.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations per fit |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1942 | 11.2884 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1996 | 11.3376 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2667 | 7.5641 | 12.28 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2526 | 7.7280 | 12.06 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6244 | 9.7374 | 15.39 | 42,007–272,374 |

Normalized unrooted RF, wall time and process peak RSS were averaged
within families, then equally across 20 families. All five RF means
match the prior ordinary comparison to four decimals. The
[independent audit](validation/main-delivery-060-20261223.json) verified all 560
inventories, commands and process peaks, 224 GeneRax model and rate
checks, 336 aioi schema, budget and trace checks, 1,120 RF distances
and five family means.

Each method used the same 104 inside-reuse and eight DL cases with JC DNA,
NJ starts, seed 0, one worker and SPR radius five. Each fit had a 60 s
wall ceiling. Conversion was off. GeneRax used native stopping. aioi
allowed 100 rounds, K=24 and 500,000 evaluations including 29 reserved
for diagnostics and verification. Consumed time and work differed.
Method order rotated across inputs. One-minute load on the shared
M2 Max ranged from 6.86 to 9.94. Local builds, tests and verification
ran outside the measurement window.
The single repetition limits conclusions about speed.

## December 23 — Recurrent DNA performance regression check

The installed Release build ran all five ordinary methods on December 23,
2026, 15:34:44–15:38:08 JST. Conversion was off. All 560 fits were
fresh, with zero reused or imported results. Each method succeeded on
112/112 inputs. Missing, failed, partial and timed out were each 0/560.
The independent audit verified all inventories, commands, process peaks,
1,120 RF distances and five family means. All five normalized unrooted
RF means match the previous readout to four decimals.

| Method | Success | Reused | RF | Wall s | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0 | 0.1300 | 0.2154 | 11.2890 |
| GeneRax DTL | 112/112 | 0 | 0.0981 | 0.2235 | 11.3437 |
| aioi DL | 112/112 | 0 | 0.1336 | 0.2846 | 7.5769 |
| aioi DTL | 112/112 | 0 | 0.1046 | 0.2651 | 7.8247 |
| aioi DTLX | 112/112 | 0 | 0.0866 | 0.6360 | 9.6162 |

The last three columns average within each of 20 families and then
weight families equally. GeneRax 2.1.3 and aioi 0.1.59-dev shared JC
DNA inputs, NJ starts, one worker, SPR radius five and 60 s per fit.
GeneRax used native stopping. aioi had 500,000 counted evaluations,
100 rounds and K=24. Actual work and time differed. The M2 Max had
concurrent load, including native tests. See the [protocol, binary
identities and separate recurrent timings](validation/xc-speed-20261223.md).

## December 23 — Conversion neighborhoods, refitting and ancestral pairs

The [conversion experiments](validation/conversion-extensions-20261223.md)
use separate opt-in modes. This regression check leaves those modes off.
The installed Release build (AppleClang, M2 Max, SHA-256
`ff7735624c6c412325cb7a3826aecce7c9cdf1dd7f45942a2cba5e7ef16c5656`)
ran all 336 aioi fits on December 23, 2026, 14:22:31–14:26:07 JST.
Exact execution keys and verified inventories allowed reuse of 224 GeneRax
fits from October 13, 2026, 17:18:28–17:19:23 JST. Each program used the
same 112 DNA JC inputs, NJ starts, one worker, SPR radius five and 60 s
wall ceiling. GeneRax used native stopping. The aioi limits were 500,000
evaluations and 100 rounds. Work consumed varies between programs.

| Method | Version | Success | Reused | Normalized unrooted RF | Family-mean wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3964 | 7.62 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3440 | 7.84 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 0.9029 | 9.68 |

The audit checked all 560 inventories, process peaks and commands,
1,120 RF values and all five means over 20 equally weighted families.
Missing, failed, partial and timed out each totaled 0/560. All 560
scientific records and the 336 aioi fitted diagnostics and ordered
traces matched 39121723. Concurrent builds, tests and inference limit
the interpretation of wall times.

## December 23 — Optional family-level X posterior and beta profiles

Apple M2 Max, AppleClang Release, installed aioi 0.1.59-dev
(SHA-256 `6ff296efa49a98775487743a95f603081a0824fcf42a1970e250b9a8aabc3c6e`).
The standing 112 DNA JC inputs in 20 equally weighted families used the
same NJ starts, one worker, SPR radius five and a 60 s wall ceiling.
GeneRax used native stopping. The aioi caps were 500,000 evaluations
and 100 rounds. Actual work varied. All 336 aioi executions were fresh
on December 23, 2026, 13:41:39–13:45:22 JST. Exact keys and inventories
matched 224 GeneRax runs on October 13, 2026, 17:18:28–17:19:23 JST.
The audit verified 560 inventories, peak RSS measurements and command
contracts, 1,120 RF values and all five family means. Missing, failed,
partial and timed out were each 0/560. The 560 scientific records and
336 aioi fit diagnostics and ordered traces matched the preceding
comparison at 605f6421. These ordinary runs leave the new reports off.
Concurrent testing and simulations limit interpretation of wall times.

| Method | Version | Success | Reused | Normalized unrooted RF | Family-mean wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3772 | 7.59 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3406 | 7.75 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 0.8997 | 9.82 |

## December 23 — Conditional copy backgrounds and recurrent C search

Apple M2 Max, AppleClang Release, installed aioi 0.1.59-dev
(SHA-256 `56e0870690ed4987b69f18bc04fde8e5cd21bd6d329402493e12aa8d85f70334`).
The common suite used 112 DNA JC inputs in 20 equally weighted families,
one worker, shared NJ starts, radius 5 and a 60 s wall ceiling.
GeneRax used its native stop and aioi had 500,000 evaluations and
100 rounds. Consumed time and work differed. The 336 aioi runs were
fresh from 13:01:59 to 13:06:21 JST on December 23, 2026. The 224
GeneRax runs reused exact keys and inventories from October 13, 2026,
17:18:28 to 17:19:23 JST. The independent audit verified all 560
inventories, peak RSS values and contracts, 1,120 RF values and all
five family means. Missing, failed, partial and timeout counts were
each 0/560. Scientific outputs, fitted diagnostics and ordered traces
matched the preceding installed build (d8745091). Concurrent tests
and [C experiments](validation/recurrent-search-20261223.md) affected
wall times. These ordinary runs leave the new options off.

| Method | Version | Success | Reused | Normalized unrooted RF | Family-mean wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.5289 | 7.56 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.5144 | 7.84 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 1.4439 | 9.68 |

## December 23 — Eight-donor terminal scoring and progress reporting

The installed AppleClang Release 0.1.59-dev build ran 336 new aioi
commands from 12:09:42 to 12:13:59 JST, December 23, 2026 on Apple M2
Max. The standing 112 DNA JC inputs, 20 equally weighted families,
one worker, 60 s common wall ceiling and aioi cap of 500,000 evaluations
were unchanged. GeneRax used native stopping. Actual work differed.
All 224 GeneRax keys and inventories matched the October 13, 2026,
17:18:28–17:19:23 JST measurements. Missing, failed, partial and
timed-out results were each 0/560. Independent checks verified all 560
inventories and 1,120 RF values. All 336 ordinary aioi fits and ordered
traces matched 9adb3270. The [C experiments](validation/conversion-search-20261223.md)
ran separately with overlapping load. These wall times cannot isolate
a speed change.

| Method | Version | Success | Reused | Normalized unrooted RF | Family-mean wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.4760 | 7.52 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.4278 | 7.69 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 1.1461 | 9.45 |

## December 23 — Optional mixture counts and DNA tract selection

Apple M2 Max, AppleClang Release 0.1.59-dev with conversion selection
and diagnostics off. New runs used 12:03:40–12:07:08 JST on December 23,
2026. The standing 112 JC inputs from 20 equally weighted families
used one worker, the shared 60 s wall ceiling and a 500,000-evaluation
cap for aioi. GeneRax used its native stopping rule. Consumption differed.
The GeneRax runs from October 13, 2026, 17:18:28–17:19:23 JST matched all
execution keys and verified inventories. Missing, failed, partial and timeout
counts were each 0/560. Concurrent testing precludes speed comparisons.

| Method | Version | Success | Reused | Normalized unrooted RF | Family-mean wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3992 | 7.55 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3883 | 7.73 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 1.0139 | 9.69 |

The independent audit with the current schema verified all 560 inventories
and 1,120 RF distances. All 336 new aioi fits and ordered traces matched
9adb3270. The [C-enabled study](validation/conversion-search-20261223.md)
uses a separate fixed-parameter design.

## December 23 — Tree choice with a conditional C mixture, validation only

The [new study](validation/conversion-tree-20261223.md) uses the
unchanged installed 9adb3270 executable. A fresh invocation of
`fair_compare.py` with that executable reused the 560 exact-key records
of the comparison immediately below. The full inventory and 1,120
independent RF checks passed. Each of GeneRax DL, GeneRax DTL, aioi DL,
aioi DTL and aioi DTLX had 112/112 successes. Missing, failed, partial
and timeout counts were each 0/560. All wall times below belong to the
listed October 13 and December 23 runs under a shared 60 s wall ceiling.
The conditional C mixture was tested separately in the development
scorer and has no standing-suite speed measurement.

## December 23 — Conditional X1 neighborhood and DNA tract profiles, 0.1.59-dev

The installed AppleClang Release binary ran the
[standing comparison](../benchmarks/generax/README.md) on Apple M2 Max
on December 23, 2026, from 11:11:02 to 11:14:26 JST. Both new diagnostics
were off. The 112 DNA JC inputs from 20 equally weighted families used
one worker and a common 60 s wall ceiling per input. Aioi also had a
500,000-evaluation cap. GeneRax used native stopping. Actual work
and consumed time differed. The 224 GeneRax records from October 13,
2026, 17:18:28–17:19:23 JST matched exact keys and verified inventories.
The audit verified all 560 runs and 1,120 independent RF distances.
Missing, failed, partial and timed-out runs were each 0/560.
The panel, simulations and local tests overlapped this measurement,
so the wall times do not establish a speed change.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3549 | 7.46 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3291 | 7.65 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 0.8068 | 9.56 |

All 336 fresh aioi runs matched 2c96b5e0 in fitted parameters,
objective, estimated tree and ordered search trace. See the
[conditional experiments](validation/terminal-conversion-20261223.md)
for the separate two-rate NNI and conversion diagnostics.

## December 23 — Restored single-species X1 and conditional profiles, 0.1.59-dev

The installed AppleClang Release executable ran the
[standing protocol](../benchmarks/generax/README.md) on Apple M2 Max
on December 23, 2026, from 09:41 to 09:45 JST. All methods used
the same 112 DNA JC inputs in 20 equally weighted families and one
worker with a 60 s wall ceiling per input. GeneRax used native stopping.
Aioi also had a 500,000-evaluation limit. Actual work and time differed.
The 224 GeneRax timings come from October 13, 2026, 17:18:28–17:19:23
JST, with exact execution keys and verified output inventories.
All 560 runs and 1,120 independent RF computations verified. Missing,
failed, partial and timeout counts were each 0/560. Local tests and
simulations overlapped these timings, which are descriptive only.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.4805 | 7.52 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.4256 | 7.75 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 1.1177 | 9.66 |

All 336 new aioi estimates, objectives, trees and ordered search traces
matched 1819cae9. These inputs represent 5–16 species, and the optional
profile was off. The [separate controls](validation/x1-scope-profile-20261223.md)
cover single-species fits, two-rate profiles and conditional event calls.

## December 23 — X1 species coverage and event reporting, 0.1.59-dev

The installed AppleClang Release build ran the
[standing protocol](../benchmarks/generax/README.md) on Apple M2 Max
on December 23, 2026. The 112 DNA JC inputs from 20 equally weighted
families used a single worker and a common 60 s wall ceiling. GeneRax
used its native stop, and aioi also had a 500,000-evaluation cap.
All 224 reused GeneRax records from October 13, 2026
(17:18:28–17:19:23 JST) matched exact keys and verified inventories.
The verifier confirmed all 560 records and 1,120 independent RF distances.
There were zero missing, failed, partial or timed-out runs out of 560.
Local tests and fixed-tree evaluations overlapped these timings.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3728 | 7.39 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3498 | 7.56 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 0.9907 | 9.22 |

All 336 fresh aioi runs matched the earlier December 23 zero-transfer
build in objective, tree, fitted parameters and ordered search trace.
Each DTLX input represented 5–16 species. The single-species constraint
was exercised separately in the
[Triphyophyllum check](validation/x1-species-20261223.md).

## December 23 — Zero-transfer root profiles, 0.1.59-dev

The installed Release binary ran on Apple M2 Max on December 23,
2026, using the [standing protocol](../benchmarks/generax/README.md).
The 112 JC inputs cover 20 equally weighted families with one worker,
a 60 s wall ceiling, 500,000 evaluations for aioi and native stopping
for GeneRax. The 224 GeneRax records from October 13, 2026
(17:18:28–17:19:23 JST) matched exact keys and verified inventories.
All 336 fresh aioi records matched the December 20 delivery in
likelihood, tree, fitted state and ordered trace. The verifier checked
1,120 RF distances. Missing, failed, partial and timed-out counts were
all zero out of 560. The suite overlapped local builds, tests and
component measurements. Timing is descriptive. The eight-worker
[large-tree path](validation/zero-transfer-roots-20261223.md) requires
separate tests.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.4299 | 7.35 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3598 | 7.59 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 1.0302 | 9.37 |

## aioi 0.1.59-dev delivery

The installed Release build ran on an Apple M2 Max on December 20,
2026. The [standing comparison](../benchmarks/generax/README.md)
used 112 JC inputs from 20 equally weighted families, one worker and
a 60 s wall limit per run. Aioi allowed 500,000 evaluations. GeneRax
used its own stopping rule. Actual work and elapsed time varied.

All 336 fresh aioi results matched the `0.1.58-dev` restart candidate
in fitted states, likelihoods, trees and search order. Only the
software version changed in the traces. The 224 GeneRax results used
exact execution keys and verified inventories from October 13, 2026
(17:18:28–17:19:23 JST).
There were no missing, failed, partial or timed-out runs. The Mac sanitizer checks and a local Linux build overlapped part of
the suite. Timings across sessions and loads are descriptive.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.59-dev | 112/112 | 0 | 0.1336 | 0.3660 | 7.41 |
| aioi DTL | 0.1.59-dev | 112/112 | 0 | 0.1046 | 0.3231 | 7.60 |
| aioi DTLX | 0.1.59-dev | 112/112 | 0 | 0.0866 | 0.7674 | 9.29 |

[Delivery verification](validation/main-delivery-059-20261220.json)

## December 20 — DTLX restart and boundary seed options

The installed 0.1.58-dev Release build ran the [standing suite](../benchmarks/generax/README.md)
on Apple M2 Max on December 20, 2026. Each of 112 JC inputs received
one worker and a 60 s wall ceiling. The table weights 20 families
equally. Aioi had 500,000 evaluations. GeneRax followed its own stop
rules. Equal ceilings allow different work and elapsed time.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.2642 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.3111 |
| aioi DL | 0.1.58-dev | 112/112 | 0 | 0.1336 | 0.2497 | 7.3079 |
| aioi DTL | 0.1.58-dev | 112/112 | 0 | 0.1046 | 0.2338 | 7.5218 |
| aioi DTLX | 0.1.58-dev | 112/112 | 0 | 0.0866 | 0.5799 | 9.4408 |

All 560 runs succeeded with zero missing, failed, partial or timeout rows.
The audit checked 560 output inventories and 1,120 RF distances.
The GeneRax rows reuse verified exact keys from October 13, 2026,
17:18:28–17:19:23 JST. The 336 fresh aioi runs matched the installed
parent in scores, fitted parameters, trees, diagnostics and ordered
traces. These default JC commands leave the new options inactive.
See the [separate DTLX validation](validation/dtlx-restarts-20261220.md)
for actual use of each option. Timing comparisons across dates and loads
are descriptive.

## December 20 — Large-tree FreeRate line search

The installed 0.1.58-dev Release binary ran the [standing suite](../benchmarks/generax/README.md)
on Apple M2 Max on December 20, 2026. Family means weight 20 families
equally across 112 JC inputs. Each task had one worker and the same
60 s wall ceiling. Aioi had a 500,000-evaluation cap. GeneRax used its
own stopping rules. Work counts and consumed time can differ.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.2642 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.3111 |
| aioi DL | 0.1.58-dev | 112/112 | 0 | 0.1336 | 0.2455 | 7.3059 |
| aioi DTL | 0.1.58-dev | 112/112 | 0 | 0.1046 | 0.2294 | 7.5299 |
| aioi DTLX | 0.1.58-dev | 112/112 | 0 | 0.0866 | 0.5712 | 9.2410 |

All 560 rows succeeded with zero missing, failed, partial or timed-out
rows. The audit verified output inventories and 1,120 independent RF
distances. The GeneRax measurements used exact verified keys from
October 13, 2026, 17:18:28–17:19:23 JST. The 336 fresh aioi executions
matched the installed parent in fitted parameters, trees, scores,
diagnostics and ordered traces. Session timing and machine load can vary.
JC inputs do not activate the new [FreeRate schedule](validation/free-rate-line-20261220.md).

## December 20 — Ordered DTLX profiles across 19,997 root placements

The installed Release binary ran the [standing suite](../benchmarks/generax/README.md)
on an Apple M2 Max on December 20, 2026. The suite weights 20 families
equally across 112 JC inputs, with one worker and a 60 s wall ceiling.
Aioi had 500,000 evaluations per input. GeneRax used its own stop rule.
The shared ceiling allows different work counts and elapsed times.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.2642 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.3111 |
| aioi DL | 0.1.58-dev | 112/112 | 0 | 0.1336 | 0.3207 | 7.3826 |
| aioi DTL | 0.1.58-dev | 112/112 | 0 | 0.1046 | 0.3017 | 7.5174 |
| aioi DTLX | 0.1.58-dev | 112/112 | 0 | 0.0866 | 0.7480 | 9.5497 |

No missing, failed, partial or timed-out rows occurred. The audit
verified 560 inventories and 1,120 RF measurements. The 224 GeneRax
rows used exact keys from October 13, 2026, 17:18:28–17:19:23 JST.
All 336 new aioi rows matched the installed parent in fitted states,
trees, scores and byte-for-byte search traces. The recorded rate-cache
memory estimate grew by 24 bytes per run from the worker pointer in
three cached backends. The different timing sessions and local machine
load limit interpretation of elapsed times. These one-worker inputs
test regressions outside the large DTLX path.

[Root profiling measurements](validation/ordered-dtlx-roots-20261220.md)

## aioi 0.1.58-dev delivery

The installed Release build ran on an Apple M2 Max on December 20,
2026. The [standing comparison](../benchmarks/generax/README.md)
used 112 JC inputs from 20 equally weighted families, one worker and
a 60 s wall limit per run. Aioi allowed 500,000 evaluations. GeneRax
used its own stopping rule. Actual work and elapsed time varied.

All 336 fresh aioi results matched the last `0.1.57-dev` candidate
in fitted states, likelihoods, trees and search order. Only the
software version changed in the traces. The 224 GeneRax results used
exact execution keys and verified inventories from October 13, 2026
(17:18:28–17:19:23 JST).
There were no missing, failed, partial or timed-out runs. The timings
come from different sessions and serve as regression checks.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.58-dev | 112/112 | 0 | 0.1336 | 0.2823 | 7.38 |
| aioi DTL | 0.1.58-dev | 112/112 | 0 | 0.1046 | 0.2737 | 7.58 |
| aioi DTLX | 0.1.58-dev | 112/112 | 0 | 0.0866 | 0.6657 | 9.34 |

[Delivery verification](validation/main-delivery-058-20261220.json)

## December 20 — Resolve zero-edge SPR placements before sequence pruning

The installed Release build of `19a4c598` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-zeroearly` (December 20, 07:04:57–07:14:10 JST).
The binary SHA-256 starts with `3b51ab7f47da394f`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3297 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3590 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.8470 | 7.44 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.7637 | 7.70 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 2.1435 | 9.71 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/zero-edge-panels-20261220.md) for the target workload.

## December 20 — Reuse NNI calculations in adaptive FreeRate searches from 250 tips

The installed Release build of `0499b0e4` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-nni250` (December 20, 06:45:45–06:55:07 JST).
The binary SHA-256 starts with `8e4c7abcf02d6e2e`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3239 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3526 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.8570 | 7.42 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.7770 | 7.68 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 2.2795 | 9.66 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/nni-250-20261220.md) for the target workload.

## December 20 — Check Arm graft vectors with paired minima and maxima

The installed Release build of `8848b680` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-peaks` (December 20, 06:33:16–06:39:57 JST).
The binary SHA-256 starts with `c0288a14ae103f07`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3063 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3030 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.6343 | 7.43 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.5697 | 7.64 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.6575 | 9.40 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/graft-vector-peaks-20261220.md) for the target workload.

## December 20 — Share Arm DNA transitions across four internal pattern classes

The installed Release build of `383f03b0` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-dnaquartet` (December 20, 06:25:20–06:29:46 JST).
The binary SHA-256 starts with `c0288a14ae103f07`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2667 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2726 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3663 | 7.41 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3596 | 7.64 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.8778 | 9.42 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/dna-row-fit-20261220.md) for the target workload.

## December 20 — Use ordered Arm projections in medium protein SPR searches

The installed Release build of `696034c9` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-medprojection` (December 20, 06:13:15–06:20:38 JST).
The binary SHA-256 starts with `c0288a14ae103f07`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3115 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3284 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.6654 | 7.42 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.5758 | 7.66 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.6418 | 9.45 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/medium-lg-spr-20261220.md) for the target workload.

## December 20 — Evaluate independent subtrees in large DTLX rate trials

The installed Release build of `8b6e6849` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-ratecut` (December 20, 06:00:45–06:06:41 JST).
The binary SHA-256 starts with `6496a11529cb34c9`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3014 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3209 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4959 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4490 | 7.60 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2245 | 9.45 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/parallel-rate-20261220.md) for the target workload.

## December 20 — Split balanced LG model fits across Arm subtrees

The installed Release build of `f645e043` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-lgcut` (December 20, 05:48:19–05:54:29 JST).
The binary SHA-256 starts with `b966c16b64b2900f`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2966 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3140 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.5534 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4883 | 7.55 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.4231 | 9.57 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/subtree-fit-20261220.md) for the target workload.

## December 20 — Extend paired Arm protein fits to the subtree-scale workspace

The installed Release build of `5d45cea5` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-medlgfit` (December 20, 05:30:15–05:35:38 JST).
The binary SHA-256 starts with `b966c16b64b2900f`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2939 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2922 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4681 | 7.32 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4217 | 7.56 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1530 | 9.57 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/medium-lg-fit-20261220.md) for the target workload.

## December 20 — Reuse medium NNI scores and recheck mixed shortlists

The installed Release build of `d59efbb0` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-nnmedium` (December 20, 04:58:30–05:02:43 JST).
The binary SHA-256 starts with `b966c16b64b2900f`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3100 | 11.28 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3096 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3398 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3139 | 7.57 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7687 | 9.57 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/medium-nni-shortlist-20261220.md) for the target workload.

## December 20 — Project two LG model rows together on Linux Arm

The installed Release build of `d42d7d3e` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-lgfit` (December 20, 04:47:31–04:52:25 JST).
The binary SHA-256 starts with `aef669fa79376f88`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3055 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3107 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3967 | 7.31 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3623 | 7.58 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.0057 | 9.42 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/arm-protein-fit-20261220.md) for the target workload.

## December 20 — Schedule more local DTLX cuts per worker

The installed Release build of `853e234f` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-lg141` (December 20, 04:34:55–04:42:37 JST).
The binary SHA-256 starts with `da2216b08d872645`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3151 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3242 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.7214 | 7.33 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.6370 | 7.56 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.7774 | 9.51 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/local-cut-workers-20261220.md) for the target workload.

## December 20 — Combine local rotation sources before solving

The installed Release build of `a50cf5e0` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-lg136b` (December 20, 04:17:50–04:27:14 JST).
The binary SHA-256 starts with `1128281a25c9fd48`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3345 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3453 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.8856 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.8088 | 7.53 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 2.2625 | 9.56 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/local-rotation-sources-20261220.md) for the target workload.

## December 20 — Reuse candidate scoring on a second unrestricted pass

The installed Release build of `0034c15a` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-re133` (December 20, 03:40:40–03:48:31 JST).
The binary SHA-256 starts with `72d18e75c8a5e30c`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3226 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3302 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.7479 | 7.37 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.6699 | 7.55 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.9251 | 9.30 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/streamed-rescoring-20261220.md) for the target workload.

## December 20 — Reuse outside messages and protein midpoint projections on full sparse scans

The installed Release build of `ca0e56fe` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-p127` (December 20, 03:24:04–03:32:35 JST).
The binary SHA-256 starts with `072b1838f2892b07`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3208 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3414 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.7874 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.7257 | 7.64 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 2.0599 | 9.51 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/sparse-outside-20261220.md) for the target workload.

## December 20 — Share outside messages across positive X1 radius-four SPR cuts

The installed Release build of `b4936d99` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-l126` (December 20, 03:11:54–03:16:57 JST).
The binary SHA-256 starts with `d5744c3e6935f3d6`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2959 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3044 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4313 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3880 | 7.51 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.0712 | 9.43 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/local-x1-grafts-20261220.md) for the target workload.

## December 20 — Sum conservative conditional SPR bounds for 16 ARM targets at a time

The installed Release build of `8119dfd8` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-p121` (December 20, 03:02:33–03:08:13 JST).
The binary SHA-256 starts with `4ddc3d6c986efc0e`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2902 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2995 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.5017 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4390 | 7.61 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2539 | 9.63 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/arm-target-bounds-20261220.md) for the target workload.

## December 20 — Reuse single-state reconciliation across adjacent NNI proposals

The installed Release build of `33a1d70c` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-r104` (December 20, 02:53:25–02:58:46 JST).
The binary SHA-256 starts with `280db2f26e481144`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2926 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2945 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4640 | 7.29 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4048 | 7.52 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1532 | 9.50 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/single-state-nni-20261220.md) for the target workload.

## December 20 — Skip inactive SPR midpoints and compact ordered score columns

The installed Release build of `50121cd9` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-p107` (December 20, 02:43:20–02:48:33 JST).
The binary SHA-256 starts with `d6b5df73306779af`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2951 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3028 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4585 | 7.32 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3982 | 7.51 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1483 | 9.36 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/sparse-ranked-sums-20261220.md) for the target workload.

## December 20 — Use fixed-width branch messages on large ARM FreeRate trees

The installed Release build of `31ceb7f9` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-e118` (December 20, 02:34:07–02:38:49 JST).
The binary SHA-256 starts with `4872ea4b102fcdff`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2950 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3040 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3881 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3467 | 7.60 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.0070 | 9.59 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/arm-branch-rows-20261220.md) for the target workload.

## December 20 — Reuse single-state reconciliation scores in ranked SPR panels

The installed Release build of `d2ac9d13` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-r103` (December 20, 02:25:10–02:30:27 JST).
The binary SHA-256 starts with `94c0bd03d0f783b3`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2903 | 11.26 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2991 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4507 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4147 | 7.65 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1771 | 9.57 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/ranked-lossless-reconciliation-20261220.md) for the target workload.

## December 20 — Check individual SPRs before accepting fixed-length NNI groups

The installed Release build of `9f92602e` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-fx88` (December 20, 02:15:07–02:19:47 JST).
The binary SHA-256 starts with `1a23cf0ef7241c26`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2922 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3014 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3869 | 7.36 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3528 | 7.64 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.9520 | 9.49 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/fixed-spr-nni-groups-20261220.md) for the target workload.

## December 20 — Screen medium SPR panels and keep candidates near shortlist cutoffs

The installed Release build of `5594a891` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-mid72` (December 20, 02:05:18–02:10:56 JST).
The binary SHA-256 starts with `84a3b846ba55e070`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2911 | 11.26 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3033 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4670 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4140 | 7.65 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2002 | 9.58 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/midsize-spr-bounds-20261220.md) for the target workload.

## December 20 — Eight workers on more unrestricted FreeRate scans

The installed Release build of `b002969d` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-mid71` (December 20, 01:53:20–01:59:11 JST).
The binary SHA-256 starts with `8f0fe24414fb898c`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2969 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3047 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4923 | 7.40 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4795 | 7.66 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2984 | 9.46 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/midsize-spr-workers-20261220.md) for the target workload.

## December 20 — Use larger ranked SPR panels and reject DNA targets earlier

The installed Release build of `a493e2c0` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-wide91` (December 20, 01:40:55–01:46:08 JST).
The binary SHA-256 starts with `cef10e6350f28ebb`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2949 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3050 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4464 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4119 | 7.65 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1649 | 9.39 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/wider-ranked-spr-panels-20261220.md) for the target workload.

## December 20 — Advance screened SPR placements in runs

The installed Release build of `1050bec7` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-cursor78` (December 20, 01:28:52–01:36:38 JST).
The binary SHA-256 starts with `4cc59e1392af7edb`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3162 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3233 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.7067 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.6071 | 7.68 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.7929 | 9.57 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/streamed-spr-runs-20261220.md) for the target workload.

## December 20 — Use neighboring clades in the SPR likelihood bound

The installed Release build of `e9cc7e2b` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-cond74` (December 20, 01:11:50–01:20:12 JST).
The binary SHA-256 starts with `0535e1eb395968e1`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2957 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3232 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.8085 | 7.39 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.7229 | 7.61 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 2.0741 | 9.36 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/conditional-spr-bounds-20261220.md) for the target workload.

## December 20 — Enable opt-in grouping for fixed FreeRate NNI

The installed Release build of `a61ba051` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-fixedonly` (December 20, 00:55:25–01:02:50 JST).
The binary SHA-256 starts with `28530212b316375c`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2872 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3027 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.6698 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.6121 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.7287 | 9.46 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/fixed-nni-batches-20261220.md) for the target workload.

## December 20 — Recheck fixed NNI contenders and reuse shared table timings

The installed Release build of `d91d7f9e` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-nni69` (December 20, 00:33:36–00:40:47 JST).
The binary SHA-256 starts with `423f5923b7bb0290`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2797 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2955 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.6963 | 7.36 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.6137 | 7.61 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.7998 | 9.44 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/fixed-nni-checks-20261220.md) for the target workload.

## December 20 — Order bounded SPR blocks by expected separation

The installed Release build of `2e72af72` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261220-sort42` (December 20, 00:16:06–00:21:36 JST).
The binary SHA-256 starts with `99e99677c2b4c578`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2772 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2855 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4953 | 7.32 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4502 | 7.58 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2303 | 9.60 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/ordered-spr-blocks-20261220.md) for the target workload.

## December 19 — Ranked lossless SPR sequence cutoffs

The installed Release build of `8cb8025e` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-ff3rank` (December 19, 23:59:37–December 20, 00:05:14 JST).
The binary SHA-256 starts with `946e60341dae6292`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2797 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2855 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.5181 | 7.41 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4630 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2461 | 9.48 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/sequence-only-spr-ranks-20261220.md) for the target workload.

## December 19 — Mapped NNI exchanges and SPR targets

The installed Release build of `8be05946` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-xshape52b` (December 19, 23:40:09–23:45:08 JST).
The binary SHA-256 starts with `824f2142658240f8`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3122 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3343 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4045 | 7.45 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3691 | 7.72 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.9824 | 9.50 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/mapped-x1-exchanges-20261219.md) for the target workload.

## December 19 — Mapped SPR cuts at zero η

The installed Release build of `478e4107` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-zero28` (December 19, 23:26:06–23:31:18 JST).
The binary SHA-256 starts with `4aa81838ee2511d0`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3285 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3350 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4193 | 7.39 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3975 | 7.60 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.9921 | 9.47 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/zero-eta-mapped-cuts-20261219.md) for the target workload.

## December 19 — Sequence rechecks on zero-length SPR components

The installed Release build of `8b9eaece` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-zero19` (December 19, 23:14:29–23:20:21 JST).
The binary SHA-256 starts with `5927ad521be69562`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3091 | 11.28 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3169 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.5311 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4738 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.3749 | 9.35 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The measured cache size included an extra 24 bytes
in each DTL rate cache, from the stored η in its three backends.
This shared host was also running other analyses. We use the JC
panel for output checks. See the
[paired measurements](validation/zero-length-spr-20261219.md) for the target workload.

## December 19 — Sequence bounds for positive-η SPR

The installed Release build of `e85a0d9d` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-xfilter49` (December 19, 23:05:22–23:09:17 JST).
The binary SHA-256 starts with `789f9d1224f6a294`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2561 | 11.28 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2721 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3210 | 7.36 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2888 | 7.59 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7292 | 9.59 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/positive-eta-spr-filter-20261219.md) for the target workload.

## December 19 — Parallel positive-η NNI reconciliation

The installed Release build of `b288f8dd` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-nnipar48` (December 19, 22:54:29–22:58:09 JST).
The binary SHA-256 starts with `481564cc6dcebd9f`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2317 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2375 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3042 | 7.37 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2824 | 7.64 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6941 | 9.61 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/parallel-x1-nni-20261219.md) for the target workload.

## December 19 — LG+R4 radius-four searches on ARM

The installed Release build of `939fb1bd` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-local37` (December 19, 22:43:56–22:47:34 JST).
The binary SHA-256 starts with `0a99ce184e37b408`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2311 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2406 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3001 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2751 | 7.51 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6858 | 9.47 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/local-arm-lg-20261219.md) for the target workload.

## December 19 — Equivalent mapped cuts in positive-η SPR

The installed Release build of `e3a8212c` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-mirrored43` (December 19, 22:32:12–22:35:54 JST).
The binary SHA-256 starts with `a0c2c34c148f1fba`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2564 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2670 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3194 | 7.36 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2926 | 7.55 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7298 | 9.27 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/mapped-spr-cuts-20261219.md) for the target workload.

## December 19 — Residual-checked ARM solves for placement scores

The installed Release build of `f664ec26` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-arm39` (December 19, 22:18:39–22:22:37 JST).
The binary SHA-256 starts with `ffc97bbf96b7371d`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2748 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2803 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3265 | 7.41 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3149 | 7.65 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7756 | 9.66 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/arm-graft-solve-20261219.md) for the target workload.

## December 19 — Direct terminal scores in positive-η SPR

The installed Release build of `b229147f` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-leaf19` (December 19, 22:10:35–22:14:59 JST).
The binary SHA-256 starts with `f8818e034be3c358`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2885 | 11.28 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2973 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3606 | 7.38 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3388 | 7.63 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.8589 | 9.63 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/x1-terminal-targets-20261219.md) for the target workload.

## December 19 — Factored reconciliation for positive η and transfer

The installed Release build of `e978a9e3` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-factor19` (December 19, 22:02:49–22:07:33 JST).
The binary SHA-256 starts with `2c8a585580d60d67`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3016 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2990 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3967 | 7.39 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3582 | 7.52 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.9760 | 9.43 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/factored-x1-spr-20261219.md) for the target workload.

## December 19 — One-state reconciliation in sparse SPR scans

The installed Release build of `1942c484` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-single19` (December 19, 21:55:59–22:00:17 JST).
The binary SHA-256 starts with `9b5988329297014d`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2858 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2925 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3659 | 7.43 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3400 | 7.66 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.8623 | 9.59 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/lossless-single-state-20261219.md) for the target workload.

## December 19 — Advancing past incompatible SPR placements

The installed Release build of `e6905ee8` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-jump19` (December 19, 21:49:48–21:52:57 JST).
The binary SHA-256 starts with `4ce3a6253d561a81`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1975 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2067 | 11.30 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2700 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2532 | 7.55 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6338 | 9.36 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/sparse-spr-cursor-20261219.md) for the target workload.

## December 19 — Fixed FreeRate models with fitted branches

The installed Release build of `4b04ebe2` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-branch19` (December 19, 21:07:21–21:11:05 JST).
The binary SHA-256 starts with `33901477dabc3ab0`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2516 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2419 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3016 | 7.39 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2830 | 7.62 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7076 | 9.68 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/fixed-freerate-branches-20261219.md) for the target workload.

## December 19 — Sparse SPR site projections

The installed Release build of `3a046f6f` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-slab19` (December 19, 20:52:17–20:56:42 JST).
The binary SHA-256 starts with `60fbe05e7c07588d`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.3079 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.3143 | 11.31 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3949 | 7.35 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.3422 | 7.63 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.9086 | 9.59 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/sparse-projections-20261219.md) for the target workload.

## December 19 — Larger sparse SPR batches

The installed Release build of `8be12e04` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-wider19` (December 19, 20:25:55–20:28:57 JST).
The binary SHA-256 starts with `aa7d2c1657ad2c4b`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1775 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1836 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2591 | 7.23 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2426 | 7.48 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6008 | 9.45 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/sparse-spr-panels-20261219.md) for the target workload.

## December 19 — Large DTL sequence bounds

The installed Release build of `08332545` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-wide19` (December 19, 20:12:53–20:16:08 JST).
The binary SHA-256 starts with `392551e8f8b43fd5`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1966 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2052 | 11.30 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2735 | 7.28 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2517 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6135 | 9.37 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/spr-large-bounds-20261219.md) for the target workload.

## December 19 — Sparse lossless SPR with deferred trees

The installed Release build of `0af7e1ff` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-sparse19-1219` (December 19, 19:57:54–20:00:51 JST).
The binary SHA-256 starts with `5cd4fa88c64d7c92`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1727 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1798 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2517 | 7.22 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2334 | 7.49 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5777 | 9.33 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/sparse-lossless-spr-20261219.md) for the target workload.

## December 19 — DTL score reuse for sister tips

The installed Release build of `21dcd107` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-sisters-1219` (December 19, 19:41:14–19:44:18 JST).
The binary SHA-256 starts with `01ab789490a79eaf`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1818 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1899 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2610 | 7.30 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2430 | 7.50 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6022 | 9.19 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/spr-sister-reuse-20261219.md) for the target workload.

## December 19 — X1 compatibility at zero transfer and loss

The installed Release build of `87c54b33` with this change ran on
Apple M2 Max with AppleClang 21. We supplied it to
`benchmarks/generax/fair_compare.py --aioi` under epoch
`profile-20261219-lossless-x1-1219` (December 19, 19:33:14–19:36:16 JST).
The binary SHA-256 starts with `73df2e780c9bb809`. The standing JC panel
used 112 inputs, one worker and a 60 s ceiling per method.
GeneRax used native stopping and aioi allowed 500,000 evaluations.
Actual work and elapsed times varied. The means give the 20 families
equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1792 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1848 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2594 | 7.22 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2424 | 7.48 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6003 | 9.32 | 0.1716 |

All 560 runs were fresh. There were no partial, missing, failed or
timed-out rows. The independent audit verified the inventories, peak
RSS and 1,120 RF distances. All 560 scientific results and all 336
aioi fitted states and ordered traces matched the December 14 control.
The sole diagnostic difference was an extra 24 bytes accounted for
in each DTL rate cache, from the stored η in its three backends.
A separate analysis was active on this host. This suite does not
exercise the large-tree optimization. See the
[paired measurements](validation/lossless-x1-spr-20261219.md) for the target workload.

## December 16 — Medium-tree SPR bounds

The installed Release build of `6e349434` plus the SPR bound ran
`benchmarks/generax/fair_compare.py --aioi` on Apple M2 Max from
08:41:18 to 08:44:17 JST. Epoch `profile-20261216-bound6-1216-0837`
used the full JC suite. All 560 runs were fresh and verified with no
partial, missing, failed or timed-out results. All 560 scientific records
and 336 Aioi fitted states and ordered traces matched the reference.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1759 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1850 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2560 | 7.23 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2370 | 7.53 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5975 | 9.53 | 0.1716 |

These means give the 20 families equal weight. Each method had one
worker and a 60 s ceiling. GeneRax used native stopping and Aioi allowed
500,000 evaluations. Consumed time and work differed. Another analysis
used about one CPU on the Mac. The JC regression does not exercise
FreeRate screening. The [paired Shirokane validation](validation/spr-bounds-20261216.md)
measures its effect on GTR+R4 and LG+R4.

## December 16 — Optional DTLX restart

The installed Release candidate built from `15067bfd` plus the restart
change ran the full JC suite on Apple M2 Max with
`benchmarks/generax/fair_compare.py --aioi`. Epoch
`profile-20261215-0843-restart2-1215-2046` covered December 15,
20:46:30–20:49:27 JST. All 560 runs were fresh. There were no partial,
missing, failed or timed-out results. All 560 scientific records and
336 Aioi fitted states and traces matched the regression reference.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1739 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1800 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2531 | 7.25 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2361 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5850 | 9.46 | 0.1716 |

Means weight the 20 families equally. Each process used one worker
with a 60 s wall ceiling. GeneRax stopped natively and Aioi allowed up
to 500,000 evaluations. Actual time and work varied. Another analysis
used about one CPU on this Mac. This single-worker panel checks regression
behavior. The [eight-core study](validation/positive-restart-20261216.md)
exercises the restart change.

## December 15 — External substitution starting values

The installed AppleClang Release build from `96b6443d` ran the standing JC
panel on Apple M2 Max with `benchmarks/generax/fair_compare.py --aioi`.
All 560 runs were fresh on December 15, 2026, 13:45:41–13:48:45 JST,
under epoch `profile-20261215-0843-model-transfer15`. Each of 20 families
has equal weight. Each job used one worker and a 60 s wall ceiling.
GeneRax used native stopping. Aioi allowed 500,000 evaluations. Consumed
time and evaluation counts varied.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1797 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1842 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2581 | 7.34 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2450 | 7.47 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5876 | 9.40 | 0.1716 |

Zero missing, failed, partial or timed-out rows. The independent audit
verified 560 output inventories, process peaks and command contracts,
1,120 RF values and 336 native schema, budget and trace checks.
All 560 scientific records and 336 paired diagnostics and ordered traces
matched the December 14 reference. This shared-host regression test uses
ordinary JC starts. See the [GTR/LG suite](../benchmarks/model_transfer/README.md)
for the separate handoff experiment.

## December 15 — Positive-η SPR reuse

An installed AppleClang Release build of aioi 0.1.57-dev with
positive-η graft scoring ran the standing JC comparison on Apple
M2 Max. The run used `benchmarks/generax/fair_compare.py --aioi`
and epoch `profile-20261215-0843-x1-outside3-1215`. All 560 runs
were fresh, December 15, 2026, 09:52:45–09:56:39 JST. Each used one
worker and a 60 s wall ceiling. GeneRax used its native stopping
rule and aioi had a 500,000-evaluation ceiling. Elapsed time and
work consumed varied. Each of 20 families has equal weight.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2341 | 11.26 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2339 | 11.30 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.3068 | 7.25 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2864 | 7.54 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.7150 | 9.30 | 0.1716 |

There were no missing, partial, timed-out or failed runs. The audit
verified all 560 inventories, 560 process peaks and 1,120 independent
RF values. All 560 scientific records and 336 aioi fitted diagnostic
and ordered trace pairs matched the December 14 reference. The JC
panel exercises regression coverage. Other concurrent work affects
local timings. The [eight-core measurements](validation/x1-spr-20261215.md)
exercise the new FreeRate path.

## December 15 — Eight workers for unscreened DTLX root profiles

The installed AppleClang 21 Release binary ran the standing JC panel
with `benchmarks/generax/fair_compare.py --aioi` on Apple M2 Max.
All 560 rows ran fresh on December 15, 2026, 08:43:48–08:46:47 JST,
under epoch `profile-20261215-0843-wide15`. The means give each of
20 families equal weight. Each input had one worker and a 60 s ceiling.
GeneRax stopped natively, and aioi had a limit of 500,000 evaluations.
Work consumed differed.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1767 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1832 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2582 | 7.17 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2383 | 7.45 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5885 | 9.12 | 0.1716 |

No missing, partial, timed-out or failed runs. The audit verified
560 complete inventories, 560 process peaks and 1,120 RF distances.
All 560 scientific rows and 336 fitted aioi diagnostic and ordered
trace pairs matched the December 14 reference. The one-worker panel
does not activate the new path. The [eight-core measurements](validation/wide-roots-20261215.md)
cover both sequence models.

Shirokane job 135896660 ran the same panel with the same limits and
averaging on core 0 of node-08c0c using build 135896654. The control ran
all 560 records fresh on December 15, 2026, 08:47:48–08:52:53 JST.
The candidate reused the 224 GeneRax records from that run after
checking execution keys and output inventories. All 336 candidate
aioi records ran fresh at 08:53:12–08:57:22 JST. All 560 scientific
results matched within this Linux pair, including 336 fitted states
and ordered traces. No missing, partial, failed or timed-out rows.
The following means are for the Linux candidate run.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2180 | 13.88 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0939 | 0.0441 | 0.2244 | 13.95 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4515 | 10.17 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4322 | 10.23 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1686 | 11.45 | 0.1716 |

## December 15 — Automatic η bounds on smaller species trees

The installed AppleClang 21 Release build ran the standing JC panel with
`benchmarks/generax/fair_compare.py --aioi` on Apple M2 Max. All 560
records ran fresh on December 15, 2026, 08:05:18–08:08:12 JST,
under epoch `branch-20261215-0751-bound15`. Each input had one worker and
60 seconds. Aioi allowed 500,000 evaluations and GeneRax used native
stopping. Consumed work differed. Each of 20 families contributes
equally to each mean.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1729 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1789 | 11.28 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2460 | 7.14 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2307 | 7.41 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5747 | 9.40 | 0.1716 |

No records were missing, failed, partial or timed out. The audit
verified all inventories, process peak measurements and 1,120 RF
distances. All 560 scientific rows and 336 fitted aioi diagnostics
and ordered traces matched the December 14 control. One worker cannot
activate the new screen. See the [eight-thread tests](validation/small-species-eta-20261215.md)
for measurements of that change.

## December 15 — GTR+R4 model trials and branch sweeps

On December 15, 2026, 07:51:58–07:55:07 JST, the installed AppleClang 21
Release executable ran the JC panel on Apple M2 Max using
`benchmarks/generax/fair_compare.py --aioi` and timing epoch
`branch-20261215-0751-all15`. All 560 timings were fresh. Each input
had one worker and a 60 s ceiling. GeneRax stopped natively and aioi
had a 500,000-evaluation limit. Work consumed differed. The values
below are means giving each of 20 families equal weight. Other tests
and a DNA benchmark overlapped.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1840 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1915 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2679 | 7.18 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2515 | 7.44 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6180 | 9.33 | 0.1716 |

The audit verified all inventories, peak RSS records and 1,120 RF
distances. No results were missing, partial, failed or timed out.
All 560 scientific results and 336 fitted aioi diagnostic and ordered
trace pairs matched the December 14 reference. The JC panel checks
regression coverage. The [eight-thread FreeRate tests](validation/sequence-fits-20261215.md)
exercise the changed paths directly.

Shirokane job 135888657 repeated this audit with build 135888652
on one pinned core of node-0e153 using the same limits, panel and averaging.
The control ran all 560 rows fresh on December 15, 07:55:56–08:00:51
JST. The candidate reused its 224 verified GeneRax records and ran
336 fresh aioi rows at 08:01:09–08:05:10 JST. All 560 scientific
records and all 336 fitted states and ordered traces agreed within
the Linux comparison. No rows were missing, partial, failed or
timed out. These are the candidate results for this host.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2069 | 13.91 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0939 | 0.0441 | 0.2129 | 13.96 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.4353 | 10.17 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4159 | 10.24 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.1250 | 11.46 | 0.1716 |

## December 15 — Root profiles below 253 gene copies

The installed AppleClang Release build completed the standing JC panel
under `profiles-20261215-0239-root15` on Apple M2 Max. The
`benchmarks/generax/fair_compare.py --aioi` run used fresh timings for
all 560 records, December 15, 2026, 02:40:34–02:43:41 JST. The
20 families have equal weight. Each input had one worker and a
60 s ceiling, with 500,000 evaluations allowed for aioi and native
stopping for GeneRax. Work consumed differed. Other workloads overlapped.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1837 | 11.24 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1908 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2629 | 7.20 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2465 | 7.44 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6058 | 9.37 | 0.1716 |

There were no missing, failed, partial or timed-out rows. The audit
verified 560 output inventories and 1,120 RF distances. All 560
scientific rows and 336 fitted aioi diagnostic and ordered trace
pairs matched the earlier `26e6209a` control. This single-worker
check does not exercise parallel roots. The [eight-thread checks](validation/dna-root-20261215.md)
cover the new path.

## December 14 — Work-based DNA SPR below 250 tips

The installed Release binary ran the standing JC suite with
`benchmarks/generax/fair_compare.py --aioi` on Apple M2 Max under
epoch `dna-20261214-2238-workload`. All rows ran from scratch
on December 14, 2026, between 23:02:47 and 23:06:18 JST. Each of
20 families has equal weight in the means. Each input had a 60 s
ceiling and one worker. GeneRax used its native stop and aioi
allowed 500,000 evaluations. Consumed time and work differed.
Concurrent host activity varied.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.2246 | 11.27 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.2278 | 11.32 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2881 | 7.30 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2672 | 7.47 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.6554 | 9.50 | 0.1716 |

No rows were missing, failed, partial or timed out. Independent
verification covered all 560 inventories and 1,120 RF distances.
All 560 scientific results and all 336 aioi fitted states,
diagnostics and ordered traces matched `26e6209a`. The JC check
does not exercise multi-worker GTR+R4. See the separate
[DNA throughput and memory results](validation/dna-search-20261214.md#work-based-dna-spr).

### Supplementary Linux checks on the earlier search variants

Shirokane jobs 135798538 and 135799034 ran on node-2fdb1 on December 14,
2026, with the same single-worker limits. These tests cover the
restart-only prototype and the combined restart and model-fit code
respectively, before the smaller-tree changes. In each job, all 560
reference records were fresh from 22:55:08 to 23:01:19 JST. The
candidate reused the 224 GeneRax records from its own control with
verified execution keys and inventories. All 336 aioi records were
fresh from 23:01:40 to 23:06:49 and 23:06:48 respectively. Each
comparison matched all 560 scientific rows and 336 fitted states,
diagnostics and ordered traces. Both had zero missing, failed,
partial or timed-out records. The timings below are candidate family
means with overlapping work on the same host.

| Method | Version | Completed per job | Normalized RF | Quartet error | Wall s, restart / combined | Peak MiB, restart / combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.4799 / 0.4878 | 13.94 / 13.92 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0939 | 0.0441 | 0.4382 / 0.4308 | 13.98 / 13.95 |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.5000 / 0.4953 | 10.10 / 10.15 |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.4747 / 0.4733 | 10.16 / 10.25 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 1.2825 / 1.2819 | 11.37 / 11.47 |

## December 14 — Positive-η SPR rescoring

The installed Release executable passed the common JC suite on all 112
inputs across 20 families. All five methods ran afresh on the Apple M2
Max from 22:52:35 to 22:55:36 JST on December 14, 2026, under epoch
`dna-20261214-2238-replay`. All 560 scientific records and all 336
aioi fitted states, diagnostics and traces matched the `26e6209a`
control. The audit verified 560 output inventories and 1,120 RF
distances. No rows were missing, failed, partial or timed out. Each
input had a 60 s ceiling and one worker. Aioi allowed 500,000
evaluations and GeneRax used its native stop. The times and work
consumed differed. The table gives equally weighted family means
with concurrent host load. The [empirical replay](validation/dna-search-20261214.md#positive-η-unrestricted-rescoring)
exercises the new code.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1755 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1824 | 11.29 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2577 | 7.21 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2404 | 7.36 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5966 | 9.25 | 0.1716 |

## December 14 — DNA model trials and independent positive-η starts

The installed Release candidate was compared to `26e6209a` with
`benchmarks/generax/fair_compare.py --aioi` on the standing JC panel.
All 560 records matched the reference on scientific fields, including
336 matching aioi fitted states, diagnostics and ordered search traces.
The independent audit checked all output inventories and 1,120 RF
distances. JC does not exercise the GTR+R4 optimizations. See the
[DNA experiments](validation/dna-search-20261214.md) for that comparison.

Each method received the same 112 inputs from 20 families, one worker
and a 60 s wall ceiling per input. GeneRax used its native stopping
rule and aioi allowed up to 500,000 evaluations. Consumed work differed.
All 560 results were fresh, with zero missing, failed, partial or timed
out. The Apple M2 Max allowed concurrent work. Family means below give
each family equal weight. Timings are for regression tracking only.

| Method | Version | Completed | Normalized RF | Quartet error | Wall s | Process peak MiB | η MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.0628 | 0.1816 | 11.25 | — |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.0466 | 0.1887 | 11.30 | — |
| aioi DL | 0.1.57-dev | 112/112 | 0.1336 | 0.0667 | 0.2625 | 7.24 | — |
| aioi DTL | 0.1.57-dev | 112/112 | 0.1046 | 0.0510 | 0.2439 | 7.40 | — |
| aioi DTLX | 0.1.57-dev | 112/112 | 0.0866 | 0.0426 | 0.5996 | 9.34 | 0.1716 |

The run used epoch `dna-20261214-2238-combined` from 22:40:00 to
22:43:05 JST on December 14, 2026.

## December 14 — Initial compact GTR+R4 model fits

Both installed Release builds ran the standing JC suite through
`benchmarks/generax/fair_compare.py --aioi`. On each host, 560/560
scientific results matched the local control at `811b8114`, including
all 336 aioi fitted states, diagnostics and ordered search traces.
The independent audit verified 560 inventories and 1,120 RF distances
on each host. The [R4 study](validation/r4-fit-scaling-20261214.md)
measures the changed code. JC provides a regression check.

Each method had one worker and a 60 s wall limit on each of the 112
inputs across 20 families. Aioi allowed 500,000 evaluations. GeneRax
used its native stop. Consumed time and work differed. There were no
failures, missing results, partial runs or timeouts. Times and process
peak RSS are family means, with equal weight for each family.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.2018 | 12.19 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.2074 | 12.16 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.4261 | 7.80 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.3934 | 9.26 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.0083 | 10.17 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.2093 | 11.26 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.2127 | 11.31 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2789 | 7.24 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2603 | 7.52 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.6249 | 9.48 | 0.1716 |

* On December 14, 2026, Shirokane job 135789980 on node-aaa52 measured
  336 candidate rows at 21:48:32–21:52:15 JST. Its 224 GeneRax
  records came from verified exact execution keys and inventories in
  the same allocation at 21:43:37–21:48:11 JST.
* Apple M2 Max measured all 560 rows afresh at 21:42:11–21:45:24 JST
  under epoch `shiro-20261214-2140-gtr-refinement` on December 14, 2026.
  Both hosts allowed other workloads. Their hardware and GeneRax
  builds differ.

## December 14 — Eight workers for large radius-four SPR scans

Both installed Release builds were passed to
`benchmarks/generax/fair_compare.py --aioi` on the standing
112 JC inputs in 20 equally weighted families. Each host matched
its own previous build on 560 scientific rows and all 336 aioi
fitted states, diagnostics and ordered search traces. The independent
verifier checked 560 inventories and 1,120 RF distances per host.

One worker and a 60 s wall ceiling applied to each method. Aioi
allowed up to 500,000 evaluations. GeneRax used native stopping.
Time consumed and evaluation counts differ. There were zero failures,
missing rows, partial searches or timeouts. Wall time and process peak
RSS are family means. The [eight-core comparisons](validation/large-r4-spr-workers-20261214.md)
exercise the parallel path.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.4417 | 13.93 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.4115 | 13.96 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.4448 | 10.11 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.4254 | 10.14 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.1477 | 11.35 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1714 | 11.24 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1776 | 11.29 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2472 | 7.12 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2267 | 7.36 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5627 | 9.20 | 0.1716 |

* Shirokane job 135780461 on node-2fdb1 measured the Linux candidate
  on December 14, 2026, 20:37:38–20:41:46 JST. All 224 GeneRax
  results came from verified exact execution keys and inventories
  in the same allocation at 20:31:23–20:37:19 JST.
* Apple M2 Max measured all 560 rows afresh on December 14, 2026,
  20:31:37–20:34:30 JST under epoch
  `shiro-20261214-2031-kew11`. Hardware and GeneRax builds
  differ between the two hosts.

## December 14 — Reusing workers for SPR midpoint scoring

Both installed Release builds were passed to
`benchmarks/generax/fair_compare.py --aioi` on the standing
112 JC inputs in 20 equally weighted families. Each host matched
its own previous build on 560 scientific rows and all 336 aioi
fitted states, diagnostics and ordered search traces. The independent
verifier checked 560 inventories and 1,120 RF distances per host.

One worker and a 60 s wall ceiling applied to each method. Aioi
allowed up to 500,000 evaluations. GeneRax used native stopping.
Time consumed and evaluation counts differ. There were zero failures,
missing rows, partial searches or timeouts. Wall time and process peak
RSS are family means. The [eight-core comparisons](validation/medium-spr-workers-20261214.md)
exercise the parallel path.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.2602 | 13.86 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.2532 | 13.90 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.5015 | 10.10 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.4802 | 10.16 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.2976 | 11.36 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1756 | 11.24 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1828 | 11.28 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2571 | 7.14 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2372 | 7.42 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5845 | 9.36 | 0.1716 |

* Shirokane job 135674541 on node-08c0c measured the Linux candidate
  on December 14, 2026, 09:07:28–09:12:05 JST. All 224 GeneRax
  results came from verified exact execution keys and inventories
  in the same allocation at 09:01:25–09:07:07 JST.
* Apple M2 Max measured all 560 rows afresh on December 14, 2026,
  08:35:25–08:38:25 JST under epoch
  `shiro-20261214-0835-midpoint-team`. Hardware and GeneRax builds
  differ between the two hosts.

## December 14 — Rechecking SPR candidates by site

Both installed Release builds were passed to
`benchmarks/generax/fair_compare.py --aioi` on the standing
112 JC inputs in 20 equally weighted families. Each host matched
its own previous build on 560 scientific rows and all 336 aioi
fitted states, diagnostics and ordered search traces. The independent
verifier checked 560 inventories and 1,120 RF distances per host.

One worker and a 60 s wall ceiling applied to each method. Aioi
allowed up to 500,000 evaluations. GeneRax used native stopping.
Time consumed and evaluation counts differ. There were zero failures,
missing rows, partial searches or timeouts. Wall time and process peak
RSS are family means. The [eight-core comparisons](validation/subtree-spr-20261214.md)
exercise the parallel path.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.2053 | 12.06 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.2195 | 12.08 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.4278 | 7.80 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.3944 | 9.26 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.0113 | 10.13 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1742 | 11.24 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1816 | 11.28 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2593 | 7.17 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2391 | 7.44 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5919 | 9.30 | 0.1716 |

* Shirokane job 135623178 on node-aaa52 measured the Linux candidate
  on December 14, 2026, 02:47:31–02:51:14 JST. All 224 GeneRax
  results came from verified exact execution keys and inventories
  in the same allocation at 02:42:34–02:47:10 JST.
* Apple M2 Max measured all 560 rows afresh on December 14, 2026,
  02:36:06–02:39:05 JST under epoch
  `shiro-20261214-0236-subtree-spr`. Hardware and GeneRax builds
  differ between the two hosts.

## December 13 — Cached protein branch verification

Both installed Release candidates ran through
`benchmarks/generax/fair_compare.py --aioi` with the actual candidate
path. The independent verifier checked all inventories and 1,120 RF
distances per host. Both comparisons matched all 560 scientific
records and all 336 aioi fitted states, diagnostics and ordered
traces against the respective previous implementation.

The common suite has 112 JC inputs in 20 equally weighted families.
Each method had one worker and a 60 s wall limit. Aioi had a 500,000
evaluation limit and GeneRax used native stopping. Time consumed and
evaluation counts differ. Each host had zero failures, missing rows,
partial searches or timeouts. Wall and peak process RSS are family
means. See the [eight-core protein trials](validation/subtree-protein-20261213.md)
for performance of the new path.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.2219 | 13.92 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.2285 | 13.96 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.4709 | 10.10 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.4491 | 10.17 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.2127 | 11.35 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1730 | 11.23 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1791 | 11.28 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2544 | 7.18 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2330 | 7.37 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5768 | 9.11 | 0.1716 |

* Shirokane job 135579325 on node-e1ac5 measured the candidate on
  December 13, 2026, 20:45:31–20:49:49 JST. The 224 GeneRax
  results were reused from verified exact execution keys and
  inventories in the same allocation at 20:39:54–20:45:11 JST.
* Apple M2 Max measured all 560 rows afresh on December 13, 2026,
  20:33:17–20:36:15 JST with timing epoch
  `shiro-20261213-2032-subtree-protein`. GeneRax builds and CPUs
  differ across hosts. Compare results within each host.

## December 13 — Eight site workers on Linux x86-64

The installed Release candidate with medium model-fit and branch
verification workers ran through `benchmarks/generax/fair_compare.py`
with `--aioi` pointing at each installed binary. The independent verifier
checked every output inventory and 1,120 RF distances per platform.
Both platforms matched all 560 scientific records and all 336 aioi
fitted diagnostics and ordered traces against their respective controls.
The Linux control already had site workers for model fits. The separate
fit-only check in job 135448474 also matched all 560 results and
336 aioi histories against the earlier build.

The standing suite covers 112 JC inputs in 20 equally weighted families,
one worker and a 60 s wall ceiling per method. Aioi allows 500,000
evaluations and GeneRax uses its native stopping rules. Actual time
and evaluation counts differ. All rows succeeded with zero failures,
missing results, partial searches or timeouts. Wall time and peak RSS
are family means. For eight-core results see the
[DTLX trials](validation/x86-medium-site-workers-20261213.md).

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux x86-64 | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.2315 | 13.93 | — |
| Linux x86-64 | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.2320 | 13.96 | — |
| Linux x86-64 | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.4704 | 10.09 | — |
| Linux x86-64 | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.4492 | 10.16 | — |
| Linux x86-64 | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 1.2198 | 11.36 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1713 | 11.23 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1776 | 11.28 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2474 | 7.15 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2280 | 7.38 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5643 | 9.14 | 0.1716 |

* Shirokane job 135530531 on node-2fdb1 ran the integrated candidate
  on December 13, 2026, 14:35:10–14:39:30 JST. The 224
  verified GeneRax execution keys and inventories came from the same
  allocation at 14:29:30–14:34:51 JST.
* The Apple M2 Max run measured all 560 rows afresh on December 13,
  2026, 14:29:55–14:32:48 JST with timing epoch
  `shiro-20261213-1430-x86-site-workers`. The hosts and GeneRax builds
  differ, so use the within-host comparisons.

## December 13 — Installed medium ARM site workers

The installed Release binaries with the site-worker patch over
`1f14109e` ran through `benchmarks/generax/fair_compare.py --aioi`
and the independent verifier. Each platform covered the registered
112 JC inputs from 20 equally weighted families, one worker, 60 s per
method, 500,000 evaluations for aioi and native GeneRax stopping.
Only the wall ceilings match. Time and evaluations consumed differ.
The [eight-core DTLX trials](validation/arm-medium-site-workers-20261213.md)
exercise the new path separately.

| Host | Method | Version | Success / planned | Reused | Normalized RF | Quartet error | Wall s | Peak MiB | η MAE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux ARM | GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.0628 | 0.4800 | 11.92 | — |
| Linux ARM | GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.0441 | 0.4590 | 12.43 | — |
| Linux ARM | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.7691 | 10.22 | — |
| Linux ARM | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.8550 | 10.27 | — |
| Linux ARM | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 2.8801 | 11.43 | 0.1716 |
| Mac | GeneRax DL | 2.1.3 | 112/112 | 0 | 0.1300 | 0.0628 | 0.1735 | 11.24 | — |
| Mac | GeneRax DTL | 2.1.3 | 112/112 | 0 | 0.0981 | 0.0466 | 0.1801 | 11.29 | — |
| Mac | aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.0667 | 0.2576 | 7.18 | — |
| Mac | aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.0510 | 0.2372 | 7.42 | — |
| Mac | aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.0426 | 0.5858 | 9.17 | 0.1716 |

Each platform had 560/560 successes with zero missing, failed, partial
or timed-out rows. All 560 scientific results and 336 aioi fitted
diagnostics and ordered search traces matched the respective reference.
The timings and RSS are family means. Host and GeneRax builds differ.

* Shirokane job 135448585 on pca11 ran the candidate on December 13,
  2026, 05:25:48–05:34:46 JST. The 224 exact GeneRax keys and verified
  inventories came from the same job at 05:14:26–05:25:21 JST with
  the assertions-enabled ARM build 135261118.
* Apple M2 Max ran all 560 measurements afresh at 08:28:49–08:31:47 JST
  on December 13, 2026, using timing epoch
  `shiro-20261213-0828-arm-integration`. The verifier rejected an earlier
  cache attempt because the recorded executable path differed. That
  attempt contributes no rows here.

## December 13 — Linux medium-tree integration check

The Mac Release build of the AArch64 integration candidate based on
`1f14109e` ran all 336 aioi cases on December 13, 2026,
02:30:11–02:32:29 JST. All 224 GeneRax results reused verified
execution keys and inventories from October 13, 2026, 17:18:28–17:19:23
JST. All 560 scientific outcomes and 336 ordered traces and fitted
diagnostics matched the preceding Mac build. The verifier checked
1,120 RF distances. Failed, missing, partial and timed-out counts were
all zero.

The 112 JC inputs represent 20 equally weighted families. Each
process had one worker and a 60 s wall ceiling. Consumed time and
evaluation counts differ. The eight-thread Linux path requires
[separate DTLX tests](validation/linux-medium-freerate-20261213.md).

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2626 | 7.19 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2415 | 7.42 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.5980 | 9.15 |

## December 12 — Medium FreeRate gradient workspaces on Apple silicon

The installed Release binary ran all 336 aioi cases on December 12,
2026, 20:35:44–20:38:00 JST. All 224 GeneRax results reused matching
execution keys and verified inventories from October 13, 2026,
17:18:28–17:19:23 JST. All 560 scientific results matched `7cc994df`,
including the 336 fitted diagnostic records and ordered search traces.
Independent checks verified 1,120 RF distances. There were zero missing,
failed, partial or timed-out cases.

This JC suite uses 112 inputs from 20 equally weighted families. Each
process has one worker and a 60-second wall ceiling. Evaluation counts
and actual wall times differ by method. The separate
[FreeRate comparison](validation/medium-gradient-workspaces-20261212.md)
exercises fitting with eight threads.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2562 | 7.24 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2388 | 7.44 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.5877 | 9.39 |

## December 12 — Site-parallel branch verification on Apple silicon

The installed Release build ran 336 fresh aioi fits on December 12,
2026, 16:31:32–16:33:43 JST. Verified execution keys and complete
inventories allowed reuse of 224 GeneRax results from October 13,
2026, 17:18:28–17:19:23 JST. All 560 scientific results matched
`04d431c6`. All 336 fitted states and ordered traces matched, and
independent checks covered 1,120 RF distances. No results were missing,
failed, partial or timed out.

The comparison uses 112 JC inputs and 20 equally weighted families.
Each method has one worker and a 60-second wall ceiling. Stopping rules
and evaluation counts differ. The [eight-thread FreeRate tests](validation/medium-branch-verification-20261212.md)
exercise the new path directly.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2485 | 7.16 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2283 | 7.35 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.5638 | 9.36 |

### Shirokane follow-up on deferred partials

The preceding change (`04d431c6`) also passed the same JC protocol on
Linux x86_64. Job 135386301 on node-08c0c ran all 560 parent rows on
December 12, 2026, 16:25:38–16:30:55 JST. It reused the 224 GeneRax
rows from that pass and ran all 336 candidate fits at 16:31:15–16:35:35
JST. Both inventories verified. There were no missing, failed, partial
or timed-out rows. All 560 scientific comparisons, 336 fitted states
and 336 ordered traces matched within the Linux pair. The following
values are for that Linux candidate only.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.2256 | 13.92 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.2318 | 13.96 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.4699 | 10.10 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.4496 | 10.15 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 1.2157 | 11.35 |

## December 12 — Deferred branch partials for 250–499 tips

The installed 0.1.57-dev Release build ran 336 fresh fits on December 12,
2026, 16:16:36–16:18:50 JST. The 224 GeneRax rows came from verified
execution keys and complete inventories dated October 13, 2026,
17:18:28–17:19:23 JST. All 560 scientific results matched the previous
build (`830cf5c0`). All 336 aioi fitted diagnostics and ordered traces
matched. The verifier checked 1,120 RF distances. There were no missing,
failed, partial or timed-out results.

The JC comparison covers 112 inputs across 20 equally weighted families.
The methods used one worker and a 60-second wall ceiling each. Their
evaluation counts and actual runtimes can differ. The new FreeRate
branch logic is exercised in the separate
[DTLX comparison](validation/flat-branch-defer-20261212.md).

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2529 | 7.16 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2327 | 7.43 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.5791 | 9.29 |

## December 12 — Single-model FreeRate site parallelism on Apple silicon

The installed Release executable ran all 336 aioi fits on December 12,
2026, 15:47:58–15:50:18 JST. All 224 GeneRax rows reused verified
execution keys and inventories from October 13, 2026, 17:18:28–17:19:23
JST. All 560 rows matched the published 0.1.57-dev comparison on
scientific outputs. The fitted diagnostics and ordered traces matched
for every aioi row. Independent verification checked 1,120 RF distances.
Missing, failed, partial and timed-out counts were all zero.

The 112 JC inputs represent 20 equally weighted families. Each run used
one worker and a 60-second wall ceiling. The two programs use different
stopping rules. These results check for regressions outside the new
eight-worker path. [FreeRate measurements](validation/medium-beagle-site-fits-20261212.md)

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2719 | 7.23 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2483 | 7.47 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.6081 | 9.43 |

## aioi 0.1.57-dev delivery

The installed Mac Release build verified 560 results on 112 JC
inputs from 20 independent families with one worker and a common
60-second wall ceiling. All 336 aioi outcomes were measured anew
and matched the candidate's fitted states, likelihoods, trees and
ordered traces. The 224 GeneRax outcomes used exact execution keys
and verified inventories from October 13 17:18:28–17:19:23 JST. Missing,
failed, partial and timed-out outcomes were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.57-dev | 112/112 | 0 | 0.1336 | 0.2528 | 7.16 |
| aioi DTL | 0.1.57-dev | 112/112 | 0 | 0.1046 | 0.2356 | 7.39 |
| aioi DTLX | 0.1.57-dev | 112/112 | 0 | 0.0866 | 0.5837 | 9.16 |

[Delivery verification](validation/main-delivery-057-20261212.json)

## December 12 — AArch64 recipient sums on 24-species trees

The Mac Release build verified all 560 outcomes and 1,120 independent
RF distances on the 60-second, one-worker JC suite. The 336 fresh aioi
runs at 13:50:58–13:53:13 JST reproduced fitted states and ordered
traces. The 224 GeneRax outcomes reused exact execution keys and
verified inventories from October 13 at 17:18:28–17:19:23 JST.
Missing, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2553 | 7.17 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2384 | 7.38 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5915 | 9.17 |

Shirokane AArch64 job 135370764 also verified 560 outcomes, 1,120
RF distances and 336 paired fitted states and ordered traces. The
fresh aioi timings span 13:48:27–13:57:37 JST on December 12. Its 224
GeneRax rows reused exact keys and verified inventories from the
same-job baseline at 13:36:46–13:48:01 JST. All five methods succeeded
in 112/112 runs. Their family-mean wall times were 0.5540, 0.5173,
0.7798, 0.8782 and 2.9214 seconds in the table order.

[Matched timing and numerical evidence](validation/arm-paired-recipients-20261211.md#single-operand-projection-on-24-species-trees)

## December 12 — Exact SPR rechecks on Linux x86-64

Shirokane job 135370017 verified 560 outcomes and 1,120 independent RF
distances on the standing one-worker JC suite. The 336 fresh aioi
outcomes at 13:40:36–13:44:18 JST matched the fitted states and ordered
search traces. The 224 GeneRax outcomes reused exact keys and verified
inventories from the baseline at 13:35:42–13:40:15 JST on December 12.
The common wall ceiling was 60 seconds. Missing, failed, partial and
timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1970 | 12.36 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.2025 | 12.36 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.4254 | 7.80 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.3927 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 1.0072 | 10.17 |

The Mac build passed 111 reference-enabled tests. Its standing suite
reused all 560 exact execution keys, including the 336 aioi measurements
from 13:39:31–13:41:43 JST on December 12.

[Matched timing and numerical evidence](validation/unrestricted-spr-site-workers-20261211.md#exact-spr-rechecks-on-linux-x86-64)

## December 12 — Reuse immutable subtree scale order during SPR rechecks

The Mac Release build verified 560 results and 1,120 independent RF
distances on the one-worker JC suite. The 336 fresh aioi outcomes at
13:39:31–13:41:43 JST reproduced fitted states and ordered traces.
The 224 GeneRax outcomes reused exact execution keys and verified
inventories from October 13 at 17:18:28–17:19:23 JST. Missing, failed,
partial and timed-out counts were zero at the common 60-second wall
ceiling.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2459 | 7.15 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2305 | 7.40 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5745 | 9.33 |

[Matched timing and numerical evidence](validation/unrestricted-spr-site-workers-20261211.md#reuse-immutable-subtree-scale-order-during-spr-rechecks)

## December 12 — Exact SPR rechecks on Linux AArch64

Shirokane job 135363876 verified all 560 outcomes on 112 JC inputs
from 20 independent families. Each job used one worker and a
60-second wall ceiling. The 336 fresh aioi outcomes from 13:13:57 to
13:23:04 JST matched their trees, fitted states and ordered traces.
The 224 GeneRax outcomes reused exact execution keys with verified
inventories from the same job's baseline at 13:01:19–13:13:30 JST.
The audit passed 1,120 independent RF checks. Missing, failed,
partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.9600 | 11.93 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 1.0643 | 12.43 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.7831 | 10.20 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.8666 | 10.22 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 2.9122 | 11.38 |

The Mac Release/reference executable also verified 560 outcomes.
The 336 fresh aioi runs took place at 13:06:46–13:09:04 JST on
December 12. The 224 GeneRax timings reused exact keys with verified
inventories from October 13 at 17:18:28–17:19:23 JST.
[Eight-core fixed-work measurements](validation/unrestricted-spr-site-workers-20261211.md#exact-spr-rechecks-on-linux-aarch64)

## December 12 — Nominal residual checks for certified AArch64 solves

The Shirokane 60-second, single-worker JC suite verified 560 outcomes
and 1,120 RF distances. The 336 fresh aioi outcomes at 12:30:39–12:47:49
JST on December 12 matched paired fitted states and traces. The 224
GeneRax outcomes reused exact keys and verified inventories from the
same job's baseline at 12:09:37–12:29:49 JST. Each method succeeded in
112/112 outcomes. Missing, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 1.1226 | 11.92 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.9602 | 12.44 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 1.4573 | 10.27 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 1.6055 | 10.28 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 5.2940 | 11.45 |

The Mac Release/reference executable verified another 560 outcomes.
The 336 fresh aioi runs took place at 12:16:31–12:18:47 JST on December
12. The 224 GeneRax timings reused verified inventories from October 13
at 17:18:28–17:19:23 JST.

[Positive DTLX timings and accuracy checks](validation/medium-tree-transfer-residual-20261211.md#nominal-residual-checks-for-certified-aarch64-solves)

## December 12 — Parallel fitted NNI rechecks on Linux AArch64

The Shirokane 60-second, single-worker JC suite verified 560 outcomes
and 1,120 RF distances. All 336 fresh aioi outcomes at 12:25:29–12:34:43
JST on December 12 matched their previous fitted states and traces.
The 224 GeneRax outcomes reused verified exact keys and inventories
from the same job baseline at 12:13:59–12:25:02 JST. Each method
succeeded in 112/112 runs. Missing, failed, partial and timed-out
counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.4304 | 11.93 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.4646 | 12.44 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.7878 | 10.27 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.8878 | 10.27 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 2.9981 | 11.45 |

[Matched fitted NNI measurements](validation/free-rate-core-scaling-20261210.md#parallel-fitted-nni-rechecks-on-linux-aarch64)

## December 12 — Two concurrent GTR trials with four pruning bands

The 60-second, single-worker JC audit of the actual Mac build
verified 560 outputs and 1,120 independent RF distances. The 336
fresh aioi executions at 12:07:02–12:09:26 JST on December 12
matched the preceding fitted states, diagnostics and traces.
The 224 GeneRax outputs reused exact keys with verified inventories
from October 13, 17:18:28–17:19:23 JST. Each method succeeded in
112/112 runs. Missing, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2774 | 7.25 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2577 | 7.48 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.6378 | 9.19 |

Shirokane x86-64 job 135355161 also verified 560 outcomes, 1,120 RF
distances and all 336 exact fitted states and traces. Candidate timings
span 12:08:48–12:13:10 JST. All 224 same-job GeneRax outcomes used
verified baseline inventories from 12:03:08–12:08:28 JST on December 12.

[Matched GTR model-fit checks](validation/free-rate-core-scaling-20261210.md#two-concurrent-gtr-trials-with-four-pruning-bands)

## December 12 — Observed LG tip columns in the x86-64 NNI prefilter

The Shirokane 60-second, one-worker JC comparison verified 560
outcomes and 1,120 RF distances. The 336 fresh aioi runs at
11:52:49–11:56:33 JST on December 12 matched the paired fitted states
and ordered traces. The 224 GeneRax outcomes reused exact keys and
verified inventories from the same job baseline at
11:47:53–11:52:28 JST. All five methods completed 112/112 runs.
Missing, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.2049 | 12.36 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.2108 | 12.36 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.4273 | 7.81 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.3943 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 1.0109 | 10.13 |

[Matched 10,000-tip timings](validation/free-rate-core-scaling-20261210.md#observed-lg-tip-columns-in-the-x86-64-nni-prefilter)

## December 12 — Eight site workers for large NNI scans on Linux

Each Shirokane 60-second, single-worker JC comparison verified 560
outcomes, 1,120 RF distances and 336 exact paired aioi fitted states
and traces. The 336 freshly measured aioi runs on AArch64 span
11:42:54–11:52:50 JST. The 224 GeneRax outcomes reused exact keys
and verified inventories from the same AArch64 baseline at
11:30:20–11:42:21 JST. On x86-64, fresh aioi timings span
11:34:26–11:38:08 JST and the corresponding GeneRax base ran from
11:29:31–11:34:05 JST. Dates are December 12. Each method succeeded
in 112/112 runs on each architecture. Missing, failed, partial and
timed-out counts were zero.

| Method | Version | Success / planned per host | Reused per host | Normalized unrooted RF | AArch64 wall s / peak RSS MiB | x86-64 wall s / peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.5850 / 11.93 | 0.2080 / 11.87 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.5855 / 12.43 | 0.2124 / 11.87 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.8332 / 10.27 | 0.4251 / 7.81 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.9300 / 10.28 | 0.3921 / 9.26 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 3.1665 / 11.45 | 1.0065 / 10.13 |

Wall and peak RSS are family means within each run.
[Matched NNI measurements](validation/free-rate-core-scaling-20261210.md#eight-site-workers-for-large-nni-scans-on-shirokane)

## December 12 — Ordered BEAGLE scale reuse on Linux AArch64

The 60-second, single-worker JC protocol on Shirokane verified 560
executions, including 1,120 independent RF distances. The 336 fresh
aioi runs span 11:36:04–11:45:40 JST on December 12. The 224 GeneRax
results reuse exact keys and verified inventories from the baseline
of the same job at 11:23:31–11:35:32 JST. All 336 aioi fitted states
and traces matched. Each method succeeded in 112/112 runs. Missing,
failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.6473 | 11.92 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.6615 | 12.44 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.7999 | 10.26 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.9000 | 10.28 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 3.0607 | 11.45 |

[Matched FreeRate and Gamma measurements](validation/free-rate-core-scaling-20261210.md#gcc-13-linux-aarch64-replication)

## December 12 — Ordered AVX midpoint scoring for longer LG alignments

The common Shirokane 60-second, single-worker JC protocol verified
560 executions and 1,120 RF distances. The 336 fresh aioi executions
ran from 11:29:36–11:33:19 JST on December 12. The 224 GeneRax results
reused exact execution keys and verified inventories from the same
job's baseline at 11:24:43–11:29:15 JST. All 336 paired aioi fitted
states and ordered traces matched. Every method succeeded in 112/112
runs. Missing, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1993 | 12.34 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.2047 | 12.34 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.4259 | 7.81 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.3931 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 1.0081 | 10.17 |

[Matched LG performance checks](validation/unrestricted-spr-site-workers-20261211.md#ordered-avx-midpoint-scoring-for-longer-lg-alignments)

## December 12 — Ordered Apple LG FreeRate edge derivatives

The common 60-second single-worker JC comparison verified 560
executions and 1,120 RF distances. The 336 fresh aioi runs ran
from 10:13:02–10:15:48 JST on December 12. All 336 fitted states, diagnostics and traces
matched the preceding build. The 224 GeneRax results reused
verified exact inventories from 17:18:28–17:19:23 JST on October 13.
Every method succeeded in 112/112 executions. Missing, failed,
partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.3021 | 7.25 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2854 | 7.39 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.7023 | 9.37 |

[LG branch derivative measurements](validation/free-rate-core-scaling-20261210.md#ordered-apple-lg-freerate-edge-derivatives)

## December 12 — Transition columns for observed LG tips on GCC x86-64

The common 60-second, single-worker JC protocol verified 560
executions and 1,120 independent RF distances. The 336 fresh
aioi executions ran from 09:07:34–09:10:03 JST on December 12. The 224 GeneRax
results used exact verified inventories from 17:18:28–17:19:23 JST on October 13.
All 336 fitted states and search traces matched the previous
build. Each method succeeded in 112/112 runs. Missing, failed,
partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2833 | 7.28 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2719 | 7.52 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.6729 | 9.39 |

[Matched SPR timing evidence](validation/unrestricted-spr-site-workers-20261211.md#transition-columns-for-observed-lg-tips-on-gcc-x86-64)

## December 12 — Parallel native NNI rechecks during fitted FreeRate search

The common 60-second, single-worker JC protocol verified all 560
results and 1,120 independent RF distances. The 336 fresh aioi timings
span 08:46:45–08:48:55 JST on December 12. The 224 GeneRax timings use exact execution keys
and verified output inventories from 17:18:28–17:19:23 JST on October 13. Fitted diagnostics
and ordered traces matched the preceding build. All five methods
completed 112/112 runs, with zero missing, failed, partial or timed-out
results.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2462 | 7.14 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2304 | 7.39 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5744 | 9.33 |

[Matched FreeRate ML measurements](validation/free-rate-core-scaling-20261210.md#parallel-native-nni-rechecks-during-fitted-freerate-search)

## December 12 — Eight workers in one BEAGLE instance on GCC x86-64

The 60-second, one-worker JC protocol verified 560 Shirokane runs,
1,120 independent RF distances and 336 fitted states and ordered traces.
All 336 aioi executions were newly measured from 08:37:29–08:41:13 JST on December 12.
The 224 GeneRax results reuse exact execution keys and verified output
inventories from the baseline of the same job, measured from 08:32:36–08:37:08 JST on December 12.
All methods succeeded in 112 of 112 runs. Missing, failed, time-limited
and partial counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1977 | 12.36 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0939 | 0.2029 | 12.36 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.4278 | 7.80 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.3943 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 1.0102 | 10.13 |

[Matched NNI speed measurements](validation/free-rate-core-scaling-20261210.md#eight-workers-in-one-beagle-instance-on-gcc-x86-64)

## December 12 — Reuse ordered BEAGLE scale ranges across NNI candidates

The standard 60-second wall protocol verified all 560 single-worker
JC runs. The 336 fresh aioi rows ran from 07:53:55–07:56:06 JST on December 12.
The 224 GeneRax rows used exact matching execution keys and
verified output inventories recorded from 17:18:28–17:19:23 JST on October 13.
The audit checked 1,120 RF distances. The 336 aioi fitted states
and ordered traces matched the preceding build. The missing,
failed, timed-out and partial counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2479 | 7.18 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2318 | 7.32 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5761 | 9.32 |

[Matched performance evidence](validation/free-rate-core-scaling-20261210.md#reuse-ordered-beagle-scale-ranges-across-nni-candidates)

## December 12 — Reuse ordered BEAGLE scale groups for four-category Gamma

The standard 60-second wall protocol verified all 560 single-worker
JC runs. The 336 fresh aioi rows ran from 07:40:30–07:42:46 JST on December 12.
The 224 GeneRax rows used exact matching execution keys and
verified output inventories recorded from 17:18:28–17:19:23 JST on October 13.
The audit checked 1,120 RF distances. The 336 aioi fitted states
and ordered traces matched the preceding build. The missing,
failed, timed-out and partial counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2550 | 7.10 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2422 | 7.35 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.6006 | 9.14 |

[Matched performance evidence](validation/free-rate-core-scaling-20261210.md#reuse-ordered-beagle-scale-groups-for-four-category-gamma)

## December 12 — Eight workers in one BEAGLE instance for LG+R4 NNI rechecks

The standard 60-second wall protocol verified all 560 single-worker
JC runs. The 336 fresh aioi rows ran from 07:32:02–07:34:14 JST on December 12.
The 224 GeneRax rows used exact matching execution keys and
verified output inventories recorded from 17:18:28–17:19:23 JST on October 13.
The audit checked 1,120 RF distances. The 336 aioi fitted states
and ordered traces matched the preceding build. The missing,
failed, timed-out and partial counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2445 | 7.08 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2302 | 7.30 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5677 | 9.13 |

[Matched performance evidence](validation/free-rate-core-scaling-20261210.md#eight-workers-in-one-beagle-instance-for-lgr4-nni-rechecks)

## December 12 — Reuse the BEAGLE NNI frontier after skipped candidates

The common 60-second wall protocol verified 560 single-worker JC
runs. The 336 fresh aioi timings span 07:08:06–07:10:20 JST on December 12. The 224
GeneRax timings use exact verified keys and inventories from
17:18:28–17:19:23 JST on October 13. Missing, unavailable, failed, partial and timed-out
counts were zero. The audit checked 1,120 RF values and 336
native schema, budget and trace contracts. Fitted states and
ordered traces matched the preceding build.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112/112 | 0 | 0.1336 | 0.2505 | 7.14 |
| aioi DTL | 0.1.56-dev | 112/112 | 0 | 0.1046 | 0.2354 | 7.37 |
| aioi DTLX | 0.1.56-dev | 112/112 | 0 | 0.0866 | 0.5821 | 9.20 |

[Matched large NNI timings](validation/free-rate-core-scaling-20261210.md#reuse-the-beagle-nni-frontier-after-skipped-candidates)

## December 12 — Enable ordered BEAGLE scale reuse on GCC x86-64

Shirokane job 135314009 verified all 560 rows under the common
60-second wall ceiling. It ran 336 fresh aioi fits with
the candidate binary at 06:46:09–06:49:51 (+0900) on December 12. It reused 224 exact
GeneRax timings measured at 06:41:15–06:45:48 (+0900) on December 12 in the baseline arm. All fitted
states and ordered traces reproduced the baseline. The
audit independently checked 1,120 RF values as well as
output inventories, peak RSS and the model, budget and
trace contracts. Missing, unavailable, failed, partial and
timed-out counts were zero. The common wall ceiling allows
different consumed times and counts of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1999 | 12.36 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2051 | 12.36 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4254 | 7.80 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3924 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0053 | 10.13 |

[Matched Linux topology measurements](validation/free-rate-core-scaling-20261210.md#gcc-13-x86-64-replication)

## December 12 — Preserve and reuse BEAGLE scale groups on Apple silicon

All 560 single-worker JC runs succeeded under the common 60-second
wall ceiling. The 336 aioi rows were measured from 06:30:09 to
06:32:23 JST on December 12. The 224 GeneRax rows use exact verified
keys and inventories from October 13 at 17:18:28–17:19:23 JST.
The independent audit verified 560 output inventories and peak RAM
records, 1,120 RF values and 336 native schema, budget and trace
contracts. All 336 fitted states and ordered traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. A common wall ceiling permits different elapsed
times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2522 | 7.12 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2353 | 7.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5847 | 9.24 |

[Matched large topology runs](validation/free-rate-core-scaling-20261210.md#preserve-and-reuse-beagle-scale-groups-on-apple-silicon)

## December 12 — Use eight site workers for large NNI scans on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 05:54:58 to 05:57:06
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2426 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2287 | 7.33 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5642 | 8.93 |

[Large NNI measurements](validation/free-rate-core-scaling-20261210.md#eight-site-workers-for-large-nni-scans-on-apple-silicon)

## December 12 — Cache original GTR+R4 rows across SPR batches

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 05:48:10 to 05:50:21
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2459 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2311 | 7.38 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5718 | 9.27 |

[Large GTR+R4 placement measurements](validation/unrestricted-spr-site-workers-20261211.md#cache-original-gtrr4-rows-across-large-spr-batches)

## December 12 — Share LG+R4 SPR matrix projections on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 05:20:18 to 05:22:30
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2505 | 7.20 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2349 | 7.38 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5835 | 9.34 |

[Large LG+R4 placement measurements](validation/unrestricted-spr-site-workers-20261211.md#share-lg-attachment-projections-on-apple-silicon)

## December 12 — Screen direct SPR placements with zero reconciliation likelihood

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 05:07:52 to 05:10:06
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2510 | 7.24 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2346 | 7.50 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5803 | 9.37 |

[Large finite-radius DTLX measurements](validation/exact-large-spr-20261208.md#finite-radius-spr-with-exact-zero-reconciliation)

## December 12 — Assemble GTR+R4 edge profiles on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 04:51:36 to 04:53:49
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2489 | 7.19 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2339 | 7.45 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5752 | 9.40 |

[Large GTR+R4 edge-profile measurements](validation/apple-branch-site-slices-20261212.md#gtrr4-edge-profile-assembly)

## December 12 — Reuse LG+R4 outside projections on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 04:39:24 to 04:41:34
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2435 | 7.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2268 | 7.45 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5609 | 9.25 |

[Large LG+R4 outside-message measurements](validation/apple-branch-site-slices-20261212.md#lgr4-outside-messages-on-apple-silicon)

## December 12 — Fit two initial LG+R4 trials on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 04:19:42 to 04:21:56
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2532 | 7.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2353 | 7.40 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5842 | 9.22 |

[Large LG+R4 model-fit measurements](validation/large-freerate-trial-pairs-20261211.md#two-initial-lgr4-trials-on-apple-silicon)

## December 12 — Reuse native site-pattern tables on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 03:57:29 to 03:59:42
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2476 | 7.16 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2322 | 7.36 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5760 | 9.35 |

[Native SPR scoring measurements](validation/exact-large-spr-20261208.md#reusing-site-pattern-pairs-on-apple-silicon)

## December 12 — Extend Apple LG+R4 branch workers to deeper paths

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 03:29:06 to 03:31:18
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2492 | 7.20 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2323 | 7.34 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5760 | 9.29 |

[Large LG+R4 deeper-branch measurements](validation/apple-branch-site-slices-20261212.md#deeper-lgr4-branch-frontiers)

## December 12 — Parallelize deep GTR+R4 branch updates on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 03:10:07 to 03:12:16
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2445 | 7.19 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2286 | 7.44 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5723 | 9.26 |

[Large GTR+R4 branch-update measurements](validation/apple-branch-site-slices-20261212.md#gtrr4-branch-updates)

## December 12 — Parallelize large LG+R4 branch updates on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 02:52:14 to 02:54:26
JST on December 12. The 224 GeneRax timings come from October 13 at
17:18:28–17:19:23 JST and use verified exact keys and inventories.
The independent audit verified all 560 inventories and peak RSS
records, 1,120 RF values and 336 schema, budget and search-trace
contracts. Fitted states and ordered search traces matched the
preceding build. Missing, unavailable, failed, partial and timed-out
counts were zero. The ceiling permits different elapsed times and
numbers of evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2479 | 7.12 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2323 | 7.22 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5793 | 9.23 |

[Large LG+R4 branch-update measurements](validation/apple-branch-site-slices-20261212.md)

## December 12 — Fit two initial GTR+R4 trials on Apple silicon

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 aioi timings were measured from 02:20:35 to 02:22:48
JST on December 12. Every fitted model, diagnostic and ordered search
trace matched the preceding build. The 224 GeneRax timings come from
October 13 at 17:18:28–17:19:23 JST. The current collector and independent
audit verified all 560 execution keys and output inventories. Missing,
unavailable, failed, partial and timed-out counts were zero. The common
ceiling permits different elapsed times and evaluation counts.

| Method | Version | Success / planned | Historical timings reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2485 | 7.16 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2323 | 7.39 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5785 | 9.08 |

[Large GTR+R4 model-fit comparisons](validation/large-freerate-trial-pairs-20261211.md#two-initial-gtrr4-trials-on-apple-silicon)

## December 12 — Score possible placements in the no-loss joint SPR pass

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. The 336 fresh aioi runs from 01:24:15 to 01:26:24 JST on
December 12 matched the fitted models, diagnostics and ordered search
traces. The 224 GeneRax timings reuse exact execution keys and
verified output inventories from October 13 at 17:18:28–17:19:23 JST.
Missing, unavailable, failed, partial and timed-out counts were zero.
The ceiling permits different elapsed times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2396 | 7.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2246 | 7.40 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5605 | 9.20 |

[Large-tree fixed-work and clock comparisons](validation/zero-transfer-spr-20261207.md#score-possible-placements-when-the-spr-pass-uses-only-the-joint-objective)

## December 12 — Retain mapped tip states in the no-loss SPR screen

All 560 one-worker JC runs succeeded under the 60-second wall ceiling.
The 336 fresh aioi runs from 01:03:41 to 01:05:51 JST on December 12
matched the preceding fitted models, diagnostics and ordered search
traces. The 224 GeneRax timings reuse exact execution keys and
verified output inventories from October 13 at 17:18:28–17:19:23 JST.
Missing, unavailable, failed, partial and timed-out counts were zero.
The ceiling permits different elapsed times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2420 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2264 | 7.31 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5630 | 9.20 |

[Large-tree audit and timing](validation/zero-transfer-spr-20261207.md#retain-mapped-tip-states-between-placements)

## December 12 — Share AArch64 LG attachment coefficients across two sites

The rebuilt macOS binary was byte-identical because the change is
specific to the GNU AArch64 SPR kernel. The standing suite verified
and reused all 560 exact execution keys and output inventories under
the one-worker JC 60-second wall ceiling. The 336 aioi timings are
from December 12 at 00:07:58–00:10:06 JST. The 224 GeneRax timings are
from October 13 at 17:18:28–17:19:23 JST. All scientific results,
fitted diagnostics and ordered traces matched the preceding readout.
Missing, unavailable, failed, partial and timed-out counts were zero.
The ceiling permits different elapsed times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 112 | 0.1336 | 0.2411 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 112 | 0.1046 | 0.2278 | 7.36 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 112 | 0.0866 | 0.5662 | 9.21 |

[GNU AArch64 LG+R4 measurements](validation/unrestricted-spr-site-workers-20261211.md#share-aarch64-lg-attachment-matrices-across-two-sites)

## December 12 — Screen zero-likelihood SPR placements at zero loss

All 560 one-worker JC fits passed under the common 60-second wall
ceiling. The 336 fresh aioi fits at 00:07:58–00:10:06 JST on December
12 reproduced the fitted results, diagnostic likelihoods and ordered
search traces. The added backend bookkeeping raised the reported peak
DTL rate-cache accounting by 168 bytes in those rows. The 224 GeneRax
timings reuse exact keys and verified inventories from October 13 at
17:18:28–17:19:23 JST. Missing, unavailable, failed, partial and
timed-out counts were zero. The ceiling permits different elapsed
times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2411 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2278 | 7.36 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5662 | 9.21 |

[Large-tree audit and comparisons](validation/zero-transfer-spr-20261207.md#exact-zero-likelihood-spr-placements-with-complete-detection-and-no-loss)

## December 11 — Batch fixed-model unrestricted SPR with either progress setting

The integrated macOS executable verified 560 one-worker JC runs under
the common 60-second wall ceiling. The 336 fresh aioi runs at
23:54:10–23:56:25 JST on December 11 reproduced the fitted models,
diagnostics and search traces. The 224 GeneRax timings reuse exact
keys and verified inventories from October 13 at 17:18:28–17:19:23
JST. Missing, unavailable, failed, partial and timed-out counts were
zero. The common ceiling permits different elapsed times and counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2535 | 7.11 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2364 | 7.21 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5871 | 9.11 |

[Large fixed-model comparisons](validation/unrestricted-spr-site-workers-20261211.md#fixed-model-unrestricted-spr-with-optional-progress-logging)

## December 11 — Share exact branch lengths in private AArch64 LG fits

All 560 one-worker JC fits passed with a common 60-second wall ceiling.
The 336 fresh aioi fits at 23:28:09–23:30:24 JST on December 11 matched
the preceding fitted outputs, diagnostics and ordered search traces.
The 224 GeneRax timings reuse exact keys and verified inventories
from October 13 at 17:18:28–17:19:23 JST. Missing, unavailable, failed,
partial and timed-out counts were zero. The ceiling permits different
consumed wall times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2543 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2363 | 7.34 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5875 | 9.27 |

[Native fixed-tree LG+R4 measurements](validation/arm-protein-model-fit-bands-20261211.md#share-exact-branch-lengths-in-private-aarch64-site-bands)

## December 11 — Two AArch64 workers per nonzero transfer diagnostic

All 560 one-worker JC fits passed with a common 60-second wall ceiling.
The 336 fresh aioi fits at 23:11:59–23:14:13 JST on December 11 matched
the preceding fitted states, diagnostics and search traces. The 224
GeneRax fits reuse exact keys and verified output inventories from
October 13 at 17:18:28–17:19:23 JST. Missing, unavailable, failed,
partial and timed-out counts were zero. The common ceiling permits
different elapsed times and evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2542 | 7.11 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2370 | 7.32 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5885 | 9.23 |

[Native large-tree diagnostic pairs](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#two-workers-for-each-nonzero-transfer-diagnostic)
[Native standing comparison and measurement dates](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#gnu-aarch64-standing-comparison)

## December 11 — Eight AArch64 GTR+R4 fit trials with recycled slots

All 560 one-worker JC runs were verified under the common 60-second
wall ceiling. The 336 fresh Mac aioi fits from December 11 at
22:53:21–22:55:35 JST reproduced the fitted states, diagnostics and
ordered search traces. The 224 GeneRax fits reuse exact keys and
verified inventories from October 13 at 17:18:28–17:19:23 JST.
Missing, unavailable, failed, partial and timed-out counts were zero.
The common ceiling permits different elapsed times and evaluations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2498 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2356 | 7.30 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5816 | 9.10 |

[Installed GTR+R4 fit comparisons](validation/large-freerate-trial-pairs-20261211.md#eight-gtrr4-trials-with-recycled-aarch64-partial-rows)

## December 11 — Reuse fixed-tree joins of identical species observations

The integrated Mac executable verified 560 one-worker JC runs under
the common 60-second wall ceiling. The 336 fresh aioi runs at
22:43:53–22:46:05 JST on December 11 matched their fitted states,
diagnostics and ordered traces. The 224 GeneRax rows reuse exact
keys and verified inventories from October 13 at 17:18:28–17:19:23
JST. Missing, unavailable, failed, partial and timed-out counts
were zero. The common ceiling permits different elapsed times and
evaluation counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2478 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2324 | 7.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5783 | 9.19 |

[Fixed-tree X1 diagnostics](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#reuse-joins-of-two-observations-from-the-same-species)

## December 11 — Sixteen AArch64 GTR+R4 reconciliation workers for NNI

The current integrated macOS executable verified 560 exact execution
keys and output inventories under the common 60-second one-worker JC
protocol. Every method completed 112/112 inputs. Missing, unavailable,
failed, partial and timed-out counts were zero. The timing and RF values
are in the following comparison. All 336 aioi measurements on
December 11 at 22:04:57–22:07:10 JST and 224 GeneRax measurements on
October 13 at 17:18:28–17:19:23 JST were reused. All 336 fitted
diagnostics and ordered trace pairs matched.
[Installed AArch64 NNI measurements](validation/dtlx-cross-parent-means-20261205.md#sixteen-positive-eta-nni-workers-for-large-aarch64-dna-fits)

## December 11 — Eight concurrent LG+R4 fit trials on AArch64

The integrated Mac executable verified all 560 one-worker JC runs
under the common 60-second wall ceiling. The 336 fresh aioi fits at
22:04:57–22:07:10 JST on December 11 matched their previous fitted
states, diagnostics and search traces. The 224 GeneRax measurements
reuse exact keys and inventories from October 13 at 17:18:28–17:19:23
JST. Missing, unavailable, failed, partial and timed-out counts were
zero. The common ceiling allows different elapsed times and counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2531 | 7.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2374 | 7.42 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5918 | 9.19 |

[16-core Shirokane initial-fit comparisons](validation/arm-protein-model-fit-bands-20261211.md#eight-concurrent-trials-on-16-aarch64-cores)

The native Shirokane AArch64 suite in job 135281148 also verified all
560 rows. It used one pinned core on pca12. The 336 fresh candidate
fits ran at 22:50:49–23:26:13 JST on December 11. The 224 GeneRax
rows reuse the verified exact keys from this job's baseline at
22:05:34–22:49:03 JST. All 336 fitted outputs and traces matched
the native baseline. Missing, unavailable, failed, partial and
timed-out counts were zero. Each fit had a 60-second wall ceiling.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 2.1311 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 2.1665 | 12.44 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 3.0505 | 10.21 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 3.3829 | 10.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 11.3247 | 11.44 |

## December 11 — Reduce exact sparse residual products on AArch64

The integrated Mac executable verified all 560 one-worker JC runs
under the common 60-second wall ceiling. The 336 fresh aioi fits at
21:59:11–22:01:23 JST on December 11 matched their preceding fitted
states, diagnostics and search traces. The 224 GeneRax measurements
reuse exact keys and inventories from October 13 at 17:18:28–17:19:23
JST. Missing, unavailable, failed, partial and timed-out counts were
zero. The common ceiling allows different consumed times and counts.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2476 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2311 | 7.33 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5702 | 9.02 |

[Native fixed-work verification comparisons](validation/zero-transfer-dense-verification-20261211.md#exact-sparse-residual-products-on-aarch64)

## December 11 — Reuse AArch64 LG+R4 fit partial buffers

The integrated Mac executable verified 560 one-worker JC runs under
the common 60-second wall ceiling. The 336 fresh aioi runs on December
11 at 21:33:40–21:36:15 JST reproduced the fitted states, diagnostics
and ordered traces. The 224 GeneRax measurements reuse exact keys and
inventories from October 13 at 17:18:28–17:19:23 JST. Missing,
unavailable, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2971 | 7.23 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2760 | 7.35 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.6774 | 9.18 |

Mac timings overlapped a separate conditional eta experiment. The
common wall ceiling permits different elapsed times and evaluation
counts. Shirokane measured the eligible AArch64 work separately.
[LG+R4 memory and performance](validation/arm-protein-model-fit-bands-20261211.md#reuse-retired-partial-slots-in-private-aarch64-site-bands)

Shirokane AArch64 job 135280585 returned 112/112 successes per method
with the same one-worker JC protocol. The 336 fresh aioi fits on
December 11 at 22:07:29–22:24:30 JST matched the baseline objectives,
trees, RF, fitted diagnostics and traces. The 224 reused GeneRax fits
were measured on the same node at 21:46:21–22:06:39 JST. Missing,
unavailable, failed, partial and timed-out counts were zero.

| Method | Version | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: |
| GeneRax DL | 2.1.3 | 1.0861 | 11.92 |
| GeneRax DTL | 2.1.3 | 1.1225 | 12.43 |
| aioi DL | 0.1.56-dev | 1.4553 | 10.22 |
| aioi DTL | 0.1.56-dev | 1.6174 | 10.27 |
| aioi DTLX | 0.1.56-dev | 5.4831 | 11.44 |

## December 11 — Omit zero-transfer work from independent verification

The integrated Mac executable verified all 560 one-worker JC fits on 112
inputs under the common 60-second wall ceiling. Fresh aioi measurements
span December 11 at 21:17:34–21:20:00 JST. The 224 GeneRax fits reuse exact
keys and inventories from October 13 at 17:18:28–17:19:23 JST. All 336
paired fitted states, diagnostics and ordered traces matched. Missing,
unavailable, failed, partial and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2701 | 7.20 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2511 | 7.41 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.6255 | 9.14 |

The Mac measurement window overlapped the separate conditional eta trial.
The common wall ceiling permits different consumed time and evaluation
counts. These standing timings and the matched 10,000-copy X1 verification
tests reflect different workloads.
[Shirokane verification measurements](validation/zero-transfer-dense-verification-20261211.md)

Shirokane AArch64 job 135280249 also returned 112/112 successes per
method with the same one-worker JC protocol. The 336 fresh aioi runs
spanned 21:57:11–22:21:26 JST on December 11. The 224 reused GeneRax
fits were measured on the same node at 21:21:18–21:55:55 JST before
the candidate arm. Objective values, eta, trees and RF matched the
baseline across all 560 rows. All 336 fitted diagnostics and traces
matched. Missing, unavailable, failed, partial and timed-out counts
were zero.

| Method | Version | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: |
| GeneRax DL | 2.1.3 | 1.8704 | 11.92 |
| GeneRax DTL | 2.1.3 | 1.7806 | 12.44 |
| aioi DL | 0.1.56-dev | 2.0536 | 10.21 |
| aioi DTL | 0.1.56-dev | 2.3002 | 10.27 |
| aioi DTLX | 0.1.56-dev | 7.8368 | 11.38 |

## December 11 — Ordered AArch64 branch likelihood and derivative trials

The actual integrated Mac executable verified all 560 successful
one-worker JC fits under the common 60-second wall ceiling.
All results reused exact keys. The 336 aioi measurements come
from December 11 at 20:49:20–20:51:28 JST and the 224 GeneRax
measurements from October 13 at 17:18:28–17:19:23 JST.
Independent checks matched the fitted diagnostics and ordered
traces. Missing, unavailable, failed, partial and timed-out
counts were zero. The five methods each retain 112 successful
measurements with the values in the following comparison.

[AArch64 branch trial measurements](validation/arm-dna-branch-slices-20261211.md#ordered-likelihood-and-derivative-trials-on-aarch64)

Shirokane AArch64 job 135280129 returned 112/112 successes per method
with the same one-worker JC protocol. The 336 fresh aioi runs spanned
21:51:16–22:17:23 JST on December 11. The 224 reused GeneRax fits
were measured on the same node at 21:18:21–21:49:58 JST before the
candidate arm. All 560 scientific records and 336 fitted diagnostics
and traces matched. Missing, unavailable, failed, partial and timed-out
counts were zero.

| Method | Version | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: |
| GeneRax DL | 2.1.3 | 1.6798 | 11.92 |
| GeneRax DTL | 2.1.3 | 1.7502 | 12.44 |
| aioi DL | 0.1.56-dev | 2.2355 | 10.21 |
| aioi DTL | 0.1.56-dev | 2.5299 | 10.28 |
| aioi DTLX | 0.1.56-dev | 8.4356 | 11.38 |

## December 11 — Retain more clades within AArch64 NNI workers

The actual integrated Mac executable verified all 560 one-worker
JC fits under the common 60-second wall ceiling. Missing,
unavailable, failed, partial and timed-out counts were zero.
The 336 fresh aioi fits from December 11 at 20:49:20–20:51:28
JST matched the preceding fitted states, diagnostics and search
traces. The 224 GeneRax measurements reused exact keys from
October 13 at 17:18:28–17:19:23 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2424 | 7.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2271 | 7.41 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5619 | 9.18 |

[Matched 10,000-tip NNI runs](validation/dtlx-cross-parent-means-20261205.md#retaining-more-clades-within-aarch64-nni-workers)

## December 11 — Allow ordered positive DTLX NNI after model fitting

The integrated Mac executable completed all 560 one-worker JC
fits under the common 60-second wall ceiling. The 336 fresh
aioi fits from December 11 at 20:45:46–20:47:54 JST matched
the preceding fitted states, diagnostics and ordered traces.
The 224 GeneRax measurements reused exact keys from October 13
at 17:18:28–17:19:23 JST. Missing, unavailable, failed, partial
and timed-out counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2427 | 7.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2263 | 7.36 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5614 | 9.18 |

[Fitted positive NNI controls](validation/dtlx-cross-parent-means-20261205.md#positive-nni-scoring-with-fitted-branches-and-models)

## December 11 — Certify AArch64 recipient means on smaller species trees

Native job 135278704 verified all 560 registered one-worker JC
fits under the common 60-second wall ceiling. The 336 fresh aioi
fits on pca10 from 20:32:35 to 20:42:02 JST on December 11
matched their preceding fitted states, diagnostics and ordered
traces. The 224 GeneRax records reused exact keys measured on the
same allocation at 20:20:52–20:32:08 JST. Missing, unavailable,
failed, partial and timed-out counts were zero. The shared wall
ceiling allows different consumed CPU and evaluation totals.

The actual integrated Mac executable also verified 560 exact
keys and inventories and 336 paired fitted output and traces.
Its 336 aioi measurements came from December 11 at
19:32:57–19:35:09 JST and its 224 GeneRax measurements from
October 13 at 17:18:28–17:19:23 JST. All 560 were exact-key reuses.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.6611 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.5326 | 12.44 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7667 | 10.28 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.8622 | 10.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 2.9195 | 11.38 |

[Smaller species-tree measurements](validation/arm-paired-recipients-20261211.md#species-trees-with-32-or-more-tips)

## December 11 — Fill eligible eight-core LG model fits

Native job 135277382 verified all 560 registered one-worker JC
runs under the common 60-second wall ceiling. Missing, unavailable,
failed, partial and timed-out counts were zero. On pca10,
the 336 fresh aioi fits from 19:51:57 to 20:01:16 JST on December
11 matched the fitted states, diagnostics and ordered traces.
The 224 GeneRax fits reused exact execution keys measured on the
same allocation at 19:40:12–19:51:31 JST.

The integrated Mac build verified all 560 exact execution keys
and inventories with the same stop ceiling. It reused the 336
aioi fits measured on December 11 at 19:32:57–19:35:09 JST and
the 224 GeneRax runs measured on October 13 at 17:18:28–17:19:23
JST. All 336 fitted states, diagnostics and ordered traces
matched.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.5559 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.6092 | 12.44 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7691 | 10.28 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.8624 | 10.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 2.9226 | 11.38 |

[Eight-core initial-fit controls](validation/arm-protein-model-fit-bands-20261211.md#four-trials-on-eligible-eight-core-fits)

## December 11 — Certify single AArch64 recipient projections

The integrated macOS executable completed all 560 registered
one-worker JC fits under the common 60-second wall ceiling.
Missing, unavailable, failed, partial and timed-out counts
were zero. The 336 fresh aioi fits from 19:32:57 to 19:35:09
JST on December 11 matched the preceding fitted states,
diagnostics and ordered traces. The 224 GeneRax fits reused
exact execution keys from October 13 at 17:18:28–17:19:23 JST.

Native job 135277457 on pca14 also verified all 560 rows and
336 matching fitted diagnostics and search traces. Its fresh
aioi timings span December 11 at 19:57:04–20:06:12 JST, and
its 224 exact GeneRax keys reuse measurements from
19:45:02–19:56:38 JST on the same allocation.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2495 | 7.14 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2339 | 7.43 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5791 | 9.33 |

[Native 10,000-tip validation](validation/dtlx-cross-parent-means-20261205.md#certified-single-operand-recipient-projections)

## December 11 — Ordered positive DTLX NNI scoring

All 560 registered one-worker JC fits succeeded under the common
60-second wall ceiling, with zero missing, unavailable, failed,
partial or timed-out rows. The integrated macOS binary completed
336 fresh aioi fits from 19:13:37 to 19:15:50 JST on December 11.
Their fitted states, diagnostics and ordered traces match the
preceding verified comparison. The 224 GeneRax runs reused exact
execution keys measured October 13 at 17:18:28–17:19:23 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2495 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2331 | 7.28 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5801 | 9.21 |

Native job 135277063 also verified all 560 results, with 336
matched fitted diagnostics and ordered traces. The new aioi fits
were measured on pca14 from 19:41:10 to 19:50:26 JST on December 11.
The 224 GeneRax rows reuse verified exact keys from 19:28:47
to 19:40:44 JST on the same allocation.

[Eight-core fixed-work and wall-limit runs](validation/dtlx-cross-parent-means-20261205.md#ordered-cli-replays-and-wall-limits)

## December 11 — Share LG transition construction across site bands

The integrated macOS executable completed all 560 registered
one-worker JC runs under the common 60-second wall ceiling.
Missing, unavailable, failed, partial and timed-out counts were
zero. The 336 fresh aioi runs from 18:06:48 to 18:09:05 JST on
December 11 matched the preceding fitted states, diagnostics
and search traces. The 224 GeneRax runs reused verified exact
keys from October 13 at 17:18:28–17:19:23 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2573 | 7.16 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2416 | 7.38 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5996 | 9.28 |

Native job 135275407 also verified all 560 rows and 336
matched fitted states, diagnostics and ordered traces. The fresh
aioi runs were measured on pca21 on December 11 at 18:12:24–18:21:27
JST. The 224 GeneRax runs reused verified exact keys from
18:00:56–18:11:57 JST on the same allocation.

[AArch64 LG+R4 fit controls](validation/arm-protein-model-fit-bands-20261211.md#shared-transition-construction-in-aarch64-lg-bands)

## December 11 — Reuse mapped-leaf rows in large positive DTLX

All 560 one-worker JC runs succeeded under the common 60-second wall
ceiling. Missing, unavailable, failed, partial and timed-out counts
were zero. The 336 fresh aioi fits on macOS at 17:50:14–17:52:28 JST
on December 11 preserved all likelihoods, fitted parameters, trees
and ordered traces. Their cache-accounting records increased by
72 bytes per fit. The 224 GeneRax fits reused verified exact keys
from October 13 at 17:18:28–17:19:23 JST.
Native job 135271442 reproduced the 560 scientific records and
336 fitted states and traces on pca17. Its fresh aioi fits were
measured at 17:56:18–18:09:01 JST on December 11. The 224 GeneRax
fits reused exact keys from 17:41:02–17:55:51 JST. Native cache
accounting also increased by 72 bytes per fitted record.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2519 | 7.16 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2340 | 7.39 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5842 | 9.37 |

[Fixed-work Shirokane comparisons](validation/dtlx-leaf-observations-20261211.md)

## December 11 — Certified AArch64 solves on smaller species trees

The integrated macOS binary verified all 560 exact execution keys
and inventories under the registered one-worker JC protocol and
common 60-second wall ceiling. Each of GeneRax DL, GeneRax DTL,
aioi DL, aioi DTL and aioi DTLX reused 112 successful measurements,
with zero missing, unavailable, failed, partial or timed-out rows.
The matched aioi states, diagnostics and ordered traces were measured
on December 11 at 17:42:50–17:44:58 JST. GeneRax measurements were
from October 13 at 17:18:28–17:19:23 JST. The exact-key method
measurements appear in the following table. The separate Shirokane
tests exercised the newly admitted AArch64 solves.

Native job 135271346 verified all 560 scientific records on one
pinned physical core on pca17. The 336 fresh aioi runs from 17:47:32
to 17:56:50 JST on December 11 preserved their fitted states and
ordered traces. Cache accounting increased in 91 fits as the
additional certified solver scratch entered use. The 224 GeneRax
results reused exact keys from 17:32:26–17:47:05 JST. All five
methods completed 112/112 inputs. Family-mean aioi DTL wall fell
from 1.0810 to 0.8649 seconds and aioi DTLX from 4.5318 to 2.9450.

[AArch64 empirical and simulation controls](validation/arm-certified-transfer-replay-20261211.md#certified-replay-on-smaller-species-trees)

## December 11 — Ordered root profiles on smaller species trees

The integrated macOS build completed all 560 registered one-worker
JC runs under the common 60-second wall ceiling. Missing,
unavailable, failed, partial and timed-out counts were zero.
All 336 fresh aioi fits from 17:42:50 to 17:44:58 JST on December 11
reproduced the preceding fitted states, diagnostics and ordered
traces. The 224 GeneRax fits reused verified exact keys measured on
October 13 at 17:18:28–17:19:23 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2423 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2267 | 7.24 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5618 | 9.14 |

Native job 135271124 also verified all 560 rows and 336 matched
fitted states, diagnostics and ordered traces. The new aioi jobs
ran on pca21 on December 11 at 17:52:57–18:05:19 JST and the 224
GeneRax timings reused exact keys from 17:37:50–17:52:31 JST.

[Empirical LG+R4 ordinary stop](validation/auto-eta-root-envelope-20261211.md#ordered-root-profile-workers-for-smaller-species-trees)

## December 11 — Overlap the positive DTLX eta slice

Native Shirokane job 135268729 completed all 560 registered one-worker
JC runs with a 60-second common wall ceiling. Missing, unavailable,
failed, partial and timed-out counts were zero. On pca18, all 336
fresh aioi fits from 16:27:27 to 16:39:47 JST on December 11 reproduced
the reference fitted states, diagnostics and traces. The 224 reused
GeneRax results were measured under the verified exact keys in the
preceding arm at 16:12:55–16:27:00 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4302 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4474 | 12.43 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7686 | 10.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0804 | 10.08 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5266 | 11.25 |

[Matched positive-eta diagnostics](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#overlap-the-positive-fitted-eta-slice)

## December 11 — Concurrent AArch64 LG+R4 fit trials on eight cores

The integrated macOS executable completed all 560 registered one-worker
JC runs under the 60-second wall ceiling. Missing, unavailable, failed,
partial and timed-out counts were zero. All 336 fresh aioi runs from
16:43:04 to 16:45:14 JST on December 11 reproduced the preceding fitted
states, diagnostics and traces. The 224 GeneRax measurements reused
verified exact keys from October 13 at 17:18:28–17:19:23 JST.
Native job 135269921 also verified all 560 rows on pca06. The 336
fresh aioi fits on December 11 at 17:09:42–17:21:57 JST matched the
preceding fitted states, diagnostics and ordered traces. The 224
GeneRax fits reused exact keys measured at 16:55:12–17:09:15 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2438 | 7.14 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2279 | 7.34 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5621 | 9.29 |

[Eight-core Shirokane fit benchmarks](validation/arm-protein-model-fit-bands-20261211.md#concurrent-initial-fit-trials-on-eight-cores)

## December 11 — Reuse recipient means in independent root joins

All 560 registered one-worker JC runs succeeded at the common 60-second
wall ceiling. There were zero missing, unavailable, failed, partial or
timed-out rows. The integrated macOS executable measured all 336 aioi
rows afresh on December 11 at 16:37:48–16:40:03 JST. The 224 GeneRax
runs reused verified exact keys from October 13 at 17:18:28–17:19:23 JST.
The compared fitted states, diagnostic records and search traces matched.
Native job 135269580 also verified all 560 rows and 336 matched scientific
records on pca17. The 336 new aioi runs were measured on December 11 at
17:02:47–17:15:08 JST and the 224 GeneRax runs reused the exact keys from
the preceding arm at 16:48:08–17:02:19 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2527 | 7.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2380 | 7.43 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5911 | 9.27 |

[Matched large root diagnostics](validation/parallel-root-diagnostics-20261211.md#reuse-recipient-means-inside-the-independent-join-batch)

## December 11 — Parallel independent root diagnostics

The integrated macOS executable completed all 560 one-worker JC runs
under the common 60-second wall ceiling. Missing, unavailable, failed,
partial and timed-out counts were zero. All 336 fresh aioi runs on
December 11, 16:31:47–16:34:00 JST, matched the preceding fitted states,
diagnostics and traces. The 224 GeneRax runs reused exact verified
measurements from October 13 at 17:18:28–17:19:23 JST. The separate
Shirokane checks exercised conditional root support on large trees.
Native job 135269500 verified all 560 rows and 336 matched scientific
records on pca06. The new aioi timings were measured on December 11 at
17:02:53–17:15:09 JST and the 224 GeneRax measurements reused exact keys
from the preceding arm at 16:48:20–17:02:26 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2490 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2331 | 7.32 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5797 | 9.23 |

[Shirokane root reports](validation/parallel-root-diagnostics-20261211.md)

## December 11 — Direct observed-tip projections in AArch64 LG SPR

The actual macOS Release executable submitted all 560 standing jobs with
one worker and a common 60-second wall ceiling. All were successful with
zero missing, unavailable, partial, failed or timed-out results. Exact
execution keys and full inventories matched for all rows. aioi timings
were measured on December 11 at 16:10:03–16:12:15 JST. The GeneRax timings
were measured on October 13 at 17:18:28–17:19:23 JST. GeneRax DL and DTL
and aioi DL, DTL and DTLX each reused their full 112 inputs. The
fixed-branch comparison below gives their method-level measurements.
The AArch64 path was exercised in separate matched LG+R4 scoring checks.

Native job 135269059 also completed all 560 runs, with zero missing,
unavailable, partial, failed or timed-out rows. On pca17, the 336 fresh
aioi fits from December 11 at 16:46:58–16:59:19 JST preserved the fitted
states, diagnostics and ordered traces. The 224 GeneRax runs reused exact
keys from the preceding arm at 16:31:59–16:46:31 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4952 | 11.93 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.5121 | 12.44 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7687 | 10.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0812 | 10.10 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5345 | 11.26 |

[AArch64 ordered score checks](validation/arm-protein-spr-projection-20261211.md#direct-projections-of-observed-tips)

## December 11 — Batched FreeRate topology scoring with fixed branches

The integrated macOS build completed all 560 registered one-worker JC jobs
at a common 60-second wall ceiling. Missing, unavailable, failed, partial
and timed-out counts were zero. The 336 fresh aioi runs from December 11
at 16:10:03–16:12:15 JST reproduced the preceding fitted states, diagnostics
and ordered search traces. The 224 exact-key GeneRax measurements were made
on October 13 at 17:18:28–17:19:23 JST. The installed AArch64 build also
completed all 560 jobs on pca17 in 135267732, with 336 fresh aioi runs
from 15:50:17 to 16:02:33 JST on December 11 and verified GeneRax reuse
from the preceding arm at 15:35:48–15:49:50 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2492 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2329 | 7.34 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5805 | 9.29 |

[Large fixed-parameter FreeRate runs](validation/fixed-freerate-topology-batches-20261211.md)

## December 11 — Concurrent AArch64 LG+R4 fit trials on 16 cores

The integrated macOS executable completed the registered one-worker JC
suite with the common 60-second wall ceiling. All 560 jobs succeeded,
with zero missing, unavailable, failed, partial or timed-out results.
All 336 fresh aioi runs at 16:06:00–16:08:10 JST on December 11 matched
the preceding fitted states, diagnostic records and search traces. The
224 GeneRax runs reused verified exact keys from October 13 at
17:18:28–17:19:23 JST. The new parallel path was exercised separately
on 16 pinned Shirokane cores with LG+R4.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2423 | 7.11 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2263 | 7.35 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5655 | 9.19 |

[Large LG+R4 model fits](validation/arm-protein-model-fit-bands-20261211.md#concurrent-initial-fit-trials-on-16-cores)

## December 11 — Parallel positive-eta DTLX rate diagnostics

The integrated macOS Release executable submitted the registered 112 inputs
with a single worker and a 60-second wall ceiling. All 560 jobs succeeded,
with zero missing, partial, unavailable, failed or timed-out rows. All 336
fresh aioi fits ran on December 11 at 15:49:52–15:52:03 JST and matched
the preceding fitted results and ordered traces. The 224 GeneRax results
used verified exact keys from October 13 at 17:18:28–17:19:23 JST.
Measured times reflect those execution windows. The separate Shirokane
benchmarks exercised the new large multiworker path.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2423 | 7.11 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2262 | 7.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5616 | 9.20 |

[Large Shirokane X1 runs](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md)

## December 11 — Two BEAGLE site bands for AArch64 LG+R4 fits

Shirokane job 135267055 reproduced all 560 scientific rows and
336 paired fitted aioi results and ordered traces in the registered
one-worker JC suite. All five methods completed 112 inputs, with
zero failed, partial, timed-out or missing results. The candidate
aioi executions ran on pca17 from 15:26:17 to 15:38:33 JST. The
224 GeneRax executions reused verified exact keys measured in the
base arm from 15:11:48 to 15:25:51 JST. The suite used a 60-second
wall ceiling and a 500,000-evaluation aioi ceiling.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4229 | 11.93 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4280 | 12.43 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7639 | 10.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0764 | 10.09 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5078 | 11.26 |

Job 135267990 verified all 560 rows and all 336 matched fitted
diagnostics and search traces for the latest installed fit variant.
The 336 fresh aioi runs on pca30 were measured on December 11 from
16:17:31 to 16:40:32 JST. The 224 exact-key GeneRax measurements
came from the preceding arm from 15:49:37 to 16:16:43 JST.
[Large LG+R4 fits](validation/arm-protein-model-fit-bands-20261211.md)

## December 11 — AArch64 protein SPR projections

Shirokane job 135267807 verified all 560 rows, with 112 inputs per
method, a single worker and a common 60-second wall ceiling. Missing,
failed, partial, unavailable and timed-out counts were zero. The 336
fresh aioi fits ran on pca17 at 15:53:42–16:05:58 JST on December 11
and matched the baseline fitted states, diagnostics and traces. The
224 GeneRax measurements reused verified exact keys from the preceding
arm at 15:39:12–15:53:15 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4199 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4365 | 12.43 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7651 | 10.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0772 | 10.10 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5058 | 11.26 |

[Fixed-work sequence scoring](validation/arm-protein-spr-projection-20261211.md)

## December 11 — Preparation workers for short SPR site blocks

Shirokane job 135267498 completed all 560 one-worker JC runs at the
common 60-second wall ceiling, with no missing, unavailable, failed,
partial or timed-out rows. The 336 fresh aioi fits on pca06 from
15:53:06 to 16:16:10 JST on December 11 matched the preceding fitted
states, diagnostics and search traces. GeneRax DL and DTL each reused
112 exact-key measurements from 15:26:50–15:52:21 JST on the same host.

| Method | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.7307 | 11.92 |
| GeneRax DTL 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.7572 | 12.43 |
| aioi DL 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 1.4464 | 10.10 |
| aioi DTL 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 2.0005 | 10.09 |
| aioi DTLX 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 8.5263 | 11.26 |

[Fixed-work sequence scoring](validation/unrestricted-spr-site-workers-20261211.md#site-preparation-for-short-blocks)

## December 11 — Sixteen workers for AArch64 protein branch updates

Shirokane job 135267408 completed all 560 one-worker JC runs at the
common 60-second wall ceiling. Every fitted state, diagnostic and
search trace matched its corresponding base run. The 336 fresh aioi
fits ran on pca06 from 15:51:02 to 16:13:57 JST on December 11. The
224 exact-key GeneRax runs were timed at 15:24:51–15:50:13 JST. Missing,
unavailable, failed, partial and timed-out rows were zero.

| Method | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.7267 | 11.91 |
| GeneRax DTL 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.7517 | 12.43 |
| aioi DL 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 1.4272 | 10.10 |
| aioi DTL 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.9849 | 10.09 |
| aioi DTLX 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 8.4902 | 11.25 |

[Large protein measurements](validation/arm-protein-branch-slices-20261211.md#sixteen-worker-branch-updates)

## December 11 — Site preparation and cut scoring in unrestricted SPR

Mac measured all 336 aioi fits from 15:00:30 to 15:02:41 JST and
reused 224 verified exact GeneRax keys measured October 13,
17:18:28–17:19:23 JST. All 560 rows matched and all 336 paired aioi
fits and ordered traces reproduced the preceding results. The
registered one-worker JC suite used a 60-second wall ceiling and
500,000 aioi evaluations. Failed, partial, timed-out and missing
counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2436 | 7.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2284 | 7.32 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5666 | 9.08 |

The installed AArch64 binary also matched all 560 rows and 336 paired
fitted results and traces in Shirokane job 135266962. All five methods
completed 112 of 112 inputs, with zero failures, partial results,
timeouts or missing rows. The candidate aioi executions ran on pca17
from 15:17:38 to 15:29:53 JST. The 224 GeneRax results reused exact
keys measured in the base arm from 15:03:11 to 15:17:11 JST.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4145 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4285 | 12.43 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7636 | 10.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0762 | 10.09 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5045 | 11.26 |

[Fixed-work sequence scoring](validation/unrestricted-spr-site-workers-20261211.md)

## December 11 — AArch64 standing reruns

The installed GCC 13 Release builds for protein branch updates
(135266067), dense verification (135266076), outside recipient
sums (135266300) and DNA branch updates (135266792) each reproduced
all 560 scientific rows and all 336 paired fitted aioi results and
ordered traces. All four builds
ran the registered one-worker JC suite with a 60-second wall
ceiling and a 500,000-evaluation aioi ceiling. Each method completed
112 of 112 inputs in each run. Failed, partial, timed-out and missing
counts were zero.

Protein and dense candidate aioi timing windows were 14:39:05–14:51:21
and 14:39:04–14:51:21 JST on separate cores of pca20. The outside
candidate was measured on pca17 from 14:42:24 to 14:54:38 JST.
The DNA candidate was measured on pca17 from 15:03:12 to 15:15:27 JST.
Each run reused 224 exact GeneRax keys measured in its base arm.
Those base-arm windows were 14:24:33–14:38:38 JST for the pca20
runs, 14:27:57–14:41:57 JST for outside recipients and
14:48:44–15:02:45 JST for the DNA branch updates. Table cells
show family-mean wall seconds and peak RSS in MiB.

| Method | Version | Normalized unrooted RF | Protein update wall s / RSS MiB | Dense verification wall s / RSS MiB | Outside recipients wall s / RSS MiB | DNA update wall s / RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 0.1300 | 0.4274 / 11.92 | 0.4278 / 11.93 | 0.4180 / 11.92 | 0.4168 / 11.93 |
| GeneRax DTL | 2.1.3 | 0.0939 | 0.4406 / 12.43 | 0.4388 / 12.43 | 0.4279 / 12.43 | 0.4296 / 12.44 |
| aioi DL | 0.1.56-dev | 0.1336 | 0.7662 / 10.10 | 0.7654 / 10.10 | 0.7626 / 10.10 | 0.7648 / 10.09 |
| aioi DTL | 0.1.56-dev | 0.1046 | 1.0778 / 10.15 | 1.0781 / 10.15 | 1.0756 / 10.15 | 1.0759 / 10.09 |
| aioi DTLX | 0.1.56-dev | 0.0866 | 4.5039 / 11.32 | 4.5098 / 11.32 | 4.4996 / 11.31 | 4.4981 / 11.26 |

## December 11 — Parallel GTR+R4 branch updates on AArch64

The Mac Release executable was byte-identical to the preceding
build. It reused all 560 verified exact keys, including 336 aioi
fits originally measured December 11, 14:27:54–14:30:06 JST and
224 GeneRax fits measured October 13, 17:18:28–17:19:23 JST.
The one-worker JC suite used a common 60-second wall ceiling and
a 500,000-evaluation aioi ceiling. Failed, partial, timed-out and
missing counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 112 | 0.1336 | 0.2489 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 112 | 0.1046 | 0.2335 | 7.33 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 112 | 0.0866 | 0.5793 | 9.08 |

The installed AArch64 executable reproduced all 560 scientific rows
in Shirokane job 135266792.
[Large DNA measurements](validation/arm-dna-branch-slices-20261211.md)

## December 11 — Ordered dense verification on AArch64

The Mac Release executable was byte-identical to the outside
recipient build. Its exact keys reused all 560 verified results,
including 336 aioi fits measured December 11, 14:27:54–14:30:06
JST and 224 GeneRax fits measured October 13, 17:18:28–17:19:23
JST. The one-worker JC suite used a common 60-second wall ceiling
and a 500,000-evaluation aioi ceiling. Each method completed all
112 inputs. Failed, partial, timed-out and missing counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 112 | 0.1336 | 0.2489 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 112 | 0.1046 | 0.2335 | 7.33 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 112 | 0.0866 | 0.5793 | 9.08 |

Shirokane job 135266076 reproduced all 560 scientific rows on
the accelerated AArch64 executable.
[Fixed-work reconciliation tests](validation/arm-dense-reference-lu-20261211.md)

## December 11 — Certified outside recipient sums on AArch64

Mac ran 336 fresh candidate aioi fits from 14:27:54 to 14:30:06 JST.
The 224 GeneRax fits reused verified exact October 13 execution
keys measured from 17:18:28 to 17:19:23 JST. The one-worker JC
suite used a common 60-second wall ceiling and a 500,000-evaluation
aioi ceiling. All 560 scientific rows and 336 paired fitted aioi
states and ordered traces matched. Failed, partial, timed-out and
missing counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2489 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2335 | 7.33 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5793 | 9.08 |

Shirokane job 135266300 reproduced all 560 scientific rows in the
registered AArch64 suite.
The 10,000-copy tests compare isolated DTL placement scoring at
the same work and output.
[Reconciliation measurements](validation/arm-outside-recipient-sums-20261211.md)

## December 11 — Parallel protein branch updates on AArch64

Mac measured 336 fresh candidate aioi fits from 14:12:41 to
14:14:54 JST. The 224 GeneRax fits reused verified exact keys
measured October 13, 17:18:28–17:19:23 JST. The registered suite
used one worker, JC, a 60-second wall ceiling and a 500,000-evaluation
aioi ceiling. All 560 scientific rows and 336 fitted aioi states
and ordered traces matched. Failed, partial, timed-out and missing
counts were zero. The later correction for Shirokane include
flags produced a byte-identical Mac executable.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2491 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2332 | 7.30 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5779 | 9.10 |

Shirokane job 135266067 reproduced all 560 scientific rows on the
installed AArch64 Release build. Separate fixed-work measurements exercised
the new LG+R4 path on the empirical Kew and simulated alignments.
[Large protein measurements](validation/arm-protein-branch-slices-20261211.md)

## December 11 — Batched unrestricted SPR progress estimates

Mac ran 336 fresh candidate aioi fits from 14:03:55 to 14:06:12 JST.
The 224 GeneRax fits reused verified exact execution keys from
October 13, 17:18:28–17:19:23 JST. The registered one-worker JC
suite used a common 60-second wall ceiling and a 500,000-evaluation
aioi ceiling. All 560 scientific rows and 336 paired aioi fitted
states and ordered traces matched the preceding build. Failed,
partial, timed-out and missing counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2569 | 7.16 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2402 | 7.43 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5944 | 9.19 |

[Progress estimate and wall-budget definitions](inference_progress.md)

## December 11 — Certified paired recipient means on AArch64

Mac ran 336 fresh candidate aioi fits from 13:32:11 to 13:34:21 JST.
The 224 GeneRax fits reused verified exact execution keys from
October 13, 17:18:28–17:19:23 JST. The registered one-worker JC
suite used a common 60-second wall ceiling and a 500,000-evaluation
aioi ceiling. All 560 scientific rows and 336 paired aioi fitted
states and ordered traces matched the preceding build. The counts
of failed, partial, missing and timed-out rows were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2450 | 7.04 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2263 | 7.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5583 | 9.14 |

Shirokane AArch64 job 135264553 matched all 558 completed scientific
rows and 334 paired aioi fits and ordered traces. The same two aioi
DTLX inputs exceeded 60 seconds in both arms, `dtlx-07-eta0.3-n100`
and `msc-03-etaNone-n500`. The candidate was measured from 14:02:02
to 14:35:43 JST and reused the 224 GeneRax fits measured in the base
arm from 13:25:29 to 14:00:45 JST. The table uses the 110 inputs with
verified outputs for all methods. Failed, partial and missing counts
were zero.

| Method | Version | Success / planned | Timeouts | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 0 | 112 | 0.1362 | 1.1162 | 11.85 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 0 | 112 | 0.1019 | 1.1309 | 12.36 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0 | 0.1402 | 2.0020 | 10.07 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0 | 0.1098 | 2.8212 | 10.14 |
| aioi DTLX | 0.1.56-dev | 110 / 112 | 2 | 0 | 0.0922 | 11.6300 | 11.30 |

The separate 10,000-copy DTLX benchmarks compare the paired
recipient calculation at matched evaluation counts.
[Shirokane 10,000-copy results](validation/arm-paired-recipients-20261211.md)

## December 11 — Certified transposed residuals on AArch64

Mac ran 336 fresh candidate aioi fits from 13:16:36 to 13:18:51 JST.
The 224 GeneRax fits used verified exact execution keys from October 13,
17:18:28–17:19:23 JST. This was the registered one-worker JC suite
with a 60-second wall ceiling and a 500,000-evaluation aioi ceiling.
All 560 scientific rows and 336 paired aioi fitted states matched
the preceding build. Failed, partial, timeout and missing counts were zero.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2540 | 7.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2392 | 7.23 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5890 | 9.17 |

Shirokane job 135263986 is refreshing the same five methods on
AArch64 using the verified GeneRax 2.1.3 build with assertions.
The separate regression used fixed search work on the 10,000-copy
GTR+R4 alignment and two 10,000-copy isolated DTL placement inputs.
[SPR scoring and full inference measurements](validation/arm-transpose-residual-20261211.md)

## December 11 — DTLX root sampling at the wall ceiling

Mac ran all 336 fresh candidate aioi fits from 13:01:31 to
13:03:44 JST. The 224 GeneRax fits reused verified exact keys from
October 13, 17:18:28–17:19:23 JST. The JC suite used one worker,
a 60-second wall ceiling and a 500,000-evaluation aioi cap. All
560 scientific rows and 336 paired aioi fitted states matched the
preceding Mac build. No rows failed, timed out or were missing or partial.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2479 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2325 | 7.22 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5817 | 9.16 |

The separate 253-copy GTR+R4 DTLX diagnostic forced the η work
deadline to expire immediately before dispatch. The candidate
returned a verified partial fit at the normal 180-second wall ceiling.

The installed Linux AArch64 pair ran on one pinned core on pca14
(Shirokane 135263461). The baseline ran 560 fresh fits from
13:14:56 to 13:29:03 JST. The candidate ran 336 fresh aioi fits
from 13:29:29 to 13:41:45 JST and reused the 224 verified same-job
GeneRax measurements. All 560 scientific rows and 336 fitted states
matched. No rows failed, were partial, timed out or went missing.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4347 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4454 | 12.44 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7640 | 10.10 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0764 | 10.15 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.4927 | 11.32 |

[Implementation and wall-limit behavior](implementation_status.md)

## December 11 — Certified positive tree-transfer replay on AArch64

The registered one-worker JC suite kept its 60-second wall ceiling
and 500,000-evaluation aioi ceiling. Mac measured 336 candidate fits
from 12:23:26 to 12:25:40 JST and reused verified exact GeneRax keys
from October 13, 17:18:28–17:19:23 JST. Shirokane job 135261200
used one pinned core on pca17. Its baseline ran 560 fits from
12:14:23 to 12:28:26 JST. The candidate ran 336 fresh aioi fits from
12:28:54 to 12:41:11 JST and reused 224 verified same-job GeneRax fits.

| Platform | Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mac | GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| Mac | GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| Mac | aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2495 | 7.10 |
| Mac | aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2312 | 7.36 |
| Mac | aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5804 | 9.34 |
| Shirokane AArch64 | GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.4159 | 11.92 |
| Shirokane AArch64 | GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.4264 | 12.43 |
| Shirokane AArch64 | aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.7666 | 10.09 |
| Shirokane AArch64 | aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 1.0781 | 10.15 |
| Shirokane AArch64 | aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 4.5099 | 11.32 |

On each platform all 560 scientific rows and 336 paired aioi fitted
states matched. Failed, partial, missing and timeout counts were zero.
The ARM GeneRax binary used unmodified 2.1.3 source, with assertions
enabled and `-O3 -g` (build 135261118). That build restored the calls to
apply and roll back SPRs that are inside `assert` expressions in the
upstream source. The earlier failure records, including the Bioconda
pilot, remain below. The separate 10,000-copy assay measured fixed search
work on the GTR+R4 and LG+R4 models.
[10,000-copy results and checks](validation/arm-certified-transfer-replay-20261211.md)

## December 11 — Unrestricted SPR with an explicit memory limit

The registered JC comparison used one worker, a 60-second wall
ceiling and up to 500,000 aioi evaluations per fit. The Mac run
measured 336 candidate fits from 12:08:19 to 12:10:31 JST. The
224 GeneRax fits reused verified exact keys from October 13,
17:18:28–17:19:23 JST, on the same host. Shirokane job 135261529
ran the installed GCC 13.2 builds on one pinned core on node-5dc31.
The 560 baseline fits ran from 12:14:59 to 12:19:30 JST, and the
336 fresh candidate fits ran from 12:19:51 to 12:23:33 JST. The
candidate reused the 224 GeneRax results from the same job.

| Platform | Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mac | GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| Mac | GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| Mac | aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2542 | 7.11 |
| Mac | aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2320 | 7.31 |
| Mac | aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5639 | 9.23 |
| Shirokane | GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1966 | 12.36 |
| Shirokane | GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2011 | 12.36 |
| Shirokane | aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4255 | 9.25 |
| Shirokane | aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3919 | 9.26 |
| Shirokane | aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0037 | 10.17 |

All 560 scientific rows and 336 paired aioi fitted states matched
on each platform. Failed, partial, timeout and missing counts were
zero. The 256 MiB GTR+R4 and LG+R4 tests exercise unrestricted SPR
separately from this registered JC suite.
[Unrestricted SPR measurements](validation/unrestricted-spr-ranking-memory-20261211.md)

## December 11 — Unrestricted SPR ranking memory

The Mac candidate ran 336 fresh aioi fits from 11:46:18 to
11:48:33 JST. The 224 GeneRax fits used exact execution keys
measured October 13 from 17:18:28 to 17:19:23 JST. The
registered one-worker JC suite used a common 60-second wall
ceiling and an aioi evaluation ceiling of 500,000. All 560
scientific rows and 336 fitted aioi states matched the preceding
Mac build. All 560 inventories and 1,120 independent RF checks
passed.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2599 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2379 | 7.19 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5775 | 9.13 |

Shirokane job 135259325 ran the installed GNU 13.2 builds on one
pinned core on node-09ae2. The baseline executed all 560 fits from
11:46:37 to 11:51:51 JST. The candidate ran 336 fresh aioi fits
from 11:52:11 to 11:56:33 JST and used the 224 exact-key
GeneRax results from the same job. All 560 scientific rows and
336 paired fitted states matched. The audit verified 1,120
output inventories and 2,240 RF values across the two builds.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2219 | 13.93 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2277 | 13.94 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4735 | 10.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4525 | 10.20 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.2228 | 11.43 |

There were zero failed, partial, missing or timeout rows on both
platforms. The large-memory experiments used separate GTR+R4 and
LG+R4 inputs, with their own round or wall ceilings.
[Unrestricted SPR measurements](validation/unrestricted-spr-ranking-memory-20261211.md)

## December 11 — Grouped final verification on Linux AArch64

The Mac executable reproduced all 560 results from verified exact
execution keys. The 336 aioi entries were measured December 11,
10:17:23–10:19:33 JST. The 224 GeneRax entries were measured October 13,
17:18:28–17:19:23 JST. The registered one-worker JC comparison used
a 60-second wall ceiling and a 500,000-evaluation ceiling for aioi.
All 560 output inventories and 1,120 RF checks passed.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 112 | 0.1336 | 0.2440 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 112 | 0.1046 | 0.2293 | 7.31 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 112 | 0.0866 | 0.5688 | 9.24 |

Shirokane job 135257039 used one Neoverse-N1 core on pca21.
The baseline executed 560 runs from 11:08:08 to 11:20:27 JST.
The candidate executed 336 aioi fits from 11:20:52 to
11:33:03 JST and reused the 224 same-job GeneRax failure records.
The audit independently verified 1,120 output inventories and
1,344 RF values across the two builds. Model, scores, tree and
search fields matched for all 336 paired aioi fits.

| Method | Version | Success / planned | Partial | Failed | Timeout | Missing | Candidate reused |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 0 / 112 | 0 | 112 | 0 | 0 | 112 |
| GeneRax DTL | 2.1.3 | 0 / 112 | 0 | 112 | 0 | 0 | 112 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0 | 0 | 0 | 0 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0 | 0 | 0 | 0 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0 | 0 | 0 | 0 |

Both GeneRax methods aborted after a child topology optimizer crashed.
The Bioconda AArch64 pilot 135259079 reproduced the failure on its
one registered input for both GeneRax methods. Zero inputs yielded
outputs from all five methods on Shirokane AArch64. The separate
eight-core verification benchmark used GTR+R4 and LG+R4.
[Verification speed and experimental conditions](validation/grouped-dense-verification-20261211.md)

## December 11 — Four concurrent serial FreeRate fitting trials

The Mac candidate ran 336 fresh aioi fits from 10:17:23 to
10:19:33 JST on the common 112-input, one-worker JC suite. The
224 GeneRax fits used exact execution keys measured October 13
from 17:18:28 to 17:19:23 JST. The 560 scientific rows and 336
fitted aioi states exactly matched the preceding Mac build. The
audit checked 560 output inventories and 1,120 independent RF
values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2440 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2293 | 7.31 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5688 | 9.24 |

The installed GNU 13.2 comparison ran on one pinned core on
Shirokane node-0205f (135253963). The baseline ran 560 fresh fits
from 10:19:37 to 10:24:09 JST. The candidate ran 336 fresh aioi
fits from 10:24:30 to 10:28:12 JST and used 224 exact-key
GeneRax records from the baseline. All 560 scientific rows and
336 fitted aioi states matched. The audit checked 1,120 output
inventories and 2,240 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1957 | 12.36 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2008 | 12.36 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4247 | 7.80 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3916 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0024 | 10.16 |

Every method returned 112 successes with zero partial, failed,
timeout or missing rows in both standing comparisons. The common
wall ceiling was 60 seconds and the aioi evaluation ceiling was
500,000. The four-trial tests used separate eight-core GTR+R4 and
LG+R4 datasets.
[FreeRate fitting measurements](validation/serial-freerate-trial-width-20261211.md)

## December 11 — Grouped independent dense verification

The Mac candidate ran 336 fresh aioi fits from 09:46:08 to
09:48:23 JST on the common one-worker JC suite. The 224
GeneRax fits used exact execution keys from October 13,
17:18–17:20 JST. All 560 scientific rows and 336 fitted states
matched the preceding Mac build. The audit checked
560 inventories and 1,120 independently computed RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2473 | 7.05 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2337 | 7.35 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5838 | 9.26 |

Shirokane job 135249650 ran both installed GNU 13.2 builds on
one pinned core on node-0df84. The baseline ran 560 fresh fits from
09:46:42 to 09:51:16 JST. The candidate ran 336 fresh aioi fits
from 09:51:37 to 09:55:20 JST and used 224 exact-key GeneRax
records from the same job. All 560 scientific rows and
336 separately checked fitted states matched. The audit checked
1,120 inventories and 2,240 independently computed RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1999 | 12.31 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2051 | 12.33 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4270 | 7.80 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3937 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0072 | 10.17 |

Each method had zero partial, failed, timeout and missing rows
in both standing comparisons. The large positive-η verification
tests used separate 10,000-copy GTR+R4 and LG+R4 simulations.
[Grouped verification performance](validation/grouped-dense-verification-20261211.md)

## December 11 — Bounded auto-η root profiles

The Mac candidate ran 336 fresh aioi fits from 09:10 to 09:13
JST on the common 112-input, one-worker JC suite. The 224
exact-key GeneRax fits retain the October 13, 17:18–17:20 JST
measurements. The wall ceiling was 60 seconds, and aioi used a
500,000-evaluation ceiling. The candidate matched the preceding
Mac build in all 560 scientific rows and 336 fitted aioi states.
The audit verified 560 inventories and 1,120 independent RF
values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2442 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2280 | 7.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5671 | 9.16 |

Shirokane job 135246834 compared both installed GNU 13.2 builds on
one pinned core on node-f3eaa. The baseline ran 560 fresh fits from
09:14:59 to 09:20:22 JST. The candidate ran 336 fresh aioi fits
from 09:20:42 to 09:25:12 JST and reused the 224 exact-key
GeneRax fits from the same job. The two arms matched all
560 scientific rows and 336 fitted aioi states. The audit
verified 1,120 inventories and 2,240 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2329 | 13.91 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2392 | 13.97 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4873 | 10.02 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4666 | 10.09 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.2692 | 11.26 |

Both comparisons had zero partial, failed, timeout and missing rows
for each method. The synthetic 253-tip cases exercised the bound
with parallel GTR+R4 and LG+R4 under ordinary stopping.
[Root profile measurements](validation/auto-eta-root-envelope-20261211.md)

## December 11 — Native AVX protein branch normalization

All 560 Mac runs used exact execution keys from the fixed positive-η
directional root score comparison below. The candidate compiles to
the same Mac executable. The timings retain the 336 aioi measurements
from December 11, 08:33–08:35 JST and the 224 GeneRax measurements
from October 13, 17:18–17:20 JST. All five methods have 112 of 112
successes, with zero partial, failed, timeout or missing rows. The
audit verified all 560 inventories and 1,120 independent RF values.
[Protein branch measurements](validation/lg-avx-branch-normalization-20261211.md)

Shirokane job 135244886 compared both installed GNU 13.2 builds on
one pinned core on node-a17f2. The baseline ran 560 fresh fits from
09:00 to 09:04 JST. The candidate ran 336 fresh aioi fits from
09:05 to 09:09 JST and reused 224 exact-key GeneRax fits from the
same job. All 560 scientific rows and 336 native fitted states
matched. The audit checked 1,120 inventories and 2,240 independent
RF values across both arms.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1987 | 12.36 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2049 | 12.36 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4278 | 7.75 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3958 | 7.81 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0232 | 10.13 |

Partial, failed, timeout and missing counts are zero for every method.

## December 11 — Fixed positive-η directional root scores

The Mac candidate ran 336 fresh aioi fits from 08:33 to 08:35
JST on the 112-input, one-worker JC suite. The 224 exact-key
GeneRax records retain the October 13, 17:18–17:20 JST
measurements. The common wall ceiling was 60 seconds and aioi
used a 500,000-evaluation ceiling. All 560 scientific rows and
336 fitted aioi states matched the preceding Mac build. The
audit verified 560 inventories and 1,120 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2507 | 7.04 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2344 | 7.20 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5821 | 9.15 |

Partial, failed, timeout and missing counts are zero for every method.
[Large fixed-η measurements](validation/large-positive-root-scans-20261211.md)

Shirokane job 135239425 compared the installed GNU 13.2 builds on
one pinned core on node-ff307. The baseline ran all 560 fits from
08:33 to 08:39 JST. The candidate ran 336 fresh aioi fits from
08:39 to 08:44 JST and reused 224 exact-key GeneRax fits from
the same job. Both arms matched every scientific row and all
336 fitted aioi states. The audit verified 1,120 inventories and
2,240 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2429 | 13.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2460 | 13.95 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.5020 | 9.95 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4748 | 10.07 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.3111 | 11.26 |

Partial, failed, timeout and missing counts are zero for every method.

## December 11 — Medium positive-η recipient means

The Mac candidate ran 336 fresh aioi fits between 07:49 and 07:52
JST on the 112-input, one-worker JC suite. The 224 exact-key
GeneRax records retain the October 13, 17:18–17:20 JST
measurements. The common wall ceiling was 60 seconds and aioi
used a 500,000-evaluation ceiling. All 560 scientific rows and
all 336 fitted aioi states matched the preceding Mac build.
The audit verified 560 output inventories and 1,120 independent
RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2438 | 7.05 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2294 | 7.30 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5677 | 9.16 |

Partial, failed, timeout and missing counts are zero for every method.
[Positive-η measurements](validation/medium-recipient-means-20261211.md)

Shirokane job 135229281 compared both installed GNU 13.2 builds on
one pinned core on node-0df84. The baseline ran 560 fresh fits from
07:52 to 07:57 JST. The candidate ran 336 fresh aioi fits from
07:57 to 08:01 and reused 224 exact-key GeneRax fits from the
same job. The audit verified 1,120 inventories and 2,240 independent
RF values. All 560 scientific rows and 336 fitted aioi states
matched within the GNU pair.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1963 | 12.29 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2010 | 12.34 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4231 | 7.75 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3905 | 9.26 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0005 | 10.17 |

Partial, failed, timeout and missing counts are zero for every method.

## December 11 — GNU DNA branch-update SIMD

Shirokane job 135223474 compared installed GNU 13.2 builds on one
pinned EPYC 9654 core. The baseline ran 560 fresh fits from 07:27
to 07:32 JST. The candidate ran 336 fresh aioi fits from 07:32 to
07:37 and reused 224 exact-key GeneRax fits from the same job. The
112-input, one-worker JC suite used a 60-second wall ceiling and
aioi used a 500,000-evaluation ceiling. The audit verified 1,120
inventories and 2,240 independent RF values across the paired
builds. Every scientific row and all 336 fitted aioi states
matched. The Mac executable reused all 560 exact-key rows from
the preceding Mac comparison and verified 1,120 RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2387 | 13.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2460 | 13.97 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4938 | 9.93 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4734 | 10.07 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.2942 | 11.25 |

Partial, failed, timeout and missing counts are zero for every method.
[Eight-core branch-update measurements](validation/dna-avx-branch-rows-20261211.md)

## December 11 — Smaller native FreeRate worker allocations

The Mac candidate ran 336 fresh aioi fits from 07:16 to 07:18 JST on
the 112-input, one-worker JC suite. The 224 exact-key GeneRax records
retain the October 13, 17:18–17:20 JST measurements. Each fit had a
60-second wall ceiling and aioi had a 500,000-evaluation ceiling.
All 560 scientific rows and all 336 fitted aioi states matched the
preceding build. The audit verified 560 output inventories and
1,120 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2465 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2303 | 7.31 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5731 | 8.99 |

Partial, failed, timeout and missing counts are zero for every method.
[Native FreeRate measurements](validation/free-rate-small-allocations-20261211.md)

Shirokane job 135222270 also compared the installed GNU 13.2 builds
on one pinned core on node-5dc31. The baseline ran all 560 fits from
07:20 to 07:25 JST. The candidate ran 336 fresh aioi fits from 07:25
to 07:29 and reused 224 exact-key GeneRax fits from the same job.
The 112-input suite used the same ceilings. The sealed archive
contains 1,120 verified inventories and 2,240 independently computed
RF values. All 560 scientific rows and 336 fitted native states
matched within the GNU pair.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2021 | 12.28 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2075 | 12.28 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4281 | 7.75 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.3951 | 7.81 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.0127 | 10.13 |

Partial, failed, timeout and missing counts are zero for every method.

## December 11 — Medium transfer copy-count storage

The Mac candidate ran 336 fresh aioi fits from 06:43 to 06:45 JST on
the 112-input, one-worker JC suite. The 224 exact-key GeneRax records
retain the October 13, 17:18–17:20 JST measurements. Each fit had a
60-second wall ceiling and aioi a 500,000-evaluation ceiling. All
scientific results, including fitted native models and search states,
matched the preceding comparison. The audit verified 560 output
inventories and 1,120 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2429 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2273 | 7.30 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5608 | 9.23 |

Partial, failed, timeout and missing counts are zero for every method.
[Eight-core ordinary-stop measurements](validation/sparse-transfer-copy-counts-20261211.md)

## December 11 — Shared native pattern-class layout build

The actual Mac candidate ran 336 fresh aioi fits from 06:02 to 06:05
JST on the 112-input, one-worker JC suite. The 224 exact-key GeneRax
records retain the October 13, 17:18–17:20 JST measurements. Each fit
had a 60-second wall ceiling and aioi had a 500,000-evaluation ceiling.
The audit verified 560 output inventories and 1,120 independent RF
values. All 560 scientific results matched the preceding Mac suite.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2469 | 7.09 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2303 | 7.29 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5761 | 9.03 |

Partial, failed, timeout and missing counts are zero for every method.
[Eight-core pattern-class measurements](validation/free-rate-category-trials-20261211.md)

## December 11 — Paired transfer-recipient traversal build

The actual Mac candidate ran 336 fresh aioi fits from 05:57 to 05:59
JST on the 112-input, one-worker JC suite. The 224 exact-key GeneRax
records retain the October 13, 17:18–17:20 JST measurements. Each fit
had a 60-second wall ceiling and aioi had a 500,000-evaluation ceiling.
All 560 scientific rows matched the preceding comparison. The audit
verified 560 output inventories and 1,120 independent RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2446 | 7.13 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2285 | 7.29 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5700 | 9.17 |

Partial, failed, timeout and missing counts are zero for every method.
[Eight-core ordinary-stop comparison](validation/paired-recipient-downward-20261211.md)

## December 11 — Concurrent FreeRate category groups on native GNU

Shirokane job 135202322 compared installed GCC 13.2 builds on one
physical EPYC 9654 core. The baseline ran all 560 fits from 05:55 to
06:01 JST. The candidate ran 336 fresh aioi fits from 06:01 to 06:06
and reused 224 exact-key GeneRax records from the same job. The wall
ceiling was 60 seconds and aioi had a 500,000-evaluation ceiling.
Both inventories and all 2,240 independent RF values were verified.
The native report comparison matched the fitted models, scores,
stopping reasons, trees and reconciliation state hashes for all 336
aioi fits.

| Method | Version | Success / planned per arm | Candidate reused | Normalized unrooted RF | Family-mean wall s, baseline → candidate | Family-mean peak RSS MiB, baseline → candidate |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2353 → 0.2353 | 13.91 → 13.91 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2411 → 0.2411 | 13.96 → 13.96 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4928 → 0.4867 | 9.99 → 10.00 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4692 → 0.4658 | 10.11 → 10.11 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.2672 → 1.2636 | 11.29 → 11.31 |

Partial, failed, timeout and missing counts are zero in both arms.
[Eight-core FreeRate measurements](validation/free-rate-category-trials-20261211.md)

## December 11 — Concurrent FreeRate category-group build

The actual Mac candidate ran 336 fresh aioi fits from 05:19 to 05:21
JST on the 112-input, one-worker JC suite. The 224 exact-key GeneRax
records retain the October 13, 17:18–17:20 JST measurements. Each fit
had a 60-second wall ceiling. Aioi also had a 500,000-evaluation ceiling.
The audit verified 560 inventories and 1,120 independent RF values.
All 560 scientific rows matched the preceding Mac comparison.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2434 | 7.06 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2271 | 7.27 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5670 | 9.23 |

Partial, failed, timeout and missing counts are zero for every method.
[Eight-core FreeRate measurements](validation/free-rate-category-trials-20261211.md)

## December 11 — Native GNU independent dense DTL witness verification

Shirokane job 135187108 ran the 112-input JC standing suite on one
physical EPYC 9654 core. The installed GNU 13.2 executables and resolved
BEAGLE plugin were hashed independently for each arm. The baseline ran
336 aioi and 224 GeneRax fits afresh from 05:04 to 05:10 JST. The
candidate ran 336 fresh aioi fits from 05:10 to 05:15 JST and reused
the same-job GeneRax records after exact key and inventory checks.
The 60-second wall and 500,000 aioi evaluation ceilings match the Mac
protocol. Trees, objectives, fitted parameters, RF and stop reasons
matched within Linux. Both audits independently checked 1,120 RF values.

| Method | Version | Success / planned per arm | Candidate reused | Normalized unrooted RF | Family-mean wall s, baseline → candidate | Family-mean peak RSS MiB, baseline → candidate |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.2357 → 0.2357 | 13.93 → 13.93 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 0.2421 → 0.2421 | 13.97 → 13.97 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.4904 → 0.4927 | 10.06 → 9.98 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.4668 → 0.4695 | 10.13 → 10.10 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 1.2748 → 1.2824 | 11.35 → 11.31 |

Partial, failed, timeout and missing counts are zero in both arms.
[Numerical regression and provenance](validation/dtl-independent-witness-20261211.md)

## December 11 — Independent dense DTL witness verification

The revised Mac executable ran 336 fresh aioi fits from 04:56 to 04:59
JST on the 112-input, one-worker JC suite. The exact-key GeneRax runs
retain the October 13, 17:18–17:20 JST timing. The common wall ceiling
was 60 seconds and the additional aioi ceiling was 500,000 evaluations.
All scientific outputs matched the preceding comparison. The audit
verified all 560 inventories and checked 1,120 RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2561 | 7.13 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2400 | 7.37 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5944 | 9.26 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate 1,000-species numerical regression](validation/dtl-independent-witness-20261211.md)

## December 11 — Ordered medium species-tree solve verification

The macOS rebuild has the same executable and library hashes as the serial
FreeRate workspace build. All 560 exact execution keys and output inventories
matched. The 336 one-worker JC aioi timings remain from 04:35–04:37 JST.
The 224 GeneRax timings remain from October 13, 17:18–17:20 JST. The common
wall ceiling was 60 seconds and aioi had a 500,000-evaluation ceiling.
The independent audit checked 1,120 RF values. The changed GNU path was
exercised in the separate Linux comparisons.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 112 | 0.1336 | 0.2401 | 7.09 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 112 | 0.1046 | 0.2238 | 7.35 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 112 | 0.0866 | 0.5578 | 9.03 |

Partial, failed, timeout and missing counts are zero for every method.
[GNU fixed-work evidence](validation/medium-tree-transfer-residual-20261211.md)

## December 11 — Serial FreeRate workspace trial verification

The new Mac executable ran 336 fresh aioi fits from 04:35 to 04:37 JST on
the 112-input, one-worker JC suite. The 224 exact-key GeneRax records
retain the October 13, 17:18–17:20 JST measurements. The common wall
ceiling was 60 seconds, and aioi also had a 500,000-evaluation ceiling.
All 560 outcomes matched the preceding scientific fields and inventories.
The independent audit checked 1,120 RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2401 | 7.09 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2238 | 7.35 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5578 | 9.03 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate 10,000-tip FreeRate comparisons](validation/serial-free-rate-trial-workspaces-20261211.md)

## December 11 — Subnormal BEAGLE partial verification

The macOS build with the revised CPU plugin ran all 336 aioi fits afresh
on the 112-input, one-worker JC suite from 04:21 to 04:24 JST. The 224
GeneRax runs reuse exact keys and verified inventories from October 13,
17:18–17:20 JST. The common wall ceiling was 60 seconds and the additional
aioi ceiling was 500,000 evaluations. All objectives, trees, counts and
RF values matched the previous report. The audit checked 1,120 RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2496 | 7.13 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2333 | 7.29 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5804 | 8.95 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate underflow and empirical regression](validation/beagle-subnormal-scaling-20261211.md)

## December 11 — Ordered dense LU panel verification

All 560 exact execution keys and output inventories matched. The 336
single-worker aioi records on the 112-input JC suite were generated
December 11, 03:47–03:50 JST with the same binary. The 224 GeneRax
records retain the October 13, 17:18–17:20 JST timings. The common wall
ceiling was 60 seconds and the additional aioi ceiling was 500,000
evaluations. The independent audit checked 1,120 RF values.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 112 | 0.1336 | 0.2467 | 7.11 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 112 | 0.1046 | 0.2302 | 7.28 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 112 | 0.0866 | 0.5767 | 8.97 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate matrix and rate replays](validation/dtl-lu-panels-20261211.md)

## December 11 — Direct tree-transfer certificate verification

The actual macOS witness build ran 336 fresh aioi fits on the 112-input,
single-worker JC suite. All fits used the common 60-second per-process
ceiling and aioi used a 500,000-evaluation ceiling. The 224 GeneRax
executions were reused by exact key with verified inventories. Their
timings are from October 13, 17:18–17:20 JST. All 560 scientific
outcomes matched the preceding readout. The independent audit verified
1,120 RF calculations.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1847 | 11.26 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1917 | 11.31 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2491 | 7.05 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2326 | 7.35 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5793 | 9.15 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate certificate replay](validation/dtl-positive-witness-20261211.md)

## December 11 — Four-trial fixed-branch LG+R4 verification

The new macOS executable ran 336 fresh aioi fits on the 112-input,
one-worker JC suite. All methods used a common 60-second wall ceiling
and aioi had a ceiling of 500,000 counted evaluations. GeneRax reused
224 exact-key, inventory-checked records from December 10, 19:38–19:41
JST. All 560 outcomes matched the previous scientific records and
passed the independent RF and output inventory audit.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2465 | 7.08 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2300 | 7.33 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5737 | 9.15 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate FreeRate comparison](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Four-trial fixed-branch GTR+R4 verification

On the common 112-input JC suite, the new macOS executable completed 336
fresh aioi executions at one worker. The common wall ceiling was 60
seconds and aioi had 500,000 counted evaluations. The 224 GeneRax
records reused exact-key timings from December 10, 19:38–19:41 JST.
All 560 outcomes had matching scientific outputs and passed the
inventory and RF audit.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2437 | 7.08 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2283 | 7.26 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5688 | 9.09 |

Partial, failed, timeout and missing counts are zero for every method.
[Separate 32-core FreeRate comparison](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Paired FreeRate model trials

The common one-worker JC DNA run used 112 inputs from 20 families,
a 60-second common wall ceiling and 500,000 counted evaluations
for aioi. All 336 aioi rows were measured afresh. The 224 GeneRax
rows reused exact-key, inventory-checked times from December 10,
19:38–19:41 JST. All 560 outcomes succeeded with unchanged
scientific outputs.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2475 | 7.11 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2313 | 7.32 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5764 | 9.18 |

Partial, failed, timeout and missing counts are zero for every method.
The 10,000-copy FreeRate runs use a separate protocol.
[Validation](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Medium-tree branch-profile verification

The macOS Release executable and BEAGLE library hashes match the
positive-eta SPR candidate below. All 560 planned outcomes succeeded and
were reused by verified exact keys, covering all five methods and all
112 inputs. The 336 aioi timings are from the December 11 SPR check.
The 224 GeneRax timings are from December 10, 19:38–19:41 JST.
The independent audit checked 1,120 RF values.
[Branch-profile measurements](validation/medium-branch-profiles-20261211.md)

## December 11 — Medium positive-eta radius-four SPR

The 112-input standing JC suite uses one worker, a 60-second per-process
ceiling and 500,000 counted evaluations for aioi. All 336 aioi runs were
fresh. The 224 GeneRax runs reused exact-key, inventory-verified timings
from December 10, 19:38–19:41 JST. All 560 outcomes succeeded and
matched the published 0.1.56-dev trees, objectives and accuracy metrics.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1336 | 0.2365 | 7.05 |
| aioi DTL | 0.1.56-dev candidate | 112 / 112 | 0 | 0.1046 | 0.2217 | 7.19 |
| aioi DTLX | 0.1.56-dev candidate | 112 / 112 | 0 | 0.0866 | 0.5531 | 8.83 |

Partial, failed, timeout and missing counts are zero for all five methods.
The multithreaded FreeRate experiment uses a separate protocol.
[Validation](validation/medium-positive-local-spr-20261211.md)

## aioi 0.1.56-dev delivery

The standing JC DNA suite used 112 inputs from 20 independent families,
one worker per run and a common 60-second wall ceiling. Aioi had a
ceiling of 500,000 counted evaluations. The 336 aioi runs were measured
afresh. The 224 GeneRax runs used exact-key, inventory-checked timings
from the same host on December 10, 19:38–19:41 JST. Tree hashes, objectives,
fitted eta and accuracy metrics match the candidate build.

| Method | Version | Success / planned | Reused | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 0.2378 | 7.08 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 0.2221 | 7.28 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 0.5559 | 9.00 |

Partial, timeout, failed and missing counts are zero for all five methods.
The empirical FreeRate tests used a separate eight-core fixed-work protocol.
[Delivery evidence](validation/main-delivery-056-20261210.json) · [Empirical FreeRate comparisons](validation/empirical-og-freerate-20261210.md)

## aioi 0.1.55-dev delivery

The release binary completed 560 fresh runs on 112 inputs from 20
independent families. All methods used one worker and a common
60-second end-to-end ceiling. Aioi had a ceiling of 500,000 likelihood
evaluations. All five methods completed every input. Partial, failed,
timed-out, missing and reused counts were zero. The audit verified
560 output inventories and 1,120 RF calculations. The trees, objectives,
fitted eta and accuracy fields match the preceding benchmark.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1788 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1858 | 11.29 |
| aioi DL | 0.1.55-dev | 112/112 | 0.1336 | 0.2526 | 7.11 |
| aioi DTL | 0.1.55-dev | 112/112 | 0.1046 | 0.2337 | 7.39 |
| aioi DTLX | 0.1.55-dev | 112/112 | 0.0866 | 0.5834 | 9.23 |

The time column describes this JC DNA panel. The GTR+R4 and LG+R4
scaling experiments use the separate FreeRate protocol.
[Delivery evidence](validation/main-delivery-055-20261210.json)

## Parallel FreeRate fit experiments

The December 10 macOS Release binary completed 560 fresh fits on the
112-input, 20-family JC DNA suite with the experimental switches unset.
The suite uses one worker, a 60-second wall ceiling and a native ceiling
of 500,000 evaluations. There were zero partial, failed, timed-out,
missing or reused runs. Tree hashes, reported objectives, fitted eta
and accuracy fields match all 560 rows from the preceding binary.
Independent validation checked 560 output inventories and 1,120 RF
calculations.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1709 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1769 | 11.28 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2374 | 7.06 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2221 | 7.29 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.5532 | 9.30 |

The one-worker JC timing is descriptive. The FreeRate model-fit
measurements use their own simulation and empirical protocol.
[FreeRate benchmark](validation/sequence-model-fit-parallel-20261210.md)

## Wider FreeRate search workers

The macOS Release candidate completed all 560 fresh fits on the standing
112-input, 20-family JC DNA suite. Each method completed all 112 runs.
There were zero partial, failed, timed-out, missing or reused runs. The
initial trees, 60-second wall ceiling, one worker and 500,000 native
evaluation ceiling follow the standing protocol. All output tree hashes,
objective values, fitted eta and accuracy fields match the preceding build.
The audit independently verified 560 inventories and 1,120 RF calculations.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1721 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1790 | 11.28 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2477 | 7.07 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2315 | 7.32 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.5767 | 9.20 |

The JC timings are descriptive. The worker-width comparison uses a
separate GTR+R4 and LG+R4 protocol.
[Registered measurements](validation/free-rate-core-scaling-20261210.md)

## Positive-eta radius-four SPR

The December 10 macOS Release candidate completed all 560 fresh fits on the
112-input, 20-family JC DNA suite. The audit verified all 560 output
inventories, 336 native command and budget traces, and 1,120 RF calculations.
All paired tree hashes, objectives, fitted η, and accuracy fields match the
preceding Release binary. Each method has zero partial, failed, timed-out,
missing, and reused results. The suite uses one worker, a 60-second wall ceiling,
and an aioi ceiling of 500,000 evaluations. The measurements below describe
this cohort. The eight-core +R4 experiment exercises the changed path.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1802 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1863 | 11.30 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2521 | 7.12 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2356 | 7.30 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.5935 | 9.04 |

[Performance experiments and archived evidence](validation/positive-eta-local-spr-20261210.md)

## Ordered root profiles and medium LG+R4 SPR

The integrated build completed 560 fresh fits on the unchanged 112-input,
20-family JC DNA suite. Every software result matched its preceding
tree hash, objective where emitted, eta, RF and quartet metrics. The
audit checked 13,440 file digests. Each method has zero partial, timeout,
failed, missing and reused runs. These descriptive macOS timings use
one requested worker and a 60-second ceiling per fit. The FreeRate
crossover uses eight cores and usual stops in its registered suite.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1988 | 11.2568 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.2077 | 11.2998 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2902 | 7.1513 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2812 | 7.3750 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.6976 | 9.1537 |

[FreeRate validation](validation/medium-root-pipeline-lg-spr.md)

## December 9 — SPR scoring for medium FreeRate families

The combined binary completed 560 fresh fits on the unchanged
112-input, 20-family standing JC DNA suite with one requested worker
and a 60-second per-fit wall ceiling. All 560 tree hashes, scores,
eta, RF and quartets agree with the preceding standing cohort.
The audit checked 13,440 files. There were zero partial fits,
timeouts, failures, missing rows or reused timings for each method.
These timings were measured on macOS. The Shirokane FreeRate series
uses eight cores and its own normal stopping rules.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.2089 | 11.2619 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.2181 | 11.2982 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2867 | 7.1583 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2515 | 7.4008 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.6764 | 9.3770 |

[Medium FreeRate validation](validation/medium-spr-scoring-20261209.md)

## December 9 — Large LG+R4 directional root tables

The combined root-profile and LG table binary completed all 560
fresh fits on the standing 112-input, 20-family JC DNA suite.
Missing, failed, partial, timed-out and reused counts were zero.
The one-worker, 60-second check recovered the previous trees,
objectives, eta, RF and quartets. The audit verified 13,440 output
hashes and executable SHA-256
`802f263f6a8cba7a99ef5891ff237ad5847a525e707c5348104f205a292a6426`.
The separately measured 10,000-copy scope uses LG+R4.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1786 | 11.2400 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1870 | 11.2896 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2532 | 7.0811 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2373 | 7.2718 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.5875 | 9.1876 |

[Large LG+R4 validation](validation/large-lg-dtl-root-tables-20261209.md)

## December 9 — Parallel DTLX root and eta profiles

All 560 new fits on the 112-input, 20-family standing JC DNA suite
completed with one requested worker and a 60-second wall ceiling.
There were zero missing, failed, partial, timed-out or reused rows.
Tree hashes, objectives, eta, RF and quartet results matched the
previous comparison. The audit verified all 13,440 output hashes and
executable SHA-256
`4ff2f1e22635612808f5309043ada2eefde245a23e8b848b5f0e36cf4f7d33d0`.
The medium parallel profile has its own matched R4 measurements.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.2222 | 11.2583 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.2251 | 11.3021 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2790 | 7.1396 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2658 | 7.3965 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.6485 | 9.3265 |

[Medium DTLX validation](validation/medium-dtlx-root-profiles-20261209.md)

## December 9 — Large unrestricted R4 SPR scoring

All 560 fresh fits on 112 JC DNA alignments from 20 families
completed under the one-thread, 60-second ceiling. Failed,
partial, timed-out, missing and reused counts were zero.
Tree hashes, objective values, eta, RF and quartet results
matched the preceding published comparison. The audit checked
13,440 output hashes. The measured executable SHA-256 is
`3fc760f91c613b9fcd583073968b2e07380849bd41790a4c4428a0cfe6eaf8e5`. This panel checks regression behavior
outside the new large-R4 path. The wall measurements are
descriptive because the desktop had other activity.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1769 | 11.2504 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1843 | 11.2999 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2497 | 7.0550 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2325 | 7.3074 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.5800 | 9.1982 |

[Fixed-work R4 verification](validation/large-unrestricted-r4-spr-20261209.md)

## December 9 — 0.1.53-dev delivery

All 560 fresh fits completed in the 112-input, 20-family standing
JC DNA comparison. Each used one worker and a shared 60-second
wall ceiling. Missing, failed, partial, timed-out and reused counts
were zero. Tree hashes, objectives, eta, RF and quartets reproduced
the preceding candidate-worker comparison. The audit verified
13,440 output hashes.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1877 | 11.2610 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1937 | 11.3021 |
| aioi DL | 0.1.53-dev | 112/112 | 0.1336 | 0.2648 | 7.0985 |
| aioi DTL | 0.1.53-dev | 112/112 | 0.1046 | 0.2492 | 7.3589 |
| aioi DTLX | 0.1.53-dev | 112/112 | 0.0866 | 0.6177 | 9.2480 |

[Installed executable hash and delivery receipt](validation/main-delivery-053-20261209.json)

## December 9 — Parallel candidate workers

Five methods completed all 560 fresh fits on the standing 112-input,
20-family JC DNA suite. Each used one worker and a common 60-second
wall ceiling. Missing, failed, partial, timed-out and reused counts
were zero. Trees, objectives, eta, RF and quartets agreed with the
preceding delivery. The audit verified 13,440 output hashes.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1713 | 11.2357 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1776 | 11.2832 |
| aioi DL | 0.1.52-dev | 112/112 | 0.1336 | 0.2442 | 7.0136 |
| aioi DTL | 0.1.52-dev | 112/112 | 0.1046 | 0.2294 | 7.2287 |
| aioi DTLX | 0.1.52-dev | 112/112 | 0.0866 | 0.5709 | 9.1400 |

The macOS arm64 Release executable SHA-256 is
`469d9ee689e974e05ec38f8b89e4338e0aeb71639523a02cfc9d3a75fc459833`.
The large-tree R4 timings use a separate paired experiment.
[Benchmark evidence](validation/native-candidate-workers-20261209.md)

## December 8 — 0.1.52-dev delivery

All 560 fresh runs completed on macOS arm64 in the standing
112-input, 20-family JC DNA suite. Each input used one worker
and a 60-second shared wall ceiling. Missing, failed, partial,
timed-out and reused counts were zero. Tree hashes, objectives,
eta, RF and quartets agreed with the preceding December 8 build.
The audit verified 13,440 output hashes.

| Method | Version | Success / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1716 | 11.2380 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1787 | 11.2805 |
| aioi DL | 0.1.52-dev | 112/112 | 0.1336 | 0.2414 | 6.9876 |
| aioi DTL | 0.1.52-dev | 112/112 | 0.1046 | 0.2262 | 7.1448 |
| aioi DTLX | 0.1.52-dev | 112/112 | 0.0866 | 0.5626 | 9.0987 |

[Delivery receipt and executable hash](validation/main-delivery-052-20261208.json)

## December 8 — Large X1 cache admission and dense final verification

The combined cache and verifier executable completed all 560 new
fits on the standing 112-input, 20-family JC DNA suite. Each input
used one worker and a common 60-second ceiling. Missing, failed,
partial, timed-out and reused counts were zero. All tree hashes,
objectives, eta estimates, RF and quartet results matched the
preceding December 8 run. The audit verified 13,440 output hashes.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1709 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1768 | 11.28 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2411 | 7.01 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2239 | 7.28 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.5592 | 9.25 |

The macOS arm64 Release executable SHA-256 is
`e2d4a596d43d4b7d96d797c028cf9ca6dfe5f5c4a11891939c0ade1e8c0039cf`.
The DTLX cache change targets large R4 workloads. This standing JC
comparison shares a deadline and the methods consume different
wall times and evaluation counts.
[Matched large R4 comparisons](validation/large-x1-cache-and-verification-20261208.md)

## December 8 — Compact reconciliation and batched reference LU

All 560 fresh fits completed on the standing 112-input, 20-family suite.
Each input used one worker, JC and a common 60-second wall ceiling.
Missing, failed, partial, timed-out and reused counts were zero.
Tree hashes, objectives, eta, RF and quartets matched the previous
December 8 run. The audit verified 13,440 output files.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1799 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1847 | 11.30 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2513 | 7.07 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2349 | 7.34 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.5880 | 9.04 |

The macOS arm64 Release executable SHA-256 is
`e0ed5103a875b679ad11c018071a571819cc52668dceb1b002bdd365fc09a1e0`.
The ceiling is shared, and the methods consumed different wall times and
evaluation counts. The timings describe this standing run.
[Matched Shirokane R4 measurements](validation/sparse-reconciliation-and-lu-20261208.md)

## December 8 — Exact large-tree SPR scoring

On the standing 112-input, 20-family JC suite, all 560 fresh macOS arm64
Release fits completed with one worker and a common 60-second wall
ceiling. Reused, partial, timeout, failed and missing counts were zero.
Tree hashes, objectives, eta, RF and quartet metrics matched the
December 7 records. The audit checked 13,440 output file hashes.
Consumed times and evaluation counts varied by method.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1777 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1836 | 11.29 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2527 | 7.16 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2358 | 7.27 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.5870 | 9.31 |

The aioi executable SHA-256 is
`0c1c237db118c7082d9a31de5f75769db63640fe9e30250cdc024d369aeb1929`.
The separate Shirokane R4 jobs exercise the large-tree kernels.
[Measurements and scope](validation/exact-large-spr-20261208.md)

## December 7 — Adaptive SPR and ordered pruning

The adopted macOS arm64 Release binary completed 560 fresh JC fits on the
standing 112-input, 20-family suite. Each fit used one worker and a common
60-second ceiling. Consumed time and evaluation counts varied. Reused,
partial, timed-out, failed and missing counts were zero. Tree hashes,
objectives, eta, RF and quartet metrics matched all 560 published
0.1.50-dev records.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1796 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1871 | 11.31 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2588 | 7.22 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2423 | 7.48 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.6039 | 9.33 |

The aioi executable SHA-256 is `5ea51e1befa3b58adb00b3a183ac12d0da2d9386fef836913bb69f11d3f71190`.
The standing suite exercises general inference. [Large R4 search and
sequence measurements](validation/large-adaptive-spr-20261207.md) and
[zero-transfer measurements](validation/zero-transfer-spr-20261207.md)
come from separate Shirokane jobs.

## December 7 — Zero-transfer SPR validation

The 0.1.50-dev trial executable completed 560 fresh JC fits on 112 inputs from
20 families. The combined build includes the separate large-tree search
trials. One worker, a 60-second common wall ceiling and the standing trial
limits applied. Reused, partial, timed-out, failed and missing counts were
zero. Tree hashes, RF and quartet metrics, objectives and eta matched all
560 published 0.1.50-dev records.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1829 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1868 | 11.31 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2619 | 7.18 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2444 | 7.39 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.6097 | 9.37 |

The December 7 macOS timing window included other local verification work.
The earlier December 6 timings are preserved with their own conditions.
[Matched Shirokane SPR measurements](validation/zero-transfer-spr-20261207.md)

## SHIROKANE six-model benchmark

The [December 6 SHIROKANE run](../benchmarks/shirokane_six_20261206/README.md)
compared GeneRax DL and DTL with aioi DL, DLX, DTL and DTLX on 12 inputs. It
used eight physical cores and a 40-minute command ceiling per inference. All
72 fits yielded verified trees, with 53 normal stops and 19 budget-limited
endpoints. The report includes the per-run results, peak RAM, reconstructed
event counts and synthetic-tree accuracy for the 0.1.47-dev benchmark binary.

## December 6 — 0.1.50-dev delivery

The final macOS arm64 Release executable completed all 560 fresh JC fits on the standing 112-input, 20-family suite. Each fit had one worker and a common 60-second wall ceiling. Consumed time and evaluation counts varied. Trees, RF and quartet metrics, objectives and eta estimates matched the published 0.1.49-dev panel. The independent audit verified 560 output inventories, commands and process peaks, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1704 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1773 | 11.28 |
| aioi DL | 0.1.50-dev | 112/112 | 0.1336 | 0.2558 | 7.09 |
| aioi DTL | 0.1.50-dev | 112/112 | 0.1046 | 0.2373 | 7.14 |
| aioi DTLX | 0.1.50-dev | 112/112 | 0.0866 | 0.5934 | 9.10 |

[Delivery evidence](validation/large-lg-defaults-delivery-050-20261206.json) · [Separate large-tree comparisons](validation/large-lg-defaults-20261206.md)

## December 6 — Large LG search memory and DTLX diagnostics

The macOS arm64 Release executable completed all 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed time and evaluation counts varied. Trees, objectives, eta, RF and quartet metrics matched all 560 records from the published 0.1.49-dev panel. The independent audit verified 560 output inventories, commands and process peaks, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The separate native R4 experiments exercise the large-input paths.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1708 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1774 | 11.30 |
| aioi DL | 0.1.49-dev | 112/112 | 0.1336 | 0.2565 | 7.11 |
| aioi DTL | 0.1.49-dev | 112/112 | 0.1046 | 0.2371 | 7.14 |
| aioi DTLX | 0.1.49-dev | 112/112 | 0.0866 | 0.5931 | 9.08 |

Aioi executable SHA-256 `be508cedec652361c5d837240ea2c372809a3d861ba047d6f60035d895654a6e`. Audited protocol SHA-256 `e7d323b77592df09395a9756e9000821b272b4fe6105517f3bcd9b42caff45a5`. [Native measurement and reproduction](validation/large-lg-defaults-20261206.md)

## December 6 — 0.1.49-dev delivery

The final executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a 60-second elapsed ceiling. Consumed time and evaluation counts varied by method. Trees, RF and quartet metrics, objectives and eta values matched the preceding memory-budget admission panel. The audit verified 560 output inventories, commands and process peaks, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1725 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1796 | 11.29 |
| Aioi DL | 0.1.49-dev | 112/112 | 0.1336 | 0.2573 | 7.15 |
| Aioi DTL | 0.1.49-dev | 112/112 | 0.1046 | 0.2378 | 7.19 |
| Aioi DTLX | 0.1.49-dev | 112/112 | 0.0866 | 0.5947 | 9.25 |

[Delivery evidence and binary hashes](validation/dtl-graft-delivery-049-20261206.json)

## December 6 — Memory-budgeted DTL SPR graft scoring

The final macOS Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each fit used one worker and a 60-second elapsed ceiling. Consumed times and evaluation counts varied by method. Gene trees, RF and quartet metrics, fitted objectives and eta estimates matched the preceding admission panel on all 560 records. The independent audit checked 560 inventories, commands and peak RSS values, 336 native search contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The Shirokane R4 trials cover the factored scorer and memory admission.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1756 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1816 | 11.30 |
| Aioi DL | 0.1.48-dev | 112/112 | 0.1336 | 0.2645 | 7.11 |
| Aioi DTL | 0.1.48-dev | 112/112 | 0.1046 | 0.2401 | 7.16 |
| Aioi DTLX | 0.1.48-dev | 112/112 | 0.0866 | 0.5983 | 9.23 |

Aioi executable SHA-256 `b2dddb33a920376426387cb4711c44f8d55583536847fb18ac86f85a18cb218a`. Verified protocol SHA-256 `593e844c4abdb5889c6871079e1abe39c7c235913d9e8f8b522ade236e62a2b5`. [Shirokane validation and reproduction](validation/dtl-graft-budget-20261206.md)

## December 6 — Work-based DTL SPR graft admission

The new macOS Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Every fit used one worker and a 60-second elapsed ceiling. Consumed times and evaluation counts varied by method. Gene trees, normalized RF and quartet metrics, objectives, and eta estimates matched the preceding experimental-limits panel across all 560 records. The independent audit checked 560 inventories, commands and process peaks, 336 native schema and search contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The JC panel covers general inference. Shirokane R4 tests exercise the work-based admission rule.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1971 | 11.26 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.2053 | 11.30 |
| Aioi DL | 0.1.48-dev | 112/112 | 0.1336 | 0.2755 | 7.12 |
| Aioi DTL | 0.1.48-dev | 112/112 | 0.1046 | 0.2520 | 7.14 |
| Aioi DTLX | 0.1.48-dev | 112/112 | 0.0866 | 0.6230 | 9.25 |

Aioi executable SHA-256 `d14affaede08355192f6e2c4723eec4806a309f83fcc036fa902ff1414b43b0b`. Verified protocol SHA-256 `4b2d59f5a39657f2afd2659dd9e8e2c8b1d759bce6878adff7d808e4abe8c702`. [Native measurements and reproduction](validation/dtl-graft-admission-20261206.md)

## December 6 — Experimental DTL SPR graft species limit

The macOS Release trial executable with a 511-node limit completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a 60-second elapsed ceiling. Consumed times and evaluation counts varied by method. The independent audit verified 560 output inventories, commands and process peaks, 336 native search and budget contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The JC suite covers general inference. The DTL SPR path and its wider species limit are exercised by the separate Shirokane R4 tests.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1712 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1750 | 11.29 |
| Aioi DL | 0.1.48-dev, experimental | 112/112 | 0.1336 | 0.2583 | 7.04 |
| Aioi DTL | 0.1.48-dev, experimental | 112/112 | 0.1046 | 0.2368 | 7.09 |
| Aioi DTLX | 0.1.48-dev, experimental | 112/112 | 0.0866 | 0.5914 | 9.19 |

Aioi executable SHA-256 `cf088175bd97d5a24a1c7416582827c03de0e0a8afb437e1d2acbd905f2fe64e`. Independently verified protocol SHA-256 `f72349286772692639b542f82318cb92f715a5218ddb65bc4c7141aa1aaa60c5`. [Native measurements and reproduction](validation/dtl-graft-species-limit-20261206.md)

## December 6 — 0.1.48-dev delivery

The delivery executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. The five methods used one worker per fit and a common 60-second elapsed ceiling. Actual elapsed time and evaluation counts varied. Scientific records matched the preceding panel across all 560 runs. The independent audit verified 560 inventories, process peaks and commands, 336 native search contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1672 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1743 | 11.30 |
| Aioi DL | 0.1.48-dev | 112/112 | 0.1336 | 0.2573 | 7.11 |
| Aioi DTL | 0.1.48-dev | 112/112 | 0.1046 | 0.2380 | 7.14 |
| Aioi DTLX | 0.1.48-dev | 112/112 | 0.0866 | 0.5901 | 8.98 |

[Delivery evidence](validation/performance-delivery-048-20261206.json)

## December 6 — Initial DTLX category lanes and prefit LG branch profiles

The integrated macOS Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed time and evaluation counts varied. Scientific records matched the preceding panel across all 560 runs. The independent audit verified 560 inventories, process peaks and commands, 336 native search contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. This JC panel exercises general inference. The large Linux x86-64 R4 paths are covered by separate native checks.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1804 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1858 | 11.30 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2586 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2396 | 7.10 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5975 | 9.05 |

[Native R4 validation](validation/dtlx-r4-initial-lanes-and-lg-avx-20261206.md)

## December 6 — Compact fully missing observations in the Kew4471 176-pattern LG fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native scope is the signed 176-column Kew4471 LG+R4 fixed-root and fixed-branch fit. The smaller common JC cohort verifies the ordinary inference route.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1883 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1965 | 11.30 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2618 | 7.06 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2418 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.6064 | 9.20 |

[Native fit validation](validation/lg-kew176-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in the two independent TL17 LG bands

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Native timing covers an empirical fixed-root and fixed-branch 184-pattern LG+R4 fit at 100 evaluations. The smaller JC cohort verifies the ordinary inference path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1735 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1808 | 11.30 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2581 | 7.06 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2394 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5968 | 9.18 |

[Native fit validation](validation/lg-tl17-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in two interned 195-pattern LG fitting banks

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native measurements exercise the signed fixed-root, fixed-branch 195-pattern Kew4757 LG+R4 fit at 100 evaluations. The common JC comparison verifies the ordinary inference path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1717 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1785 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2550 | 7.10 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2354 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5890 | 9.26 |

[Native fit validation](validation/lg-kew4757-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in shared three-band LG+R4 fitting

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native timing covers two 10,000-copy LG+R4 fixed-root and fixed-branch fits at 100 evaluations. The standing JC cohort verifies ordinary-route behavior.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1722 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1788 | 11.30 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2557 | 7.07 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2369 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5902 | 9.22 |

[Native fit validation](validation/lg-shared-fit-row-padding-20261206.md)

## December 6 — Reuse recipient projections for explicit 256 MiB active DTLX root profiles

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native GTR+R4 timing covers active root prefixes with the existing explicit 256 MiB setting. The smaller standing JC runs provide ordinary-route regression coverage.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1727 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1788 | 11.30 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2537 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2356 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5863 | 9.10 |

[Native fit validation](validation/dtlx-explicit-256-active-root-projections-20261206.md)

## December 6 — Compact fully missing observations in four LG+R4 fitting banks

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native LG+R4 evaluation uses the empirical Kew4471 fixed-root and fixed-branch run, capped at 100 evaluations. The smaller standing JC panel exercises the unchanged ordinary path and provides regression coverage.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1727 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1786 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2565 | 7.10 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2377 | 7.13 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5930 | 9.14 |

[Native fit validation](validation/lg-fixed-fit-row-padding-20261206.md)

## December 6 — Directional cache capacity for booked fixed-eta DTLX root sweeps

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing panel checks the general inference contracts. The large fixed-parameter DTLX cache selection is covered by separate native complete root scans, a following NNI prefix and a memory-plan control.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1749 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1806 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2563 | 7.07 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2377 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5935 | 9.04 |

[Native fit validation](validation/dtlx-booked-root-cache-default-20261206.md)

## December 6 — Parallel changed-rate diagnostics for large eta-zero DTLX fits

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing panel checks existing inference contracts. The large eta-zero DTLX postsearch dispatch was separately verified on the signed 10,000-copy native Simulation A reconstruction and complete CLI.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1747 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1813 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2554 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2374 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5909 | 9.18 |

[Native fit validation](validation/dtlx-parallel-final-diagnostics-20261206.md)

## December 6 — Full-width NNI rechecks with exact missing DNA

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing suite verifies the general analysis path. The large GNU x86 GTR+R4/DTLX recheck dispatch is covered by separate native site/scale replays and a clean 10,000-copy CLI run.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1833 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1907 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2635 | 7.08 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2420 | 7.11 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.6077 | 9.19 |

[Native fit validation](validation/nni-missing-row-padding-20261206.md)

## December 5 — Four-state GTR root fold for native branch verification

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing suite covers the existing general scorer. The eligible Kew GTR+R4 native branch path is verified by separate exact phase replays and a first-round pair.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1714 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1787 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2458 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2274 | 7.01 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5728 | 8.90 |

[Native fit validation](validation/gtr-branch-root-arithmetic-20261205.md)

## December 5 — Four resident site blocks for ordinary NNI rechecks

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing suite covers the existing small-model paths. Separate native replays and a whole candidate verify the eligible large GTR case.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1730 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1776 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2452 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2294 | 7.00 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5742 | 9.08 |

[Native fit validation](validation/nni-resident-recheck-site-bands-20261205.md)

## December 5 — LG sibling projection reuse across site classes

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The standing fixtures exercise the unchanged general path. The eligible 10,000-taxon LG+R4 branch phase is verified separately.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1709 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1773 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2462 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2284 | 7.02 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5701 | 8.94 |

[Native fit validation](validation/lg-sibling-site-representatives-20261205.md)

## December 5 — Windowed eta-zero DTLX incumbent root scoring

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The native evidence measures a reconstructed root phase, with independent exactness and verified deadline, prefix and resource controls.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1700 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1771 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2482 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2311 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5785 | 9.01 |

[Native fit validation](validation/dtlx-incumbent-eta-zero-windows-20261205.md)

## December 5 — Recipient projection reuse during active DTLX root-eta profiling

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The large native comparison covers a fixed prefix of active eta profiling, with exact scores and cache provenance in both warm-history controls.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1751 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1854 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2516 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2357 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5843 | 9.06 |

[Native fit validation](validation/dtlx-profiled-root-projections-20261205.md)

## December 5 — Reuse recipient means across parents of a DTLX candidate

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native 10,000-copy GTR+R4/DTLX whole-process trials used one worker at fixed eta, branches and root, with 128 charged search evaluations.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1714 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1775 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2459 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2278 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5734 | 9.07 |

[Native fit validation](validation/dtlx-cross-parent-means-20261205.md)

## December 5 — Fixed-eta recipient projection reuse during DTLX root scoring

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native fixed-eta DTLX cursor trials on one physical core verified all 19,997 ordered root scores for the 10,000-copy family.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1731 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1791 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2507 | 7.06 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2327 | 7.08 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5805 | 8.96 |

[Native fit validation](validation/dtlx-fixed-eta-cursor-means-20261205.md)

## December 5 — Packed three-tip rows at shorter LG+R4 widths

The integrated Release executable reproduced the report for 560 exact-key JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. All 560 complete inventories were reused from the preceding December 5 panel on the same host and timing epoch. The rebuilt executable and linked libraries had identical hashes. A fresh rerun had stopped for local disk capacity. Missing, unavailable, failed, partial and timed-out rows in the verified panel were zero. Separate native LG+R4 branch-search trials used eight physical cores, two 10,000-tip empirical plant loci and their prespecified first-sweep evaluation caps.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1768 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1813 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2542 | 7.07 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2371 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5905 | 9.11 |

[Native fit validation](validation/lg-short-three-tip-packed-clv-20261205.md)

## December 5 — Shared transition preparation in three-band LG+R4 fits

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native LG+R4 fixed-branch trials used eight physical cores, two 10,000-copy fixtures and exactly 100 evaluations.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1768 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1813 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2542 | 7.07 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2371 | 7.12 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5905 | 9.11 |

[Native fit validation](validation/lg-shared-three-band-fit-matrices-20261205.md)

## December 5 — Exact sister-leaf reuse in native x86 structured DTL solves

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native direct and eight-core GTR+R4/DTLX runs exercised the GNU x86-64 structured solver path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1699 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1787 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2444 | 7.03 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2249 | 7.06 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5661 | 9.13 |

[Native fit validation](validation/x86-symmetric-leaf-tree-solves-20261205.md)

## December 5 — Packed three-tip partial rows in the Kew LG branch sweep

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core comparisons exercised the LG+R4 branch-enabled memory path on the empirical 10,000-taxon alignment.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1726 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1944 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2500 | 7.05 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2280 | 7.13 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5755 | 9.20 |

[Native fit validation](validation/lg-kew-three-tip-packed-clv-20261205.md)

## December 5 — Capacity-gated live partial slots for shorter GTR fits

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core comparisons covered the two independent 10,000-taxon DNA loci and preserved their existing two- and four-band fit layouts.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1803 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1843 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2506 | 7.05 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2348 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5800 | 9.07 |

[Native fit validation](validation/gtr-narrow-fixed-root-partial-slots-20261205.md)

## December 5 — Live internal partial slots in the 1,414-pattern Kew GTR fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core runs exercised the 10,000-taxon empirical GTR+R4 memory path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1736 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1807 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2526 | 7.08 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2311 | 7.10 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5792 | 9.06 |

[Empirical Kew GTR partial-slot validation](validation/gtr-kew1414-fixed-root-partial-slots-20261205.md)

## December 5 — Live internal partial slots in the 768-pattern GTR fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core runs exercised the 10,000-tip fixed-branch GTR+R4 memory path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1724 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1801 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2510 | 7.07 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2351 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5768 | 9.09 |

[Fixed-root GTR partial-slot validation](validation/gtr-fixed-root-partial-slots-20261205.md)

## December 5 — Uninterned LG fit bands at shorter widths

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core runs exercised the short-width LG+R4 fitter on 10,000 species.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1752 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1823 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2536 | 7.05 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2359 | 7.10 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5856 | 9.06 |

[Uninterned short LG fit validation](validation/lg-narrow-uninterned-fit-site-bands-20261205.md)

## December 5 — Nominal x86 structured DTL residual certificate

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core positive-eta DTLX comparisons exercised the GNU x86-64 path on a 10,000-copy GTR+R4 family.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1742 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1815 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2466 | 7.01 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2287 | 7.06 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5713 | 9.16 |

[Nominal residual validation](validation/x86-nominal-tree-residual-20261205.md)

## December 5 — Two GTR fit bands at odd compressed widths

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate eight-core native tests exercised the odd-width GTR+R4 path on two registered 10,000-tip column slices.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1726 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1813 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2528 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2341 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5861 | 9.11 |

[Odd-width GTR fitting validation](validation/gtr-odd-two-band-fixed-fit-20261205.md)

## December 5 — Native frontiers across skipped SPR proposals

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native eight-core TL17 runs exercised skipped SPR revisions during a full LG+R4 topology round with branch optimization.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1748 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1793 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2483 | 7.03 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2303 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5733 | 9.08 |

[Skipped SPR frontier validation](validation/spr-skipped-view-frontier-20261205.md)

## December 5 — Two interned site bands in the 195-pattern LG fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate eight-core native LG+R4 runs exercised the interned two-band fit on the 10,000-taxon Kew 4757 alignment.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1705 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1785 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2496 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2268 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5657 | 9.10 |

[Interned 195-pattern LG validation](validation/lg-kew4757-195-interned-fit-site-bands-20261205.md)

## December 5 — Two site bands in the 184-pattern LG fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native LG+R4 tests exercised the two-band path on the 10,000-species TL17 alignment.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1728 | 11.23 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1780 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2472 | 7.01 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2285 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5753 | 8.89 |

[Short 184-pattern LG validation](validation/lg-tl17-184-fixed-fit-site-bands-20261205.md)

## December 5 — Data-gated four-band GTR fits at shorter widths

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native GTR+R4 tests exercised the four-band payload gate on two 10,000-species alignments.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1757 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1762 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2509 | 6.95 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2314 | 6.96 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5801 | 8.90 |

[Shorter four-band GTR fitting validation](validation/gtr-shorter-four-bands-fixed-fit-20261205.md)

## December 5 — Two site bands for shorter fixed-branch GTR fits

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 GTR+R4 runs exercised the two-band path on two 10,000-species DNA alignments.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1696 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1762 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2487 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2300 | 7.01 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5707 | 8.88 |

[Shorter two-band GTR fitting validation](validation/gtr-shorter-fixed-fit-site-bands-20261205.md)

## December 5 — Three site bands in the 256-pattern LG fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. All scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate native LG+R4 tests exercised the three-band path on 10,000-copy simulations.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1720 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1781 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2471 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2289 | 7.02 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5742 | 8.89 |

[Three-band LG fitting validation](validation/lg-three-bands-fixed-fit-20261205.md)

## December 5 — Four interned site bands for the Kew LG fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. Scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. A separate native empirical LG+R4 comparison exercised the capacity-gated four-band path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1775 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1825 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2528 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2343 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5836 | 9.14 |

[Four-band Kew LG fitting validation](validation/lg-four-interned-bands-kew-fit-20261205.md)

## December 5 — Four site bands for the Kew GTR fit

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Scientific results matched the preceding panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. Independent verification checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The larger four-band GTR+R4 path was checked separately on native empirical Kew inputs.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1741 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1799 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2472 | 6.97 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2297 | 7.02 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5714 | 9.16 |

[Four-band Kew GTR fitting validation](validation/gtr-four-bands-kew-fixed-fit-20261205.md)

## December 5 — Four site bands in fixed-branch GTR fits

The integrated Release executable completed 560 fresh JC fits in the 112-input, 20-family standing suite. Scientific results matched the preceding panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. Independent verification checked 560 inventories, commands and peak memories, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. A separate native GTR+R4 comparison exercised four simultaneous BEAGLE site bands with eight requested workers.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1719 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1789 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2460 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2279 | 7.06 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5707 | 8.90 |

[Four-band GTR fitting validation](validation/gtr-four-bands-fixed-fit-20261205.md)

## December 5 — Four-worker independent DTLX verification

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. Scientific records matched the preceding panel. The audit verified 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. A separate native GTR+R4 comparison exercised positive-eta DTLX's four-worker final verifier.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1762 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1808 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2485 | 6.96 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2297 | 7.02 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5766 | 9.04 |

[Four-worker DTLX verification validation](validation/dtlx-four-worker-final-verification-20261205.md)

## December 5 — Live internal partial slots in fixed-branch LG fits

The integrated Release executable completed all 560 fresh JC fits on the standing 112-input, 20-family suite. Each method used one worker and shared a 60-second wall ceiling. Consumed times and evaluation counts varied. Scientific results matched the preceding panel. Independent verification covered 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The separate native Kew LG+R4 comparison exercised the new partial layout.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1739 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1793 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2484 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2288 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5734 | 8.85 |

[Fixed-root partial storage validation](validation/lg-fixed-root-partial-slots-20261205.md)

## December 5 — Four-worker LG site bands up to 512 patterns

The integrated Release executable completed 560 fresh JC fits on the standing 112-input, 20-family suite. The five methods matched the preceding scientific records. Each used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The separate native Kew LG+R4 comparison exercised the larger four-worker site bands.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1935 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.2075 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2764 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2523 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.6180 | 9.06 |

[Four-worker larger LG fitting validation](validation/lg-four-worker-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Two-worker fixed-branch GTR site bands

The integrated Release executable completed all 560 fresh JC fits from the 112-input, 20-family suite. The five methods matched the preceding scientific records. Each used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. Independent verification checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Native x86 runs separately exercised the two-worker GTR+R4 change.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1781 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1861 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2559 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2390 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5967 | 9.07 |

[Two-worker fixed-branch GTR validation](validation/gtr-two-worker-fixed-fit-site-bands-20261205.md)

## December 5 — Fixed-branch GTR site bands up to 1,536 patterns

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. The x86 Kew DNA runs separately exercised the larger GTR+R4 band widths.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1696 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1762 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2436 | 7.00 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2269 | 7.03 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5677 | 9.02 |

[Larger fixed-branch GTR fitting validation](validation/gtr-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Four-worker site bands in fixed-branch LG fits

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 runs exercised the LG four-worker path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1717 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1794 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2524 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2345 | 7.01 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5847 | 9.11 |

[Four-worker fixed-branch LG fitting validation](validation/lg-four-worker-fixed-fit-bands-20261205.md)

## December 5 — Independent site bands in fixed-branch GTR fits

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 Sim A runs exercised the two-band GTR fit.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1693 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1765 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2465 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2271 | 7.00 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5668 | 9.03 |

[Fixed-branch GTR fitting validation](validation/gtr-fixed-fit-site-bands-20261205.md)

## December 5 — Fixed-branch LG site bands up to 512 patterns

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 Kew runs exercised the larger-band LG path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1698 | 11.23 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1761 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2475 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2281 | 7.08 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5694 | 9.02 |

[Larger fixed-branch site-band fitting validation](validation/lg-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Independent BEAGLE site bands in fixed-branch LG fits

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and the common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Native runs separately exercised the two-band LG fit.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1694 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1766 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2466 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2289 | 7.02 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5726 | 9.03 |

[Two-band fixed-branch fitting validation](validation/lg-fixed-fit-site-bands-20261205.md)

## December 5 — Parallel LG transition generation for fixed-branch fits

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 LG+R4 runs exercised the parallel matrix path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1726 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1772 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2551 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2363 | 7.06 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5878 | 9.13 |

[Fixed-branch LG model fitting validation](validation/lg-parallel-beagle-matrices-20261205.md)

## December 5 — Fixed-width DNA branch profile assembly

The rebuilt Release executable completed all 560 fresh JC fits on the 112-input, 20-family suite. Its arm64 digest matched the preceding executable, and all scientific records matched the preceding panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Native x86 builds separately exercised the four-state assembly path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1717 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1775 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2560 | 7.02 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2374 | 7.04 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5952 | 8.91 |

[Native DNA profile validation](validation/dna-native-profile-assembly-20261205.md)

## December 5 — Ordered AVX categories in LG branch trials

The integrated Release executable completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Separate x86 builds exercised the ordered LG branch trial path.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1713 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1777 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2504 | 7.04 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2318 | 7.08 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5808 | 8.89 |

[Native LG branch trial validation](validation/lg-branch-category-packets-20261205.md)

## December 5 — Parallel verification on long DNA branch paths

The integrated Release binary completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Native x86 checks exercised the long DNA branch path separately.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1694 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1761 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2468 | 7.03 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2284 | 7.07 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5698 | 8.94 |

[Native DNA branch validation](validation/dna-long-path-branch-workers-20261205.md)

## December 5 — Exact zero-length projections in large LG SPR scoring

The integrated Release binary completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1695 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1755 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2479 | 7.06 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2285 | 7.09 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5715 | 9.14 |

[Native identity projection validation](validation/lg-spr-identity-projections-20261205.md)

## December 5 — Binary64 snapshots for structured DTL solves

The integrated Release binary completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. All methods used one worker and the common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1720 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1789 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2552 | 6.96 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2374 | 6.99 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5920 | 8.99 |

[Native typed-RHS validation](validation/tree-transfer-typed-rhs-20261205.md)

## December 5 — Terminal work in the structured DTL solve

The integrated Release binary completed 560 fresh JC fits on the 112-input, 20-family suite. Scientific records matched the preceding verified panel. Each method used one worker and the common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1698 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1761 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2476 | 6.91 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2320 | 6.96 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5721 | 8.92 |

[Structured solve validation](validation/tree-transfer-leaf-fusion-20261205.md)

## December 5 — Parallel verification on long LG branch paths

The rebuilt macOS Release binary completed 560 fresh JC fits on 112 inputs from 20 families. The long-path selector uses the x86 native row path. The arm64 binary had the same executable digest as the preceding build after rebuilding and relinking the changed source. Scientific records matched in all fits. Each method used one worker and a common 60-second wall ceiling. Consumed time and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1719 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1778 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2536 | 6.99 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2372 | 7.01 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5853 | 8.92 |

[Native long-path validation](validation/lg-long-path-branch-workers-20261205.md)

## December 5 — Directional prefixes of evaluation-capped DTL root scans

The integrated Release binary completed 560 fresh JC fits on 112 inputs and 20 families. Scientific records matched the preceding verified panel. Each method used one worker and the same 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1744 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1793 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2530 | 6.96 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2348 | 7.00 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5850 | 8.90 |

[Native capped-root validation](validation/dtl-capped-root-prefix-20261205.md)

## December 5 — Compact DNA internal site representatives

The integrated Release binary completed 560 fresh JC fits on 112 inputs from 20 families. Scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and likelihood-evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.2022 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1931 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2617 | 6.97 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2418 | 7.01 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.6058 | 8.96 |

[Native DNA slab validation](validation/dna-narrow-native-representatives-20261205.md)

## December 5 — Packed LG cherry partials

The integrated Release binary completed 560 fresh JC fits across 112 inputs and 20 families. All scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1750 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1805 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2532 | 6.96 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2373 | 7.03 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5933 | 8.82 |

[Native LG packing validation](validation/lg-packed-cherries-20261205.md)

## December 5 — Reuse of X1 parent recipient projections

The integrated Release build completed 560 fresh JC fits across 112 inputs and 20 families. All scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed time and likelihood-evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1739 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1811 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2507 | 6.98 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2321 | 6.98 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5788 | 9.04 |

[Native DTLX validation](validation/dtlx-parent-recipient-projections-20261205.md)

## December 5 — Reuse of inside projections in LG edge profiles

The integrated Release binary completed 560 fresh JC fits across the 112-input, 20-family suite. All scientific records matched the preceding verified panel. Each method used one worker and a common 60-second wall ceiling. Consumed times and evaluation counts varied. The independent audit checked 560 inventories, commands and peak-RSS measurements, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1737 | 11.25 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1803 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2544 | 6.94 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2347 | 6.95 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5899 | 8.95 |

[Native LG edge-profile validation](validation/lg-edge-projections-20261205.md)

## December 5 — Compact DNA tip masks in native site classes

The Release binary built from the compact-tip source completed 560 fresh JC fits on the 112-input, 20-family suite. The scientific records matched the preceding panel. Each method used one worker under the shared 60-second wall ceiling. Consumed time and evaluation counts varied. The independent audit checked all 560 inventories, commands and peak-RSS records, 336 native search contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1740 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1798 | 11.29 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2507 | 6.91 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2345 | 6.95 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5814 | 9.00 |

[Native compact-tip validation](validation/dna-compact-tip-masks-20261205.md)

## December 5 — Pooled LG+R4 SPR half-edge matrices

The Release binary built from the pool source completed 560 fresh JC fits across the 112-input, 20-family suite. All scientific records matched the preceding verified panel. Each method used one worker and the shared 60-second wall ceiling. Consumed times and likelihood-evaluation counts varied. The independent audit checked all 560 inventories, commands and process peak RSS records, 336 native schema and search contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Version | Successful / planned | Normalized unrooted RF | Family-mean wall s | Family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112/112 | 0.1300 | 0.1745 | 11.24 |
| GeneRax DTL | 2.1.3 | 112/112 | 0.0981 | 0.1812 | 11.28 |
| Aioi DL | 0.1.47-dev | 112/112 | 0.1336 | 0.2527 | 6.90 |
| Aioi DTL | 0.1.47-dev | 112/112 | 0.1046 | 0.2351 | 6.93 |
| Aioi DTLX | 0.1.47-dev | 112/112 | 0.0866 | 0.5836 | 8.88 |

[Large-alignment crossover and reproduction](validation/lg-spr-half-matrices-20261205.md)

## December 5 — Parallel final DTLX verification at positive eta

The combined Release binary completed 560 fresh JC fits on December 5 JST. Each of the five methods ran all 112 inputs across 20 families at the shared one-worker, 60-second wall ceiling. Consumed time and evaluation counts varied by method. The scientific records matched the preceding verified panel. The independent audit checked all 560 inventories, commands and process peak RSS records, 336 native schema and trace contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1715 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1792 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2501 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2305 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5794 | 0 |

[Measurements and reproduction](validation/dtlx-final-positive-eta-20261205.md)

## December 5 — Parallel final DTLX verification at eta zero

The Release binary completed all 560 fresh JC fits on December 5 JST across 112 inputs from 20 families. All five methods used one worker and the same 60-second wall ceiling. Consumed wall time and evaluation counts varied by method. All scientific records matched the preceding verified panel. The independent audit checked 560 inventories, process peak RSS records and commands, 336 native schema and trace contracts, and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1736 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1794 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2498 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2337 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5898 | 0 |

[Measurements and reproduction](validation/dtlx-final-eta-zero-20261205.md)

## December 4 — Parallel full-pattern fixed-tree LG+R4 fits

The actual combined Release binary completed all 560 fresh fits on December 4 JST. Each method completed 112 inputs across 20 families at the shared one-worker, 60-second ceiling. The scientific records matched the preceding build. The independent audit verified all 560 inventories and 1,120 RF values. Failed, partial, timeout, unavailable, missing and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1724 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1790 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2490 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2300 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5736 | 0 |

[Fixed-tree and whole-search validation](validation/lg-fixed-model-frontier-20261204.md)

## December 4 — Conditional DTLX roots at positive eta

All 560 fresh JC fits completed on December 4 JST across 112 inputs from 20 families. Each method used one worker under the same 60-second wall ceiling. Consumed times and likelihood-evaluation counts vary by method. All checked scientific and seeded-support records matched the preceding panel. The independent audit checked 560 complete inventories and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1882 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1969 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2719 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2486 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6177 | 0 |

[Root scoring and independent verification](validation/dtlx-positive-eta-roots-20261204.md)

## December 4 — DTLX sampler limit preflight

All 560 fresh JC fits completed on December 4 JST across 112 inputs from 20 families under the shared 60-second ceiling with one worker. All scientific records matched. The independent audit checked 560 complete inventories and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1952 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1993 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2736 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2507 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6267 | 0 |

[Measurements and validation](validation/dtlx-unavailable-support-20261204.md)

## December 4 — DTLX conditional roots at eta zero

All 560 fresh JC fits completed on December 4 JST across 112 inputs from 20 families. All methods used one worker under the same 60-second wall ceiling. Consumed times and likelihood-evaluation counts differ by method. No fits were missing, unavailable, failed, partial, timed out or reused. The trees, RF and other recorded scientific results matched the previous panel, including the seeded support results. The independent audit checked all 560 inventories and 1,120 RF values.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2138 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.2178 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2752 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2588 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6438 | 0 |

[Root scoring and independent verification](validation/dtlx-eta-zero-roots-20261204.md)

## December 4 — X1 inside-row lifetime

All 560 fresh JC fits completed on December 4 JST across 112 inputs from 20 families. The five methods used one worker and a shared 60-second ceiling, with no missing, unavailable, failed, partial, timed-out or reused results. All scientific records matched the previous panel. The independent audit checked 560 complete inventories and 1,120 RF values.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1717 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1780 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2544 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2311 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5701 | 0 |

[Measurements and validation](validation/x1-memo-lifetime-20261204.md)

## December 4 — LG+R4 branch projection reuse

All 560 fresh JC fits completed on December 4 JST, covering 112 inputs from 20 families. Each method used one worker and the 60-second ceiling. All previous scientific records matched, and the independent audit checked 560 inventories and 1,120 RF values. Failed, partial, timeout, unavailable and missing counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1770 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1836 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2577 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2376 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5911 | 0 |

[Large FreeRate validation](validation/batched-dtl-roots-20261204.md)

## December 4 — Parallel scoring in large DNA DTL root scans

All 560 fresh fits completed on December 4 JST, covering 112 inputs from 20 families under the same one-worker, 60-second ceiling. The five methods reproduced all previous scientific records. The independent audit checked all inventories and 1,120 RF values. Failed, partial, timeout, unavailable and missing counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1751 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1821 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2546 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2369 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5945 | 0 |

[Large FreeRate validation](validation/batched-dtl-roots-20261204.md)

## December 4 — 0.1.47-dev performance delivery

All 560 fresh fits completed on December 4 JST, with 112 inputs from 20 families. Both GeneRax and all three Aioi methods ran with one worker and a 60-second ceiling. The exact-build comparison reproduced all prior scientific records, and the independent audit checked all 560 inventories and 1,120 RF values. No measurements were reused. Failed, partial, timeout, unavailable and missing counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1802 | 0 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1861 | 0 |
| Aioi DL | 112/112 | 0.1336 | 0.2679 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2473 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6057 | 0 |

[Delivery evidence](validation/performance-delivery-047-20261204.json)

## December 4 — Parallel branch rescoring, DNA root scans and DTLX eta seed scoring

All 560 fits completed across 112 inputs from 20 families. The independent audit checked all 560 inventories and 1,120 RF values. The five methods reproduced their previous scientific records. Every fit shared the one-worker, 60-second ceiling. The 336 Aioi timings were measured on December 4 JST. The 224 GeneRax timings were measured on December 2 JST and reused by verified exact execution key. Failed, partial, timeout, unavailable and missing counts were zero.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2720 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2474 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6227 | 0 |

[FreeRate validation and execution records](validation/branch-root-eta-20261204.md)

## December 4 — Parallel SPR sequence preparation

All 560 standing JC fits completed, covering 112 inputs from 20 families. The five methods reproduced the preceding build's scientific records. The independent verifier checked all 560 inventories and 1,120 RF values. Failed, partial, timeout, unavailable and missing counts were zero. Each fit shared the one-worker and 60-second ceiling. The 336 Aioi timings were measured on December 4 JST. The 224 GeneRax timings were measured on December 2 JST and reused by verified exact execution key.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2591 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2402 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5975 | 0 |

[Large FreeRate benchmark and executable receipt](validation/spr-workspace-preparation-20261204.md)

## December 4 — Transposed rooted NNI reconciliation scoring

The Release binary completed the frozen JC panel of 112 inputs from 20 families in each of the five methods. All 560 scientific records matched the preceding build, with 1,120 independently recalculated RF values and checksum-verified output inventories. Failed, partial, timeout, unavailable and missing counts were zero. The common ceiling was one worker and 60 seconds per process. The 336 Aioi timings were freshly measured on December 4 JST. The 224 GeneRax timings were measured on December 2 and reused by exact execution key.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2527 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2347 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5802 | 0 |

[Binary identity and accompanying validation](validation/large-rooted-nni-20261204.md)

## December 4 — Batched radius-four sequence scoring

The Release binary completed the frozen JC panel of 112 inputs from 20 families in each of the five methods. All 560 scientific records matched the preceding build, with 1,120 independently recalculated RF values and checksum-verified output inventories. Failed, partial, timeout, unavailable and missing counts were zero. The common ceiling was one worker and 60 seconds per process. The 336 Aioi timings were freshly measured on December 4 JST. The 224 GeneRax timings were measured on December 2 and reused by exact execution key.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2559 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2363 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5851 | 0 |

[Binary identity and accompanying validation](validation/large-radius4-sequence-20261204.md)

## December 4 — Zero-transfer final verification

The new Release executable completed all 112 inputs in each of the five methods. Across the 20 families, all 560 scientific records matched the previous build, including tree hashes, native scores, fitted parameters and evaluation counts. The independent audit verified 1,120 RF calculations and every output inventory. Failed, partial, timeout, unavailable and missing counts were zero. Aioi timings were freshly measured on December 4 JST. GeneRax reused 224 December 2 timings through exact execution keys and verified inventories. Both sets used the shared one-worker and 60-second process ceilings.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2507 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2333 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5827 | 0 |

[Executable identity and validation receipts](validation/zero-transfer-final-verification-20261204.md)

## December 3 — Balanced SPR scoring and subcritical certificates

The combined Release executable refreshed the standing JC panel of 112 inputs from 20 families on an Apple M2 Max with one worker and a 60-second wall ceiling per command. Each method completed 112/112, with zero partial, failed, timeout, missing or unavailable runs. All 560 outputs reproduced the preceding scientific results, including tree hashes and the native objectives, fitted parameters and work counts. The independent audit checked 1,120 RF values and all output inventories. Aioi timings were newly measured December 3. GeneRax rows reuse exact-key, inventory-verified timings from December 2.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s | Reused runs |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 | 112 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 | 112 |
| Aioi DL | 112/112 | 0.1336 | 0.2593 | 0 |
| Aioi DTL | 112/112 | 0.1046 | 0.2396 | 0 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5971 | 0 |

The ceiling is shared across methods. Actual elapsed time, search work and stopping rules vary. [Benchmark scope and independent validation](validation/spr-worker-load-20261203.md)

## December 3 — Skipping zero leaf multiplicity terms in DTL verification

All five methods completed 112/112 cases in 20 families, with zero missing, failed, partial or timed-out rows. All 560 scientific results agreed with the EPYC backward-solve build and all 1,120 independent RF checks passed. The common ceiling was one worker and 60 wall seconds with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused its 224 verified December 2 timings. [Native comparisons, output checks and scope](validation/sparse-observation-multiplicities-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.2919 |
| Aioi DTL | 112/112 | 0.1046 | 0.2658 |
| Aioi DTLX | 112/112 | 0.0866 | 0.6539 |

## December 3 — Two-tile backward substitution on EPYC Genoa

All five methods completed 112/112 cases in 20 families, with zero missing, failed, partial or timed-out rows. All 560 scientific results agreed with the previous phase-aware root-report build and all 1,120 independent RF checks passed. The common ceiling was one worker and 60 wall seconds with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused its 224 verified December 2 timings. [Native comparisons, output checks and scope](validation/hardware-specific-dense-backward-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.4585 |
| Aioi DTL | 112/112 | 0.1046 | 0.4510 |
| Aioi DTLX | 112/112 | 0.0866 | 1.2157 |

## December 3 — Reusing the sequence memory allowance during the conditional-root report

All five methods completed 112/112 cases in 20 families, with zero missing, failed, partial or timed-out rows. All 560 scientific results agreed with the integrated large-family build and all 1,120 independent RF checks passed. The common ceiling was one worker and 60 wall seconds with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused its 224 verified December 2 timings. [Native comparisons, output checks and scope](validation/phase-memory-conditional-roots-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.5217 |
| Aioi DTL | 112/112 | 0.1046 | 0.4606 |
| Aioi DTLX | 112/112 | 0.0866 | 1.2573 |

## December 3 — extreme branch probabilities during fixed-tree FreeRate fitting

All five methods completed all 112 inputs across 20 families. The new executable preserved all 560 scientific records, including likelihoods, parameter estimates, tree hashes and evaluation counts. Independent verification recomputed 1,120 RF distances. The suite used one worker, a 60-second wall ceiling and up to 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. The 224 GeneRax runs reuse verified December 2 timings. Failed, missing, partial and timed-out counts were zero. [Numerical bounds, six empirical fits and validation](validation/fixed-tree-r4-numerics-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 1.0962 |
| Aioi DTL | 112/112 | 0.1046 | 1.0039 |
| Aioi DTLX | 112/112 | 0.0866 | 2.9069 |

## December 3 — DTL scoring across large SPR neighborhoods

All five methods completed 112/112 cases in 20 families, with zero missing, failed, partial or timed-out rows. All 560 scientific results agreed with the previous AVX-512 forward build and all 1,120 independent RF checks passed. The common ceiling was one worker and 60 wall seconds with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused its 224 verified December 2 timings. [Native comparisons, output checks and scope](validation/batched-spr-reconciliation-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 1.0164 |
| Aioi DTL | 112/112 | 0.1046 | 0.9464 |
| Aioi DTLX | 112/112 | 0.0866 | 2.5478 |

## December 3 — Conditional-root scoring within an explicit memory limit

All five methods completed 112/112 cases in 20 families, with zero missing, failed, partial or timed-out rows. All 560 scientific results agreed with the previous certified-row build and all 1,120 independent RF checks passed. The common ceiling was one worker and 60 wall seconds with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused its 224 verified December 2 timings. [Native comparisons, output checks and scope](validation/memory-limited-conditional-roots-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 1.0226 |
| Aioi DTL | 112/112 | 0.1046 | 1.0444 |
| Aioi DTLX | 112/112 | 0.0866 | 2.7413 |

## December 3 — large-matrix forward substitution

All five methods completed 112/112 inputs over 20 families with zero missing, failed, partial, or timed-out runs. All 560 scientific results agreed with the certified-row solver, including the objectives and returned trees, and 1,120 independent RF checks passed. Each input had one worker and a 60-second ceiling, with at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. The 224 GeneRax records reused verified December 2 timings. The size-gated implementation was exercised on Linux. [Native measurements and matrix sizes](validation/large-dense-forward-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.9352 |
| Aioi DTL | 112/112 | 0.1046 | 0.8245 |
| Aioi DTLX | 112/112 | 0.0866 | 2.4247 |

## December 3 — certified residuals on repeated-coefficient matrix rows

All five methods succeeded on 112/112 inputs from 20 families. Missing, failed, partial and timeout counts were zero. All 560 scientific records agreed with the ordered AVX build, including matching likelihoods and returned trees. The verifier checked 1,120 RF values. Matched one-worker ceilings were 60 wall seconds and up to 500,000 Aioi evaluations. All 336 Aioi rows were fresh on the shared Mac. The 224 exact GeneRax records reused December 2 timings. [Native runs, numerical bounds and failure tests](validation/certified-dense-row-residuals-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.6439 |
| Aioi DTL | 112/112 | 0.1046 | 0.5808 |
| Aioi DTLX | 112/112 | 0.0866 | 1.5681 |

## December 3 — vectorized independent dense solves

All five methods completed 112/112 inputs across 20 families. Missing, failed, partial and timeout counts were zero. The prior progress-estimator build and the new binary matched on all 560 scientific records. The verifier checked 1,120 RF distances. The common suite uses one worker, a 60-second wall ceiling and at most 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused 224 verified execution keys from December 2. Linux fixed-tree tests measured the AVX implementation on the target hardware. [Detailed measurements and accuracy checks](validation/ordered-dense-solves-20261203.md)

| Method | Complete | Mean RF | Mean wall s |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.8419 |
| Aioi DTL | 112/112 | 0.1046 | 0.8116 |
| Aioi DTLX | 112/112 | 0.0866 | 2.2974 |

## December 3 — progress estimates during repeated NNI scans

All five methods completed 112/112 inputs across 20 families. The 336 Aioi results were fresh on the shared Apple M2 Max. The 224 GeneRax timings came from verified December 2 executions. Each process used one worker and had a 60-second wall ceiling. Aioi also had a 500,000-evaluation ceiling. The combined binary reproduced the preceding source’s objectives, trees, η values, statuses, accuracy and external scores in 560/560 rows. There were zero missing, partial, failed or timed-out rows. The verifier independently checked 1,120 RF values. [Forecast validation and execution records](validation/nni-progress-eta-20261203.md)

| Method | Successful inputs | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| Aioi DL | 112/112 | 0.1336 | 0.8801 |
| Aioi DTL | 112/112 | 0.1046 | 0.8338 |
| Aioi DTLX | 112/112 | 0.0866 | 2.2351 |

## December 3 — streamed conditional-root output

All five methods completed 112/112 inputs from 20 families. Missing, partial, failed and timeout counts were zero. All 560 paired outputs agreed with the preceding dense-root build on the native objective, η, tree, status and accuracy. The verifier checked 1,120 RF values. Runs used one worker, a 60-second wall ceiling and up to 500,000 Aioi evaluations. The 336 Aioi runs were fresh on the shared Mac. GeneRax reused 224 verified December 2 executions. The separate full-report tests exercise root output across both sequence alphabets and four directional models. [Output measurements, numerical equivalence and full five-method records](validation/streamed-conditional-roots-20261203.md)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| aioi DL | 112/112 | 0.1336 | 1.4385 |
| aioi DTL | 112/112 | 0.1046 | 1.2819 |
| aioi DTLX | 112/112 | 0.0866 | 3.6326 |

## December 3 — conditional-root likelihoods from independent dense messages

All 560 fits on 112 inputs across 20 families succeeded with zero missing, partial, failed or timed-out runs. The 336 Aioi fits ran fresh on the shared M2 Max. The 224 GeneRax rows reused exact December 2 execution keys and verified output inventories. All 560 trees, objective values, η estimates and accuracy records agreed with the preceding build. Independent verification covered 1,120 RF values. Each process had one worker and a 60-second wall ceiling, with up to 500,000 evaluations for Aioi. Root support is disabled in this suite. The separate empirical all-root comparisons used a single physical Shirokane core. [Empirical pairs, all-root checks and five-method results](validation/dense-conditional-roots-20261203.md)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| aioi DL | 112/112 | 0.1336 | 1.2345 |
| aioi DTL | 112/112 | 0.1046 | 1.1361 |
| aioi DTLX | 112/112 | 0.0866 | 3.2230 |

## December 3 — empirical protein matrix cache

All 560 fits over 112 inputs and 20 families succeeded, with zero missing, partial, failed or timed-out runs. The integrated binary reproduced the previous release candidate’s tree, objective, accuracy measures and η in every row. The verifier independently checked 1,120 RF values. Each fit used one worker on the shared M2 Max and a 60-second wall ceiling, with up to 500,000 evaluations for Aioi. The 224 GeneRax fits reuse the exact December 2 output inventories and timings. All 336 Aioi fits were fresh. The standing suite uses JC DNA. The empirical LG+R4 eight-core speed measurement uses separate matched allocations. [Method records and empirical comparison](validation/empirical-matrix-cache-20261203.md)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax DTL | 112/112 | 0.0981 | 0.3050 |
| aioi DL | 112/112 | 0.1336 | 0.6872 |
| aioi DTL | 112/112 | 0.1046 | 0.6435 |
| aioi DTLX | 112/112 | 0.0866 | 1.8181 |

## December 3 — ordered parallel DTLX scoring

All 560 searches over 112 datasets and 20 families succeeded. Missing, failed, partial and timeout counts were zero. Every tree, objective and accuracy record agreed with the previous large-clade build, and the verifier checked all 1,120 RF values. The common suite uses one worker, 60 wall seconds and an Aioi ceiling of 500,000 evaluations per fit. The 224 GeneRax fits reuse verified December 2 outputs. The 336 Aioi fits ran fresh on the shared M2 Max. The separate eight-core empirical comparison exercises the new worker path. [Build and method records](validation/dtlx-spr-production-20261203.json.gz)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| Aioi DL | 112/112 | 0.1336 | 0.609 |
| Aioi DTL | 112/112 | 0.1046 | 0.534 |
| Aioi DTLX | 112/112 | 0.0866 | 1.424 |

## December 3 — large-tree clade retention

At one worker per fit, all five methods finished all 112 datasets from 20 families. Missing, failed, partial and timeout counts were zero. All 560 trees, native objectives and accuracy records matched the preceding build. The ceiling per fit was 60 wall seconds and 500,000 Aioi evaluations. The verifier checked 1,120 RF values. The 224 GeneRax results reuse December 2 inventory-verified times. All 336 Aioi fits were fresh on the shared M2 Max. [Executable fingerprints and five-method verification](validation/large-dtl-cache-20261203.json.gz)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| Aioi DL | 112/112 | 0.1336 | 0.512 |
| Aioi DTL | 112/112 | 0.1046 | 0.462 |
| Aioi DTLX | 112/112 | 0.0866 | 1.280 |

## December 3 — indexed DTL and DTLX caches

All five methods completed all 112 inputs (20 families), with zero missing, failed, partial or timed-out rows. The indexed executable reproduced every preceding tree, native objective and accuracy record. Each fit had one worker, a 60-second wall ceiling and an Aioi ceiling of 500,000 evaluations. The 336 Aioi fits ran fresh on a shared M2 Max. The 224 GeneRax fits reused verified December 2 outputs and timings. All 1,120 RF values passed independent checks. [Executable hashes and all five methods](validation/dtlx-spr-production-20261203.json.gz)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| Aioi DL | 112/112 | 0.1336 | 0.524 |
| Aioi DTL | 112/112 | 0.1046 | 0.438 |
| Aioi DTLX | 112/112 | 0.0866 | 1.203 |

## December 3 — recipient means in positive-eta DTLX

The integrated executable completed 112/112 datasets from 20 families for each of the five methods, with zero missing, failed, partial or timed-out rows. All 560 trees, objectives and accuracy records matched the previous build. The protocol used one worker per fit, a 60-second wall ceiling and at most 500,000 Aioi evaluations. The verifier checked 1,120 RF values. GeneRax reused 224 inventory-verified December 2 results. The 336 Aioi fits ran on a shared M2 Max. [Per-method results and executable fingerprints](validation/dtlx-spr-production-20261203.json.gz)

| Method | Success | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| Aioi DL | 112/112 | 0.1336 | 0.790 |
| Aioi DTL | 112/112 | 0.1046 | 0.689 |
| Aioi DTLX | 112/112 | 0.0866 | 1.972 |

## December 2 — lower worker counts for medium-tree DTL graft scoring

The executable for `276852fb` reproduced all 560 preceding trees, native objectives and accuracy records. The standing suite covers 112 datasets from 20 families at one worker, a 60-second wall ceiling and a 500,000-evaluation ceiling for Aioi. All five methods finished 112/112 fits. The verifier checked 1,120 RF values. The 224 GeneRax rows reused inventory-verified December 2 timings. The 336 Aioi runs were fresh. The macOS host ran other validations concurrently. [All five methods, executable fingerprints and verification](validation/medium-dtl-graft-workers-20261202.json.gz)

| Method | Success | Missing / failed / partial / timeout | Family-mean normalized RF | Family-mean wall, s |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0 / 0 / 0 / 0 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0 / 0 / 0 / 0 | 0.0981 | 0.305 |
| Aioi DL | 112/112 | 0 / 0 / 0 / 0 | 0.1336 | 0.734 |
| Aioi DTL | 112/112 | 0 / 0 / 0 / 0 | 0.1046 | 0.675 |
| Aioi DTLX | 112/112 | 0 / 0 / 0 / 0 | 0.0866 | 1.853 |

## December 2 — retrying interrupted SPR and root calculations

Both recovery changes reproduced all 560 prior trees, objectives and accuracy records. Each build ran 336 fresh Aioi fits and reused 224 inventory-verified December 2 GeneRax fits. Each method completed 112 inputs from 20 families with zero missing, partial, failed or timed-out runs. The one-worker suite used a 60-second wall ceiling per fit and up to 500,000 Aioi evaluations. Both verifiers checked 1,120 RF values. Family-mean wall times below were measured on an M2 Max during concurrent validation. [Engine fingerprints, both build results and fault injections](validation/search-cache-recovery-20261202.json)

| Method | Complete per build | Normalized RF | After SPR repair, s | After both repairs, s |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 | 0.305 |
| Aioi DL | 112/112 | 0.1336 | 0.406 | 0.311 |
| Aioi DTL | 112/112 | 0.1046 | 0.351 | 0.285 |
| Aioi DTLX | 112/112 | 0.0866 | 0.908 | 0.736 |


## December 2 — eight-worker medium-protein SPR

The executable with wider protein SPR batches reproduced all 560 previous trees, objectives and accuracy records on the one-worker default suite. Each method processed the same 112 inputs from 20 families under a 60-second ceiling, with up to 500,000 Aioi evaluations. All 1,120 independent RF comparisons matched. The 336 Aioi runs were fresh and 224 GeneRax runs reused inventory-verified December 2 macOS results. Each method had zero missing, partial, failed and timed-out rows. The table gives family-mean wall time during concurrent local validation. [Eight-core Shirokane results and execution fingerprints](validation/medium-protein-spr-workers-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.263 |
| aioi DTL | 112/112 | 0.1046 | 0.244 |
| aioi DTLX | 112/112 | 0.0866 | 0.614 |

## December 2 — eight-worker large-tree model fit

The selected binary reproduced all 560 previous trees, objectives and accuracy records on the one-worker default suite. Across 112 inputs from 20 families, 336 Aioi runs were fresh and 224 GeneRax runs reused inventory-verified December 2 macOS results. The 60-second wall ceiling and 500,000-evaluation Aioi ceiling yielded zero missing, failed, partial or timed-out results. All 1,120 independently computed RF values matched. These family-mean wall times were recorded during concurrent local validation. [Eight-core fixed-work comparisons and input details](validation/large-freerate-workers-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.264 |
| aioi DTL | 112/112 | 0.1046 | 0.245 |
| aioi DTLX | 112/112 | 0.0866 | 0.614 |

## December 2 — grouped protein DTL grafts and ordered DNA scoring

On the selected executable, all 336 one-worker Aioi runs reproduced their previous rooted trees, objectives and accuracy records. All 224 GeneRax runs reused exact, inventory-verified December 2 macOS results. The 112 inputs came from 20 families. Each method had a 60-second wall ceiling and Aioi had a 500,000-evaluation ceiling. All 1,120 independent RF checks passed. Missing, partial, failed and timed-out counts were zero. Times below were recorded during concurrent local validation. [Eight-core empirical results and verification records](validation/grouped-protein-dtl-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.272 |
| aioi DTL | 112/112 | 0.1046 | 0.253 |
| aioi DTLX | 112/112 | 0.0866 | 0.637 |

## December 2 — medium-tree memory and unrestricted DNA workers

All 112 inputs per method completed within a 60-second wall ceiling and a 500,000-evaluation ceiling. On macOS arm64 under concurrent local validation, 336 Aioi runs used the selected executable. The 224 GeneRax results reuse inventory-verified December 2 timings. All 560 trees, reported objectives and accuracy records matched the preceding version. The independent verifier checked 1,120 RF values. Missing, partial, failed and timed-out counts were zero. [Selected source checks and medium-tree eight-core measurements](validation/medium-freerate-memory-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.269 |
| aioi DTL | 112/112 | 0.1046 | 0.250 |
| aioi DTLX | 112/112 | 0.0866 | 0.625 |

## December 2 — deferred branch partials and DNA SPR scoring

The one-worker default search completed all 112 inputs per method at the 60-second wall and 500,000-evaluation ceilings. All 336 Aioi fits ran on the selected macOS arm64 executable during concurrent local verification. The 224 GeneRax timings reuse inventory-verified December 2 runs. All 560 trees, objectives and accuracy records matched the preceding version, and all 1,120 independent RF checks passed. Missing, partial, failed and timed-out counts were zero. [Paired times, score-stream checks and controls](validation/dna-edge-scoring-og502-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
| --- | --- | --- | --- |
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.279 |
| aioi DTL | 112/112 | 0.1046 | 0.259 |
| aioi DTLX | 112/112 | 0.0866 | 0.671 |

## December 2 — DNA DTL graft likelihoods

The registered 112-input suite used the default search and a single worker per fit. All 560 trees, objectives and RF metrics matched the 0.1.46-dev release. All 336 Aioi evaluations are fresh on the selected macOS arm64 binary under concurrent local validation. The 224 GeneRax timings reuse individually verified runs from December 2. Each method had a 60-second wall ceiling and a 500,000-evaluation ceiling. Missing, partial, failed and timeout counts were zero. The independent verifier checked 1,120 RF values. [Matched runs, complete numerical checks and wall-budget controls](validation/dtl-graft-og502-20261202.md)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.267 |
| aioi DTL | 112/112 | 0.1046 | 0.245 |
| aioi DTLX | 112/112 | 0.0866 | 0.619 |

## December 2 — 0.1.46-dev FreeRate delivery

112 inputs per method, one worker per fit. All 560 runs were fresh on macOS arm64 during concurrent local verification, with a 60-second wall ceiling and 500,000 evaluation ceiling. All 1,120 independent RF checks passed. Missing, partial, failed and timeout counts were zero. [Protocol and verification](validation/free-rate-delivery-046-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.279 |
| GeneRax DTL | 112/112 | 0.0981 | 0.305 |
| aioi DL | 112/112 | 0.1336 | 0.380 |
| aioi DTL | 112/112 | 0.1046 | 0.353 |
| aioi DTLX | 112/112 | 0.0866 | 0.920 |

## December 2 — Medium-tree unrestricted SPR and DTL residual transfer sums

The 112 registered inputs completed for every method. All 560 trees, objectives and accuracy records matched the December 2 delivery. Missing, failed, partial and timed-out counts were zero. The 224 one-worker GeneRax timings reuse verified execution keys from December 2. All 336 Aioi fits ran on the new macOS arm64 binary, with concurrent local validation, a 60-second wall ceiling and a 500,000-evaluation cap. [Protocol and independent verification](validation/free-rate-midrange-spr-transfer-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.319 |
| aioi DTL | 112/112 | 0.1046 | 0.297 |
| aioi DTLX | 112/112 | 0.0866 | 0.738 |

## December 2 — Four-core FreeRate fitting on large native trees

The 112 registered inputs completed for every method. All 560 trees, objectives and accuracy records matched the December 2 delivery. Missing, failed, partial and timed-out counts were zero. The 224 one-worker GeneRax timings reuse verified execution keys from December 2. All 336 Aioi fits ran on the new macOS arm64 binary, with concurrent local validation, a 60-second wall ceiling and a 500,000-evaluation cap. [Protocol and independent verification](validation/free-rate-large-model-workers-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.293 |
| aioi DTL | 112/112 | 0.1046 | 0.270 |
| aioi DTLX | 112/112 | 0.0866 | 0.676 |

## December 2 — Verified adaptive SPR batches and practical termination

The 112 registered inputs completed for every method. All 560 trees, objectives and accuracy records matched the December 2 delivery. Missing, failed, partial and timed-out counts were zero. The 224 one-worker GeneRax timings reuse verified execution keys from December 2. All 336 Aioi fits ran on the new macOS arm64 binary, with concurrent local validation, a 60-second wall ceiling and a 500,000-evaluation cap. [Protocol and independent verification](validation/free-rate-adaptive-spr-stop-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.316 |
| aioi DTL | 112/112 | 0.1046 | 0.291 |
| aioi DTLX | 112/112 | 0.0866 | 0.732 |

## December 2 — Vectorized SPR and compact NNI workspace

The 112 registered inputs completed for every method. All 560 trees, objectives and accuracy records matched the December 2 delivery. Missing, failed, partial and timed-out counts were zero. The 224 one-worker GeneRax timings reuse verified execution keys from December 2. All 336 Aioi fits ran on the new macOS arm64 binary, with concurrent local validation, a 60-second wall ceiling and a 500,000-evaluation cap. [Protocol and independent verification](validation/free-rate-avx-grafts-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.352 |
| aioi DTL | 112/112 | 0.1046 | 0.305 |
| aioi DTLX | 112/112 | 0.0866 | 0.784 |

## December 2 — Pattern sharing during model fitting and large NNI scans

The 112 registered inputs completed for every method. All 560 trees, objectives and accuracy records matched the December 2 delivery. Missing, failed, partial and timed-out counts were zero. The 224 one-worker GeneRax timings reuse verified execution keys from December 2. All 336 Aioi fits ran on the new macOS arm64 binary, with concurrent local validation, a 60-second wall ceiling and a 500,000-evaluation cap. [Protocol and independent verification](validation/free-rate-pattern-classes-20261202.json)

| Method | Complete | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.354 |
| aioi DTL | 112/112 | 0.1046 | 0.294 |
| aioi DTLX | 112/112 | 0.0866 | 0.755 |

## December 2 — SPR workers and adaptive fitting

All five methods completed 112/112 inputs with zero missing, failed, partial or timed-out rows. The 560 objectives, trees and accuracy records matched the pushed build. The 224 GeneRax rows reuse exact execution keys measured on December 2, and all 336 Aioi rows were fresh. The one-worker regression used a 60-second wall ceiling and a 500,000-evaluation cap for Aioi, with concurrent validation on the host. [Per-method records and 1,120 independent RF checks](validation/free-rate-spr-workers-20261202.json)

| Method | Completed | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.351 |
| aioi DTL | 112/112 | 0.1046 | 0.332 |
| aioi DTLX | 112/112 | 0.0866 | 0.852 |

## December 2 — bounded candidate scoring and AVX

All 112 registered inputs completed for each method, with zero missing, failures, partials or timeouts. All 560 trees, objectives and accuracy measurements matched the pushed binary. The December 2 one-thread GeneRax timings were reused under their exact execution keys. All Aioi timings were measured again, with other work running on the host. Each command had a 60-second ceiling and Aioi had a 500,000-evaluation cap. [Recorded conditions and 1,120 independent RF checks](validation/free-rate-bounded-candidates-20261202.json)

| Method | Completed | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.607 |
| aioi DTL | 112/112 | 0.1046 | 0.504 |
| aioi DTLX | 112/112 | 0.0866 | 1.395 |

## December 2 — shared SPR scoring

All five methods completed 112/112 registered inputs. All 560 trees, reported objectives and accuracy metrics matched the December 2 delivery. The same-day 224 GeneRax runs were reused and all 336 Aioi runs were measured on the new binary. Missing, failed, partial and timeout counts were all zero. The one-worker, 60-second wall ceilings and the 500,000 Aioi evaluation limit were unchanged. Other local validation work overlapped this correctness run. [Full counts, timing conditions and independent verification](validation/free-rate-spr-midpoint-20261202.json)

| Method | Success | Normalized RF | Family-mean wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.848 |
| aioi DTL | 112/112 | 0.1046 | 0.742 |
| aioi DTLX | 112/112 | 0.0866 | 1.962 |
## 2026-12-02 — input provenance in 0.1.45-dev

The registered 112-input, 20-family suite ran each method once per input with a single worker, a 60-second wall ceiling and a 500,000-evaluation ceiling for aioi. These are shared wall limits. Actual elapsed time and evaluation counts depend on the method. Other delivery checks ran on the same workstation.

| Method | Success / scheduled | Partial | Failed | Timeout | Missing | Family-mean wall (s) | Family-mean normalized RF |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0 | 0 | 0 | 0 | 0.2336 | 0.1300 |
| GeneRax DTL | 112/112 | 0 | 0 | 0 | 0 | 0.2340 | 0.0981 |
| aioi DL | 112/112 | 0 | 0 | 0 | 0 | 0.3037 | 0.1336 |
| aioi DTL | 112/112 | 0 | 0 | 0 | 0 | 0.2885 | 0.1046 |
| aioi DTLX | 112/112 | 0 | 0 | 0 | 0 | 0.6969 | 0.0866 |

The audit verified 1,120 RF distances with 0 reused runs. Relative to 0.1.44-dev, 560/560 paired successful runs produced byte-identical trees and 560/560 reproduced every recorded tree metric and eta. [Verification record](validation/input-provenance-045-20261202/summary.json) · [Per-run results](validation/input-provenance-045-20261202/five-results.csv.gz).

## 2026-12-02 — rate and history contracts in 0.1.44-dev

The registered 112-input, 20-family suite ran all five methods serially, with one worker and one fresh measurement per input and method. The common wall limit was 60 seconds and aioi's evaluation ceiling was 500,000. Actual time and evaluations can differ across methods. The macOS sanitizer suite was also running at the start of this panel.

| Method | Success / scheduled | Partial | Failed | Timeout | Missing | Family-mean wall (s) | Family-mean normalized RF |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0 | 0 | 0 | 0 | 0.2767 | 0.1300 |
| GeneRax DTL | 112/112 | 0 | 0 | 0 | 0 | 0.2813 | 0.0981 |
| aioi DL | 112/112 | 0 | 0 | 0 | 0 | 0.3382 | 0.1336 |
| aioi DTL | 112/112 | 0 | 0 | 0 | 0 | 0.3230 | 0.1046 |
| aioi DTLX | 112/112 | 0 | 0 | 0 | 0 | 0.8055 | 0.0866 |

All 560 runs succeeded with fresh measurements. The independent audit verified 1,120 RF distances. All 560 output trees matched the preceding 0.1.43-dev run byte for byte. Every recorded tree metric and eta value also matched. [Audit and engine checks](validation/rate-state-044-20261202/summary.json) · [Per-run results](validation/rate-state-044-20261202/five-results.csv.gz).

## 2026-12-02 — 0.1.43-dev output publication

The registered 112-input, 20-family panel ran serially with one worker and one fresh observation per input and method. Each process had a 60-second wall ceiling. aioi had a 500,000-evaluation ceiling. Actual time and evaluation counts can differ between methods.

| Method | Success / planned | Partial | Failed | Timeout | Missing | Family-mean wall (s) | Family-mean normalized RF |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0 | 0 | 0 | 0 | 0.3452 | 0.1300 |
| GeneRax DTL | 112/112 | 0 | 0 | 0 | 0 | 0.3739 | 0.0981 |
| aioi DL | 112/112 | 0 | 0 | 0 | 0 | 0.8442 | 0.1336 |
| aioi DTL | 112/112 | 0 | 0 | 0 | 0 | 0.8385 | 0.1046 |
| aioi DTLX | 112/112 | 0 | 0 | 0 | 0 | 2.3313 | 0.0866 |

Across all 560 slots, 560 success, 0 partial, 0 failed, 0 timeout, 0 missing, 0 unavailable, 0 late-output, 0 cache-error, 0 output-error. Reused runs 0. [Independent checks and engine hashes](validation/output-publication-20261202/summary.json) · [All measurement rows](validation/output-publication-20261202/five-results.csv.gz).

## December 2 — 0.1.43-dev delivery

All 560 runs were measured afresh on December 2 on the 112 registered JC inputs from 20 families. Each command had one worker and a 60-second wall ceiling, with a 500,000-evaluation Aioi cap. There were zero missing, failed, partial or timed-out rows. The table gives family-weighted means. Concurrent local delivery checks can affect wall times. [Five-method verification and original 502-copy endpoints](validation/free-rate-delivery-043-20261202.json)

| Method | Success | Normalized RF | Wall seconds |
|---|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.179 |
| GeneRax DTL | 112/112 | 0.0981 | 0.186 |
| aioi DL | 112/112 | 0.1336 | 0.261 |
| aioi DTL | 112/112 | 0.1046 | 0.241 |
| aioi DTLX | 112/112 | 0.0866 | 0.609 |

## November 29 — opt-in screening for sequence-based starts

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered JC inputs at a common 60-second end-to-end ceiling. Family-mean wall times were 0.185, 0.192, 0.335, 0.307 and 0.767 seconds. The 336 native fits were measured on November 29. The 224 GeneRax rows reused October 13 measurements on the same host with all execution keys and inventories verified. All 560 outputs matched the preceding build on scores, trees, estimated model parameters and counted work. Missing, failed, partial and timed-out counts were zero. The opt-in policy was measured in a separate empirical probe. [Verification and scope](validation/sequence-seed-screening-20261129.json)

## November 27 — opt-in SPR expansion at a stall

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered JC inputs under the common 60-second end-to-end ceiling. Family-mean wall times were 0.185, 0.192, 0.346, 0.325 and 0.814 seconds. The 336 native rows ran fresh. The 224 GeneRax rows reused October 13 measurements on the same host with exact keys and verified inventories. All 560 rows matched the preceding build on scores, trees, model estimates and counted search work. Missing, failed, partial and timed-out counts were zero. The new option is exercised by a separate FreeRate integration test and empirical protocol. [Audit and empirical readout](validation/staged-spr-fallback-20261127.json)

## November 27 — cached BEAGLE subtree scale totals

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered JC inputs at the common 60-second end-to-end ceiling. Family-mean wall times were 0.185, 0.192, 0.297, 0.272 and 0.691 seconds. The 336 native fits were measured on November 27. The 224 GeneRax fits reused exact execution keys and verified inventories of October 13 measurements on the same host. All 560 rows matched the preceding binary in trees, scores, model estimates and counted search work. Missing, failed, partial and timed-out counts were zero. The empirical FreeRate timings use a separate fixed-evaluation protocol. [Paired timings, scope and audit](validation/beagle-subtree-scales-20261127.json)

## November 24 — optional batches of disjoint SPR moves

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered JC inputs at the common 60-second ceiling. Family-mean elapsed times were 0.195, 0.202, 0.342, 0.323 and 0.796 seconds. All 560 rows matched the preceding comparison on trees, scores, estimates and counted work. The 336 aioi rows ran fresh, and the 224 reused GeneRax rows matched same-host November 24 execution keys and verified file inventories. There were zero missing, failed, partial or timed-out rows. The opt-in FreeRate comparisons used a separate empirical control. [Audit and wall-limited FreeRate comparisons](validation/upstream-performance-20261124/spr-batch.json)

## November 24 — optional NNI branch fits before batching

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each returned 112/112 successful JC fits under the 60-second ceiling. Their family-mean elapsed times were 0.195, 0.202, 0.340, 0.312, 0.786 seconds. Trees, scores, estimates and work matched the previous suite in all 560 rows. The 336 aioi runs were fresh and the 224 reused GeneRax file inventories matched exact keys from November 24 on the same host. Missing, failed, partial and timed-out counts were zero. [All records and separate FreeRate opt-in controls](validation/upstream-performance-20261124/nni-prefit.json)

## November 24 — paired four-category DNA branch calculations

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered inputs at a common 60-second ceiling. Their family-mean elapsed times were 0.195, 0.202, 0.354, 0.316, 0.824 seconds. All 560 rows matched the previous binary in trees, scores, model estimates and counted work. The 336 aioi results ran fresh. The 224 GeneRax rows reused exact keys and verified inventories from the same host on November 24. Missing, failed, partial and timed-out counts were all zero. The four-category GTR+R4 controls are recorded separately in the same receipt. [Standing audit and model-specific measurements](validation/upstream-performance-20261124/branch-packets.json)

## November 24 — optional staged SPR search

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered JC inputs at the existing 60-second ceiling. Family-mean elapsed seconds were 0.195, 0.202, 0.341, 0.313, 0.800, respectively. Trees, scores, estimates and work matched the preceding comparison in all 560 rows. The 336 aioi rows were fresh and the 224 same-host November 24 GeneRax timings had exact keys and verified file inventories. There were no missing, failed, partial or timeout rows. The opt-in search was tested separately on full GTR+R4 and LG+R4 empirical alignments. [Audit and empirical controls](validation/upstream-performance-20261124/staged-spr.json)

## November 24 — default NNI batching for FreeRate ML SPR

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered inputs at the existing 60-second end-to-end wall ceiling. Family-mean elapsed seconds were 0.195, 0.202, 0.348, 0.313, 0.846, respectively. All 560 rows matched the previous build on trees, scores, model estimates and counted work. The 336 aioi runs were fresh. The 224 GeneRax runs reuse exact same-host November 24 execution keys with verified file inventories. There were zero missing, partial, failed or timed-out rows. The registered suite uses JC and leaves batching disabled. Four matched-evaluation empirical FreeRate runs test the enabled default. [Run counts, matched outputs and independent audit](validation/streamed-spr-20261124/nni-batching-default.json)

## November 24 — optional monotonic search deadline

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX completed 112/112 registered inputs each under the existing 60-second comparison ceiling. Family-mean elapsed seconds were 0.195, 0.202, 0.357, 0.319, 0.905. All 560 rows matched the prior executable on trees, scores, model estimates and counted work. The 336 aioi rows ran fresh and 224 November 24 GeneRax rows were reused after inventory verification. Missing, partial, failed and timed-out counts were all zero. [Default per-method audit and separately timed field controls](validation/streamed-spr-20261124/wall-budget.json)

## November 24 — four-category log scaling

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 cases under the 60-second wall ceiling. The respective family-mean elapsed seconds were 0.195, 0.202, 0.352, 0.336, 0.807. All 560 verified inventories matched the parent on scores, estimates, topology and counted work. The 336 aioi rows ran fresh and the 224 GeneRax rows reused verified November 24 results on the same machine. There were no missing, partial, failed or timed-out cases. [Accuracy metrics, per-build measurements and audit](validation/streamed-spr-20261124/arm-log-scaling.json)

## November 24 — executable with optional grouped NNI moves

Under the default search with a 60-second wall ceiling, GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs. Family-mean elapsed seconds were 0.195, 0.202, 0.340, 0.305, 0.781, respectively. All 560 rows matched the previous executable on tree, scores, estimates and counted work, with 336 fresh aioi runs and 224 verified same-host November 24 GeneRax runs. There were no missing, partial, failed or timed-out rows. Separate opt-in controls covered empirical sequence-only and DTL objectives. [Standing audit and experimental arm results](validation/streamed-spr-20261124/nni-batching.json)

## November 24 — compact protein state/partial projections

For GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX, all five arms completed 112/112 registered inputs under the 60-second wall ceiling. Family-mean wall seconds were 0.195, 0.202, 0.346, 0.324, 0.802, respectively. The verifier checked all 560 inventories, including 336 new aioi rows and 224 exact same-host November 24 GeneRax records. All 560 matched the parent on the scored results, topology, model and counted work. Zero missing, partial, failed or timed-out rows. [Individual controls and per-method metrics](validation/streamed-spr-20261124/compact-arm-protein.json)

## November 24 — fixed-objective termination

At the 60-second wall ceiling, each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX completed 112/112 registered inputs. Their family-mean elapsed seconds were 0.195, 0.202, 0.294, 0.271, 0.682, respectively. The audit verified 560/560 inventories, including 336 fresh aioi runs and 224 exact GeneRax records from November 24. Topologies, scores and model estimates matched for all 560 rows. All recorded scientific and search-work fields matched for 560 rows. There were zero missing, partial, failed or timed-out rows. [Work-count changes, accuracy metrics and timing](validation/streamed-spr-20261124/fixed-plateau.json)

## November 24 — exact unrestricted SPR counts

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs under the 60-second wall ceiling. Family-mean elapsed seconds were 0.195, 0.202, 0.374, 0.329, 0.873, respectively. All 560 rows matched the preceding build on scores, trees, estimates and counted work. The 336 aioi rows ran fresh and the 224 GeneRax rows reused exact verified November 24 records. There were zero missing, partial, failed or timed-out rows. [Metrics, denominators and independent verifier](validation/streamed-spr-20261124/spr-count.json)

## November 24 — unique rooted SPR enumeration and compact candidate storage

At the 60-second wall ceiling, GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered inputs. Family-mean elapsed seconds were 0.195, 0.202, 0.340, 0.314, 0.806, respectively. The audit verified all 560 output inventories. The 336 fresh aioi runs and 224 same-day GeneRax runs reused from the arm64 kernel benchmark matched the parent on scores, trees, estimates and counted search work. No rows were partial, failed, timed out or missing. [Per-method comparison and exact enumeration checks](validation/streamed-spr-20261124/spr-neighborhood.json)

## November 24 — cached reconciliation subtrees for medium species trees

Under the 60-second wall ceiling, GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 cases. Family-mean elapsed seconds were 0.195, 0.202, 0.371, 0.342, 0.834, respectively. All 560 inventories were verified, including 336 newly measured aioi runs and 224 same-host GeneRax runs reused from November 24. All scientific fields and work counts matched the parent build. There were zero partial, failed, timed-out or missing cases. [Status, per-method accuracy and audit](validation/streamed-spr-20261124/medium-family-frontier.json)

## November 24 — eight-pattern protein partials

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 default JC inputs with a 60-second wall ceiling. Family-mean elapsed seconds were 0.195, 0.202, 0.371, 0.335, 0.873, respectively. All 560 output inventories passed. Trees, model coefficients, scores and work counts matched the preceding build. All 336 native runs were fresh. The 224 GeneRax timings were reused from the same-day, same-host arm64 kernel suite. Zero rows were partial, failed, timed out or missing. [Per-method scores and recorded scope](validation/streamed-spr-20261124/protein-tiles.json)

## November 24 — unrooted comparison for optional starts

At the shared 60-second wall ceiling, GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each returned 112/112 successes. Family-mean elapsed seconds in method order were 0.195, 0.202, 0.315, 0.290, 0.732. The verifier checked 560 inventories. The 336 aioi results were remeasured, and 224 GeneRax timings came from the same-host November 24 arm64 kernel run. No rows were partial, failed, timed out or missing. All 560 trees, model coefficients, scores and work counts matched the preceding build. [Per-method metrics and audit](validation/streamed-spr-20261124/topology-key.json)

## November 24 — medium species-tree solver

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 inputs under the 60-second wall ceiling. The audited run reused 224 same-day GeneRax measurements from the arm64 protein kernel suite and measured all 336 aioi rows anew. There were zero partial, failed, timed-out or missing rows. Family-mean elapsed seconds were 0.195, 0.202, 0.272, 0.251 and 0.637, respectively. Trees, work and objectives matched their parent. Nine rows had small numeric changes in fitted coefficients or score components (largest 5.65e-11). [Per-method metrics and scientific comparisons](validation/streamed-spr-20261124/medium-species-solves.json)

## November 24 — arm64 20-state partial likelihood update

The Apple Release executable completed the default suite. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 inputs at the common 60-second wall ceiling. All 560 runs were fresh, with zero partial, failed, missing or timed-out rows. Family-mean elapsed seconds in that order were 0.195, 0.202, 0.275, 0.291 and 0.913. This suite uses JC DNA. Protein performance was measured separately on the empirical SPR workload. [Per-method scores and verified execution inventory](validation/streamed-spr-20261124/arm64-kernel.json)

## November 23 — LG child-projection and adaptive rate-step prototypes

Each Apple Release prototype completed a separate fresh 560-run suite at the common 60-second wall ceiling. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 inputs in each suite. Both verifiers checked the 560 inventories. Scientific fields and counted evaluations matched the production parent in each comparison, with zero reused timings, partials, failures, timeouts or missing rows. The rate study's default suite used the stock rate policy; the separately registered 10,000-tip experiments exercised the proposed schedule. [LG projection suite](validation/r4-score-trajectories-20261123/protein-child-projection-pilot.json.gz) [Recipient-rate suite](validation/r4-score-trajectories-20261123/parallel-recipient-pilot.json.gz)

## November 23 — adopted category-parallel Release on Apple arm64

The production binary completed the full default suite. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each succeeded on 112/112 inputs at the registered 60-second wall ceiling, with zero partials, failures, timeouts, missing or reused runs. Family-mean whole wall times in method order were 0.4902, 0.5110, 0.4694, 0.4780 and 1.4246 seconds. All 560 inventories, objective, scientific fields, tree metrics and counted work matched the Apple reference. The one-worker default suite and the separately enrolled four-worker 10,000-tip studies have independent budgets. [Full verified suite, commands and resources](validation/r4-score-trajectories-20261123/category-production-apple-standing.json.gz)

## November 23 — production parallel FreeRate checkout, GNU arm64

Each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX completed 112/112 inputs at the registered 60-second wall ceiling. All 560 runs were fresh, with zero partial, failed, timed-out or missing rows. Family-mean wall seconds in that order were 1.180, 1.158, 0.430, 1.153 and 6.449. Output inventories, independently recomputed RF, estimates, objective, returned tree and counted work matched the reference scientifically. This one-worker JC regression suite and the four-worker 10,000-tip FreeRate experiments exercise different model and concurrency settings. [Protocol, status counts, executable fingerprints and all receipts](validation/r4-score-trajectories-20261123/category-checked-gnu.json.gz)

## November 23 — Graft-adjacent branch-order prototype

The experimental executable completed all 112 datasets for each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX under the standard 60-second wall ceiling. All 560 runs were fresh. The verifier checked every inventory, process peak RSS, command contract and independently computed tree metric. The fixed suite matched the reference on scientific results and counted work. A separate one-worker 10,000-tip comparison activated the experimental branch-order policies. [Registered suite, resource and score receipts, and 10,000-tip trials](validation/r4-score-trajectories-20261123/graft-first-ordinary.json.gz)

## November 23 — GNU arm64 four-worker FreeRate qualification

The category-parallel prototype completed all 560 fresh standard runs. The suite uses its registered default thread count and a common 60-second wall ceiling. All 112 pairs per method matched the preceding qualified GNU checkout in scientific output and counted work. The table uses the suite’s family averages on 112 common datasets. The separate 10,000-tip inference comparison explicitly requests four threads.

| Method | Success | Normalized unrooted RF | Mean wall seconds | Mean peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 1.00 | 12.8 |
| GeneRax DTL | 112/112 | 0.0939 | 1.00 | 12.9 |
| aioi DL | 112/112 | 0.1336 | 0.37 | 8.4 |
| aioi DTL | 112/112 | 0.1046 | 1.05 | 8.4 |
| aioi DTLX | 112/112 | 0.0866 | 5.97 | 9.5 |

[All 560 inventories, timing conditions and ordinary-search comparisons](validation/r4-score-trajectories-20261123/category-ordinary-wall.json.gz)

## November 23 — macOS repeat of the short-pattern checkout

The Apple-only short-pattern checkout a0f91e4b completed 558 of 560 fresh runs on the shared host under the common 60-second wall ceiling. GeneRax DL, GeneRax DTL, aioi DL and aioi DTL each completed 112/112. aioi DTLX completed 110/112 and timed out on both dtlx-03-eta0-n500 and dtlx-03-eta0.15-n500. All 558 completed outputs matched the earlier source-equivalent suite on measured scientific fields, including tree and counted work. A fresh diagnostic reran all five methods on both affected datasets at the same ceiling. GeneRax DL/DTL and aioi DTL each completed 2/2, aioi DL completed 1/2, and aioi DTLX completed 0/2. All seven completed outputs matched. Both original timeouts and the three diagnostic timeouts remain in the archive. [Original 560 rows, ten diagnostic runs and audited inventories](validation/r4-score-trajectories-20261123/short-pattern-cpu-targets.json.gz)

## November 23 — Linux arm64 qualification for 16–63-pattern model fits

On GNU/Linux arm64, all 112 inputs from the 20-family standing JC suite succeeded for each method in both builds. All 1,120 processes ran fresh on November 23. The table gives per-method successes (parent/candidate), family-weighted mean normalized unrooted RF, elapsed seconds and peak MiB. Each single-worker command had the same 60-second wall ceiling and one repetition. All per-input tree hashes, scientific outcomes, estimated parameters and native evaluation counts matched within Linux. No matched-build runs were partial, missing, failed or timed out.

| Method | Successes, parent/candidate | Normalized RF | Mean wall s, parent → candidate | Mean peak MiB, parent → candidate |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.12999 | 0.841 → 0.866 | 12.84 → 12.84 |
| GeneRax DTL | 112/112 | 0.09390 | 0.858 → 0.887 | 12.87 → 12.87 |
| aioi DL | 112/112 | 0.13355 | 0.332 → 0.344 | 8.32 → 8.33 |
| aioi DTL | 112/112 | 0.10458 | 0.910 → 0.943 | 8.33 → 8.36 |
| aioi DTLX | 112/112 | 0.08661 | 5.259 → 5.389 | 9.46 → 9.48 |

Two initial candidate configurations are archived separately. The MPI-enabled GeneRax returned 224 output-contract errors. The non-MPI Release build failed on all 224 external runs. Each diagnostic suite had 336 successful aioi runs. The matched comparison used the serial GeneRax 2.1.3 build with its assertions enabled and project optimization flags. The 10,000-tip GTR/LG timings use distinct alignments and evaluation caps. [All four Linux suites, independent audits and ten-thousand-tip results](validation/r4-score-trajectories-20261123/short-pattern-gnu-qualification.json.gz)

## November 23 — Compact model fitting on short 10,000-tip alignments

All five methods completed 112/112 registered inputs with one worker and a 60-second common wall ceiling. Family-weighted mean wall seconds were 2.835 for GeneRax DL, 2.819 for GeneRax DTL, 2.028 for aioi DL, 1.990 for aioi DTL and 6.209 for aioi DTLX. All 560 processes ran fresh on November 23. There were zero partial, failed, missing or timed-out rows. The trees, scientific fields and counted evaluations matched the common reference in all 560 rows. The shared-host JC suite provides regression coverage. The GTR/LG performance measurements used separate 10,000-tip inputs. [Run keys, inventories, status by method and 10,000-tip score checks](validation/r4-score-trajectories-20261123/short-pattern-ordinary.json.gz)

## November 23 — Three search and model-fitting studies

All three executables completed 112 inputs in each of five methods on November 23, for 1,680 newly measured fits across 20 families. The table shows equal-family mean wall seconds under the common 60-second ceiling on the shared Apple arm64 host. Every tree, scientific outcome and native evaluation count matched the reference. Each method had zero missing, failed, partial or timed-out rows. The default JC suite and the separate 10,000-tip GTR/LG experiments have different models and budgets. [All three protocols, exact keys, output inventories and timings](validation/r4-score-trajectories-20261123/terminal-search-standing.json.gz)

| Executable | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| Terminal GTR direction after early moves | 2.644 | 2.553 | 1.942 | 1.996 | 6.262 |
| Branch selection around grafts | 2.507 | 2.434 | 1.924 | 2.134 | 6.330 |
| Spending the remaining model budget | 2.809 | 2.737 | 2.057 | 2.120 | 6.948 |

## November 23 — Reusing DNA child-class projections in the working checkout

The release executable completed 560 fresh runs on 112 inputs across 20 equally weighted families. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each returned 112 successes with zero failures, timeouts, partial or missing results. Their family-mean wall times were 2.833, 2.619, 2.377, 2.381 and 7.411 seconds, respectively, with one worker and a common 60-second wall ceiling. All scientific fields, trees and native evaluation counts matched the reference. This JC regression suite and the separate 10,000-tip GTR speed measurements ran on a shared Apple arm64 host. [Executables, run keys, output inventory and times for all five methods](validation/r4-score-trajectories-20261123/checkout-dna-class-standing.json.gz)

## November 23 — A terminal FreeRate update with conditional weights

On 112 inputs across 20 families, all five methods completed every input on November 23. All 560 runs were fresh. Trees, scores, metrics and native evaluation counts matched the reference. With a common 60-second wall ceiling and one worker, the family-mean wall times in seconds were 1.721 (GeneRax DL), 1.839 (GeneRax DTL), 1.142 (aioi DL), 1.214 (aioi DTL) and 3.602 (aioi DTLX). There were zero missing, partial, failed or timed-out rows. The default suite uses JC. The 10,000-tip R4 panel uses separate time or evaluation ceilings. [Verified five-method inventory and timing](validation/r4-score-trajectories-20261123/reserved-profiled-standing.json.gz)

## November 23 — Early SPR counts, repeated reconciliation solves and a donor FreeRate mixture

Each study executable completed the same 112 inputs with each method and a 60-second wall ceiling on shared Apple arm64. All 1,680 rows were newly measured on November 23. The table gives family-mean wall seconds across 20 equally weighted families. Every tree, objective, accuracy measure, fitted parameter and native evaluation count matched the reference. Every method returned 112 complete results per executable, with zero missing, partial, failed or timed-out rows. The differently sized 10,000-tip trials have their own caps and denominators. [Command and cache keys, all fit timings and five-method inventory checks](validation/r4-score-trajectories-20261123/early-groups-solves-mixtures-standing.json.gz)

| Study executable | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| Adaptive number of early SPR groups | 2.774 | 2.547 | 1.835 | 2.012 | 6.187 |
| Repeated internal reconciliation solves, current checkout | 2.761 | 2.469 | 2.019 | 1.993 | 5.947 |
| FreeRate mixture from an independent family | 2.615 | 2.579 | 1.812 | 1.916 | 5.823 |

## November 23 — Initial model fitting and subtree pattern indexing

On shared Apple arm64, each of four executables completed all 112 JC inputs per method and all five methods, across 20 families. Each row gives family-mean wall seconds. All 2,240 runs were fresh, with zero missing, partial, failed or timed-out rows. Scientific outputs and native evaluation counts matched the reference for every input. The suite used one worker, a common 60-second wall ceiling and nominal radius five. Aioi also had 500,000 evaluations and 100 rounds. The separate 10,000-tip studies exercise the new models and kernels. [Four protocols, exact execution keys, output audits and timings](validation/r4-score-trajectories-20261123/pattern-and-model-standing.json.gz)

| Study executable | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| FreeRate update after initial spread screening | 2.487 | 2.249 | 1.576 | 1.699 | 5.170 |
| Capped initial model fit | 2.848 | 2.649 | 1.743 | 1.908 | 5.797 |
| First pattern class lookup | 2.584 | 2.465 | 1.586 | 1.806 | 5.333 |
| Wider and sparse child-pair tables | 2.570 | 2.480 | 1.674 | 1.843 | 5.295 |

## November 23 — Repeated columns in internal reconciliation verification

On the common 112 JC inputs and 20 equally weighted families, GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX all completed 112/112. Family-mean elapsed times in that order were 0.2019, 0.2095, 1.2922, 1.4102 and 4.1303 seconds. The 336 native runs were fresh and the 224 GeneRax timings came from verified November 22 execution keys on the same host. Each run had one worker, SPR radius five and a common 60-second wall ceiling. Aioi also had 500,000 evaluations and 100 rounds. The audit verified all 560 inventories, with matching scientific fields and native counts and zero missing, partial, failed or timed-out rows. The separate 10,000-tip suite includes two positive-X timeouts. [Both comparisons and measured execution records](validation/r4-score-trajectories-20261123/internal-reconciliation-solves.json.gz)

## November 23 — Platform dispatch, protein transition matrices and terminal model interpolation

Each of three executables completed the 112 registered inputs for each of five methods, under the same 60-second wall ceiling. All 1,680 fits ran fresh on shared Apple arm64 on November 23. The table shows family-mean elapsed seconds over 20 equally weighted families. The three audits verified every output inventory and all 336 native budget traces per suite. Fitted scientific fields and evaluation counts matched the reference on 560/560 rows for each executable, with zero partial, failed, missing or timed-out rows. This suite uses default settings. The separately registered 10,000-tip studies exercise the experimental paths and search budgets. [Three protocols, per-method resources, execution keys and audits](validation/r4-score-trajectories-20261123/three-optimizer-standing.json.gz)

| Study executable | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| Apple-arm64 DNA class projection | 2.121 | 2.222 | 1.377 | 1.436 | 4.335 |
| Protein branch transition-matrix cache | 2.042 | 2.046 | 1.395 | 1.400 | 4.412 |
| Interpolated terminal FreeRate steps | 2.114 | 2.071 | 1.416 | 1.416 | 4.289 |

## November 23 — Protein transition arithmetic and terminal workspace controls

Both study executables completed all 112 inputs for each of five methods under the common 60-second wall ceiling, with 20 families weighted equally. All 1,120 measurements were fresh on shared Apple arm64 on November 23. Both independent audits matched the reference scientific fields and evaluation counts across all 560 rows. Each run had zero failed, partial, missing or timed-out records. The table gives family-mean elapsed seconds. The 10,000-tip measurements used separate inputs and limits. [Protocols, execution keys, provenance, resource use and audits](validation/r4-score-trajectories-20261123/protein-kernel-controls.json.gz)

| Study binary, default configuration | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| Protein transition arithmetic | 2.267 | 2.211 | 1.420 | 1.525 | 4.481 |
| Terminal workspace handoff | 2.156 | 2.170 | 1.476 | 1.555 | 4.832 |

## November 23 — Fixed-tree class projection and terminal model studies

Each study executable completed 112/112 inputs for every method under the standing 60-second wall ceiling. All 1,120 fits ran on November 23 on shared Apple arm64. Each of the two independent audits verified all 560 output inventories, including 336 native budget and trace records. Every fitted scientific field and evaluation count matched the control. Neither study had missing, partial, failed or timed-out records. The table gives family-mean elapsed seconds in these shared-host runs. The 10,000-tip fixed-work and search-CPU comparisons have separate conditions. [Fingerprints, execution keys, all five methods and both audits](validation/r4-score-trajectories-20261123/fixed-model-projection-selectivity.json.gz)

| Study binary, default configuration | GeneRax DL | GeneRax DTL | aioi DL | aioi DTL | aioi DTLX |
|---|---:|---:|---:|---:|---:|
| Always-on fixed-tree DNA class projection | 2.341 | 2.173 | 1.506 | 1.620 | 4.779 |
| Checkout topology with experimental adaptive terminal fit available | 2.257 | 2.165 | 1.569 | 1.586 | 5.195 |

Both experimental terminal-R4 executables completed all 560 rows of the common five-method suite, with 112 successes per method and no missing, failed, partial or timed-out fit. The 60-second wall ceiling and registered 112 small inputs were unchanged. In method order GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX, the rate-only build had family-mean wall times of 0.202, 0.209, 1.436, 1.451 and 4.355 seconds. Its 224 GeneRax rows reused verified November 22 executions; the 336 native rows were fresh November 23. The conditional-weight build ran all 560 rows fresh on shared Apple arm64 on November 23, with means of 1.720, 1.839, 1.142, 1.214 and 3.602 seconds. All scientific fields and counters matched the reference within each suite. Initial cache contention in the rate-only run was resolved before the verified inventory. The dedicated 10,000-tip experiments exercise the optional model updates. [Per-execution keys, resource summaries, provenance and audits](validation/r4-score-trajectories-20261123/terminal-refit-standing.json.gz)

The adopted DNA branch-projection Release build completed the full registered 112-input suite on November 23. All 560 fits were freshly executed on the shared Apple arm64 system at the common 60-second wall ceiling. Family-mean wall seconds were GeneRax DL 1.736, GeneRax DTL 1.708, aioi DL 1.323, aioi DTL 1.385 and aioi DTLX 4.085. Each method recorded 112 successes, with zero partials, failures, timeouts or missing results. The audit verified all 560 output inventories. RF, parameters, objective and counted evaluations matched the release control. The 10,000-tip GTR/LG comparisons used separate explicit evaluation or CPU budgets. [Fresh five-method audit, protocol fingerprint and calibration](validation/r4-score-trajectories-20261123/checkout-sibling-projection.json.gz)

The frozen macOS DNA branch-projection candidate on the repeated-leaf integration parent completed all 112 datasets per method. GeneRax DL and DTL reused 224 verified November 22 timings. All 336 aioi DL, DTL and DTLX timings were fresh on November 23. Family-mean wall seconds in method order were 0.202, 0.209, 1.388, 1.435 and 4.288. All 560 scientific outcomes and counted evaluations matched the reference, with zero failures, partials, timeouts or missing rows at the common 60-second wall ceiling. The separate 10,000-tip runs used explicit work or process CPU limits. [Suite inventories and 10,000-tip comparisons](validation/r4-score-trajectories-20261123/combined-dna-projection.json.gz)

The default configurations of the two 10,000-tip GTR-proposal and FreeRate step-length study executables each completed 112/112 GeneRax DL, 112/112 GeneRax DTL, 112/112 aioi DL, 112/112 aioi DTL and 112/112 aioi DTLX records at the common 60-second wall ceiling. Each suite reused 224 inventory-verified GeneRax records measured on November 22 and measured its own 336 aioi fits on November 23. Each matched all 560 reference scientific records and counted evaluations, with zero failures, partials, timeouts or omissions. The empirical Kew schedule comparison used a separate 120-search-CPU-second limit and reached that limit in all 16 fits. [Suite timing, dates, inventories and all 16 Kew endpoints](validation/r4-score-trajectories-20261123/kew-schedule-repeat.json.gz)

The frozen dispersed-prefix and early-SPR comparison passed all 560/560 standing fits with zero changed scientific fields. GeneRax DL/DTL reused 224 verified November 22 executions, and aioi DL/DTL/DTLX ran 336 fits on November 23. Each method completed 112/112 at the same 60-second wall ceiling. Mean wall seconds were 0.202 / 0.209 / 1.319 / 1.389 / 4.094. [Default control and 10,000-tip experimental conditions](validation/r4-score-trajectories-20261123/early-spr-order.md)

The experimental early FreeRate executable in its default mode completed all 112 common-ceiling fits per method. The 224 GeneRax DL/DTL timings were measured on 2026-11-22 and reused with verified execution keys and complete inventories. The 336 aioi DL/DTL/DTLX timings were measured on 2026-11-23. Family-mean wall seconds on the shared macOS host were GeneRax DL 0.202, GeneRax DTL 0.209, aioi DL 1.339, aioi DTL 1.362, aioi DTLX 4.077. All 560 scientific outcomes and counted work matched the preceding suite at the common 60-second wall ceiling, with zero failed, partial, timed-out or missing rows. The separately measured 10,000-tip schedule used 120 search CPU seconds. [All five methods, timings, reuse dates and audit](validation/r4-score-trajectories-20261123/early-r4-standing.json.gz)

## Default multicopy DTL verifier (2026-11-23)

All five methods completed 112/112 inputs in a fresh comparison using the checkout Release executable. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX used 1.480, 1.485, 1.217, 1.297, 3.941 family-mean wall seconds respectively. The shared macOS host ran all 560 executions on November 23 with the common 60-second wall ceiling. The verified comparison matched the preceding suite across scientific fields and counted work, with zero failures, timeouts, partials or missing rows. [Exact build, runs and verification](validation/r4-score-trajectories-20261123/leaf-columns.md#checkout-verification)

## Independent multicopy topology-schedule follow-up (2026-11-23)

The 16 new prototype executions reused the exact multigraft executable previously checked on the 112 common families. Its five-method benchmark recorded 112 successes each for GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX. All 336 native records and 224 inventory-verified external records matched the reference scientific fields, with zero missing, timed-out, failed or partial canonical results. The four separate 10,000-tip historical fits reached their search CPU limits. [Executions and complete method-by-family keys](validation/r4-score-trajectories-20261123/independent-topology-work.json.gz)

## Independent multicopy leaf-column verifier (2026-11-23)

The integrated verifier executable completed the common 112 inputs for each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX. Family-mean wall seconds were 0.202, 0.209, 0.939, 0.974, 3.105 in that order. All 336 native executions ran on the shared macOS host. The 224 GeneRax results reused verified November 22 execution keys and inventories. Every scientific field and counted evaluation matched the prior suite, with zero failures, partials, missing rows or timeouts at the common 60-second wall ceiling. [10,000-tip measurements and complete canonical records](validation/r4-score-trajectories-20261123/leaf-columns.md)

## GNU early-SPR and FreeRate control on 10,000 tips (2026-11-23)

Twenty-two additional searches used the retained GNU executable from the six-arm study. All 22 returned verified partial fits. The five-method results for the common regression suite remain the separately recorded GeneRax DL/DTL and aioi DL/DTL/DTLX comparisons on the shared macOS host. The GNU measurements cover search time limits of 15 and 120 CPU seconds. One historical 120-second GNU protein reference was killed and has no terminal score. [Full 10,000-tip endpoints and paired controls](validation/r4-score-trajectories-20261123/early-spr-linux.md)

## Five-point FreeRate gradient study (2026-11-23)

The exact study executable in stock mode ran all 336 aioi cases on the 112 registered inputs. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112, with family-mean wall seconds 0.202, 0.209, 0.977, 1.039, 3.206, respectively. The 224 GeneRax executions were reused by exact key and verified inventory from November 22 on the same shared host. All 560 returned scientific records and counted evaluations matched. At the common 60-second wall ceiling, nominal radius five and native 500,000-evaluation/100-round ceilings, there were zero missing, partial, failed or timed-out rows. [Large-family gradient study and standing inventory](validation/r4-score-trajectories-20261123/free-rate-stencil.md)

## Fixed-work follow-up on the native GTR start (2026-11-23)

The two executables in the independent 10,000-tip post-SPR comparison used their existing verified five-method runs from November 23. For each executable all five methods succeeded on all 112 inputs, with zero failed, missing, partial or timed-out canonical rows. Each comparison used 336 native executions and 224 verified GeneRax DL/DTL cache records from November 22. The ten new large-family fits each ended at their specified evaluation ceiling. [Exact execution keys and inventories](validation/r4-score-trajectories-20261123/post-spr-work.json.gz)

## DNA branch projection study (2026-11-23)

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed all 112 registered inputs across 20 families. Family-mean wall seconds were 0.202, 0.209, 1.463, 1.578, 4.582, respectively. The frozen DNA projection build ran all 336 native fits. Exact keys and verified inventories allowed reuse of 224 GeneRax executions from November 22 on the same shared macOS host. All 560 scientific records and counted evaluations matched the preceding build. The common 60-second wall limit, nominal radius five and native limits of 500,000 evaluations and 100 rounds yielded zero missing, partial, failed or timed-out rows. [Large-family timings and full five-method archive](validation/r4-score-trajectories-20261123/dna-projection.md)

## Initial branch sweep schedule experiment (2026-11-23)

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs across 20 families. Their family-mean wall times were 0.202, 0.209, 0.702, 0.731 and 2.205 seconds. The study executable ran all 336 aioi cases with its default schedule. Exact execution keys and verified output inventories allowed reuse of 224 GeneRax timings measured November 22 on the same shared macOS host. All 560 scientific outputs and counted evaluations matched the preceding build. There were zero missing, partial, failed or timed-out rows with the common 60-second wall ceiling, nominal radius five, and aioi limits of 500,000 evaluations and 100 rounds. [Separate sweep-allocation experiments on 10,000 tips](validation/r4-score-trajectories-20261123/sweep-allocation.md) · [Protocol, method metrics and run inventory](validation/r4-score-trajectories-20261123/sweep-allocation.json.gz)

## Distance-stratified GTR and early-SPR experimental build (2026-11-23)

The binary used to compare GTR starts, FreeRate screening and early SPR also completed the common suite under its ordinary defaults. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs across 20 families. Their respective family-mean wall times were 0.202, 0.209, 0.907, 0.956 and 2.835 seconds. All 336 aioi runs were fresh. The 224 GeneRax timings reused verified keys and output inventories measured November 22 on the same shared macOS host. Under the shared 60-second wall ceiling, nominal radius five and aioi limits of 500,000 evaluations and 100 rounds, all 560 rows matched the preceding build on scientific outputs, tree and work. There were zero missing, partial, failed or timed-out rows. [Separate 10,000-tip experiment](validation/r4-score-trajectories-20261123/stratified-start.md) · [Method rows and executable fingerprints](validation/r4-score-trajectories-20261123/stratified-start-results.json.gz)

## GTR initialization from sister-tip observations (2026-11-23)

The integrated Release executable completed the 336 aioi runs on a shared macOS M2 Max. The 224 GeneRax rows reused verified execution keys and output inventories measured November 22 on the same host. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs across 20 families. Their respective family-mean wall times were 0.202, 0.209, 1.270, 1.321 and 3.993 seconds. All 560 rows matched the preceding build on trees, parameters, objectives, counted evaluations and accuracy. There were zero missing, partial, failed or timed-out rows under the common 60-second wall ceiling, nominal radius five and aioi caps of 500,000 evaluations and 100 rounds. The 10,000-tip tests use separate search CPU or evaluation ceilings. [Large GTR+R4 results](validation/r4-score-trajectories-20261123/gtr-start-default.md) · [All method scores, resource use and protocol](validation/r4-score-trajectories-20261123/gtr-start-default.json.gz)

## Bounded-memory branch scoring (2026-11-23)

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed all 112 registered inputs. Family-mean normalized RF distances were 0.1300, 0.0981, 0.1336, 0.1046 and 0.0866, respectively. Each scientific result matched the preceding production build, with zero missing, failed, partial or timed-out fits. All 336 aioi fits used the integrated binary. The 224 GeneRax results and timings came from verified exact-key runs on November 22. The common wall ceiling was 60 seconds, with nominal SPR radius five and aioi ceilings of 500,000 evaluations and 100 rounds. Consumed time and work varied by fit. [Method timings, complete inventory and separate 10,000-tip fixed-work measurements](validation/blocked-edge-endpoint-20261123/README.md)

## Parallel DTL verification and rate diagnostics (2026-11-23)

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed all 112 inputs from 20 independent families at the registered one-worker default and common 60-second wall ceiling. The respective family-mean normalized RF distances were 0.1300, 0.0981, 0.1336, 0.1046 and 0.0866. Each scientific field, final tree and independently recomputed metric matched the preceding comparison. There were no partial, failed, missing or timed-out rows. The 224 GeneRax timings were reused from November 22 at 16:54–16:55 JST after execution-key and output-inventory checks. All 336 Aioi runs used the new executable on November 23 at 04:02–04:13 JST. The four-worker 10,000-tip experiment reports consumed CPU and elapsed time separately. [All five methods, execution keys and 10,000-tip measurements](validation/parallel-dtl-verification-20261123/README.md)

## Structured DTL check with Clang and explicit memory limits (2026-11-23)

GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 registered inputs across 20 families. Under the common 60-second wall ceiling and nominal radius five, the respective family-mean wall times were 0.202, 0.209, 1.305, 1.386 and 4.280 seconds. Aioi had a ceiling of 500,000 evaluations and 100 rounds. The shared macOS host ran the 336 aioi cases with the candidate executable. The 224 GeneRax cases reused verified execution keys and output inventories from November 22 on the same host. All 560 rows matched the preceding comparison on tree, parameters, objective, counted evaluations and accuracy fields. There were zero missing, failed, partial or timed-out rows. The Linux AArch64 10,000-tip experiments separately measure the change at fixed work and at a search CPU ceiling. [Method-level accuracy, time, memory and audit](validation/tree-transfer-residual-20261123/extended-platforms.json)

## Early SPR pilot and standard comparison (2026-11-23)

The prototype used for the 10,000-tip quartet pilot also completed the registered comparison under its default settings. GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed 112/112 inputs. The common wall ceiling was 60 seconds, with nominal radius five and up to 500,000 evaluations and 100 rounds for aioi. All 336 aioi runs used the prototype binary on the shared macOS host. The 224 GeneRax runs reused verified keys and inventories from November 22. The audit found zero partial, missing, failed or timed-out rows and identical scientific fields to the preceding build. The four-family pilot enabled the early move explicitly and measured partial outputs at 15 search CPU seconds. [Five-method timings, denominators and pilot records](validation/early-spr-quartets-20261123/measurements.json)

## Structured DTL residual verification (2026-11-23)

All five methods completed the 112 registered inputs across 20 families under the common 60-second wall ceiling and nominal SPR radius five. Aioi used up to 500,000 evaluations and 100 rounds. All 336 aioi processes ran the candidate Release executable on the shared macOS host. The 224 GeneRax results reused verified execution keys and inventories measured on November 22 on that host. All 560 rows succeeded. There were zero missing, partial, failed or timed-out rows. Tree hashes, parameters, scores, evaluation counts and accuracy metrics matched the preceding build. The table gives family means under each method’s own stopping rule. The Linux AArch64 fast path has separate 10,000-tip measurements.

| Method | Success | Normalized RF | Quartet error | Root correct | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 1.391 | 6.99 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 1.510 | 7.02 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 4.478 | 8.93 |

[10,000-tip Linux measurements and numerical checks](validation/tree-transfer-residual-20261123/README.md) · [Five-method audit and method denominators](validation/tree-transfer-residual-20261123/measurements.json)

## Bounded native FreeRate tip observations (2026-11-23)

The registered JC benchmark covers 112 inputs across 20 families. Each of the five methods completed 112/112 with a 60-second wall ceiling and nominal SPR radius five. Aioi had an additional limit of 500,000 evaluations and 100 rounds. The 336 aioi executions used the candidate binary. The 224 GeneRax executions reused exact execution keys and verified inventories from November 22, 2026 on the same host. No rows were missing, failed, partial or timed out. Tree hashes, fitted parameters, objectives, accuracy metrics and work counts matched the preceding build. Times in the table are family means under each method’s own stopping rule.

| Method | Verified | Normalized RF | Quartet error | Root correct | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.699 | 7.03 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.742 | 7.09 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.232 | 9.01 |

[10,000-tip measurements and coverage](validation/native-tip-observations-20261123/README.md)

## Independent FreeRate verification (2026-11-23)

The registered JC suite covers 112 inputs from 20 families. Each method had the same 60-second wall ceiling and nominal SPR radius five. Aioi also had caps of 500,000 evaluations and 100 rounds. All 336 aioi runs used the candidate binary. The audit verified the output inventories and exact execution keys of the 224 GeneRax measurements from November 22, 2026 on the same host. All five methods succeeded on 112/112. The counts of missing, failed, partial and timed-out runs were zero. Tree hashes, estimated parameters, accuracy, objectives and evaluation counts matched the preceding executable on all 560 inputs/methods. The table gives family means under each method’s stopping rule.

| Method | Successful | Normalized RF | Quartet error | Root correct | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.838 | 6.99 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.903 | 7.01 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.595 | 8.78 |

[Measured 10,000-tip memory, numerical checks and execution coverage](validation/r4-verification-blocks-20261123/README.md)

## Branch-sweep outside messages (2026-11-22)

The common JC suite completed 560/560 runs on 112 datasets from 20 families with a 60-second wall ceiling and nominal radius five. All 336 native rows used the candidate. The 224 external rows reused exact, inventory-verified same-host November 22 executions. All five methods completed 112/112, with zero failed, missing, partial or timed-out rows. Fitted scientific outputs and stop reasons matched ddd32ec4 across all 560 rows. Aioi had caps of 500,000 evaluations and 100 rounds. Family means follow each method’s own stopping rule.

| Method | Completed | Mean normalized RF | Quartet error | Root correct | Mean wall s | Mean peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.652 | 6.97 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.681 | 7.00 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.094 | 8.84 |

[Input, coverage and 10,000-tip fixed-work measurements](validation/branch-sweep-outside-20261122/README.md)

## Fixed-tree FreeRate model fits (2026-11-22)

The registered 112 JC datasets from 20 families used a common 60-second wall ceiling, one worker, and nominal radius five. Aioi had caps of 500,000 evaluations and 100 rounds. All 336 aioi runs used the candidate executable. The 224 GeneRax rows reused the same host’s November 22 results with verified execution keys and output inventories. All 560 succeeded, with zero failed, missing, partial or timed-out runs. All fitted parameters, objectives, scientific metrics, tree hashes and native work counts matched 1c16f13a. Times and RSS are family means under each method’s stopping rule.

| Method | Successful / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.255 | — |
| GeneRax_DTL | 112/112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.300 | — |
| aioi_DL | 112/112 | 0 | 0.1336 | 0.0667 | 0.4344 | 6.962 | — |
| aioi_DTL | 112/112 | 0 | 0.1046 | 0.0510 | 0.4500 | 6.972 | — |
| aioi_DTLX | 112/112 | 0 | 0.0866 | 0.0426 | 1.3990 | 9.001 | 0.1716 |

[10,000-tip results, numerical checks and five-method audit](validation/compact-r4-model-fit-20261122/README.md)

## Contiguous repeated DNA partials (2026-11-22)

The registered 112 JC inputs from 20 families ran with a common 60-second wall ceiling, nominal SPR radius five and one worker. Aioi had caps of 500,000 evaluations and 100 rounds. All 336 native runs used the candidate binary. The 224 GeneRax timings were reused from the same host on November 22 after exact execution-key and output inventory verification. All 560 runs succeeded, with zero failed, missing, partial or timed-out rows. Tree hashes, objectives, scientific metrics, fitted parameters and native evaluation counts agreed with 6d9720bd. Times and RSS are family means under each method’s own stopping rule.

| Method | Success | External rows reused | Normalized RF | Quartet error | Wall seconds | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.255 | — |
| GeneRax_DTL | 112/112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.300 | — |
| aioi_DL | 112/112 | 0 | 0.1336 | 0.0667 | 0.3474 | 6.835 | — |
| aioi_DTL | 112/112 | 0 | 0.1046 | 0.0510 | 0.3562 | 6.877 | — |
| aioi_DTLX | 112/112 | 0 | 0.0866 | 0.0426 | 1.2769 | 8.637 | 0.1716 |

[Audit and 10,000-tip fixed-work comparisons](validation/dna-repeat-rows-20261122/README.md)

## Grouped BEAGLE scale accumulation (2026-11-22)

All five methods finished on all 112 registered JC inputs across 20 families. Each used one worker, nominal radius five and a common 60-second wall ceiling. The Aioi cap was 500,000 evaluations and 100 rounds. Its 336 timings are fresh. The 224 GeneRax measurements were reused after exact execution-key and output inventory checks on the same host on November 22. There were zero partial, failed, missing or timed-out rows. All 560 scientific outputs and all 336 native evaluation counts matched afec383b. Family means follow each method's own stopping rule.

| Method | Success / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.2547 | — |
| GeneRax_DTL | 112 / 112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.3003 | — |
| aioi_DL | 112 / 112 | 0 | 0.1336 | 0.0667 | 0.3268 | 6.8744 | — |
| aioi_DTL | 112 / 112 | 0 | 0.1046 | 0.0510 | 0.3397 | 6.9059 | — |
| aioi_DTLX | 112 / 112 | 0 | 0.0866 | 0.0426 | 1.0801 | 8.9485 | 0.1716 |

[Audit and measurements](validation/grouped-root-scales-20261122/measurements.json) · [10,000-tip verification](validation/grouped-root-scales-20261122/README.md)

## Early DTL and compact observation cache regression (2026-11-22)

The five-method comparison completed all 560 runs on the registered 112 JC inputs from 20 families. Each method used one worker, nominal radius five and a common 60-second wall ceiling; Aioi used 500,000 counted evaluations and 100 rounds. All 336 native runs were fresh. The two GeneRax methods reused their same-host exact-key, inventory-verified measurements from November 22. There were zero partial, failed, missing or timed-out runs. All scores, trees and metrics, plus all 336 native evaluation counts, agreed with 6072e5ba. Times and RSS are family means. Consumed CPU and work depend on each method's stopping rule.

| Method | Success / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.2547 | — |
| GeneRax_DTL | 112 / 112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.3003 | — |
| aioi_DL | 112 / 112 | 0 | 0.1336 | 0.0667 | 0.2949 | 6.8696 | — |
| aioi_DTL | 112 / 112 | 0 | 0.1046 | 0.0510 | 0.3191 | 6.9229 | — |
| aioi_DTLX | 112 / 112 | 0 | 0.0866 | 0.0426 | 0.9820 | 8.7840 | 0.1716 |

[Standing audit and detailed records](validation/positive-dtl-mask-cache-20261122/measurements.json) · [R4 workloads](validation/positive-dtl-mask-cache-20261122/README.md)

## Small-clade SPR regression (2026-11-22)

The registered 112 JC inputs across 20 families ran with one worker, nominal radius five and a common 60-second wall ceiling. The Aioi allowance was 500,000 evaluations and 100 rounds. Each method completed 112/112 fits. Zero runs were partial, missing, failed or timed out. The 336 native runs were fresh. Both GeneRax methods reused 112 same-host, exact-key, inventory-verified observations per method from earlier on November 22. All 560 scores, trees and metrics and all 336 native evaluation counts matched the preceding 1d65af20 suite. Times and RSS below are family-level means under each method's stopping rule.

| Method | Success / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.2547 | — |
| GeneRax_DTL | 112 / 112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.3003 | — |
| aioi_DL | 112 / 112 | 0 | 0.1336 | 0.0667 | 0.3162 | 6.8607 | — |
| aioi_DTL | 112 / 112 | 0 | 0.1046 | 0.0510 | 0.3289 | 6.8757 | — |
| aioi_DTLX | 112 / 112 | 0 | 0.0866 | 0.0426 | 1.0319 | 8.8827 | 0.1716 |

[Standing audit and measurements](validation/clade-spr-20261122/measurements.json) · [Target and 1KP results](validation/clade-spr-20261122/README.md)

## Early tip-guided SPR regression (2026-11-22)

The regular binary completed all 560 fits on the registered 112 JC inputs from 20 families. Each method used one worker, nominal SPR radius five and the common 60-second wall ceiling. Aioi had 500,000 total counted evaluations and 100 rounds. All 336 aioi measurements were fresh. Both GeneRax methods reused 112 exact-key, inventory-verified measurements from earlier on 2026-11-22 on the same shared host. Partial, failed, missing and timed-out counts were zero. All trees, objectives and accuracy metrics agreed with the preceding regular binary. All 336 native counted evaluation totals agreed as well. These methods stop under their respective convergence criteria.

| Method | Success / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 112 | 0.1300 | 0.0628 | 0.2019 | 11.2547 | — |
| GeneRax_DTL | 112 / 112 | 112 | 0.0981 | 0.0466 | 0.2095 | 11.3003 | — |
| aioi_DL | 112 / 112 | 0 | 0.1336 | 0.0667 | 0.3288 | 6.8394 | — |
| aioi_DTL | 112 / 112 | 0 | 0.1046 | 0.0510 | 0.3551 | 6.8863 | — |
| aioi_DTLX | 112 / 112 | 0 | 0.0866 | 0.0426 | 1.1614 | 8.8832 | 0.1716 |

[Independent audit](validation/early-tip-spr-20261122/standing.json) · [R4 target and empirical controls](validation/early-tip-spr-20261122/README.md)

## FreeRate initialization control (2026-11-22)

The regular binary completed all 560 fits across the registered 112 JC inputs and 20 families. All five methods used one worker, nominal SPR radius five and a 60-second wall ceiling. Aioi had 500,000 counted evaluations and 100 rounds. Each method completed early under its own stopping rule. The 336 aioi records were collected with the final binary on the same shared host on 2026-11-22 and reused by exact execution key and verified output inventory in the final audit. The 224 GeneRax timings in that audit were fresh. Partial, missing, failed and timed-out rows were zero. All 560 trees, objectives and accuracy metrics matched the preceding normal build.

| Method | Success / total | Reused | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 0 | 0.1300 | 0.0628 | 0.2019 | 11.2547 | — |
| GeneRax_DTL | 112 / 112 | 0 | 0.0981 | 0.0466 | 0.2095 | 11.3003 | — |
| aioi_DL | 112 / 112 | 112 | 0.1336 | 0.0667 | 0.2925 | 6.8056 | — |
| aioi_DTL | 112 / 112 | 112 | 0.1046 | 0.0510 | 0.3092 | 6.8257 | — |
| aioi_DTLX | 112 / 112 | 112 | 0.0866 | 0.0426 | 0.9606 | 8.7428 | 0.1716 |

[Independent audit and prior-build agreement](validation/r4-start-screen-20261122/standing.json) · [10,000-tip target](validation/r4-start-screen-20261122/README.md)

## Normal and experimental R4 kernel controls (2026-11-22)

Each executable completed all 560 registered fits on 112 JC inputs from 20 families. Each method used one worker, nominal SPR radius five and a 60-second wall ceiling. Aioi used limits of 500,000 evaluations and 100 rounds. There were zero partial, failed, missing or timed-out fits in either suite. Both inventories and all 560 final trees, objectives and accuracy metrics per suite were independently checked against the preceding parallel R4 run. All 336 applicable aioi parameter, evaluation-count and stop-reason records per suite matched. Wall times and RSS are family-balanced.

All 560 timings in the prototype suite were fresh on 2026-11-22. The normal-build suite reused 224 exact-key records from that same day's prototype suite after inventory verification. The runs shared the Apple M2 Max with other validation tasks. The separate R4 throughput timings ran sequentially.

| Method | Success / partial / other per suite | Stock reused (old) | Prototype reused (old) | RF | Quartet error | Stock wall s | Prototype wall s | Stock peak MiB | Prototype peak MiB | Eta MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0 (0) | 0.1300 | 0.0628 | 0.1826 | 0.1826 | 11.2428 | 11.2428 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0 (0) | 0.0981 | 0.0466 | 0.1896 | 0.1896 | 11.2929 | 11.2929 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0 (0) | 0.1336 | 0.0667 | 0.2612 | 0.2674 | 6.7160 | 6.7315 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0 (0) | 0.1046 | 0.0510 | 0.2757 | 0.2822 | 6.7414 | 6.7768 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0 (0) | 0.0866 | 0.0426 | 0.8710 | 0.8859 | 8.6715 | 8.8153 | 0.1716 |

[Both standing audits](validation/r4-pruning-kernels-20261122/standing.json) · [Large-family R4 comparison](validation/r4-pruning-kernels-20261122/README.md)

## R4 parallel efficiency prototype control (2026-11-22)

All 560 fits on the registered 112 JC inputs from 20 families completed
with one worker, nominal SPR radius 5 and the common 60-second wall ceiling.
Aioi used 500,000 evaluations and 100 rounds. Partial, failed, missing and
timed-out counts were zero, and all timings were fresh. All trees, accuracy
metrics and objectives matched the preceding branch-site prototype on the
same date. All applicable aioi evaluation counts, parameter estimates and
stop reasons also matched (336/336). Other verification jobs shared the
host. Wall and RSS entries are family-balanced.

| Method | Success / partial / other | Reused (old) | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1838 | 11.2449 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1862 | 11.2896 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.2646 | 6.8042 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.2794 | 6.8241 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.8840 | 8.7942 | 0.1716 |

[Standing audit](validation/parallel-r4-efficiency-20261122/standing.json) ·
[R4 efficiency study](validation/parallel-r4-efficiency-20261122/README.md)

## Site-parallel branch rescoring prototype control (2026-11-22)

The new Release executable completed all 560 fits on the registered 112 JC
inputs from 20 families, with one worker, matched 60-second wall ceilings,
and nominal SPR radius 5. Aioi used 500,000 evaluations and 100 rounds.
All runs were fresh. Partial, failed, missing and timeout counts were zero.
The tree, objective and accuracy metrics matched the preceding tree-level
prototype on all 560 rows. The 336 aioi runs also matched on fitted parameters,
stop reasons and evaluation counts. These family-balanced timings include
other validation jobs on a shared host.

| Method | Success / partial / other | Reused (old) | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1746 | 11.2396 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1818 | 11.2842 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.2612 | 6.7254 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.2759 | 6.7697 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.8707 | 8.6666 | 0.1716 |

[Standing audit](validation/branch-site-rescore-20261122/standing.json) ·
[Four-worker R4 comparisons](validation/branch-site-rescore-20261122/README.md)

## Within-family threading prototype control (2026-11-22)

The macOS R4 threading prototype ran the standing single-worker JC protocol
on all 112 inputs from 20 families. Each method had the registered 60-second
wall ceiling. Aioi used 500,000 evaluations, 100 rounds and nominal SPR radius 5.
All 560 fits succeeded, with zero partial, failed, missing, timed-out or reused
rows. Compared with the CPU-budget baseline collected on the same date, the
tree hashes, objectives and accuracy metrics matched on 560/560; fitted model
parameters, evaluation counts and stop reasons matched on 336/336 aioi runs.
Times and peak RSS are family-balanced. Other jobs shared the host.

| Method | Success / partial / other | Reused (old) | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1875 | 11.2457 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1938 | 11.2896 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.2672 | 6.7506 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.2807 | 6.7729 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.8832 | 8.7782 | 0.1716 |

[Standing audit](validation/thread-scaling-r4-20261122/standing.json) ·
[Within-family R4 thread scaling](validation/thread-scaling-r4-20261122/README.md)

## Process CPU budget regression (2026-11-22)

Fresh Release runs on all 112 registered JC inputs from 20 families, one worker,
60 wall seconds per fit, no CPU deadline, registration unchanged. All 560
completed. Partial, missing, failed and timeout counts were zero, with no cache
reuse. The forced evaluation and round limits, nominal SPR radius and starting
trees match the preceding comparison. Tree hashes, scores, accuracy metrics
and eta matched for all applicable rows. All 336 aioi evaluation counts and
stop reasons also matched. Family-balanced wall times include overlapping
validation workload on the shared host.

| Method | Success / partial / other | Reused (old) | RF | Quartet error | Wall s | Peak MiB | Eta MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.2094 | 11.2518 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.2154 | 11.3021 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.2816 | 6.7820 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.2965 | 6.8146 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9254 | 8.6696 | 0.1716 |

[Standing audit](validation/cpu-budget-r4-20261122/standing.json) ·
[Separate R4 scale study](validation/cpu-budget-r4-20261122/README.md)

## Automatic inference budget regression (2026-11-22)

The changed Release executable ran the standing protocol with explicit
evaluation and round ceilings on 112 inputs from 20 families. The suite
runs one worker, with a 60-second wall ceiling, 500,000 native evaluations
in total, 100 rounds and nominal SPR radius 5. All measurements are fresh.
Other validation tasks overlapped part of the measurement on the shared host.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 0 | 0.1300 | 0.1948 |
| GeneRax DTL | 112 / 112 | 0 | 0.0981 | 0.2046 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.2784 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.2924 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 0.9209 |

All 560 fits matched version 0.1.41-dev on status, tree hash, objective,
metrics, eta, counted evaluations and stop reason. Partial, timeout, failed
and missing counts were zero. The methods share a wall ceiling and consume
different amounts of time. The separate default-budget study retains the
partial fits and timeouts on its own denominators.
[Verified standing results](validation/adaptive-search-budget-20261122/standing.json) ·
[Default-budget study](validation/adaptive-search-budget-20261122/README.md)
## Manuscript benchmark delivery, 0.1.42-dev (2026-11-23)

All 560 searches on 112 inputs from 20 families completed on the final executable and its paired GeneRax controls. Timeout, partial, failed, missing and reused counts were all zero. Tree hashes, objectives, reported accuracy and the recorded search budgets agreed with 0.1.41-dev in all applicable rows.

| Method | Completed | Normalised RF ↓ | Wall (s) ↓ | Peak RSS (MiB) ↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.2796 | 11.27 |
| GeneRax DTL | 112/112 | 0.0981 | 0.2853 | 11.32 |
| aioi DL | 112/112 | 0.1336 | 0.3515 | 6.77 |
| aioi DTL | 112/112 | 0.1046 | 0.3710 | 6.80 |
| aioi DTLX | 112/112 | 0.0866 | 1.2051 | 8.80 |

Metrics and resources are family-weighted means on the measured host. [Delivery and independent audit](validation/manuscript-benchmark-delivery-20261123/delivery-042.json).

## Sequence-only search delivery, 0.1.41-dev (2026-11-21)

All five methods ran afresh on 112 registered inputs from 20 families. The
suite used one worker, the registered radius-five comparison and a common
60-second wall ceiling. Native searches had a 500,000-evaluation limit.
Part of the comparison overlapped the sanitizer test run on the same host.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 0 | 0.1300 | 0.1844 |
| GeneRax DTL | 112 / 112 | 0 | 0.0981 | 0.1905 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.2708 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.2823 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 0.8950 |

Partial, timeout, failed and missing counts were zero. All 560 tree hashes,
objectives, accuracy metrics and statuses matched the 0.1.40-dev delivery.
[Delivery checks and standing audit](validation/two-round-seed-20261121/delivery-041.json)

## Two-round extra-start research build (2026-11-21)

The prototype ran the registered five-method comparison with research
switches omitted, on 112 inputs from 20 independent families. Every
method received the registered 60-second wall ceiling and nominal
radius 5. Native runs had a 500,000-evaluation limit. One worker ran
the suite. Time consumed and evaluation counts depend on the method.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.1840 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.1896 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.2677 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.2787 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 0.8808 |

All 336 aioi records are fresh. All 224 GeneRax records reuse exact
execution keys and verified output inventories measured earlier on
November 21 on the same host. Partial, timeout, failed and missing
counts were zero. All 560 records matched the preceding suite on status,
objective, metrics, eta and tree hash.
[Audit](validation/two-round-seed-20261121/standing-audit.json) ·
[Sequence-only experiment](validation/two-round-seed-20261121/README.md)

## SPR4 policy research build regression (2026-11-21)

The Release executable used to test the three sequence-only SPR4 proposals
ran the standing comparison with the research switch omitted. The suite
uses 112 inputs in 20 independent families, a single worker, a 60-second
wall ceiling and the registered radius 5 controls. Native runs have
500,000 total evaluations. The 336 aioi runs are fresh. The 224 GeneRax
runs reuse inventory-verified exact-key measurements from earlier on
November 21 on the same host. Limits were matched across methods by
wall time. The method-specific stopping rules determine time consumed
and evaluation counts.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.1840 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.1896 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.3135 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.3254 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 1.0684 |

Partial, timeout, failed and missing counts were zero. All 560 records
matched the preceding registered reconciliation benchmark on status,
tree hash, metrics, objective and eta.
[Standing run audit](validation/spr-policy-screen-20261121/standing-audit.json) ·
[Sequence-only diagnostics](validation/spr-policy-screen-20261121/README.md)

## Batched NNI research build regression (2026-11-21)

The Release build used for the sequence-only NNI experiment completed the
standing 112-input, 20-family reconciliation comparison with the research
switch omitted. Each run had one worker and a 60-second wall limit. Aioi
used the registered radius 5 controls and 500,000 total evaluations. The
336 aioi runs are fresh measurements. The 224 exact-key GeneRax runs use
inventory-verified measurements from earlier on November 21 on the same
host. The comparison uses common wall limits and method-specific stopping
rules.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.1840 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.1896 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.2650 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.2763 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 0.8725 |

Partial, timeout, failed and missing counts were zero. All 560 output
statuses, tree hashes, metrics, objectives and eta values matched the
previous registered reconciliation benchmark.
[Standing audit](validation/iqtree-batched-nni-20261121/standing-audit.json) ·
[Sequence diagnostics](validation/iqtree-batched-nni-20261121/README.md)

## Sequence-only radius 4 release regression (2026-11-21)

The Release executable with the radius 4 sequence-only CLI default passed
the standing 112-input, 20-family reconciliation benchmark. Each execution
had one worker and a 60-second wall ceiling, with a native total cap of
500,000 evaluations. The 336 aioi timings are fresh. The 224 GeneRax timings
are exact-key, inventory-verified same-host measurements from earlier on
November 21. The comparison uses the registered nominal radius 5 controls.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.1840 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.1896 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.3055 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.3248 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 1.0687 |

Partial, timeout, failed and missing counts were zero. The 560 tree hashes,
metrics, objectives and eta records matched the site-rate mixture standing
run. Prospective manuscript comparisons use the tested tools' default
search settings and record incomplete runs. A small default sequence-only
pilot and a controlled search strategy diagnostic accompany this release.
[Standing audit](validation/search-strategies-20261121/standing-audit.json) ·
[Manuscript policy](../benchmarks/generax/README.md#search-settings-for-new-manuscript-comparisons) ·
[Default pilot and diagnostic](validation/search-strategies-20261121/search-diagnostics.json.gz)

## Sequence-only SPR and stopping prototype regression (2026-11-21)

The actual Release prototype executable ran the registered 112 inputs
from 20 families. This standing JC suite uses ordinary reconciliation
search, one worker, a 60-second wall ceiling and a 500,000-evaluation
native cap. The three aioi arms were freshly measured. The GeneRax arms
reuse same-host measurements from earlier on November 21 with exact
execution keys and full inventory checks on both the original cache
entries and their copies. The wall ceiling is common across methods.

| Method | Complete / planned | Reused | Mean normalized RF | Family-balanced wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.1840 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.1896 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.3301 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.3432 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 1.1224 |

Partial, failed, timeout and missing counts were zero. All 560 status,
tree hash, accuracy, objective and eta records matched the previous
site-rate mixture benchmark. Experimental options are tested separately
on the GTR/LG sequence-only suite.
[Standing audit](validation/adaptive-spr-20261121/standing-audit.json) ·
[Sequence-only trials](validation/adaptive-spr-20261121/sequence-search-study.json.gz)

## Site-rate mixtures and directional root profiles (2026-11-21)

On the standing 112 inputs / 20 families, the final Release executable
completed 336 native runs. The 224 GeneRax results were measured earlier
on November 21 on this host during this study and reused by exact execution
key and verified inventory. All 560 succeeded, with zero partial, failed,
timeout or missing results. Normalized RF was 0.1300 and 0.0981 for GeneRax
DL and DTL, and 0.1336, 0.1046 and 0.0866 for aioi DL, DTL and DTLX. The
reported scientific metrics, tree hashes, eta and objectives matched the
899eff0 standing results in every row. This constant-rate suite disables
root reporting. The separate paired +R4 study measures the new options.
[Five-method table](validation/rate-mixture-roots-20261121/standing-comparison.md) ·
[Inventory and equivalence](validation/rate-mixture-roots-20261121/standing-equivalence.json) ·
[Three-alphabet accuracy and resource study](rate_mixture_roots_20261121.md).

## From-NJ UNREST investigation (2026-11-21)

The public 899eff0 binary was checked on the standing 112 inputs from 20
families. All 560 rows reproduced from exact keys and verified output
inventories. Mean normalized RF was 0.1300 and 0.0981 for GeneRax DL and DTL,
and 0.1336, 0.1046 and 0.0866 for aioi DL, DTL and DTLX. All succeeded.
Standing times come from the November 20 run. The new four-arm study measured
DTLX topology searches on 220 distinct families. Its matched late-UNREST
and early-UNREST arms had the same transfer F1 on the original 120 families.
[Four-arm results and figures](unrest_search_20261121.md) ·
[Standing output verification](validation/unrest-search-20261121/standing.json).

## Native root-profile efficiency (2026-11-20)

All 560 standing runs were fresh (112 common inputs, 20 families, one thread,
60 s wall ceilings and a 500,000-evaluation aioi search cap). All succeeded.
Normalized unrooted RF was 0.1300/0.0981 for GeneRax DL/DTL and
0.1336/0.1046/0.0866 for aioi DL/DTL/DTLX. The prior binary and this release
agreed on every tree hash, objective and accuracy metric and on all 336 aioi
evaluation counts. Zero partial, failed, timed-out or missing. The targeted
four-arm root-report benchmark measured 660 shared families and 7,920 timed
processes. [Targeted wall and memory results](native_root_speed_20261120.md) ·
[Verified inventories](validation/native-root-speed-20261120/standing-verification.json) ·
[Standing summary](validation/native-root-speed-20261120/standing-summary.json.gz).

## Native directional root models and codon likelihoods (2026-11-20)

The 112-input standing suite was executed with the new release binary
(`fbfd041485d7`) on all 20 families, one thread and a 60-second wall ceiling.
aioi retained its 500,000-evaluation cap. All 560 executions succeeded with
zero reused, partial, failed, timed-out or missing rows. Tree file hashes,
objectives and accuracy metrics matched the previous build in all 560 pairs.

| Ordinary method | Complete / scheduled | Mean normalized unrooted RF ↓ | Root accuracy ↑ |
|---|---:|---:|---:|
| GeneRax DL | 112 / 112 | 0.1300 | 0.5188 |
| GeneRax DTL | 112 / 112 | 0.0981 | 0.5250 |
| aioi DL | 112 / 112 | 0.1336 | 0.5188 |
| aioi DTL | 112 / 112 | 0.1046 | 0.5250 |
| aioi DTLX | 112 / 112 | 0.0866 | 0.5188 |

These are family-balanced summaries. The separate opt-in UNREST comparison
uses 660 families with the same edge midpoints and per-root reconciliation
scores in both programs. Native aioi and IQ-TREE each recovered the joint
root in 499/660. Reported UNREST wall times include one native invocation per
family versus separate IQ-TREE invocations per root. [Root comparison and
figure](native_models_20261120.md) · [Standing measurements](validation/native-models-20261120/standing-summary.json.gz)
· [Independent audit](validation/native-models-20261120/standing-verification.json).

## Final-tree three-cycle root report in 0.1.39-dev (2026-11-20)

All five methods ran on the same 112 inputs from 20 families, with one CPU thread, 60 s wall ceiling and a 500,000-evaluation cap for aioi. All 560 runs were fresh. Partial, failed, timeout and missing counts were zero. The standing suite scores the primary tree and uses its frozen root-report settings. The separate 540-family study evaluates the top-ranked root in the new report. The table gives family-weighted means; timings partly overlap the replay and sanitizer checks. [Verified execution inventories](validation/three-cycle-default-20261120/standing-verification.json) · [Standing protocol](validation/three-cycle-default-20261120/standing-protocol.json.gz) · [Root ranking and end-to-end timing](three_cycle_default_20261120.md)

| Method | Success | Mean normalized RF ↓ | Correct primary root ↑ | Wall s ↓ | Peak RSS MiB ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 51.88% | 0.244 | 11.28 |
| GeneRax DTL | 112/112 | 0.0981 | 52.50% | 0.245 | 11.31 |
| aioi DL | 112/112 | 0.1336 | 51.88% | 0.304 | 6.76 |
| aioi DTL | 112/112 | 0.1046 | 52.50% | 0.316 | 6.78 |
| aioi DTLX | 112/112 | 0.0866 | 51.88% | 1.001 | 8.73 |

## Independent terminal replacement and three-cycle DNA tests (2026-11-20)

On true rooted genealogies, the terminal replacement supplement added four false transfers and zero new true transfers across 108 replacement families (strict F1 0.627 to 0.615). It missed the advancement criterion. Six ordinary methods were evaluated on 324 separate MSC families. On 540 additional families, three-cycle versus published one-cycle normal DTLX searches gave correct root fractions of 0.861 versus 0.741 for the prespecified 216 alternate-cycle loci (paired difference +0.120, 95% interval +0.060 to +0.185). Normal-search T2 micro-F1 with mixed roots was 0.4164 versus 0.4190 on all 540. The median within-family wall ratio was 1.26. Research binaries only. [Design, both independent panels and figure](replacement_cycles_20261120.md)

The standing regression used the actual experimental three-cycle binary for aioi. All 560 rows were fresh, with zero partial, failed, missing or timed-out outputs. Same 112 inputs from 20 families, one CPU, 60 s ceiling, 500,000 counted aioi evaluations. The machine also ran the paired scientific comparison. [Inventories](validation/replacement-cycles-20261120/standing.json) · [Execution protocol](validation/replacement-cycles-20261120/standing-protocol.json.gz)

| Method | Completed | Mean normalized RF ↓ | Correct root ↑ | Family-weighted wall s ↓ |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 51.88% | 0.211 |
| GeneRax DTL | 112/112 | 0.0981 | 52.50% | 0.218 |
| aioi DL | 112/112 | 0.1336 | 51.88% | 0.290 |
| aioi DTL | 112/112 | 0.1046 | 52.50% | 0.308 |
| aioi DTLX | 112/112 | 0.0866 | 52.50% | 1.095 |

## Default terminal nonreversible NNI in 0.1.38-dev (2026-11-20)

All five methods used the same 112 inputs from 20 families, one CPU and a 60 s wall ceiling. The aioi search and verification budget was 500,000 evaluations. All 560 outputs were freshly measured and verified. Failed, partial, timed-out and missing rows totalled zero. Values are family-weighted means. Some timings overlapped the paired 432-family implementation check and sanitizer suite. [Protocol and execution keys](validation/terminal-nni-default-20261120/standing-protocol.json.gz) · [Verification](validation/terminal-nni-default-20261120/standing-verification.json) · [Paired accuracy and timing of the new default](terminal_nni_default_20261120.md)

| Method | Completed | Normalized RF ↓ | Correct primary root ↑ | Wall (s) ↓ | Peak RSS (MiB) ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 51.88% | 0.2186 | 11.26 |
| GeneRax DTL | 112/112 | 0.0981 | 52.50% | 0.2252 | 11.31 |
| aioi DL | 112/112 | 0.1336 | 51.88% | 0.2881 | 6.75 |
| aioi DTL | 112/112 | 0.1046 | 52.50% | 0.3032 | 6.75 |
| aioi DTLX | 112/112 | 0.0866 | 51.88% | 0.9498 | 8.63 |

## Initial versus terminal use of nonreversible DNA evidence (2026-11-20)

On the same 432-family research panel, direct reversible and nonreversible SPR from NJ had mean normalized RF 0.01883 and 0.01904. Ordinary SPR followed by nonreversible NNI had mean RF 0.00797. The matched from-NJ controls isolate the sequence scoring change. All six strategies produced a validated tree on each of 432 families. The standing GeneRax DL/DTL and aioi DL/DTL/DTLX regression separately passed all 560 inventory and execution-key checks using the existing 2026-11-20 timings of the unchanged public binary. [Research arms and remeasured times](nonreversible_initial_spr_20261120.md) · [Standing verification](validation/nonreversible-initial-spr-20261120/standing.json)

## Nonreversible terminal NNI investigation (2026-11-20)

The independent 432-family DTLX study found a topology gain in one family. The matched-condition mean normalized RF was 0.00719 for root reselection, 0.00719 for reversible NNI with the same per-sweep candidate budget and 0.00672 for nonreversible NNI. The topology adoption criteria were missed. The standing five-method runner used the same 0.1.37-dev release binary and verified all 560 execution keys and output inventories from the 2026-11-20 measurements below (112/112 successes per method, zero partial, failed, timeout or missing). The standing suite measures the public algorithms. The terminal NNI prototype has its own paired measurements. [Prototype comparison and costs](nonreversible_nni_20261120.md) · [Standing re-verification](validation/nonreversible-nni-20261120/standing.json)

## Default conditional root evidence in 0.1.37-dev (2026-11-20)

The five-method delivery suite ran the final Release binary on the same 112 inputs from 20 families with one CPU, a 60 s ceiling and the 500,000 aioi evaluation cap. All 560 rows were fresh and successful. Failed, missing, partial and timed-out rows totalled zero. All tree hashes, accuracy records and native objectives matched the previous standing run. The root column scores the primary search tree. The separate 432-family experiment evaluates the new conditional root report. Times are family-weighted means. [Standing inventory verification](validation/circulation-default-20261120/standing-verification.json) · [Independent root-report accuracy and timing](circulation_default_20261120.md)

| Method | Completed | Normalized RF ↓ | Correct primary root ↑ | Wall (s) ↓ | Peak RSS (MiB) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 51.88% | 0.1757 | 11.26 |
| GeneRax DTL | 112/112 | 0.0981 | 52.50% | 0.1809 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 51.88% | 0.2599 | 6.73 |
| aioi DTL | 112/112 | 0.1046 | 52.50% | 0.2734 | 6.77 |
| aioi DTLX | 112/112 | 0.0866 | 51.88% | 0.8203 | 8.59 |

## Post-search non-reversible root evidence (2026-11-20)

All five default methods completed 112 inputs from 20 families (560 success, 0 failed/partial/timeout/missing, 0 reused). All 560 tree hashes and accuracy records matched the previous build. The common suite used one CPU, a 60 s wall ceiling and a 500,000 aioi evaluation cap. Values are family-weighted means. Some runs overlapped the experimental panel. Compare the separately counterbalanced trials for the cost of enabling the new option. [Verified inventories and independent scores](validation/nonreversible-roots-20261120/standing-verification.json) · [Standing family means](validation/nonreversible-roots-20261120/standing-summary.json.gz) · [324-family opt-in experiment](nonreversible_roots_20261120.md)

| Method | Success | Normalised RF ↓ | Correct root ↑ | Wall (s) ↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 51.88% | 0.1800 |
| GeneRax DTL | 112/112 | 0.0981 | 52.50% | 0.1887 |
| aioi DL | 112/112 | 0.1336 | 51.88% | 0.2669 |
| aioi DTL | 112/112 | 0.1046 | 52.50% | 0.2825 |
| aioi DTLX | 112/112 | 0.0866 | 51.88% | 0.8440 |

## 根を混合するイベント判定の高速化（0.1.36-dev、2026-11-20）

同じ20家族の112入力を5手法で全件再計測した。上限は各1 CPU、60秒、aioiの総評価回数は最大50万。560/560件が成功し、partial・failed・timeout・missing・過去計測の再利用はすべて0件。直前の記録と560件すべてで樹と精度指標、aioiの336件すべてで目的関数が一致した。各家族を等しく重み付けした平均を示す。この常設計測の一部はsanitizer検査と重なった。高速化の効果は、検査終了後に順序を交互にして新旧実行物を比べた48家族で評価した。[旧版との対応比較](../benchmarks/root_sampler_20261120/README.md) · [全件の検証記録](validation/root-sampler-20261120/standing-verification.json)

| 手法 | 成功 / 計 | 正規化RF ↓ | 実時間（秒）↓ | ピークRAM（MiB）↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1753 | 11.26 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1806 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.2607 | 6.75 |
| aioi DTL | 112/112 | 0.1046 | 0.2749 | 6.80 |
| aioi DTLX | 112/112 | 0.0866 | 0.8264 | 8.49 |

## 複数の根を考慮したDTLXの重複・局所不一致判定（2026-11-20）

新しい独立600家族を対象に、各家族で通常探索を行い、その推定樹上で根だけを固定・混合して同じ支持度基準で比較した。重複（D）のF1は77.64%から78.36%、局所不一致（X）は68.78%から69.43%に上がった。偽陽性はDで307件から279件、Xで132件から122件に減った。DのF1差の95%区間は+0.32〜+1.10ポイント、Xは−0.28〜+1.58ポイントだった。両側に観測子孫がいる方向付き転移（T2）は、35%支持で+1.44ポイント、50%支持で+0.18ポイントで、いずれの区間もゼロを含む。DとXは既定で出力し、T2は明示指定で利用できる。[独立評価・図・計算資源](native_event_support_20261120.md)

常設比較では20家族の112入力に対し、5手法を各1 CPU、60秒上限で実行した。aioiの総評価回数の上限は50万。GeneRaxの224件は同日・同条件の記録を再利用し、aioiの336件は新たに実行した。560/560件が成功し、partial・failed・timeout・missingはすべて0件。表は各家族を等しく重み付けした平均。常設比較のRFは推定樹の精度を表し、上の独立600家族で評価したイベント位置のF1とは評価対象が異なる。

| 手法 | 成功 / 計 | 正規化RF ↓ | 実時間（秒）↓ | ピークRAM（MiB）↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1737 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1806 | 11.29 |
| aioi DL | 112/112 | 0.1336 | 0.2547 | 6.65 |
| aioi DTL | 112/112 | 0.1046 | 0.2686 | 6.70 |
| aioi DTLX | 112/112 | 0.0866 | 0.8100 | 8.53 |

[常設比較の全行](validation/native-event-support-20261120/standing-results.json.gz) · [照合結果](validation/native-event-support-20261120/standing-verification.json)

## 複数の根を考慮したDTLX喪失判定の既定化（2026-11-20）

独立に生成した同じ600家族で、新しい本番CLIの通常探索を固定根と複数根の両方で再実行した。各600/600件が完走し、各喪失の位置・支持票はそれぞれ元の試作結果と全件一致した。真の喪失1,423件のうち、真陽性は両方式とも913件、偽陽性は164件から147件に減った。F1は73.04%から73.54%（差の95%区間 −0.06〜+1.08ポイント）。今回の採用判断は、再現率を保ちながら観測された偽陽性が減り、F1も上がったことに基づく。過去の事前基準による判定は次節に記録している。[本番比較・計算資源](loss_roots_20261120.md#production-default-after-the-adoption-decision)

常設の回帰比較は20家族の112入力、各1 CPU、上限60秒。GeneRaxの224件は同日・同条件の厳密キーと出力一式が一致し再利用した。aioiの336件はすべて新規に計測した。560/560件が成功し、partial・failed・timeout・missingはすべて0件。以前のビルドと比べて全560件で推定樹のハッシュと精度指標が一致し、全336件のaioiで目的関数も一致した。下表は各家族を等しく重み付けした平均。

| 手法 | 成功 / 計 | 正規化RF ↓ | 実時間（秒）↓ | ピークRAM（MiB）↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1737 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1806 | 11.29 |
| aioi DL | 112/112 | 0.1336 | 0.2572 | 6.66 |
| aioi DTL | 112/112 | 0.1046 | 0.2710 | 6.68 |
| aioi DTLX | 112/112 | 0.0866 | 0.8136 | 8.47 |

[常設比較の全行](validation/loss-root-default-20261120/standing-results.json.gz) · [検証と照合記録](validation/loss-root-default-20261120/release-verification.json)

## 遺伝子樹の根の不確実性と喪失位置の推定（2026-11-20）

独立600家族に対する6手法の通常探索は3,600/3,600件が完走した。代表履歴から求めた喪失位置のF1はGeneRax DL 30.29%、DTL 58.75%、aioi DL 30.19%、DLX 44.55%、DTL 61.91%、DTLX 72.06%。同じ支持度基準をaioiの全モデルに適用しても、探索で得た根でのDTLXはDTLを13.97ポイント上回った（対応のある95%区間 +11.98〜+15.95）。

DTLXで根を混合すると偽陽性は164件から147件に減り、真陽性は両条件で913件だった。F1差は+0.50ポイント（−0.06〜+1.08）で採用基準に届かず、既定は推定した根での支持度判定を維持した。独立600家族は全件新規計測。別途、常設5法を同一バイナリで照合し、11月20日計測済みの560/560件を厳密キーと出力inventory一致で再利用した。両比較ともpartial・failed・timeout・missingは0件。[6法の図・資源・層別結果](loss_roots_20261120.md) · [独立比較の全成績](validation/loss-roots-20261120/summary.json)

## DTLXの既定の喪失支持度出力（2026-11-20）

同じ初期樹と1 CPU・60秒上限で、20家族の112入力を5手法すべてで再実行した。560/560件が成功し、partial・failed・timeout・missingはいずれも0件。再利用は0件。従来版の同一入力の記録と照合すると、560件すべてで出力樹のSHA-256と精度指標が一致した。aioiの336件では目的関数、評価回数、推定パラメータも一致した。

| 手法 | 成功 / 計 | 正規化RF ↓ | 実時間（秒）↓ | ピークRAM（MiB）↓ |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1737 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1806 | 11.29 |
| aioi DL | 112/112 | 0.1336 | 0.2561 | 6.63 |
| aioi DTL | 112/112 | 0.1046 | 0.2650 | 6.67 |
| aioi DTLX | 112/112 | 0.0866 | 0.7972 | 8.37 |

各値は家族を等しく重み付けした平均。GeneRaxは探索後の履歴復元を無効にする常設条件で実行した。DTLXの喪失支持度そのものの追加費用と精度は、別の1,200家族における同じバイナリのON/OFF比較で測定した。既定の支持度判定で喪失F1は71.59%から72.67%に上がり、全家族の実時間の合計は0.65%増えた。[検証レポート](loss_validation_20261119.md) · [5法の全行](validation/loss-validation-20261119/native-standing-results.json.gz) · [プロトコル](validation/loss-validation-20261119/native-standing-protocol.json.gz)

## 喪失位置の回収と家族選抜の検証（2026-11-19）

同じ1,200家族の通常探索後にDTLXの樹と率を固定し、別の120家族で選んだ喪失支持度基準を適用した。位置まで照合した喪失の再現率は61.87%から63.04%へ、適合率は84.94%から85.46%へ変化した。新しい128種樹の対照実験では、家族選抜を尤度で補正すると家族別の損失率の平均絶対誤差が0.110から0.322に増えた。[診断・区間・図](loss_validation_20261119.md) · [同じ1,200家族の6手法と支持度判定](validation/loss-validation-20261119/methods.csv)

## AleRaxを加えた独立シミュレーションの7手法比較（2026-11-19）

同じ1,600家族にAleRaxを追加した。収束基準を満たした主比較1178/1,200家族で、方向付き転移F1はAleRax 0.345、GeneRax DTL 0.249、aioi DTL 0.289、DTLX 0.396。合祖モデルの対応398家族（垂直対照198、転移陽性200）ではAleRaxの方向付き転移F1が0.507、DTLXが0.435だった。従来の6手法は同じ家族に限定して再集計した。 [7手法・全完走家族・図と実行記録](manuscript_alerax_20261119.md)

## 独立1,200家族と合祖モデル400家族による6手法の比較（2026-11-19）

1,000 nt、同じ初期樹からの通常探索で9,600/9,600件が成功し、partial・failed・timeout・missingは各0。主比較で方向付き転移F1はGeneRax DTL 0.252、aioi DTL 0.294、DTLX 0.397だった。DTLXのRFがDTLより小さかった48家族のうち47家族は有限時間の生成条件に属した。別の合祖モデルではDTLXが垂直対照の偽陽性を101/200から64/200に減らし、末端置換型転移の正方向回収も142/200から121/200に減らした。[全6法・区間・図・実行記録](manuscript_confirmation_20261119.md)

## 魚類・菌類・シダを含む自然HGTの追加比較（2026-11-19）

6手法の通常探索36件が完走。独立の文献事例4家族ではaioi DTLとDTLXが同じ1/4、GeneRax DTLは0/4。文献サーベイ由来の酵母2家族は転移対応3法とも0/2。新しい対照はなく、この追加群にはFPRはつけない。[家族ごとの図と出典](natural_hgt_breadth_20261119.md)

## 遠縁系統間の自然HGT正例を加えた実データ比較（2026-11-19）

正例を5件から23件、垂直対照を134件から166件に拡張した。6手法の通常探索1,134件がすべて成功。方向付き転移の回収はGeneRax DTL 14/23、aioi DTL 17/23、aioi DTLX 15/23、垂直対照の偽陽性は各33/166、28/166、11/166。GeneRax DLとaioi DL/DLXは全家族で転移0。前回の支持度閾値を固定した評価は、最尤率固定で正方向11/23・偽陽性21/166、率平均化で13/23・26/166だった。植物から昆虫への15件と、イントロン配列で供与系統を裏づけた3件を別々に集計した。[正例の証拠・採点方法・図](distant_hgt_20261119.md) · [統合評価セットの保管先](manuscript_benchmark_archives_20261123.md)

## Xを使わない精度改善4案の検証（2026-11-19）

独立120 DL＋120 DTL家族の通常探索で、方向付き転移F1はGeneRax DTL .1660、既定aioi DTL .2087、最尤率固定の支持度 .2259、率平均化の支持度 .2492。率平均化と最尤率固定の対応差の95%区間は−.0033～+.0534で、植物の正方向は既定4/5に対し両支持度法とも3/5だった。コドン位置別速度の不等速条件120家族でもRF差の95%区間はゼロを含んだ。4案は研究用プロトタイプとした。[比較設計・実測・図](accuracy_four_20261119.md)

同じ配布用実行物を明示して常設5法を照合した。2026-11-19の配布検証と実行キー・出力inventoryが一致した560/560件を再利用した。各法112/112成功、partial・failed・timeout・missing各0。無根RFはGeneRax DL .1300、DTL .0981、aioi DL .1336、DTL .1046、DTLX .0866。時刻・条件は直下の配布検証のもの。[照合記録](validation/accuracy-four-20261119/provenance.json)

## 0.1.35-dev のプッシュ前検証（2026-11-19）

配布用ビルドとGeneRax 2.1.3を、同じ20家族112入力、各手法1スレッド、1実行60秒上限で計測した。aioiの総評価上限は50万。560/560件が新規実行で成功し、partial・failed・timeout・missingは各0。基準は3つの高速化を含む版番号更新前のコミット `9bf8399`。全560件の枝長付き樹・精度指標と、aioi 336件の尤度・率・探索軌跡がその実測と一致した。

| 手法 | 無根RF ↓ | 根正解率 ↑ | wall秒 ↓ | ピークRSS MiB ↓ |
|---|---:|---:|---:|---:|
| GeneRax DL | 0.1300 | 0.5188 | 0.1720 | 11.25 |
| GeneRax DTL | 0.0981 | 0.5250 | 0.1789 | 11.30 |
| aioi DL | 0.1336 | 0.5188 | 0.2480 | 6.62 |
| aioi DTL | 0.1046 | 0.5250 | 0.2617 | 6.65 |
| aioi DTLX | 0.0866 | 0.5188 | 0.7816 | 8.10 |

各値は家族を等重みとした平均。[配布用ビルドの監査](validation/aioi-0.1.35-delivery-20261119/standing-audit.json)・[560件の結果](validation/aioi-0.1.35-delivery-20261119/standing-results.json.gz)・[高速化の家族対応比較と図](small_gains_20261119.md)

## 3つの再計算省略を併用した既定実装（2026-11-19）

GeneRax 2.1.3 と3変更を含む aioi 0.1.34-dev の実バイナリで、20家族112入力の常設5手法を全件再実行した。1スレッド、共通のwall上限60秒、aioiの総評価上限50万。560/560成功し、再利用・partial・failed・timeout・missingは各0。元のキーとファイル一覧を両実行で検証した。全560件の枝長付き樹と指標、aioiの336件すべてでモデル・尤度・推定率・探索軌跡が旧版と一致した。表は家族に等しい重みを与えた平均。時間上限の一致は、実際に消費した時間や評価回数の一致を意味しない。

| 手法 | 平均無根RF ↓ | 根正解率 ↑ | 平均wall秒 ↓ | 平均ピークRSS MiB ↓ |
|---|---:|---:|---:|---:|
| GeneRax DL | 0.1300 | 0.5188 | 0.1780 | 11.26 |
| GeneRax DTL | 0.0981 | 0.5250 | 0.1830 | 11.30 |
| aioi DL | 0.1336 | 0.5188 | 0.2594 | 6.61 |
| aioi DTL | 0.1046 | 0.5250 | 0.2738 | 6.64 |
| aioi DTLX | 0.0866 | 0.5188 | 0.8139 | 8.20 |

開発と別の120家族の履歴つき通常探索では、aioi DTLXの新旧対応wallは中央値11.14%短縮（95%区間10.30〜11.58%）。常設表の手法間差とは測定対象・集計法が異なる。[全組み合わせと独立確認](small_gains_20261119.md)・[常設の全560行](validation/small-gains-20261119/standing-rows.jsonl.gz)・[検証記録](validation/small-gains-20261119/audit.json)

## 根の採点・転移の内点探索・配列再利用の検証（2026-11-18）

採否後の実バイナリ（0.1.34-dev）で、20家族112入力の常設5手法を再実行した。560件すべてが成功し、partial・failed・timeout・missing・旧計時の再利用は各0。全560件の樹とRF、aioi 336件の尤度・探索軌跡が公開時と一致した。

| 手法 | 平均無根RF ↓ | 平均wall秒 ↓ | 平均ピークRSS MiB ↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1799 | 11.27 |
| GeneRax DTL | .0981 | .1861 | 11.31 |
| aioi DL | .1336 | .2707 | 6.67 |
| aioi DTL | .1046 | .2790 | 6.69 |
| aioi DTLX | .0866 | .8824 | 8.25 |

家族均等平均、1 CPU、共通wall上限60秒、aioi評価上限50万。新しい独立比較は4生成群各120家族で履歴まで出力し、aioi DLXを含む6手法が全2,880件で完走した。生成群別の方向付きF1、偽陽性、根・D/X回収、資源使用量、箱ひげ図を別表に示す。[常設実測](validation/generax-review-trials-20261118/standing-summary.json)・[4案と独立比較](generax_review_trials_20261118.md)

## aioi 0.1.34-dev の公開前比較（2026-11-14）

20独立家族の112入力を5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。バージョン表記をそろえた
照合で、すべての樹とRF、およびaioi 336件の尤度・調停・探索軌跡・入力
ハッシュが、版番号更新前の `4175855` と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1832 | 11.27 |
| GeneRax DTL | .0981 | .1924 | 11.31 |
| aioi DL | .1336 | .2709 | 6.65 |
| aioi DTL | .1046 | .2795 | 6.66 |
| aioi DTLX | .0866 | .8805 | 8.22 |

表は家族均等平均。wallは公開前の実測値で、直前の測定より全手法で短かった。
[比較図](validation/aioi-0.1.34-delivery-20261114/standing-five-methods.png) ·
[監査](validation/aioi-0.1.34-delivery-20261114/standing-audit.json) ·
[家族別の計測値](validation/aioi-0.1.34-delivery-20261114/standing-observations.json.gz)

## 時間付き種樹のメタデータ出力を省メモリ化した後（2026-11-14）

20独立家族の112入力を5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .4279 | 11.29 |
| GeneRax DTL | .0981 | .4309 | 11.34 |
| aioi DL | .1336 | .3644 | 6.70 |
| aioi DTL | .1046 | .3737 | 6.72 |
| aioi DTLX | .0866 | 1.1123 | 8.30 |

表は家族均等平均。時間付き種樹の出力処理は別に計測した。
[比較図](validation/time-metadata-clades-20261114/standing-five-methods.png) ·
[監査](validation/time-metadata-clades-20261114/standing-audit.json) ·
[家族別の計測値](validation/time-metadata-clades-20261114/standing-observations.json.gz) ·
[出力処理の計測](time_metadata_clades_20261114.md)

## 時間付き調停の損失と極小検出率を修正後（2026-11-14）

20独立家族の112入力を5手法で再実行し、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .3980 | 11.29 |
| GeneRax DTL | .0981 | .3826 | 11.34 |
| aioi DL | .1336 | .3630 | 6.75 |
| aioi DTL | .1046 | .3771 | 6.74 |
| aioi DTLX | .0866 | 1.1506 | 8.23 |

表は家族均等平均。時間付きモデルの精度は別の解析解パネルで評価した。
[比較図](validation/dated-subnormal-leaf-20261114/standing-five-methods.png) ·
[監査](validation/dated-subnormal-leaf-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-subnormal-leaf-20261114/standing-observations.json.gz) ·
[解析解の検証](dated_subnormal_leaf_20261114.md)

## 入力検証JSONの数値書式を固定後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが基準版と一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .3725 | 11.29 |
| GeneRax DTL | .0981 | .3744 | 11.34 |
| aioi DL | .1336 | .3594 | 6.72 |
| aioi DTL | .1046 | .3713 | 6.72 |
| aioi DTLX | .0866 | 1.1165 | 8.35 |

表は家族均等平均。数値ロケールの修正は別の独立120件で確認した。
[比較図](validation/validation-numeric-locale-20261114/standing-five-methods.png) ·
[監査](validation/validation-numeric-locale-20261114/standing-audit.json) ·
[家族別の計測値](validation/validation-numeric-locale-20261114/standing-observations.json.gz) ·
[入力検証JSONの検証](validation_numeric_locale_20261114.md)

## 時間付き調停の極小検出率を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .3523 | 11.28 |
| GeneRax DTL | .0981 | .3795 | 11.33 |
| aioi DL | .1336 | .3554 | 6.74 |
| aioi DTL | .1046 | .3593 | 6.76 |
| aioi DTLX | .0866 | 1.0643 | 8.24 |

表は家族均等平均。実行時間はこの再測定の値で、直前の測定から全手法で増加した。
極小検出率の修正は時間付きモデルのため、独立した解析解で照合した。
[比較図](validation/dated-rare-detection-20261114/standing-five-methods.png) ·
[監査](validation/dated-rare-detection-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-rare-detection-20261114/standing-observations.json.gz) ·
[極小検出率の検証](dated_rare_detection_20261114.md)

## 時間付き調停の極小起源確率を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1885 | 11.26 |
| GeneRax DTL | .0981 | .1905 | 11.31 |
| aioi DL | .1336 | .2719 | 6.61 |
| aioi DTL | .1046 | .2806 | 6.65 |
| aioi DTLX | .0866 | .8826 | 8.24 |

表は家族均等平均。時間付きモデルの極小確率は独立した解析解で照合した。
[比較図](validation/dated-log-origin-20261114/standing-five-methods.png) ·
[監査](validation/dated-log-origin-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-log-origin-20261114/standing-observations.json.gz) ·
[起源確率の検証](dated_log_origin_20261114.md)

## 時間付き調停の単一項を直接使うよう変更後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2020 | 11.27 |
| GeneRax DTL | .0981 | .2113 | 11.31 |
| aioi DL | .1336 | .2780 | 6.67 |
| aioi DTL | .1046 | .2883 | 6.69 |
| aioi DTLX | .0866 | .8949 | 8.32 |

表は家族均等平均。時間付きモデルの改善は別の固定樹パネルで計測した。
[比較図](validation/dated-single-term-20261114/standing-five-methods.png) ·
[監査](validation/dated-single-term-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-single-term-20261114/standing-observations.json.gz) ·
[時間付き調停の計測](dated_single_term_20261114.md)

## 時間付き調停の配列を早期に解放した後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2051 | 11.27 |
| GeneRax DTL | .0981 | .2101 | 11.32 |
| aioi DL | .1336 | .2793 | 6.66 |
| aioi DTL | .1046 | .2884 | 6.65 |
| aioi DTLX | .0866 | .9049 | 7.97 |

表は家族均等平均。時間付き調停の省メモリ化は別の固定樹パネルで計測した。
[比較図](validation/dated-inside-lifetime-20261114/standing-five-methods.png) ·
[監査](validation/dated-inside-lifetime-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-inside-lifetime-20261114/standing-observations.json.gz) ·
[時間付き調停の計測](dated_inside_lifetime_20261114.md)

## 時間付きDTLの補間配列を再利用した後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1747 | 11.25 |
| GeneRax DTL | .0981 | .1791 | 11.30 |
| aioi DL | .1336 | .2618 | 6.63 |
| aioi DTL | .1046 | .2703 | 6.64 |
| aioi DTLX | .0866 | .8532 | 8.26 |

表は家族均等平均。時間付きモデルの高速化は別の固定樹パネルで計測した。
[比較図](validation/dated-rk4-workspace-20261114/standing-five-methods.png) ·
[監査](validation/dated-rk4-workspace-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-rk4-workspace-20261114/standing-observations.json.gz) ·
[時間付き調停の計測](dated_inside_workspace_20261114.md)

## 代表調停履歴のJSON数値出力を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1814 | 11.26 |
| GeneRax DTL | .0981 | .1882 | 11.31 |
| aioi DL | .1336 | .2697 | 6.62 |
| aioi DTL | .1046 | .2758 | 6.65 |
| aioi DTLX | .0866 | .8755 | 8.17 |

表は家族均等平均。代表履歴のロケール依存性は別の独立パネルで照合した。
[比較図](validation/history-number-format-20261114/standing-five-methods.png) ·
[監査](validation/history-number-format-20261114/standing-audit.json) ·
[家族別の計測値](validation/history-number-format-20261114/standing-observations.json.gz) ·
[履歴JSONの検証](history_number_format_20261114.md)

## 時間付きDTLの極小根幹を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1842 | 11.26 |
| GeneRax DTL | .0981 | .1867 | 11.31 |
| aioi DL | .1336 | .2696 | 6.63 |
| aioi DTL | .1046 | .2781 | 6.65 |
| aioi DTLX | .0866 | .8758 | 8.22 |

表は家族均等平均。この比較では非時間モデルの回帰を確認した。
極小根幹の時間付きDTLは独立した解析解で照合した。
[比較図](validation/dated-rounded-stem-20261114/standing-five-methods.png) ·
[監査](validation/dated-rounded-stem-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-rounded-stem-20261114/standing-observations.json.gz) ·
[極小根幹の検証](dated_rounded_stem_20261114.md)

## 枝長に比例する調停重みの正規化を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1752 | 11.25 |
| GeneRax DTL | .0981 | .1806 | 11.30 |
| aioi DL | .1336 | .2657 | 6.61 |
| aioi DTL | .1046 | .2729 | 6.64 |
| aioi DTLX | .0866 | .8615 | 8.16 |

表は家族均等平均。この比較では枝の重みを既定の一定値にした。
枝長で重み付けする実験設定は別の独立パネルで照合した。
[比較図](validation/scaled-exposure-normalization-20261114/standing-five-methods.png) ·
[監査](validation/scaled-exposure-normalization-20261114/standing-audit.json) ·
[家族別の計測値](validation/scaled-exposure-normalization-20261114/standing-observations.json.gz) ·
[枝長尺度の検証](scaled_exposure_normalization_20261114.md)

## 時間単位の種樹の経路検証を修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全手法で樹とRFが一致し、
aioi 336件では尤度・調停・探索軌跡・入力ハッシュも基準版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1854 | 11.26 |
| GeneRax DTL | .0981 | .1894 | 11.31 |
| aioi DL | .1336 | .2700 | 6.60 |
| aioi DTL | .1046 | .2783 | 6.60 |
| aioi DTLX | .0866 | .8770 | 8.28 |

表は家族均等平均。この比較は非時間モデルの回帰確認。時間単位の種樹は別途検証した。
[比較図](validation/dated-ultrametric-range-20261114/standing-five-methods.png) ·
[監査](validation/dated-ultrametric-range-20261114/standing-audit.json) ·
[家族別の計測値](validation/dated-ultrametric-range-20261114/standing-observations.json.gz) ·
[時間単位の種樹の検証](dated_ultrametric_range_20261114.md)

## JSON数値の書き出し修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1758 | 11.26 |
| GeneRax DTL | .0981 | .1825 | 11.30 |
| aioi DL | .1336 | .2654 | 6.59 |
| aioi DTL | .1046 | .2728 | 6.62 |
| aioi DTLX | .0866 | .8613 | 8.35 |

表は家族均等平均。JSONの書き出しは別の対応計測で評価した。
[比較図](validation/json-number-format-20261114/standing-five-methods.png) ·
[監査](validation/json-number-format-20261114/standing-audit.json) ·
[家族別の計測値](validation/json-number-format-20261114/standing-observations.json.gz) ·
[JSON数値の照合と計測](json_number_format_20261114.md)

## SHA-256の16進出力修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1863 | 11.26 |
| GeneRax DTL | .0981 | .1916 | 11.31 |
| aioi DL | .1336 | .2720 | 6.59 |
| aioi DTL | .1046 | .2783 | 6.61 |
| aioi DTLX | .0866 | .8769 | 8.25 |

表は家族均等平均。短いSHA-256入力は別の対応計測で評価した。
[比較図](validation/sha256-hex-20261114/standing-five-methods.png) ·
[監査](validation/sha256-hex-20261114/standing-audit.json) ·
[家族別の計測値](validation/sha256-hex-20261114/standing-observations.json.gz) ·
[SHA-256の照合と計測](sha256_hex_20261114.md)

## クレードID生成の省メモリ化後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1808 | 11.26 |
| GeneRax DTL | .0981 | .1871 | 11.30 |
| aioi DL | .1336 | .2689 | 6.59 |
| aioi DTL | .1046 | .2776 | 6.59 |
| aioi DTLX | .0866 | .8731 | 8.04 |

表は家族均等平均。クレードID生成の資源消費は別途、同一入力で対応計測した。
[比較図](validation/clade-id-memory-20261114/standing-five-methods.png) ·
[監査](validation/clade-id-memory-20261114/standing-audit.json) ·
[家族別の計測値](validation/clade-id-memory-20261114/standing-observations.json.gz) ·
[クレードIDの計測](clade_id_memory_20261114.md)

## 履歴保存用Newickの高速化後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1808 | 11.26 |
| GeneRax DTL | .0981 | .1855 | 11.31 |
| aioi DL | .1336 | .2657 | 6.57 |
| aioi DTL | .1046 | .2756 | 6.61 |
| aioi DTLX | .0866 | .8621 | 8.34 |

表は家族均等平均。大規模樹の履歴保存は別の対応計測で評価した。
[比較図](validation/history-newick-20261114/standing-five-methods.png) ·
[監査](validation/history-newick-20261114/standing-audit.json) ·
[家族別の計測値](validation/history-newick-20261114/standing-observations.json.gz) ·
[履歴保存の計測](history_newick_serialization_20261114.md)

## FreeRate枝尤度の数値修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全件の樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1844 | 11.26 |
| GeneRax DTL | .0981 | .1893 | 11.30 |
| aioi DL | .1336 | .2690 | 6.61 |
| aioi DTL | .1046 | .2772 | 6.61 |
| aioi DTLX | .0866 | .8705 | 8.27 |

表は家族均等平均。FreeRateで極端に長い枝は別途、独立した行列指数と照合した。
[比較図](validation/edge-asrv-overflow-20261114/standing-five-methods.png) ·
[監査](validation/edge-asrv-overflow-20261114/standing-audit.json) ·
[家族別の計測値](validation/edge-asrv-overflow-20261114/standing-observations.json.gz) ·
[枝尤度の独立照合](free_rate_edge_overflow_20261114.md)

## JSONパーサーの高速化後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全件の樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1814 | 11.26 |
| GeneRax DTL | .0981 | .1872 | 11.31 |
| aioi DL | .1336 | .2724 | 6.60 |
| aioi DTL | .1046 | .2807 | 6.61 |
| aioi DTLX | .0866 | .8801 | 8.16 |

表は家族均等平均。JSONパースのCPU短縮は別途、同一入力で対応計測した。
[比較図](validation/json-literals-20261114/standing-five-methods.png) ·
[監査](validation/json-literals-20261114/standing-audit.json) ·
[家族別の計測値](validation/json-literals-20261114/standing-observations.json.gz) ·
[パーサーの対応計測](json_literal_parsing_20261114.md)

## 大きな固定GTR交換可能性の数値修正後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。全件の樹とRF、および
aioi 336件の尤度・調停・探索軌跡・入力ハッシュが前版と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1826 | 11.26 |
| GeneRax DTL | .0981 | .1897 | 11.30 |
| aioi DL | .1336 | .2663 | 6.61 |
| aioi DTL | .1046 | .2752 | 6.63 |
| aioi DTLX | .0866 | .8651 | 8.02 |

表は家族均等平均。極端な固定GTR値での精度は別の独立固定樹比較で測定した。
[比較図](validation/gtr-huge-scale-20261114/standing-five-methods.png) ·
[監査](validation/gtr-huge-scale-20261114/standing-audit.json) ·
[家族別の計測値](validation/gtr-huge-scale-20261114/standing-observations.json.gz) ·
[固定GTRの独立照合](gtr_large_exchangeabilities_20261114.md)

## 遺伝子–種マッピング読み込みの省メモリ化後（2026-11-14）

20独立家族・112入力を全5手法で再実行し、各112件、計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが直前の実行物と一致した。
1スレッド、ML/JC、seed 0、共通wall上限60秒、aioi評価上限50万。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1767 | 11.26 |
| GeneRax DTL | .0981 | .1826 | 11.30 |
| aioi DL | .1336 | .2676 | 6.60 |
| aioi DTL | .1046 | .2759 | 6.63 |
| aioi DTLX | .0866 | .8674 | 8.13 |

表は家族均等平均。大規模マッピングの読み込みは別途、同一入力で対応計測した。
[比較図](validation/mapping-tsv-20261114/standing-five-methods.png) ·
[監査](validation/mapping-tsv-20261114/standing-audit.json) ·
[家族別の計測値](validation/mapping-tsv-20261114/standing-observations.json.gz) ·
[読み込みの対応計測](mapping_tsv_20261114.md)

## 条件付き根支持の高速化後（2026-11-14）

20独立家族・112入力で5手法を再実行し、全560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前の実行物と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1816 | 11.26 |
| GeneRax DTL | .0981 | .1879 | 11.31 |
| aioi DL | .1336 | .2691 | 6.62 |
| aioi DTL | .1046 | .2786 | 6.63 |
| aioi DTLX | .0866 | .8765 | 8.21 |

表は家族均等平均。常設条件では根支持を無効にしているため、
高速化の効果は根支持を含む別の固定DL計測で測定した。
[比較図](validation/root-edge-identity-20261114/standing-five-methods.png) ·
[監査](validation/root-edge-identity-20261114/standing-audit.json) ·
[家族別の計測値](validation/root-edge-identity-20261114/standing-observations.json.gz)

## 極短枝の遷移行列計算の高速化後（2026-11-14）

20独立家族・112入力で5手法を再実行し、全560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前の実行物と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1813 | 11.26 |
| GeneRax DTL | .0981 | .1851 | 11.30 |
| aioi DL | .1336 | .2638 | 6.66 |
| aioi DTL | .1046 | .2746 | 6.68 |
| aioi DTLX | .0866 | .8565 | 8.30 |

表は家族均等平均。極短枝の遷移行列は別の対応測定で計測した。
[比較図](validation/short-transition-20261114/standing-five-methods.png) ·
[監査](validation/short-transition-20261114/standing-audit.json) ·
[家族別の計測値](validation/short-transition-20261114/standing-observations.json.gz)

## GTRの極小交換可能性の数値修正後（2026-11-14）

20独立家族・112入力で5手法を再実行し、全560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹とRF、aioi 336件の
尤度・調停・探索軌跡・入力ハッシュが前の実行物と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1789 | 11.26 |
| GeneRax DTL | .0981 | .1856 | 11.30 |
| aioi DL | .1336 | .2676 | 6.61 |
| aioi DTL | .1046 | .2768 | 6.60 |
| aioi DTLX | .0866 | .8697 | 8.14 |

表は家族均等平均。極小GTRの数値精度は独立の固定樹比較で測定した。
[比較図](validation/gtr-scale-20261114/standing-five-methods.png) ·
[監査](validation/gtr-scale-20261114/standing-audit.json) ·
[家族別の計測値](validation/gtr-scale-20261114/standing-observations.json.gz)

## UTF-8入力読み込みの高速化後（2026-11-14）

20独立家族・112入力で5手法を再実行し、全560件が成功した。
partial・failed・timeout・missing・再利用は各0。全件の樹・RFと、
aioi 336件の尤度・調停・探索軌跡・入力ハッシュが直前と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1798 | 11.27 |
| GeneRax DTL | .0981 | .1839 | 11.31 |
| aioi DL | .1336 | .2681 | 6.62 |
| aioi DTL | .1046 | .2777 | 6.68 |
| aioi DTLX | .0866 | .8732 | 8.16 |

表は家族均等平均。読み込み単体は別途計測した。
[比較図](validation/buffered-text-read-20261114/standing-five-methods.png) ·
[監査](validation/buffered-text-read-20261114/standing-audit.json) ·
[家族別の計測値](validation/buffered-text-read-20261114/standing-observations.json.gz)

## FASTA読み込みの効率化後（2026-11-14）

同じ20独立家族・112入力を再実行し、560件がすべて成功した。
partial・failed・timeout・missing・再利用は各0。樹・RFは全件、
aioiの尤度・調停・探索軌跡・入力ハッシュは336件すべてで直前と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1788 | 11.26 |
| GeneRax DTL | .0981 | .1842 | 11.30 |
| aioi DL | .1336 | .2673 | 6.69 |
| aioi DTL | .1046 | .2763 | 6.72 |
| aioi DTLX | .0866 | .8633 | 8.30 |

表は家族均等平均。読み込み単体の効果は別の対応計測で検証した。
[比較図](validation/fasta-lines-20261114/standing-five-methods.png) ·
[監査](validation/fasta-lines-20261114/standing-audit.json) ·
[家族別の計測値](validation/fasta-lines-20261114/standing-observations.json.gz)

## ガンマ分位点計算の高速化後（2026-11-14）

20独立家族・112入力を同じ常設条件で再実行し、5手法の計560件が成功した。
partial・failed・timeout・missing・再利用は各0。樹・RFは全件、
aioiの尤度・調停状態・探索軌跡は336件すべてで前の実行物と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1816 | 11.27 |
| GeneRax DTL | .0981 | .1869 | 11.31 |
| aioi DL | .1336 | .2672 | 6.70 |
| aioi DTL | .1046 | .2759 | 6.73 |
| aioi DTLX | .0866 | .8668 | 8.21 |

表は家族均等平均。常設比較のJC入力にはガンマ分位点計算がない。
[比較図](validation/gamma-quantile-20261114/standing-five-methods.png) ·
[監査](validation/gamma-quantile-20261114/standing-audit.json) ·
[家族別の計測値](validation/gamma-quantile-20261114/standing-observations.json.gz)

## SHA-256の省メモリ化後（2026-11-14）

新しい実行物で20独立家族・112入力を同じ常設条件で再計測した。
計560件が成功し、partial・failed・timeout・missing・再利用は各0。
樹とRFは全件、aioiの尤度・調停・探索軌跡と入力ハッシュは336件すべてで直前と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2731 | 11.28 |
| GeneRax DTL | .0981 | .2736 | 11.32 |
| aioi DL | .1336 | .3036 | 6.74 |
| aioi DTL | .1046 | .3076 | 6.76 |
| aioi DTLX | .0866 | .9676 | 8.35 |

表は家族均等平均。テストと一部並行して計測した。
[比較図](validation/streaming-sha256-20261114/standing-five-methods.png) ·
[監査](validation/streaming-sha256-20261114/standing-audit.json) ·
[家族別の計測値](validation/streaming-sha256-20261114/standing-observations.json.gz)

## 旧形式の調停履歴復元の修正後（2026-11-14）

修正後の実行物とGeneRax 2.1.3で20独立家族・112入力を再計測した。
各手法112件、計560件が成功し、partial・failed・timeout・missing・再利用は各0。
1 CPU・wall上限60秒、aioiは50万評価上限。樹とRFは全560件、
aioiの尤度・推定モデル・調停状態・探索軌跡・入力ハッシュは336件すべてで
0.1.33-devの公開時と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .3080 | 11.29 |
| GeneRax DTL | .0981 | .3207 | 11.34 |
| aioi DL | .1336 | .3336 | 6.81 |
| aioi DTL | .1046 | .3404 | 6.83 |
| aioi DTLX | .0866 | 1.0314 | 8.55 |

表は家族均等平均。検証テストと一部並行して計測した。
[比較図](validation/legacy-history-20261114/standing-five-methods.png) ·
[監査](validation/legacy-history-20261114/standing-audit.json) ·
[家族別の計測値](validation/legacy-history-20261114/standing-observations.json.gz)

## 0.1.33-devの公開前比較（2026-11-13）

公開ビルドとGeneRax 2.1.3で、常設の20独立家族・112入力を全件再実行した。
全560件成功。partial・failed・timeout・missingと再利用は各0。
各実行1 CPU・60秒上限で、aioiは50万尤度評価上限。
樹とRFは全560件で0.1.32-devの公開前比較と一致した。
aioi 336件では、尤度・推定モデル・調停状態・評価回数・版番号以外の探索軌跡も一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1831 | 11.27 |
| GeneRax DTL | .0981 | .1875 | 11.31 |
| aioi DL | .1336 | .2719 | 6.72 |
| aioi DTL | .1046 | .2856 | 6.74 |
| aioi DTLX | .0866 | .8762 | 8.33 |

表は家族均等平均。同じホストでサニタイザー試験も並行した。
[比較図](validation/aioi-0.1.33-delivery-20261113/standing-five-methods.png) ·
[実行監査](validation/aioi-0.1.33-delivery-20261113/standing-audit.json) ·
[前版との照合](validation/aioi-0.1.33-delivery-20261113/standing-equivalence.json)

## X1候補に分割を変える調停証拠を求めた試験（2026-11-13）

真の根付きGを固定した独立240家族で、X1候補に分割維持の2倍を超える
最大調停重みを要求した。推定パラメータ条件の方向付き転移F1は
23.45%から17.75%、X再現率は66.48%から57.54%。
事前基準を満たさず、通常探索への組み込みを見送った。
[対応差・高η条件・図](x1_split_evidence_20261113.md)

## 真の根付き樹での転移履歴診断（2026-11-13）

独立240家族の真の観測樹Gを固定し、調停パラメータを再推定した。
方向付きT2の回収は30/100。見逃し70件で最良の競合は娘分割なし43件、
種分化10件、同方向の別枝8件、逆方向7件、重複2件。
これは常設比較とは別の固定樹診断。
[履歴スコアの内訳と図](transfer_history_diagnostics_20261113.md)

## 配列と調停の重みを変えた候補樹の診断（2026-11-13）

通常探索から得た候補を共有した独立AA 240家族で、LG+R4、LG+C20+G4、
固定重みと枝支持規則を評価した。全家族の候補に真の無根樹が入り、
その樹上で最良の調停を選んだ場合の根の回収は135/240、方向付きT2は24/100。
枝支持とC20は通常探索への進行条件を満たさなかった。
[候補樹診断と図](joint_candidate_diagnostics_20261113.md)

## 0.1.32-devの公開前比較（2026-11-13）

公開予定のaioiバイナリとGeneRax 2.1.3で常設DNA JCパネルを全件再実行した。
20独立家族・112入力に対し、全5手法で560件成功。partial・failed・timeout・
missingは各0、再利用も0。全手法で初期樹・入力を揃え、各実行1 CPU・60秒上限、
aioiは50万尤度評価上限とした。実消費時間や評価回数を揃えた比較ではない。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .1822 | 11.27 |
| GeneRax DTL | .0981 | .1880 | 11.32 |
| aioi DL | .1336 | .2745 | 6.69 |
| aioi DTL | .1046 | .2822 | 6.72 |
| aioi DTLX | .0866 | .8861 | 8.20 |

表は家族均等平均。測定中に同じホストでサニタイザー試験も実行した。
版番号更新前と全560件で樹とRFが一致した。aioi 336件で尤度、推定モデル、
調停状態、評価回数と版番号を除いた探索軌跡も一致した。

![常設5手法のRF・wall・ピークRSS](validation/aioi-0.1.32-delivery-20261113/standing-five-methods.png)

[実行監査](validation/aioi-0.1.32-delivery-20261113/standing-audit.json) ·
[版番号更新前との照合](validation/aioi-0.1.32-delivery-20261113/standing-equivalence.json) ·
[PDF](validation/aioi-0.1.32-delivery-20261113/standing-five-methods.pdf)

## 枝尤度と配列計算の高速化後（2026-11-13）

常設のDNA JCパネルは20家族・112入力。新バイナリでaioi 336件を実行し、
GeneRax 224件は2026-11-12の実行キーと全出力を照合して再利用した。
560件すべて成功し、partial・failed・timeout・missingは各0。全件で樹・RFが、
aioiでは目的値・調停状態・評価回数・探索軌跡も前版と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ | aioiの対応CPU比 ↓ |
|---|---:|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.28 | — |
| GeneRax DTL | .0981 | .2178 | 11.33 | — |
| aioi DL | .1336 | .2950 | 6.75 | .870 |
| aioi DTL | .1046 | .3087 | 6.77 | .889 |
| aioi DTLX | .0866 | .9504 | 8.34 | .889 |

RF・wall・RSSは家族均等平均。CPU比は同一入力の前後比の中央値。
wallの測定日とホスト負荷は手法間で異なる。
[通常探索と1,000葉の比較](general_speed.md) ·
[常設5手法の図](validation/general-speed-20261113/standing-five-methods.png) ·
[実行監査](validation/general-speed-20261113/standing-audit.json) ·
[出力の照合](validation/general-speed-20261113/standing-equivalence.json)

## FreeRateの探索高速化後（2026-11-13）

常設のDNA JCパネルで560件すべて成功した。実バイナリでaioiの336件を再実行し、
GeneRaxの224件は2026-11-12のキーと全出力を照合して再利用した。全件で樹・RFが、
aioi 336件で目的値・調停状態・評価回数・探索軌跡が前回と一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.28 |
| GeneRax DTL | .0981 | .2178 | 11.33 |
| aioi DL | .1336 | .4911 | 6.71 |
| aioi DTL | .1046 | .5033 | 6.72 |
| aioi DTLX | .0866 | 1.7146 | 8.34 |

表は家族均等平均。wallの実行日とホスト負荷は手法間で異なる。
各aioi手法の前版に対する対応CPU中央値比は1.000。
[独立FreeRate評価](free_rate_speed.md) ·
[実行監査](validation/free-rate-speed-20261113/standing-audit.json) ·
[出力同一性](validation/free-rate-speed-20261113/standing-equivalence.json) ·
[常設5手法の図](validation/free-rate-speed-20261113/standing-five-methods.png)

## FreeRateを追加した版（2026-11-13）

常設のDNA JCパネルは20家族・112入力。実バイナリを指定してaioiの336件を
再実行し、GeneRaxの224件は2026-11-12の厳密キーと全出力を照合して再利用した。
560件すべて成功し、partial・failed・timeout・missingは各0。前回と全件の樹・RF、
aioiの目的値・調停状態・評価回数・探索軌跡が一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | CPU（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | .1754 | 11.28 |
| GeneRax DTL | .0981 | .2178 | .1842 | 11.33 |
| aioi DL | .1336 | .5567 | .3056 | 6.75 |
| aioi DTL | .1046 | .6066 | .3124 | 6.76 |
| aioi DTLX | .0866 | 2.0389 | 1.0061 | 8.35 |

表は家族均等平均。aioiのwallはFreeRate独立実験と並行したホストの計測で、
再利用したGeneRaxのwallとの速度差は解釈しない。直前版に対する同一入力での
aioiのCPU中央値比はDL 1.000、DTL 1.000、DTLX 0.995。
常設パネルのJCは`+R`を有効にしていない。`+R`自体の精度とコストは
[独立FreeRate比較](free_rate_benchmark.md)に示す。

![常設5手法のRF・wall・ピークRSS](validation/free-rate-20261113/standing-five-methods.png)

[実行監査](validation/free-rate-20261113/standing-audit.json) ·
[出力同一性](validation/free-rate-20261113/standing-equivalence.txt) ·
[PDF](validation/free-rate-20261113/standing-five-methods.pdf)

## 転移の存在と方向を分けたイベント支持（2026-11-13）

新バイナリで常設5手法560件を監査した。aioiは336件を再計測し、
GeneRaxはキーと全出力を照合した224件を使用。前回と樹・RFは全件一致した。
独立の低Tシミュレーション480家族では、イベント支持で転移なし群の偽陽性が
DTL 67/240→51/240、DTLX 47/240→44/240。固定閾値は採用基準未達。
CYP81QはDTLで存在を支持して方向未確定、DTLXの診断基準で登録方向を回収した。
[実データと独立シミュレーション、図と資源計測](transfer_event_support_20261113.md)。

## 家族ごとの転移選択を検証（2026-11-13）

同じ初期樹からTあり・なしを通常探索し、家族ごとのjoint尤度差でTありの
解を選ぶ方式を検証した。独立480家族の転移なし2群では、2 natで偽陽性が
DTL 84/240→23/240、DTLX 62/240→5/240。まれな転移を含む2群では
方向付きT2の正解がDTLで7件、DTLXで13件減った。植物の *Cuscuta*
100対照では偽陽性がDTL 16→3、DTLX 4→1。DTLで自然正例CYP81Qを
取りこぼした。開発と独立確認の採用基準を満たさず、試作として記録した。
既定版の常設5手法は厳密キーと出力inventoryを照合した560件すべて成功。
[全6基準手法と選択2方式、実行時間、図](rare_transfer_gate_20261113.md)。

## MADと省メモリ・数値修正を統合した版（0.1.31-dev、2026-11-13）

常設のDNA JCパネルは20独立家族・112入力。各入力1 CPU、60秒、aioiは最大
50万評価。aioi 336件を統合版で新規実行し、GeneRax 224件は2026-11-12の
実行キーと全出力を照合して再利用した。560件すべて成功し、partial・failed・
timeout・missingは各0。MADを使わない常設比較では、統合前と全560件の樹と
RF、およびaioi 336件の目的値、探索軌跡、調停状態、評価回数が一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.2787 |
| GeneRax DTL | .0981 | .2178 | 11.3276 |
| aioi DL | .1336 | .2947 | 6.6356 |
| aioi DTL | .1046 | .3008 | 6.6473 |
| aioi DTLX | .0866 | .9207 | 8.2824 |

![常設5手法の家族単位RF・wall・ピークRSS](validation/aioi-0.1.31-delivery-20261113/standing-five-methods.png)

表は家族均等平均。図は家族ごとの平均を観測単位とし、1.5 IQRのひげで
表示範囲を決めた。wallは線形軸。集計には全観測を使った。実行日は
手法間で異なるため、時間差は参考値。
[実行監査](validation/aioi-0.1.31-delivery-20261113/standing-audit.json) ·
[統合前との対応比較](validation/aioi-0.1.31-delivery-20261113/standing-paired.json) ·
[図のPDF](validation/aioi-0.1.31-delivery-20261113/standing-five-methods.pdf)

## アミノ酸の枝尤度を高速化した後（2026-11-12）

常設のDNA 112入力・20家族で、560件すべて成功した。partial・failed・timeout・missingは
各0。aioi 336件は新規実行、GeneRax 224件は同日のキーと出力を照合して再利用した。
全560件の樹・RFと、aioi 336件の目的値・探索軌跡・調停状態は基準と一致した。
aioiの各手法の対応CPU中央値比は1.000だった。

| 手法 | 正規化RF ↓ | wall（秒）↓ | RSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.2787 |
| GeneRax DTL | .0981 | .2178 | 11.3276 |
| aioi DL | .1336 | .3034 | 6.6680 |
| aioi DTL | .1046 | .3108 | 6.7074 |
| aioi DTLX | .0866 | .9469 | 8.2271 |

表は家族均等平均。アミノ酸の高速化は、別のLG+G4とWAGの計時で確認した。

![常設5手法の家族単位RF・実行時間・ピークRSS](validation/standing-boxplots-20261112/standing-five-methods.png)

図の各箱は20家族の平均値を観測単位とする。描画範囲は1.5 IQRのひげから求め、
実行時間は線形軸。表の集計には全家族を使った。
[対応比較](validation/aa-outside-tip-20261112/standing-paired.json) ·
[監査](validation/aa-outside-tip-20261112/standing-audit.json) ·
[アミノ酸の対応比較](accuracy_sprint_20261112.md#15-アミノ酸の枝尤度で一意に観測された姉妹葉を使う) ·
[図のPDF](validation/standing-boxplots-20261112/standing-five-methods.pdf)

## 1葉の根支持修正後（2026-11-12）

常設112入力・20家族の560件すべてが成功。partial・failed・timeout・missingは各0。
aioi 336件は新規実行、GeneRax 224件は同日の実行キーと出力照合で再利用。
全560件の樹とRF、aioi 336件の目的値・探索軌跡・調停状態が基準と一致した。
今回の診断を直接検証する1葉ケースは別に実行した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | RSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.2787 |
| GeneRax DTL | .0981 | .2178 | 11.3276 |
| aioi DL | .1336 | .2981 | 6.5839 |
| aioi DTL | .1046 | .3073 | 6.6208 |
| aioi DTLX | .0866 | .9261 | 7.9642 |

表は家族均等平均。常設比較では両腕で根支持を無効にした。
[対応比較](validation/singleton-root-support-20261112/standing-paired.json) ·
[監査](validation/singleton-root-support-20261112/standing-audit.json) ·
[1葉のCLI比較](validation/singleton-root-support-20261112/singleton-cli.json)

## 時間付きDTLの非空観測確率修正後（2026-11-12）

同じ常設112入力・20家族で560/560件成功。partial・failed・timeout・missingは各0。
aioi 336件は新規に実行し、GeneRax 224件は直前の比較から実行キーと出力を照合して再利用した。
基準と全560件の樹・RFが一致し、aioiの336件では目的値・探索軌跡・調停状態も一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | RSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.2787 |
| GeneRax DTL | .0981 | .2178 | 11.3276 |
| aioi DL | .1336 | .2927 | 6.6103 |
| aioi DTL | .1046 | .2981 | 6.6551 |
| aioi DTLX | .0866 | .9075 | 8.2986 |

表は家族均等平均。常設比較は時間なしのモデルを使う。実行時刻が異なるため、
wall差は今回の時間付きモデル修正による高速化の根拠にはならない。
[対応比較](validation/dated-rare-detection-20261112/standing-paired.json) ·
[監査](validation/dated-rare-detection-20261112/standing-audit.json)

## 極短枝の数値修正後（2026-11-12）

Apple M2 Maxの1 CPU、1入力あたり60秒上限、aioi総評価上限50万で、
凍結した112入力・20家族を比較した。候補・基準はそれぞれ560/560件成功。
partial・failed・timeout・missingは各0。候補の560件と基準のaioi 336件は
新規に実行した。基準側のGeneRax 224件は、同日に候補側で得た結果を
実行キーと全出力の照合後に再利用した。候補と基準の全560件で樹のバイト列と
RFは一致し、aioi 336件では目的値・イベント・探索軌跡も一致した。

| 手法 | 正規化RF ↓ | wall（秒）↓ | RSS（MiB）↓ |
|---|---:|---:|---:|
| GeneRax DL | .1300 | .2060 | 11.2787 |
| GeneRax DTL | .0981 | .2178 | 11.3276 |
| aioi DL | .1336 | .3200 | 6.6791 |
| aioi DTL | .1046 | .3339 | 6.7146 |
| aioi DTLX | .0866 | 1.0062 | 8.2248 |

表は候補実行での家族均等平均。候補/基準の対応CPU時間中央値比は順にaioi DL
1.000、DTL 1.000、DTLX 1.016。実行ブロックは候補、基準の順だった。
[対応比較](validation/short-branch-20261112/standing-paired.json) ·
[候補監査](validation/short-branch-20261112/standing-candidate-audit.json) ·
[基準監査](validation/short-branch-20261112/standing-baseline-audit.json)

## DTLの局所再推定を調べる独立パネル（2026-11-12）

常設比較とは別に、合成240家族で通常aioi DTL、近傍1樹形の再推定付きDTL、
GeneRax DTLを比較した。720枠すべて成功。再推定で変化した返却結果は
0/240で、製品版の比較表は更新していない。[設計と成績](accuracy_sprint_20261112.md)

## 魚類120家族の通常探索（2026-11-12）

常設の真値比較と別に、WGDコピー参照付き魚類120家族を6手法で評価し、
720/720件が成功した。初期樹で成立した65家族の近傍四分木105件は
全手法で維持された。A/BコピーF1はaioi DL 93.87%、DTLX 83.45%、
DTL 74.29%、GeneRax DL 93.73%、DTL 49.17%。参照はシンテニー由来。
[全6手法の実測・図](synteny_sprint_20261113.md#14-魚類の通常探索で失われる近傍支持)

## 酵母158家族でのシンテニー追試（2026-11-12）

先行23家族を除いたYGOBの158家族で、GeneRax DL/DTLとaioi DL/DLX/DTL/DTLXの
通常探索948件がすべて成功した。アンカー両端を除いた主評価は42家族61ペア。
シンテニー追加でaioi DL・DTL・DTLXのD分割が変わった家族は各0/158。
主評価のF1はそれぞれ87.8%、84.8%、91.4%で同じだった。aioi DLXは92.3%。
全ラベル付き238ペアでも各モデルのシンテニー追加効果は0だった。
[設計・実測・図](locuskit_synteny_real_yeast_20261112.md)

## LOCUSKIT近傍表による代表履歴の再選択（2026-11-12）

独立シミュレーション120家族とWGD位相付き酵母23家族で、通常探索6手法と
固定G後のシンテニー再選択を比較した。シミュレーションの証拠端点を除いた
D F1は70.87%から72.42%、差の対応付き95%区間は0.00～5.29ポイント。
改善は1家族で、酵母のD分割は両観測条件で同じだった。試作は採用基準未達。
同じ証拠でDLとDTLも追試した。DLのD分割は全入力で一致し、DTLの
シミュレーションD F1は65.89%から67.09%（95%区間 −1.47～5.47ポイント）。
酵母のD分割はDL・DTLとも一致した。
[設計・手法別結果・図](locuskit_synteny_benchmark_20261112.md)

## 周辺シンテニーの1ペアを使う試作（2026-11-12）

独立シミュレーション120家族と各種1コピー酵母23家族の固定G上で、外部証拠の有無だけを変えた。入力の両端を除いた全コピーシミュレーションではD再現率73.4%から75.1%、precision 81.2%から80.4%。各種1コピーのD回収は0のままだった。証拠を入力できた酵母22家族では、Dが他の説明に追いつくための中央値9.75 natに対し、単一観測は2.94 natだった。[設計・対照・結果](synteny_anchor_trial_20261112.md)

## DCS加点によるDTLX代表履歴の選択試験（2026-11-11）

標準Viterbiと同じD数・0.25 nat以内の候補にDCSを弱く加点した。酵母46入力と新規シミュレーション120家族の166/166件で履歴は変わらず、precision・recallの採用基準を満たさなかった。各種1コピーの酵母では全23家族のD/T/L推定値が0。固定GでD/T/Lを正、etaを0.5にした診断でも、正解Dを表現できる21家族すべてで、Tを含む履歴とXを含む履歴がそれぞれ正解Dの最大log weightを上回った。[条件、全結果、図](duplication_dcs_trial_20261111.md)

## 酵母WGD由来コピーの実データ評価（2026-11-11）

独立フランク証拠でコピーの由来を確認できた23家族を使い、全コピーと各種1コピーの両条件で通常探索を実行した。GeneRax DL/DTLとaioi DL/DLX/DTL/DTLXの276/276件が成功。各種1コピーではGeneRax DLとaioi DLが同じ15/23家族で両コピー群を完全回収し、残る4手法は0/23。全コピーではaioi DTLXが異なるコピーの22/98ペア、aioi DTLが18/98ペアをDで分離した。差は1家族に由来し、完全回収と同一コピーの偽陽性率は同じだった。[設計、結果、図と実行記録](yeast_duplication_20261111.md)

## 自然界で起きたHGTの実データ評価

今後の自然HGT評価は *Alloteropsis* と *Cuscuta* を対象とする。実験的形質転換の *Bacillus* データは比較対象から外し、過去の結果は実験データとして保存する。
正例5ブロック・垂直継承対照48家族を使った別枠の6手法比較は636/636件成功。通常探索でaioi DTLXはaioi DTLと同じ正例を回収し、偽陽性が出た対照は各群で1家族少なかった。固定樹の比較は補足に掲載する。
[植物2群の方向付き再現率・対照偽陽性率・図](natural_hgt_benchmark_20261111.md#6手法の先行比較結果)。

## 末端部分尤度を圧縮した公開版（0.1.30-dev、2026-11-11）

公開するRelease実行物で常設5手法をApple M2 Max上で新規実行した。
112入力・20家族、各60秒上限、1 CPU、aioi総評価上限50万。全560件成功。
partial・failed・timeout・missing・再利用は0。RF・wall・RSSは家族を等しく重み付けした平均。

| 手法 | 成功 / 予定 | RF ↓ | wall秒 ↓ | peak RSS MiB ↓ |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.1300 | 0.1907 | 11.27 |
| GeneRax_DTL | 112/112 | 0.0981 | 0.1981 | 11.31 |
| aioi_DL | 112/112 | 0.1336 | 0.3006 | 6.66 |
| aioi_DTL | 112/112 | 0.1046 | 0.3085 | 6.69 |
| aioi_DTLX | 112/112 | 0.0866 | 0.9418 | 8.28 |

大規模多カテゴリの省メモリ効果は、別の1,000〜1,200配列の尤度・枝長微分試験で測定した。
[大規模計測](native_tip_compaction_20261111.md) ·
[常設の全560行](validation/native-tip-compaction-20261111/standing-results.csv) ·
[集計](validation/native-tip-compaction-20261111/standing-summary.json)。

<!-- BEGIN MAD PUBLICATION 20261110 -->
## MAD公開候補の常設比較（0.1.29-dev、2026-11-10）

MADの変更を切り出したRelease実行物を `fair_compare.py --aioi` に指定した。MADなしの20独立家族・
112入力、1 worker、wall上限60秒、aioiは総評価上限50万。全560件を同じホストで新規計測し、
partial・failed・timeout・missingは各0件だった。

| 手法 | 成功 / 入力 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | .1300 | .0628 | .1779 | 11.2605 |
| GeneRax DTL | 112 / 112 | .0981 | .0466 | .1843 | 11.3085 |
| aioi DL | 112 / 112 | .1336 | .0667 | .2843 | 6.7075 |
| aioi DTL | 112 / 112 | .1046 | .0510 | .2925 | 6.7240 |
| aioi DTLX | 112 / 112 | .0866 | .0426 | .9070 | 8.2977 |

研究時の複合ソースでの常設比較とは、樹と目的関数が541/560件、精度指標が556/560件で一致した。
この常設比較はMAD ONの性能比較とは別であり、実時間はそれぞれの実行物・測定時刻の記録である。
[集計と実行条件](validation/mad-publication-20261110/standing.json)・
[全実行行](validation/mad-publication-20261110/standing-results.csv)。
<!-- END MAD PUBLICATION 20261110 -->

<!-- BEGIN DEFAULT MAD NEWTON 20261110 -->
## MADのNewton既定化後の常設比較（2026-11-10）

最終Release（SHA-256 `76fd421ad0991c4cf7412f26110e92776689c2140a5ac41422312b1ea6f024f3`）を
`fair_compare.py --aioi` に指定した。MADなし、20独立家族・112入力、1 worker、wall上限60秒、
aioiは総評価上限50万。全560件成功。partial・failed・timeout・missingは各0件で、
樹のSHA・目的関数・精度指標は前版と全件一致した。

| 手法 | 成功 / 入力 | 再利用 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | .1300 | .0628 | .1756 | 11.2572 |
| GeneRax DTL | 112 / 112 | 112 | .0981 | .0466 | .1816 | 11.3051 |
| aioi DL | 112 / 112 | 0 | .1332 | .0664 | .2090 | 6.5553 |
| aioi DTL | 112 / 112 | 0 | .1057 | .0510 | .2222 | 6.5900 |
| aioi DTLX | 112 / 112 | 0 | .0877 | .0428 | .6231 | 8.2288 |

GeneRaxの224件は同一ホストの2026-11-10 11:33–11:36 JST計測を厳密キーと出力インベントリで照合した。
aioiの336件は13:37–13:40 JSTに新規計測した。epochは `mad-rooting-default-20261110`。
記録は `~/.cache/aioi/mad-rooting-20261110/newton-independent-v1/five/` に保存した。
MAD ONでの性能は[独立108家族のNewton対Brent比較](mad_newton_independent_20261110.md)を参照。
<!-- END DEFAULT MAD NEWTON 20261110 -->

<!-- BEGIN MAD NEWTON 20261110 -->
## MAD Newton実装後の常設比較（2026-11-10）

最終Release（SHA-256 `350b167279578370ce0f4554d62758d936844b4862cdcf9d563a8b5e00e1c279`）で
`fair_compare.py --aioi` を実行した。MADなし、20独立家族・112入力、1 worker、wall上限60秒、
aioiは総評価上限50万。560件全件成功、partial・failed・timeout・missingは各0件。
樹のSHA・目的関数・精度指標は前版と全件一致した。

| 手法 | 成功 / 入力 | 再利用 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | .1300 | .0628 | .1756 | 11.2572 |
| GeneRax DTL | 112 / 112 | 112 | .0981 | .0466 | .1816 | 11.3051 |
| aioi DL | 112 / 112 | 0 | .1332 | .0664 | .2151 | 6.6713 |
| aioi DTL | 112 / 112 | 0 | .1057 | .0510 | .2372 | 6.7024 |
| aioi DTLX | 112 / 112 | 0 | .0877 | .0428 | .6483 | 8.2394 |

GeneRaxの224件は2026-11-10 11:33–11:36 JSTの同一ホスト計測を厳密キーと出力インベントリで照合した。
aioiは12:57–13:00 JSTの新規計測。epochは `mad-rooting-default-20261110`、記録は
`~/.cache/aioi/mad-rooting-20261110/newton-v1/five/`。MAD ONの枝長探索は別の
[120家族の対応比較](mad_newton_20261110.md)で検証した。
<!-- END MAD NEWTON 20261110 -->

<!-- BEGIN MAD BRENT SPEED 20261110 -->
## Brentの両端再利用後の常設比較（2026-11-10）

`fair_compare.py --aioi` に最終Release（SHA-256 `80527d606b670545be603b75ae32ff17df609cf1148ad4664063099389140e17`）を渡した。
MADなしの常設条件、20独立家族・112入力、1 worker、入力ごとのwall上限60秒、aioiは総評価上限50万。
560件すべて成功し、partial・failed・timeout・missingは各0件。樹のSHA、目的関数、精度指標は前版と全件一致した。

| 手法 | 成功 / 入力 | 再利用 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | .1300 | .0628 | .1756 | 11.2572 |
| GeneRax DTL | 112 / 112 | 112 | .0981 | .0466 | .1816 | 11.3051 |
| aioi DL | 112 / 112 | 0 | .1332 | .0664 | .2157 | 6.5946 |
| aioi DTL | 112 / 112 | 0 | .1057 | .0510 | .2296 | 6.6554 |
| aioi DTLX | 112 / 112 | 0 | .0877 | .0428 | .6488 | 8.2686 |

GeneRaxの224件は、同一ホストで2026-11-10 11:33–11:36 JSTに測った実行キーと出力インベントリの一致分。
aioiの336件は12:38–12:40 JSTの新規計測。家族を等しく重み付けしたaioiのwall平均は前版の別時刻の測定より
1.5–2.8%高かった。epochは `mad-rooting-default-20261110`。全行はローカルの
`~/.cache/aioi/mad-rooting-20261110/brent-v1/five/` に保存した。
MADの時間差は[同じ120家族を同時期に計測した比較](mad_brent_speed_20261110.md)に示す。
<!-- END MAD BRENT SPEED 20261110 -->

<!-- BEGIN MAD ROOTING SPEED 20261110 -->
## MAD高速化後の常設比較（2026-11-10）

最終Releaseバイナリ（SHA-256 `b0d51d3ce68b23a7d901ffb929cc3c87c85baf752b456cdd1c354d2a5eaf5922`）を
`fair_compare.py --aioi` に渡し、下のMADなし常設条件で再比較した。20独立家族・112入力、
1 worker、入力ごとにwall上限60秒、aioiは総評価上限50万。平均は家族を等しく重み付けする。
560件すべて成功し、partial・failed・timeout・missingは各0件。樹のSHA・目的関数・精度指標は
高速化前の常設比較と全560件で一致した。

| 手法 | 成功 / 入力 | 再利用 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | .1300 | .0628 | .1756 | 11.2572 |
| GeneRax DTL | 112 / 112 | 112 | .0981 | .0466 | .1816 | 11.3051 |
| aioi DL | 112 / 112 | 0 | .1332 | .0664 | .2119 | 6.6280 |
| aioi DTL | 112 / 112 | 0 | .1057 | .0510 | .2263 | 6.6860 |
| aioi DTLX | 112 / 112 | 0 | .0877 | .0428 | .6313 | 8.4062 |

GeneRaxの224件は、同一ホストの2026-11-10 11:33–11:36 JSTの計測を厳密な実行キーと
出力インベントリの照合後に再利用した。aioiの336件は12:21–12:23 JSTの新規計測。
epochは `mad-rooting-default-20261110`。記録はローカルの
`~/.cache/aioi/mad-rooting-20261110/speed-v1/five/` に保存した。
共通の時間上限と消費時間は別である。これとは別に、同じ120家族の根探索付きDTLで
aioiとGeneRaxのON/OFFを全条件新規計測した。[MAD高速化の比較図と詳細](mad_rooting_speed_20261110.md)。
<!-- END MAD ROOTING SPEED 20261110 -->

<!-- BEGIN MAD ROOTING 20261110 -->
## MAD実装後の常設比較（2026-11-10）

`fair_compare.py --aioi` にMAD実装後のReleaseバイナリを渡し、常設のMADなし条件を実行した。
20独立家族・112入力、1 worker、入力ごとにwall上限60秒。aioiの総評価上限は50万で、
GeneRaxは固有の停止規則を使う。時間は消費時間の計測値で、共通の上限とは別である。
全560実行が成功し、部分終了・失敗・タイムアウト・欠損は各0件だった。
前回の常設比較と全560件で樹のSHA・目的関数・樹精度指標が一致した。

| 手法 | 成功 / 入力 | 再利用 | RF ↓ | Quartet誤り ↓ | Wall秒 ↓ | Peak MiB ↓ |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | .1300 | .0628 | .1756 | 11.2572 |
| GeneRax DTL | 112 / 112 | 112 | .0981 | .0466 | .1816 | 11.3051 |
| aioi DL | 112 / 112 | 0 | .1332 | .0664 | .2119 | 6.5849 |
| aioi DTL | 112 / 112 | 0 | .1057 | .0510 | .2238 | 6.6033 |
| aioi DTLX | 112 / 112 | 0 | .0877 | .0428 | .6265 | 8.2183 |

GeneRaxの224件は2026-11-10 11:33–11:36 JSTに同じホストと条件で計測し、実行キーと
出力インベントリの照合後に再利用した。aioiの336件は最終バイナリで新規計測した。
実行epochは `mad-rooting-default-20261110`。最終バイナリのSHA-256は
`d53e1d122cc5f52c5df3c4d3f2ae26b0593b57d9b2db31b138b547a3df7c98c9`。
全行と条件はローカルの `~/.cache/aioi/mad-rooting-20261110/five-final/` に保存した。
<!-- END MAD ROOTING 20261110 -->

<!-- BEGIN BENCHMARK EVIDENCE PUBLICATION 20261029 -->
The [0.1.28-dev evidence publication](benchmark_evidence_publication_20261029.md)
adds the historical48-family, independent120-family and empirical200-family
readouts measured with0.1.24-dev. The historical standing comparison immediately
below is measured0.1.27-dev evidence. No0.1.28 timing rerun is claimed.
<!-- END BENCHMARK EVIDENCE PUBLICATION 20261029 -->

<!-- BEGIN EFFICIENCY PUBLICATION 20261029 -->
## 件数上限判定修正の公開検査（0.1.27-dev、2026-10-29）

Release native79、reference有効99、scalar79、macOS ASan/UBSan79とinstalled空PATH版契約が通過。
最終実行物で常設全5手法560/560成功・reuse0、前日の修正版と336 native科学出力/樹/trace一致。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1749 |
| GeneRax_DTL | 112/112 | 0.1816 |
| aioi_DL | 112/112 | 0.2863 |
| aioi_DTL | 112/112 | 0.2927 |
| aioi_DTLX | 112/112 | 0.8987 |

[条件・限界・検査](efficiency_publication_20261029.md) · [証拠](validation/efficiency-publication-20261029/summary.json)。Linux CIはpush後に別確認する。
<!-- END EFFICIENCY PUBLICATION 20261029 -->

<!-- BEGIN EFFICIENCY THREE 20261028 -->
## 追加効率化3案の検証（2026-10-28）

部分木保持・選択的転送先平均・観測利用率によるRAM再配分を個別に検証し、3案の既定採用は見送った。
件数だけ増えたinside cacheを拡張予算と扱わない不備を修正。50種/100配列/100DNA sitesの独立確認でDTL約5.5倍、DTLX約2.8倍、出力・探索履歴一致。
全体推論、固定評価数prefix、2000×5000AA配列評価、打切り試験を分けて記録した。
各候補の実binaryで常設112入力/20family・全5手法を更新し、全inventory/source/科学出力/RSSを独立監査。
[結果・母数・限界](efficiency_three_20261028.md) · [監査](validation/efficiency-three-20261028/summary.json)。
<!-- END EFFICIENCY THREE 20261028 -->

<!-- BEGIN MEMORY BUDGET FINAL 20261027 -->
## RAM予算・workspace再利用・均等な末尾block（0.1.26-dev）

Release native79、reference20、ASan/UBSan79、installed empty-PATH契約が通過。
最終AAのDTL/DTLX完全推論16/16success・8/8科学比較exact。対応wall比はDTL0.8581 / DTLX0.8573。
最終実行物の常設560/560success・reuse0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1710 |
| GeneRax_DTL | 112/112 | 0.1771 |
| aioi_DL | 112/112 | 0.2854 |
| aioi_DTL | 112/112 | 0.2933 |
| aioi_DTLX | 112/112 | 0.8987 |

[修正・比較・RAM・全状態と限界](memory_budget_uniform_tail_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。
<!-- END MEMORY BUDGET FINAL 20261027 -->

<!-- BEGIN MEMORY BUDGET AUDIT 20261027 -->
## RAM制御・block再利用の初回候補（0.1.26-dev）

Release native79、reference20、ASan/UBSan79、installed empty-PATH契約を通過。
対応256実行は244success/12partial、128/128科学比較exact。partialは固定予算のprefixである。
常設5手法560/560success・reuse0、partial/failed/timeout/missing/unavailable/late-output/cache-error各0。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1732 |
| GeneRax_DTL | 112/112 | 0.1807 |
| aioi_DL | 112/112 | 0.2896 |
| aioi_DTL | 112/112 | 0.2965 |
| aioi_DTLX | 112/112 | 0.9110 |

[修正・速度・RAM・全状態と限界](memory_budget_audit_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。
<!-- END MEMORY BUDGET AUDIT 20261027 -->

<!-- BEGIN DP REUSE CACHE 20261027 -->
## DP再計算・cache検証の共通5手法更新（2026-10-27）

既存ソースを固定し、DTL/DTLXの全体時間を比較。初回280/280成功・出力一致。独立確認と大規模8枠の打切りを全て保持。
製品へのprototype採用はなく、既定設定は維持。native71/71、全inventory/科学出力監査と既存112入力・20family・全5手法の新規比較を実行。

| 方法 | 状態 | family平均wall秒 |
|---|---|---:|
| GeneRax_DL | {'success': 112} / 112 | 0.1757 |
| GeneRax_DTL | {'success': 112} / 112 | 0.1830 |
| aioi_DL | {'success': 112} / 112 | 0.2880 |
| aioi_DTL | {'success': 112} / 112 | 0.2943 |
| aioi_DTLX | {'success': 112} / 112 | 0.9055 |

[候補別・独立確認・全状態・限界](dp_reuse_cache_20261027.md) · [機械可読の監査](validation/dp-reuse-cache-20261027/summary.json)。
<!-- END DP REUSE CACHE 20261027 -->

<!-- BEGIN LARGE RUNTIME 20261027 -->
## 大きい入力のwhole-command比較（2026-10-27）

前回検証済みinstalled7fa4ae40…を明示し、3つの固定size-stress入力に全5手法を新規実行した。
DNA JC100 sites/100 patterns、共通の生成balanced初期木（NJではない）、1worker、seed0、60秒wall。
aioiは評価上限10^9、100rounds/SPR5/K24、cache既定。通常112入力の500000評価回帰とは別suiteである。

| 方法 | 50種/100gene（3反復中央値） | 200種/500gene（1反復） | 1000種/10000gene（1反復） |
|---|---:|---:|---:|
| GeneRax DL | 1.452秒・success3/3 | 49.662秒・success1/1 | >60秒・timeout1/1 |
| GeneRax DTL | 1.563秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DL | 2.922秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DTL | 2.342秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DTLX | 8.204秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |

25/25枠実行、16success/9timeout、partial/failed/missing/unavailable/late-output/cache-error/output-error0、reuse0。
50/100の対応時間比中央値はaioi DTL/GeneRax DTL1.480、DTLX/GeneRax DTL5.411。
大きい2条件はDTL/DTLXの完了時間比を出せず、同じ60秒を同じ速度と解釈しない。
各サイズ1入力で合成sequenceの性能試験であり、一般的な速度・精度優位は主張しない。
共通wall上限は同じ消費CPU、評価回数、探索量ではない。初回の引用ラベル不受理・低評価上限試行は別に保全した。
独立監査は25key/inventory/resources、RF32、GeneRax契約7、native JC/schema/final-DTL9を通過。
[条件・全状態・RSS](large_runtime_comparison_20261027.md) ·
[再現suite](../benchmarks/large_runtime_20261027/README.md) ·
[監査](validation/large-runtime-20261027/summary.json)。
<!-- END LARGE RUNTIME 20261027 -->

<!-- BEGIN DTLX SPEED VALIDATION 20261027 -->
## DTLX速度案は未採用、最小LRU復元修正後（2026-10-27）

実installed binaryによる常設112入力/20family・全5手法の新規比較。560/560正常、共通112/112、
reuse/import0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。
高速化prototypeは入れず、既存map型LRUの確保失敗時rollbackだけを修正した最終版である。

| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.1990 | 11.28 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.1997 | 11.32 |
| aioi_DL | 112/112 | 0.133551 | 0.3159 | 6.75 |
| aioi_DTL | 112/112 | 0.104577 | 0.3112 | 6.78 |
| aioi_DTLX | 112/112 | 0.086614 | 0.9563 | 8.31 |

ML/JC、seed0、1thread、60秒whole-command上限、aioi評価500000/100rounds/K24/SPR5、各入力1反復。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間・CPU・評価数ではない。
旧時点との時間差を修正の因果的速度効果と解釈しない。固定workのage内蔵試作は約6%短縮したが、
対応した完了推論96コマンドは約1.14%差で3%採用基準未達だったため、製品へ採用していない。
独立監査は560 execution keys/inventories/resources、RF1120、GeneRax契約224、
native JC/schema/default/final-DTL336を通過。最大独立JC差1.18e-11。
[全条件・採否・制約](dtlx_speed_validation_20261027.md) ·
[実行suite](../benchmarks/dtlx_speed_validation_20261027/five_suite.json) ·
[最終監査](validation/dtlx-speed-validation-20261027/summary.json)。
<!-- END DTLX SPEED VALIDATION 20261027 -->

<!-- REAL YEAST DIAGNOSIS 20261028 -->
## Follow-up: distinguish gene-tree prediction from history orthology (2026-10-28 JST)

The [post hoc200-family diagnosis](real_yeast_diagnosis_20261027.md) preserves
the registered common-G/DL endpoints below, but identifies their interpretation
limit for T/X models. From reported speciation events, reference ortholog F1 is
GeneRax DL70.47%, DTL74.00%; aioi DL71.90%, DLX74.00%, DTL74.52%, DTLX76.23%.
These are external-reference agreements, not true event accuracy or replacement
preregistered endpoints. The T models gain recall while losing precision; e.g.
aioi DL→DTL recall79.45→88.27%, precision70.73→66.75%. Predictive generalization
remains a separate concern, especially the original DLX held-out deficit.

Fixed-state probing confirms an optimizer weakness:174/1200 native DTL fits
(30 full,144 CV;88 of200 families) score below their matched DL state. All174
and20 deterministic controls were rescored under DL and DTL at T=0. All388
calls succeeded; boundary score difference0, maximum original-state replay
error3.64e-12. Retaining the achieved DL state is therefore a concrete proposed
DTL improvement, not an already implemented accuracy/runtime gain. DLX and
DTLX already retain their non-X boundaries in all1200 fits per model here.

No new inference optimizer or native source changes.66800 archived members are
held in one compressed-BLOB SQLite; a second DB retains fixed-probe stdout.
No archive members or per-evaluate outputs were expanded onto shared storage.
Independent verification covers1200 S-event histories,149 intervals,36 boxes,
and all66800 BLOB hashes. Historical simulator studies remain separate.

<!-- REAL YEAST 20261027 -->
## Registered real-yeast comparison, 0.1.24-dev (2026-10-27 JST)

The separate [200-family empirical study](real_yeast_benchmark_20261027.md)
compares GeneRax DL/DTL, aioi DL/DLX/DTL/DTLX and sequence-only IQ-TREE2.4.0.
YGOB-derived POInT yeast CDS and synteny phasing are external evidence, not
complete event truth. The prospectively selected sample contains100 single-copy
and100 multi-copy families from11 genomes; four additional pilot families are
disjoint. One DTLX setting; common WAG/alignment/NJ starts, one pinned CPU,
180s whole-command ceilings, fresh executions for every method.

All15400 inference commands succeeded (1400 warmups and14000 measured/profile
commands). Shirokane Grid Engine array130663385 ran at most24 families on node-895a5.
Synteny-reference F1 uses all200 common families: GeneRax DL70.47%, DTL60.27%;
aioi DL71.90%, DLX67.58%, DTL60.90%, DTLX60.50%; IQ-TREE50.75%.
Corresponding mean wall times are2.32/2.27/4.74/9.95/4.67/9.90/4.60s,
after taking each family's median of three measured full-data runs.

All14000 auxiliary train/test processes exited successfully. Frozen exact
branch equality passed6991/7000 folds; nine IO-precision differences of at most
4e-10 remain visible as evaluation errors. Prediction's primary common cohort
is198 families; a separate200-family rounding sensitivity preserves the mean
contrast directions. Six preregistered contrasts use99.1667% family-bootstrap
intervals. DLX−DL is lower for F1 and held-out prediction; DTLX−DTL and aioi
DTL−GeneRax DTL intervals include0. No equivalence or true T/X recall is claimed.

Independent verification reconstructed1400 final trees,343 intervals, six
primary and six block contrasts,121 box groups,15400 frozen tree hashes and200
CPU allocations. Native171 source hashes and binaries are unchanged; earlier
native71/71 and reference91/91 evidence is inherited. Point/error-bar and box
figures include denominators, linear wall axes, and no individual/outlier marks.
Historical simulation results below remain a separate suite.

<!-- RF POWER 20261027 -->
## Independent 120-family RF confirmation, 0.1.24-dev (2026-10-27 JST)

The [registered six-method study](rf_power_benchmark_20261027.md) compares GeneRax DL/DTL and aioi DL/DLX/DTL/DTLX on120 new independent families. Both50/100-site profiles have120/120 common successful families. The profiles are paired, not240 independent families. Difficulty was chosen using only NJ trees from24 separate pilot families. Exactly one standard ML DTLX configuration; penalty0, companion off.

Fresh Linux results for all six methods:4320/4320 measured commands and1440/1440 warmups succeeded. Partial/failed/timeout/late-output/output-error/missing are all0. One warmup+3 measured repetitions; accuracy uses prespecified repetition0 and runtime the family median of3 attempts. Shirokane Grid Engine array130654448 ran at most24 families concurrently on one EPYC9654 host; each family used one allocated/pinned CPU with six methods serially. Both binaries use GCC13.2 Release.120s whole-command ceilings do not match consumed CPU or likelihood counts. Native allowance10000000 evaluations/1000 rounds/K24/SPR5/seed0.

| Method · challenging50 sites | mean nRF ↓ | T2 micro F1 ↑ | D recall ↑ | X recall ↑ | family-median wall s ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 0.14534 | 0.0000 | 0.5836 | 0.0000 | 0.2893 |
| GeneRax_DTL | 0.10762 | 0.2165 | 0.5985 | 0.0000 | 0.2982 |
| aioi_DL | 0.13800 | 0.0000 | 0.6134 | 0.0000 | 0.3617 |
| aioi_DLX | 0.11129 | 0.0000 | 0.5985 | 0.2867 | 1.2602 |
| aioi_DTL | 0.10793 | 0.2340 | 0.6468 | 0.0000 | 0.6732 |
| aioi_DTLX | 0.09492 | 0.2561 | 0.6468 | 0.2238 | 3.4025 |

Paired stratified family bootstrap10000 draws: DTLX−DTL mean nRF−0.01300,98.75% interval[−0.02242,−0.00442]; DLX−DL−0.02671,[−0.04049,−0.01447]. These are the preregistered four-contrast Bonferroni intervals. aioi DTL−GeneRax DTL0.00031,[−0.01330,0.01364]. Event recall denominators: D72,T34,T2 31,Lobs74,X58 common truth-positive families; micro counts also retain truth-zero families. Mean DCS, X recall and runtime remain distinct readouts.

Independent verification:5760 exact inventories/keys,2880 rooted/unrooted RF checks,960 native likelihood states; max absolute sequence error7.96e−13 and reconciliation error1.71e−13. All repeated scientific states agree. Linux delivery passed native71/71, reference-enabled91/91, install/version. Three initial reference tests failed at the macOS identity collector; an explicit GNU collector connection repaired the benchmark helper and the full reference suite passed. Native source171 hashes still match published0.1.24.

This new16-species/12–24-gene suite is separate from the historical112-input/20-family standing regression and prior48-family refresh. Model origins/recipients/search/stopping rules differ across tools; shared-node load remains. All statuses, source/engine/input receipts, full event metrics and linear, whisker-range boxplots are linked in the readout.
Presentation-only update: the [mean-DCS readout](rf_power_mean_dcs_20261027.md) replaces relative removal selectivity in the main point and box plots. The mean within each reported-D-positive family is averaged over the common all-six subset (64/67 families); no-D is undefined. Separate final-G species-overlap means use the same75 multi-copy families and each reported reconciliation root. All120-family D counts/precision/recall accompany support. DCS is not accuracy. All1440 outputs and3437 reported-D scores were checked, and96 family-bootstrap intervals independently reproduced. Original inference, timing and registered RF contrasts are unchanged.

<!-- END RF POWER 20261027 -->

<!-- PREVIOUS SIX REFRESH 20261027 -->
## Previous six-model event benchmark, 0.1.24-dev (2026-10-27 JST)

The current [six-model readout and boxplots](dtlx_event_stability_20261027_n48.md)
replace the prior multi-variant entrypoint. GeneRax DL/DTL reuse288 exact verified
historical measured rows; aioi DL/DLX/DTL/DTLX contribute576 fresh measured rows.
One standard ML DTLX configuration (penalty0, companion off), no variant selection.
The unchanged48-family cohort has IID24/stress24; common complete families
48/48. This explicit extension is distinct from
the inherited112-input/20-family standing panel, whose historical records remain.
One warmup+3 repeats; family-level timing medians;1 worker;60s whole-command
ceiling; native10000000 evaluations/1000rounds/SPR5/seed0. Equal ceilings do not
match consumed CPU or likelihood counts. Cached GeneRax timings are not a new
contemporaneous speed control. All statuses/denominators and independent checks
are linked in the readout. Existing inputs are reused; no new independent cohort
or product inference change is claimed.
<!-- END PREVIOUS SIX REFRESH 20261027 -->


<!-- BEGIN TRAVERSAL LOCALITY 20261026 -->

## DLX/event-inference publication, 0.1.22-dev (2026-10-27 JST)

New Release executable `988eceb05d2d54a9640364232410c77c9ecab32b5d637cfedfb1565f16e2799c` refreshes the fixed inherited
112-input/20-family suite: success560/560; common/all-success112/112; reuse/import0.
Partial, timeout, failed, missing, unavailable, late-output and cache-error each0.
All methods were registered before outcomes. The experimental event companion is
off under this standing regression protocol.

| Method | success / partial / timeout / failed / missing / other | RF (lower is better) | wall seconds (lower is better) | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.190895 | 11.285 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.197219 | 11.327 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.319102 | 6.668 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.320827 | 6.694 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.999773 | 8.342 |

One repeat/input; one worker; 60s whole-command wall ceiling; native500000 counted
evaluations,100rounds/K24/SPR5/seed0. Values average within family then weight the
20 families equally. Commands are serialized on the shared M2 Max; the host is
not idle. Equal ceilings do not match consumed wall/CPU or evaluations. Rates,
recipients, origin and stopping rules differ across tools. These timings are
descriptive and do not establish a general speed advantage. This inherited panel
is not the separate historical independent event-accuracy cohort.

[Suite](../benchmarks/generax/fair_event_publication_20261027_suite.json),
[protocol](validation/event-publication-20261027/five-protocol.json),
[560 rows](validation/event-publication-20261027/five-results.json),
[summary](validation/event-publication-20261027/five-summary.json),
[independent audit](validation/event-publication-20261027/five-audit.json),
[publication validation and historical scope](event_inference_publication_20261027.md).

## Traversal locality 0.1.20-dev (2026-10-26 JST)

The actual 0.1.20-dev executable refreshes all five methods: 560/560 success, 112/112 common inputs, 20 existing families, reuse/import0. Status denominators: `{'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}`. All methods were fixed before outcomes. The panel has one repeat and 60s whole-command ceilings, 500000 native evaluations, 100 rounds/K24/SPR5/seed0. Family means receive equal weight. Equal wall ceilings do not match consumed CPU or evaluation counts and tool-specific stopping rules remain distinct. No cross-tool speed superiority or new accuracy cohort is claimed.

| Method | Success/planned | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.12999 | 0.17474 | 11.2607 |
| GeneRax_DTL | 112/112 | 0.09807 | 0.18138 | 11.3098 |
| aioi_DL | 112/112 | 0.13355 | 0.29985 | 6.5646 |
| aioi_DTL | 112/112 | 0.10458 | 0.30289 | 6.5890 |
| aioi_DTLX | 112/112 | 0.08661 | 0.91872 | 8.1285 |

[Detailed conditions, tradeoffs and evidence](traversal_locality_20261026.md).
<!-- END TRAVERSAL LOCALITY 20261026 -->

## Candidate prefix ranking (0.1.19-dev, 2026-10-26)

Actual installed binary SHA-256 `a09245e5cd0b35d39d49e56ede751a4518d21ff1225d63ea6e901e505e442960`. Host: Apple M2 Max; macOS-27.0.1-arm64-arm-64bit; one worker. Timing start dates, source/dependency fingerprints, and reuse provenance are preserved in the [delivery summary](validation/candidate-selection-20261026/delivery-summary.json).

The measured candidate includes exact prefix ranking, the CPU-factory function-type repair, and the two-condition strict-best parameter-retention repair. Separate paired timings use a matched corrected control based on published 0.1.18-dev with both correctness repairs shared; those timings are not a comparison against byte-unchanged published main ([control record](validation/candidate-selection-20261026/control-repairs.json)). Only this source's fresh receipts and successful final audits supply current pass counts. Earlier A/B/C18 failures and the initial C19 analysis-import failure remain [excluded attempts](validation/candidate-selection-20261026/validation-history.json); the [analysis repair](validation/candidate-selection-20261026/audit-import-repair.json) changed no binaries, inputs, timing rows, or numerical acceptance criteria.

112 inputs / 20 families, 560 planned slots. States: success=560, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0. Reused rows=0. Common eligible input/repetition pairs=112 across 20 families; all-success pairs=112.

| Method | Success / partial / other / planned | Reused | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 0 / 0 / 112 | 0 | 0.1300 | 0.1757 | 11.265 |
| GeneRax DTL | 112 / 0 / 0 / 112 | 0 | 0.0981 | 0.1819 | 11.308 |
| aioi DL | 112 / 0 / 0 / 112 | 0 | 0.1336 | 0.2987 | 6.645 |
| aioi DTL | 112 / 0 / 0 / 112 | 0 | 0.1046 | 0.3048 | 6.642 |
| aioi DTLX | 112 / 0 / 0 / 112 | 0 | 0.0866 | 0.9199 | 8.254 |

[Protocol](validation/candidate-selection-20261026/five-protocol.json), [all rows](validation/candidate-selection-20261026/five-results.json), [full summary](validation/candidate-selection-20261026/five-summary.json), [independent audit](validation/candidate-selection-20261026/five-audit.json).

Existing registered LG+G4+I controls:

2 inputs / 2 families, 10 planned slots. States: success=10, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0. Reused rows=0. Common eligible input/repetition pairs=2 across 2 families; all-success pairs=2.

| Method | Success / partial / other / planned | Reused | Common RF | Family-mean wall s | Family-mean peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 18.1934 | 19.242 |
| GeneRax DTL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 17.9607 | 19.719 |
| aioi DL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 15.9669 | 62.008 |
| aioi DTL | 2 / 0 / 0 / 2 | 0 | 0.0000 | 16.1970 | 61.789 |
| aioi DTLX | 2 / 0 / 0 / 2 | 0 | 0.0000 | 35.3378 | 65.320 |

[Protocol](validation/candidate-selection-20261026/five-aa-protocol.json), [all rows](validation/candidate-selection-20261026/five-aa-results.json), [full summary](validation/candidate-selection-20261026/five-aa-summary.json), [independent audit](validation/candidate-selection-20261026/five-aa-audit.json).

One worker; a common 60-second whole-command wall ceiling; aioi total counted-evaluation cap 500,000, 100 rounds, K=24, SPR radius=5, seed=0; one repeat per input. RF, wall time, and per-command peak RSS first average within each family on the common eligible set, then weight families equally. A common wall ceiling does not match consumed wall time, CPU time, or likelihood-evaluation counts. Every status and denominator is retained; verified partial outputs are explicit, while killed/late outputs are excluded from metrics. These inherited cohorts are regression/control comparisons, not a new independent accuracy cohort. Common eligible sets may include verified partial output; all-success denominators are shown separately. All non-success slots, if any, remain visible; this AA run has 0 timeouts. Any reused rows are counted above and retain their original timing provenance in the full row inventory. One-repeat panels do not establish a general speed ranking. See the [performance report](candidate_selection_performance_20261026.md) for fresh paired controls and separate historical kernel evidence.

<!-- BEGIN AA TRANSITION TRIAL 20261026 -->
## 検証記録の公開、0.1.18-dev（2026-10-26）

AA共通積再利用候補は、測定時main989f37b2で5%の速度基準を満たさず**不採用**。
本公開で計算処理は変更しない。以下は最終版表記を反映した実バイナリ
`cfe935e49805bf4643580520893e538ed1689e0b8f34a257beba820d7c6340a7` の新規測定。
既存112入力・20family、全5手法、各1反復・1worker、wall60秒上限、aioi総評価500000。
共通出力112/112、全手法success112/112。reuse/importは0。
共通組の値はfamily内平均後の20family等重み平均。共有M2 Max上の単反復であり、
速度改善や新しい精度改善の証明には使わない。共通上限は消費CPU/wall・評価回数の一致を意味しない。

| 手法 | success / partial / timeout / failed / missing / other | RF↓ | wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.172928 | 11.266211 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.178834 | 11.309570 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.299164 | 6.609180 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.301243 | 6.621289 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.915582 | 8.142090 |

560/560正常。独立監査は560の完全cache inventory・コマンド・RSS、1120のRF、
336のnative schema/予算/traceを照合。最終バイナリ336件の独立配列尤度照合も通過し、
最大絶対差は `1.1823431123048067e-11`。
候補側の別560件も全て保持し、この最終公開表に混ぜない。
候補160件・中断した旧試行・全status/母数・source/binary/library hash・再現手順は
[試験記録](aa_transition_optimization_20261026.md)、
[最終公開receipt](validation/aa-transition-delivery-20261026/final-publication.json)、
[全560行](validation/aa-transition-delivery-20261026/final-five-results.json)、
[登録protocol](validation/aa-transition-delivery-20261026/final-five-protocol.json) を参照。
<!-- END AA TRANSITION TRIAL 20261026 -->

<!-- BEGIN SEQUENCE PERFORMANCE 20261026 -->
## 配列尤度更新、0.1.17-dev（2026-10-26）

公開する実バイナリで、登録済み112入力・20family・全5手法を更新した。
全560/560枠が正常、5手法共通完走は112/112入力。各手法112/112正常で、
partial/failed/timeout/missing/unavailable/late-output/cache-errorは各0。
reuse/importは0で、過去の計時は流用していない。

| 手法 | 正常 / 予定 | 正規化非根付きRF | wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.1752 | 11.26 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.1814 | 11.31 |
| aioi_DL | 112/112 | 0.133551 | 0.2990 | 6.64 |
| aioi_DTL | 112/112 | 0.104577 | 0.3026 | 6.65 |
| aioi_DTLX | 112/112 | 0.086614 | 0.9215 | 8.33 |

値は入力内で集計してから20familyを等重み平均した。各入力1反復、seed0、
1worker/1thread、共通wall上限60秒。aioiは総評価上限500000、100rounds、
SPR半径5、candidate refinements24、ML/JC、root全探索。登録suiteのモデルと手法を維持した。
Apple M2 Max/64GiB、macOS27.0.1、Apple Clang21の新規計時で、他の日付・hostの表とは合算しない。
共通wall上限は消費時間・CPU・評価回数の一致ではなく、この1反復から速度優越性を主張しない。

独立監査は560実行キー・inventory・資源receipt、1120RF、336件のnative schema/
ML/独立JC/最終dense reconciliation、224件のGeneRax出力を確認した。
独立JC差の最大は1.18e-11。

[登録suite](../benchmarks/sequence_performance_20261026/five_suite.json) ·
[全結果と分母](validation/sequence-performance-20261026/five-results.json) ·
[計測protocol](validation/sequence-performance-20261026/five-protocol.json) ·
[独立監査](validation/sequence-performance-20261026/five-audit.json) ·
[対応比較と検証](sequence_performance_20261026.md)。
<!-- END SEQUENCE PERFORMANCE 20261026 -->

既存の無作為100 family AA、最新DNA、複雑モデルの勝敗をfamily単位で再集計した

<!-- BEGIN CSUBST PERFORMANCE 20261026 -->
## CSUBST publication refresh,0.1.16-dev (2026-10-26)

Published-base control 44c2fed7a494; actual new binary SHA256
`aed908f9787406140fcb7598160e97bcfbc6fa28110bfe3fff91f9e3ee1f35b4`. All560 planned rows are fresh (reuse/import0),
112 inputs/20 families, common pairs 112/112, statuses `{'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}`.
Every method is retained. Partial/failed/timeout/missing/unavailable/late-output/
cache-error rows are counted separately, never imputed as success.
CPU1,60s whole-command ceiling,native total cap500000/100rounds/K24/SPR5/seed0,
one repetition per input; first average within family, then equally over20 families.
A matched ceiling does not match consumed wall/CPU time or evaluations. These
one-repeat measurements do not establish inter-tool speed superiority; raw joint
likelihood is not used for ranking.

| Method | Success/planned | Common RF | Family-mean wall s | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.12999 | 0.17964 | 11.27 |
| GeneRax_DTL | 112/112 | 0.09807 | 0.18762 | 11.32 |
| aioi_DL | 112/112 | 0.13355 | 0.31746 | 6.64 |
| aioi_DTL | 112/112 | 0.10458 | 0.31840 | 6.66 |
| aioi_DTLX | 112/112 | 0.08661 | 0.96587 | 8.31 |

[Fresh readout](csubst_performance_20261026/publication/five-comparison.md) ·
[Protocol/hashes](csubst_performance_20261026/publication/five-protocol.json) ·
[Independent RF/schema/inventory audit](csubst_performance_20261026/publication/five-audit.json).
The original source epoch and its paired AA/JC inference controls remain below;
their7.3–8.7% AA gains are not measurements of this later publication base.

### Original frozen-workspace study (separate historical epoch)

## CSUBST由来のAA向け最適化後（2026-10-26 JST）

実binary `build-csubst-20261026/aioi`（SHA256 `792f3fcae2c8730fc104fe972facaf5fccab6f29ad529de5072be90eb0ff9231`）で常設112入力/20家族を新規測定した。
**560/560成功、再利用0、partial/failed/timeout/missing/unavailable/late-output各0、共通組112/112。**
CPU1、60秒whole-command上限、native総評価500000、100rounds/K24/SPR5/seed0、各入力1反復。
共通wall上限は同じ消費時間・CPU・尤度評価回数ではなく、GeneRax固有の停止規則を保持する。
raw joint likelihoodでツールを順位付けしない。共有M2 Maxホストの1反復表から速度優越性は主張しない。

| 手法 | 成功/予定 | 共通RF | family平均wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL |112/112|0.12999|0.18561|11.28|
| GeneRax DTL |112/112|0.09807|0.19300|11.31|
| aioi DL |112/112|0.13355|0.33152|6.85|
| aioi DTL |112/112|0.10458|0.32557|6.87|
| aioi DTLX |112/112|0.08661|0.97444|8.58|

family内平均の後に20家族を等重みで集計。全560 key/inventoryと資源receipt、1120独立RF、
224 GeneRax契約、336 native schema/既定JC/最終DTLを監査し、独立JC最大誤差1.18e−11。
旧結果・旧timing条件は上書きせず保存した。

別登録のAA8配列/256サイト対照は全5手法を含む48/48成功。native変更前後の全15測定組と3warmup組で
モデル・樹・trace・作業量が完全一致し、5反復のwall中央値はDL8.72%/DTL7.26%/DTLX7.36%短縮した。
これは既存1家族の速度対照であり、独立AA accuracy cohortではない。JC216コマンドの対照には
最大4.09%の遅延があり、全入力への速度改善を主張しない。局所AA workloadの独立9組確認は10.5–11.5%短縮。

[全報告と全条件](csubst_performance_20261026.md) ·
[全readout](csubst_performance_20261026/evidence/five-comparison.md) ·
[protocol/実engineとlibrary hashes](csubst_performance_20261026/evidence/five-protocol.json) ·
[独立監査](csubst_performance_20261026/evidence/five-audit.json)。
raw証拠は `benchmarks/results/csubst-20261026/{five,five-cache}/`。
<!-- END CSUBST PERFORMANCE 20261026 -->

## Final integrated delivery,0.1.14-dev (2026-10-26)

Two selected improvements are separate commits07c7527/ cfebc80 on main through
`ba7e678` (0.1.13-dev). Current main improvements and its non-fused AVX/FMA
compatibility repair are preserved. All183 compiled/product/test/schema/bundle
files match the actual installed GNU binary measured on NIGm02:
`43d1990b364c588f503a131de70c444999d70415ec112c84e17b5dccbbc50c78`.

Release63/63, references78/78, full Debug-O1 ASan/UBSan/LSan63/63
(detect_leaks1), SIMD-OFF63/63,18large-AA phases bit-identical across SIMD
ON/OFF, FMA-enabled compile probe and both installed empty-PATH contracts pass.
Disassembly has separate AVX multiply/add, no fused operation in the helper;
SIMD-OFF omits the helper. The probe uses GNU13.3; it is not a new GCC15 or
physical pre-AVX measurement.

The actual installed binary refreshes every standing all-five row:560/560
normal,112/112 complete common inputs,20families, reuse/import0. Existing
AA8/AA16 controls add9normal/1timeout; onlyAA8 is complete for allfive.
AA16DTLX reaches the unchanged60s ceiling, with no final metrics extracted.
Every method and all statuses remain; missing/failed/partial/unavailable/
late-output/cache-error counts are0. The all-five standing family means are:

| Method | Normal / planned | Normalized unrooted RF | Process seconds | Peak MiB |
|---|---:|---:|---:|---:|
|GeneRax_DL|112/112|0.13104|0.344|11.81|
|GeneRax_DTL|112/112|0.09390|0.371|11.81|
|aioi_DL|112/112|0.13355|0.503|6.28|
|aioi_DTL|112/112|0.10458|0.610|6.28|
|aioi_DTLX|112/112|0.08661|2.368|7.25|

AA8-only common values (1/2 controls; keep AA16 timeout explicit):

| Method | Normal / planned | Common RF | Common process seconds | Common peak MiB |
|---|---:|---:|---:|---:|
|GeneRax_DL|2/2|0.00000|3.901|15.00|
|GeneRax_DTL|2/2|0.00000|3.950|15.00|
|aioi_DL|2/2|0.00000|15.987|26.04|
|aioi_DTL|2/2|0.00000|16.637|26.04|
|aioi_DTLX|1/2|0.00000|35.874|27.27|

These are existing regression inputs and separate synthetic controls, not new
biological replication. Times are single-repeat shared-node observations,
one worker, common60s process ceilings;2CPUs were allocated for earlier parallel
build/tests. All inference is serial after checks; independent audits follow
timing. Equal wall ceilings do not match consumed CPU, evaluations, model or
optimizer semantics. No causal speedup or general accuracy win is inferred.

The initial independent audit fails before mathematics because its historical
helper is untracked. Failedjob21607719 is retained. Five oracle functions are
packaged verbatim; the entire audit main function is AST-identical. Resume
21608214 on the original m02/fullELF environment passes570keys/inventories,
1138independentRF,341native schema/trace/finalDTL/fresh fixed-state checks,
336independentJC and5AA/Gamma-I checks. Maximum JC/AA/fresh differences are
1.09e-11/4.18e-11/1.82e-12. No successful inference or build is repeated.
A separate report-only repair corrects the registered model/round/initial-tree
labels. All inference/key/parser/math functions remain AST-identical;
Linux11AA/model tests and16cache tests pass,570keys/seals are rechecked and
scientific aggregates are unchanged. Original reports remain in raw evidence.

The frozen large-AA baseline remains39/40normal, the historical experimental
binary40/40normal, and23/24 native pairs exact. The user stopped oldLG1000DTLX;
its final science/equivalence remain unknown. This explicit gate amendment is
preserved. Historical0.1.7large times are not source-identical0.1.14 timings.
No additional Mac or physical pre-AVX experiment is claimed.

[Complete source/check/failure/archival proof](validation/large-aa-delivery-20261026.json) ·
[Standing all-five readout](validation/large-aa-delivery-20261026/five-standing-comparison.md) ·
[Separate AA controls](validation/large-aa-delivery-20261026/five-aa-comparison.md) ·
[User cancellation amendment](validation/large-aa-user-cancellation-20261026.json).


## Large-AA frozen-baseline cancellation (2026-10-26)

OldLG1000DTLX21585200 and its unstarted audit21585201 are CANCELLED at the
user’s explicit request. Old39/40 and experimental new40/40 are normally complete
and independently audited. The unchanged v4 comparator verifies23/24 native
pairs exactly; only old34 lacks a normal result. Its final science and final
equivalence remain unknown. No partial/timeout output becomes a normal result;
all failed/resource attempts remain. The user authorized proceeding with this
explicit limitation. Two selected patches are separately committed onto main
throughba7e678;0.1.14-dev final integrated checks and actual-binary all-five
refresh complete with the retained21607719audit-import failure and successful21608214audit resume. Historical0.1.7 results
are not source-identical final-product evidence.

[Gate amendment and cancellation proof](validation/large-aa-user-cancellation-20261026.json) ·
[Full study](large_aa_full_performance_20261023.md).
[シミュレーション比較の検討](simulation_comparison_review_20261024.md)も参照。
異なるcohort・版・計時を合算せず、探索不足と目的関数の選好、速度・RAMを分けている。

## 大規模LGも5手法完走（2026-10-25 13:29 JST）

実験用0.1.7-devのLG1000 DTLX再試行が71017.79秒で正常終了し、独立監査を通過した。
新版は登録40/40件が正常・監査済み、全5手法の共通完走組は8/8入力となった。
元40試行の39正常・1 timeoutと今回の1正常を合わせた41試行を保存し、
元のtimeoutのRF/ηを補完していない。partial/failed/missingは0。
下表は同じ合成1000遺伝子・256サイト、LG+G4+Iの1/1入力で全5手法を比較する。

|手法|正規化非根付きRF↓|秒|peak MiB|
|---|---:|---:|---:|
|GeneRax DL|**0.000000**|1979.37|109.50|
|GeneRax DTL|0.001003|1868.74|114.00|
|aioi DL|**0.000000**|30591.65|884.11|
|aioi DTL|0.001003|35823.10|908.70|
|aioi DTLX|0.002006|71017.79|945.48|

DL/DTLのRFはそれぞれ同値で、DTLXはGeneRax DTLより高い。根は全手法で不正解。
生成樹から開始する規模検証用fixtureで、DTLシミュレーションではない。
Fig.5の3 family平均と合算せず、既存のFig.5/WAG表は下に測定日時付きで残す。
各1CPU/8GiB・1反復。DTLX再試行だけscheduler23h、他のLGは12hで、
モデル・精度・停止条件は変更していない。共有ノード・ELF環境・実行時刻は異なり、
観測時間の比を高速化の因果効果や等消費計算量の比較とはしない。

監査では実行キー・出力inventory・元の全ELF・command、独立RF、AA/Gamma-I、
schema/trace、最終DTL、fresh固定状態の再計算を確認し、従前39件のsealも再照合した。
旧版は39/40正常・監査済みでDTLX72h試行が実行中、native新旧一致は23/24組。
本体採用・最終比較・pushの完走条件は維持する。
[検証記録と全5手法の実行キー](validation/large-aa-full-20261025-new-lg-dtlx-complete.json)。

2026-10-25 04:36 JST追記：旧版LG1000 DTLXは23h試行もtimeoutとなった。
元の失敗を保持し、同一バイナリ・ELF環境・入力・推論条件のまま、1CPU/8GiB/72hの
別試行を開始した。両版39/40正常・監査済み、全5手法の共通完走組7/8は変わらない。
打ち切りのRFは欠損のまま。[72h資源変更・実配置の一致検査](validation/large-aa-full-20261025-baseline-dtlx-resource72.json)。

2026-10-24 20:02 JST追記：旧版のLG1000 DTLも51699.24秒・1CPU・peak889.84MiBで
正常終了し、独立監査を通過。新版と科学状態・樹・科学的trace・処理量が一致した。
両版39/40正常・監査済み、native23/24組一致。新旧LG1000 DTLXはまだ実行中で、
下記の全5手法共通入力は7/8のまま。[追加完走の検証](validation/large-aa-full-20261024-baseline-lg-dtl.json)。

## 完走した共通入力での比較（2026-10-24 16:06 JST）

実験用0.1.7-devの全40枠を再照合し、**5手法すべてが正常終了・独立監査済みの
同じ入力だけ**で集計した。共通組は7/8入力：Fig.5由来の3 family×2推定モデルと、
別枠の合成1000遺伝子・WAG。Fig.5の各モデル内では同じ3 familyを等重みで平均する。
2モデルは同じfamilyの条件違いであり、独立6 familyとは数えない。
候補2件を含む実験版で、本体への適用・pushは依然として完走条件待ち。

|手法|LG+G4+I 平均RF↓|平均秒|WAG 平均RF↓|平均秒|
|---|---:|---:|---:|---:|
|GeneRax DL|0.4265|224.41|0.1380|41.06|
|GeneRax DTL|0.1970|205.66|**0.0816**|55.31|
|aioi DL|0.2238|1032.93|0.1123|222.52|
|aioi DTL|0.2302|1291.79|0.1481|321.01|
|aioi DTLX|**0.1774**|4162.55|0.1301|1545.85|

RFは正規化した非根付きRF。各セル3/3正常・監査済み。
LGではaioi DTLXが平均最良だが、GeneRax DTLとのfamily別比較は1勝1分1敗。
WAGではGeneRax DTLが最良で、aioi DTL/DTLXはいずれも3 familyすべてでRFが高い。
この3 familyからaioiの全般的な精度優位は主張しない。

大規模の合成WAG入力は1000遺伝子・256サイト、1/1共通完走組として別に示す。
初期樹は生成樹で、DTLシミュレーションではないため、上のFig.5平均には混ぜない。

|手法|RF↓|秒|peak MiB|
|---|---:|---:|---:|
|GeneRax DL|**0.000000**|513.52|42.00|
|GeneRax DTL|0.003009|567.04|46.50|
|aioi DL|0.001003|970.89|224.18|
|aioi DTL|0.002006|1154.56|221.64|
|aioi DTLX|0.003009|5899.53|236.77|

LGの1000遺伝子入力は4/5正常・1 timeoutで共通組0/1のため、全5手法平均には含めない。
元の全40枠では39正常・1 timeout、failed/partial/missingは0。別の23h資源変更試行は
同じDTLX枠の再実行であり、正常終了・独立監査がそろうまで共通組へ加えない。

時間は各1CPU・1反復の全コマンドwall。Fig.5は各1GiB、WAG合成は各8GiB、
外部上限はいずれも21540秒で、この表の35件は正常停止している。
ノード・ELF環境・共有負荷は異なり、等消費計算量や制御した速度実験ではない。
観測時間ではGeneRaxが速いが、これらの比を実装改善の因果効果とはしない。
各正常行の独立監査/result SHA、全40出力seal、入力SHA・実行キー、実バイナリSHAを再照合した。
[入力別値・全status・検証記録](validation/large-aa-completed-five-20261024.json)。

## 大規模AAの追加完走（2026-10-24）

登録済み8入力・全5手法40枠の実験版は39/40件が正常終了・独立監査済み。
1000遺伝子・256サイトのLG+G4+I DLが30591.65秒、1CPU、peak884.11MiBで完走した。
同じ入力のDTLも35823.10秒、1CPU、peak908.70MiBで正常終了し、独立監査を通過した。
このLG入力は全5手法中4正常・1timeout（DTLX）で、全手法共通の完走組は0/1。
DTLXの12時間試行は保存し、同じ入力・モデル・探索条件・精度のまま、
1CPU・8GiB・23時間へ延ばした別試行と独立監査を投入した（待機中）。
全40枠の初回試行は39正常・1timeoutで、打ち切りから最終RFや尤度は取り出さない。
旧版はLGのDLも完走・独立監査を通過し、38/40件が正常終了・監査済み。
同じ入力の新版DLと樹・尤度・推定値・探索履歴・計算量が完全一致した。
旧版の残りはnative LG DTL/DTLXの2件。
残る計算を完了するまで、新旧の大規模完走比較や本体採用・pushの条件は満たさない。
[全5手法の途中経過と条件](large_aa_full_performance_20261023.md#external-017-dev-1000-tip-lg-completions)、
[DL検証記録](validation/large-aa-full-20261024-first-lg-native.json)、
[DTL検証記録](validation/large-aa-full-20261024-lg-dtl-native.json)、
[DTLXの資源変更と試行記録](validation/large-aa-full-20261024-resource23-retry.json)、
[旧版DLの完走・新版との一致](validation/large-aa-full-20261024-baseline-lg-dl.json)。

大規模実験の元metadataにある同時8件は全体の上限として強制されていなかった。
3配列×各4件で最大12件となり、全40枠のSlurm会計記録で同時割当のpeakは10件、
各1CPUと確認した。元の実行キーと出力sealは保存し、この条件訂正を付す。
[会計記録と訂正](validation/large-aa-full-20261024-concurrency-erratum.json)。

> 実験用0.1.7-devバイナリの5手法比較を更新した。配列側の採用候補2件を含むが、
> 本体への適用・pushは大規模40件の完走条件待ち。以下は既存の小規模cohortであり、
> 大規模比較や高速化の因果効果とは分ける。

## 実験用0.1.7-devの再検証（2026-10-24）

実バイナリSHA-256 `1d23df4bb2d7c03fa03938ae4f01565639481151a8e2e3e4f4adbd25639afa7d`。
Apple M2 Max、1プロセス・1CPUずつ、seed0、SPR5/K24、ML、1反復。
各実行wall60秒、native総評価500000/100rounds。
両DNAパネルは各112入力・20family・全5手法560/560正常終了、共通組112/112。
AA対照は既存2入力・2family・全5手法10枠中9正常終了・1timeout、共通組1/2。
全1130枠でpartial/failed/missing/cache-errorは0、再利用/importは0。
各family内を平均してからfamilyを等重みとし、異なるcohortを合算しない。

### README既定DNA

|手法|success / timeout / その他|共通組RF|共通組family平均秒|平均peak MiB|
|---|---:|---:|---:|---:|
|GeneRax_DL|112 / 0 / 0|0.12999|0.17119|11.25|
|GeneRax_DTL|112 / 0 / 0|0.09807|0.17750|11.30|
|aioi_DL|112 / 0 / 0|0.13355|0.30135|6.65|
|aioi_DTL|112 / 0 / 0|0.10458|0.30206|6.67|
|aioi_DTLX|112 / 0 / 0|0.08661|0.90588|8.39|

### 掲載DNA

|手法|success / timeout / その他|共通組RF|共通組family平均秒|平均peak MiB|
|---|---:|---:|---:|---:|
|GeneRax_DL|112 / 0 / 0|0.08101|0.15484|11.42|
|GeneRax_DTL|112 / 0 / 0|0.04610|0.16293|11.47|
|aioi_DL|112 / 0 / 0|0.07529|0.22975|6.47|
|aioi_DTL|112 / 0 / 0|0.04877|0.25836|6.43|
|aioi_DTLX|112 / 0 / 0|0.03880|0.76066|8.23|

### 既存AA対照

|手法|success / timeout / その他|共通組RF|共通組family平均秒|平均peak MiB|
|---|---:|---:|---:|---:|
|GeneRax_DL|2 / 0 / 0|0.00000|7.65213|16.73|
|GeneRax_DTL|2 / 0 / 0|0.00000|7.33648|16.34|
|aioi_DL|2 / 0 / 0|0.00000|14.15551|40.47|
|aioi_DTL|2 / 0 / 0|0.00000|14.57305|40.45|
|aioi_DTLX|1 / 1 / 0|0.00000|31.08608|41.48|

AA対照のtimeoutはAA-16のaioi DTLX。時間・RFの共通組列はAA-8だけで、打ち切りを正常終了や0へ置換していない。
全行のキー・inventory・command、独立RF、native schema/trace/独立JCまたはAA尤度/最終DTL・fresh固定状態replayを監査した。
[検証記録](validation/large-aa-full-20261024-final-two-mac-panels.json)。
同じwall上限でも消費時間・評価回数・ツール固有の停止規則は異なる。
共有ホストでの1反復であり、旧時間との比を因果的な高速化率としない。
旧0.1.6-devと入力・モデル・予算が一致する既定DNA/AA全570枠のstatusを照合し、
正常なnative341件でscores/model/search/parameter diagnostics/tree/trace/workが完全一致した。
未完了のnative1件は抽出しない。[対応照合](validation/large-aa-full-20261024-small-native-equivalence.json)。

> A separate [full-AA study](large_aa_full_performance_20261023.md) is in progress:
> eight registered inputs/40analyses;37normal/audited at15:01UTC, including all30
> Fig.5 cases and all5methods on1000-tip WAG. Three native1000-tip LG cases remain
> incomplete;4original GeneRax format failures and4exact repairs are explicit.
> Completed baseline tables and separate paired fixed-work experiments are in
> that report. They are distinct from the historical final-binary panels below;
> no optimized full-inference speed or general accuracy advantage is established.

# 5手法の共通比較

<!-- BEGIN NATIVE AA LEAF PUBLICATION 0.1.13 -->
## 2026-10-26 追加改良の公開検証（0.1.13-dev）

実0.1.13-devバイナリでstanding112入力/20family・全五手法を新規実行し、560/560 success、partial/timeout/failed/missing/other各0、reuse/import0、共通success112/112。Mac M2 Max/CPU1の科学回帰であり、Intelの速度推定ではない。各1反復、共通60秒wall、aioi総評価上限500000、SPR半径5/K24/100 rounds、seed0。平均はfamily内平均後のfamily等重み。共通wall上限は同じ消費CPU・評価回数を意味しない。

| 手法 | success / partial / timeout / failed / missing / other | 再利用 | 共通RF | quartet誤り | wall s | peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0 | 0.1300 | 0.0628 | 0.1746 | 11.2627 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0 | 0.0981 | 0.0466 | 0.1813 | 11.3059 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0 | 0.1336 | 0.0667 | 0.3080 | 6.5732 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0 | 0.1046 | 0.0510 | 0.3089 | 6.5943 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0 | 0.0866 | 0.0426 | 0.9338 | 8.2390 |

560厳密key/inventory、1120独立RF、224 GeneRaxモデル契約、336 native schema/予算/trace/最終DTL・独立JC・fresh最終状態を監査した。0.1.12の測定候補と336 native組の科学JSON・最終樹・trace・処理量がバージョン等の来歴/実行時間情報を除いて一致した。既存AA2入力の計時は以下の0.1.12記録（9 success・1 timeout）を保持し、0.1.13の新規計時へ数えない。

[全readout](validation/intel-native-leaf-push-20261026/five-comparison.md)、[実行条件](validation/intel-native-leaf-push-20261026/five-protocol.json)、[監査](validation/intel-native-leaf-push-20261026/five-audit.json)、[公開検証記録](validation/intel-native-leaf-push-20261026.json)。Intel実測と限界は[元報告](intel_native_leaf_20261026.md)を参照。過去の測定は保持する。
<!-- END NATIVE AA LEAF PUBLICATION 0.1.13 -->

<!-- BEGIN NATIVE AA LEAF 20261026 -->
<a id="native-aa-leaf-20261026"></a>
## 2026-10-26 native AA枝準備の追加改良（実測0.1.12-dev、0.1.13-dev収録）

実installed追加候補で全五手法を更新した。ここは**Mac M2 Max/CPU1の科学回帰**であり、Intelの速度比較ではない。既存112入力/20family、各1反復、共通60秒wall上限、aioi総評価上限500000、SPR半径5/K24/100 rounds、seed0。560/560 success、partial/timeout/failed/missing/other各0、共通success組112/112。

AA限定版を再buildしexecutableとlibraryが先行V2のMac engineとbyte一致したため、同じ調査で2026-10-26に新規計測した**560個の厳密key/inventoryを再利用**した。再利用の対象はV2の同一host/条件の計時で、過去の別sourceやIntel計時ではない。import0。平均はfamily内平均後のfamily等重み。共通wall上限は同じ消費CPU・評価回数を意味しない。

| 手法 | success / partial / timeout / failed / missing / other | 再利用 | 共通RF | quartet誤り | wall s | peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 112 | 0.1300 | 0.0628 | 0.1830 | 11.2700 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 112 | 0.0981 | 0.0466 | 0.1891 | 11.3162 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 112 | 0.1336 | 0.0667 | 0.3220 | 6.5925 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 112 | 0.1046 | 0.0510 | 0.3235 | 6.6053 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 112 | 0.0866 | 0.0426 | 0.9770 | 8.3029 |

既存AA LG+G4+Iの8/16taxa・2入力/2familyは全10枠を新規実行し、再利用0、9 success・1 AA16 aioi-DTLX 60秒timeout。partial/failed/missing/other各0。5手法共通success組は1/2（AA8）。共通値はAA8だけ、全attempt中央値は2入力を含む。

| 手法 | success / partial / timeout / failed / missing / other | 共通RF | 共通wall s | 全attempt wall中央値 s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 7.5775 | 18.3226 |
| GeneRax_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 7.2798 | 17.9407 |
| aioi_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 13.7180 | 21.2504 |
| aioi_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 13.5936 | 21.9433 |
| aioi_DTLX | 1 / 0 / 1 / 0 / 0 / 0 | 0.0000 | 28.7801 | 44.3918 |

独立監査570 keys/inventories、1138 RF、228 GeneRax契約、341 native schema/budget/trace/最終DTL、336独立JC、5独立AA/Gamma-I、341 fresh最終状態を通過。元bundle21 hashesとfrozen baseline2037ファイルも維持した。AA生成表冒頭の「DNA LG」は旧collectorの表示誤記で、suite/入力/実行/独立検証はAAである。

[standing全条件](validation/intel-native-leaf-20261026/five-comparison.md)、[AA全枠](validation/intel-native-leaf-20261026/five-aa-comparison.md)、[engine/library/inputと実行key条件](validation/intel-native-leaf-20261026/five-protocol.json)、[byte一致](validation/intel-native-leaf-20261026/mac-equivalence.json)、[監査](validation/intel-native-leaf-20261026/five-audit.json)。生記録は `benchmarks/results/intel-native-leaf-20261025/five-standing/`（元の新規計時）・`five-v3/`（再利用readout）・`five-cache/`、AAは `five-aa/`・`five-aa-cache/`。Intelのbaseline対応反復は[追加改良報告](intel_native_leaf_20261026.md)に分けた。過去表は保持する。
<!-- END NATIVE AA LEAF 20261026 -->

<!-- BEGIN GCC15 REPAIR 0.1.12 -->
## 2026-10-26 GCC15互換修正後（0.1.12-dev）

AVXの命令セット指定と、積和を融合しない算術規約を分離した実0.1.12-devの新規比較。既存112入力/20family・全5手法、macOS arm64/CPU1、各1反復、60秒whole-command上限、aioi総評価上限500000、SPR半径5/K24/100 rounds、seed0。560/560 success、partial/timeout/failed/missing/other各0、reuse/import0、共通success112/112。時間はfamily等重みの記述値で、Intelの速度予測に使わない。共通wall上限は同じ消費CPU・評価回数ではない。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1734 | 11.2630 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1808 | 11.3091 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3132 | 6.6036 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3172 | 6.6275 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9544 | 8.2713 | 0.1716 |

[全readout](validation/beagle-gcc15-repair-20261026/five-comparison.md)、[実engine/library/input hash](validation/beagle-gcc15-repair-20261026/five-protocol.json)、[修正・検証](beagle_gcc15_repair_20261026.md)。直前0.1.11の追加AA比較は9成功/1 AA16-DTLX timeout、共通success1/2、独立監査570 keys/1138 RF/341 fresh状態を通過した。これは0.1.11の結果として保持し、0.1.12のAA timingに読み替えない。
<!-- END GCC15 REPAIR 0.1.12 -->

<!-- BEGIN INTEL COMPACT DELIVERY 0.1.11 -->
## 2026-10-25 compact/AVXと最新mainの統合検証（0.1.11-dev）

main `13b0270`（0.1.10-dev）の改善を保持して統合した実0.1.11-devで、既存112入力/20familyの全五手法を新規実行した。macOS arm64・CPU1、各1反復、共通60秒wall上限、aioi総評価上限500000、SPR半径5/K24/100 rounds、seed0。560/560 success、partial/timeout/failed/missing/other各0、再利用/import0、五手法共通success組112/112。共通wall上限は同じ消費CPU・評価回数を意味しない。時間はfamily内平均後のfamily等重みで、この統合版からIntelの高速化倍率を推測しない。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1717 | 11.2650 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1787 | 11.3073 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3060 | 6.5454 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3095 | 6.5711 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9323 | 8.2029 | 0.1716 |

[全条件readout](validation/intel-beagle-push-20261025/five-comparison.md)、[実engine/library/input/collector hash](validation/intel-beagle-push-20261025/five-protocol.json)、[配布検証](validation/intel-beagle-push-20261025.json)。先行0.1.8-devのIntel対応測定・AA補助比較は下の履歴に保持する。
<!-- END INTEL COMPACT DELIVERY 0.1.11 -->

<!-- BEGIN INTEL COMPACT 20261025 -->
<a id="intel-compact-20261025"></a>
## 2026-10-25 Intel向けcompact tip・AVX改良後（0.1.8-dev）

Intelで検証したsourceと同じ改良を含む実installed candidateで、既存の全5手法を新しいtiming epochで再実行した。ここは**Apple M2 Max・macOS arm64での科学回帰**であり、IntelのGeneRax速度比較ではない。各入力1反復、CPU1、共通60秒wall上限、aioi総評価上限500000（探索499971＋最終予約）、SPR半径5、100 rounds/K24、seed0。共通wall上限は同じ消費時間・CPU時間・評価回数を意味しない。既存cohortの再検証で、新しい独立accuracy cohortではない。

standing112入力/20family＝560/560 success、partial/timeout/failed/missing/unavailable/late-output各0。5手法共通success組112/112、過去timing再利用・import各0。平均はfamily内平均後のfamily等重み。

| 手法 | success / partial / timeout / failed / missing / other | 共通組RF | quartet誤り | 共通組wall s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.1300 | 0.0628 | 0.1836 | 11.2783 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.0981 | 0.0466 | 0.1974 | 11.3160 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.1336 | 0.0667 | 0.3273 | 6.6552 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.1046 | 0.0510 | 0.3234 | 6.6748 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.0866 | 0.0426 | 0.9721 | 8.2193 |

AAは既存LG+G4+Iの8/16taxaの2入力/2family、10枠中9 success・1 timeout、partial/failed/missing/other各0、再利用・import各0。AA16のaioi DTLXが60秒timeoutであり、検証済みsuccess出力へ置き換えていない。5手法共通success組は1/2（AA8）。下表の共通組値はAA8だけ、全attempt中央値は2入力を含む。

| 手法 | success / partial / timeout / failed / missing / other | 共通組RF | 共通組wall s | 全attempt wall中央値 s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 7.7647 | 18.8279 |
| GeneRax_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 7.6548 | 18.2990 |
| aioi_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 13.7583 | 21.8672 |
| aioi_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.0000 | 13.6065 | 21.9763 |
| aioi_DTLX | 1 / 0 / 1 / 0 / 0 / 0 | 0.0000 | 28.9264 | 44.4658 |

独立監査は570 execution key/inventory、1138 RF、228 GeneRax model/rate契約、341 native schema/budget/trace/最終DTL、336独立JC、5独立AA/Gamma-I、341 fresh固定状態を通過した。原bundle21 hashesとbaseline2037ファイルも維持した。collector生成AA表の冒頭にある「DNA LG」はテンプレートの表示誤記で、suite・入力・実行モデル・独立AA検査はAAである。

[standing全条件](validation/intel-beagle-compact-20261025/five-comparison.md)、[AA全枠](validation/intel-beagle-compact-20261025/five-aa-comparison.md)、[厳密なengine/library/input/collector hash](validation/intel-beagle-compact-20261025/five-protocol.json)、[独立監査](validation/intel-beagle-compact-20261025/five-audit.json)。生結果と出力inventoryは `benchmarks/results/intel-beagle-compact-20261025/five-v4/`・`five-cache-v4/`、AAは `five-aa-v4/`・`five-aa-cache-v4/`。Intelでのbaseline対応反復・実際の効果・限界は[実装報告](intel_beagle_compact_20261025.md)を参照。過去の表は維持した。
<!-- END INTEL COMPACT 20261025 -->

<!-- BEGIN CI REPAIR 20261025 -->
## 0.1.10-dev CI追補（2026-10-25）

推論数値コードは0.1.9-devと同一で、版情報と安全性CIのassert有効Debug-O1指定を更新。
実際の新バイナリで全560枠success、再利用0、partial/failed/timeout/missing/late/unavailable各0。
既存112入力・20family、5手法共通112組、各入力1回・CPU1・JC/ML/SPR5/K24/100round、
共通wall60秒、aioi評価上限500000。平均はfamily等重みである。

| 手法 | success/予定 | RF↓ | wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | .1300 | .1724 | 11.2665 |
| GeneRax DTL | 112/112 | .0981 | .1791 | 11.3063 |
| aioi DL | 112/112 | .1336 | .3100 | 6.6878 |
| aioi DTL | 112/112 | .1046 | .3116 | 6.7180 |
| aioi DTLX | 112/112 | .0866 | .9360 | 8.2442 |

wall/RSSは記述値で、共通上限は消費時間・CPU・評価数の一致を意味しない。
RF改善や推論全体の速度優位は確認していない。独立RF1120、native336のpruning/replayがpass。
通常59/59・参照込み72/72・Mac full ASan/UBSan59/59、installed空PATH契約もpass。
0.1.9のLinux GTR timeoutを保存し、全test・60秒制限・sanitizer/leak検査を保持したCIを追補した。
[全条件](accuracy_12_20261025/ci_repair_five_method_comparison.md) ·
[実行証拠とCI修正範囲](accuracy_12_20261025/ci_repair_evidence.json)
<!-- END CI REPAIR 20261025 -->

<!-- BEGIN COMBINED DELIVERY 20261025 -->
## 0.1.9-dev共通統合版（2026-10-25）

固定main `0ac8c26` に速度3案・RAM4案・HKY/GTR境界修正を統合した実Releaseを使用。
既存112入力・20family、全560枠success、partial/failed/timeout/missing/late/unavailable各0、
再利用0、5手法共通組112。各入力1回、JC/ML/seed0/SPR5/K24/100round/CPU1、
共通wall60秒・aioi総評価上限500000。平均はfamily等重みである。

| 手法 | success/予定 | RF↓ | wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | .1300 | .1755 | 11.2703 |
| GeneRax DTL | 112/112 | .0981 | .1833 | 11.3131 |
| aioi DL | 112/112 | .1336 | .3159 | 6.7146 |
| aioi DTL | 112/112 | .1046 | .3240 | 6.7360 |
| aioi DTLX | 112/112 | .0866 | .9540 | 8.3039 |

同じwall上限は同じ実消費時間・CPU・評価回数ではない。wall/RSSは記述値であり、
旧表との差から推論全体の速度・RAM優位を主張しない。一般RF改善も確認していない。
全560 key/inventory、独立RF1120、native336 pruning/fresh-stateの監査がpass。
通常59/59・数学参照込み72/72・full Debug-O1 ASan/UBSan59/59、installed空PATH契約もpass。
初回版契約失敗と不足archive試行は保存し、成功結果へ置き換えていない。
[全条件と限界](accuracy_12_20261025/integrated_five_method_comparison.md) ·
[共通検証証拠](accuracy_12_20261025/integrated_evidence.json) ·
[精度12案の採否](accuracy_12_20261025/report.md)
<!-- END COMBINED DELIVERY 20261025 -->

<!-- BEGIN ACCURACY TWELVE 20261025 -->
## 推定精度12案の評価と0.1.7-dev回帰（2026-10-25）

12サブエージェントの独立評価から、実際に再現したHKY/GTRの内部境界丸めによる
推定失敗を修正した。一般的なRF改善は確認していない。
並行main統合前の単独修正バイナリのstandingは112入力・20family、全560枠success、再利用0。
失敗・部分結果・timeout・missing・late・unavailableはすべて0。

| 手法 | 成功/予定 | family平均RF↓ | 平均wall秒 | 平均peak RSS MiB |
|---|---:|---:|---:|---:|
| GeneRax DL | 112/112 | .129993 | .274448 | 11.2980 |
| GeneRax DTL | 112/112 | .098071 | .279517 | 11.3397 |
| aioi DL | 112/112 | .133551 | .418134 | 6.8447 |
| aioi DTL | 112/112 | .104577 | .413673 | 6.8553 |
| aioi DTLX | 112/112 | .086614 | 1.263088 | 8.2408 |

各入力1反復、JC/ML/seed0/SPR5/K24/100round/1worker、共通wall60秒、
native上限500000評価。全手法の出力がある112/112入力を保持し、familyを等重みとした。
上限の一致は実際の消費時間・CPU・評価数の一致ではない。背景の長時間推論があり、
新しいwall/RSSは記述値で、速度・メモリ優位を主張しない。

別途、新規20family・112入力にも全5手法を適用し、基準版とNNI隣接枝追加版を比較した。
両パネル560/560 success。実験版のGeneRax224枠だけは、同日の基準実行とexact key・
完全inventoryが一致するため再利用した。native336枠は実験版でも新規実行。
この同一cohort内のfamily平均RFは以下のとおり。

| 手法 | 基準RF↓ | NNI実験版RF↓ | 実験版−基準 |
|---|---:|---:|---:|
| GeneRax DL | .107531 | .107531 | 0 |
| GeneRax DTL | .041065 | .041065 | 0 |
| aioi DL | .111138 | .111138 | 0 |
| aioi DTL | .043478 | .049247 | +.005769 |
| aioi DTLX | .038381 | .038381 | 0 |

新規cohortのDTL悪化で事前条件を満たさず、NNI案は本体へ入れない。
3パネル計1680枠（1456新規実行、224 exact再利用）を保持した。
古い日付のタイミングは再利用していない。新規とstandingは異なるcohortで、
両者の平均RFを直接比較して改善と判断しない。
[12案・採否・検証と限界](accuracy_12_20261025/report.md) ·
[再現手順](../benchmarks/accuracy_12_20261025/README.md)
<!-- END ACCURACY TWELVE 20261025 -->

<!-- BEGIN TREE SEARCH KERNELS 20261025 -->
## 2026-10-25 樹形候補生成の改善後（0.1.8-dev）

比較元main `3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` に5案を適用した実installed binaryで、新規timing epochの全5手法を実行した。既存112入力/20familyの回帰suiteであり、新しい独立accuracy cohortではない。560/560 success、partial/failed/timeout/missing/unavailable/late-output各0、過去結果再利用0、共通組112。各入力1反復、CPU1、60秒whole-command上限、aioi総評価上限500000、SPR半径5、100 rounds/K24、seed0。同じwall上限は同じ実消費時間・CPU時間・評価回数ではない。平均はfamily内平均後のfamily等重み。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.2078 | 11.2718 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.2131 | 11.3187 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3290 | 6.7329 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3316 | 6.7519 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9816 | 8.3844 | 0.1716 |

全keyとinventory560、独立RF1120、GeneRax契約224、native schema/budget/trace/最終DTL336、独立JC336、fresh fixed-state336を監査し通過した。kernelでは最大52.49%短縮したが、実CLI対応7組の全体時間比はDL1.0061/DTL1.0132/DTLX1.0050で、この小規模入力に全推論高速化の証拠はない。過去の表は削除・上書きしていない。

[条件別・全readout](tree_search_kernels_20261025/evidence/five-comparison.md)、[protocol/engine/library hash](tree_search_kernels_20261025/evidence/five-protocol.json)、[独立監査](tree_search_kernels_20261025/evidence/five-audit.json)、[12案と性能の限界](tree_search_kernels_20261025/report.md)。生結果は `benchmarks/results/tree-search-kernels-20261025/five/`、厳密な実行keyと出力inventoryは同 `five-cache/`。
<!-- END TREE SEARCH KERNELS 20261025 -->
<!-- BEGIN RAM 20261025 -->
## RAM adoption gate (2026-10-25)

Twelve individual reviews selected four RAM changes. Native 52/52;18 cells,90 measured pairs (108 including warmups),216 successful attempts, exact scientific outputs and the registered RAM/CPU gates pass. This is a setup/kernel comparison against3d825c9, not a new full-inference or maximum-scale claim. Common merged-source verification and its actual-binary five-method comparison are pending; historical panels below remain unchanged. RQ-09/M6 remains partial.

[Report](ram_20261025/report.md) · [Evidence](ram_20261025/evidence.json)
<!-- END RAM 20261025 -->

<!-- BEGIN PERFORMANCE ROUND2 PUSH 20261023 -->
## Performance round2 delivery, 0.1.6-dev (2026-10-23)

The three selected improvements and regression test are integrated with remote
main `41d856ada6c819c54025641c26eb06ae231f63c2`. The upstream broader exception
recovery guard supersedes the local inner key-clearing catch. All unrelated
uncommitted work remains outside the published commit.

Actual merged-source checks: native Release **55/55**, Release with
reference oracles **68/68**, full Debug ASan+UBSan **55/55**,
and installed version/JSON/history/trace contracts all pass. These are macOS
checks with leak detection off; hosted Linux checks follow the push.

Fresh five-method panels use the actual 0.1.6-dev binary: standing 560
rows / 112 inputs / 20 families, statuses
`{"success": 560}`; AA 10 rows / 2 inputs / 2
families, statuses `{"success": 9, "timeout": 1}`. Reused/imported rows are zero. Every scheduled
method, missing/failure/timeout count, common-set denominator and observed
resource metric is retained in the [delivery report](performance_round2_20261023/push_report.md)
and [evidence](performance_round2_20261023/push_evidence.json).

The 60-second wall ceiling and 500,000-counted-evaluation native ceiling are
separate limits; one fresh repetition is descriptive. This integrated source
includes newer remote optimizations and is not a controlled before/after timing
comparison. Kernel savings do not establish whole-inference speedup.
<!-- END PERFORMANCE ROUND2 PUSH 20261023 -->

<!-- BEGIN PERFORMANCE ROUND2 20261023 -->
## 性能改善10案の最終比較（2026-10-23）

10案を別々のサブエージェントで検証し、DTLX混合項の固定領域化、canonical Newick生成、有限差分ベクトル再利用の3案を採用。
[10案の最終報告](performance_round2_20261023/report.md)と[機械可読の根拠](performance_round2_20261023/evidence.json)を参照。
局所kernel・割り当て削減の効果であり、推論全体の高速化は主張しない。

実測binaryは `benchmarks/results/performance-round2-20261023/final-working-release/aioi`、SHA-256 `64b74a6806baed881bf5d56526db1d3529dc1528553b86affac01706e2a2b08a`。
2026-10-23の新規測定。Apple M2 Max、Clang21、各手法CPU1 worker、seed0、SPR半径5、1反復。
各実行60秒上限、aioi全尤度評価上限500000（探索100 rounds/K24）。
GeneRax DL/DTLとaioi DL/DTL/DTLXの全手法を登録どおり実行し、再利用・旧測定importは0。
共通wall上限であり、同じ実消費時間・CPU時間・評価回数の比較ではない。
GeneRaxは固有の停止規則を使う。生のjoint尤度をツール間順位に使わない。

既存standing cohort: **112入力・20 family、560/560 success**。5手法共通組112、全手法success組112。
RFは共通組の正規化unrooted RFをfamily内で平均し、20 familyを等重みで平均。

| Method | success / partial / timeout / failed / missing / other | Common RF | Common family-mean wall s | All-attempt median wall s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.12999 | 0.18145 | 0.14264 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.09807 | 0.18706 | 0.14414 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.13355 | 0.31723 | 0.17906 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.10458 | 0.31728 | 0.19534 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.08661 | 0.95592 | 0.41515 |

既存AA control: **2入力・2 family、9 success / 1 timeout、10枠すべて記録**。
既に生成済みの8/16taxa LG+G4+I controlsであり、今回の新規独立検証familyではない。
5手法共通組と全手法success組はともに**1/2（AA-8のみ）**。
AA-16のaioi DTLXは60秒timeoutで、RFやscoreを0/successへ置換していない。

| Method | success / partial / timeout / failed / missing / other | Common RF | Common family-mean wall s | All-attempt median wall s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 7.82460 | 18.54009 |
| GeneRax_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 7.39976 | 18.08117 |
| aioi_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 17.12992 | 35.98850 |
| aioi_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 17.58679 | 36.94681 |
| aioi_DTLX | 1 / 0 / 1 / 0 / 0 / 0 | 0.00000 | 36.98226 | 48.49296 |

`Common`列は共通組だけを使う。`All-attempt`列は打ち切りを含む全観測実行のwall中央値で、完走時間の推定ではない。
partial/failed/missing/未実行は全570枠で0。569 success、1 timeout。全status、母数、入力・binary・libraryのhash、全実行keyと出力inventoryを保持。
独立RF検査1138件、完了したaioi341件のschema/予算/trace/最終DTL照合とfresh固定状態replayを通過。
独立配列尤度の最大絶対差はJC `1.182e-11`、AA `2.910e-11`。
fresh最終状態の最大絶対差は `1.819e-12`。

別途、統合前後4条件の7組ずつ・64実行は全success、28/28 measured pairsで科学出力・tree・trace・処理量が一致。
対応wall比中央値はDL1.00229、DTL1.01556、DTLX0.99091、AA-DL1.00973。
共有ホスト上の記述的な1反復比較であり、旧測定との速度差や新しい精度改善の証明には使わない。
AAの検証は既存dirty working-source scope、commit単独の検証は別のclean exportとして分けている。
<!-- END PERFORMANCE ROUND2 20261023 -->

2026-10-23、最終0.1.5-dev実バイナリ
`ec631eaf8c61b34ee43d76511ccfb8e5706b1d17fc38fd25dcd9d0cc57447872`で再測定。
掲載用とREADME既定の異なる2panelを、各112入力・20独立family・全5手法で更新した。
各560/560、計1120/1120がsuccess。partial/failed/timeout/missing/cache-errorは全て0、
旧実行の再利用・importも0。手法を精度で選別していない。

各入力はwall60秒、CPU1、DNA JC、ML、同じ種樹・配列・mapping・初期木。
SPR5/K24、native総評価500000（探索用は29回分を予約）/100rounds。
初期D=.1/L=.2/T=.1（DLはT=0）、GeneRax履歴復元とaioi根supportはoff。
率・origin/ascertainment・停止規則はツール間で異なり、消費時間・評価回数は揃わない。
時間は共有M2 Max上の各入力1反復で、今回の高速化の因果効果は別の対応付き試験で判定する。

## 掲載panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.0810 | 0.0353 | 0.1698 | 11.4383 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0461 | 0.0192 | 0.1747 | 11.4836 |
| aioi_DL | 112 / 0 / 0 | 0.0753 | 0.0330 | 0.2397 | 6.5444 |
| aioi_DTL | 112 / 0 / 0 | 0.0488 | 0.0217 | 0.2714 | 6.5318 |
| aioi_DTLX | 112 / 0 / 0 | 0.0388 | 0.0170 | 0.8010 | 8.3126 |

[独立監査](validation/native-workspace-five-published-verification.json)。

## README既定panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.1300 | 0.0628 | 0.1741 | 11.2555 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0981 | 0.0466 | 0.1818 | 11.3039 |
| aioi_DL | 112 / 0 / 0 | 0.1336 | 0.0667 | 0.3130 | 6.7056 |
| aioi_DTL | 112 / 0 / 0 | 0.1046 | 0.0510 | 0.3153 | 6.7252 |
| aioi_DTLX | 112 / 0 / 0 | 0.0866 | 0.0426 | 0.9352 | 8.4053 |

[独立監査](validation/native-workspace-five-default-verification.json)。

各panelで560の実行key/inventory/command、1120のRF、336のnative schema/trace/独立JC尤度と
336の新規固定状態replayを監査し、全て通過した。原仕様bundle21ファイルのSHA-256も一致。
全1120行のRF/quartet/root指標は共有前候補と一致し、共有前候補も0.1.4-devと一致する。
このDNA比較は1000配列未満の従来経路を使う。巨大データの共有経路の数学・精度をこれだけで認定しない。
XはX1不一致モデルでありMSCと同一視しない。

入力・suite・上限・全statusは[登録protocol](validation/native-workspace-20261023-protocol.json)と
[共有経路の適用protocol](validation/native-workspace-final-20261023-protocol.json)、
個別の高速化・巨大データ・未採用実験は[性能検証](native_workspace_performance_20261023.md)を参照。
[0.1.4-devの従前表](validation/native-workspace-before-0.1.5-five-method-20261023.md)を全文保存した。
共有前0.1.5候補の別1120件も保存しており、最終候補の1120件に混ぜない。
未採用の全サイズ共有候補は5手法測定前に置き換え、計画1120件をnot-run-supersededとして別記した。
旧時間を新規対応付き測定として扱わない。


## 2026-10-25: candidate-frontier sequence preparation

Actual new binary `04c86051ee2e1c0de154ed678140a0a3c8ffe85aab2e06973340f015a5394cf8` (0.1.7-dev). Standing112 inputs/20 independent families; all-five common outputs112, all-five-success112. Fresh measurements for all methods; reused/imported0. Same60-second wall ceilings, aioi500000 evaluations, one repetition, CPU1worker. Equal ceilings do not imply equal consumed time or evaluation work.

| 手法 | success / partial / timeout / failed / missing / other | 共通組 RF↓ | 共通組 平均wall秒 | 共通組 平均peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.185876 | 11.269531 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.193222 | 11.317676 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.323723 | 6.727734 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.327535 | 6.744824 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.975489 | 8.345020 |

Family-balanced common-output means; all statuses and denominators, baseline comparison, exact-output/SciPy/fixed-state audits and timing limits are in [the study](tree_search_20261025.md) and [evidence](validation/tree-search-20261025.json). Single-repetition full-inference times are descriptive.

<!-- BEGIN WORKSPACE DELIVERY 0.1.21 -->
## Workspace optimization delivery (0.1.21)

常設112入力/20familyに全5手法を実行した。最終installed0.1.21 binaryを使用し、
新しい計時日は2026-10-27（JST）。過去の計時再利用0、import0。
statusはsuccess/partial/failed/timeout/missing/other。費用・正規化unrooted RFはfamily平均。

| 手法 | status（予定） | 共通組RF↓ | wall秒 | peak MiB |
|---|---|---:|---:|---:|
| GeneRax_DL | 112/0/0/0/0/0（112） | 0.129993 | 0.1728 | 11.262 |
| GeneRax_DTL | 112/0/0/0/0/0（112） | 0.098071 | 0.1791 | 11.305 |
| aioi_DL | 112/0/0/0/0/0（112） | 0.133551 | 0.2933 | 6.625 |
| aioi_DTL | 112/0/0/0/0/0（112） | 0.104577 | 0.2995 | 6.650 |
| aioi_DTLX | 112/0/0/0/0/0（112） | 0.086614 | 0.9201 | 8.148 |

全5手法で共通112/112組、全560実行成功。独立監査は560のkey/inventory、RF1120、
GeneRax model/rate224、native schema/budget/trace/final DTL336、独立JC336、
fresh固定状態再評価336、元仕様bundle21ファイルを確認した。

各1反復、worker1、JC、command全体60秒上限/native総500000評価、seed0、SPR半径5。
上限の一致は実消費時間や尤度評価数の一致ではない。既知cohortの回帰確認であり、
新たな精度cohortや単一反復からの速度優位は主張しない。全状態の分母と歴史的比較を保持した。

[変更・対応比較・限界](workspace_performance_20261027.md)、
[全結果](validation/workspace-delivery-20261027/five-comparison.md)、
[独立監査](validation/workspace-delivery-20261027/five-audit.json)、
[key/schema監査](validation/workspace-delivery-20261027/five-cache-audit.json)。
<!-- END WORKSPACE DELIVERY 0.1.21 -->

<!-- BEGIN INTERACTION PUBLICATION 0.1.24 -->
## Fixed AA basis / zero-transfer setup (0.1.24-dev)

最終実行 binary SHA-256 `5ffb0b81a9efe78d2ee5f2718385af0806626ee990695865af8e046f594bba8a`。
測定日 2026-10-27 JST。常設 112 入力/20 family、全 5 手法共通 112/112、
**560/560 成功**。partial/failed/timeout/missing/other 各 0、再利用/import 0。
全手法を事前固定し、fresh cache と `--no-import` で新たに実行した。

| 手法 | success / partial / failed / timeout / missing / other（予定） | 共通組 RF↓ | wall 秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/0/0/0/0/0（112） | 0.129993 | 0.1777 | 11.2729 |
| GeneRax_DTL | 112/0/0/0/0/0（112） | 0.098071 | 0.1846 | 11.3158 |
| aioi_DL | 112/0/0/0/0/0（112） | 0.133551 | 0.2944 | 6.7345 |
| aioi_DTL | 112/0/0/0/0/0（112） | 0.104577 | 0.3007 | 6.7313 |
| aioi_DTLX | 112/0/0/0/0/0（112） | 0.086614 | 0.9234 | 8.3395 |

family を等しく重み付けした平均。各 1 反復、worker 1、JC、ML、同一 NJ 初期木、
SPR 半径 5、seed 0、command 全体 60 秒上限、aioi 総評価上限 500000。
共通 wall 上限は実消費時間や尤度評価数の一致を意味しない。
単一反復の時間は記述値で、手法間の速度優位や新たな精度改善は主張しない。
X は X1 不一致モデルであり MSC と同一視しない。

独立監査は 560 keys/inventories/rows と resource receipts、1120 RF、
224 GeneRax output contracts、336 native schema/default ML/independent JC/final DTL を確認した。
独立 JC 最大絶対差 1.18e-11、元仕様 bundle 21 ファイルも一致。
[全結果](validation/interaction-publication-20261027/five-results.json)、
[登録 protocol](validation/interaction-publication-20261027/five-protocol.json)、
[全条件の表](validation/interaction-publication-20261027/five-comparison.md)、
[独立監査](validation/interaction-publication-20261027/five-audit.json)、
[対応性能比較・限界](interaction_optimization_20261027.md)。
<!-- END INTERACTION PUBLICATION 0.1.24 -->


<!-- BEGIN RECIPIENT MEANS CACHE 20261027 -->

公開記録：以下は0.1.8-dev表示の未公開snapshotに対する履歴であり、公開版0.1.25-devの新規計時ではない。
## 転送先平均キャッシュの隔離試作（2026-10-27、未採用）

これは未採用prototypeの回帰比較であり、既定コードの最新速度への置き換えではない。
112入力/20family・全5手法560/560成功、共通組112、reuse/import0。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは全0。
各入力1反復、ML/JC、seed0、1thread、共通60秒上限、native評価500000/100rounds/K24/SPR5。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間・CPU・評価回数ではない。

| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.1842 | 11.27 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.1912 | 11.32 |
| aioi_DL | 112/112 | 0.133551 | 0.2977 | 6.79 |
| aioi_DTL | 112/112 | 0.104577 | 0.3044 | 7.18 |
| aioi_DTLX | 112/112 | 0.086614 | 0.9237 | 8.85 |

固定DTLの独立確認では約1%短縮にとどまり、1000種で時間/RSSが増えたため採用しない。
[全条件・全ペア・採否](recipient_means_cache_20261027.md) ·
[実行protocol](validation/recipient-means-cache-20261027/five-protocol.json) ·
[独立監査](validation/recipient-means-cache-20261027/five-audit.json)。
<!-- END RECIPIENT MEANS CACHE 20261027 -->


<!-- BEGIN RECURRENCE FASTPATHS 20261027 -->

公開記録：以下は0.1.8-dev表示の未公開snapshotに対する履歴であり、公開版0.1.25-devの新規計時ではない。
## 調停再帰4案の最終隔離試作（2026-10-27、未採用）

112入力/20family/all-five、1反復/seed0/ML/JC/1thread、共通60秒whole-command上限、
native500000評価/100rounds/K24/SPR5。最終通常Release試作で560/560成功、共通組112、
reuse/import0。failed/partial/timeout/missing/unavailable/late-output/cache-errorは全0。
全体速度の採用gateを通過しなかった未採用試作の回帰表であり、既定版の速度表を置き換えない。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間や評価数ではない。

| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | family平均peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.2650 | 11.29 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.2850 | 11.33 |
| aioi_DL | 112/112 | 0.133551 | 0.3745 | 6.76 |
| aioi_DTL | 112/112 | 0.104577 | 0.3856 | 6.89 |
| aioi_DTLX | 112/112 | 0.086614 | 1.1922 | 8.48 |

[結果・全体性能](recurrence_fastpaths_20261027.md) ·
[実行protocol](validation/recurrence-fastpaths-20261027/five-protocol.json) ·
[独立監査](validation/recurrence-fastpaths-20261027/five-audit.json)。
<!-- END RECURRENCE FASTPATHS 20261027 -->

## Empirical ILS: ape quartets (2026-11-19)

Across 58 insertion-marker-supported loci in normal search, aioi DTL called T2 on 25, GeneRax DTL on 27, and aioi DTLX on none; DTLX produced a marker-matched X on 22/58. All three methods completed all scheduled runs (438 total). This externally labelled quartet diagnostic does not change inference defaults and does not identify ILS uniquely. [Inputs, matched-locus results and figure](empirical_ils_20261119.md)

## Avian insertion-marker replication (2026-11-19)

At 26 discordant avian loci, normal search called T2 on 4 with GeneRax DTL, 2 with aioi DTL and 0 with aioi DTLX. Both native DTL transfers became marker-matched X histories. Only these 2 of 26 discordances were recovered by a matching X in normal search, versus 26/26 on the supplied marker tree. At 85 concordant loci, DTLX called X on 5. All 411 reconciliation runs and 333 post-hoc sequence-only fits completed. [Study, figure and complete inventories](avian_ils_20261119.md)

## Shared coding alignments across six methods (2026-11-21)

All 2,160 fixed-parameter searches completed on 120 families, with DNA, translated protein and sense-codon views of each alignment. Roots were correct in 95 families with aioi DTLX for each view, 90 with aioi DTL, and 89/88/89 with GeneRax DTL (DNA/protein/codon). On DNA, directed-transfer micro-F1 was 0.326 for GeneRax DTL, 0.277 for aioi DTL and 0.310 for aioi DTLX. There were 42 observable two-sided transfers. [Controlled accuracy figure](validation/generax-matched-cds-20261121/accuracy-controlled.png)

Under family-specific fitting, 2,141/2,160 runs completed. All 19 timeouts were aioi codon fits. On the 110 families completed by all 18 combinations, directed-transfer F1 was 0.180/0.173/0.178 for GeneRax DTL, 0.286/0.280/0.283 for aioi DTL and 0.267/0.267/0.267 for aioi DTLX (DNA/protein/codon). GeneRax DTL had the shortest fitted DTL wall median in all three views. Pairwise-complete aioi DTL minus GeneRax DTL transfer-F1 differences were +0.114, +0.118 and +0.113, respectively. [Complete comparison, uncertainty, limits and figures](generax_matched_cds_20261121.md)

## Site-rate sensitivity on shared coding alignments (2026-11-21)

The six-method factorial compared equal rates, +I, +G4, +G4+I, +R4 and +R4+I on 120 shared-CDS families and a paired DNA control with 25% invariant codons. Of 17,280 new searches, 17,256 completed, 9 reached the evaluation cap and 15 timed out. In 114 codon families complete across all 36 arms, aioi DTL returned directed-transfer F1 0.288 and the correct root in 87 families under all six rate specifications. Median wall rose from 5.03 s for equal rates to 43.27 s for +R4+I. On protein, +G4 reduced aioi DTLX mean normalized RF by 0.0120 relative to equal rates (120 paired families, bootstrap 95% interval −0.0244 to −0.0021). [Paired effects, all six methods, completion and figures](site_rates_matched_cds_20261121.md)

## コドン尤度の再利用を導入した実行物の常設比較（2026-11-21）

GeneRax DL・DTL、aioi DL・DTL・DTLXの順で、共通112入力（20家族）の家族等重み平均正規化RFは **0.1300、0.0981、0.1336、0.1046、0.0866**（低いほどよい）。変更前と変更後はどちらも560/560成功。partial、failed、timeout、missingは各0で、全行の樹ハッシュ・精度指標・目的関数・ηが一致した。Apple M2 Max、1スレッド、各60秒上限。GeneRaxの224測定は両版に共通。aioiは各版336枠を新規測定した。すべて11月21日19:39–19:51 JSTの計測であり、再集計時に全コマンドと出力inventoryを独立検証した。

コドンの通常探索は別の対応比較で検証した。開発用を除き両版で完了した4家族では実時間が中央値14.1%短縮し、ピークRSSが中央値1.95 MiB増加した。確認用の残るコドン1家族は両版とも180秒で時間切れだった。[常設5法の全結果](validation/asrv-search-speed-20261121/standing-comparison.md) · [コドンの測定・図・実装](asrv_search_speed_20261121.md)

The 0.1.40-dev delivery repeated all 560 searches on 112 inputs from 20 families with the new Release executable. All five methods completed all 112 inputs. Partial, failed, timeout and missing counts were zero. Independent RF, command and output inventory checks passed. [Method estimates and delivery receipt](validation/asrv-search-speed-20261121/delivery-040.json)
