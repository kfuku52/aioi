# DTLX restart trees and sequence seed screening

On December 20, 2026, we compared two changes to aioi 0.1.58-dev
at `92a98c10`. A higher joint log likelihood was the primary criterion.
The search uses the existing ML objective and full final verifier.
RF is the unnormalized unrooted split distance to simulation truth,
unless labelled as a distance between estimates. A smaller RF is better.
These heuristics provide no guarantee of finding the global maximum.

## Positive-eta restart

After a near-zero fitted η, aioi can spend part of the remaining
search budget on a restart at η = 0.2. The control uses the input tree.
The alternative uses the current best tree including branch lengths.
Both reset D/T/L to their original values and reuse the fitted
substitution parameters. They replace the incumbent only after a gain.
The restart policy and budget are unchanged. Starting on the fitted
tree gives up an independent topology. Keep `input` as the default and
expose `--positive-start-tree fitted` in DTLX ML inference.

The synthetic 253-tip cases had 768 DNA or 256 protein columns.
We used the same species tree, starting gene tree, mapping, alignment
and options within each pair. The DNA setting was GTR+R4, and the protein
setting was LG+R4. The common search flags were

```text
infer --parameter-mode ml --reconciliation DTLX --x-rate auto
--root-search all --root-support off --traceback-mode off
--topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive
--spr-stop-gain 1 --spr-batching on --nni-batching positive-start
--sequence-seed screened --threads 8 --seed 0
--max-rounds 100000 --max-evaluations 1000000000000
```

The local runs used an Apple M2 Max, arm64 Release, and eight requested
threads. The wall limits were 1,800 s for DNA and 2,400 s for protein.
Elapsed time includes startup, verification and output. Peak RSS comes
from macOS `/usr/bin/time -l`. The pilot changed only the start tree.
The second comparison used the installed executable with explicit tree
choices and reversed the order. Small exploratory jobs overlapped some
pilot runs. Timings from different sessions can vary.

| Case | Order | Wall s input → fitted | Peak MiB | Joint log L | Gain | Truth RF | Pair RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DNA pilot | input first | 76.62 → 78.68 | 448.0 → 446.6 | −118482.81312 → −118482.05513 | +0.75798 | 14 → 14 | 2 |
| DNA installed | fitted first | 77.19 → 79.54 | 446.5 → 446.5 | −118482.81312 → −118482.05513 | +0.75798 | 14 → 14 | 2 |
| Protein pilot | fitted first | 253.71 → 228.70 | 853.5 → 840.6 | −77835.16313 → −77831.76212 | +3.40101 | 24 → 18 | 10 |
| Protein installed | input first | 251.83 → 227.11 | 844.9 → 853.4 | −77835.16313 → −77831.76212 | +3.40101 | 24 → 18 | 10 |

All eight runs stopped normally. Reversing order reproduced each
branch-labelled tree, fitted model, score and ordered search trace.
Fixed-parameter rescoring of the returned trees agreed with sequence,
reconciliation and joint scores within 1.5 × 10⁻¹¹. On DNA the gain
came from the sequence score. On protein both components improved.
DNA took about 3% longer locally and protein about 10% less time.
Two runs of the same family count as a repeat, not independent inputs.

The 12-tip fixed-root GTR+R4 case in
[`analysis_contract.cmake`](../../tests/integration/analysis_contract.cmake)
illustrates the downside. Starting on the fitted tree saved work
(130,671 → 67,840 total trials) but returned −615.26477 versus
−606.26872 from the original tree. Both restarts improved the common
incumbent. Comparing solely to that incumbent misses the loss.

## Prioritizing the main search after a screened seed

At the η = 0 boundary, the short sequence seed can have joint
log likelihood −∞ at fitted transfer and loss rates of zero. Refitting
from the initial rates can make it feasible. In a stress test of 16
short 12-tip JC alignments, always dropping this alternate lost 1.15070
log units on one case and about 0.000004 on another. We declined that
rule. The cases used eight random DNA sites with Python
`random.Random(i).choices("ACGT", k=8)` per tip in alphabetical order,
with a single generator per alignment and seeds 0–15. The integration
test includes the larger regression as `no_gain.fa`.

The adopted check profiles η at the incumbent only after a complete
unscorable probe, under `--sequence-seed screened` with a wall limit,
automatic η, constant undated DTLX and ordinary root scoring. The
profile uses the same objective and shared evaluation cap. Only a
completed improvement at positive η gives the main search priority.
The regular final seed pass remains eligible. This is a heuristic.
A later fit from the skipped alternate could have been better.
For all 16 short alignments the check retained the alternate and the
control score. The extra cost was 17 evaluations each.

