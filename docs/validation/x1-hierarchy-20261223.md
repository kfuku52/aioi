# Can copy topology distinguish rare X from duplication shape?

The optional [family posterior](../file_formats.md#family-level-x-posterior)
reduced estimated counts on X-free trees. It also undercounted high-rate
families. Most of the reduction in false calls relative to the original ML
procedure was already available from averaging over roots and a common
rate. We leave the primary search and the event estimator unchanged.

## Model and computation

1. Given n labelled copies in a single species, set a(1) = 1 and
   a(i) = a(i−1)(i+β)/i. The probability of a particular unordered
   split into i and j copies is 2a(i)a(j) / [choose(n,i) Z(n)], where
   Z(n) sums a(k)a(n−k) for k from 1 to n−1. The linear recurrence
   starts with Z(2) = 1 and uses
   Z(n) = [(n+2β+1)Z(n−1)+2a(n−1)]/n for larger n. This implements
   beta-splitting at every latent join. β of −1.5, −1 and 0 reproduce
   the [three earlier models](copy-background-20261223.md).
   The optional continuous profile refines β and η around the best
   grid pair. The family mixture below integrates a fixed grid instead.
2. A component applies to one OG. Each eligible parent uses its
   descendant species set and copy count to calculate its X probability.
   These are invariant to rotations of that parent. Each rotation consumes
   the inner node and retains the latent eligible-child divisor. Multi-species
   examples use the original DTL likelihood. We keep copy-conditioned
   and DTL evidence separate.
3. For each component and directed subtree the inside algorithm carries
   probability mass, first count moment and mass with no X. A marked
   bilinear join propagates the two child moments. A rotated join adds
   one copy of its probability mass. Only direct joins propagate zero-X
   mass. After summing root edges and weighting components, division by
   total mass gives E[X] and P(X=0). Each component uses a linear number
   of joins in the gene tip count. Conditional sampling first chooses
   a component and root, then each resolution. For DTL joins, bisecting
   child state sets and projecting the two probabilities onto the parent
   state integrates hidden DTL paths. Counts and individual calls are
   different summaries.

## Exact checks

The [beta oracle](../../benchmarks/generax/x1_beta_check.py) used explicit
convolution, all 945 latent six-copy trees and all forward X histories.
All 105 unrooted topologies at two input roots matched 56 surface points
within 1e−9. On separate 32-copy controls only 2/300 nulls and 5/300
families at η=0.4 gained over two log units against the refitted no-X
background. This is a descriptive threshold. On OG0000035 the fitted
β was −0.642 and η was 1, with only 1.782 log units of gain.

The [posterior oracle](../../benchmarks/generax/x1_posterior_check.py)
sums forward histories for all three mappings under DTL and for one
species under beta-splitting. Log evidence, component probabilities,
E[X] and P(X>0) agreed within 1e−8 in 840/840 checks. On 72 sampled
checks with 8,192 draws, the largest absolute error for a histogram bin
or a reported feature was 0.01325. The oracle also checked inclusion
of every feature with exact support above 0.39.

## Six-copy results

Use the [archived JC experiment](conversion-tree-20261223.md) without a
conversion tract. In each mapping 200 families had η=0 and 200 had
η=0.4. All arms use the same estimated ordinary unrooted tree per
family, so observed RF is fixed. The original arm uses the archived
ML root and η with 1,024 history samples. The shared arm uses the
[existing all-root prior](root-mixture-20261223.md) and adds sampled
calls. Shared refit uses the same grid and learns only its weights.
The new models use the beta example for one species and the DTL example
otherwise. We trained the weights separately per mapping on 300 new
independent observed post-X trees drawn directly from the generator.
Training rates cycled through 0, 0, 0.05 and 0.4. The test trees include
JC estimation error. The training trees do not. Training used no event
labels. The four averaging arms use 1,024 draws per distinct topology
and reuse them for matching inputs. All arms use support ≥0.35.

| Estimator | Mean X, η=0 | Mean X, η=0.4 | MAE, η=0.4 | TP / 592 | FP | Recall | Precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Archived ML | 0.724 | 1.178 | 0.628 | 177 | 388 | 29.90% | 31.33% |
| Shared, all roots | 0.376 | 0.769 | 0.537 | 183 | 87 | 30.91% | 67.78% |
| Shared refit | 0.196 | 0.567 | 0.620 | 182 | 86 | 30.74% | 67.91% |
| New example | 0.250 | 0.583 | 0.583 | 182 | 86 | 30.74% | 67.91% |
| New trained | 0.172 | 0.503 | 0.629 | 182 | 86 | 30.74% | 67.91% |

The true mean at η=0.4 was 0.987. FP includes all 1,200 test
families. Of those calls, 133, 15, 15, 15 and 15 respectively were
in the η=0 group. An X-free family can also occur at positive η.

| Copies per species | True X | ML TP / FP | Shared TP / FP | New trained TP / FP | Null mean X, ML → shared → trained |
|---|---:|---:|---:|---:|---:|
| 6 | 214 | 2 / 208 | 0 / 0 | 0 / 0 | 1.972 → 0.633 → 0.214 |
| 3 + 3 | 158 | 30 / 87 | 55 / 75 | 55 / 75 | 0.130 → 0.295 → 0.166 |
| 2 + 2 + 2 | 220 | 145 / 93 | 128 / 12 | 127 / 11 | 0.070 → 0.199 → 0.137 |

Paired resampling of OGs within mapping and rate, 10,000 draws with
fixed training, gave a 95% percentile interval of −1.77 to +3.48
percentage points for the change in recall versus ML, and −341 to
−262 false calls. Relative to shared averaging the intervals were
−0.52 to 0.00 points and −3 to 0 false calls. Preserved detection
power across mappings has not been established.

Exact enumeration of feature supports reproduced the shared and trained
call totals at 0.35. Average precision was 0.36475 and 0.36560, including
unrecoverable events in the denominator. Sweeping all support values
with ties grouped to ten decimals, the first point reaching at least
177 TP was 183 TP / 87 FP for shared and 182 TP / 86 FP for trained.
These retrospective operating points serve only to compare rankings.

### Changing only the within-species rate

An additional enumeration averages over true observed unrooted trees and
histories at each pair of rates in {0,0.4}². With 3 + 3 copies and only
within-species X, the true mean is 0.01384. Even given both correct
rates, the maximum individual support is 0.1803. Within-species blocks
are confined to exchangeable three-copy clades in this setting.
With 2 + 2 + 2 copies no within-species parent can contain the minimum
three copies. For mixed-only η=0.4 the latter mapping has 1.0045 expected
true blocks per family. Shared and trained estimates were 0.9303 and
0.7573, with 0.5726 and 0.5696 expected true calls. These controls
provide very little information for learning within-species rates.

## Single species, 32 copies

For each of the three background shapes, 100 independently drawn latent
trees were each observed under three rates. All arms received the true
post-X unrooted topology. This removes sequence reconstruction error.
We used 300 separate training families balanced across the three shapes,
with the same rate cycle as above. The beta example has four β values
and five η values. The informed control receives the true generating
β and η for every test family. It measures how much uncertainty remains
when these two parameters are known.

| Generating η | OGs | True mean | DTL shared | β=−1.5 shared | Beta example | Trained | Known β and η |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 300 | 0 | 5.174 | 5.174 | 2.768 | 3.166 | 0 |
| 0.05 | 300 | 1.040 | 5.136 | 5.136 | 2.801 | 3.202 | 1.038 |
| 0.4 | 300 | 6.767 | 5.272 | 5.272 | 2.865 | 3.255 | 6.747 |

Of 900 families, 497 had at least one realized X. For discriminating
these families with P(X>0), ROC AUC was 0.490 for DTL shared, 0.539
for the beta example and 0.534 after training. The latter reduced null
counts by 38.8% relative to DTL shared. Its high-rate MAE increased
from 2.317 to 3.530. All four uninformed methods included the true
count in 900/900 sampled 95% intervals and called zero individual
events at 0.35 support. The broad intervals and weak discrimination
make this insufficient evidence for calibration.

Even with known β and η, the 1,024-draw run localized 4/2,342 true
events, with 5 false calls. Repeating all 900 families with 8,192
draws gave 2/2,342 with 6 false calls. Near-threshold decisions are
sensitive to simulation noise. Correct population mean counts are
compatible with very weak information about which block moved.

## Triphyophyllum sensitivity analysis

We used the three [archived GTR+R4 NNI winners](recurrent-search-20261223.md#triphyophyllum-dna-gtrr4)
with fixed parameters, both root averaging and the untrained example
prior, 256 posterior draws and seed zero. Only OG0000035 used the beta
example. The other two used the DTL example. The primary representative
comes from the ordinary Viterbi derivation.

| OG | Tips × bp | Primary X | Shared E[X] | Example E[X] | P(X>0) | Count interval | Supported X |
|---|---:|---:|---:|---:|---:|---:|---:|
| OG0000035 | 600 × 1752 | 213 | 241.34 | 150.15 | 0.96531 | 16–193 | 22 |
| OG0000042 | 502 × 1503 | 0 | 1.72 | 35.12 | 0.47018 | 0–110 | 0 |
| OG0000065 | 407 × 1803 | 152 | 166.65 | 143.22 | 0.99999 | 101–157 | 33 |

With and without the reports the primary scores, all output fields and
reconciliation state hashes were identical for all three inputs. Each
run document validated against the JSON schema. A training CLI smoke
test fitted the DTL example to OG0000042 and applied it to OG0000065.
One training family is insufficient for calibrating rates. These OGs
lack known histories. The sensitivity of OG0000042 to the prior warrants
particular caution.

## Additional cost

Apple M2 Max, AppleClang Release 0.1.59-dev, one thread. Each cell
shows median internal elapsed seconds and maximum reported RSS in MiB
from three runs after one warmup. The new report uses the 20-component
beta example. Primary scores, output objects and reconciliation hashes
matched throughout. Exact count moments were identical across draw counts.

| Copies | Off | Exact moments | Moments + 64 draws |
|---|---:|---:|---:|
| 128 | 0.0018 / 4.09 | 0.0233 / 4.80 | 0.0282 / 5.63 |
| 512 | 0.0033 / 5.48 | 0.0935 / 7.11 | 0.1048 / 10.03 |
| 10,000 | 0.0483 / 39.42 | 1.8600 / 58.31 | 1.9334 / 114.03 |

These are fixed-tree evaluations on one represented species with four
identical JC columns across sequences, uniform split sizes, generating
η=0.05 and fixed primary η=0. The test isolates the cost of the optional
report. It cannot predict multi-species DTL sampling costs, GTR+R4 or
LG+R4 tree search times. The [ordinary five-method check](../five_method_comparison.md)
used the same installed executable with the new reports off.

## Reproduction

Use Python with NumPy, the [recorded suite](../../benchmarks/generax/x1_hierarchy_20261223.json)
and a new output directory per invocation. Recreate the catalog and
draws following the [six-copy protocol](conversion-tree-20261223.md).
The archived control executable was 9adb3270. The installed diagnostic
executable had SHA-256
`6ff296efa49a98775487743a95f603081a0824fcf42a1970e250b9a8aabc3c6e`.
The external empirical files are identified in the linked OG table.

```sh
exe=build/aioi
d=benchmarks/generax
python3 "$d/x1_beta_check.py" --aioi "$exe"
python3 "$d/x1_posterior_check.py" --aioi "$exe" --catalog controls
python3 "$d/x1_hierarchy_panel.py" --aioi "$exe" --catalog controls --directory six
python3 "$d/x1_copy_panel.py" --aioi "$exe" --directory copies
python3 "$d/x1_copy_panel.py" --aioi "$exe" --directory known --oracle-check
python3 "$d/x1_copy_panel.py" --aioi "$exe" --directory scale --scale
```
