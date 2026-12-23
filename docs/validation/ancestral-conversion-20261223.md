# One ancestral conversion tract in undated DTLX

We condition on the rooted gene tree. A candidate is an ordered pair of
disjoint internal clades whose species LCAs coincide at a nonterminal
node of the reference tree. This permits ancestral copies predating the
crown split. A lineage that survives in only one sampled species cannot
be assigned an ancestral tract here. This LCA rule is a proxy for shared
ancestral opportunity. There is no dated overlap test or integration
over the positions of the lineages in a latent DTL history.

At a converted site detach the recipient and graft it onto the midpoint
of the donor edge. The donor retains its original path. The recipient
inherits the midpoint state and evolves down half its former incoming
length plus the specified residual distance. Its descendants evolve
normally. All these transitions use the same background site class.
We marginalize hidden bases, ambiguous observations and rate classes
before forming per-site likelihood ratios. Two paths are recomputed up
to the common ancestor and combined with the original outside likelihood.
The [terminal model](terminal-conversion-20261223.md) uses a different
residual kernel on observed tips. The interval prior and pair averaging
conventions are shared. The model represents a single contiguous tract.

## Verification

On seven tips with ambiguous and missing states, independent pruning of
both explicitly grafted trees and enumeration of all intervals agreed
within 1e-9 in log units for JC, GTR+G4+I and GTR+R4. CLI coverage checks
an eligible ancestor and an ineligible single-species family.

The [registered panel](../../benchmarks/generax/ancestral_conversion_20261223.json)
has six 384-base sequences. Two paralog clades each have descendants in
A and B. Two other species supply flanking lineages. We generated each
converted block by independent JC pruning simulation on the grafted
genealogy. The following fixed-tree controls supply the generating lengths
and model. Highest likelihood determines the winner between no C, terminal C
and ancestral C. Recovery requires an ancestral win with correct direction
and interval intersection over union at least 0.5.

| Condition | No C | Terminal | Ancestral | Recovered |
| --- | ---: | ---: | ---: | ---: |
| No tract | 186 | 4 | 10 | — |
| Terminal 80 | 0 | 200 | 0 | — |
| Ancestral 80 | 0 | 0 | 200 | 199 |
| Ancestral 240 | 0 | 0 | 200 | 200 |

The 200 backgrounds are reused across conditions. The low number of
eligible pairs and known branch lengths favor recovery. Maximum likelihood
alone assigned ancestral C in 10/200 negative controls.

On the archived Triphyophyllum GTR+R4 fits, OG0000035 had no eligible
ancestor. OG0000042 and OG0000065 had 2,124 and 270 ordered pairs, with
log ratios 56.15 and 59.84. The top tracts were columns 37–247 and
304–810, respectively. Uncertain clade placement, uneven coverage and
misspecification can also produce such signals. No biological events are
confirmed by this comparison.

```sh
python3 benchmarks/generax/ancestral_conversion.py --aioi build/aioi --directory ancestral-check
```
