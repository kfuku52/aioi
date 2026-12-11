# Exact large-tree SPR scoring

The Shirokane benchmarks use the signed simulated 10,000-copy,
1,000-species inputs. The sequence panels use B GTR+R4 with 768 DNA
columns and B LG+R4 with 256 protein columns. Each pair ran sequentially
in one eight-physical-core allocation on AMD EPYC 9654 with GCC 13.2
Release. The replay wall includes startup, traversal and writing scores.

## Zero-transfer inside joins

Without transfers, a species outside the ancestors of a clade's mapped
tips has zero inside support. The large-tree eta-zero evaluator records
the species LCA in its interned clade and solves the same triangular
system along the path from the LCA to the species root. The dense result
contains zero entries elsewhere. The solver uses the original label
multiplicity factor, residual tolerance and normalization. The gate is the existing
large inside evaluator at at least 511 species nodes and 8,191 gene
nodes, with exactly zero transfer and eta.

Job 134757146 applied the ancestor solver to source `aac0c253` in three
paired, alternating-order 8,192-placement unrestricted SPR windows
per dataset and transfer condition. All 12 ordered score streams
matched byte for byte, including the positive-transfer controls.

| Simulation | Offset | Transfer | Base median s | Ancestor median s | Base peak MiB, range | Ancestor peak MiB, range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 100,000 | 0 | 2.55 | 1.44 | 84.66–85.29 | 82.47–83.80 |
| C | 1,000,000 | 0 | 2.96 | 1.78 | 84.36–84.57 | 82.68–82.74 |
| B | 100,000 | 0.01 | 18.56 | 18.74 | 82.02–82.70 | 81.95–82.35 |
| C | 1,000,000 | 0.01 | 20.62 | 20.74 | 81.85–81.98 | 81.96–81.98 |

## Native site-pattern pairs

For large x86-64 DNA and protein native pruning with up to 2,048
patterns, a bounded reusable table records the first occurrence of
each ordered pair of child pattern representatives. It replaces the
temporary per-row hash nodes. Budgeted runs retain the existing path.
Only representative building changes. Pruning and accumulation use
the same site order and representatives.

Job 134757299 compared the prototype to `aac0c253`. All 18 paired
4,096-placement score streams matched byte for byte. Each window ran
three times, reversing order once. The eight requested workers used
four site workers in the measured frontiers.

| Model | Radius | Offset | Base median s | Reused table median s | Wall reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 0 | 0 | 5.22 | 3.28 | 37.2% |
| GTR+R4 | 0 | 100,000 | 10.03 | 5.56 | 44.6% |
| GTR+R4 | 4 | 0 | 4.80 | 3.09 | 35.6% |
| LG+R4 | 0 | 0 | 4.03 | 3.11 | 22.8% |
| LG+R4 | 0 | 100,000 | 7.20 | 5.19 | 27.9% |
| LG+R4 | 4 | 0 | 3.38 | 2.74 | 18.9% |

Peak RSS stayed within 1 MiB per pair. The separate branch-projection
reuse trial 134756681 also matched the ordered scores. Its timings
varied around the baseline.

After the scoring changes, jobs 134766687 and 134767084 repeated
the sequence windows with two, four or eight site workers inside
the eight-core allocation. Four workers were fastest in each matched
window. The two-worker median wall was 24–51% higher across GTR+R4 and
LG+R4. The eight-worker median was 16–19% higher in the GTR+R4 comparisons.
All 27 ordered score pairs matched.

## CLI and regression checks

Each fixed-work CLI pair used DTL with fixed zero transfer and R4
parameters, fixed rooting, unrestricted SPR and the same 800,000-evaluation
limit. The pairs reproduced the fitted model, counts, trace, tree
with branches, likelihoods and independent reconciliation verification.

