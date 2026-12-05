# Reuse exact identity rows during large LG SPR scoring

In the pooled native x86 radius-four LG FreeRate workspace, projections over exact zero-length edges can reuse the input site row and its exponent. The sequence workspace qualifies the original or contracted binary64 branch length. It keeps dense projection for nonzero branch lengths, including zero-rate categories at those edges. The shortcut uses the ordinary memory policy and the default masked, round-to-nearest floating-point environment with gradual underflow. The environment is checked at workspace construction and at each fill.

## Actual pre-scan replay

The empirical Kew LG+R4 alignment has 10,000 sequences and 472 patterns. An actual captured post-branch-fit tree at the first eligible SPR fill had 4,337 zero-length original edges. Across nine projection roles and the first 2,048 prepared cuts, the diagnostic compared 9,440,944 identity site rows, 755,275,520 double components and all exponents. Every component and exponent matched the former dense AVX projection bit for bit. Eligible rows included 1,160,064 positive subnormal components, with no negative-zero, negative or nonfinite components. The resulting 24,271 ordered placements, including 208 infeasible negative-infinity scores, and the stable top-16 order matched. Synthetic controls verified the dense path under sign-sensitive and nondefault floating-point cases.

Four uninstrumented alternating pairs on the same eight pinned cores gave a median first-fill elapsed reduction of 10.09%, with a range of 9.85–10.71%. The median process CPU reduction was 10.12% and peak RSS increased by 0.012–0.020 MiB for this replay.

## Fixed-work native Kew checkpoint

The two clean Release pairs completed the registered first Kew topology round at 1,181,013 evaluations, 259,142 topology candidates, 50,561 branch updates and four accepted moves. They reproduced the model, independently verified objective, tree and branch lengths, native trace and every profiled counter and call count.

| Arm order | Process wall s | Process CPU s | SPR midpoint scoring s | GNU peak RSS MiB | Residual selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline first, node-a17f2i | 367.73 → 362.90 | 852.81 → 831.87 | 37.63 → 32.48 | 3315.56 → 3317.62 | 12.68% → 16.38% |
| Candidate first, node-f21d6i | 382.63 → 401.68 | 846.42 → 836.29 | 36.55 → 32.93 | 3316.58 → 3318.82 | 25.20% → 40.85% |

Values run from baseline to candidate. SPR midpoint scoring fell by 9.90–13.71% and process CPU by 1.20–2.46% in both orders. Process wall fell by 1.31% and rose by 4.98% with the recorded occupancy changes. Peak RSS rose by about 2 MiB. The installed flag is part of prepared-cut storage and the projection shortcut makes no extra allocation calls.

The native controls matched the Sim A LG+R4 280,000-evaluation fit and GTR+R4 first fit at 296,143 evaluations. The integrated-library WAG, GTR and LG fixtures matched all ordered scores, including cancellation and retry and the explicit-memory and floating-point-mode controls. Both matched code generations passed 78/78 native Release CTests.

## Integrated build

The installed source omits the diagnostic-only role argument. The two full Kew pairs use the recorded timed source variant. The cleaned x86 Release build passed 78/78 CTests and its linked replay reproduced all 24,271 ordered score bits. An uninstrumented ABBA at the actual captured first fill reproduced the gain with the cleaned code. Scan time fell from 3.7018 to 3.3005 seconds and from 3.7020 to 3.3041 seconds, with exact scores, top-16 order and peak RSS within 0.02 MiB. The cleaned replay executable has the same hash as the replay linked from the cleaned Release library.

The actual integrated macOS Release/reference build passed 111/111 CTests and all 560 fresh standing fits reproduced the preceding scientific records. The independent verification audited all fits and 1,120 RF values.

## Reproduction

Build the recorded source snapshots with the same numerical libraries and compiler settings. The receipt preserves the captured tree and model identities, registered commands, source and executable digests, nine-role component audit, fixed-work comparisons, cleaned replay, and standing verification. [Machine-readable receipt](lg-spr-identity-projections-20261205.json.gz)

[Separate dense two-site projection experiment](lg-spr-two-site-projection-20261206.md)
