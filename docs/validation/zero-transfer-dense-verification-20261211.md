# Zero-transfer work in independent reconciliation verification

The independent batched verifier skips recipient means when the transfer
coefficient is positive zero. Its normalized operands are finite and
nonnegative, so the transfer source is zero with the original arithmetic.
It still assembles the full dense system, factors it with the same pivoting,
and checks each right-hand-side residual.

In the qualified GNU AArch64 build, the dense factorization can omit an
update of an originally sparse reference system when the multiplier is
negative zero and every participating pivot entry has a finite negative
sign. Each skipped product is positive zero. Subtracting it preserves the
old value, including the sign of zero under the guarded rounding mode.

## Shirokane fixed-work comparisons

Both arms used the same eight pinned physical cores within each job, fixed
branches and rates, positive X1 eta, and a 120-evaluation safety ceiling.
The GTR+R4 input was Simulation X1 B with 10,000 copies and 1,536 nucleotide
columns. The LG+R4 input was Simulation X1 A with 10,000 copies and 768
amino-acid columns. The zero-transfer comparisons reproduced the exact
likelihood components, fitted state, rooted tree with lengths, RF to truth
and ordered trace. Every archive and listed output file passed its digest
check. All the FreeRate comparisons below ended at the evaluation ceiling.

| Job | Input | RF to truth | Final verification s | Whole wall s | Process CPU s | Peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135280246 | GTR+R4, transfer 0 | 128 | 23.26 → 4.59 | 27.20 → 8.43 | 28.08 → 9.10 | 2356.62 → 2356.56 | 0.74 → 0.66 |
| 135280247 | LG+R4, transfer 0 | 124 | 26.65 → 7.55 | 32.43 → 13.38 | 32.80 → 13.93 | 5212.75 → 5212.00 | 3.89 → 1.66 |

The GTR+R4 job ran baseline first on pca12. The LG+R4 job ran candidate
first on pca10. Competing load differed across the LG+R4 arms. In the
separate join-only controls, process CPU fell from 29.40 to 13.38 seconds
on GTR+R4 and from 33.67 to 16.65 seconds on LG+R4. The factorization-only
controls reduced reference factorization from 2.310 to 0.036 seconds on
GTR+R4 and from 2.232 to 0.037 seconds on LG+R4. These controls used the
same fixed-work inputs and also matched their complete outputs.

The positive-transfer LG+R4 control (135280248) also matched all its
outputs. Whole wall was 179.55 → 179.04 seconds under 5.51 → 5.42
equivalent cores of other activity. Process CPU was 90.61 → 90.86
seconds and peak RSS was 5284.69 → 5284.38 MiB.

The installed AArch64 build passed 78 CTests in job 135280245. The
integrated macOS executable passed 111 Release/reference CTests. Its
standing run verified 560 execution keys, output inventories and 336
exact fitted states, diagnostics and ordered traces.
[Standing five-method comparison](../five_method_comparison.md)

## Exact sparse residual products on AArch64

When the original matrix has a bounded nonzero index for every row and
sparse substitution has verified finite solution values, the independent
verifier can accumulate the nonzero products in column order. Each
right-hand side retains its own residual check. A separate
audit (135280666) matched the dense products under the qualified
floating-point mode, allowing equivalent signs of zero.

The installed GNU AArch64 comparisons used the same two registered X1
fixtures, eight pinned cores and 120-evaluation ceiling. Both matched
all fitted states, likelihoods, rooted trees, RF and traces exactly.

| Job | Model | Final verification s | Whole wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135281075 | GTR+R4 | 4.62 → 3.61 | 8.49 → 7.51 | 9.17 → 8.01 | 2356.62 → 2356.62 |
| 135281076 | LG+R4 | 7.54 → 6.40 | 13.27 → 12.11 | 13.96 → 12.60 | 5212.00 → 5211.94 |

The two arms ran in opposite orders across models. Other activity was
0.00 equivalent cores in both GTR+R4 arms and 0.04 → 0.12 for LG+R4.
Native build 135281074 passed 78 CTests. The installed Mac executable
passed 111 CTests and verified all 560 standing fits, including exact
fitted diagnostics and traces for the 336 aioi runs.
