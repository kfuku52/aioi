# LG+R4 ML search with branch optimization, 28–29 December 2026 JST

With the native SPR recheck change, B (`8ee86c89`) made **62.06% fewer full
sequence calls** and used **30.65% less wall time** than A (`38a673bf`)
across four pairs on two simulated inputs. All four pairs returned identical
results at the evaluation cap. All eight searches were partial. Time to
convergence remains unknown.

## Builds and scope

The benchmarks ran on a shared Mac with an Apple M2 Max. The native C++20
Release builds used AppleClang 21, CMake 3.31.8 and the BEAGLE CPU verifier.
The installed 0.1.70-dev binaries were source-equivalent to A and B.
Neither included the NNI trial patch. The five-method comparison used the
merged build, which added CMake scheduling and version changes after the
timed pairs.

| Build | Revision | Release CTest | Installed binary SHA-256 |
| --- | --- | ---: | --- |
| A | `38a673bf` | 93/93 | `82a38be50fe58192c2ea17453bd799ff99a7ee11ba2436c423cb3a2453debedb` |
| B | `8ee86c89` | 93/93 | `d2fd8f4d02955f50820020eba4d54f45dcc79da5640f90c571b22a7957159e18` |
| Merged 0.1.71-dev | `79d2c88c` | 93/93 | `56f18e33dc4cae9a3009c6b3e84457ed1c98a5df2e56504fb0cbcdc5ea5b5e27` |

At `79d2c88c`, the Mac Debug build with ASan/UBSan and `-O1` passed
the targeted `spr_boundary` CTest (1/1) in 1235.55 s.

These M4/M6 observations cover parts of [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md).
They exercise amino acid rate variation (RQ-08), target-scale CPU search
(RQ-09, RQ-10), the returned tree and CLI budget status (RQ-11, RQ-14),
and native build, test and installation (RQ-12, RQ-20). Traceback was off,
so the pairs do not verify representative reconciliation output or establish
full conformance.

## When B can skip a sequence recheck

The [SPR search](../../src/search/nni.cpp) limits this shortcut to the
large, unrestricted, nonadaptive native LG+R4 scan with branch optimization,
undated DTL, positive transfer and η = 0. The scan requires 4,096–10,000
tips, at least 128 patterns, at least four SPR workers and no explicit
memory plan. The shortcut requires `aioi-native-double-shared` and
round-to-nearest. The incumbent, reconciliation score and screening floor
must be finite and the midpoint sequence log likelihood must be −∞.

The [exact witness](../../src/search/native_lg_conflicts.hpp) checks the
graft at its current lengths. The cut edge, original target edge and both
halves of the split target must have exactly zero length. If suppressing
the parent leaves a zero sibling edge, both lengths added must also have
been zero. These guards exclude zeros caused by rounding. The check visits
at most 64 nodes in the zero-edge component and tests a prefix of at most 64
compressed patterns. Zero edges preserve the state in every rate class.
If the tip masks for a pattern of finite positive weight have no common
amino acid, its likelihood is zero in every class, even at rate zero.
A midpoint of −∞ alone cannot establish this conflict.

Only the full sequence recheck is saved. The joint evaluation still counts.
Reconciliation, ranking, ties and fallback behavior are unchanged. Protected
slots with nonfinite floors, including exploratory positions, retain ordinary
checks. Replay, refits and inconclusive checks use their usual paths. Four
stored classes can also mean LG+R3+I. A leading zero rate requires the
parsed model to confirm LG+R4 without an invariant class.

The direct regression skipped **12/12** ordinary rechecks on a certified
prefix and retained **12/12** protected and **12/12** ambiguous-model
rechecks. Charged work agreed within each control.

## Paired protein searches

Mosaic and Skew each had 1,000 species, 10,000 tips and 768 amino acid
sites. Within each case the two builds shared a deep starting tree and
ML initialization. Both arms ran DTLX with η fixed at zero and positive
transfer, using these settings.

```sh
aioi infer --datatype aa --model LG+R4 --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search fixed \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging off --spr-batching off --nni-batching off \
  --sequence-seed off --x-rate fixed:0 --max-evaluations 32021000 \
  --max-rounds 1 --freerate-scale-step off --branch-optimization on
```

