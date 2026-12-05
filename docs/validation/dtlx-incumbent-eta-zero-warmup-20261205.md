# Eta-zero incumbent root scoring during DTLX warmup

The auto-eta DTLX CLI begins with an eta-zero boundary search. In the subsequent main stage, eta can remain at zero while rate fitting is inactive. On the registered 10,000-copy, 1,000-species GTR+R4 Simulation A run, the first such incumbent scan had 76,605 evaluations left and scored all 19,997 roots in 10.29 seconds. The existing directional table was available during the boundary search. The requested profile excluded it during the main-stage scan even though that scan used fixed eta.

## Exactness and whole-CLI coverage

The prototype admits the existing table only for the main-stage inactive incumbent profile, with the full root scan in the evaluation allowance. Native control 134453099 reproduced all 19,997 log likelihoods, objectives and ordered edges against independent ordinary owners warmed with the original and reversed child order. The table served 19,996 roots and the one near-incumbent root took the original ordinary path. The closest skipped ordinary score was 7.255 log units below the screening threshold. At 19,996 available evaluations the table declined, while the exactly booked scan completed. The complete diagnostic returned the same model, tree, trace, independent scores and 83,388 logical evaluations as the ordinary run.

In the whole-CLI timing allocation, the only completed process was the baseline at 327.46 seconds and 4,122,428 KiB peak RSS. The other baseline and both candidate launches missed the activity limit. No whole-CLI pair qualified.

## Reconstructed native root phase

Job 134455791 reconstructed the ordered tree and binary64 branch lengths from the real main-stage incumbent, installed the signed GTR+R4 coefficients and set eta to zero. Both paths warmed a new owner with the same starting score. The harness timed the usual incumbent root loop through cache teardown on the same eight physical Xeon 6966P-C cores. The original live cache contents were unavailable. Every process reproduced all 19,997 recorded scores and the final incumbent.

| Order | Root phase wall s | Root phase CPU s | GNU peak RSS growth MiB | Other core activity |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 8.483 → 1.289 | 8.420 → 4.276 | 177.83 | 21.52% → 17.97% |
| Table first | 8.608 → 1.306 | 8.551 → 4.290 | 177.68 | 13.86% → 13.52% |

Elapsed fell by about 85% in each phase comparison. Both exceeded the 64 MiB peak RSS growth limit, so the prototype remains on hold. The evidence covers the reconstructed phase and the exactness of the real CLI. [Machine-readable evidence](dtlx-incumbent-eta-zero-warmup-20261205.json.gz)
