# Reusing unchanged BEAGLE partials in medium DNA SPR

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `145c8c14`
· M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16
· RQ-04–06, 08–12, 16–18, 20

**On a deep 512-tip high-identity fixture, the successor saved 23.1%
wall and 29.4% CPU over integrated medium ranking** by the median of
three paired ratios. It still made all 27,140 ordinary sequence calls.
BEAGLE partial updates fell 55.5% from 1,714,081 to 761,950. The warm
pair took longer on the successor.

**At 600 tips and 1,752 sites**, the corresponding savings were 56.6%
wall and 47.0% CPU, with higher median peak RSS. On the balanced control
the successor saved no partials and took 3.9% longer by paired median.
Every matched search returned the same fitted state, tree and ordered
trace. These are bounded synthetic searches. No timing here estimates a
gain on the real family.

The [standalone patch](../../benchmarks/streamed_spr/sparse_conflict_rescue.patch)
contains both the ranking trial and the new check. Apply it once to
production. SHA-256 is
`7fd992f4f5e577496da9e42f51e74ac39e0a504873c7956b1614889851a2df01`.

## What still calls BEAGLE

The supplied seven-round Linux aggregate for OG35 has no raw tree, masks or
per-call reasons. It reports 600 tips in one species, 1,752 columns, 0.764%
gaps, GTR+R4, ML DTLX, T = η = 0 and 3,455,839 charges across 14 rounds.
Production and the earlier ranking trial agree on the scientific result.
The receipt gives 1,039.86 and 839.69 s wall time. The supplied brief
gives 1,039.85 s for production. Sequence evaluation accounted for 816.83
and 618.02 s. The call counts supplied with that receipt differ by
1,244,028 − 904,746 = 339,282, exactly the number of proved conflicts.
The trial still computed 85,603,465 partials, about 95 per ordinary call.
The trial also recorded 129,390 rank rejections. Branch optimization
took 35.53 s and midpoint scoring took 22.27 s. For OG42 the 45.73 s
is sequence time within 178.62 s wall. These are historical observations on
GCC 13 and Xeon 6966P-C. Neither the [10,000-tip handoff](handoff-linux-20261225.md)
nor its [completed endpoints](handoff-endpoints-20261226.md) measures this
medium-tree path.

I instrumented the integrated ranking trial (M) on **deep** in a separate
scratch build. At entry to `evaluate_placement` I grouped SPR placements
by absent, nonfinite and finite midpoint, then counted proved
conflicts and actual ordinary contender calls. At those calls I also
tested `same_component` and equality to the incumbent sequence score.
The two stages gave the following counts.

| Stage | Absent | Nonfinite / proved | Finite | Ordinary contender | Same zero component | Of those equal to incumbent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Boundary | 0 | 1,900 / 1,900 | 12,256 | 11,110 | 10,857 | 9,271 |
| Main | 0 | 1,900 / 1,900 | 12,246 | 11,095 | 10,842 | 10,413 |

Here the remaining work came from finite contenders. An SPR placement in
the joint recheck band at or above incumbent − 1e-6 gets ordinary
summation, including ties. All 22,205 rechecked SPR sequence scores
were within 5e-9 of the incumbent. Of 21,699 same-component rechecks, 2,015
differed numerically from the incumbent. Substituting the inherited score
can reorder a single-move shortlist. The diagnosis is direct on the
synthetic case and a hypothesis for OG35. The aggregate cannot separate
those calls from unresolved midpoints, NNI, branch checks or model fits.

## Dispatch and correctness

* M integrates [mid_spr_ranking](mid-spr-ranking-20261226.md) on this
  snapshot. Three hunks needed reconciliation with
  [late LG](late-lg-clades-adoption-20261226.md). The cut and target
  exclusions for protected large LG edges still apply. Medium positive
  stems may use identity targets and medium identity stems may use safe
  positive targets. Two identities keep the floor open. The suppressed
  sibling must pass the projection check unless both fused lengths are
  zero. Production already pads the remaining penalty array for both
  focused alphabets. The inherited guard, ranking and tests are present
  in R.