No other timing jobs overlapped these pairs. Rows follow execution order.
AB ran A first and BA ran B first. Columns always show A then B.

| Input | Order | A wall s | B wall s | A CPU s | B CPU s | A peak RSS GiB | B peak RSS GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 602.23 | 449.08 | 1586.39 | 1458.50 | 7.3680 | 7.3746 |
| Skew | BA | 642.63 | 424.39 | 1536.85 | 1323.37 | 7.2701 | 7.2694 |
| Mosaic | BA | 580.56 | 425.07 | 1547.16 | 1393.43 | 7.3610 | 7.3682 |
| Skew | AB | 635.72 | 408.22 | 1512.59 | 1283.29 | 7.2852 | 7.2821 |

**8/8 partial, 0 failures.** Each run stopped at 32,021,000 charged
evaluations (`max-evaluations`, exit 6). In 4/4 pairs the fitted model,
scores, joint objective J, search, trace, branch lengths, tree hashes and
raw unrooted Robinson–Foulds (RF) distance to simulated truth matched.
Mutual RF was zero in every pair. Values below apply to each run of the
given input.

| Input | A full sequence calls | B full sequence calls | Shared J | Shared RF to truth |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 52,171 | 21,873 | -4247386.035550959 | 190 |
| Skew | 61,325 | 21,185 | -4184091.311777747 | 446 |

| Across four pairs | A | B | Change |
| --- | ---: | ---: | ---: |
| Total wall s | 2461.14 | 1706.76 | −30.65% |
| Total CPU s | 6182.99 | 5458.59 | −11.72% |
| Full sequence calls | 226,992 | 86,116 | −62.06% |
| Mean inclusive `sequence_evaluate` s | 249.34 | 56.63 | −77.29% |
| Mean inclusive `spr_midpoint_scoring` s | 240.21 | 242.93 | +1.13% |

B used less wall time in all four pairs. Per run, `sequence_evaluate`
fell by 192.71 s on average while `spr_midpoint_scoring` rose by 2.72 s.
Inclusive timers can overlap. These repeated observations on two inputs
do not predict all-roots search, positive X rates or cluster performance.

**Excluded pilot.** Four earlier pairs on `eeddd769` totaled 2639.96 s
without the [standalone patch](lg-native-conflicts-20261227.md) and
2174.22 s with it. Unrelated tasks ran concurrently. These wall times
are excluded from the production totals and support no general speed claim.

## Five-method comparison, 29 December 2026 JST

The merged binary ran the [standing suite](../../benchmarks/generax/README.md#reusable-five-method-report)
on the same Mac with an empty cache. A sanitizer test ran concurrently,
so timings are descriptive only.

```text
benchmarks/generax/fair_compare.py --aioi <installed> --generax <GeneRax 2.1.3> --no-import
```

All five methods used JC DNA, the same NJ start per input, ML, nominal
SPR radius 5, one worker and a 60 s wall ceiling per process. Each engine
used its own stopping rules. aioi allowed 500,000 evaluations and 100 rounds
with K = 24. The protocol did not match consumed time or likelihood
evaluation counts.

All 112 inputs from 20 families formed 112 common groups. **560/560 fits
succeeded** with zero reuse, partial results, timeouts, failures or missing
rows. Means weight families equally after averaging within each family.
RF is normalized unrooted distance. Peak RSS averages process peaks.
η MAE uses only cases with known η truth.

| Method | Success | RF | Quartet error | Wall s | Peak RSS MiB | η MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.1868 | 11.0196 | — |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.1911 | 11.0765 | — |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.2833 | 7.4353 | — |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.2565 | 7.6381 | — |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.6304 | 9.6021 | 0.1716 |

Independent fresh comparisons on 28 December JST at `eeddd769`,
`38a673bf` and `8ee86c89` each succeeded on 560/560 fits. All tree
digests, accuracy metrics, η estimates and objectives matched the merged
run for corresponding fits. JC DNA cannot exercise the protein LG+R4 path.
