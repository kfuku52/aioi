# Independent dense certification near the DTL stability margin

In the 10,000-copy Simulation B LG+R4 run 135166562.0, the search
reached 282,727 evaluations and finished its search budget. The final
dense verification could not certify the fitted mean-progeny matrix
and terminated before writing an endpoint. The search had a finite
incumbent at that checkpoint.

The dense checker now uses a balanced, outward-rounded sum for rows
near the existing `1 - 1e-12` limit. It uses extended precision where
available. If the independently factored dense matrix cannot certify
the positive vector from its own solve, the reference backend tries a
tree-transfer vector and checks every inequality against the dense
coefficients. Both routes enforce the same spectral margin. The full
sequence and reconciliation likelihood checks remain independent.

On a 1,025-row synthetic system with analytically known spectral
radius, the prior grouped reduction rejected a valid represented gap
of about `1.012e-12`. The corrected check accepts that system and rejects
the `0.9e-12` gap. The regression also tests the supplied uniform witness.

The signed 1,000-species Simulation B tree gave a second reproduction
at duplication `0.66`, transfer `0.00011100942212003196` and loss `0.12`.
An eight-copy, 64-column LG+R4/DTLX fixed input at η=0.2 returned the
same subcriticality error in the baseline on macOS and Shirokane.
The revised build completed on both hosts with sequence log-likelihood
−2196.3641378411207 and reconciliation log-likelihood
−125.48186293492101. The search-to-independent reconciliation difference
was −3.13 × 10⁻¹³ on each host. Shirokane job 135186074 preserves the
two exit codes, model, inputs and output inventories. The subsequent
full-size reproduction uses the 282,727-evaluation cap in jobs
135182456, 135182950 and 135184801.

The baseline failed the new spectral-margin regression. The corrected
build passed 111 macOS Release/reference CTests, both focused sanitizer
checks and both focused GNU checks. The standing comparison passed 560
executions and all 1,120 independent RF checks. The fixed inputs, build
archives and job receipts are in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
[Standing five-method results](../five_method_comparison.md)

The paired GNU standing run (135187108) verified all 1,120 output
inventories and 2,240 independent RF values across both arms. It used
packaged GCC runtime libraries with embedded loader paths and recorded
the actual plugin digest. Two setup jobs stopped before launching a
case because the collector could not resolve the standalone plugin.
The completed run used an explicit install RPATH for that plugin.

## Full Simulation B reproduction

The fixed-work reproduction used 10,000 gene copies, 256 amino-acid
columns, the signed 1,000-species tree, LG+R4/DTL and eight physical
Shirokane cores. Branch optimization was off. All three arms reached
282,727 evaluations.

| Job | Certificate | Exit | Wall s | Peak RSS MiB | Verified joint log-likelihood | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135182456 | Earlier search witness and dense verifier | 2 | 2,190.93 | 4,308.03 | — | — |
| 135182950 | Balanced dense sum | 2 | 1,715.23 | 4,282.81 | — | — |
| 135184801 | Balanced dense sum and independently checked tree witness | 6 | 1,753.87 | 4,282.07 | −1,316,072.885954731 | 114 |

The first two jobs reached the same rates and stopped during final
verification without writing endpoints. The complete fix reached the
evaluation ceiling and emitted a verified endpoint. It selected slightly
different rates during search. The reported final reconciliation check
agreed with the search score. The baseline ran on a different host.

Job 135195416 applied the original duplication `0.72903299860272031`,
transfer `3.7920188014736353e-08` and loss `0.0019145475104774038` to the
same eight-copy fixed input above. The baseline exited 2 and the complete
fix exited 0. The verified joint log-likelihood was −2379.747842660115 and
the independent reconciliation difference was 2.84 × 10⁻¹⁴.

## DNA reproduction at 10,000 copies

The GTR+R4/DTL reproduction used the signed 1,000-species Simulation B
tree, 768 DNA columns, eight physical EPYC cores, fixed branch lengths,
an eight-round limit and a 326,402-evaluation ceiling. The two
executables ran on separate hosts and fitted slightly different rates.

| Job | Verifier | Exit | Evaluations | Whole wall s | Peak RSS MiB | Verified joint log-likelihood | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135207397 | Earlier independent verifier | 2 | 326,402 | 2531.20 | 2630.53 | — | — |
| 135207400 | Corrected independent verifier | 6 | 326,400 | 2923.15 | 2772.26 | −2,866,523.1751089026 | 116 |

The earlier process had a finite search objective of
−2,866,523.175173255 and aborted during independent final verification.
The corrected process reached the round limit and returned a verified
partial endpoint with zero difference between the reported and
independently recomputed reconciliation likelihoods. The wall times
describe these reproductions on separate hosts.

Job 135218356 used the earlier fitted rates as exact fixed inputs:
duplication `0.72903296054146838`, transfer `3.7920197403133345e-08`
and loss `0.0019145093231606098`. It retained the signed species tree
and used the first 64 DNA columns of one registered copy for each of
eight selected species. The earlier verifier exited 2. The corrected
verifier exited 0 and returned joint log-likelihood −747.1726597741967,
with an independent reconciliation difference of zero.