* For unbatched DNA, the conflict check requires a binary tree with
  400–999 tips, full-pattern adaptive FreeRate R4, eight requested
  SPR workers and a finite incumbent. It covers negative-infinity
  midpoints in local and broad scans. MAD rooting, local MSC, an
  explicit memory plan or a CPU limit disable this path.
  A zero stem joined to a zero target forces one state along the
  connected identity paths in every category. Intersect the masks of
  descendants reachable from the cut by zero edges with those of the
  separate zero component at the target. An empty intersection at a
  positive-weight pattern excludes all states. Suppression preserves
  remaining zero paths. The original sibling can lengthen before
  bisection, so the test excludes it. A positive length, however small,
  never proves this contradiction. Inconclusive masks, allocation
  refusal and the 64 MiB mask bound retain ordinary scoring.
* Guarded unrestricted first rankings require refinements, a funded
  compact scan, a sequence batch and eligible graft scores without the
  separate parallel cursor. They cover single DNA at η = 0 and grouped
  LG at η > 0. The original projection, floating-point and per-cut
  residual safeguards, three ranked prefixes, exploratory ordinals,
  replay and resource fallback remain. A proved conflict retains an
  explicit score. Neutral single moves retain their own midpoint.
* R adds an independent check inside `SequenceLikelihood::evaluate_impl`.
  It needs successive SPR views from one producer, cached subtree
  scales, synchronous CPU-4State-Double, 500–999 tips, four DNA states
  and four FreeRate categories, a full block of at most 8,192 patterns,
  the existing ordered floating-point environment, and no CPU limit or
  memory plan. It can run on local or unrestricted passes, including
  replay, with either batching policy and any η. It does not require
  eight workers or a rank bound. On Apple arm64 these medium
  rechecks use the serial kernel. In a qualifying x86 build with eight
  fit workers and at least 256 patterns the site-partitioned route
  retains its worker team and kernel. This requires the existing
  `AIOI_X86_BEAGLE_SPR_RECHECKS` gate and successful team setup. The final
  uncached verifier is ineligible.

### Why the upper partials are reusable

On a fixed binary cursor each tip and internal node owns a stable BEAGLE
buffer. At every planned internal write, remember the two ordered input
buffers and the two transition lengths. Within one substitution generation
the same lengths on those children give the same matrices. Mark destinations
in postorder. All dirty paths lead to the root. A consecutive suffix can
continue only when the remembered inputs match and exactly one child
has a pending write. Two disjoint paths would require a join, which
breaks the suffix. Thus every operation in the final chain
takes its one dirty child from the preceding operation and its other input
from an unchanged buffer.

Only probe lists longer than ten operations with at least four operations
having a zero child length and a chain of at least ten. Execute two more
steps into that chain to allow masks to remove differences. This leaves
at least eight partial updates to save. Read the pivot
with `beagleGetPartials` without applying scale factors, before and after
the prefix. **All 16 doubles per pattern must match byte for byte.** On a
mismatch execute the entire remaining suffix. On equality, induction up
the chain gives identical local partials and local scales. No score is
inferred from a small difference or a zero-edge count.

Cumulative scales can still differ. Rebuild **every** scheduled subtree
total in original order, then integrate the root as usual. The counter
`beagle_partials` counts submitted operations. The dependency tokens and
evaluation charges still advance. No change to reconciliation, deadlines,
acceptance, the final checks or candidate order is needed.

A new owner, model, ordinary traversal, short operation list, resource exclusion or
switch between serial and partitioned pruning invalidates the table.
Workspace release drops both vectors. Allocation failure clears the
certificate and submits the full list. Optional storage is two rows
(up to 2 MiB total), one input record per tip and a 2,000-entry dirty
array. A miss incurs two copies, a comparison and another dispatch.
Lists with only positive lengths cannot trigger the copies. Shallow trees can incur
bookkeeping without saving work.

## Matched work

M is the integrated ranking trial. R adds the partial-row comparison.
The two arms in each pair ran sequentially in fresh processes without
affinity on a shared Mac. Eight threads were requested. The reported
worker maximum depends on the path. Wall uses Python `perf_counter` from just
before process launch through exit. CPU is child user plus system from
Darwin `wait4`. Peak RSS divides its byte count by 2²⁰. Sequence and
midpoint are inclusive `sequence_evaluate` and `spr_midpoint_scoring`
seconds. Phase times can overlap.

**deep**, **dense** and **even** allow one round per stage. **broad**
allows seven. All use a shared 10¹² charge ceiling and the supplied OG35
D/T/L endpoint as initialization. Parameters remain subject to ML.
Step is the generator's maximum left split size. Two extra checks start
with default D/T/L and allow seven rounds per stage under a smaller
shared budget of 240,000 on deep or 950,000 on broad. They overlap
other work and supply correctness evidence only. No run has an internal wall limit.

