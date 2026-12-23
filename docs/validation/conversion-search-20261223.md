# Selecting a tree with a single conversion tract

The optional [conversion search](../file_formats.md#conversion-aware-rooted-nni)
integrates a zero/one-tract mixture into each rooted NNI decision. It
returns the chosen tree, ordinary DTLX score and separate mixture score.
The sequence ratio multiplies the reconciliation likelihood at fixed G.
It leaves the distribution of X histories conditional on that G and eta
unchanged. The [root average](root-mixture-20261223.md) is a separate
reconciliation-only sensitivity analysis. It does not integrate ancestral
sequence evidence across different roots.

We rank every feasible rooted NNI on the ordinary joint objective.
Each shortlisted proposal gets a fresh marginalization across available
pairs and intervals. The highest score exceeding the current mixture
objective by 1e-8 wins. Search stops after a complete round without
improvement or at a reported resource limit. NNI on edges adjacent to
the root can change the root split, even with explicit rerooting disabled.
The algorithm fixes all branch lengths and rates. It does not optimize
a clock, DTL, eta or a conversion rate, and does not yet perform SPR.

The terminal scorer sums forward interval weights in linear space,
returning to log space on overflow. For four classes and 64–10,000
tips the search can use a cached directional NNI sequence scan and replay
the shortlisted likelihoods. Each chosen final tree is checked against
the ordinary full likelihood and the log-space conversion profiles.
The selected tree, fixed history, log ratios, eligibility, no-op and
incomplete-round behavior have separate unit and CLI checks.

## Paired controls

The [controlled search](../../benchmarks/generax/conversion_search_controls.py)
uses the [inherited panel](ancestral-conversion-20261223.md) and cycles
through all eight one-move perturbations of its known background tree.
Each condition has 200 families, 384 JC columns and six genes. Every
round rescored all eight neighbors. D/T/L were 0.1/0.01/0.03 and eta
was fixed to 0.2 for scoring. There were no true X events. We used
the generating branch lengths, with inherited lengths moving along
with subtrees in NNI. Each triplet reports ordinary selection, terminal
only and the terminal/ancestral mixture. All 2,400 searches reached
normal stopping.

| Copied bases | Mean rooted RF | Mean unrooted RF | Exact unrooted trees | Root-averaged mean X |
| --- | ---: | ---: | ---: | ---: |
| None | 0 / 0 / 0 | 0 / 0 / 0 | 200 / 200 / 200 | 0.605 / 0.605 / 0.605 |
| Terminal 80 | 0.15 / 0 / 0 | 0.04 / 0 / 0 | 196 / 200 / 200 | 0.610 / 0.605 / 0.605 |
| Ancestral 80 | 1.24 / 1.24 / 0.02 | 0 / 0 / 0 | 200 / 200 / 200 | 0.605 / 0.605 / 0.605 |
| Ancestral 240 | 2.03 / 2.03 / 0.28 | 0.03 / 0.03 / 0 | 197 / 197 / 200 | 0.598 / 0.598 / 0.605 |

Most improvement was specific to rooted clades. Counts remained biased.
The simulations share a favorable tree and starting neighborhood. They
cannot establish the effect on other trees or a full joint ML fit.

```sh
python3 benchmarks/generax/conversion_search_controls.py --aioi build/aioi --directory nni-check
python3 benchmarks/generax/conversion_search_panel.py --aioi build/aioi --panel previous-panel --directory og-search
```

The empirical driver uses the same three archived Triphyophyllum GTR+R4
fits as the [earlier local study](conversion-tree-20261223.md). It checks
the input hashes, supplies the original rates and branches and compares
ordinary and combined selection at four requested threads. Each round
scores the four best ordinary proposals under the selection objective.
This narrower screen may miss moves preferred by C. Event means use
512 fixed-root samples at the archived eta. The separate root-averaged
mean uses the discrete grid. No empirical ground truth is available.

## Restarting from the ordinary maximum

A second [restart experiment](../../benchmarks/generax/conversion_restart.py)
uses the original [six-copy catalog](conversion-tree-20261223.md).
The input is the ordinary winner from all 945 rooted topologies per
alignment. We reproduce its original joint likelihood within 1e-7 on
every input. Neither inference arm receives the generating tree, donor
or interval. The starting eta and lengths remain fixed during the search.
NNI moves carry lengths with the exchanged subtrees. This can create
length assignments outside the original enumerated catalog, so the
ordinary arm can move too. All eight NNIs are rescored every round.

The original 256-base JC simulations use a terminal tract only. The
combined arm averages over no tract, terminal and eligible ancestral
tracts. For each mapping, true eta and length combination, 200 replicate
families yielded 3,600 pairs and 7,200 normal stops. Each row below
pools two and three species equally (400 pairs). Arrows compare ordinary
and combined NNI selection. RF is raw unrooted distance to G before C.
The last two columns measure the same selected trees two ways.
**Profile X** re-estimates eta on the selected rooted topology after
selection using the original exhaustive history catalog. **Mixture X**
averages across roots and eta. These are expected counts. They differ
from the count in a single traceback.

| True eta | Copied bases | Mean RF | RF improved / worsened | Profile X | Mixture X |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0.030 → 0.025 | 1 / 0 | 0.102 → 0.102 | 0.247 → 0.247 |
| 0 | 80 | 1.765 → 0.460 | 159 / 1 | 0.524 → 0.208 | 0.490 → 0.329 |
| 0 | 160 | 3.960 → 1.355 | 282 / 0 | 0.833 → 0.472 | 0.566 → 0.512 |
| 0.4 | 0 | 0.025 → 0.025 | 0 / 0 | 0.807 → 0.805 | 0.832 → 0.832 |
| 0.4 | 80 | 2.005 → 0.510 | 186 / 0 | 0.947 → 0.827 | 0.781 → 0.812 |
| 0.4 | 160 | 3.995 → 1.465 | 279 / 0 | 0.938 → 0.857 | 0.692 → 0.821 |

For no true X and 80 or 160 bases the mean RF differences had paired
95% bootstrap intervals [−1.490, −1.135] and [−2.810, −2.395].
The mean absolute mixture count error in the positive controls dropped
from 0.607 to 0.534 and from 0.645 to 0.631. With a single species
and zero X, 80 bases reduced RF from 1.90 to 0.17 while profile X
remained high (1.874 to 1.883). Mixture X changed from 0.646 to 0.634.
The earlier exhaustive experiment has a different search space and C
prior. Its larger effect does not transfer in full to this local search.

```sh
python3 benchmarks/generax/conversion_restart.py --aioi build/aioi --catalog controls --directory restart
```

## Terminal scoring cost

The terminal interval kernel now updates eight independent donor
recurrences together, keeping the original site order within each pair
and the original reduction order across pairs. The unit suite includes
an incomplete last group, self-exclusion, ambiguity codes and a strong
signal exceeding the linear accumulator range. The numerical verifier
continues to rescore terminal tracts in log space. Progress reporting
labels the NNI scan and tract rescoring separately.

An Apple M2 Max microbenchmark used AppleClang 21 with C++20 and
`-O3 -DNDEBUG`. We invoked `detail::terminal_log_ratio` directly on the
three archived alignments, trees, mappings and GTR+R4 fits with length
scale 100 and residual distance 0.01. We compared one donor at a time
and groups of eight in ABBA order. Each block comprised one warmup
and two timed calls. The following are wall medians of four retained
calls per arm. Every value agreed with the archived full log recurrence
within 1e-7. Other local jobs overlapped these measurements.

| OG | Tips | Ordered terminal pairs | Single donor s | Eight donors s | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| OG0000035 | 600 | 359,400 | 3.513 | 1.686 | 2.08 |
| OG0000042 | 502 | 31,202 | 1.292 | 0.823 | 1.57 |
| OG0000065 | 407 | 136,326 | 1.722 | 0.884 | 1.95 |

Treat these results as kernel timings. The ancestral model, background
likelihood, traceback, verification and candidate screening have separate
costs.

## Triphyophyllum searches to normal stopping

The AppleClang Release build of 0.1.59-dev on the local Apple M2 Max
had SHA-256 `742655108bff0ef35a52eb656c2f275986d07e3fa108f5509dd95600216f3419`.
We used the empirical driver above with `--workers 2`, four requested
threads per fit and automatic evaluation and round limits. The six runs
all reached `no-improving-conversion-nni`. Each pair had identical rooted
and unrooted splits, ordinary scores, representative counts and fixed-root
sample means. Both RF distances between arms were zero in each OG.
The table gives ordinary control → combined C wall and process peak
RSS, and shared X estimates. Timings are single observations under
concurrent load. They include reporting and independent verification.

| OG | Tips × columns | Rounds | Wall s | Peak MiB | Representative X | Fixed-root mean X | Root mixture mean X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OG0000035 | 600 × 1,752 | 149 | 38.4 → 269.2 | 262 → 360 | 213 | 241.625 | 241.34 |
| OG0000042 | 502 × 1,503 | 1 | 4.7 → 31.2 | 357 → 393 | 0 | 0 | 1.72 |
| OG0000065 | 407 × 1,803 | 17 | 8.4 → 104.8 | 296 → 385 | 152 | 171.068 | 166.65 |

| OG | Ordinary log sequence | Log reconciliation | Log mixture ratio | Accepted moves | Unrooted RF to start |
| --- | ---: | ---: | ---: | ---: | ---: |
| OG0000035 | −16,804.8161 | −3,597.3273 | 139.3768 | 148 | 284 |
| OG0000042 | −152,019.1183 | −2,266.5439 | 84.2192 | 0 | 0 |
| OG0000065 | −80,753.6039 | −2,250.2586 | 58.4522 | 16 | 30 |

We repeated the combined search from each winner with
`--candidate-refinements 16` and all other settings fixed. Each checked
16 proposals and stopped in one round without a move. The start and
previous final selection scores matched within 1e-7. The 600-tip tree
used the identical pre-optimization winner for this replay.

A positive log mixture ratio on the returned tree need not mean a
different ordering of candidate trees. The X reductions relative to
the archived starting fits also occurred in the control. The large
movement relative to the starting tree in OG0000035 cannot be taken as
an accuracy gain without truth. The absence of an empirical X reduction,
the cost of tract scoring and the conditional scope favor keeping this
experimental mode opt-in.

All six trees, ordinary scores, selection scores and round counts also
agreed with the single-donor implementation at 26c3eca0. That earlier
combined search took 569.9, 36.5 and 52.8 seconds in table order, with
one OG at a time. The newer run overlapped two OGs. In particular the
407-tip wall time increased in the new run. The different load and
concurrency prevent attributing these whole-run differences to the
kernel change.
