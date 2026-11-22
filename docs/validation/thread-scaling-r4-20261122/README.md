# Within-family CPU thread scaling for FreeRate inference

On 2026-11-22 the production CLI at `6c7b5bf6` accepted a single compute
thread. A valid R4 infer command with `--threads 2` exited 3. Source inspection
found the progress writer thread and the explicit BEAGLE CPU single-thread
flag. This study measures a macOS research binary which accepts 1, 2, 4 or 8
workers. Production inference and the public CLI are unchanged by the study.

## What ran in parallel

For a native FreeRate family with at least 1,000 gene tips and a traversal
of at least 256 nodes, the prototype groups dirty nodes by the height of their
dirty dependencies. Within a level, up to the requested number of lanes write
disjoint numerical rows. A barrier precedes the next level. Matrix preparation,
dependency tokens, pattern-equivalence maps and counters are serialized. Every
worker uses the original row kernel. The root uses the original pattern order,
and all lanes share the existing partial-likelihood slabs. Short branch-edit
paths and memory-budgeted runs follow the serial path. The model optimizer,
DTL likelihood, root scans, candidate enumeration and final verifier retain
their original execution order. The patch uses Apple's libdispatch.

[Experimental patch](native-levels.patch) ·
[Inference benchmark](../../../benchmarks/cpu_budget_r4/thread_scaling.py) ·
[Fixed-tree benchmark](../../../benchmarks/cpu_budget_r4/thread_kernel.cpp) ·
[Measurements and numerical comparisons](measurements.json.gz)

## Matched-work inference

The inputs use the registered single-family generator, seed 422, DTL, all-root
search, root support off, 768 DNA or 256 protein columns. Runs use a Release
build with Apple Clang 21.0.0 on an M2 Max with 8 performance and 4 efficiency
cores and 64 GiB of RAM. Timed inference runs and the final fixed-tree series each ran one process at a time. Other jobs shared
the host. Row-level timestamps, load averages, executable and input hashes,
commands and the 600-second per-process wall ceiling are in the measurements.
Process CPU includes all worker threads, verification and output. Speedup is
the single-worker wall time divided by the comparison wall time. Efficiency
is speedup divided by the requested number of workers.

At **250 species / 1,000 gene tips**, the cutoffs were 51,000 evaluations on DNA
and 46,000 on protein, reaching initial model fitting in both cases. Six
preliminary 1,000-tip runs checked stock, serial prototype and four-worker
outputs before the registered trials. Each table entry is a median of three
fresh processes per width, with the order varied across repetitions and
reversed between models. The baseline for speedup is the one-worker prototype.
A separate stock run per model checked for numerical drift. The three
four-worker DNA wall times ranged from 6.24 to 8.23 s on the shared host.

| Model | Workers | Wall s | CPU s | Speedup | Efficiency | Model fit wall s |
|---|---|---|---|---|---|---|
| GTR+R4 | 1 | 11.89 | 11.64 | 1.00 | 100% | 8.28 |
| GTR+R4 | 2 | 8.28 | 11.87 | 1.44 | 72% | 4.70 |
| GTR+R4 | 4 | 7.00 | 12.87 | 1.70 | 42% | 3.45 |
| GTR+R4 | 8 | 7.04 | 16.72 | 1.69 | 21% | 3.42 |
| LG+R4 | 1 | 20.20 | 19.83 | 1.00 | 100% | 11.29 |
| LG+R4 | 2 | 15.92 | 19.80 | 1.27 | 63% | 7.14 |
| LG+R4 | 4 | 14.54 | 20.68 | 1.39 | 35% | 5.64 |
| LG+R4 | 8 | 14.28 | 22.75 | 1.41 | 18% | 5.49 |

At **1,000 species / 10,000 gene tips** the caps were 544,616 and 504,122
evaluations, respectively. Previous traces placed the end of the first branch
sweeps at evaluations 544,520 and 504,090. Each fit therefore includes
initialization, the ordinary branch sweeps, a prefix of model trials,
independent final rescoring, parameter diagnostics and output. Each model/arm
has one observation. The reference here is the stock executable. Protein used
the reverse arm order. Phase timings are inclusive wall seconds.

| Model | Workers | Wall s | CPU s | Peak GiB | Model fit s | Branch s | Verification s | Speedup |
|---|---|---|---|---|---|---|---|---|
| GTR+R4 | 1 | 82.87 | 82.77 | 5.74 | 27.00 | 37.13 | 14.67 | 1.00 |
| GTR+R4 | 4 | 68.30 | 89.17 | 5.85 | 9.65 | 38.98 | 15.62 | 1.21 |
| LG+R4 | 1 | 163.93 | 162.48 | 7.99 | 34.20 | 108.23 | 16.89 | 1.00 |
| LG+R4 | 4 | 149.55 | 169.99 | 7.30 | 17.06 | 110.24 | 17.99 | 1.10 |

