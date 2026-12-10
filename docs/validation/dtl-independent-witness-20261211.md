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
