# Reusing sequence scores within one unrestricted SPR round

26 December 2026 JST · supplied snapshot `9ca24a28` · aioi 0.1.62-dev · M4/M6
· [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§8.2–8.4, 12–13, 15
· RQ-04–06, 08–12, 16–18, 20

**Keep both logical passes.** The [standalone patch](../../benchmarks/streamed_spr/spr_round_replay.patch)
avoided 415 of 419 repeated sequence filter calls on a complete fixed-parameter
4,096-tip replay. All 135,668,451 evaluations remained charged. Across three
trials the median paired changes were **42.45% less wall time**, **48.15%
less CPU** and **16.81% higher peak RSS**. The LG refit prevents assuming a hit on
the historical replay. These controls give no Linux or end-to-end ML estimate.

## What actually repeats

I verified the [input archive](handoff-linux-20261225.md#builds-and-reproduction),
hour plan and both `natfit` payloads against SHA-256, then checked 30 inputs,
20 result files and stdout against each run JSON. The [historical builds](handoff-endpoints-20261226.md)
used `0e412dae`. All 16 production file hashes in the Linux receipt matched
this snapshot. Spans run from the first to the last observation in each
phase at roughly 10 s intervals. They exclude unsampled tails.

| Job and final main round | SPR positions | Rescore positions | Scan / rescore span s | Sequence log L at start → after parameters → after branches |
|---|---:|---:|---:|---|
| 137205737.1 DNA 4 | 399,526,802 | 399,546,798 | 670.014 / 680.014 | −6623093.918610299 → −6623093.918610299 → −6623093.9182840055 |
| 137205737.2 LG 7 | 399,516,060 | 399,536,056 | 5080.132 / 4850.121 | −4184356.0261260704 → −4184356.0257047494 → −4184356.0251965206 |

In [search_joint](../../src/search/nni.cpp), the const `current` fixes
the root, node order and inherited lengths for both unrestricted cursors.
The extra 19,996 are the NNI prefix, 2 × (10,000 − 2). A radius-four
round can also say `spr_scan`. The totals and `spr-broaden` identify
the wide passes. The initial scan feeds greedy batching and shortlist
refinement. After a small continuous gain on the separate incumbent
`result.tree`, the search resets its best candidate and rebuilds the
heaps. Materialized proposals replace inherited placements at their old
ordinals and can have different roots or lengths. The batch and exploratory
selection do not repeat. An [early NNI win](spr_revisit-20261223.md)
cannot certify the remaining SPR positions.

Here J = S + R, sequence log likelihood plus log summed reconciliation
with zero prior. The [fitter](../../src/search/parameters.cpp) accepts
D/T/L and η changes only when J rises by more than 10⁻⁸ at fixed S.
R stayed at −24065.002009252643 DNA and −24075.155191961287 LG through
each final refit. Under this code that excludes an accepted reconciliation
change. Sequence trials require strict improvement. Only initial GTR
fitting can reset the scalar comparison baseline. DNA's equal S therefore
supports unchanged parameters despite trial installations. LG gained
0.000421321 before branch updates. Fixed empirical exchangeabilities still
allow FreeRate changes. The logs lack per-pass matrix bits and heap cutoffs.

[Boundary and main searches](../../src/cli/analysis.cpp) use separate
calls with different η controls. A positive restart resets rates and η
and can change the starting tree. No cache survives the round.

## Dispatch and proof

Both endpoints have complete detection, T = L = 0 and positive η. On
these states the optimized triangular backend admits the [lossless screen](sequence-only-spr-ranks-20261220.md). The patch requires the existing
`check_sequence` path, including compact unrestricted ranking, an R4 batch
covering all patterns, candidate refinements and no explicit memory plan,
parallel reconciliation stream or graft scorer. At 10,000 tips and
eight workers this admits GTR+R4 and LG+R4, the latter requiring at
least 128 patterns. Root η profiling permits this path while excluding
the large joint screen. The positive-loss clade path is separate.
The first panel has up to 160,000 positions. Finite cutoffs on all three
heaps allow 480,000 at 8,192 or more tips and eight or more workers.

1. Capture only the sequence filter output in the first pass. Require the
   same immutable tree and patterns, worker count, round-to-nearest, states,
   FreeRate flag and byte-identical frequencies, Q, rates, weights, eigensystem
   and empirical exchangeabilities. Match the absolute SPR ordinal and panel
   length on the deterministic unrestricted stream. A shorter final panel is scored afresh.
2. Keep each surviving midpoint as an offset and double. For each rejection
   the existing bound proved S below its finite floor. Store the highest such
   floor per panel. Recompute reconciliation and floors on replay. A proven
   zero can use the sequence cutoff minus 10⁻⁵. For finite R, screening
   requires R below its heap cutoff by more than 10⁻⁶. The floor protects
   both the joint and sequence cutoffs with a 10⁻⁵ margin. Every omitted position must still have a finite
   floor at least as high as the saved maximum. This implies the original
   bound still suffices. A newly protected omission or a lower floor forces
   a fresh filter for the entire panel. Mixed floors can cause conservative
   misses. An old survivor can get extra work under tighter cutoffs.
3. Replay through the original readout. Fitted trees still use their own
   full evaluation. Ordinary contender checks, objective, stable ties,
   incumbent retention, rescue, final verification and logical debits stay
   in place. Extra loops poll deadlines every 1,024 positions. No scoring
   kernel changes. Panel headers and records are limited to 32 MiB plus
   vector slack, model copy and allocator overhead. Nonfinite survivors,
   exhausted capacity or a failed optional allocation leave fresh scoring
   available. Recording costs time and memory even on a later model miss.

## Matched native trial

A is the clean snapshot. B applies only this patch. Each process used a
fresh directory on shared macOS 27.3.1 arm64, AppleClang 21.0.0 Release,
CMake 3.31.8, CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`,
eight requested and observed SPR workers, no affinity and no explicit
memory or clock limit. Python 3.12.16 measured monotonic wall from launch
through `wait4`, child user plus system CPU and peak RSS in MiB from
Darwin bytes. Setup and exit are included. Midpoint time is inclusive.

A deterministic GTR+R4 family with 512 species, eight copies each and
96 distinct patterns reached a stall after a preliminary NNI search.
This isolates real unrestricted replay with branch optimization, fixed
root, D = 0.8 and T = L = η = 0. Both scans used 8,188 NNI positions and
66,945,024 SPR positions. No forced stall, changed dispatch threshold or
shortened neighborhood was needed. The full limit was 300,000,000
evaluations and one round. The AB warm-up overlapped development work
and is excluded from all ratios. Measured pairs ran serially.

| Pair | Wall s A / B | CPU s A / B | Peak MiB A / B | Midpoint s A / B |
|---|---:|---:|---:|---:|
| Warm AB | 226.66 / 166.03 | 309.02 / 168.36 | 355.97 / 351.34 | 169.47 / 111.22 |
| 1 BA | 151.88 / 91.63 | 323.46 / 166.79 | 364.19 / 381.92 | 126.11 / 61.20 |
| 2 AB | 129.28 / 61.48 | 322.02 / 166.96 | 394.56 / 460.91 | 111.94 / 46.02 |
| 3 BA | 137.52 / 79.15 | 307.49 / 181.93 | 355.64 / 467.39 | 113.71 / 55.05 |
| Cap AB | 57.07 / 59.68 | 155.20 / 149.81 | 454.55 / 453.78 | 52.70 / 54.71 |
| Paired reduction | 42.45% | 48.15% | -16.81% | 51.59% |

Paired reduction is 100 × (1 − median B/A) over the three measured
full pairs. B won wall and CPU in 3/3. Peak RSS rose in 3/3. Load varied.
The warm candidate used an earlier test source and a byte-identical
`nni.cpp` object. The measured B runs used the clean patch build.

All three measured B peaks first appeared at the post-search
`root_support` checkpoint, even with support disabled. During replay,
the largest sampled RSS was 355.6 MiB for A and 356.8 MiB for B.
At most 448,082 positions escaped rejection across both passes.
Even storing that many 16-byte records plus 419 headers of 40 bytes
would use under 6.86 MiB. Samples can miss transients. The cause of the larger process peaks
remains unresolved.

All eight full invocations returned 0 on `no-improving-tested-move`.
A used 838 midpoint calls and B used 423, with 133,441,966 dominated
positions each. Both arms refined 36 rescue candidates. There were seven
branch updates and zero accepted moves. J was −139297.70293353748,
S was −130731.14818756943 and log summed reconciliation was
−8566.55474596806. The tree with lengths and the ordered trace matched
byte for byte (SHA-256 prefixes `940f759c1574` and `2571053bd101`).

The cap pair stopped 492,345 SPR positions into replay, including a
12,345-position partial panel. Both returned 6 on `max-evaluations`
with exactly 67,544,166 evaluations. B made 420 midpoint calls against
423 for A. B took 2.60 s longer despite using 5.39 s less CPU in this
single cap control. The short replay saved only three filter calls. Across the five pairs there were eight full and two
planned partial returns, zero failures, timeouts or missing results.
Each pair matched scores, model, Q, reconciliation state, search, budget
stages, diagnostics, warnings, trace and tree. Final reconciliation
differences were zero and stdout matched the saved run in all ten cases.
The 516 warnings per invocation include 512 species detection notices,
one complete-detection assumption and three search or output limitations.

## Additional checks

* A scratch C++ audit used the verified 10,000-tip endpoint Newicks,
  their original X1 alignments, mappings and species trees, and final
  reported model values. It used two independent eight-worker
  `SprSequenceLikelihood` instances per case. For each, walk 160,000
  unrestricted positions without a floor, then 480,000. Score R with
  `LosslessSprScore` at the reported D and η. Maintain heaps of sizes
  8/4/4 on midpoint scores. For the second panel use fourth-best S
  minus 10⁻⁵ for zero support, protecting **all** finite R. Restore the
  first pass into a separate buffer and compare every optional value,
  including survivor bits, against fresh filtering. A one-ULP change
  to the first rate missed in both cases.
* DNA and LG each matched 640,000/640,000 decisions. All 160,000 seed
  scores survived per case, followed by 470 DNA and 228 LG. There were
  468 and 228 finite R values in the second panels. These fixed-state
  audits omit the search fitter and ordinary contender rechecks and
  protect more positions than the production joint test. They cannot
  estimate the historical hit rate. The first timing wrapper failed
  on a restricted clock query. Both audits completed under `wait4` during other work.
  DNA used 50.63 s wall, 60.07 s CPU and 8.83 GiB peak RSS. LG used
  171.54 s wall, 180.57 s CPU and 9.53 GiB peak RSS.
* Applying `patch -p1 -F0` to clean source produced the intended three
  files without offsets. All 21 preserved bundle hashes matched. Both
  Release builds succeeded with the same 100 compiler warnings, including
  51 signedness conversions and 23 shadowed names. The patched build passed
  all 32 selected native CTests in 116.26 s with zero skips or warnings.
  The regression in `spr_boundary` checks 8,192 real placements against
  unfiltered scores, mixed and newly protected floors, model invalidation,
  memory limits, nonfinite values, interval mismatches and interruption.
* A short scratch ASan/UBSan driver instrumented the replay helper against
  the Release library. In 50,000 generated panels with 12,820,018 positions
  it accepted 42,125 panels. All 5,027,552 omissions on hits were below
  their new floor. No diagnostics. Full sanitizer runs were outside scope.
* For integration, measure actual hit coverage in paired Linux ML runs,
  particularly after LG category changes. Keep the full suite, five-method
  refresh and status update with the parent run. No likelihood formula,
  public format, benchmark scaffolding or production source was changed
  in this snapshot.

## Reproduction

Use two fresh scratch copies A and B of the supplied snapshot. From B,
apply `patch -p1 -F0 < benchmarks/streamed_spr/spr_round_replay.patch`.
For each copy set SRC, BUILD and BG to its source, separate build and
the pinned BEAGLE source. Use the native Release configuration.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
# On B
tests='cpu_budget|memory_budget|streaming_allocation|dtlx_cache|sequence_(branch|transaction|candidate)'
tests="$tests|tree_workspace|parallel_spr|spr_|candidate_|progress_|root_stream|inside_reuse|recipient_nni"
tests="$tests|dtl_graft|rate_reuse|timing_|reconciliation_reuse|analysis_contract|aa_correctness"
tests="$tests|shared_root|parameter_bounds|ml_bounds|terminal_nni"
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure -R "^($tests)"
```

Use absolute paths A and B for the two executables. In an empty scratch
directory, save this block as `trial.py` and run `"$PY" trial.py "$A" "$B"`.
The NNI preparation uses A. SHA-256 prefixes for species, start, mapping
and alignment were `f7f4ec00ab44`, `836c49d1732e`, `ef93195a9f56`
and `0defe17f4412`.

```python
from hashlib import shake_256
from pathlib import Path

def tree(prefix, a, b):
    if b == a+1:
        return prefix+str(a)
    m=(a+b)//2
    e=':0.03' if prefix=='g' else ''
    return '('+tree(prefix,a,m)+e+','+tree(prefix,m,b)+e+')'

Path('species.nwk').write_text(tree('s',0,512)+';\n')
Path('start.nwk').write_text(tree('g',0,4096)+';\n')
Path('dtl.json').write_text('{"duplication":0.8,"transfer":0,"loss":0}\n')
with open('mapping.tsv','w') as m, open('alignment.fa','w') as f:
    print('gene\tspecies',file=m)
    for i in range(4096):
        print(f'g{i}\ts{i//8}',file=m)
        row=['A']*96
        for h in range(12):
            v=shake_256(f'{h}/{i>>h}'.encode()).digest(6)
            for j in range(3):
                k=v[j]%96
                row[k]='ACGT'[('ACGT'.index(row[k])+1+v[j+3]%3)%4]
        print(f'>g{i}', ''.join(row), sep='\n',file=f)

import json, os, subprocess, sys, time

A, B = map(Path,sys.argv[1:])
d = Path.cwd()
def launch(binary, out, tree, moves, cap, rounds):
    out.mkdir()
    args = [binary, 'infer', '--species-tree', d/'species.nwk', '--gene-tree', tree,
            '--mapping', d/'mapping.tsv', '--alignment', d/'alignment.fa',
            '--datatype', 'dna', '--model', 'GTR+R4', '--reconciliation', 'DTLX',
            '--parameter-mode', 'fixed', '--dtl-parameters', d/'dtl.json',
            '--threads', '8', '--seed', '0', '--root-search', 'fixed',
            '--root-support', 'off', '--traceback-mode', 'off', '--topology-moves', moves,
            '--nni-batching', 'off', '--x-rate', 'fixed:0', '--max-evaluations', str(cap),
            '--max-rounds', str(rounds), '--profile-timing', 'timing.json',
            '--prefix', 'aioi', '--progress-log', 'progress.jsonl',
            '--progress-interval', '1', '--branch-optimization', 'on']
    if moves == 'spr':
        args += ['--spr-radius', '0', '--spr-staging', 'off', '--spr-batching', 'off',
                 '--candidate-refinements', '8']
    args += ['--free-rate-rates','0.2,0.6,1.2,2.0','--free-rate-weights','0.25,0.25,0.25,0.25']
    with (out/'stdout').open('w') as stdout, (out/'stderr').open('w') as stderr:
        t = time.monotonic()
        child = subprocess.Popen(args,cwd=out,stdout=stdout,stderr=stderr,
                                 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
        _, status, usage = os.wait4(child.pid,0)
        wall = time.monotonic()-t
        child.returncode = os.waitstatus_to_exitcode(status)
        print(out,child.returncode,wall,usage.ru_utime+usage.ru_stime,usage.ru_maxrss/2**20)
        assert child.returncode == (6 if cap == 67544166 else 0)
    run = json.loads((out/'aioi.run.json').read_text())
    assert run == json.loads((out/'stdout').read_text())
    assert abs(run['final_reconciliation_log_difference']) < 1e-6
    fields = 'scores model search search_budget substitution_Q reconciliation_state parameter_diagnostics warnings'
    return ([run[k] for k in fields.split()],(out/'aioi.gene_tree.nwk').read_bytes(),
            (out/'aioi.search.jsonl').read_bytes())

launch(A,d/'seed',d/'start.nwk','nni',300000000,20)
for i,order in enumerate(('AB','BA','AB','BA','AB')):
    cap = 67544166 if i == 4 else 300000000
    a,b = [launch({'A':A,'B':B}[k],d/f'{i}{k}',d/'seed/aioi.gene_tree.nwk','spr',cap,1)
           for k in order]
    assert a == b
```
