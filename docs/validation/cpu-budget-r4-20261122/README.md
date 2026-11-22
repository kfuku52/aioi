# CPU-limited R4 inference on a single gene family

Release build, Apple Clang 21.0.0, Apple M2 Max (64 GiB), one inference
thread, Python 3.9.6 benchmark driver, 2026-11-22.
All times labelled CPU are process user + system seconds. Cases ran on a shared
machine with overlapping fits and verification jobs. Work and numerical
equivalence were compared on the same inputs. The medium rows were measured before the final
existing-output collision check. The checked release reran both target and
quick tiers with fresh prefixes. A separate wall ceiling of 600 s
covered each entire process. The 1,000-species target has 10,000 gene copies in
one alignment. The copy grouping and the two swapped starting-tree labels
define one synthetic topology and one deterministic seed per size.

[Registered cohort, inputs and commands](../../../benchmarks/cpu_budget_r4/README.md) ·
[Machine-readable measurements](measurements.json.gz) ·
[Independent standing-suite audit](standing.json)

## Equal CPU ceilings

Both binaries share the new CPU meter. The meter-only binary uses the original
pruning code. On the delivered binary, large native DNA FreeRate subtrees reuse
identical ordered child site patterns, and the scalar protein kernel directly
selects transition entries for two unambiguous tip children. The independent
final sequence and reconciliation calculations use their existing reference
paths. All primary cases returned a feasible, freshly verified fit. The quick
tier comprises two arms per case, at most 120 charged CPU seconds plus
overshoot and finalization. The single completed search in each quick arm
stopped on its ordinary criterion before the CPU ceiling.

| Model | Tips | Delivered status | Meter-only joint log L | Delivered joint log L | Delivered whole-process CPU s |
|---|---:|---|---:|---:|---:|
| GTR+R4 | 32 | success | -17061.647 | -17061.647 | 8.07 |
| GTR+R4 | 128 | budget_exhausted | -67878.927 | -67878.927 | 15.02 |
| LG+R4 | 32 | budget_exhausted | -9827.266 | -9827.266 | 15.01 |
| LG+R4 | 128 | budget_exhausted | -39017.134 | -39017.134 | 15.03 |

Four medium fits used 120 CPU seconds each. Columns at 15–120 s give the best
committed primary objective observed by that time, retrospectively from one
progress log per fit. At a cutoff a pending trial or a better candidate in an
unfinished scan can become the returned incumbent during cooperative stop.
Only the returned state went through the independent final verifier.

| Model | Tips | 15 s | 30 s | 60 s | 120 s | Verified returned log L | NNI/SPR candidates |
|---|---:|---:|---:|---:|---:|---:|---:|
| GTR+R4 | 256 | -135215.97 | -135215.97 | -135215.97 | -134587.17 | -134332.38 | 406,679 |
| GTR+R4 | 1000 | -525716.02 | -525716.02 | -524642.83 | -524642.83 | -524417.19 | 84,107 |
| LG+R4 | 256 | -76767.21 | -76767.21 | -76767.21 | -76767.21 | -76458.52 | 77,022 |
| LG+R4 | 1000 | -296780.16 | -296780.16 | -296007.24 | -296000.73 | -295725.75 | 22,434 |

## 1,000 species, 10,000 tips, 300 search CPU seconds

Each row is one complete process returning exit 6. The first score and the
verification time are measured relative to the process CPU clock. Whole-process
CPU and peak RSS come from the parent. The reported objective is the joint
sequence and DTL log likelihood with fitted parameters, with higher values
preferred within a model. The native branch-sweep runs can finish with a large
number of accepted continuous updates and zero topology proposals.

| Model | Search | First scored CPU s | Charged CPU s | Verify CPU s | Whole CPU s | Peak GiB | NNI/SPR candidates | Accepted tree moves | Verified joint log L |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GTR+R4 | Meter only | 1.10 | 300.41 | 14.99 | 318.41 | 5.81 | 0 | 0 | -5246694.76 |
| GTR+R4 | Delivered | 1.24 | 300.15 | 14.77 | 317.99 | 5.72 | 0 | 0 | -5246670.68 |
| GTR+R4 | Early NNI | 1.16 | 300.17 | 15.38 | 318.95 | 5.84 | 195 | 1 | -5246702.83 |
| LG+R4 | Meter only | 1.73 | 301.18 | 15.96 | 320.25 | 8.03 | 0 | 0 | -2952834.22 |
| LG+R4 | Delivered | 1.85 | 300.71 | 16.00 | 319.66 | 7.95 | 0 | 0 | -2952810.25 |
| LG+R4 | Early NNI | 1.62 | 300.52 | 16.81 | 320.70 | 5.91 | 65 | 0 | -2952641.96 |

The meter-only runs spent about 40 and 109 wall seconds in initial branch
optimization (DNA and protein respectively) and 262 and 192 in sequence
parameter fitting. Both reached the limit before DTL parameter fitting or any
topology candidate. These inclusive, per-phase wall times should not be added
to the CPU measurements.

The experimental schedule used one initial branch pass and a deterministic
sample of approximately 64 evenly spaced NNI proposals, then continued ordinary
model fitting and search. The experimental binary differs from the profiled
production code only by [this benchmark patch](early-nni.patch). DNA reached
the ordinary topology scan and accepted a move. Protein scored 65 candidates
and accepted none. It spent 222 wall seconds on sequence parameter fitting and returned a higher joint score. The default run spent 181 wall seconds in that phase. This
single synthetic case did not establish a consistently superior schedule. The
default schedule stays at two initial passes. These pilot fits do not measure
the time to convergence.

## Fixed-work checks

Median whole-process CPU over three technical repetitions. Arms ran serially
within a case, with order reversed in the second repetition. In all 12
model-by-cap-by-repetition pairs the final score components, tree SHA-256,
evaluation counts and stop reasons matched exactly. Runs that reached initial
parameter fitting benefited more than runs ending inside the first branch
sweeps. Percentages describe these fixed prefixes.

| Model | Work reached | Evaluations | Meter-only CPU s | Optimized CPU s | Reduction |
|---|---|---:|---:|---:|---:|
| GTR+R4 | Branch sweep | 40,000 | 2.91 | 2.79 | 4.1% |
| GTR+R4 | Initial model fitting | 51,000 | 19.80 | 12.11 | 38.8% |
| LG+R4 | Branch sweep | 40,000 | 8.14 | 7.92 | 2.6% |
| LG+R4 | Initial model fitting | 46,000 | 23.17 | 20.62 | 11.0% |

The pre-CPU executable and the initial instrumented build also produced
identical scores and trees at 400 evaluations on all four quick inputs. A
separate fixed-root sequence-only control ran the four quick cases. All
returned a verified fit. The compressed evidence also contains intermediate
runs with their actual executable hashes, an additional production-equivalent
target run, and a rejected reordered ARM protein kernel. The latter changed
the branch-length trajectory and final score at 40,000 evaluations and was
excluded from production. A second explicit-FMA trial showed the same change.

No baseline speed ratio follows from spending 300 CPU seconds on both arms.
The large trial covers one family shape, two alignment lengths, one machine,
conditional root support off and the default initialization of the DTL rates.
The standing JC dataset and this R4 dataset have separate protocols.
