# Windowed root scoring during eta-zero DTLX warmup

Aioi can use the existing eta-zero directional scorer for an inactive incumbent profile in the main stage of GTR+R4/DTLX. The CLI enables this route for constant undated DTLX, four FreeRate categories without an invariant class, eight requested threads and no explicit CPU-time limit. The existing scan eligibility and full evaluation-booking checks still apply. An explicit memory plan, active eta profiling and candidate-root refinement take their usual paths.

The scorer divides the cursor's edge sequence into 12 contiguous windows. Each window evaluates only the directions needed for its roots. It keeps the original order of the child operands and returns the complete score vector in cursor order. Windows share the mapped leaf observations and solver workers. Their intermediate values are released as they are consumed. Some directions are computed in more than one window, trading process CPU time for lower peak memory and shorter elapsed time than the ordinary cursor. If the windowed pass is interrupted, no partial table is published.

## Native reconstructed phase

Job 134456383 used the actual post-fit ordered incumbent from the registered 10,000-copy, 1,000-species Simulation A GTR+R4 CLI search. The harness restored the fitted model, branch lengths, eta zero and the incumbent score, then started both paths from the same fresh fixed-coefficient warmup. Both orders used the same eight Xeon 6966P-C physical cores, native Release executable and BEAGLE runtime. The timings cover the root phase through cache teardown. The live cache contents from the original fit were unavailable.

| Order | Root-phase wall s | Root-phase CPU s | GNU peak RSS increase MiB | Other core activity |
| --- | ---: | ---: | ---: | ---: |
| Ordinary first | 8.325 → 3.927 | 8.254 → 13.545 | 57.60 | 0.16% → 1.20% |
| Windowed first | 8.487 → 3.951 | 8.428 → 13.570 | 57.79 | 0.12% → 1.61% |

The matched phase was 52.83–53.45% faster. Every run scored the same 19,997 roots and matched the archived order, log likelihoods, ascertainment, prior, screening cutoffs and returned incumbent. The windowed scorer supplied 19,996 table scores and used the ordinary fallback for the same near-incumbent root. It used 160,138 joins across the windows. The controlled interruption occurred after 18,449 physical joins and returned no table. Both explicit-memory exclusion and the unchanged native prefix were tested, including all 87 prefix rows and an ordinary score after fallback. [Original CLI and full-table evidence](dtlx-incumbent-eta-zero-warmup-20261205.md)

An eight-window check reproduced the numerical results. It saved 0.955 seconds and about 3.37 CPU seconds against 12 windows in one qualifying order. The reverse order missed the co-load difference limit, and neither ordinary comparison in that allocation qualified. The integrated choice uses the two qualifying ordinary-to-12-window orders. A structural replay on the registered Simulation B and C trees found similar counts of live direction rows. The measured elapsed time and RSS figures apply to Simulation A. The earlier whole-CLI allocation has zero qualified timing pairs.

## Partially booked incumbent scan

An actual CLI run with an explicit 60,000-evaluation cap entered the inactive eta-zero main stage with room for 16,605 of 19,997 roots. It completed those roots in the original order, refused the next root at the same evaluation count and independently verified the returned incumbent. All scored roots matched the archived ordinary witness. The clean native GCC Release build passed all 78 tests.

On the frozen prefix, the scratch windowed scorer reproduced those 16,605 scores, the near-incumbent fallback, the refused next edge and the independent result. Its baseline-first candidate missed launch admission. The other order took 7.018 → 3.262 seconds and added 58.97 MiB peak RSS, with a 9.00-percentage-point activity gap above the registered 5-point limit. Neither order qualified. The production path requires the entire root scan to fit the evaluation allowance. [Machine-readable evidence](dtlx-incumbent-eta-zero-windows-20261205.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-incumbent-eta-zero-windows-20261205.json.gz)
