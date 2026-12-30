# Identity projections for pairs of DNA partials on NEON

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Change

The pinned CPU4 category loop can use the corresponding partial
plus zero in place of an exact identity dot product on one or
both edges. NEON multiplies four values per site in two halves.
The dense projection retains CPU4's state order. A first-entry
check keeps the helper out of ordinary calls. Compare all sixteen
coefficients ignoring the padding column. Start at eight patterns,
require non-overlapping destinations, and reject negative inputs,
negative zero and nonfinite partials on the shortcut side. On a
late refusal CPU4 replays the entire category from its disjoint
inputs. Reuse the matrix and high-word checks for compact tips.

The regression compares a 35-pattern update against seven
five-pattern partitions that force the original CPU4 loop. It
includes left, right, double and near identities, signed zero
and a subnormal. The same output must be obtained for both widths.

## Direct measurements

Apple M2 Max, Apple Clang 21, CPU-4State-Double, manual scalers,
four categories. Compare the same calling executable with the old
and new plugins. Each run checked loaded libraries and output
digests. A randomized comparison with seed 781273, 9, 17, 81, 131
and 584 patterns, 24 trials, six matrix cases and both partition
modes matched all 3,787,776 output doubles bitwise in each of the
two panels. These tests included nontrivial dense matrices,
subnormals, signed zeros, late refusals and a near identity.

Timed calls used 81 and 584 sites, whole and eight-partition
updates, floor(1,000,000 / patterns) updates per observation and
eight alternating paired orders after a warm-up pair. The repeat
reversed the first order. Times are sums. The build plugin
`c019a279` and the installed plugin `7405a667` have the same kernel.
The latter includes the regression test. Both used baseline
`e4f41cb5`.

| Panel | Identity edges | Wall s | CPU s | CPU change |
| --- | --- | ---: | ---: | ---: |
| Build | Dense | 0.37800 → 0.34291 | 0.35886 → 0.34226 | -4.63% |
| Build | Left and right trials | 0.69489 → 0.43938 | 0.69194 → 0.43865 | -36.61% |
| Build | Both | 0.34484 → 0.16224 | 0.34262 → 0.16201 | -52.71% |
| Build | One left category | 0.38962 → 0.31308 | 0.35541 → 0.31241 | -12.10% |
| Installed, reverse | Dense | 0.33816 → 0.34310 | 0.33518 → 0.34028 | 1.52% |
| Installed, reverse | Left and right trials | 0.67661 → 0.49407 | 0.67091 → 0.45654 | -31.95% |
| Installed, reverse | Both | 0.33768 → 0.18918 | 0.33532 → 0.17811 | -46.88% |
| Installed, reverse | One left category | 0.33985 → 0.32716 | 0.33680 → 0.31389 | -6.80% |

## Real alignments

The [Triphyophyllum DNA protocol](subtree-scale-storage-20261230.md#real-triphyophyllum-orthogroups)
used four GTR+R4 families with DTLX ML, eight threads, all roots,
automatic η, one round and 10¹² evaluations. All three panels
used the same files and starts per family and checked actual
loaded libraries. Each row sums AB and BA. Memory is maximum RSS
and sequence time is exclusive. Scores and evaluations are per fit.

An earlier implementation (`98ac83c9`) duplicated the loop around
a category precheck. On OGs 42, 35 and 38, six pairs, elapsed
totaled 101.41 → 100.16 s, CPU 163.22 → 160.89 s and exclusive
sequence time 36.71 → 35.14 s. Its dense control took 4.42% more
CPU. The final version places the check directly in the loop.

### First comparison

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 39.02 → 36.76 | 56.12 → 56.69 | 491 → 506 | 10.31 → 9.50 | 141372 | -159099.718328 |
| 35 | 34.06 → 37.85 | 48.36 → 51.55 | 501 → 506 | 15.63 → 15.71 | 162568 | -21924.698171 |
| 38 | 41.79 → 43.11 | 68.55 → 69.71 | 683 → 892 | 13.20 → 12.93 | 157326 | -167035.266939 |
| 65 | 17.73 → 17.70 | 36.66 → 36.50 | 777 → 801 | 4.47 → 4.27 | 101118 | -85156.811088 |

### Repeat in reverse order within each family

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 31.97 → 30.60 | 46.45 → 45.24 | 482 → 513 | 14.60 → 13.45 | 162568 | -21924.698171 |
| 42 | 25.02 → 25.21 | 43.65 → 43.80 | 526 → 548 | 8.32 → 8.18 | 141372 | -159099.718328 |
| 65 | 17.62 → 17.62 | 36.57 → 36.50 | 789 → 779 | 4.41 → 4.25 | 101118 | -85156.811088 |
| 38 | 36.93 → 37.13 | 63.97 → 64.34 | 724 → 817 | 12.34 → 11.70 | 157326 | -167035.266939 |

All 44 real-data fits including the earlier version reached the
round cap. There were no normal stops, missing fits, failures or
timeouts. All 22 pairs agreed on evaluation counts, tree and
trace hashes, model and joint, sequence and reconciliation scores.
Mutual RF was zero.

The first final-code panel overlapped other checks. It took 2.13%
more wall and 2.27% more CPU time. With those checks finished,
the reversed repeat used 0.88% less wall and 0.40% less CPU time.
Exclusive sequence evaluation fell 2.74% and 5.27%, respectively.
Across both panels elapsed rose from 244.14 to 245.98 s. The
change targets the measured kernel and sequence savings. No
end-to-end or memory improvement is claimed.

Mac Release CTest passed 121/121 in 217.59 s. Both BEAGLE kernel
regressions passed with ASan and UBSan on the Mac and in Ubuntu
arm64 GCC 13.3 Release. The [five-method control](../five_method_comparison.md)
finished all 560 fresh fits with unchanged results.
