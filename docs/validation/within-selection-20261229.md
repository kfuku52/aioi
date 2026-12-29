# Does a cost reduction identify within-species X1 events?

29 December 2026 JST · aioi 0.1.72-dev · M4/M6 · RQ-06, RQ-11, RQ-17

**Keep the likelihood model and standard event report unchanged.**
Across the 570 histories with within-species X1, removing that option
left duplication, transfer and empty-boundary counts unchanged.
Requiring a strict cost reduction therefore suppressed every such
block. It also changed some mixed blocks, despite keeping the mixed
rate fixed. Protecting their exact positions avoided those changes
but lost all 739 correct calls in the one-species positive controls.

## What the experiment changes

The [development executable](../../benchmarks/x1_within_trial.cpp)
compares two conditional models on the same rooted gene tree, mapping,
detection, origin and D/T/L rates. The baseline uses the saved η in
both scopes. The alternative sets η to zero only at parents with one
represented species, keeping the saved η at every other parent. Use
the union of mapped descendants before choosing a rotation. This scope
does not identify the time or biological cause of an event.

Each model sums over histories, then separately recovers and independently
replays its best history. This preserves a valid history, including
overlapping alternatives and consumed nodes. Neither tree nor rates are
refitted. There is no local deletion of individual blocks. The baseline
must reproduce the saved summed log likelihood within 1e−8.

For each family with a baseline within-species block, require
`logR(baseline) − logR(restricted) > 1e-8` and the indicated cost test
to keep the baseline. Otherwise choose the restricted history. Keep the
baseline when restriction is infeasible or no within-species block was
called. The cost is D + w × (T1 + T2) + (empty boundaries − T1).
The last term counts one-sided speciations. Unobserved descendants can
also arise through incomplete detection. This proxy neither counts
all losses nor counts a hidden transfer twice. We exclude X from the
cost to test whether it explains other events.

* `strict` requires strictly smaller cost with w = 1.
* `nonincrease` allows equal cost with w = 1.
* `double_T` and `double_T_nonincrease` use w = 2.
* `strict_lock` adds a veto to `strict`. Keep the original history if
  changing it would change any mixed X1 assignment. Compare multisets
  of parent, latent consumed and observed joined clades. This determines
  the fourth feature (the remaining clade) regardless of child order.

## Plant families

