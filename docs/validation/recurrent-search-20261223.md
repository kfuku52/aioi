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