| Fixture | Tips × sites | Step | Gaps | Patterns | Zero edges at exit | Threads used | Final T / η |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| deep | 512 × 384 | 4 | 0.757% | 381 | 933 | 4 | 0 / 0 |
| dense | 600 × 1752 | 4 | 0.734% | 1735 | 1096 | 4 | 0.95263 / 1 |
| even | 512 × 384 | 512 | 0.757% | 381 | 932 | 4 | 1.3908 / 0.99583 |
| broad | 512 × 79 | 4 | 0.774% | 79 | 935 | 8 | 0.19628 / 1 |
| deep cap | 512 × 384 | 4 | 0.757% | 381 | 933 | 4 | 0.1 / 0 |
| broad cap | 512 × 79 | 4 | 0.774% | 79 | 934 | 8 | 0.030156 / 1 |

Values are M / R regardless of launch order. The summary gives the
median for each arm, excluding only the warm-up pair per repeated case.
Each saving is 100 × (1 − median of paired R/M). Wins count
lower R times out of three. A negative saving means a slowdown.
These are descriptive measurements on a shared host. The ratio of
the displayed arm medians can differ from the median paired ratio.
The order across fixtures was deep, the dense warm-up, even, broad,
then the dense repeats. Single pairs have no warm-up or speed estimate.
The two cap checks are shown last.

| Fixture | Wall s | CPU s | Peak MiB | Sequence s | Wall / CPU saved | Wins wall / CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| deep | 31.44 / 25.21 | 21.88 / 15.23 | 214.98 / 195.72 | 21.07 / 10.66 | +23.1% / +29.4% | 3 / 3 |
| dense | 84.55 / 35.40 | 90.67 / 45.43 | 781.78 / 922.42 | 67.99 / 21.26 | +56.6% / +47.0% | 3 / 3 |
| even | 7.82 / 9.05 | 9.04 / 10.05 | 161.75 / 193.25 | 2.18 / 2.64 | -3.9% / -4.5% | 1 / 1 |

| Fixture | Order | Wall s | CPU s | Peak MiB | Sequence s | Midpoint s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| deep | MR warm | 25.06 / 28.78 | 19.68 / 14.99 | 206.67 / 190.88 | 16.02 / 14.90 | 0.48 / 0.83 |
| deep | RM | 35.49 / 27.30 | 21.41 / 15.12 | 187.30 / 182.61 | 22.30 / 10.66 | 0.67 / 0.80 |
| deep | MR | 29.11 / 25.21 | 22.22 / 17.02 | 214.98 / 195.72 | 18.49 / 13.09 | 0.77 / 0.78 |
| deep | RM | 31.44 / 17.30 | 21.88 / 15.23 | 215.55 / 217.58 | 21.07 / 8.83 | 0.69 / 0.67 |
| dense | RM warm | 111.46 / 64.70 | 98.67 / 58.61 | 808.30 / 906.55 | 89.14 / 40.30 | 2.94 / 3.55 |
| dense | MR | 84.55 / 35.40 | 90.71 / 45.43 | 781.78 / 922.42 | 67.99 / 21.26 | 1.92 / 0.98 |
| dense | RM | 89.90 / 39.03 | 90.67 / 50.58 | 818.88 / 749.56 | 71.90 / 24.03 | 2.96 / 1.77 |
| dense | MR | 73.04 / 34.25 | 83.95 / 44.47 | 712.47 / 935.84 | 58.21 / 20.77 | 1.08 / 0.94 |
| even | RM warm | 16.00 / 8.83 | 10.72 / 9.87 | 160.94 / 164.52 | 4.58 / 2.50 | 0.58 / 0.35 |
| even | MR | 13.60 / 9.05 | 10.61 / 10.05 | 208.91 / 205.70 | 4.22 / 2.64 | 0.70 / 0.36 |
| even | RM | 7.82 / 10.01 | 9.04 / 10.72 | 161.39 / 193.25 | 2.18 / 3.22 | 0.27 / 0.45 |
| even | MR | 7.54 / 7.84 | 8.80 / 9.19 | 161.75 / 178.14 | 1.99 / 2.21 | 0.25 / 0.29 |
| broad | MR | 384.18 / 329.69 | 335.95 / 318.33 | 303.98 / 301.64 | 27.18 / 15.79 | 3.43 / 2.96 |
| deep cap | MR | 89.32 / 70.75 | 49.51 / 38.38 | 214.73 / 219.23 | 57.59 / 33.09 | 2.86 / 2.99 |
| broad cap | MR | 100.05 / 107.79 | 59.48 / 54.18 | 131.89 / 134.80 | 22.30 / 20.05 | 1.38 / 2.01 |

