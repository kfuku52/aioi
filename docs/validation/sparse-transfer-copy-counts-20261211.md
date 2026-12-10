# Copy-count storage for medium transfer trees

The ordinary undated transfer evaluator stores short copy-count rows as
ordered species/count pairs on species trees with 63–511 nodes. The
inside likelihood vector retains one value per species-tree node. Pair
merges accumulate the same log-factorial corrections in species order.
The row changes to a dense count vector when pairs would occupy as
much space. Cached rows account for their allocated copy-count
capacity. The public leaf/join interface and the independent dense
verifier retain dense copy counts.

Shirokane GNU 13.2 Release prototype pairs used the registered
253-copy, 125-species Simulation panel with 768 DNA or 256 amino-acid
columns. Each arm requested eight workers, fit η, and used the same
pinned EPYC 9654 cores within its pair. All four runs reached the
ordinary two-small-unrestricted-rounds stop. The joint and component
scores, fitted models, rooted trees with branch lengths, traces, RF
and evaluation counts matched exactly.

| Model | Job | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135201391 | 4,115,932 | 754.88 → 756.11 | 2853.95 → 2852.71 | 499.45 → 470.41 | 18 |
| LG+R4 | 135201394 | 4,317,117 | 1329.05 → 1307.35 | 4552.12 → 4513.95 | 607.01 → 577.38 | 18 |

The DNA pair ran baseline first and the protein pair ran candidate
first. Other activity averaged 1.64 → 1.64 and 2.68 → 2.64 equivalent
pinned cores. The paired memory effect was about 29 MiB. Single-pair
whole-process timings differed by less than 2%.

The wider prototype also ran 10,000-copy, 1,000-species Simulation B
with fixed positive η and common FreeRate parameters. Two earlier
launches per alphabet failed input validation for omitted fixed rates
and weights or an ML-only seed flag. Corrected jobs 135211835 and
135211837 reached the 1,200-evaluation limit in both arms with exact
results and RF 118. Peak RSS changed 2166.28 → 2160.24 MiB for DNA
and 3543.62 → 3538.86 MiB for protein. The product change
uses the medium species-tree scope supported by the ordinary pairs.

Two pairs with the integrated executable reproduced the scientific
outputs after seven rounds. The DNA arm stopped at its round limit and
the protein arm reached its evaluation ceiling. Each pair used eight
physical EPYC 9654 cores.

| Model | Job | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135216791 | 873,238 | 177.59 → 169.67 | 540.48 → 543.47 | 488.93 → 454.09 | 24 |
| LG+R4 | 135216793 | 801,736 | 201.59 → 201.66 | 618.00 → 602.54 | 588.13 → 555.36 | 38 |

Other pinned-core activity averaged 1.28 → 1.38 and 2.07 → 2.23
cores. The integrated pairs reduced peak RSS by 34.84 and 32.77 MiB.

Two further pairs ran to the ordinary stop with fitted η. They
returned identical likelihoods, fitted models, rooted trees with
branch lengths, traces, evaluation counts and unrooted RF. Each
pair used the same eight pinned EPYC 9654 cores and CPU plugin.

| Model | Job | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | Unrooted RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135216011 | 4,115,932 | 960.23 → 900.32 | 3232.70 → 3096.64 | 500.62 → 471.75 | 18 |
| LG+R4 | 135216012 | 4,317,117 | 1260.55 → 1339.11 | 4051.48 → 4034.82 | 604.36 → 574.53 | 18 |

The DNA pair ran baseline first and the protein pair ran candidate
first. Other pinned-core activity was 2.40 → 2.32 for DNA and
2.79 → 3.03 for protein. Both peak RSS reductions were about
29–30 MiB. Whole wall time fell 6.24% on DNA and rose 6.23% on
protein in these single integrated pairs.

The integration adds an independent numerical regression with a
32-species tree, repeated copies, multiple roots, η at zero and
positive values, and a check of the public leaf row. The Mac Release
and sanitizer checks pass this regression. The GNU focused suite
passes on the integrated executable. All 560 one-thread JC standing
rows agree with the preceding build on scientific outputs, including
all 336 native fitted models and search states. [Standing comparison](../five_method_comparison.md)

The signed commands, input and binary hashes, CPU masks, load readings
and output archives are in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
