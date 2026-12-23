# Does accounting for a terminal copy tract reduce excess X1 and RF error?

## Main result

A terminal copy tract can distort sequence-based tree selection. In the
two- and three-species simulations, allowing a tract reduced both RF
error and the average number of spurious X blocks for long tracts.
There was little change for short tracts. **The single-species X excess
persisted even when most unrooted trees were correct.** The three
empirical local comparisons selected the same trees and X counts in both
arms. The primary estimator remains unchanged.

The [terminal tract model](terminal-conversion-20261223.md) only allows
copying between two observed tips mapped to the same extant species.
It has no donor or recipient on an ancestral branch. An ancient conversion
could influence the observed alignment, but this model cannot identify
it as such or date it. X remains a cause-unspecified topology change.

## What changed between arms

At fixed rooted G, sequence parameters and D/T/L, a terminal overwrite
changes the sequence emission probability. This factor is independent of
the latent copy tree H, X history and eta. It cancels when conditioning
those quantities on G. Turning on the CLI profile alone therefore leaves
all X counts and the primary tree unchanged.

The development comparison included C **during tree selection**. It scored
the same candidates twice. The first arm maximized the original unpenalized
joint score. The second added the following term for each candidate G.

    log[(1 − p) + p exp(log L(one tract | G) − log L(no tract | G))]

The two sequence likelihoods include the observed alignment. We fixed
p = 0.5 for the primary experiment and checked 0.1. This is a mixture
weight chosen for sensitivity testing. No arm received the true presence,
pair, location or length of a tract. The one-tract likelihood averages over
all eligible ordered pairs and nonempty intervals. The full-copy model from
the earlier diagnostic is outside this two-component mixture.

## Design and checks

* We used all 945 rooted, binary, labelled trees for six copies, with
  105 unrooted topologies and nine possible root edges each. The species
  tree was ((A,B),C). The three mappings were six copies of A, three each
  of A and B, and two each of A, B and C. The reported multi-species
  average weights the last two settings equally.
* The native DTLX backend supplied each H probability at eta zero, with
  D/T/L = 0.1/0.01/0.03, complete detection, uniform origin and the
  standard at-least-one correction. We normalized over H at fixed mapped
  copy counts. Exhaustive forward X1 enumeration produced the joint
  distribution of H, G and block histories at true eta 0 and 0.4.
  An eta of 0.4 permits histories with zero realized blocks.
* For each mapping and eta we drew 200 families. Each had 256 JC bases.
  Four paired treatments used zero, 20, 80 or 160 converted bases on the
  same background. They shared one randomly selected ordered pair and
  start, sampled to accommodate the longest tract. The donor stayed
  unchanged. Copied bases evolved another 0.01 substitutions per site.
  The scoring kernel used this distance and length scale 100. There were
  no gaps in the simulations.
* The main panel fixed terminal lengths to 0.12 and internal lengths to
  0.04, splitting the root edge equally. Reversibility makes the sequence
  and C terms independent of rooting on each unrooted tree. The stress
  panel used the same histories and copy assignments, independently
  multiplied each generating branch length by 0.5 or 1.5 with equal
  probability and used residual distance 0.05. Scoring kept the original
  assumptions. Neither panel refitted branch lengths, D/T/L or the
  substitution model. Each panel contained 4,800 alignments.
* The native executable profiled shared eta independently on each rooted
  tree. The same best root and eta for a given unrooted topology apply in
  both arms. Flat profiles used zero. We took the maximum reported root
  score in enumeration order and the first topology within 1e-9 of the
  best joint score. This enumerates all topologies, with a numerical
  one-dimensional eta profile. Ties can affect the representative history.
* The development scorer enumerated the 4,096 possible JC site patterns.
  For C it marginalized the masked recipient by summing over its four
  states. It summed interval weights using prefix likelihoods. The
  first two replicates of every cell checked winning trees, generating
  trees and two additional rooted trees against the native sequence
  likelihood and C profile within 1e-7. Every forward history sum at
  the fitted eta matched the native reconciliation score within 1e-8.
