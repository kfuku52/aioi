# Recurrent C during tree inference

Use the [fixed-parameter search options](../file_formats.md#conversion-aware-rooted-nni)
with the [recurrent model](recurrent-conversion-20261223.md). The
[paired suite](../../benchmarks/generax/recurrent_conversion_20261223.json)
crosses 200 six-tip replicates with no copying, a terminal or ancestral
80-column tract, or both. Each starting tree is one of the eight NNI
perturbations of the known tree in cyclic order, with inherited branch
lengths. The true tree has no planted X events. All inputs use 384 JC
columns and shared DTLX settings. Root-averaged X is computed on the
selected unrooted topology. It is distinct from the rooted search's
fixed eta of 0.2. The simulations are favorable to the fitted C model.

## Can an ordinary shortlist miss the C winner?

The exhaustive reference scores all eight rooted NNI moves plus the
incumbent with recurrent C. An ordinary top-one screen uses only the
ordinary joint score to choose a challenger. The guide adds the top
move after masking MAP recipients if different, then scores both
on the original alignment. The table counts gaps above 1e-7 in the
best full-data log score after one round, with fixed lengths.

| Tracts | Comparisons | Ordinary misses | Extra candidates | Guided misses |
|---|---:|---:|---:|---:|
| None | 200 | 0 | 0 | 0 |
| Terminal | 200 | 5 | 5 | 0 |
| Ancestral | 200 | 9 | 9 | 0 |
| Both | 200 | 31 | 31 | 0 |

Of the 2,400 deliberately single-round runs, 800/800 exhaustive,
785/800 ordinary and 800/800 guided reached the round ceiling
after a move. The other 15 ordinary runs stopped without a move.
Every scan finished. This comparison isolates a single selection.
It does not guarantee that masking is safe as an exclusive filter.
The implementation preserves all ordinary candidates.

In a separate run, all 2,400 fixed-length NNI fits reached normal
stopping. Of the 800 ordinary top-one fits, 26 ended with a different
recurrent score than exhaustive local rescoring. With the guide all
800 final scores agreed to 1e-7. RF is raw symmetric difference.

| K and ranking | Exact rooted | Mean rooted RF | Exact unrooted | Mean unrooted RF | Mean X |
|---|---:|---:|---:|---:|---:|
| 1 ordinary | 767/800 | 0.0850 | 798/800 | 0.005 | 0.60563 |
| 1 ordinary plus 1 guided | 791/800 | 0.0225 | 800/800 | 0 | 0.60507 |
| All 8 | 791/800 | 0.0225 | 800/800 | 0 | 0.60507 |

The largest rooted change was for two tracts, from 175/200 to 196/200
exact trees. The same recurrent model ranks the shortlisted moves in
all three rows. This isolates the screening effect.

```sh
python3 benchmarks/generax/recurrent_shortlist.py --aioi build/aioi --directory shortlists
```

## Branch and topology controls

```sh
python3 benchmarks/generax/recurrent_search.py --aioi build/aioi --directory searches
```

All 6,400 fits reached normal stopping under a shared ceiling of 1,000
rounds and 200,000 evaluations, with a 300 s external guard per command.
Missing, failed, incomplete and timeout counts in this panel were each
0/6,400. Two development pilots were interrupted, first by a 100-round
limit and then by a 60 s process timeout. Results from those pilots
are excluded. The final run used six settings in one batch, followed
by the two matched ordinary and single-tract NNI controls. All settings
used the same installed binary, data, starts, K=4 and one worker per
fit. There was concurrent load. Timing describes cost on this host
and does not support precise relative speed claims.

Ordinary denotes no C. Single integrates over zero or one tract of
either scope. Recurrent allows repeated tracts of both scopes.
All rows fit branch lengths except the marked fixed row. Guided
rows add the masked shortlist. The score column evaluates every
returned tree and its lengths under **the same recurrent likelihood**.
It does not compare the native objectives of different models.

| Search | Selection | Exact rooted /800 | Exact unrooted /800 | Mean rooted RF | Mean X | Mean recurrent joint | Median wall s |
|---|---|---:|---:|---:|---:|---:|---:|
| NNI | Ordinary | 717 | 786 | 0.2300 | 0.60899 | −1371.944 | 0.0054 |
| NNI | Single | 779 | 800 | 0.0525 | 0.60507 | −1366.845 | 0.3686 |
| NNI | Recurrent guided | 800 | 800 | 0 | 0.60507 | −1365.982 | 0.2662 |
| SPR4 | Ordinary | 630 | 776 | 0.4475 | 0.61178 | −1372.585 | 0.0064 |
| SPR4 | Single | 739 | 800 | 0.1525 | 0.60507 | −1366.906 | 0.4571 |
| SPR4 | Recurrent guided, fixed | 788 | 800 | 0.0300 | 0.60507 | −1383.380 | 0.0093 |
| SPR4 | Recurrent | 783 | 800 | 0.0425 | 0.60507 | −1366.009 | 0.2991 |
| SPR4 | Recurrent guided | 783 | 800 | 0.0425 | 0.60507 | −1366.009 | 0.3135 |

With two planted tracts, the matched NNI rows recovered 144, 179 and
200 of 200 rooted trees. All 21 improvements over a single tract
were specific to this condition. With no planted tract all NNI rows
recovered all 200. The residual X estimate on the correct topology
is 0.60507 per family despite zero true X. The reduction from
ordinary NNI averaged only 0.00392 events (0.64%). All 14 X changes
corresponded to corrected unrooted trees.

Branch fitting raised the recurrent score over fixed lengths in
800/800 guided SPR pairs (mean +17.371), but worsened rooted RF in
five. The longest fit needed 509 sweeps. At K=4 the guide added 614
NNI and 2,138 branch-fitted SPR candidates without winning a move.
Its benefit here was confined to tighter screening. A starting tree
one NNI away makes this an easy control. These outcomes do not
justify a global default or a claim of general topology accuracy.

## Triphyophyllum DNA GTR+R4

We kept all columns and fixed the substitution, DTL and X parameters
of the archived fits. Each input tree is a [four-candidate NNI
winner](conversion-search-20261223.md) from the prior single-tract
experiment, written as the selected Newick with a trailing newline.
The SHA-256 prefixes distinguish the three starting trees.

| OG | Tips | Columns | Tree | Alignment | Mapping |
|---|---:|---:|---|---|---|
| OG0000035 | 600 | 1752 | a9b629ab54ff | f639cee31401 | 6137d17cd7e8 |
| OG0000042 | 502 | 1503 | 8f8ca311f683 | 457e0c225ba4 | 0b4e85bd05a7 |
| OG0000065 | 407 | 1803 | cda826b4473d | b588b9544474 | 43bc08c562a9 |

### Branch fitting on small induced trees

For a separate feasibility check, take the labels sorted lexically
and select zero-based ranks floor((i+0.5) × tips/8) for i=0 through 7.
Prune other tips, sum lengths across suppressed unary vertices and
drop the root stem. Keep the species tree and archived model parameters.
Run ordinary, recurrent and guided recurrent SPR4 with K=4 and
branch sweeps under the same ceilings as the six-tip experiment.
All 9/9 stopped normally. Guided and unguided recurrent results
agreed, with no masked proposals. RF compares the two returned trees.
There is no known true topology.

| OG | Recurrent score gain over ordinary winner | Rooted / unrooted RF | Mean X ordinary → recurrent | Recurrent branch trials |
|---|---:|---:|---:|---:|
| OG0000035 | 0.00063 | 0 / 0 | 1.1635 → 1.1635 | 387 |
| OG0000042 | 0.00007 | 0 / 0 | 0.6653 → 0.6653 | 2688 |
| OG0000065 | 2.55604 | 6 / 4 | 1.0105 → 0.9413 | 5810 |

### Full families

On full families we used the guided fixed-length NNI with K=1 and
two requested threads. Each ordinary candidate and any masked
alternative was judged against the same recurrent marginal. Only
one or two proposals per round received the full recurrent score.
The 502- and 407-tip runs stopped normally after one round and two
rescored candidates each. The 600-tip run accepted a guide-only
NNI and hit its 240 s search ceiling during the next guide calculation.
Budget checks occur between evaluations. Final verification and X
reporting are outside the search budget. We retained the partial
output and restarted from its exact tree with no wall limit.

The restart reproduced the prior selection score (−19818.49175697)
and stopped normally with no further move. All three endpoint trees
were separately evaluated with Viterbi traceback and ordinary scores
replayed within 1e-7. The table gives change from the input trees.
Wall times are observed under concurrent load, summing both commands
for OG0000035 (311.73 s partial plus 165.68 s restart). RSS is the
larger process peak. There are three normal endpoints and one retained
intermediate budget stop.

| OG | Accepted NNI | Recurrent joint change | Ordinary joint change | Unrooted RF vs input | Representative X before → after | Root-averaged X before → after | Wall s | RSS MiB |
|---|---:|---:|---:|---:|---|---|---:|---:|
| OG0000035 | 1 | +10.507 | −218.527 | 2 | 213 → 213 | 241.337 → 241.337 | 477.41 | 380.1 |
| OG0000042 | 0 | 0 | 0 | 0 | 0 → 0 | 1.719 → 1.719 | 83.42 | 510.5 |
| OG0000065 | 0 | 0 | 0 | 0 | 152 → 152 | 166.648 → 166.648 | 121.41 | 365.7 |

The only accepted move came from the auxiliary guide. Its log C
correction increased from 573.144 to 802.179, more than offsetting
the ordinary loss. Mean tract count changed from 7.617 to 7.697 and
the MAP path still had six terminal intervals. At this strength
the no-C posterior rounds to zero in double precision. This result
provides no evidence for reduced X or better empirical accuracy.

On the same 600-tip NNI input and endpoint the [shape diagnostic](copy-background-20261223.md)
gave 159.057 X at both ends, compared with the ordinary 241.337.
On the earlier archived tree **before** the preceding NNI search the
corresponding pair was 242.814 and 247.296. The dependence on tree
shape is substantial. Changing the duplication background can also
undercount known X. Keep these diagnostics separate from any effect of C.

For the three initial trees, respectively 3/5, 5/7 and 2/9 adjacent
MAP intervals were separated by exactly one background column,
the minimum gap permitted. Some tracts reach alignment ends or have
little callable flank on one side. These patterns warrant checking
alignment, copy structure and the no-overlap assumption before
interpreting individual events. Full branch sweeps and SPR were tested
on controls and subsamples only. A fresh recurrent evaluation at
every branch trial remains costly on full families.