| Job | Panel | Change | Base wall s | Trial wall s | Base peak MiB | Trial peak MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 134757490.1 | B GTR+R4 | Ancestor-path solve | 562.79 | 535.03 | 1,427.73 | 1,428.33 |
| 134757490.2 | C LG+R4 | Ancestor-path solve | 320.52 | 286.64 | 1,649.93 | 1,648.85 |
| 134757791.1 | B GTR+R4 | Site-pattern table after ancestor solve | 531.77 | 359.44 | 1,429.45 | 1,428.21 |
| 134757791.2 | C LG+R4 | Site-pattern table after ancestor solve | 301.58 | 248.38 | 1,647.95 | 1,647.83 |
| 134760651.1 | B GTR+R4 | Ancestor-path normalization and root mass | 350.60 | 323.59 | 1,428.00 | 1,428.17 |
| 134760651.2 | C LG+R4 | Ancestor-path normalization and root mass | 273.10 | 261.19 | 1,647.90 | 1,647.87 |
| 134760758.1 | B GTR+R4 | All three changes versus `aac0c253` | 516.60 | 307.23 | 1,428.47 | 1,430.85 |
| 134760758.2 | C LG+R4 | All three changes versus `aac0c253` | 340.12 | 284.80 | 1,649.61 | 1,647.88 |

The ancestor-path solve reduced whole-process wall by 4.9% for GTR+R4
and 10.6% for LG+R4. The subsequent site-pattern table reduced wall
by 32.4% and 17.6% in separate matched pairs.

The normalization follow-up works over the same path as the solve.
If the mapped clade's LCA is the species root, the root probability
uses the sole supported origin directly. The follow-up reduced wall
by another 7.7% and 4.4% in the matched CLI pairs.

## Positive-eta X1 with zero transfer

Every complete X1 rotation covers the same mapped leaves as the original
clade. The intermediate pair uses its own species LCA, then the final
join uses the LCA of the full clade. The existing normalized solver
and the ordinary accumulation over X1 terms give the same scores.

Job 134761761 repeated 64 placements three times per panel and rate
setting with reciprocal run order. All 24 paired streams matched
byte for byte. At transfer zero and eta 0.02, 0.08 and 1, the before
medians spanned 24.53–26.69 s and the ancestor medians 11.31–12.73 s.
At transfer 0.01 and eta 0.02, the medians were 145.25 → 142.60 s on B
and 148.33 → 147.49 s on C.

The fixed-work CLI pairs used the same fixed rates, `--x-rate fixed:0.02`,
fixed rooting, branch optimization off and 160 evaluations per arm. Every
pair matched the tree and branch lengths, model, trace, likelihoods and
independent reconciliation verification.

| Job | Panel | Change | Base wall s | Trial wall s | Base peak MiB | Trial peak MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 134761765.1 | B GTR+R4 DTLX | Ancestor rotations | 82.96 | 42.99 | 2,168.95 | 2,166.89 |
| 134761765.2 | C LG+R4 DTLX | Ancestor rotations | 79.33 | 45.75 | 3,545.95 | 3,543.63 |
| 134763767.1 | B GTR+R4 DTLX | Ancestor mixture accumulation | 46.52 | 43.19 | 2,166.59 | 2,167.30 |
| 134763767.2 | C LG+R4 DTLX | Ancestor mixture accumulation | 50.43 | 47.13 | 3,543.70 | 3,543.61 |
| 134764252.1 | B GTR+R4 DTLX | Combined source versus `aac0c253` | 88.97 | 42.40 | 2,168.82 | 2,166.66 |
| 134764252.2 | C LG+R4 DTLX | Combined source versus `aac0c253` | 108.02 | 68.11 | 3,545.75 | 3,544.23 |

The mixture follow-up sums and normalizes over the shared ancestor path.
In job 134762760, the ordered scores matched in all 12 paired
64-placement windows at eta 0.02 or 0.08. Against ancestor rotations
alone, median wall fell from 8.05 to 6.35 and from 8.21 to 6.23 s
on B. The C medians were 8.02 to 6.33 and 8.21 to 6.50 s.

