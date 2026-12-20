# Joint branch and FreeRate steps on large DTLX trees

A higher fitted joint log likelihood qualifies an ML search improvement
even if its unrooted RF distance to simulation truth increases. Keep both
measurements. In the DNA example below the fitted objective increases by
1.3100 and three true splits disappear. The ranking is sensitive to one
alignment column.

## Search change

The candidate extends a direction measured during alternating optimization
of branch lengths and substitution parameters. The topology, undated
reconciliation parameters and η stay fixed during each line search.
The existing sequence kernel scores the entire candidate tree. The
reconciliation term is unchanged by substitution lengths under this model.
The search uses the existing ML objective and its usual budget checks.

On an adaptive SPR stall, a gain in (0.03, 1) starts up to two additional
fit and branch cycles. Both need gains above 0.03 to try extrapolation.
Starting at the second endpoint, add 0.5, 1, 3, 7, 15, 31, 63 or 127
times the most recent increment, in order. The direction stays fixed.
Use bounded linear steps for lengths and relative rates, log steps for
relative weights and exchangeabilities, and log ratios for GTR frequencies.
The fixed reference coordinates stay at one. Stop at the first failed
improvement or exhausted budget. Accepted trials appear as
`line-lengths-rates`. Resume topology search on the next round.
[Eligibility and stopping rules](../file_formats.md) restrict this
schedule to large constant undated DTLX ML with GTR+R4 or LG+R4.

## Registered Shirokane runs

The archived 0.1.57-dev pilots used the large-b simulations with 1,000
species and 10,000 gene tips, 768 DNA or 256 amino acid sites. Inputs,
initial tree, mapping and starting-model settings matched within a
datatype. Each task used eight bound cores, a fixed root, automatic η,
adaptive radius-four then unrestricted SPR, SPR batching, positive-start
NNI batching, no sequence seed, no positive SPR stop threshold, 100,000
rounds and a 10¹² evaluation ceiling. Root support and traceback were off.
The wall cap was 28,800 s for m79 and 14,100 s for the other builds.

m79 is an earlier comparison point. m144b is the control for u150 (extra
alternating fits) and u171 (extra fits plus a verified line). Rows show
elapsed seconds, maximum process RSS, fitted joint log likelihood, raw
unrooted RF to truth and estimated competing cores on the allocated CPUs.
The latter is other CPU seconds divided by wall seconds.

| Model | Build and task | CPU | Stop | Wall s | RSS MiB | Joint log L | RF | Other cores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | m79 136534765.1 | Xeon | normal | 25522.84 | 5854.6 | −2814516.054544 | 52 | 0.82 |
| GTR+R4 | m144b 136553658.1 | EPYC | wall cap | 14103.60 | 5828.4 | −2814519.184625 | 50 | 2.24 |
| GTR+R4 | u150 136554915.1 | EPYC | wall cap | 14103.79 | 5823.4 | −2814517.988944 | 48 | 2.07 |
| GTR+R4 | u171 136561415.1 | EPYC | normal | 5256.46 | 5843.9 | −2814514.744521 | 58 | 2.09 |
| LG+R4 | m79 136534766.2 | EPYC | wall cap | 28807.28 | 9371.3 | −1304418.188191 | 174 | 1.46 |
| LG+R4 | m144b 136553659.2 | EPYC | normal | 12001.68 | 9410.9 | −1304418.175744 | 174 | 2.54 |
| LG+R4 | u150 136554916.2 | Xeon | normal | 9544.03 | 9424.6 | −1304418.163243 | 174 | 2.35 |
| LG+R4 | u171 136561417.2 | Xeon | normal | 9043.96 | 9427.3 | −1304418.163243 | 174 | 0.92 |

All eight saved results were readable. Five stopped normally, three hit
the wall cap, and none failed or hit a round or evaluation cap. Capped
scores are provisional. Xeon denotes 6966P-C and EPYC denotes 9654.
Timing differences across builds, hosts and load cannot isolate the
effect of the line search. No all-root or integrated 0.1.58-dev
completion time follows from this table.