### Where the difference comes from

* **deep** returned 933 zero edges out of 1,022, with T = η = 0.
  Paired sequence time fell 52.2%. Midpoint time changed by less than
  1% by the same statistic. The root-to-tip depth matters because each
  equality can cover a long path.
* **dense** matches the requested dimensions. Its 1,735 distinct patterns
  and fitted rates are synthetic. In particular it finished at η = 1.
  It avoided 71.0% of partial writes. Median paired sequence time fell
  66.6%. The median paired increase in whole-process peak RSS was 18.0%.
  In the first measured pair, peak at the last round end was 723.0 / 700.4
  MiB, rising to 781.8 / 922.4 MiB by exit. The next pair changed sign.
  This variation extends beyond search. At this pattern count the two
  comparison rows themselves occupy 433.75 KiB. Midpoint time also
  fell 40.2% despite unchanged midpoint code and workload. System
  variability limits attribution of the full wall-time difference.
* **even** ended with 932 zero edges but saved no partials. The measured
  slowdown included 10.8% more sequence time. In a separate diagnostic
  build of R, only 738 lists on even reached the planner. None
  triggered a pivot read.
  Planning took 0.25 ms in total, measured around the call with the
  monotonic clock. On deep, 20,894 lists reached the planner, 20,478
  triggered a read and 14,335 matched byte for byte. Planning took
  4.40 ms. Both diagnostic runs reproduced the same scientific outputs.
  Time outside the two rounds also varied.
  In the last measured pair, CPU outside the rounds was 3.35 / 3.57 s,
  accounting for 0.22 of the 0.39 s difference. These intervals subtract
  both `round_start` to `round_end` CPU deltas from child CPU. The sign
  varied across pairs. There is no evidence of a gain on shallow trees.
* **broad** completed both seven-round prefixes and removed 65.5% of
  BEAGLE writes. Its reconciliation phase varied from 339.31 to 296.91 s,
  much more than the difference in sequence time. The total change
  cannot be attributed to sequence reuse. Neither arm dropped a rank by
  bound here. The inherited guarded rejection tests exercise that path.

## Equivalence

| Fixture | Rounds | Charges | SPR and NNI candidates | Ordinary calls | BEAGLE partials M → R | Conflicts | Rank drops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| deep | 2 | 116,128 | 30,342 | 27,140 | 1,714,081 → 761,950 | 3,800 | 0 |
| dense | 2 | 132,854 | 35,622 | 31,938 | 2,315,981 → 672,617 | 4,564 | 0 |
| even | 2 | 105,494 | 30,240 | 26,937 | 219,664 → 219,664 | 640 | 0 |
| broad | 14 | 4,518,291 | 4,067,358 | 229,707 | 14,348,253 → 4,943,889 | 3,111,981 | 0 |
| deep cap | 6 | 240,000 | 90,783 | 75,713 | 5,004,295 → 2,143,724 | 11,132 | 0 |
| broad cap | 11 | 950,000 | 627,551 | 121,753 | 7,200,927 → 3,022,582 | 394,462 | 0 |

The joint score is log sequence plus log summed reconciliation. The
prior is zero. Final difference is the signed reconciliation verifier
difference, checked against 1e-6.

| Fixture | Sequence | Reconciliation | Joint | Final difference | Tree / trace SHA-256 prefixes |
| --- | ---: | ---: | ---: | ---: | --- |
| deep | -1294.0443214448 | -3040.9514967090 | -4334.9958181539 | 0 | `ea1d0a79f404` / `9d5247bce2a5` |
| dense | -3480.6357847583 | -3580.2436090598 | -7060.8793938180 | 0 | `65bcd312eb0a` / `37f756f457c0` |
| even | -1216.7794783257 | -2982.3153754734 | -4199.0948537992 | 0 | `838a01275471` / `9ebcdb42b5a0` |
| broad | -685.6628633270 | -2976.2589000477 | -3661.9217633747 | 0 | `ed17c4107ec7` / `eaa3a4d288d2` |
| deep cap | -1294.0443213250 | -3751.9077667387 | -5045.9520880637 | -1.7735e-11 | `1b760614d7b8` / `5ce2121fa49e` |
| broad cap | -700.9411332794 | -2974.6606590960 | -3675.6017923754 | 0 | `afe4f11917a8` / `60c834578fa7` |