* Mean X is the conditional expectation over **all** histories at the
  selected tree and fitted eta. Independent native estimates from 1,024
  draws per rooted tree had RMS deviations of 0.0082, 0.0060 and 0.0073
  blocks from enumeration across the three mappings. Representative X
  counts describe a single traceback. Supported calls use fixed roots,
  the same 1,024 draws and the existing 0.35 threshold. A correct X
  call must match the simulated parent, consumed latent clade, observed
  rotated clade and remaining boundary by gene labels.
* RF is the raw symmetric difference in nontrivial unrooted splits
  (0–6). The target G is the gene tree after X1 and before conversion.
  The separate H metric compares the representative latent tree with
  the simulated copy tree. Differences and percentile intervals use
  5,000 paired family bootstrap resamples stratified by mapping, within
  each length and eta. Lengths were paired and do not supply independent
  replicates. The intervals describe simulation uncertainty.

## No true X events

Each row below contains 400 families. Arrows go from ordinary DTLX to
the C mixture. The last column counts families with one or more supported
X calls. Any such call is false under this generator.

| Bases copied | Mean X | Mean RF for G | Exact G topology | At least one false X |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0.100 → 0.100 | 0.030 → 0.025 | 394 → 395 | 22 → 22 |
| 20 | 0.102 → 0.105 | 0.050 → 0.030 | 390 → 394 | 23 → 23 |
| 80 | 0.517 → 0.107 | 1.765 → 0.045 | 199 → 391 | 115 → 24 |
| 160 | 0.811 → 0.140 | 3.960 → 0.140 | 33 → 378 | 170 → 31 |

At 80 bases, the mean X difference was −0.409 (95% interval −0.496
to −0.322) and the RF difference was −1.720 (−1.915 to −1.535).
At 160 bases, the corresponding differences were −0.671 (−0.756 to
−0.581) and −3.820 (−4.000 to −3.640). At 20 bases, the interval for
mean X included zero. Reducing the copy mixture weight to 0.1 left the
80- and 160-base mean X and RF results unchanged.

Pooling hides an important exception. With three species and 160 copied
bases, RF dropped sharply but mean X showed no clear reduction. A wrong
tree need not have a high fitted X count. The two-species cases account
for most of the pooled reduction at this length.

| Copies per species | Bases copied | Mean X | Mean RF for G | Mean RF for H |
| --- | ---: | ---: | ---: | ---: |
| 6 | 80 | 1.956 → 1.972 | 1.880 → 0.130 | 2.890 → 2.100 |
| 6 | 160 | 1.960 → 1.976 | 3.360 → 0.270 | 3.750 → 2.160 |
| 3 + 3 | 80 | 0.745 → 0.125 | 1.990 → 0.020 | 2.520 → 0.170 |
| 3 + 3 | 160 | 1.490 → 0.130 | 3.600 → 0.130 | 5.080 → 0.240 |
| 2 + 2 + 2 | 80 | 0.288 → 0.090 | 1.540 → 0.070 | 1.390 → 0.100 |
| 2 + 2 + 2 | 160 | 0.132 → 0.150 | 4.320 → 0.150 | 4.340 → 0.120 |

### Single-species root and eta effect

For all 105 unrooted trees with six A copies, maximizing over roots and
eta selected eta one and a representative with two X blocks. The exact
mean ranged from 1.80 to 2.00. Even without a tract, mean X was 1.972
while 195/200 estimated unrooted trees were correct. Supplying the true
**rooted** G and profiling only eta reduced mean X to 0.941 on the same
200 no-X backgrounds. This separates the additional effect of selecting
the root from the remaining sensitivity to copy-tree shape. These numbers
are specific to this six-copy setup.

## Positive X controls

At generating eta 0.4, the two multi-species strata had 378 true
blocks over 400 families. We reused the same histories across lengths.
The table gives total supported calls that exactly match true events
and those with no exact match. The rate measures in this experiment
are conditional on the fitted root and eta.