The DNA u171 trace contains eight accepted points gaining 3.89872 in
one round. It finished after 45 rounds and 5,641,691,098 evaluations.
m79 finished after 151 rounds and 19,314,183,607 evaluations. Other code
also changed between them. The LG u150 and u171 endpoints, fitted
parameters and search traces agree exactly, including 91 rounds and
10,823,187,629 evaluations. LG accepted zero extrapolations.

## Why did RF increase?

The following post hoc checks use the two DNA searches that reached
normal stops. Fixed evaluation with the integrated 0.1.58-dev build on
Apple M2 Max reproduced both archived objectives within 1e-7. The change
from m79 to u171 was +1.310037 in sequence log likelihood and −0.000013
in reconciliation log likelihood. No penalty was active.

All 9,997 nontrivial unrooted splits were reconstructed from the tip
labels of each tree. Three splits present only in m79 matched truth and
had estimated length zero. Their replacements in u171 were absent from
truth and had lengths 0, 0 and 0.00725881. With the 19,995 common rooted
edges assigned u171 lengths and the three unique edges in each tree set
to zero, both sequence scores were −2791158.499819 under the u171 model.
Restoring the single positive alternative edge gained 0.745266 on that
fixed background. This contrast does not reoptimize any other edges.

### Fixed coefficients, refitted branches

For each fitted parameter set, score both topologies with that same
GTR+R4, DTLX rates and η. Start with the saved branches for each tree.
The local diagnostic repeats the native two initial branch sweeps,
stopping at the sequence fit hook before any parameter or topology move.
Check the unchanged topology after each pair of sweeps and stop when
the gain over two sweeps falls below 0.0001 or after 12 sweeps. Both
matched fits stopped after two sweeps and both crossed fits after six.
Use the fixed reconciliation score evaluated for each topology and
parameter set. These are local branch optimizations with fixed models.

| Coefficients | m79 log L before | u171 log L before | m79 log L after | u171 log L after | Difference after |
| --- | ---: | ---: | ---: | ---: | ---: |
| m79 | −2814516.054544 | −2814525.632367 | −2814516.054543 | −2814515.506950 | +0.547593 |
| u171 | −2814525.428135 | −2814514.744521 | −2814515.292151 | −2814514.744520 | +0.547631 |

### Sensitivity to alignment columns

The [paired site differences](free-rate-line-sites-20261220.tsv) give
u171 minus m79 sequence log likelihood with the refitted branches.
All 768 site patterns were unique. An edge profile with one unit weight
at a time reproduced the native sequence totals within 1e-6. With either
coefficient set, column 589 (one-based) contributes about +0.77255.
Independent fixed evaluation after omitting this column gives a joint
difference of −0.22496 with m79 coefficients and −0.22492 with u171
coefficients. Column 589 was selected after inspecting contributions.
Both searches used all sites and the omission check kept fitted states
fixed. It supplies no reason to delete that column from the analysis.

Drawing 768 columns with replacement 100,000 times (NumPy default_rng,
seed 20261220, reset per coefficient set) gave positive sequence
differences in 66.58% and 66.57% of samples respectively. The central
95% ranges spanned roughly −1.44 to +2.97. This measures sensitivity of
two fixed fits. It does not estimate clade support from a refitted
bootstrap. A single simulated family cannot establish model bias.
Independent simulations with short internal edges and held-out sites
would help separate sampling variation, unresolved bifurcations and
systematic model errors before revising the likelihood.

## Integrated checks

The Release build passed 113/113 CTests and the installed version
contract. The parameter tests cover GTR and LG, rejection, interruption
and an independent positive-edge rescore. A separate search diagnostic
used a 4,096-tip balanced zero-length DNA tree with one constant column
and three controlled frequency updates scored by native pruning.
The adaptive path accepted eight line steps. An evaluation cap of
204,649 interrupted it after three steps and the independently rescored
state agreed within 1e-8. At the same cap a positive stop gain of one
disabled the line. This diagnostic checks scheduling and budget behavior.
The [standing comparison](../five_method_comparison.md) checks other
methods and inputs. The full 10,000-tip pilot searches have not been
repeated with the integrated build.