The combined macOS arm64 Release/reference source passed 101 CTests.
The Shirokane GNU x86-64 Release source passed 78 native CTests.
The macOS `0c1c237db118c7082d9a31de5f75769db63640fe9e30250cdc024d369aeb1929`
binary completed all 560 fresh standing fits. All measured tree hashes,
objective values, eta and RF/quartet metrics matched the December 7
records. The output inventory audit checked 13,440 file hashes.


## Reusing site-pattern pairs on Apple silicon

Eligible AppleClang 21 arm64 native likelihood workspaces reuse
one bounded table of ordered child pattern pairs. The first
occurrence of each pair defines its representative in the same
postorder and site order as the previous map. The table applies
with at least 4,096 tips, at most 2,048 distinct site patterns
and the default memory policy. The reused table holds at most
4,096 slots. State and scaling arrays use the existing likelihood
code.

Each same-executable control scores 4,096 SPR placements on signed
Simulation B plus the starting likelihood. The model includes one
zero-rate category. All four pairs had byte-identical score streams.
The times exclude initial allocation and scoring of the starting
tree. The peak RSS covers the entire process.

| Model | SPR radius | Placement offset | Placements | Placement wall s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 0 | 100,000 | 4,096 | 3.35 → 2.16 | 1362.19 → 1362.06 |
| GTR+R4 | 4 | 0 | 4,096 | 2.66 → 1.81 | 1362.19 → 1362.25 |
| LG+R4 | 0 | 100,000 | 4,096 | 4.45 → 4.11 | 1992.34 → 1992.41 |
| LG+R4 | 4 | 0 | 4,096 | 3.61 → 3.39 | 1992.64 → 1992.66 |

The whole-command comparisons used eight requested threads on one
Apple M2 Max, radius-two SPR, fixed substitution coefficients and
optimized branch lengths. The 768-nt Simulation B run used DTLX
at fixed eta zero. Kew 4.0 locus 4691 has 184 amino-acid columns
and uses sequence-only ML branch and topology optimization. Each
pair stopped after one search round and visited 59,976 topology
candidates. The installed binaries reversed the prototype order.

| Pair | Input | Evaluations | Topology candidates | Whole wall s | Native row preparation s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prototype | Simulation B GTR+R4 DTLX | 1,268,001 | 59,976 | 99.10 → 84.61 | 59.02 → 43.78 | 134.08 → 119.97 | 2013.50 → 1999.69 |
| Prototype | Kew 4691 sequence-only LG+R4 | 1,195,375 | 59,976 | 182.68 → 171.87 | 137.96 → 127.79 | 284.78 → 273.91 | 2788.39 → 2795.64 |
| Installed | Simulation B GTR+R4 DTLX | 1,268,001 | 59,976 | 97.23 → 81.92 | 57.67 → 42.58 | 132.65 → 117.28 | 2011.48 → 2023.62 |
| Installed | Kew 4691 sequence-only LG+R4 | 1,195,375 | 59,976 | 180.00 → 172.44 | 136.16 → 127.86 | 282.02 → 274.40 | 2799.11 → 2763.61 |

Fitted branch lengths, likelihoods, diagnostics and ordered search
traces matched by dataset. Simulation B retained RF 24 to truth
and joint log-likelihood −2,957,057.8724143226.
Kew retained RF 4 to the starting tree and sequence log-likelihood
−202,199.4309065863. The reference-enabled Release build passed
111 CTests. The verified five-method comparison reproduced all
560 scientific outputs and all 336 fitted and trace records.

[Registered Kew 4691 inputs](../../benchmarks/cpu_budget_r4/kew_4691_suite.json)
· [Standing comparison](../five_method_comparison.md)

## Finite-radius SPR with exact zero reconciliation