All 30/30 paired CLI processes, including warm-ups and cap checks,
returned feasible partial incumbents with exit 6. There were 26 round
stops, four evaluation stops, zero missing or failed runs and no timeouts.
Six warnings per process covered bounded search, traceback, shortlists,
complete detection and single-species interpretation. The 12 runs on
dense, broad and broad cap added the η upper-bound warning. Stderr was
empty. Convergence remains untested.

All times, scores and differences are rounded only for display.
The fixed-work comparisons include the warm-ups. I compared parsed
stdout to the saved report, then compared stdout, the run report and
diagnostics across arms and repeats excluding only argv[0], runtime
seconds and peak RSS. Newick including branch lengths, complete ordered
search JSONL and used quality TSV matched byte for byte. All profiles
show one final verification. Counter equality checks include ordinary
sequence calls, charged work, conflicts and rank drops. The partial
count changes are actual BEAGLE operations avoided. Each placement keeps its charge.

All 30 run reports passed `schemas/run.schema.json`. For each of the six
distinct matched outputs I passed the saved Newick, FASTA and fitted model
to `independent` from
[the development oracle](../../benchmarks/generax/edge_speed_aa_verify.py).
It reconstructs the normalized Q, uses SciPy matrix exponentials and
integrates over rate categories. Maximum absolute sequence discrepancy was
1.39 × 10⁻¹¹ against 1e-7. No truth topology was assumed.

## Reproduction

Use a clean copy A at the supplied snapshot, two disposable copies M and R
and fresh scratch directories outside A. Set A, M, R, WORK and CHECK
to absolute paths. Use the CMake and CTest executables from the same
distribution. Set BG to the approved BEAGLE source at
`615c85312953c7febffc0d79b213d060e5302412`. Set PY to Python 3.12.16 in
the supplied development environment with NumPy 2.5.4. The native builds
use CMake 3.31.8, AppleClang 21.0.0, C++20 Release, Darwin 27.3.0 arm64
and BEAGLE 4.1.0 pre-release CPU-4State-Double. The pinned API and MIT
license passed the CMake checks. Required BEAGLE flags select CPU, double,
no internal threading, manual scaling and log scalers. The new check also
requires synchronous execution.

