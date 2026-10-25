# Full large-AA inference follow-up

The [registered suite](../generax/fair_large_aa_full_20261023_suite.json) selects
the three Fig.5 families with the most genes, breaking ties by site count then
ID: HBG635315_sim (104/184), HBG518924_sim (72/296), HBG553490_sim (72/244).
It also registers one 16-species/1000-gene/256-site synthetic scale fixture.
Every input receives GeneRax DL/DTL and aioi DL/DTL/DTLX, with both LG+G4+I and
WAG: 40 primary rows. The synthetic tree is deterministic balanced, its initial
tree is the generating tree, and its AA simulation seed is2026102305. It is a
scale fixture, not another Fig.5 random-start accuracy replicate.

The [protocol](../../docs/validation/large-aa-full-20261023-protocol.json) and
separate amendments retain scheduler changes and unstarted cancelled requests.
Raw frozen sources, inputs, commands and output inventories are retained in
`benchmarks/results/large-aa-full-20261023/` in the data checkout and on NIG.
The baseline is main2814e62/0.1.6-dev; its source archive is immutable.
Reference-enabled GNU Release CTest passes67/67 before baseline inference.
An instrumented canary and a shared-Mac supplement are separate from the
uninstrumented primary measurements. Statuses and limits must be read from the
actual receipts; registered rows alone are not completed analyses.

On2026-10-26 the user stopped the remaining frozen LG1000 DTLX run and
authorized proceeding: old39/40 and experimental new40/40 are normally complete
and independently audited;23/24 native pairs match exactly. The cancelled case
has no final science or verified final equivalence. The
[explicit gate amendment](../../docs/validation/large-aa-user-cancellation-20261026.json)
preserves every attempt and the unchanged v4 completed-subset comparison.

`delivery.py` runs the current CMake/CTest release, strict Linux sanitizer and
SIMD-OFF contracts against a frozen integration source. Give each phase a new
output directory and explicit dependency source/version. Reference tests use
the invoking development Python. Run inference timing and its independent audit
after builds/tests finish; a passing historical experiment is not evidence for
a different integrated product source.

`oracles.py` packages the existing independent DendroPy RF, SciPy JC/AA pruning,
Gamma/I and FASTA validators. Its functions preserve the original mathematics;
the round2 audit imports this versioned module instead of untracked development
helpers. These use the development reference environment, never the native build.

From a data checkout containing the verified frozen inputs, run the explicit
suite and binary; use fresh output/cache directories:

```sh
python3 benchmarks/generax/fair_compare.py \
  --suite benchmarks/generax/fair_large_aa_full_20261023_suite.json \
  --aioi /absolute/path/to/measured/aioi \
  --generax /absolute/path/to/audited/generax \
  --directory NEW_COMPARISON --cache NEW_CACHE --no-import
```

The development harness supports these explicitly registered AA models and
Linux GNU-time/ELF fingerprints as well as the original Mac collector. Defaults
remain DNA JC. A suite can specify a large `aioi_max_rounds`; exit6 stays partial.
There is no native time-limit flag in this suite. The external process/scheduler
safety ceilings remain explicit, and success requires normal termination.
Distributed or shared-host timings are descriptive; optimization claims require
separate alternating paired runs, equivalent outputs and a recorded environment.

The generator target is development-only, behind `AIOI_BUILD_BENCHMARKS=ON`.
It uses the established native empirical-AA CTMC simulation and refuses to
overwrite an alignment. To regenerate the synthetic input in a new directory:

```sh
build/aioi_timing_benchmark generate 16 1000 100 balanced JC 1 on 2026102305 NEW_DATA
mv NEW_DATA/alignment.fasta NEW_DATA/generation-dna.fasta
build/aioi_aa_fixture_generator NEW_DATA 256 2026102305
cp NEW_DATA/gene.nwk NEW_DATA/initial.nwk
cp NEW_DATA/gene.nwk NEW_DATA/truth.nwk
```

Compare bytes with the recorded input-role hashes before reusing an execution.
Generation does not implement a DTL/DTLX simulation, and its recovery results
must not be pooled with biological Fig.5 families as independent replication.

`generax_newick_adapter: safe-unquote-v1` removes only redundant quotes from
safe labels for GeneRax2.1.3, after exact parsed-tree equality. Native source trees
are retained; actual derived bytes, original hashes and adapter code enter the
external key/inventory. This corrects a verified parser incompatibility, with
all earlier failed attempts retained separately.