The [20 archived fits](x1-species-20261223.md#triphyophyllum-check)
cover ten Triphyophyllum OGs with DNA GTR+R4 and protein LG+R4.
The fits are from 0.1.57-dev. We re-evaluated both models with 0.1.72-dev.
The two encodings of an OG are related. There is no event truth.
The earlier DTL versus DTLX comparison removed **all** X1 opportunities.
Here only the within-species rate changes.

| Rule | Within X | Mixed X | Inputs with altered mixed assignments |
| --- | ---: | ---: | ---: |
| Current | 1,850 | 216 | 0/20 |
| Strict | 0 | 204 | 6/20 |
| Double transfer cost | 0 | 204 | 6/20 |
| Non-increase | 1,850 | 216 | 0/20 |
| Strict with mixed assignments protected | 892 | 216 | 0/20 |

Strict lost 61 mixed assignments and introduced 49, so the net loss
of 12 understates the change. The 11 inputs with within-species X
all had higher summed likelihood at the baseline and exactly equal
unit cost. Protecting mixed assignments preserved six of these inputs.
The other five lost 958 within-species calls and a total of 143.36
conditional log-likelihood units. These reductions cannot be interpreted
as confirmed removal of false positives.

As a separate reporting check, we retained only baseline within-species
blocks also found in the fixed-root support report (256 draws, threshold
0.35), leaving all mixed blocks alone. This gave 486 within-species
calls. This intersection lists supported features. It does not reconstruct
a complete reconciliation.

## Known histories

We reproduced all nine conditions of the [scope calibration](x1-scope-profile-20261223.md)
with 200 replicates each plus eight deterministic shape controls. We
added matched positive controls for 16 and 64 copies from one species,
200 each, with true within η = 0.6. We held the observed gene tree and
D/T/L fixed, estimated a shared η as in the original protocol, and
recorded the exact planted rotations. Simulation counts refer to
occurrences. A correct event matches all the clades in the
[established X1 feature](../../benchmarks/generax/event_accuracy.py).
The mixed controls reuse latent trees across rate settings.

| Simulation | n | Truth | Current | Strict | Strict with protection |
| --- | ---: | ---: | ---: | ---: | ---: |
| One species, no X, false within calls | 800 | 0 | 2,733 | 0 | 0 |
| One species, true within X, correct calls | 400 | 4,822 | 739 | 0 | 0 |
| Two species, true within X only, correct calls | 200 | 316 | 0 | 0 | 0 |
| Two species, both types, correct within calls | 200 | 200 | 32 | 0 | 15 |
| Two species, mixed X only, correct mixed calls | 200 | 3,031 | 2,022 | 2,021 | 2,022 |
| Two species, both types, correct mixed calls | 200 | 3,015 | 2,019 | 2,016 | 2,019 |

Two additional two-species null conditions (400 trees) had no baseline
calls. The eight shape controls are excluded from random frequencies.
In single-species nulls the 2,733 baseline calls occurred in 189/800
trees. The support intersection above left 813 false calls in 136 trees
and retained 298 of the 739 correct calls on single-species positives.
A null result for the shared rate on the within-only two-species data
leaves no baseline calls for a stricter rule to improve.

For the one-species positives, mean normalized rooted RF to the true
latent copy tree fell from 0.4127 to 0.3231 with either strict rule.
195 trees improved, 17 worsened and 188 tied. In these data a policy
that calls no within-species X can improve average latent topology
while losing every exact true within call. We compared rooted
nontrivial clade sets, normalizing by 2(n − 2). Each inverse rotation
replaces the observed joined clade with its latent consumed clade. We
verified the planted replacements against the original latent trees.
Observed gene trees stay fixed by construction. This experiment cannot
establish the effect of using a cost rule during topology search.

On the [historical 600-family panel](../loss_roots_20261120.md),
all three baseline within-species calls were false. The protected
strict rule removed them, kept the 590 mixed calls and retained 430
exact mixed matches out of 665 true mixed blocks. The baseline recovered
none of 13 true within blocks. The separate [112-input JC control](../five_method_comparison.md)
had just one within-species call and 85 mixed calls. Neither panel alone
can calibrate detection in copy-rich OGs.

## Requiring individual support instead

We varied the minimum support for a within-species feature in the
original representative history. At all thresholds we kept the original
mixed features. The real column counts reported within-species features.
The other columns use the one-species simulations above.

| Minimum support | Plant calls | False calls on 800 nulls | Correct calls on 400 positives | False calls on 400 positives |
| --- | ---: | ---: | ---: | ---: |
| No filter | 1,850 | 2,733 | 739 | 2,563 |
| 0.35 | 486 | 813 | 298 | 756 |
| 0.40 | 340 | 563 | 230 | 525 |
| 0.45 | 246 | 410 | 163 | 353 |
| 0.50 | 169 | 294 | 121 | 237 |
| 0.60 | 35 | 96 | 52 | 72 |
| 0.75 | 0 | 0 | 0 | 0 |

The 0.35 cutoff is the existing report threshold. On the positives,
precision increased from 22.4% to 28.3%, while recall fell from 15.3%
to 6.2%. These data do not justify a new default cutoff. An exploratory
family logR gain threshold of 2 on cost ties retained 85 true calls
on the positives and 46 false calls on the nulls. This last check
does not protect mixed assignments.

## Large trees and cross-checks

We used five [saved 10,000-tip states](history-10k-20261229.md)
from four simulations, with 1,000 species each. The two Mosaic rows
come from the same simulation. We did not fit new topologies or
score these rows against planted events.

| Input | Original stop | Current within | Protected strict within | Mixed under both | Current logR minus restricted |
| --- | --- | ---: | ---: | ---: | ---: |
| X1-A, 137575126.1 B | normal | 1,892 | 0 | 357 | 315.78 |
| X1-B, 137575126.3 B | normal | 0 | 0 | 310 | 301.64 |
| Mosaic, η = 0.3 | fixed tree | 0 | 0 | 4 | 37.31 |
| Mosaic, η = 0 | evaluation cap | 0 | 0 | 0 | 0 |
| Skew, η = 0 | evaluation cap | 0 | 0 | 0 | 0 |

X1-A had 9,000 duplications, no transfers and no empty boundaries
under either model. X1-B illustrates why the sum can change even when
the best history contains no within-species block. Other histories
and the probability of passing through eligible nodes unchanged
contribute to the sum.

Including the separate 502-tip protein and DNA controls from OG42
(65 and zero within-species calls respectively) gave 2,947 states.
All restricted runs were feasible. Among the 570 baseline histories
with within-species X1, **every pair tied separately on D, T1, T2
and empty boundaries**. Any fixed linear weighting of these counts
ties on these data. In 454 pairs the baseline summed log likelihood
was higher by more than 1e−8. The protected rule retained the 54
baseline histories whose mixed assignments would change. It preserved
all mixed block identities across all 2,947 states.

This behavior has a simple explanation in a fully sampled subtree
with only terminal duplications. A binary tree on k copies contains
k − 1 duplications. Rotating it changes the grouping of those copies
and can alter its probability without changing this count. In more
general settings the optimal DTL history could also change. The
empirical ties do not establish an invariant for every input.

The maximum absolute difference between the current summed logR and
the saved value was 8.73e−11. Independent checks reproduced
the baseline block multisets, history weights and selection decisions.
The dense prototype was interrupted after 101.43 s on the first large
state with no complete row. The final diagnostic uses the existing
optimized solver for species trees with at least 1,024 nodes. Its
reference checks exercised both zero and positive transfer rates.
The other 2,942 results agreed exactly on all pre-existing fields.

On a shared M2 Max, a single Release process took 51.51 s and peaked
at 937.8 MiB for the five large inputs combined. This includes two
sums and two reconstructions per state. The remaining 2,942 inputs
ran in a separate 3.85 s process. Times from `/usr/bin/time -l` include
JSON I/O. The [five-method control](../five_method_comparison.md)
measures the usual searches separately.

## Reproducing the diagnostic

Use trusted, constant undated DTLX states, one JSON object per line.
The executable is built only with benchmarks enabled. It writes one
JSON record per state, with both histories' block identities and the
selection rules. It does not modify saved runs or install a CLI option.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BUILD_BENCHMARKS=ON
cmake --build build --target aioi_x1_within_trial
build/aioi_x1_within_trial --self-test
python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["reconciliation_state"]))' family.run.json |
    build/aioi_x1_within_trial
```

Use the [scope generator](../../benchmarks/generax/x1_scope_calibration.py)
for the additional controls. For each copy count `a` in {16, 64} and
replicate `r` from 0 through 199, generate the latent tree with Python
`random.Random(f"20261223/{a}/0/{r}")` and the rotation stream with
the same seed string suffixed by `/x`. Mark each leaf uniquely before
rotation and record parent, consumed child, joined pair and remaining
clade. Relabel leaves in observed order. Use D = 0.1, T = L = 0 and
a four-site JC alignment with identical sequences (`ACTG` per tip).
The 256 fixed-root draws for these controls use seed 20261223 + r.
With an unidentified
shared η the protocol uses zero. These are conditional tests on
copy trees. They do not model the accuracy of inference from sequences.
