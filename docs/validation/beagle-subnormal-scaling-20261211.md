# Scaling subnormal BEAGLE partials

The CPU scalers normalize each site by its largest partial. The reciprocal
can overflow for a positive subnormal maximum. Multiplying a zero partial
by that infinity then produces NaN. The generic four-state and arbitrary-state
CPU loops and the four-category AVX and NEON loops divide each partial by
the maximum when its reciprocal would overflow. They retain the existing
multiply-by-reciprocal expression elsewhere.

The direct regression covers four and 20 states and one and four rate
categories. Two tips with one nonzero state of `2^-530` and identity
transitions produce a maximum of `2^-1060`. Its root log-likelihood matches
the analytic answer within `1e-12`. The AVX and NEON controls include
zeros, both zero signs and ordinary and subnormal positive values.
The pre-change scaler failed the new regression. Apple Clang passed all
111 Release/reference CTests and both focused sanitizer tests. GNU 13.2
passed both focused kernel tests in Shirokane build 135174240.

Triphyophyllum orthogroup OG0000035 contains 600 copies from 24 species
and 584 aligned amino-acid columns, with 552 distinct site patterns. On
macOS, `2bf8f10a` stopped with BEAGLE root error −8 after an incumbent at
162,464 evaluations. With the same executable and the revised CPU
plugin, LG+R4/DTLX reached the 250,000-evaluation limit and wrote the
branch-labelled tree, likelihood and trace. The final sequence and
reconciliation log-likelihoods were −11220.41229792244 and
−3661.5601874876193, with joint log-likelihood −14881.972485410059.
The fresh reconciliation check agreed exactly. An independent RF
calculation found 400 splits of symmetric difference to the starting
tree. This empirical input has no known true tree. Both macOS runs
requested eight workers. The candidate reported four active workers
and 990 MiB peak RSS.

The original GNU benchmark also returned root error −8 for both the
four- and eight-candidate settings in job 135166658.6. A separate
502-tip GTR+R4/DTLX control (135174985.1) matched every score, fitted
parameter, tree, trace and 45,000 evaluations. GNU follow-up runs for
the 600-tip case are 135174980.6 and 135174982.6. They use the registered
input hashes and the matched 250,000-evaluation ceiling.

The source, launcher and benchmark receipts are in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`. The macOS
control and candidate CPU-plugin SHA-256 values are
`20671ab713449fdf7912a41f846461745971a0995e15b16847554547f407401a` and
`08e8b1632141b82721380d91bfb3d2953b2df3ccf14b5e8eff297956724696dd`.
The Shirokane receipts record the actual plugin digest for each arm.
[Standing five-method results](../five_method_comparison.md)