I integrated M first in scratch. To recreate its **CLI** directly from
the standalone patch, restore only the original likelihood translation
unit in M. That recipe reproduces M's entire `src` and `include` trees.
Use R for the new tests. Reversing just the likelihood edit in the CLI
build isolates the effect of partial reuse. This comparison cannot
measure the earlier ranking change relative to production.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
patchfile="$A/benchmarks/streamed_spr/sparse_conflict_rescue.patch"
(cd "$M" && patch -p1 -F0 < "$patchfile")
(cd "$R" && patch -p1 -F0 < "$patchfile")
cp "$A/src/sequence/likelihood.cpp" "$M/src/sequence/likelihood.cpp"
build_cli() {
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$2" --parallel 4 --target aioi
}
build_cli "$M" "$WORK/build-M"
build_cli "$R" "$WORK/build-R"
```

Save as `generate.py` in WORK. The deterministic fixtures stress long
chains of nearly identical copies. Each group of 32 tips shares a change,
every seventh has a further change and independent gaps mask observations.
The generator assigns 1e-6 to every input edge. Fitting creates exact zeros.
The balanced control changes only the starting topology relative to deep.

```python
from pathlib import Path
import sys
import numpy as np
d=Path(sys.argv[1])
d.mkdir()
n,L,k=map(int,sys.argv[2:])
r=np.random.default_rng(216)
base=r.integers(0,4,L)
rows=[]
def tree(i,j):
    if j-i==1: return 'g'+str(i)
    m=i+min(k,(j-i)//2)
    return '('+tree(i,m)+':1e-6,'+tree(m,j)+':1e-6)'
for i in range(n):
    a=base.copy()
    a[(i//32)%L]+=1
    if i%7==0: a[r.integers(L)]+=1
    seq=np.array(list('ACGT'))[a%4]
    seq[r.random(L)<.0076]='-'
    rows.append('>g%d\n%s\n'%(i,''.join(seq)))
(d/'species.nwk').write_text('s;\n')
(d/'start.nwk').write_text(tree(0,n)+';\n')
(d/'mapping.tsv').write_text('gene\tspecies\n'+''.join('g%d\ts\n'%i for i in range(n)))
(d/'alignment.fa').write_text(''.join(rows))
```

```sh
cd "$WORK"
"$PY" generate.py deep 512 384 4
"$PY" generate.py even 512 384 512
"$PY" generate.py dense 600 1752 4
"$PY" generate.py broad 512 79 4
printf '%s\n' '{"duplication":20,"transfer":0,"loss":19.013704735450062}' > rates.json
```

Set BIN to the arm's `aioi`, F to the fixture directory and OUT to a
fresh directory. Set N to the rounds per stage and CAP to the shared
evaluation ceiling. Pass the supplied endpoint rates as starting values
using the first line below. Replace that line with `set --` for the
two default-rate cap checks. Expect exit 6 at the requested ceiling.

```sh
set -- --dtl-parameters "$WORK/rates.json"
mkdir "$OUT" && cd "$OUT"
"$BIN" infer --species-tree "$F/species.nwk" --gene-tree "$F/start.nwk" \
    --mapping "$F/mapping.tsv" --alignment "$F/alignment.fa" \
    --datatype dna --model GTR+R4 --reconciliation DTLX --parameter-mode ml \
    --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
    --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
    --spr-batching off --nni-batching off --sequence-seed screened --x-rate auto \
    --max-evaluations "$CAP" --max-rounds "$N" --profile-timing timing.json \
    --prefix aioi --progress-log progress.jsonl --progress-interval 30 \
    --freerate-scale-step off --spr-stop-gain 1 "$@" > out 2> err
```

## Verification

The patch applied independently with `patch -p1 -F0` to two clean scratch
copies. The resulting source, headers and tests matched the trial byte for
byte. Both inherited tests passed in M. From a fresh application of R the
following targeted CTest runs passed. The benchmark build includes
additional correctness targets. Build logs for M and the fresh R build
had the same 100 compiler warnings by diagnostic text, including 51
signedness, 23 shadowing and 14 implicit integer-to-float conversions.

```sh
configure_checks() {
    cmake -S "$R" -B "$CHECK" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS=ON "$@"
}
configure_checks -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$CHECK" --parallel 4
tests='spr|candidate|dtl_graft|cpu_budget|memory_budget|streaming_allocation'
tests="$tests"'|progress|timing|analysis_contract|ml_bounds|sequence|beagle'
tests="$tests"'|dtlx_cache_failure|leaf_projection|edge_exact|aa_correctness'
tests="$tests"'|terminal_nni|mad_rooting|optimizer_workspace|rate_reuse|inside_reuse|model_correctness'
ctest --test-dir "$CHECK" --parallel 4 --output-on-failure -R "$tests"
configure_checks -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$CHECK" --parallel 4 --target aioi
ctest --test-dir "$CHECK" --parallel 4 --output-on-failure \
    -R 'free_rate_independent_reference|aa_cli_independent_reference|x1_exact_reference'
```

* Native 45/45 in 121.03 s and reference 3/3 in 9.84 s. No failed or
  skipped CTest cases in either selection. The candidate test made
  2,072,335 checks. The new fixture covered 294 finite and two impossible
  placements, 13,949 partials saved and three reuses where the score
  changed by more than 1e-6. It checks ordinary subtree-scale evaluation
  bitwise and selected native full traversals within 1e-8, including
  ambiguous observations, gaps, a 1e-12 positive length, equal and
  unequal categories, model resets, workspace release, revision gaps
  and CPU and memory exclusions.
* A separate scratch driver linked the R core and ran the same deep
  candidate fixture twice with a one-shot allocation failure. Arm the
  allocator immediately before the second unrestricted view. Fail the
  512 × 32-byte input table in one pass and the 32 × pattern-count
  doubles in the other. Both faults fired once. All 296 scores per pass
  matched and later reuse recovered. This driver is outside the patch.
* All 21 preserved bundle entries matched their SHA-256 manifest. The
  approved six-case archive matched
  `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
  before extraction. I rejected duplicate or unsafe names and non-file,
  non-directory entries, used Python's data filter in empty scratch and
  matched all 30 files to the handoff inventory. The etahour plan digest
  matched the handoff. Those 10,000-tip cases were outside this dispatch.
  The supplied mid7 aggregate SHA-256 starts `e1d61893988ff02e`.
* No raw OG35 replay, sanitizer, Linux or cluster timing here. The parent
  run owns Linux checks including the partitioned path, the full suite,
  five-method comparison and implementation status. Validate the real
  families with fixed work and full scientific comparisons before
  considering adoption.
