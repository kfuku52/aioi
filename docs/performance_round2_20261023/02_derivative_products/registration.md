# P02: category/eigenvalue derivative products — registration

Registered before building or timing on 2026-10-23. Frozen baseline is
`benchmarks/results/performance-round2-20261023/baseline-source`; its manifest is
`benchmarks/results/performance-round2-20261023/source-manifest.json`.

Change only `EdgeLikelihood::derivatives`: calculate
`eigenvalues[k]*rates[cat]` once per invocation/category/eigenvalue, outside the
pattern loop. Store products in an appended region of the existing decay vector,
retaining one allocation. Keep `exp(eigenvalue*length*rate)`, `v*lambda*lambda`,
all sums, fallback and validation unchanged. Do not persist a cache across calls:
public model vectors may be mutated directly. Extra scalar storage and its
initialization may regress tiny cells and will be measured.

Fixed deterministic alignment seed 0x02D371A; eight taxa, balanced rooted tree,
finite positive lengths including zero trial edges. Timing cells:

| cell | model | requested sites | trial length | cache | repeats per process |
| --- | --- | ---: | ---: | --- | ---: |
| dna_tiny | JC | 4 | .17 | yes | 200000 |
| dna_many | GTR+G4+I | 512 | .17 | yes | 3000 |
| aa_many | LG+G4+I | 512 | .17 | yes | 1000 |
| dna_uncached | GTR+G4+I | 512 | .17 | no | 1500 |
| dna_zero | GTR+G4+I | 512 | 0 | yes | 1000 |
| aa_zero | LG+G4+I | 128 | 0 | yes | 250 |

Setup (alignment/model/profile) and derivative kernel time are reported separately;
process wall/CPU and peak RSS include setup. Each cell gets one untimed warmup per
variant and seven measured alternating baseline/candidate pairs, fixed calls.
All process output, return status, commands and source/binary hashes are recorded.
The fixed baseline and candidate bodies are extracted into free functions with
identical member aliases and compiler flags; the baseline is checked bit-exactly
against the library's actual method. A promising first pass requires production
translation-unit confirmation and a second independent series before adoption.

Equivalence before timing: bit-exact likelihood/gradient/Hessian for DNA and AA,
JC/HKY/GTR and LG/WAG, G4/G8/G16 and invariant mixtures, cached/uncached,
zero/denormal/1e-12/.01/.17/10 lengths, arbitrary >20-state public models and many
categories; direct eigenvalue/rate mutation after an earlier call; zero category
weights; deliberate tiny/zero probability fallback and nonfinite center paths;
invalid negative/NaN/infinite length exceptions and codes; allocation count and
allocation-failure recovery. Failed checks prevent timing/adoption.

Gate fixed by common protocol: >=5% median paired affected-path wall reduction
with no >3% median regression on representative affected cells; no allocation
reduction is claimed. Tiny/noisy wins are insufficient. Preserve all failures and
missing cells in denominators. Shared Apple M2 Max host and unrelated OS work are
limitations. No whole-inference or five-method claim at first pass.

## Pre-measurement amendment: actual production translation unit

Before any build/test/timing, strengthen timing to use two separate executables:
baseline links the frozen archive; candidate first compiles the complete isolated
patched `likelihood.cpp`, so its definitions satisfy the archive without selecting
the original likelihood object. Both drivers time the same adapter calling actual
`EdgeLikelihood::derivatives`. Extracted identical-signature baseline/candidate
bodies remain as extra bit-equivalence checks in both executables. This replaces
the extracted-only first-pass measurement and removes that representation limit.
All workloads, fixed repeats, equivalence rules and gates are unchanged.

## Pre-timing amendment: actual returned-bit and exception transcripts

Two extracted-helper verification attempts failed before any timing. Instrumented
attempt 02 identifies actual frozen baseline versus extracted candidate, LG,
uncached/full preparation, fraction 0, denormal edge gradient, differing by 8 ULP.
Actual versus extracted baseline passes to that point; the actual candidate full
translation unit had not yet been built, so this cannot decide its correctness.
Failed binaries, commands, harnesses and logs remain under `failures/attempt01` and
`attempt02` in the result directory.

Replace extracted candidate as the equivalence authority with complete ordered
actual-method transcripts from separate baseline/candidate executables. Record
all three returned double bit patterns, length bits, case identity, and exception
code/message for the same registered cases. Require byte identity of the entire
transcript before timing; preserve a first-difference record if it fails. Retain
allocation counts and failure recovery. All numerical identity thresholds,
workloads and performance gates remain unchanged. Extracted helpers no longer
veto an otherwise exact actual-method result through a translation-unit artifact.