All 34 fixed-work fits (4 small controls, 26 medium, 4 target) returned a
verified partial under the same evaluation limit. Both 128-tip DNA controls
charged 399 of 400 evaluations because a branch proposal reserves a verification.
Every tree and search trace file was
byte-identical to the corresponding stock output. The score components, model
parameters, substitution matrix, search counters, stage records and saved
reconciliation state also matched exactly. The 128-tip controls scheduled zero
parallel levels at eight requested workers. The study did not measure time to
a converged topology.

With four workers on the 10,000-tip families, model fitting sped up 2.80× on
DNA and 2.00× on protein. Overall parallel efficiency was 30% and 27%.
Of the 110.24 s spent optimizing protein branch lengths with four workers,
94.59 s was spent rescoring individual branch updates. Those updates typically
invalidate a short path to the root. The next candidate is site-pattern
parallelism *within each rescore*, with the same site summation and branch
acceptance order. The same subphase took 23.90 of 38.98 s on DNA.

## Same total CPU allowance

These eight additional 1,000-tip fits had a shared 20-second process CPU search
allowance, generous evaluation ceilings, and ordinary final verification
outside the search budget. Each width was run twice in opposite orders. All
returned verified partials, with zero failed, missing or timed-out rows. The
objective is the fitted joint sequence and DTL log likelihood. Compare scores
within a model. Fixed CPU time can produce different amounts of search work.

| Model | Workers | Median wall s | Median whole CPU s | Evaluations | Verified joint log L range |
|---|---|---|---|---|---|
| GTR+R4 | 1 | 20.68 | 20.31 | 51,331–51,336 | -524,647.752 to -524,647.529 |
| GTR+R4 | 4 | 9.58 | 20.32 | 51,238–51,269 | -524,651.926 to -524,648.544 |
| LG+R4 | 1 | 20.88 | 20.47 | 46,008–46,008 | -296,042.034 to -296,042.034 |
| LG+R4 | 4 | 14.46 | 20.47 | 45,996–45,996 | -296,045.317 to -296,045.317 |

Four workers shortened median wall time in both models. Both four-worker
runs per model returned lower joint log likelihoods than either one-worker
run at the same search CPU allowance.

## Six fixed-tree model updates

The kernel benchmark warmed the native sequence workspace once per process and
then changed one of the four relative rates at six fixed points. The reported
CPU and wall intervals cover the six model installations and tree evaluations.
Input parsing, the warmup and a fresh BEAGLE check of the final score fall
outside the timer. All six native scores matched stock exactly at every width and in
every repetition. Of the 78 final independent checks, 65 passed and 13 failed.
The largest fixture uses the same 10,000-tip balanced
topology as the inference benchmark. At 1,000 tips, both the balanced tree and two joined ladders of 500 leaves
use the same alignment, coefficients and branch lengths. Most internal
levels of the two-ladder trees have just two independent nodes. Medians use three
fresh processes per width and model, plus separate stock controls.

| Tips | Tree | Model | Workers | Wall s | CPU s | Speedup | Efficiency / status |
|---|---|---|---|---|---|---|---|
| 10000 | balanced | GTR+R4 | all | — | — | — | 13/13 verification failures |
| 10000 | balanced | LG+R4 | 1 | 5.314 | 5.309 | 1.00 | 100% |
| 10000 | balanced | LG+R4 | 2 | 2.929 | 5.416 | 1.81 | 91% |
| 10000 | balanced | LG+R4 | 4 | 1.712 | 5.507 | 3.10 | 78% |
| 10000 | balanced | LG+R4 | 8 | 1.277 | 5.847 | 4.16 | 52% |
| 1000 | balanced | GTR+R4 | 1 | 0.152 | 0.152 | 1.00 | 100% |
| 1000 | balanced | GTR+R4 | 2 | 0.080 | 0.156 | 1.89 | 94% |
| 1000 | balanced | GTR+R4 | 4 | 0.044 | 0.159 | 3.47 | 87% |
| 1000 | balanced | GTR+R4 | 8 | 0.029 | 0.164 | 5.15 | 64% |
| 1000 | balanced | LG+R4 | 1 | 0.500 | 0.500 | 1.00 | 100% |
| 1000 | balanced | LG+R4 | 2 | 0.277 | 0.508 | 1.80 | 90% |
| 1000 | balanced | LG+R4 | 4 | 0.163 | 0.514 | 3.06 | 77% |
| 1000 | balanced | LG+R4 | 8 | 0.123 | 0.542 | 4.08 | 51% |
| 1000 | two-ladders | GTR+R4 | 1 | 0.276 | 0.276 | 1.00 | 100% |
| 1000 | two-ladders | GTR+R4 | 2 | 0.165 | 0.302 | 1.67 | 83% |
| 1000 | two-ladders | GTR+R4 | 4 | 0.164 | 0.304 | 1.68 | 42% |
| 1000 | two-ladders | GTR+R4 | 8 | 0.162 | 0.306 | 1.71 | 21% |
| 1000 | two-ladders | LG+R4 | 1 | 1.254 | 1.253 | 1.00 | 100% |
| 1000 | two-ladders | LG+R4 | 2 | 0.673 | 1.267 | 1.86 | 93% |
| 1000 | two-ladders | LG+R4 | 4 | 0.669 | 1.275 | 1.88 | 47% |
| 1000 | two-ladders | LG+R4 | 8 | 0.666 | 1.277 | 1.88 | 24% |

