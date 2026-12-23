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
