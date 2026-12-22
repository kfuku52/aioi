# Large-tree DTLX at zero transfer

## Motivation

Two [ordered-root trials](ordered-dtlx-roots-20261220.md) subsequently
stopped normally on Shirokane. Both used the 0.1.58-dev prototype,
eight cores, all roots and free η in ML mode. The 47 h program ceiling
left one hour in the mjobs allocation. Both stopped for
`free-rate-small-continuous-gain` with zero final reconciliation
verification difference. The B simulations share a 10,000-tip gene
tree and 1,000 species. The initial unrooted RF distance to truth
was 120 out of 19,994. These are individual observations.

| Job | Sites and model | Wall s | Peak GiB | Joint log L | Unrooted RF | Root profiles | Profile s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136585987.1 | 768 nt GTR+R4 | 34,066.16 | 5.71 | −2,814,515.388423 | 52 | 119,982 | 18,908.3 |
| 136585987.2 | 256 aa LG+R4 | 161,146.13 | 9.20 | −1,304,418.175708 | 172 | 959,856 | 151,317.5 |

Successive progress samples in the same incumbent root pass averaged
0.99 CPU seconds per wall second on both runs. No profile bound
samples were recorded. Both final fits had zero transfer and loss.
Rates at every earlier round are unavailable. The protein fit
illustrates why an increase in fitted likelihood and an increase in
distance from the generating tree should be reported separately.

## Algorithm and checks

On eligible large trees with eight workers, zero transfer gives a
triangular species solver. Each root worker owns its own backend,
cache and cursor. The positive-transfer screen stays separate.
With zero loss, complete detection and exactly zero observed
extinction, a feasible clade has support only at its species LCA.
Duplication can join equal species, speciation can join siblings,
and each allowed X1 rotation joins the corresponding three children.
At η = 1/2 all allowed mixture terms have positive weights. If the
root lacks structural support there, no choice of η can restore it.
The test reads species support and origin mass directly. It uses
consecutive root edits to reuse unchanged subtrees. It requires enough
budget for the maximum trial count on every root and charges each
excluded root for exactly its distinct starting values. Survivors use
the original optimizer. The main cursor consumes results in order.

The [diagnostic](../../benchmarks/streamed_spr/root_eta_profile.cpp)
used the two final trees as `start.nwk` with the corresponding B
[inputs](ordered-dtlx-roots-inputs-20261220.json). Tree SHA-256 hashes
were `1da76b2044592c8411dfcbf783d8865da893e214ce477d51f1a98d0ff8171901`
for DNA and `23164460998c136982555e48535a831c8994e677d8bad24900d29a491780eb3a`
for protein. The sequence term is held constant across root placements
with the diagnostic's default substitution parameters. Absolute
joint scores differ from the fitted ML scores above.

The tests used Apple M2 Max Release builds. The first 48 rows were
timed in alternating scalar and eight-worker requests. Each of two
sessions discarded one warm-up pair and measured three pairs per
input. The table uses median root-loop wall seconds and the maximum
whole-process RSS in GiB. The accelerated prefix includes a support
pass over the entire cursor. The full times are medians of four
complete accelerated passes. Other processes, including local
validation during part of the study, affected the timings.

| Input | Scalar 48 s | New 48 s | Ratio of medians | Scalar / new peak GiB | New 19,997 s | Full peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B DNA | 9.268 | 1.015 | 9.13× | 1.35 / 1.48 | 1.335 | 1.49 |
| B protein | 5.524 | 0.685 | 8.06× | 1.97 / 2.13 | 0.998 | 2.11 |

Every prefix matched the scalar rows byte for byte. Each full scan
retained five roots, so five workers had profiles to fit. All ten
retained profiles matched fresh scalar replay in score, η, trial
count and completion. An independent set-valued recursion over both
directions of every unrooted edge also found exactly five feasible
positions per input. The best root was number three in both cases.
An independent full scalar time was not measured. These ratios apply
only to the matched prefix on fixed trees.

With a cap of 537 trials the parallel prefix and scalar tail matched
the purely scalar output through the cap on both inputs,
including a partial final profile on protein. With D = 0.7, T = 0, L = 0.01 and η = 0.1 the ordinary
eight-worker branch matched all first 24 scalar rows on both inputs.
The native graft test exercises positive loss, incomplete detection,
near-zero positive transfer, skipped revisions and endpoints.

To reproduce the measurement, build the
[profile target](ordered-dtlx-roots-20261220.md#reproduction) and
put the fitted trees listed above in the B directories. Set DATA
to the parent of the two directories.

```sh
profile_case() {
    dt="$1"
    shift
    dir="$DATA/large-b-$dt"
    build/profile --zero-transfer "$@" "$dir" "$dt" 1 48 2000000 > "$dt.scalar"
    build/profile --zero-transfer "$@" "$dir" "$dt" 8 48 2000000 > "$dt.prefix"
    cmp "$dt.scalar" "$dt.prefix"
    build/profile --zero-transfer "$@" "$dir" "$dt" 8 19997 2000000 > "$dt.all"
    build/profile --zero-transfer "$@" "$dir" "$dt" 1 19997 2000000 "$dt.all" > "$dt.kept"
}
profile_case dna .8182536683838004 0 .015336775810447394
profile_case aa .8182592739609007 0 .01826241979532072
```

## Prospective Shirokane comparison

The 0.1.59-dev control at `76725570` and the same source with
the zero-transfer patch each passed 79 native tests on Shirokane
with GCC 13.2.0. Both include the same benchmark-only observer that
records the incumbent tree, score, substitution matrix, frequencies,
category rates and weights, D/T/L and η. Observations are partial
results and cannot resume a search.

Jobs 137000964 and 137001048 use mjobs, eight bound cores per task,
a 47 h wall budget, one hour of queue headroom, seed zero and the
[verified input inventory](ordered-dtlx-roots-inputs-20261220.json).
Tasks 1–4 are B DNA, B protein, X1 B DNA and X1 A protein.
Both use DTLX ML, all roots, automatic η, adaptive radius-four
staging with unrestricted SPR, SPR batching, positive-start NNI
batching, sequence seeding off, up to 100,000 rounds and 10¹²
evaluations. Traceback and root support are off. The hosts are
shared. Compare score and truth RF at matched elapsed times, then
separate normal stops from other outcomes and compare verified final
likelihoods, trees, wall times, co-load and peak RSS. At registration
all eight tasks were pending or running. No end-to-end speedup or
final RF change can yet be attributed to this patch.