Tree shape changes the useful worker count. Holding the 1,000-tip alignment
and model parameters fixed, four workers sped up these six updates 3.47×
(DNA) and 3.06× (protein) on the balanced tree. On the joined ladders the
respective speedups were 1.68× and 1.88×, close to those with two workers.
At 10,000 balanced tips, the verified protein kernel reached 3.10× with four
workers and 4.16× with eight. Its whole-fit speedup at four was 1.10×.

All 13 verification failures came from the balanced 10,000-tip DNA fixture,
including its unmodified stock control. At the sixth fixed rate vector, the
native log likelihood was −5,288,301.1018741513 and full BEAGLE returned
−5,288,301.1018740013. The absolute difference of 1.49943 × 10⁻⁷ exceeded
the existing 10⁻⁷ threshold. A fresh native workspace and the independent
scalar reference both reproduced the first value. BEAGLE with 32 patterns
per block reproduced the second. Stock `infer` also exited 4 with those
fixed coefficients, fixed root, no reconciliation and one allowed evaluation.
This localizes the discrepancy to the numerical backends on that model state.
Timings for those 13 observations are excluded from fixed-tree speedups.
The measurement archive contains the failing observations and CLI command.
The fixed-tree driver returns a failure status when a verification fails.

The full inference and the fixed-tree results answer different deployment
questions. The former includes branch edits, DTL and independent verification.
The latter isolates repeated substitution-model likelihoods on a fixed tree.
Additional site-level work sharing would also have to respect within-subtree
pattern representatives, the global reduction order, the existing memory
planner and one shared thread budget. The crossover for other machines,
sequence lengths and empirical gene trees remains to be measured.

## Reproduction

In a scratch copy of commit `6c7b5bf6`, build a stock Release executable.
Apply the supplied patch in a second scratch copy and build with the same
compiler, dependencies and Release flags. The prototype requires macOS
libdispatch. From the worktree containing this study, run:

```sh
python3 benchmarks/cpu_budget_r4/thread_scaling.py --stock "$stock_build/aioi" \
  --prototype "$probe_build/aioi" --directory "$results/inference" \
  --tiers small target medium cpu
```

For the fixed-tree trials compile `benchmarks/cpu_budget_r4/thread_kernel.cpp`
against each corresponding header tree and build. For example, for the stock
binary:

```sh
c++ -std=c++20 -O3 -DNDEBUG -I"$stock_src/include" benchmarks/cpu_budget_r4/thread_kernel.cpp \
  "$stock_build/libaioi_core.a" -L"$stock_build/lib" -lhmsbeagle \
  -Wl,-rpath,"$stock_build/lib" -o "$results/kernel-stock"
```

Repeat with the probe include directory, library and output name, then run:

```sh
python3 benchmarks/cpu_budget_r4/thread_scaling.py --stock "$stock_build/aioi" \
  --prototype "$probe_build/aioi" --directory "$results/kernel" --tiers \
  --kernels "$results/kernel-stock" "$results/kernel-probe"
```

A separate ThreadSanitizer build exercised the parallel row path at 1,000
tips under DTL for each model with two and eight workers. All four runs
returned verified partials and reported no race. The prototype passed all
10 selected Release CTests covering native likelihood workspaces, edge and
candidate updates, recovery, site compression and CPU budgets. Test names
and output are in the measurement archive.

The standing five-method control uses its registered single worker and nominal
SPR radius 5. Its smaller families check the serial inference path. The
dedicated R4 runs exercise the parallel path. [Standing verification](standing.json)
