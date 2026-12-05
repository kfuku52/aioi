# Reuse recipient projections within an active DTLX root-eta trial

The incumbent root search can reuse per-species recipient means during one positive-eta evaluation. The search opts in when it profiles eta through a valid root cursor. The evaluator uses the same six parent vectors and 256 token slots as the topology-candidate path. Each trial owns a fresh table. Canonical inside, raw-join and directional cache lookups, stores and evictions follow the same order. The table has a 4 MiB capacity guard. Allocation refusal releases the temporary vectors and uses the ordinary scorer for that trial.

The path requires the default 128 MiB root and 64 MiB inside cache limits, the large optimized undated backend, a valid root owner and the ordinary memory policy. The existing fixed-eta scope has its own admission. Medium-tree workers, eta zero, explicit process-memory budgets and plain-tree calls were checked in the controls below.

## Native matched timings

The registered Simulation A alignment has 10,000 gene copies from 1,000 species, with 768 DNA columns and 768 distinct patterns. Both Aioi 0.1.47-dev arms used GTR+R4, D/T/L rates 0.4/0.001/0.2, eta initially 0.05, the same physical Xeon 6966P-C core and identical GNU Release and BEAGLE settings. The harness ran the normal active incumbent root search with frozen fitted coefficients. The process measurements include setup and the bounded root prefix. The full CLI runs earlier fitting and a fresh endpoint verifier outside this prefix.

| Job and order | Total evaluations | GNU wall s | Process CPU s | GNU peak RSS change |
| --- | ---: | ---: | ---: | ---: |
| 134448900, two roots, projection first | 29 | 67.06 → 52.07 | 66.60 → 51.68 | +3,944 KiB |
| 134449899, two roots, baseline first | 29 | 66.99 → 52.04 | 66.48 → 51.63 | +3,944 KiB |
| 134449899, eight roots, baseline first | 113 | 255.62 → 194.91 | 253.55 → 193.15 | +3,936 KiB |

Arrows compare the original score path with projection reuse. Whole elapsed fell by 22.32–22.35% at two roots and 23.75% at eight. The eight-root profile itself took 251.688 → 190.971 seconds. All matched runs qualified with less than 1% outside activity on the assigned core. The attempted baseline-first order in 134448900 omitted its baseline after three launch previews. Its standalone candidate took 52.15 seconds. Both conditional eight-root arms in that initial allocation were omitted. The replacement allocation verified its own placement and qualified independently. The returned tree, chosen eta, likelihoods, trace and work matched. All eight profile ranks and final charged trial scores also matched.

## Numerical and admission controls

The independent native job 134447937 compared every one of 28 trial score records under both original and child-reversed warm histories. Each comparison covered 750,220 newly emitted raw values, 203,858 newly emitted inside values and more than 4.55 million cache events. Fingerprints include all species values, counts, normalization scales, tokens and ordered cache events. The two-root winners, scores, fallback work and returned search state matched exactly. The table was admitted on 24 positive trials, with 501,504 probes, 324,273 reads and 177,231 publications in each warm history. A separate tag-only job independently reproduced those totals.

The controls covered an incomplete second root at evaluation cap 18, owner and scope replacement, eta zero, fixed-eta and ordinary root scopes, nondefault cache limits, plain-tree evaluation, explicit memory limits and injected allocation refusal at both the slab and parent-reserve sites. A medium-tree seed profile ran with four workers and admitted no new tables. The seven focused Release checks covered root scoring, reconciliation reuse, resource refusal and memory-budget behavior. [Prior endpoint proposal and provenance checks](dtlx-root-eta-endpoints-20261205.md)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-profiled-root-projections-20261205.json.gz)

## LG+R4 confirmation

Native job 134452306 applied the same product patch to the registered 256-column, 256-pattern Simulation A protein alignment. The active two-root prefix used the archived LG+R4 coefficients, the same D/T/L rates and starting eta as the GTR run, and one pinned Xeon 6966P-C physical core. In the qualifying baseline-first order, GNU process wall fell from 68.13 to 52.83 seconds (22.46%) and CPU from 67.57 to 52.36 seconds. Peak RSS grew by 3,400 KiB (3.32 MiB). Outside activity was 0.84% and 0.91%. Both arms completed 29 evaluations, including 28 active profile trials.

All 28 ordered trial values matched in a separate numerical audit, including fingerprints for 750,220 new raw values, 203,858 new inside values and 4,555,309 cache events. A fresh DenseLU and sequence check independently scored the same returned incumbent at eta 0.05. The reconciliation difference was 2.26 × 10⁻¹⁰ and the sequence scores were identical. The fresh verification took 27.76 seconds outside the timed prefix. The clean native GCC Release product passed all 78 CTests before the audit and timing builds. [Machine-readable evidence](dtlx-profiled-root-projections-20261205.json.gz)

## Held-out Simulation B

Job 134460869 used the signed Simulation B starting tree, 10,000 gene copies from 1,000 species and the archived fitted GTR+R4 coefficients. The D/T/L rates, initial eta and cache limits matched the Simulation A DNA study. One explicitly pinned Xeon physical core ran the baseline and reuse modes of the same instrumented executable. In the qualifying reuse-first order, GNU wall fell from 67.09 to 52.10 seconds (22.34%) and CPU from 66.49 to 51.65 seconds. Peak RSS increased by 5,564 KiB (5.43 MiB). Both runs completed 29 evaluations and matched all 28 profile trials, including the solver work and 4,538,820 ordered cache events. Fresh sequence and DenseLU verification ran separately and confirmed the returned state in both modes. The initial setup job 134460452 stopped before either arm launched. [Machine-readable evidence](dtlx-profiled-root-projections-20261205.json.gz)