### Replay of the 10,000-tip boundary

The simulated large-b family has 1,000 species, 10,000 gene tips
and 768 DNA columns. The test used GTR+R4 on the Mac with all roots,
eight threads and the common settings above, except for
`--spr-batching off --nni-batching off --max-wall-seconds 180`.
An external harness restored the same fitted tree, substitution
coefficients, D/T/L rates and 817,235,685 previous evaluations.
The saved tree SHA-256 was
`816282226667cc23cb16de284cc0485181202549f6d26280e63c74df392f555d`.
The replay hook is absent from the distributed code.

Each row reached the wall limit. Times include verification and output,
with the preceding boundary optimization excluded. Evaluation counts
exclude the restored work. The first three rows used the same pilot
executable. The last ran the new screening logic with only the fixture
loader added. Some small exploratory checks overlapped the pilots.

| Policy | Wall s | Peak MiB | New evaluations | Sequence log L | Reconciliation log L | Joint log L | Gain | Truth RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original alternate first | 181.65 | 2530.1 | 4,433,300 | −2791167.81786 | −23357.29983 | −2814525.11769 | 0 | 22 |
| Main first | 182.82 | 2336.0 | 4,951,507 | −2791166.47723 | −23357.01571 | −2814523.49294 | +1.62475 | 32 |
| Profile then main | 182.82 | 2426.4 | 4,794,772 | −2791164.59339 | −23357.00112 | −2814521.59451 | +3.52318 | 32 |
| Require profile gain | 182.92 | 2148.1 | 4,794,894 | −2791164.59339 | −23357.00112 | −2814521.59451 | +3.52318 | 32 |

The adopted check charged 13 profile trials and retained the original
η = 0 boundary objective in the report. The gain comprised 3.22447
sequence and 0.29871 reconciliation log units. The returned trees
reproduced all four sequence, reconciliation and joint scores on
separate fixed-parameter evaluation. Relative to the control, the
adopted search lost five true splits and recovered none. Three lost
splits had zero fitted length. The other two had lengths 0.00422 and
0.00966. This comparison measures progress under a matched wall ceiling.
Final convergence, speed from a cold start and generalization beyond
this 10,000-tip input remain open.

### End-to-end checks of the seed decision

We measured two short JC cases with repeated copies per species. Each
used DTLX ML, all roots, a screened seed, one worker, 2,000,000 evaluations,
100 rounds and a 30 s wall limit. A is the installed parent and B is the
installed change. After an AB warmup we timed BA, AB, BA and AB serially.
All 20 runs, including the four warmups, stopped normally. The table
reports medians of four measurements per binary and case.

| Tips | Wall s A → B | Evaluations A → B | Joint log L A → B |
| ---: | ---: | ---: | ---: |
| 16 | 0.11454 → 0.06473 | 79,047 → 43,604 | −335.305886744 → −335.305886747 |
| 48 | 7.03175 → 5.45596 | 1,277,498 → 945,695 | −1476.902229246 → −1476.902229246 |

Both cases used 13 incumbent η evaluations. The 48-tip search still
spent 397,774 evaluations on the final alternate in both builds.
These small timings do not estimate end-to-end savings at 10,000 tips.

The [16-tip fixture](../../tests/fixtures/seed_eta/) has two species.
For the 48-tip case, use three species in a right-branching tree with
16 copies each. Generate the initial gene tree by recursively splitting
the ordered list a0 through a47 at floor(n/2). Gene i maps to species
`i // 16`. All initial branches have length 0.05. In gene order 0–47,
repeat a 24-base string three times with C at zero-based position
`i // 2` and A elsewhere. Append seven bases per gene from
`random.Random(2).choices("ACGT", k=7)`, sharing the generator across genes.

The additional 16-tip panel varied the five trailing random DNA bases
in the fixture using seeds 2–65, sharing one generator across the 16 tips
per input. All 128 matched runs stopped normally. The candidate profiled
48 incumbents and prioritized the main search in 13 cases. All 13 used
fewer evaluations, with a median reduction of 30.6%. The 35 profiles
without a gain cost a median 0.013% extra evaluations. The remaining
16 inputs did not engage the check. Total wall time for the 64 pairs
was 13.01 → 12.52 s, one pass in alternating order. The largest absolute
joint difference was 7.2 × 10⁻⁹. In 63 pairs RF was zero. Seed 21 had
pair RF 2, and both differing splits had zero fitted length. No true
gene tree was specified for this synthetic stress test.

## Build and regression checks

The installed arm64 Release build passed 113/113 CTests including
reference tests, and the installed version contract passed.
The [standing five-method comparison](../five_method_comparison.md)
verified all 560 rows. Those default runs exercise compatibility.
The focused comparisons above exercise the new behavior.