| Bases copied | Correct X calls | False X calls | Mean RF for G | Mean RF for H |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 175 → 175 | 140 → 140 | 0.025 → 0.025 | 0.195 → 0.195 |
| 20 | 172 → 173 | 140 → 138 | 0.075 → 0.040 | 0.235 → 0.205 |
| 80 | 83 → 174 | 293 → 137 | 2.005 → 0.075 | 2.390 → 0.235 |
| 160 | 9 → 163 | 379 → 139 | 3.995 → 0.230 | 4.690 → 0.350 |

At 80 bases the correct-call fraction of true events improved from
22.0% to 46.0%. Recovery remains incomplete. In the single-species
no-tract control, only 2 of 214 generated X blocks were called correctly
in either arm. This reinforces the need to separate shape-dependent
likelihood gains from event identification.

## Misspecified branch lengths and residual distance

Each row again comprises 400 multi-species families with zero true X.

| Bases copied | Mean X | Mean RF for G | Exact G topology |
| ---: | ---: | ---: | ---: |
| 0 | 0.182 → 0.182 | 0.175 → 0.180 | 369 → 368 |
| 20 | 0.202 → 0.190 | 0.220 → 0.185 | 358 → 366 |
| 80 | 0.514 → 0.207 | 1.775 → 0.255 | 196 → 354 |
| 160 | 0.763 → 0.282 | 3.775 → 0.470 | 43 → 325 |

The gains shrink under misspecification. Without a tract, the C mixture
lost one exact recovery. At 80 bases the paired difference in mean X
was −0.306 (95% interval −0.387 to −0.224). The corresponding RF
difference was −1.520 (−1.720 to −1.330).

## Empirical local sensitivity

The three [archived GTR+R4 cases](terminal-conversion-20261223.md#triphyophyllum)
illustrate different limits. We compared the returned tree, the
shared- and split-eta NNI winners, and both NNI alternatives on the
parent edge of each leading donor and recipient. We deduplicated rooted
topologies. We reprofiled shared eta on each candidate, fixed the other
fitted parameters, summed over all eligible pairs and tracts again and
compared the two objectives. The leading pair only defines part of the
candidate set. No tract or direction was forced. We counted 512 fixed-root
history draws for each winning tree. Neither arm changed the other's
candidate set.

| OG | Tips | Candidates | Winner in both arms | Representative X | Mean X from draws | Supported X |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| OG0000035 | 600 | 6 | Shared-eta NNI | 232 | 253.75 | 101 |
| OG0000042 | 502 | 4 | Original | 0 | 0.00 | 0 |
| OG0000065 | 407 | 7 | Shared-eta NNI | 153 | 170.61 | 78 |

Relative to the original tree in OG0000035 the representative count
changed from 233 to 232 in **both** arms. C contributed zero reduction.
OG0000042's primary eta was already zero. In OG0000065 the previous
whole-copy alternative beat the tract on the original tree. This tiny
neighborhood comparison cannot establish the effect of a full search
on hundreds of genes, and empirical RF to truth is unavailable.

## Reproduction

Use the [registered settings](../../benchmarks/generax/conversion_tree_20261223.json)
and [simulation driver](../../benchmarks/generax/conversion_tree.py)
with Python, NumPy, an installed aioi and a fresh output directory.
The executable used for this study was the AppleClang Release build
of 9adb3270 with SHA-256
`88e13f3fca47a3757a09c60975234da3e399ca6b2b51743e4a0a59dc49811423`.

```sh
for phase in catalog simulate report stress stress-report
do
  python3 benchmarks/generax/conversion_tree.py --aioi build/aioi \
    --directory controls --workers 4 "$phase" || exit 1
done
```

The catalog records the native profile, representative, calls and sampled
mean for each rooted tree and mapping. The main and stress CSVs share
the same keys. Each summary contains the paired differences, intervals,
exact recovery and X metrics by mapping and for the pooled groups.

The [empirical driver](../../benchmarks/generax/conversion_tree_panel.py)
also needs the previous panel's OG*-dna.json records with their raw
input paths still accessible. It verifies the input hashes and replays
the starting scores before reporting winners. Those empirical inputs
are external to this repository.

```sh
python3 benchmarks/generax/conversion_tree_panel.py --aioi build/aioi \
  --panel previous-panel --directory local-comparison --workers 4
```
