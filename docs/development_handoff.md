# Development history

[Migration verification](validation/repository-handoff.json) records source and
specification integrity. [Fresh native tests](validation/repository-handoff-ctest.log)
record verification from the new root.

## Recovered checkpoint

- Production baseline: CPU C++20 DNA, undated DTL/DTLX, ML parameter and branch
  fitting, NNI/SPR and all-edge root exploration. The full specification remains
  partially implemented; see [implementation status](implementation_status.md).
- Completed research: T/ILS identifiability diagnostics, process calibration,
  independently verified MSC topology probabilities, X2 reference checks, and
  fresh X1/X2 comparisons. Two X layers did not improve the ILS-condition tree
  accuracy in the completed comparison.
- Interrupted work: `benchmarks/msc_search.cpp` had passed a four-species smoke
  run and an address/undefined-behavior sanitizer smoke. The pending step is a
  fresh four/eight-species study comparing root maximization, root summation,
  and sequence-only exploration with the same search settings.

MSC here is an experimental single-copy topology prior with known species
coalescent branches. It does not integrate gene times with the sequence model,
estimate demography, or implement D/T/L plus MSC. It is not an installed CLI
feature. Public repositories, pushes, and releases remain outside the authorized
scope.

## Continued work completed here

The interrupted four/eight-species comparison is complete, with reproducible
CMake research targets, a matched sequence-only control, 288 fresh successful
executions, independent probability checks, and Release/sanitizer tests.
See [MSC search evaluation](msc_search_evaluation.md) for evidence and limits.
The import is preserved in the first commit; development is recorded separately.

The follow-up expanded comparison is also complete: 120 fresh independent
genealogies, 480 inputs, six methods and 2,880 verified outputs (17 partials).
[Expanded results](msc_expanded_comparison.md) include paired uncertainty,
transfer-propensity diagnostics, root accuracy and a fixed-parameter search audit.
