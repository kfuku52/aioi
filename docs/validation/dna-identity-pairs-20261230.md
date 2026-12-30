# Exact identity edges in four-state AVX partial pairs

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Scope

For at least eight active sites in one CPU4 category, check for an
exact identity matrix on either side. Compare the 16 coefficients
bitwise without the padding column. Under gradual underflow the
identity projection of finite nonnegative partials equals the
input. Reject negative zero, negatives, infinity and NaNs on the
shortcut side. A refusal computes that site and the rest of the
range with the original AVX loop. Keep the overlap fallback and
disable the shortcut under flush-to-zero. Reuse the matrix check
on the compact-state path.

The x86 unit test now covers left, right and double identity,
a late refusal, near identity, a nonzero offset, a padded stride
and flush-to-zero without denormals-are-zero. In the last case
a final multiplication by a large coefficient can turn an
unflushed subnormal into a normal value.

## Direct measurement

GCC 13.2 with contraction disabled, one pinned Shirokane core,
mjobs 137602305, kernel sources `7d0cc174` and `1a90de41`.
The final build `e4f41cb5` added a comment and test cases. The
driver used seed 728535 and four categories. Active lengths 7,
81, 572 and 1,792, offset two and seven extra stride positions.
All 192 comparisons agreed byte for byte including inactive
positions. Inputs included subnormals, signed zero, negative and
infinite entries, near identities and both floating-point modes.

All but the smallest size and the near-identity case were timed.
Each size and case ran ABBAABBA with floor(4,500,000 / patterns)
calls per measurement. Sums over 120 measurements follow.

| Input | CPU s | Change |
| --- | ---: | ---: |
| Both dense | 0.3867 → 0.3870 | 0.07% |
| Left identity | 0.3807 → 0.3087 | -18.90% |
| Right identity | 0.3808 → 0.3145 | -17.41% |
| Both identity | 0.3812 → 0.2332 | -38.84% |
| Both identity in one of four categories | 0.3808 → 0.3424 | -10.09% |

## Real Triphyophyllum DNA alignments

The [medium-tree protocol](subtree-scale-storage-20261230.md#real-triphyophyllum-orthogroups)
used the same four families and settings for GTR+R4, DTLX ML,
eight pinned threads, all roots, automatic η, one round, 10¹²
evaluations and 1,800 s per arm. Unlike the scale-buffer change,
the AVX shortcut also applies to OG0000065. Shirokane mjobs
137602333 used builds 137602032 and 137602323 and checked the
loaded plugin libraries. AB and BA are summed for wall, CPU and
exclusive sequence seconds. Memory is the larger maximum RSS.
Counts and scores are per run.

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 48.75 → 45.55 | 82.77 → 80.51 | 398 → 399 | 17.95 → 16.23 | 162542 | -21924.698171 |
| 38 | 59.42 → 60.01 | 129.54 → 129.31 | 580 → 578 | 11.11 → 11.59 | 157125 | -167035.266925 |
| 42 | 65.80 → 61.71 | 112.98 → 114.09 | 412 → 412 | 14.23 → 12.55 | 141581 | -159099.718328 |
| 65 | 39.20 → 36.56 | 71.47 → 71.50 | 583 → 582 | 9.19 → 8.88 | 100896 | -85156.793416 |

All 16 runs hit the intended round cap. There were zero normal
stops, failed, missing or timed-out fits. Every pair agreed on
evaluation counts, joint, sequence and reconciliation scores,
tree and trace hashes. Mutual RF was zero. Elapsed fell in six
of eight pairs, 213.17 → 203.83 s in total (−4.38%). CPU was nearly
flat at 396.76 → 395.41 s (−0.34%). Exclusive sequence time fell
6.16%. Shared load and the small CPU difference limit conclusions
about whole-run speed. OG0000038 took slightly longer by wall time.

Shirokane Release passed 92/92 CTests in 330.48 s. Mac Release
passed 121/121 with references in 248.30 s and completed the
[registered five-method control](../five_method_comparison.md)
with all 560 fresh results unchanged. The Mac exercises the
fallback for this x86-specific change.