Direct finite-radius SPR passes can use the existing structural zero
check before sequence scoring. The check requires zero loss, zero
transfer and fixed eta zero in the optimized undated model. The
pass must consume only joint scores and have a finite incumbent.
An impossible move still consumes one comparison at its original
position in the scan. Feasible moves keep the existing scoring path.
The eligibility check excludes component ranking, local MSC, MAD
rooting, eta profiling and the sequence and reconciliation batch
scorers for this finite-radius path.

The matched Simulation B inputs have 10,000 copies across 1,000
species and 768 nucleotide or 256 protein columns. The pairs ran
sequentially on the same Apple M2 Max with eight requested workers.
The protocol fixed the initial root, substitution, reconciliation
parameters and branch lengths, disabled batching and staging,
and searched a single radius-two SPR round. Each run scored
59,976 topology placements and made 59,977 evaluations. The two
installed binaries reversed the corresponding prototype orders.

| Pair | Model | Wall s | Process CPU s | Peak RSS MiB | Sequence scores skipped |
| --- | --- | ---: | ---: | ---: | ---: |
| Prototype | GTR+R4 | 113.09 → 82.41 | 113.29 → 82.84 | 2983.44 → 2984.47 | 11,786 |
| Prototype | LG+R4 | 72.22 → 55.81 | 72.62 → 56.24 | 4553.08 → 4506.88 | 11,778 |
| Installed | GTR+R4 | 122.18 → 86.28 | 122.39 → 86.69 | 2942.58 → 2946.23 | 11,786 |
| Installed | LG+R4 | 73.47 → 57.17 | 73.88 → 57.55 | 4478.75 → 4507.00 | 11,778 |

Each pair returned the same tree with branch lengths, ordered search
trace, fitted parameters and likelihood components. The final joint
log-likelihood was −2,972,925.9348543673 with RF 24 for GTR+R4
and −1,314,007.6742306491 with RF 44 for LG+R4. RF is the unrooted
Robinson–Foulds distance to the generating tree. These timings cover
a fixed-work round of joint topology search. The Release/reference
build passed 111 CTests and the standing audit covered 560 runs.
The raw streams, input digests, commands and timing records are under
`direct-lossless-spr-dec12-mac` and `direct-lossless-spr-integrated-dec12-mac`
in the December 11–12 benchmark workspace.
[Standing comparison](../five_method_comparison.md)

Shirokane build 135305829 compiled the same change with GCC 13.2
Release and passed 78 native CTests. Each job ran four arms on the
same eight pinned physical cores. GTR ran baseline, candidate,
candidate, baseline. LG used the reverse order. All arms completed
the same radius-two round, 59,977 evaluations and 59,976 topology
comparisons. Each job reproduced the fitted state and diagnostic
outputs, ordered trace, tree with branch lengths and RF.

| Job | Model and host | Baseline wall s | Candidate wall s | Baseline peak RSS MiB | Candidate peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 135305830.0 | GTR+R4, AMD EPYC 9654 node-c67be | 292.09, 292.98 | 196.36, 193.63 | 2278.87–2278.93 | 2278.46–2278.81 |
| 135305831.0 | LG+R4, Intel Xeon 6966P-C node-0205f | 151.14, 148.20 | 123.78, 117.36 | 3921.29–3921.30 | 3921.29–3921.30 |

Median wall fell 33.3% for GTR and 19.4% for LG. The candidate
skipped 11,786 and 11,778 sequence scores, respectively. The initial
positive-loss GTR control on node-0205f (135305832.0) measured
45.35 → 83.60 seconds with the same endpoint and zero structural
checks in both arms. The four-arm repeat with loss 0.002 on node-7dff8
(135310060.0) measured 85.10 and 83.87 seconds on the baseline and
86.81 and 85.23 seconds on the candidate. All four control arms
completed 12,000 evaluations with RF 24 and zero structural checks
or skips. Archive hashes, member hashes and fitted and diagnostic
states were verified for all four jobs.
