# Reuse recipient projections within a fixed-eta DTLX root cursor

The optimized undated DTLX scorer can retain recipient means for immutable inside owners during fixed positive-eta root scoring. The search explicitly selects this behavior for candidate root refinement and for an incumbent scan with a fixed eta. Root-by-root eta profiling keeps its existing evaluation schedule. Admission requires a supported large optimized backend, a valid root cursor owner and branch graph, and the ordinary memory policy.

The implementation reuses the existing 256 token slots with a 4 MiB bound on their estimated storage. It preserves inside and raw cache limits and keeps the existing raw join lookup and publication order. The optional setup reserves slot storage and reused scalar projection scratch before the first scored root. Allocation refusal resumes the ordinary computation. Each root scope releases the slot owners on exit, graph or producer change, an eta mismatch, memory-budget fallback or exception.

## Native 10,000-copy fixed-eta root cursor

Simulation A has 10,000 gene copies from 1,000 species. The direct scorer used the registered starting tree and mapping, D/T/L rates 0.12/0.04/0.20, eta 0.5, full detection and one starting-tree warmup. This measures the reconciliation root cursor on a fixed gene topology. Both arms used the same native GNU Release executable and the same single pinned physical Xeon 6966P-C core. Derived audit values were excluded from timed arms.

| Order | Root phase s | GNU process wall s | Process CPU s | GNU peak RSS MiB | Other core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original first | 318.96 → 236.58 | 321.47 → 239.10 | 319.05 → 237.46 | 158.89 → 163.39 | 0.76% → 0.69% |
| Projection slots first | 318.45 → 237.65 | 320.96 → 240.16 | 318.84 → 238.50 | 158.89 → 163.39 | 0.66% → 0.70% |

Arrows compare the original cursor with reuse of recipient projections. Both quiet orders qualified. The full root phase fell by 25.37–25.83%, and peak RSS increased by 4,604 KiB (4.50 MiB). Every timed process emitted all 19,997 scores with the verified digest.

The separate job 134434084 compared all 19,997 score bits, stable ranking and winning root index 2 for both the original and reversed child-order warmups. It found no difference in the canonical cache event streams or numerical fingerprints within each pair. The two streams compared 493,337,360 and 493,337,520 bytes. Each program performed 3,865,955 joins and 2,162,349 direction evictions. The change preserves each warmup's own cached provenance. Fresh independent DenseLU full-tree evaluation at roots 0, 9,998 and 19,996 reproduced the sealed historical values exactly. The optimized scores differed from the independent values by at most 7.28 × 10⁻¹¹.

## Development evidence

The 1,000-copy native diagnostic reduced the 1,997-root phase from 2.90 to 2.07 seconds in both orders. GNU peak RSS grew by 4.50 MiB. The comparison exercised both original and reversed warmups and retained identical terminal values, numerical inside fingerprints and cache event histories. An earlier diagnostic that used a separate directional table changed internal numerical provenance on the reversed warmup. The projection slots operate inside the original cursor.

The first 10,000-copy full audit reached its 300-second precheck ceiling before producing any complete score arrays. A subsequent bounded diagnostic validated 4,096 roots with a streamed exact event witness. The full audit then used streamed checks for all roots, and the separate timed run disabled the audit. The receipt includes the failed precheck and the complete measurements.

## Normal command-line entry points

Native job 134436338 built both exact product sources with GCC and passed 78 CTests in each arm. The candidate passed scoped applicability and injected allocation-refusal controls. A normal `infer` call on the registered 1,000-copy and 1,000-species fixture used fixed eta and all-root scoring, with branch optimization off. Both programs reached their 1,998-evaluation ceiling after evaluating the same 1,997 root placements. The independent joint log likelihood was −54,104.789812311916 in each arm. The tree, search trace, used-species file, normalized model and independent verification matched. Both counted 73,773 joins and 41,293 structured solves. Paired recipient aggregation calls fell from 38,713 to 7,841.

A separate macOS command-line check used the registered 100-copy and 500-species fixture, with branch optimization on and eta fixed. Both programs reached candidate root refinement. They stopped at the same one-round limit after 11,864 evaluations and 1,379 root candidates, with identical model, Q, score, reconciliation state, tree and search trace. The independent objective was −8,567.935075201143 in both arms. This command checked scope reachability and numerical behavior.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-fixed-eta-cursor-means-20261205.json.gz)

## Scaled eight-core CLI confirmation attempts

A later command-line comparison used the committed sources `05c7174f` and `51fe869e` with the registered GTR+R4 sequence parameters and fixed D/T/L rates 0.4/0.001/0.2 on the same 10,000-copy simulation. The final baseline completed all 19,997 root placements and a fresh independent verification after 19,998 search evaluations. Its GNU elapsed was 342.57 seconds and peak RSS was 2,294,612 KiB. Measured activity from other processes reached 47.64% across its selected cores, above the 40% limit. The candidate failed every launch preview. The completed baseline and all setup or preview omissions are recorded individually. Zero paired CLI timings qualified. [Machine-readable evidence](dtlx-fixed-eta-cursor-means-20261205.json.gz)