## Shirokane comparison

Job 136616105 built the parent and a pilot changing the positive start
from the input tree to the fitted tree. GCC 13.2.0 Release on Neoverse-N1
passed 79/79 native tests. Each task ran both binaries serially on the
same eight pinned physical cores with a separate 6,800 s search ceiling
per run. The all-root settings match the local comparison. Larger cases
include DTL and DTL+ILS simulations, and the 502-tip Triphyophyllum
OG0000042 family with 1,503 DNA or 501 protein columns. There is no
known true tree for OG0000042. The compact input names identify the
simulated panels. DTL 250, 500 and 545 correspond to 253, 541 and 610
gene tips, and DTL+ILS 500 corresponds to 562 gene tips.

All arrows run from input to fitted tree. Load is the estimated number
of CPU cores used by competing processes on the same allocated CPUs.
The order alternates within each array. The DNA 253 pair ran input first
and the protein 253 pair ran fitted first. Times include final output.
Partial runs are ineligible for speedup claims. Pair RF compares the
returned trees without designating either as truth.

| Job | Input | Stop | Wall s | Peak MiB | Load | Joint log L | Gain | Truth RF | Pair RF |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136616106.1 | dtl-250-dna dna | normal → normal | 355.04 → 333.88 | 407.9 → 400.1 | 1.94 → 1.62 | -118482.81312 → -118482.05514 | +0.75799 | 12 → 14 | 2 |
| 136616107.1 | dtl-250-aa aa | normal → normal | 1793.92 → 1450.41 | 572.3 → 584.4 | 3.66 → 3.69 | -77835.02342 → -77832.42890 | +2.59453 | 24 → 20 | 10 |
| 136616108.1 | OG0000042 dna | normal → normal | 2112.11 → 919.48 | 921.1 → 916.4 | 0.75 → 0.58 | -154238.98012 → -154259.78314 | -20.80302 | — | 184 |
| 136616108.2 | OG0000042 aa | normal → normal | 2618.58 → 2641.70 | 1322.5 → 1322.7 | 3.57 → 3.66 | -80258.70219 → -80258.70219 | +0.00000 | — | 0 |
| 136616109.1 | dtl-500-dna dna | normal → normal | 4370.42 → 3552.66 | 783.2 → 638.2 | 3.11 → 3.37 | -379470.63478 → -379464.70901 | +5.92577 | 40 → 30 | 12 |
| 136616109.2 | dtl-500-aa aa | normal → normal | 2252.88 → 1782.78 | 1066.2 → 1051.4 | 3.34 → 4.07 | -47088.22896 → -47082.00264 | +6.22632 | 64 → 48 | 22 |
| 136616109.3 | dtl-545-dna dna | normal → normal | 2968.21 → 2387.78 | 664.5 → 644.4 | 3.58 → 3.65 | -173503.27246 → -173506.10227 | -2.82982 | 34 → 38 | 8 |
| 136616109.4 | dtl-545-aa aa | normal → normal | 2793.88 → 2617.35 | 870.7 → 895.2 | 3.19 → 5.05 | -121645.65204 → -121643.63107 | +2.02097 | 32 → 36 | 4 |
| 136616109.5 | dtl-ils-500-aa aa | normal → normal | 2712.87 → 2468.51 | 936.6 → 913.8 | 2.07 → 1.17 | -49514.68576 → -49514.68576 | +0.00000 | 140 → 140 | 0 |

All 18 runs across the nine pairs stopped normally, with zero missing,
failed, partial or timed-out results. We verified archive and member
hashes, program and plugin hashes, input hashes, and unrooted RF
distances. Independent fixed-parameter rescoring reproduced the
sequence, reconciliation and joint scores within 1.46 × 10⁻¹⁰.

The search traces agreed through the primary fit in every pair.
Two cases skipped the restart, returning identical trees and scores.
In the seven active pairs, fitted starts finished sooner in all seven.
The median of the seven within-pair wall reductions was 19.1%.
There was one measurement per arm and allocation. Competing CPU
load differed even on the same cores, so the magnitude is uncertain.

Fitted starts improved the joint score on five active pairs, including
all three active protein pairs and two of four active DNA pairs.
Of these five gains, truth RF improved on three and worsened on two.
The simulations therefore support reporting RF separately from the
optimized score. The empirical family has no truth RF.

On OG0000042 DNA, the input restart added 34.55251 log units over
the primary result, compared with 13.74949 from the fitted tree.
The latter saved 1,192.63 s but gave up 20.80302 log units. On
610-tip DNA the fitted restart also lost 2.82982 log units.
These outcomes support retaining the input tree as the default.
