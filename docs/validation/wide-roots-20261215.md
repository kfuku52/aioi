# Full DTLX root profiles on eight cores

## Design

The control is aioi 0.1.57-dev at `b1d41a34`. The
[small species-tree screen](small-species-eta-20261215.md) keeps the
four-worker cap when it can discard candidates. With 31–62 species
nodes, positive transfer, a contraction bound of at least 0.8 and
at least 512 possible roots, it cannot discard any roots. In this
case up to eight requested workers now evaluate the original full
profiles. Each worker has an independent cursor and backend. The
consumer takes the results in order. Search settings, numerical
safeguards, accounting of admitted trials, and the explicit CPU and
memory limits are unchanged.

The test family is the empirical Triphyophyllum OG0000042, 24 species
and 502 gene copies. It has 1,503 DNA sites and 501 amino-acid sites.
Shirokane build 135890940 used GCC 13.2 Release and BEAGLE CPU on
x86-64. Each pair shared eight pinned physical Intel Xeon 6966P-C
cores, native libraries, input hashes, species tree, gene tree with
branch lengths, mapping, seed and command. The two pairs used
different hosts. For protein, replace `dna.fa`, `dna` and `GTR+R4`
with `aa.fa`, `aa` and `LG+R4` in this invocation.

```sh
aioi infer --species-tree species.nwk --gene-tree start.nwk --mapping mapping.tsv \
  --alignment dna.fa --datatype dna --model GTR+R4 --reconciliation DTLX \
  --x-rate auto --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
  --spr-staging radius4-adaptive --spr-stop-gain 1 --sequence-seed screened \
  --spr-batching on --nni-batching positive-start --max-evaluations 1000000000000 \
  --max-rounds 100000 --max-wall-seconds 21600 --profile-timing timing.json \
  --prefix aioi --progress-log progress.jsonl --progress-interval 30
```

## Full searches on December 15, 2026

The [measurements](wide-roots-20261215.tsv) include process CPU,
maximum process RSS, timing phases, hashes and scores. Each arrow
shows control → candidate. The DNA candidate ran first on node-78718 in
135890945.1. The protein control ran first on node-f0a71 in 135890945.2.

| Model | Wall s | Control / candidate | Root scoring s | CPU s | Peak MiB | Other busy cores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1027.57 → 873.24 | 1.177× | 341.31 → 197.04 | 3167.23 → 3205.34 | 618.63 → 625.56 | 2.50 → 1.52 |
| LG+R4 | 905.54 → 865.56 | 1.046× | 39.50 → 24.84 | 3088.02 → 3102.35 | 795.02 → 806.98 | 1.81 → 1.69 |

All 4/4 runs reached ordinary stopping after two small unrestricted
SPR rounds. None failed, timed out or reached a safety ceiling.
Elapsed time fell by 15.0% on DNA and 4.4% on protein. CPU time rose
by 1.2% and 0.5% respectively. The wider team also consumed more
memory. Both candidates saw less competing work on the assigned
CPUs. Other busy cores are estimated from busy seconds beyond process
CPU time divided by wall seconds. These are single pairs.

For DNA, waiting for root results fell from 331.86 to 187.47 s.
The 144.27 s reduction in root scoring accounts for most of the
154.33 s difference in total time. Protein root scoring fell by
14.65 s. Other phases account for the rest of the observed change,
so the full 39.98 s difference cannot be attributed to the new
worker count. Protein SPR midpoint scoring still took 366.90 s.
The largest of these remaining DNA phases was branch optimization
at 256.56 s.

| Model | Rounds | Evaluations | Root η trials | Fitted η | DTLX joint log likelihood | RF to input | Pair RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 119 | 16,503,753 | 933,721 | 0 | −154238.98017347744 | 634 | 0 |
| LG+R4 | 56 | 10,829,318 | 72,248 | 0.34316561 | −80258.4464814963 | 544 | 0 |

Within each pair the two model fits, likelihood components, search
records, trees with branch lengths, raw ordered trace hashes and
evaluation counts matched exactly. No η screening samples were used.
Additional worker cursor visits can change internal profiling counters.
We verified each output archive and member digest, the input hashes,
leaf sets and unrooted RF. The RF values measure distances between
trees for the same empirical family. Its true tree is unknown.
A fixed-root, fixed-parameter replay on `26e6209a` reproduced the
reported scores within 2 × 10⁻¹⁰.

## Previous screen on the same family

Two separate pairs (`bound15`, jobs 135889099.1 and .2) compared
`00554354` with `b1d41a34` on December 15, before widening the root
scans. All four searches reached ordinary stopping. Both pairs
matched the likelihoods and evaluation counts above, with identical
fitted parameters, branch lengths and ordered traces within each pair
and RF zero. The contraction guard prevented sampling throughout.
DNA took 1699.40 → 1698.59 s with peak RSS 624.79 → 623.12 MiB.
Protein took 917.44 → 893.53 s with peak RSS 799.23 → 799.35 MiB.
These measurements show no work saved by the screen on this family.
The worker comparison above uses its own same-host controls.

## Separate checks

An Apple M2 Max (AppleClang 21 Release) repeated the
[six-round DNA restart](small-species-eta-20261215.md#replay-from-fitted-trees)
in both orders, with the controls first and last. All four runs were
partial at the positive-start round limit (exit 6). Each performed
56,727 evaluations with the same fitted state, tree, joint log
likelihood of −154238.98003272 and ordered trace. Mean root time fell
from 1.62 to 1.42 s, while overall mean time was essentially unchanged
at 29.22 s for both. CPU rose from 39.19 to 41.22 s and peak RSS
from 1448 to 1451 MiB. The restart is excluded from ordinary-stop
speed ratios.

The 24-species regression tests compare one, four and eight active
workers with serial scoring, including a short evaluation budget.
They cover zero transfer, both sides of the contraction guard and
the root count threshold at 253 and 258 tips. Apple Release passed
111/111 tests. Shirokane passed 78/78 on the timing build and 78/78
with expanded tests on build 135896654. The installed Mac executable
and the Linux build each passed the [standing audit](../five_method_comparison.md)
on 560/560 results. Development runs are independent of the
published-version comparison.
