# Exact codon likelihood and branch-search acceleration

Freeze the release binary before editing. Its SHA-256 is
e98a65ae86b0972db231d36a0fa663c1d89f534886b4f3a168d22812212ffda6.
Use original stored commands, identical alignments, topology proposals, convergence
rules and evaluation budgets. Time complete one-thread processes on this host.
Select on the codon DTL R4I finite-time DLX-003 profile. Hold out the following
original-panel searches for confirmation (generator, history, index, datatype,
fitted reconciliation, site model).

| Generator | History and index | Type | Model | Site model |
|---|---|---|---|---|
| undated_forward | DLX-000 | codon | DTLX | R4 |
| finite_time_asymmetree | DTL-007 | codon | DTL | R4I |
| undated_forward | DL-007 | codon | DL | G4 |
| finite_time_asymmetree | S-007 | codon | DLX | equal |
| undated_forward | DTLX-005 | DNA | DTLX | R4I |
| finite_time_asymmetree | DLX-002 | amino acid | DLX | R4I |
| undated_forward | DL-002 | codon | DTLX | R4I |

The final three searches stress the prior evaluation/deadline limits.
Use one 180 s deadline per process. Alternate baseline/candidate order by
family. Collect wall/user+system CPU/peak RSS and retain every status. Require
exact equality of all score fields, final rooted tree with lengths, latent tree,
representative reconciliation, decoded events, fitted parameters and the search
trajectory counters in jointly returned results. Do not relax tolerances,
shorten the search or increase its budget. Report timed-out pairs separately.
Run the standing five-method suite, numerical references, and sanitizer checks.
This is a targeted engineering panel, not an estimate across the 120 families.

Also check scientific equivalence at the original NJ trees of all 120 distinct
coding families. Alternate GY94 and MG94, cycle G4, R4 and R4+I, use F3X4,
fixed parameters and DTLX. Compare the same rooted input with all original
codon sites and the representative reconciliation across binaries. Use these
as numerical checks only, separate from full-search time comparisons.

After freezing the final binary, repeat the finite-time DTL-007 R4I and
undated DL-007 G4 searches twice more in reversed/balanced order to assess
host timing variability. Report all repetitions and count each family once.
