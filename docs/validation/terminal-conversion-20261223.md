# Conditional terminal conversion and X1 topology controls

The [follow-up tree comparison](conversion-tree-20261223.md) tests
whether including a tract during candidate selection changes the
number of X blocks or the inferred topology.

## Scope

In the 0.1.59-dev experiments, DTLX continues to treat X1 as a local
change in the relationships among copy clades. A single-species family
can have X blocks. The counts, support estimates, primary tree and saved
history retain their previous interpretation.

We implemented two independent diagnostics. One tests the effect of
separate X1 rates on topology selection. The other tests whether a
contiguous tract copied from a same-species paralog improves the DNA
sequence model. Both condition on the returned primary fit. Neither
changes the optimization target of the main search.
See the [CLI and output contract](../file_formats.md#optional-x1-scope-profile).

## One terminal copy tract

Let G be the fitted rooted gene tree with its branch lengths and fitted
substitution model. Consider each ordered pair of distinct observed
copies d and r mapped to the same species. We assume the donor retains
its sequence and the recipient already exists. The model applies one
recent overwrite to terminal DNA emissions. It leaves the underlying
copy tree and its DTLX reconciliation unchanged.

For a callable column i, let B(i) be the likelihood of the entire
column on G and B(-r,i) the likelihood with the recipient state summed
out. Under copying, the likelihood ratio at that column is

    R(d,r,i) = B(-r,i) P(delta)[d_i,r_i] / B(i).

Here P(delta) is the transition matrix from the fitted mean-rate DNA
generator for a residual distance delta, independent of the background
site-rate class. B and B(-r) each integrate across the original rate
mixture before division. The up and down tree passes compute the latter
for every recipient, including rate classes that cannot emit the full
column. This matters with an invariant class. The background log
likelihood must reproduce the primary score within 1e-7 plus a relative
allowance of 1e-11.

The mask of callable bases is treated as given. If either copy has a gap,
missing state or ambiguity code, set R to one and retain the background
emission. Such columns count toward interval length but supply no copy
evidence. An interval can bridge missing data. The model has no explicit
indel process, historical donor, repeated tract, conversion time or
between-species event.

### Normalization and comparison

Each eligible ordered pair has equal prior weight. Among all nonempty
intervals [a,b] in L alignment columns, the prior mass is proportional
to q^(b-a), where q = 1 - 1/M. M is the geometric length scale before
conditioning on both endpoints lying inside the alignment. The actual
mean length depends on L. For a pair define

    E(0) = 0
    E(i) = R(d,r,i) [1 + q E(i-1)]
    S(d,r) = sum_i E(i).

The same recurrence with R identically one gives the prior normalizer Z.
The log of the mean of S/Z over pairs is the log likelihood ratio of
exactly one tract to zero. All sums use log space. A separate maximum
recursion localizes the modal interval on the pair with largest S.
For a full-alignment alternative the pair ratio is the product of all
R values. It uses the same pair prior and residual distance. Adding
the original summed reconciliation to either sequence score gives a
conditional joint score. The same log difference applies with any fixed
X1 profile on this tree. This alone cannot tell how many inferred X
events a joint reanalysis under C would remove.

The tree passes take O(L K N) operations for K rate classes and N genes
at fixed DNA alphabet size. The pair pass takes O(L P) for P ordered
pairs. There is no interval shortlist. Stored conditional ratios take
O(L N) space. In a single-species family P is N(N-1), so this is a
potentially costly optional diagnostic on large families.

## Controls

The [registered suite](../../benchmarks/generax/terminal_conversion_20261223.json)
and [development driver](../../benchmarks/generax/terminal_conversion.py)
reproduce both simulation panels. Run from the repository root with
a fresh output directory.

```sh
python3 benchmarks/generax/terminal_conversion.py --aioi build/aioi --directory controls --workers 3
```

An independent native unit test re-prunes every recipient-masked column
and enumerates every interval and ordered pair on a four-tip alignment
under JC, GTR+G4+I and GTR+R4. Background, tract, full-copy and joint
scores, pair weights, interval endpoints, conditional weights and
flanking counts agree with direct enumeration. Disjoint callable sites
give a neutral ratio and no candidate. A family without same-species
pairs returns an explicit status.

### Conversion simulation

We generated 200 sets of eight JC sequences of 512 columns on a fixed
tree, with four copies in each of two species. Each set used the same
ordered pair and a shared 10% independent masking pattern across its five
conditions. A planted tract copied the donor followed by JC evolution at
distance 0.01. The three partial tracts used the same starting column,
sampled to accommodate 160 columns. The whole-copy condition used all
512 columns. Scoring used the true background tree, lengths and JC model,
M = 100 and delta = 0.01. These favorable controls omit uncertainty in
tree estimation and model choice.

The three winner columns count the largest conditional likelihood among
the no-copy, one-tract and whole-copy models. Joint recovery requires a
tract win, the correct ordered pair and an interval intersection over union
of at least 0.5. It is only defined for partial-tract controls.

| Planted columns | N | No copy | Tract | Whole | Joint recovery | Median ln(tract / no copy) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 200 | 193 | 7 | 0 | — | −1.49 |
| 20 | 200 | 93 | 107 | 0 | 92 | 0.25 |
| 80 | 200 | 0 | 200 | 0 | 178 | 33.29 |
| 160 | 200 | 0 | 200 | 0 | 186 | 77.11 |
| 512 | 200 | 0 | 0 | 200 | — | 275.94 |

For the 80- and 160-column tracts all remaining direction errors were
reversals of the actual pair. All 200 whole-copy controls also favored
a tract over no copy. The separate full-alignment alternative makes this
ambiguity visible. These frequencies do not define a calibrated threshold
for other families.

### X1 topology simulation

We simulated two-species latent trees under duplication 0.1 with full
detection and zero transfer and loss. The first stratum uses eight copies
per species, with ancestral duplications allowed. The second uses 16 per
species and conditions on immediate speciation followed by terminal
duplications. The four true (within, mixed) rate pairs were (0,0),
(0.6,0), (0,0.6) and (0.6,0.6), each with 200 paired replicates per
stratum. We drew X1 forward and simulated 60 JC columns with all edges
of length 0.03. The input was one random rooted NNI away from the
generated gene tree. Both scoring arms used D/T/L = 0.1/0.01/0.03 to
keep every perturbed input feasible.

Both arms profiled eta on the perturbed input and held their own rates
fixed during a single matched sweep of all rooted NNI neighbors. A
candidate needed more than 1e-8 joint log units of improvement. The
baseline was always retained as an option. RF below is the raw count
of differing nontrivial splits or rooted clades against the generated
gene tree, averaged within a stratum.

| Stratum | N | Different winners | Rooted RF shared / split | Unrooted RF shared / split | Unrooted RF better / worse with split |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ancestral duplications allowed | 800 | 0 | 0.6025 / 0.6025 | 0.3975 / 0.3975 | 0 / 0 |
| Terminal duplications only | 800 | 45 | 1.1500 / 1.1575 | 1.0500 / 1.0625 | 12 / 17 |

In the second stratum 517/800 inputs gained more than 1e-6 log units
in the two-rate profile. Exact rooted recovery went from 560 to 558.
The extra parameter improved in-sample fit without a corresponding
gain in RF accuracy. We retain shared eta for the primary search.
These controls exercise a single step with fixed branches, outside a
full search over roots, branch lengths, rates and multiple moves.

## Triphyophyllum

We used the [archived 0.1.57-dev trees and fitted parameters](x1-species-20261223.md#triphyophyllum-check)
for all ten OGs, verifying the alignment, mapping and input tree hashes.
The installed 0.1.59-dev binary ran the matched NNI comparison for all
20 DNA GTR+R4 and protein LG+R4 fits and the copy profile for all ten DNA
alignments. Primary scores, model, outputs and fixed-tree X1 profiles
matched the prior records in all 20 cases. The two NNI arms selected
different unrooted topologies on 10/20 inputs. On OG0000042 DNA, none
of 1,000 proposals improved the shared-rate objective. The split-rate arm
improved its own objective by 0.347 log units. There is no known true
tree for this comparison.

For the C experiment, M = 100 and delta = 0.01. Coordinates include
gaps and use one-based inclusive alignment columns. Left, inside and
right give matches divided by jointly callable bases for the leading
ordered pair. A dash indicates no comparable bases. The final columns
give natural log differences for a single tract versus the background
and versus the full-alignment alternative, each averaged over eligible
pairs. No candidate was selected from the protein alignments.

| OG | Tips | Ordered pairs | Donor → recipient | Columns | Left | Inside | Right | vs no copy | vs whole |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| OG0000035 | 600 | 359400 | g0139 → g0435 | 518–588 | 444/517 | 68/68 | 885/1053 | +140.76 | +142.34 |
| OG0000038 | 524 | 212166 | g0517 → g0515 | 1450–2190 | 68/225 | 486/489 | — | +84.65 | +33.17 |
| OG0000042 | 502 | 31202 | g0470 → g0472 | 996–1274 | 125/377 | 266/273 | 0/1 | +85.61 | +80.08 |
| OG0000043 | 493 | 240590 | g0322 → g0194 | 443–563 | 292/400 | 83/94 | 15/19 | +80.43 | +21.19 |
| OG0000050 | 457 | 27468 | g0452 → g0451 | 232–597 | — | 361/363 | 87/291 | +112.90 | +113.85 |
| OG0000056 | 434 | 47832 | g0328 → g0195 | 112–815 | — | 395/422 | 523/967 | +372.56 | +170.88 |
| OG0000057 | 431 | 11608 | g0230 → g0229 | 823–1372 | 8/18 | 217/220 | 270/437 | +37.81 | +43.87 |
| OG0000065 | 407 | 136326 | g0205 → g0107 | 679–855 | — | 117/117 | — | +27.97 | -4.11 |
| OG0000067 | 401 | 159600 | g0058 → g0240 | 412–788 | — | 218/221 | 60/196 | +89.98 | +93.82 |
| OG0000068 | 400 | 10538 | g0104 → g0101 | 814–1122 | 31/66 | 206/213 | — | +71.39 | +77.53 |

The one-species OG0000035 candidate has 68/68 matches in the proposed
tract and jointly callable sequence on both sides. This is a candidate
for independent inspection. By contrast, the OG0000065 pair has no
comparable flanks. Its full-copy model beats the interval model. Six
of ten candidate pairs have no comparable bases on at least one side.
Even a high conditional likelihood ratio can reflect partial annotation,
alignment error, incorrect branch lengths or other model misspecification.

### Sensitivity of OG0000042

The 502-tip alignment has 1,503 columns. Across the nine combinations
of M in {30, 100, 300} and delta in {0.001, 0.01, 0.05}, the leading
ordered pair was g0470 to g0472, both mapped to Spinacia oleracea.
The modal interval was 996–1274 at all settings. The tract versus
background difference ranged from 66.23 to 88.23 log units. At the
defaults the exact interval's conditional weight given the pair was
0.100. Only one base beyond the proposed right boundary is callable
in both sequences. Neither a precise endpoint nor a biological direction
has independent confirmation.

For each of 20 seeds starting at 20261223, we used NumPy default_rng
to generate one GTR+R4 control down the fitted tree with the fitted
category weights, rates, stationary frequencies and generator. We
restored the empirical mask of all non-ACGT positions. A second control
restarted the same seed and permuted the 501 consecutive three-column
blocks together across all tips. Both controls retained the fixed tree
and parameters. Every permutation preserved the background sequence
score within 1e-7.

| Data | N | Range of ln(tract / no copy) | Tract wins over both alternatives |
| --- | ---: | ---: | ---: |
| Fitted-model null | 20 | −0.39 to +0.92 | 1/20 |
| Shuffled blocks | 20 | +1.41 to +14.27 | 7/20 |
| Observed, default settings | 1 | +85.61 | 1/1 |

Shuffling retains the observed site patterns, their artifacts and
three-column structure. It is a sensitivity check on contiguity.
The 20 replicates and the post hoc choice of this OG do not establish
a general false-positive rate. Neither the candidate list nor an X count
estimates the number of biological conversions.
