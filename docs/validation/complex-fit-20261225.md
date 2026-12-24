# Compact FreeRate fitting · 2026-12-25 JST

[Trial patch](../../benchmarks/streamed_spr/complex_fit.patch) for aioi 0.1.61-dev
`2db9fa93` with the `df48b72c` fixtures. AIOI_SPEC 0.3.0 RQ-08–10, §§12–13.
Repeated fit CPU time fell 36.8–47.4% for protein and 14.5–15.0% for DNA.
Whole-search wall results varied with host load.

## Where the time went

`native_prepare` sums overlapping worker time. The fit charges `native_matrices`
once per edge per score. Separate scratch counters measured actual transition
cache misses and child projections across four categories on the first
narrow R4 start with the supplied lengths. Single-column copies count as projections.

| Input | Matrix fills, base → patch | Child projections, base → patch |
|---|---:|---:|
| mosaic-aa | 153,050 → 76,532 | 24,449,224 → 12,176,364 |
| skew-aa | 152,614 → 152,614 | 24,279,720 → 13,778,248 |
| mosaic-dna | 153,050 → 153,050 | 14,116,736 → 13,688,208 |
| skew-dna | 152,614 → 152,614 | 14,389,696 → 13,946,792 |

Large parallel Apple fits project distinct child classes in groups of two LG
or four GTR rows. Each worker reuses its own scratch under the existing 2 MiB
row bound. LG keeps 16 rounded products then four fused terms. Single residues
select a column and ambiguous masks keep the full reduction. The Linux x86 AVX
trial also extends LG class reuse and column selection.

Above the Apple LG gradient batching limit, eight workers can use the existing
balanced subtree split. Each category pair joins at a latch. Mosaic then
avoids duplicating transitions across bands. Skew retains both bands.
Serial scoring, zero rates, log-space fallbacks, pattern order and the
optimizer are unchanged. Widening spectral sums from 4 to 20 columns gave mixed
results and was dropped.

## Ordinary inference

Shared macOS 27.0.1 arm64, AppleClang 21, eight threads. Each [fixture](complex-inputs-20261225.md)
has 10,000 genes, 1,000 species and 1,536 DNA or 768 AA sites. Archive SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Use a fresh output directory with `dna` and `GTR+R4` or `aa` and `LG+R4`.

```sh
"$bin" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$type" --model "$model" --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 655360 --max-rounds 100000 --max-wall-seconds 1300 \
  --profile-timing "$out/timing.json" --prefix "$out/aioi" \
  --progress-log "$out/progress.jsonl" --progress-interval 10 --freerate-scale-step off
```

Base → patch, one run per build and input. Fit phases are inclusive and may overlap.
Wall seconds, CPU seconds and peak RSS cover the whole process. Tests, builds
and searches overlapped. These timings do not establish overall speedup.

| Input | Fit s | Change | Gradient s | Line search s | Scalar s | Wall s | CPU s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mosaic-aa | 561.7 → 293.6 | -47.7% | 328.9 → 201.6 | 162.7 → 69.1 | 69.0 → 20.7 | 908.9 → 775.3 | 1622.0 → 1071.0 | 5432 → 4966 |
| skew-aa | 236.4 → 160.0 | -32.3% | 163.1 → 108.1 | 44.0 → 31.0 | 25.7 → 20.0 | 548.0 → 464.1 | 1414.1 → 1034.3 | 5565 → 5567 |
| mosaic-dna | 28.8 → 50.7 | +76.1% | 19.5 → 35.1 | 3.6 → 4.9 | 6.3 → 10.6 | 91.0 → 285.7 | 232.0 → 258.2 | 3461 → 2983 |
| skew-dna | 59.5 → 37.0 | -37.9% | 41.0 → 19.9 | 9.0 → 6.6 | 15.4 → 16.1 | 166.3 → 205.5 | 297.8 → 268.2 | 3307 → 2791 |

Mosaic DNA slowed even in unchanged branch sweeps (46.6 → 191.0 s).
CPU in the fit interval fell. This interval spans the last SPR update to
the initial fit update and includes intervening probes. Native time sums
`native_prepare` across workers. Matrix and partial counts are whole-run
logical counters. The paired counts and final joint scores matched.

| Input | Fit interval CPU s | Native s | Matrices | Partials | Joint log likelihood |
|---|---:|---:|---:|---:|---:|
| mosaic-aa | 1227.1 → 617.8 | 3754.9 → 1936.1 | 14,532,833 | 15,046,103 | -4297652.14146300 |
| skew-aa | 979.7 → 619.0 | 1666.0 → 1075.9 | 12,373,112 | 12,943,780 | -4234784.37415248 |
| mosaic-dna | 130.6 → 114.4 | 177.9 → 319.9 | 27,330,049 | 27,820,883 | -4985473.96763016 |
| skew-dna | 165.7 → 130.4 | 308.2 → 259.7 | 31,069,478 | 31,608,250 | -4926210.94936880 |

All eight runs stopped at 655,360 evaluations (exit 6), before the 1,300 s
and 100,000-round limits. These are partial searches. All four pairs matched
bytewise on trees with lengths and ordered traces. The parsed reports
agreed on fitted models, scores, verification differences and budgets. Only
arguments, elapsed times and RSS were excluded. All timing
call counts and work counters agreed. Each run emitted the same 1,005
advisories, including 1,000 species-specific complete-detection warnings.

## Fixed-tree repeats

A scratch C++ driver timed `ParameterEstimator::fit_sequence(tree,score,used,limit,true)`
on `start.nwk` with the initial CLI sequence score, default parameters, shared
native root, pattern classes and eight workers. The limits of 18 AA or 62 DNA
evaluations include setup, start screening, gradients and line search.
After one warmup per build, AA ran ABBA and DNA BAAB in sequential fresh
processes, A denoting base. Values are two-call means around the fit and
maximum process RSS. All six calls per input matched on score, parameters,
workers and evaluation stop.

| Input | Wall s | Change | CPU s | Change | Peak MiB |
|---|---:|---:|---:|---:|---:|
| mosaic-aa | 13.45 → 6.82 | -49.3% | 26.60 → 14.00 | -47.4% | 207 → 214 |
| skew-aa | 8.40 → 5.79 | -31.0% | 26.27 → 16.60 | -36.8% | 208 → 211 |
| mosaic-dna | 5.35 → 4.69 | -12.4% | 6.06 → 5.15 | -15.0% | 397 → 398 |
| skew-dna | 4.51 → 4.17 | -7.6% | 6.12 → 5.23 | -14.5% | 400 → 402 |

## Verification

`patch -p1 -F0` reproduced both tested files. CMake 3.31.8 used Release,
`BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF` and `AIOI_BEAGLE_SOURCE_DIR`
at `615c85312953c7febffc0d79b213d060e5302412`. Both builds passed 86/86
native tests with `cmake --build "$build" --parallel 4` and
`ctest --test-dir "$build" --output-on-failure`. No new compiler warnings.
The regression compares one, three and eight workers on varied edges and gaps.
Five workspace and recovery tests passed with ASan and UBSan. Separate
Release and sanitized kernel checks each matched 3,541,936 scalar outputs
bitwise. Both likelihood sources cross-compiled for macOS x86-64. Linux
execution, integration and the five-method comparison are separate work.
