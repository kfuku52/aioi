# Automatic inference budgets

## Study design

Compare the delivered 0.1.41-dev executable with the changed Release binary on
the same inputs and starting trees. Include all eight conditions in the readout.
The sequence-only inputs are the earlier corax DNA_1 (GTR+G4), DNA_2 and DNA_3
(GTR+R4), and AA_1 (LG+G4) fixtures with terminal-rooted NJ starts. The DL, DTL
and DTLX inputs take the first 8-, 16- and 20-gene records, respectively, in
the registered standing protocol. They use JC, all-root search and the CLI's
unrestricted reconciliation SPR. The scale control has 96 tips, eight species,
96 DNA columns and a balanced starting tree with positive branch lengths.
All fits use one inference thread. At most three cases run concurrently on
the shared Apple M2 Max, with serial arms within a case.

Run the previous default twice, the new default twice, explicit 10,000
evaluations / 10 rounds once, and a 5,000,000-evaluation / 256-round control
once. Limits are per inference, 100 wall seconds for the 96-tip control and
140 for each other case. Compare total evaluations, stop reason, tree hashes,
objective, elapsed time and reported peak RSS. Repetition is technical, with
the same seed. Endpoint equivalence uses the actual tree and objective;
timings of searches reaching different endpoints measure additional work.

A supplementary size check uses the same balanced eight-species design
with 256 and 1,000 gene tips under unrestricted DTL. Compare the old and
new defaults and the generous fixed budget once each, with one process per
case and a common 90-second wall ceiling per fit. Progress snapshots
retain the stage and consumed work if the ceiling expires. This is a
scale and stopping diagnostic with a single observation per arm.

After the 256-tip default reached its 90-second ceiling during the additional
start, a follow-up allows 240 seconds for each of the same three arms on that
input. Arms run serially, once each. The original timeout remains in the
90-second inventory.

## Results

Wall and RSS are medians across the two technical repeats. Wall includes process startup and output. Both limits changed between the old and new defaults. All eight former defaults stopped at the evaluation limit. All eight new defaults reached an ordinary stopping condition, with identical final trees, score components and evaluation counts to their high-budget controls. All eight explicit legacy-limit fits reproduced the old binary. The 48 outputs passed run-schema validation. Trials ran on a shared host with overlapping validation workloads.

| Case | Old / new evaluations | Old / new wall s | Old / new peak MiB | Gain in objective |
|---|---:|---:|---:|---:|
| DL8 | 9,999 / 21,842 | 0.03 / 0.13 | 4.3 / 4.5 | +0.00000 |
| DTL16 | 10,000 / 46,492 | 0.11 / 0.32 | 8.4 / 8.8 | +8.98489 |
| DTLX20 | 10,000 / 98,398 | 0.12 / 1.63 | 9.8 / 12.7 | +6.35124 |
| DTL96 | 10,000 / 576,386 | 0.18 / 9.21 | 13.2 / 46.5 | +128.55723 |
| dna5 | 10,000 / 171,446 | 0.16 / 2.27 | 4.6 / 5.0 | +0.50479 |
| protein21 | 10,000 / 63,399 | 7.51 / 40.57 | 48.2 / 59.7 | +1.07369 |
| dna25 | 10,000 / 273,807 | 1.55 / 32.04 | 37.9 / 52.0 | +50.35516 |
| dna56 | 10,000 / 230,531 | 0.39 / 9.68 | 20.1 / 21.7 | +11.39123 |

### Scale diagnostic

| Tips | Wall limit s | Arm | Exit | Wall s | Charged evaluations¹ | Stage at last checkpoint | Objective gain over former default² |
|---:|---:|---|---:|---:|---:|---|---:|
| 256 | 90 | old | 6 | 0.21 | 10,000 | max-evaluations | +0.00000 |
| 256 | 90 | new | 124 | 90.01 | 2,211,708 | alternate_seed / spr_scan | — |
| 256 | 90 | reference | 124 | 90.01 | 2,300,854 | alternate_seed / initialization | — |
| 256 | 240 | old | 6 | 0.19 | 10,000 | max-evaluations | +0.00000 |
| 256 | 240 | new | 0 | 131.20 | 3,457,322 | no-improving-tested-move | +375.44599 |
| 256 | 240 | reference | 0 | 133.18 | 3,457,322 | no-improving-tested-move | +375.44599 |
| 1000 | 90 | old | 6 | 2.48 | 10,000 | max-evaluations | +0.00000 |
| 1000 | 90 | new | 124 | 90.02 | 800,148 | primary_search / spr_scan | — |
| 1000 | 90 | reference | 124 | 90.02 | 824,252 | primary_search / spr_scan | — |

¹ Timeouts show the last committed checkpoint and have no exported final score.
² Gains use the same input and limit. Exit 6 is a returned partial fit. Exit 124 is the external timeout.

[Measurements, commands, hashes and stage counters](measurements.json.gz) · [Synthetic alignment, trees and mapping](synthetic-inputs.json.gz) · [Five-method audit](standing.json)
