# Certified outside recipient sums on Linux AArch64

The unrestricted DTL SPR scorer gathers recipient contributions
before propagating an outside message through the species-tree
solver. GCC 13 Linux AArch64 Release builds can accumulate
eligible nonnegative contributions with two binary64 components.
The bounds cover the ordered products, division and positive
tree sums through the binary64 rounding interval. If a row
cannot be certified, the original binary128 pass supplies the
vector. The existing transposed solve and its independent
residual check still run. The path applies to 1,023–8,191
species-tree nodes under the default floating-point environment
and outside explicit memory plans.

## Isolated DTL placement scoring

Eight pinned cores per job scored the first 524,288 unrestricted
SPR placements on two registered 10,000-copy, 1,000-species
simulations. The gene trees, species trees, mappings and DTL
parameters were fixed. The scorer returned the same raw likelihood
bytes for every placement in both repetitions per build. This
measurement covers DTL placement scoring before sequence fitting.

| Shirokane job | Input tree | Wall s | Process CPU s | DTL scoring s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135265758 | Simulation B DNA | 253.26 → 188.66 | 656.35 → 484.78 | 239.77 → 175.42 | 282.47 → 282.47 |
| 135265760 | Simulation X1 A protein | 253.69 → 191.31 | 656.80 → 485.33 | 239.63 → 177.20 | 287.88 → 287.91 |

Other CPU activity occupied 5.21 → 5.17 and 5.22 → 5.21
equivalent cores, respectively. The matched job-level CPU and
phase timings account for the substantial background load.
Separate audit arms repeated the binary128 calculation for every
certified vector and checked the result bit for bit. The audit
captured 66,335 of 66,447 vectors on the owner in Simulation B
and 66,386 of 66,483 in X1 A. Both returned the same 524,288
placement likelihoods as the controls.

## Installed inference comparisons

Both Simulation B DTL pairs used eight pinned cores, ML substitution
fitting, fixed branches, unrestricted SPR and a 2,400-second search
ceiling. The GTR+R4 pair also reached the same two-million-evaluation
ceiling. Its joint log-likelihood of −2840099.785167059, model, tree,
ordered trace and RF 118 matched. The LG+R4 pair reached the common
time ceiling with 881,167 and 980,541 evaluations. Both returned the
same model, tree, RF 118 and joint log-likelihood −1329212.6925066884.

| Job | Model and work limit | Process wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135266103 | GTR+R4, 2,000,000 evaluations | 2116.98 → 1924.00 | 3618.73 → 2988.07 | 8033.81 → 8033.81 |
| 135266104 | LG+R4, 2,400 seconds search time | 2421.97 → 2421.87 | 3658.96 → 3534.59 | 4692.88 → 4692.56 |

Other activity on the pinned cores was 5.03 → 5.13 equivalent cores
for GTR+R4 and 0.36 → 0.62 for LG+R4. The installed build (135266102)
passed 78 native CTests. Mac passed 111 reference CTests and the
560-run standing audit. The native standing regression (135266300)
matched all 560 scientific rows and all 336 paired fitted aioi results
and traces.

[Standing five-method comparison](../five_method_comparison.md)
