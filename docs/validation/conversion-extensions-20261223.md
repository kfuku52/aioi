# Conversion search and surviving copies

The most useful change on the 502-tip family was a move found by the
masked guide during SPR4. Direct donor and recipient NNIs provided no
additional winner in this study. Rate fitting improved the small
controls. The expanded ancestral model found opportunities lost by
the species-LCA rule, with uncertain copy direction in some cases.
All three new options are experimental and disabled by default.

## Protocol

The [search plan](../../benchmarks/generax/conversion_extensions_20261223.json),
[follow-up](../../benchmarks/generax/conversion_followup_20261223.json)
and [survivor plan](../../benchmarks/generax/conversion_survivors_20261223.json)
specify separate experiments. To rerun the simulations, point AIOI
at the installed binary and supply unused output directories.

```sh
python3 benchmarks/generax/conversion_extensions.py --aioi "$AIOI" --directory local
python3 benchmarks/generax/conversion_extensions.py --aioi "$AIOI" --directory rates --rates
python3 benchmarks/generax/conversion_survivors.py --aioi "$AIOI" --directory survivors
```

The final Release build and the ordinary five-method controls are
identified in the [regression comparison](../five_method_comparison.md).
The [CLI options](../file_formats.md#conversion-aware-rooted-nni) keep
the ordinary DTLX objective in `scores`. The recurrent selection score
adds a log ratio integrated over tract paths. The auxiliary masked
alignment guides the ranking only. All accepted moves use all columns.
No test below performs a separate root search.

## Local NNIs and SPR radius four

Use the first 50 [recurrent backgrounds](recurrent-search-20261223.md),
each with no conversion, 80 terminal columns, 80 ancestral columns
or both, and a cyclic single-NNI perturbation of the reference tree.
These are six-copy, 384-site JC alignments without planted X, with
fixed inherited lengths and eta 0.2. For each neighborhood compare
guided top K, guided top K plus local moves, and full neighborhood
rescoring. Each fit had ceilings of 1,000 rounds and 200,000 evaluations.
All 2,400/2,400 fits reached a local stop.

| Neighborhood | K per ranking | Additional local scores across 200 fits | Accepted additions | Exact rooted trees with / without additions |
|---|---:|---:|---:|---:|
| NNI | 1 | 1,403 | 0 | 197 / 197 |
| SPR4 | 1 | 1,367 | 0 | 195 / 195 |
| SPR4 | 8 | 264 | 0 | 195 / 195 |
| SPR4 | 16 | 6 | 0 | 195 / 195 |
| SPR4 | 32 | 0 | 0 | 195 / 195 |

Every arm recovered all 200 unrooted topologies and matched its own
full-neighborhood terminal score exactly. With inherited lengths the
same topology can have different scores under different move types.
The controls start near the truth, leaving limited room for improvement.

## Alternating branch and rate updates

Use the first 12 backgrounds and four conditions above with eta
initialized at 0.05 in all arms. All 192/192 SPR4 fits with K=8,
guide and endpoint NNIs stopped normally and recovered the reference
rooted tree. Substitution parameters remained fixed.

| Branch fitting | D/T/L and eta fitting | Mean recurrent joint log score | Mean root-averaged X |
|---|---|---:|---:|
| Off | Off | −1395.286498 | 0.6051 |
| Off | On | −1392.387571 | 0.1905 |
| On | Off | −1377.967771 | 0.6051 |
| On | On | −1375.068844 | 0.1905 |

Rate fitting gained 2.899 log units on average with or without branch
sweeps. All primary eta estimates reached zero. The auxiliary X count
averages over roots, histories and an independent eta grid at the
returned D/T/L rates. The change is driven by refitting rates on the
same recovered trees. This comparison cannot measure sensitivity to true X.

## Opportunity after copy loss

Simulate 50 independent four-copy backgrounds for each of three histories
with 384 JC sites. Pair each with a 160-site graft at columns 81–240.
The first two grafts simulate ancestral conversion. The third copies
between recent paralogs within species A. Compare single-tract ancestral
profiles at fixed trees and rates with eta zero. The ratios compare a
single ancestral tract averaged over pairs and intervals with no tract.
All 600/600 evaluations completed. Ordinary scores agreed for every
pair. The original LCA criterion had zero pairs throughout.

| Expanded ancestry | Directed pairs | Ratio > 1 without graft | Ratio > 1 with graft | Correct direction and ≥80 planted columns with ratio > 1 |
|---|---:|---:|---:|---:|
| One surviving copy after loss | 2 | 8/50 | 49/50 | 30/50 |
| Complementary losses | 4 | 4/50 | 50/50 | 49/50 |
| Recent duplication in A | 0 | Ineligible | Ineligible | Ineligible |

A positive log ratio alone also favored conversion on 12/100 eligible
backgrounds without a tract. As an exploratory sensitivity check, ratios
above ten occurred on 93/100 ancestral grafts and 0/100 matched controls.
This cutoff has no independent calibration. With sister copies, exchanging
direction can change branch lengths without changing the graft topology.
The history used for eligibility is a single undated reconstruction.
Its shared species states are possible opportunities, with unknown timing.

Native tests also compare midpoint emissions against both explicit grafts
and every interval on eight columns with ambiguity and gaps. Log ratios
agree within 1e-9 under JC, GTR+G4+I and GTR+R4. The CLI tests cover
both a normal fit and a rate proposal that runs out of budget before
its updated opportunity set can be scored.

## Triphyophyllum OG0000042

Use the [archived 502-tip start](recurrent-search-20261223.md)
(tree SHA-256 prefix `8f8ca311f683`, 1,503 DNA columns), fixed GTR+R4
parameters, D/T/L rates, lengths and primary eta zero. The four
initial scans used four requested threads, a 1,800 s wall ceiling,
one round, the masked guide and local NNIs. The initial build and
continuation used SHA-256 prefix `fc1a47074a0c`. Later checks used
the final build. Concurrent load varied. The times describe these
individual commands and cannot establish relative speed.

| Scan | Screened | Full recurrent scores | Added by local NNIs | Score gain | Stop | Wall s | RSS MiB |
|---|---:|---:|---:|---:|---|---:|---:|
| NNI K=1 | 1,000 | 39 | 37 | 0 | Normal | 221.0 | 455.9 |
| SPR4 K=8 | 11,528 | 52 | 36 | 19.9672 | Round cap | 284.1 | 563.0 |
| SPR4 K=16 | 11,528 | 68 | 36 | 19.9672 | Round cap | 317.5 | 563.8 |
| SPR4 K=32 | 11,528 | 86 | 36 | 19.9672 | Round cap | 233.5 | 758.0 |

All three partial SPR scans selected the same guide-only move.
Continue from K=8 with the guide, local additions off and six
requested threads. The next two rounds gained 0.0918 in one move
and reached normal stopping in 118.0 s (789.8 MiB). A fresh check
with local NNIs on, eight threads and K=8 scored 52 neighbors and
found no further gain (166.3 s, 783.1 MiB). This verifies the
shortlisted endpoint. Full recurrent rescoring of all SPR moves
was outside this test.

| Quantity | Start | SPR4 endpoint | Change |
|---|---:|---:|---:|
| Ordinary joint | −154285.6622 | −154300.4525 | −14.7903 |
| Recurrent C log ratio | 356.2186 | 391.0678 | +34.8492 |
| Selection joint | −153929.4436 | −153909.3847 | +20.0590 |
| Auxiliary root-averaged X | 1.7190 | 2.0042 | +0.2852 |

Unrooted RF distance from the input was 4 (two splits replaced out of
499). The biological tree and copy history are unknown. A better
selection score provides no independent evidence for better tree
accuracy or fewer spurious X events.

Two independent eight-thread K=8 follow-ups used the guide without
local NNIs, fixed branch lengths and the same endpoint. Both stopped
normally. Starting eta at 0.05 with rate fitting made two SPR moves
and returned to the identical Newick with eta zero. The gain was
0.43331 over its own start and only 0.0000025 over the fixed-rate
endpoint (three rounds, 1,320 rate trials, 177.1 s, 941.8 MiB).
Expanding ancestral eligibility at fixed rates gave no move in one
round (91.2 s, 801.1 MiB). Its log ratio was 390.9264.

On the original tree, expansion increased the ancestral count from
2,124 to 2,214 directed pairs, with 31,202 terminal pairs unchanged.
The recurrent log ratio fell from 356.219 to 356.077. The prior is
redistributed over the enlarged set. Expected tracts changed from
8.997 to 8.986, with eight MAP tracts in both fits. The ordinary
scores and output trees agreed exactly.

## Branch fitting on empirical subsets

For a tractable check of the branch sweeps, use the same three
[eight-tip induced trees](recurrent-search-20261223.md#branch-fitting-on-small-induced-trees)
and GTR+R4 inputs. Run guided recurrent SPR4, K=4, direct local NNIs,
one thread, 1,000 rounds and 200,000 evaluations. Compare fixed and
refitted rates from eta 0.05 with both ancestry settings. All 12/12
fits stopped normally. There were no extra ancestral pairs at these
endpoints. The two ancestry settings returned identical scores and
trees within each rate arm.

| Source OG | Fixed-rate score | Refit score | Fitted eta | Unrooted RF between rate arms |
|---|---:|---:|---:|---:|
| OG0000035 | −2457.113 | −2456.422 | 1.000 | 4 |
| OG0000042 | −4195.325 | −4192.059 | 0.731 | 0 |
| OG0000065 | −2635.180 | −2634.293 | 0.000 | 0 |

The small induced families can place eta on either boundary.
These checks establish that the rate and branch steps can operate
together. They give no accuracy reference for the full families.
Full 502-tip branch sweeps with conversion remain untested.
