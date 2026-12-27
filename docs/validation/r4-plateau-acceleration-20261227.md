# LG+R4 after an accepted split, 27 December 2026

[Benchmark patch](../../benchmarks/streamed_spr/r4_plateau_acceleration.patch)
for aioi 0.1.65-dev. No production edit or new CLI flag. This covers M4
and measurement for M6 under [spec 0.3.0](../../AIOI_SPEC.md)
(RQ-08 to 12, 16 to 18 and 20).

**Keep experimental.** On S4 the step saved two of seven rounds and
15.7% of evaluations with higher joint score and identical topology.
P took an extra round. SPR paths diverged to unrooted RF 10. Speed
and accuracy at 10000 tips remain open.

## Why this direction

I reviewed [the profile](freerate-profile-20261224.md),
[the scale step and rejected early trial](freerate-scale-20261224.md),
[Linux results](scale-step-linux-20261225.md), [sweep work](weekend-fit-20261226.md),
[the split](r4-restart-20261227.md) and `FreeRateLine::extend`. The early
push toward the weight floor lost score at matched work. The later scale
step changes the fastest distance before branch fitting. Its RF effect
varied by family. Faster sweeps address cost per fit. The existing line
extends raw rates, log weights and individual branches after extra fits
in large adaptive SPR, requiring gains above .03. It misses the NNI tail.

Use consecutive endpoints A and B after branch fitting. Normalize weights
p and w in optimizer slot order. For B's unit-mean rates r, use

```
x = r - 1        V = sum(w x^2)       d = sum((w-p) x)
k = clamp(0.8 G V / (N d^2), 1, 256)
a = k d/V        w' = w (1 + a x)     M = sum(w' r) = 1 + a V
```

Under squared norm sum(h^2/w), the projection of w-p onto w x is
(d/V) w x. It retains the mean shift at B's rates. Since sum(w x) = 0,
w' sums to one. Keep raw rate ratios, reanchor weights to the last slot
and recompute M as new over old raw mean. R4 normalization gives r'=r/M.
Every nonroot b becomes b M, preserving b r_i for all four classes in
exact arithmetic. Each site's log(sum(w'_i L_i)) is concave along this
line for fixed conditional likelihoods L_i.

G is the gain in sequence log likelihood S from A to B. N counts sites.
If class i were known, log weight has curvature -x_i^2 at zero, giving
expected complete-data information N V. Assigning all of G to displacement d/V
suggests slope G V/d. Multiply slope over information by .8 and
express the step in multiples of d/V to get k. Other directions can
contribute to G. No gradients are reused. Cap each |a x_i| at 1/8
and allow one quarter step from B. At the supplied rounded final mixture
V = .477807, so the common scale changes by at most 5.30%.

## Search contract

* Restrict to constant undated DTLX ML LG+R4, `--freerate-restart`,
  sequence seed off, branch optimization on. Existing exclusions include
  scale step on, MAD, CPU and memory limits. Primary, zero-eta boundary
  and its inherited main fit are eligible. Exclude alternate and positive
  starts and adaptive SPR. Presence of `AIOI_DISABLE_R4_PLATEAU` in the
  patched CLI disables only the added step.
* Require an accepted split. Exclude its reanchoring fit. Pair adjacent
  ordinary stall rounds with no discrete commit, both sequence substeps
  improving by >1e-8 and joint gain in (.001,.05) in each. They already
  require a new neighborhood. Remember just the expected round number,
  then take A from the live incumbent before the second fit. No history
  spans a jump, gap, discrete move or search start. Require identical
  root index, parents, ordered children and labels. Discard old rankings.
* Require raw rates in (1e-12,10000], unchanged ordering, pairwise
  relative separation >1e-12, unit anchors, absolute log weight ratios
  at most 16, V >1e-10 and |d| >1e-12. Preserve zero edges. Skip missing or
  out-of-range lengths (bounds 0 to 10), underflow and no edge change.
* A private nonincremental BEAGLE workspace rescores B and each tested
  point on all patterns. Use the large-tree final verifier's 512 MiB
  partial-array formula (64 patterns per block at 10000 tips). Memory is
  additional to live caches. In J = S + R + prior, R is the log of the
  summed reconciliation likelihood with ascertainment. Copy R and prior
  exactly, since both are constant at fixed topology, root, D/T/L and
  eta here. Disagreement above 1e-7 on B is a numerical error. Require
  finite J exceeding both live and fresh scores by more than 1e-8 before
  installing model, ratios, tree, score and edge count. This invalidates
  numeric caches. Rejections preserve live caches.
* Require two spare evaluations in the current allowance. Charge one
  per complete score, two or three per uninterrupted comparison.
  Poll the deadline before and after scoring. Expiry discards even an
  in-flight score upon return. Trace `r4-plateau-` plus base, accept,
  reject or timeout with cumulative evaluations and incumbent J.
  Optional `r4_plateau` totals `pairs` reaching the routine (including
  guarded skips), `evaluations`, `accepted`, immediate summed J `gain`
  and wall `seconds` in the calls across starts. Original restart counts,
  NNI/SPR/root scans, stop rules and final verification stay intact.

## Local verification

Zero fuzz, six files, no offsets or rejects. Fresh private Release build
on arm64 macOS 27.3.1, AppleClang 21.0.0, C++20 -O3 -DNDEBUG, CMake
3.31.8 and pinned BEAGLE 4.1.0 CPU double. No production rebuild.
100 warnings, none on added lines, zero errors. Executable SHA-256
`3dc1104585197adf9b2a016b6e229f0b287b331fbbc52bb655e18fbc28dd4bdc`.

Native CTest passed 88/88 without skips in 1293.54 s. One CMP0054
developer warning at unchanged version_contract.cmake:40. Reference
tests off as requested. For fixture development a provisional patch
ran 38 small searches capped at 10000000 evaluations. 24 completed,
14 hit round limits (5/5 at 7, 3/5 at 9, 5/6 at 30, 1/9 at 64).
No pilot timings reused.

### Direct checks

The patched unit test covers bounds, rollback, deadlines, zero, tied
and crossed rates, a nonfastest anchor, stale profiles and reference
scores. The CLI test requires one jump and two scores by round five.
DNA and restart versus scale exclusion tests still run.

Two temporary C++20 audits linked the final Release core.

* 216/216 passed. Use ((a:.1,b:.1):0,(c:.1,d:.1):0), AAAALLLIAAAA at
  a,b,c and AAAALLL-AAAA at d. Map ab/cd to (A,B), detection .9, D/T/L
  .1/.05/.2, supplied eta, penalty 1.1, precision .2 and center .5.
  Reanchor (.06,.22,.50,1), (.11,.32,.34,.23) in all 24 permutations.
  From .1004 terminals and slow weight times .9999, 24 wins rebuilt
  matrices and partials. All 192 noncommits needed zero of each on next
  use (TimingSession). Try 1.0001 instead for loss and edge 10, one
  spare score, expiry after one or two, stale second weight times 1.5
  (expected numerical error), NNI or reroot. 216 scores, DTL cache
  counts unchanged. Max reference likelihood error 7.11e-15.
* 19/19 passed on that tree with 641 AAAA and 127 AILV sites. Use the
  rounded recovered mixture at B. I constructed A to reproduce
  +.002228/+.002012 with lengths .1 - 2.374750337882e-6 at tips,
  weight tilt .00016 and second raw rate times (1 - 8.629018253176e-5).
  Tilt -.04096 lost .007417825. The quarter gained .018246854. Two
  spare scores, pre-score or third-score timeout, boundary expiry after
  two, valid renumbering, near ties and nonfinites all kept B. Three
  spare scores allowed the win.

### Paired inputs

P comes from the CLI test. It uses the requested initial R4 and eta,
two species and a rounded warm tree and D/T/L from a separate small fit.
There are 32 tips and 24 patterns. Each of four groups has six columns
with 1, 4, 9 or 19 changed tips (A consensus, ILVMST alternatives).
Repeat each 24-column row 32 times for 768 sites. There is no truth tree.

* P3 uses 96 repeats. D joins two P trees below a new root with both
  lengths zero, adds 32 to indices in copy two, duplicates rows and
  maps copy one to A and two to B.
* For S use 80 repeats followed by four copies per nonroot internal clade
  of V inside and A outside. Sort the 30 clades as lexicographically
  sorted lists of labels. Short uses 32 repeats and two per clade.
  S4 repeats each whole S row four times (8160 sites, 54 patterns).
* Cut reuses P's no-restart partial tree and coefficients below. A
  separate no-restart infer from Cut stopped normally after 228 rounds
  and 601874 evaluations. Warm uses that fit. Given restores just the
  requested starting R4. Rare uses a separate P no-restart fit from
  rates .05,.225,1,4000 and weights 1,1,2,.0005 (six rounds, 31804
  evaluations). Fastest mean shares at Cut, Warm and Rare were .2554,
  .1893 and .4381. Only Warm missed the original >.20 split gate.

### Fixed limits

C disables the extra step. X enables it. All 20 fits below stopped
normally using the same binary and one thread, capped at 100000 rounds
and 1000000 evaluations. Pairs are C/X. Delta J is X minus C. RF gives
rooted/unrooted symmetric split differences, retaining zero edges.
Only zero edges differed in these topologies. R matched within pairs. Every row used fixed-root NNI.

| Case | C J | Delta J | Evaluations | Change | Rounds | Moves | RF |
|---|---:|---:|---:|---:|---:|---:|---:|
| P | -29277.4602133 | +0.00109843 | 50913/34575 | -32.09% | 6/7 | 1/2 | 2/2 |
| P3 | -87662.6549395 | +0.00094463 | 59610/37536 | -37.03% | 8/7 | 1/2 | 2/2 |
| D | -55750.6173620 | +0.00000000 | 57201/57201 | +0.00% | 8/8 | 6/6 | 0/0 |
| S | -74691.3642378 | +0.00086795 | 65363/60648 | -7.21% | 5/5 | 0/0 | 0/0 |
| Short | -30083.3437833 | +0.00000000 | 51229/51229 | +0.00% | 3/3 | 0/0 | 0/0 |
| S4 | -298510.8696320 | +0.00117552 | 83916/70728 | -15.72% | 7/5 | 0/0 | 0/0 |
| Cut | -29277.4603084 | +0.00119334 | 46463/30317 | -34.75% | 5/6 | 0/1 | 2/2 |
| Warm | -29290.1799148 | +0.00000000 | 30588/30588 | +0.00% | 1/1 | 0/0 | 0/0 |
| Given | -28897.3955305 | +0.00000000 | 60365/60365 | +0.00% | 10/10 | 9/9 | 0/0 |
| Rare | -29277.4598331 | +0.00071785 | 48711/30274 | -37.85% | 6/6 | 0/1 | 2/2 |

Prefix gives the identical trace length and its last evaluation.
Step counts are pairs/scores/accepts in X. Gain sums the immediate
increments. Passage is the first trace evaluation reaching C final
J within 1e-8 or better. Counts include the extra comparisons.

| Case | Topology candidates | Rescues | Edge updates | Prefix | Step | Gain | Passage |
|---|---:|---:|---:|---:|---:|---:|---:|
| P | 360/420 | 35/35 | 3108/2759 | 15/19185 | 1/2/1 | 0.00188836 | 22016/19187 |
| P3 | 480/420 | 35/35 | 3491/3115 | 15/21602 | 1/2/1 | 0.00542728 | 30887/21604 |
| D | 992/992 | 40/40 | 5581/5581 | 25/57201 | 0/0/0 | 0.00000000 | 29786/29786 |
| S | 300/300 | 36/36 | 3802/3632 | 13/27332 | 1/2/1 | 0.00146375 | 32093/27334 |
| Short | 180/180 | 36/36 | 3276/3276 | 12/51229 | 0/0/0 | 0.00000000 | 19163/19163 |
| S4 | 420/300 | 36/36 | 4396/3850 | 13/31990 | 1/2/1 | 0.00637867 | 48373/31992 |
| Cut | 300/360 | 35/35 | 2742/2423 | 13/14765 | 1/2/1 | 0.00205216 | 17624/14767 |
| Warm | 60/60 | 35/35 | 1905/1905 | 7/30588 | 0/0/0 | 0.00000000 | 4257/4257 |
| Given | 600/600 | 37/37 | 4100/4100 | 32/60365 | 0/0/0 | 0.00000000 | 31159/31159 |
| Rare | 360/360 | 35/35 | 2876/2450 | 13/14631 | 1/2/1 | 0.00225273 | 20212/14633 |

### Preliminary concurrent timings

After one excluded warm pair per case, four serial pairs ran XC, CX,
XC, CX. Each arm reproduced the warm model, scores, tree, search, budget,
trace and step counts exactly. Medians use monotonic wall and child
user plus system CPU around each CLI call including output. RSS uses
the CLI peak. Wins count paired lower wall times for X.

| Case | Wall s C/X | CPU s C/X | RSS MiB C/X | Step ms | Wins |
|---|---:|---:|---:|---:|---:|
| P | 10.747/13.080 (+21.7%) | 1.709/1.762 (+3.1%) | 11.7/13.1 | 9.64 | 1/4 |
| P3 | 11.923/12.682 (+6.4%) | 2.047/1.856 (-9.3%) | 12.4/13.8 | 2.08 | 2/4 |
| S4 | 25.829/20.413 (-21.0%) | 4.049/3.318 (-18.1%) | 22.4/23.0 | 14.63 | 4/4 |

Most of P's count reduction came after the last branch sweep
(28897/11824 evaluations to stop). Both arms checked 35 rescue candidates.
One `--profile-timing FILE` pair per timed case reproduced all counts,
trees and scores. P used 31109/17047 edge evaluations but 126798/142010 BEAGLE
matrix updates. S4 used 55410/46764 and 157791/122734 respectively.
S4 gained .003053 and .002299 at B. The round after the jump gained
.000384, below the unchanged .001 threshold.
Timing varied widely under load. P wall ratios ranged from .43 to 2.57.
There is no general speedup claim.

### Budget boundary and exact state

I repeated P with five rounds at ceilings 19184, 19185, 19186 and
19187, plus X at 19188 and round four X at 1000000. All ten exited 6.
At the first two ceilings both arms hit the evaluation limit with one
unused by ordinary branch reservation. The other six hit the round
limit. Up through 19186, model, scores, search, budget, restart, tree
and trace matched. At 19186 X reported one pair and zero scores.

Round four gave A at 16191. Round five C gave B at 19185. For X at
19187 and 19188, base and accept cost exactly one each, ending at
19187. J rose from -29277.4611180274 to -29277.4592296721.
Reconstruction from A and B gave G=.0016492583, d=.0007583853,
V=.80452654, k=2.403134, M=1.0018225015. Errors in weights, rates,
lengths and all 248 class distances stayed below 4.45e-16. All 48
positive edges changed (1281 to 1329 updates), 14 zeros stayed zero.
Clades, root, D/T/L, eta, R, moves and candidate counts matched at B
and the jump.

### Other controls

* D had six discrete commits and only one qualifying stall. Short had
  an accepted split and a short tail. Given made nine moves in ten
  rounds. D, Short, Given, Warm and the next three controls matched on
  model, scores, search, budget, split record where present, and tree
  and trace bytes.
* Omit restart on P. Both reached 1000000 evaluations in round 383,
  exit 6, J -29290.5004373. Late gains were still about .00193.
  This separate slow path stays unchanged.
* Start P from X's final fit with restart enabled. No split attempt,
  13762 evaluations in one round, J -29277.4591136.
* Use the contract's 64-tip DNA GTR+R4 case, fixed eta zero, no D/T/L
  input, 200000 evaluations and six rounds. Both accepted the split
  without a plateau call, exit 6 at six rounds, 21280 evaluations,
  J -2729.7126347.
* Omit P's two caps. Each arm reproduced its fixed-limit scores, model,
  tree, search counts and trace. Automatic ceilings were 4194304 and
  100 rounds, leaf allowance 65536 and final allowances 84721/86679.
* P with SPR, all roots and eta auto, 24 rounds per start, exited 6
  twice. Both used 203811/750000 at the zero-eta boundary. Main used
  281285/281799 of 796189, totals 485096/485610. The first 116 trace
  entries matched through 316464. A +.010681 jump at 316466 preceded
  another SPR. Completed neighborhoods were 24+22 each. C/X examined
  152168/151598 topology and 56242/55876 root candidates, made 37/42
  moves (30/33 SPR, zero reroots). J -26862.513440/-26842.443766,
  delta S +21.338186, delta R -1.268511, pair RF 16/10. Some different
  splits had positive length. Neither search converged.
* X wall limits 1e-7 and .5 seconds exited 6 before a score and at
  evaluation 1140 respectively. Search took .001942/.500730 s, plus
  0/.085196 s verification. My extra check for final J in the last
  trace entry failed at .5 s. The ordinary initial sequence fit retains its
  best point but emits its trace only on completion. Both arms capped
  at 1140 reproduced the tree, model, scores and trace exactly before
  any restart. The trace ended at 947, J -29410.4068013.
  The saved fit replayed at -29312.5181829. C capped at 947 used 946
  and replayed the branch score. At 948 C already showed this gap
  (+5.510234). All four trace mismatches predate restart.

### Coverage

In 78 measured CLI searches beyond CTest, 56 stopped normally. Limits
stopped 22 (exit 6), ten each on rounds and evaluations, two on wall.
No missing runs or unexpected exits. The 6658334 search evaluations
include 50 full scores for 25 jumps. Each jump followed two qualifying
fits. Each extra score advanced the trace by one. Of 77 scored outputs,
53 had direct fixed CLI replay and 24 were exact repeats. Errors were
below 1.46e-11 in S and J, zero for other terms and below 2.23e-16 for
unit weight sum and weighted mean rate. All saved mixtures were ordered.
The 539 warnings cover heuristic fitting, slices, traceback, complete
detection and either two-species limits or eta at one (both SPR runs).

Four additional checks ran the P and S4 commands below on the tested
build. All exited 0 with identical scores, models, counts, trees, traces
and advisory sets (seven per run).

## Reproduction

Patch SHA-256
`423d5051c39e6cb2ca3895dc5dd6a0bb97193b8b537744f656d6c173d3be7252`.

Run at project root. Set absolute paths for `CMAKE_BIN` (CMake/CTest
3.31.8), `BEAGLE_SOURCE_DIR` (commit
`615c85312953c7febffc0d79b213d060e5302412`) and `TMPDIR` (outside project).

```sh
set -eu
umask 077
base=$(cd -P "${TMPDIR:?}" && pwd -P)
case "$base/" in "$(pwd -P)/"*) echo "TMPDIR inside project" >&2; exit 1 ;; esac
T=$(mktemp -d "$base/aioi-r4.XXXXXXXX")
export TMPDIR="$T" CLANG_MODULE_CACHE_PATH="$T/cache"
cp -R . "$T/src"
cd "$T/src"
patch -p1 -F0 < benchmarks/streamed_spr/r4_plateau_acceleration.patch
B="$T/build"
"$CMAKE_BIN/cmake" -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE_SOURCE_DIR"
"$CMAKE_BIN/cmake" --build "$B" --parallel 2
"$CMAKE_BIN/ctest" --test-dir "$B" --parallel 2 --output-on-failure --no-tests=error
F="$B/free-rate-restart"
set -- infer --species-tree "$F/species" --gene-tree "$F/warm" \
  --alignment "$F/aa" --mapping "$F/map32" --dtl-parameters "$F/dtl" \
  --datatype aa --model LG+R4 --parameter-mode ml --reconciliation DTLX \
  --x-rate fixed:0.5456547078172163 --root-search fixed --topology-moves nni \
  --branch-optimization on --root-support off --traceback-mode off \
  --sequence-seed off --freerate-scale-step off --freerate-restart --threads 1 \
  --free-rate-rates 0.18314059872289637,0.50594001912105979,1.0599076142098276,28.947515060559027 \
  --free-rate-weights 0.39441050869352123,0.33552957804508604,0.25314304347568373,0.01691686978570902 \
  --max-rounds 100000 --max-evaluations 1000000 --force
AIOI_DISABLE_R4_PLATEAU=1 "$B/aioi" "$@" --prefix "$T/control"
env -u AIOI_DISABLE_R4_PLATEAU "$B/aioi" "$@" --prefix "$T/trial"
```

For S4 generate the alignment below, then repeat from `set --` with
`"$T/s4"` replacing `"$F/aa"` and fresh output prefixes.

```sh
python3 - "$F" > "$T/s4" <<'PY'
import re,sys
from pathlib import Path
f=Path(sys.argv[1])
stack=[]
clades=[]
for t in re.findall(r'g[0-9]+|[()]',(f/'warm').read_text()):
    if t=='(':
        stack.append([])
    elif t==')':
        a=stack.pop()
        if stack:
            stack[-1]+=a
            clades.append(sorted(a))
    else:
        stack[-1].append(t)
rows=(f/'aa').read_text().splitlines()
for h,z in zip(rows[::2],rows[1::2]):
    s=''.join(('V' if h[1:] in c else 'A')*4 for c in sorted(clades))
    print(h)
    print((z[:24]*80+s)*4)
PY
```

For fresh replay use `aioi evaluate --parameter-mode fixed` with the same
species, alignment, datatype, mapping, substitution and reconciliation.
Supply the saved .gene_tree.nwk, the three fitted D/T/L values as JSON,
fixed fitted eta, and model.category_rates and model.category_weights as
comma-separated lists with round-trip precision. For DNA include fitted
frequencies and exchangeabilities. Keep --traceback-mode off and omit
search flags. Compare log_sequence, log_reconciliation,
log_ascertainment_correction, log_parameter_prior and objective_value.

## Large-run decision

The supplied gains .004039 to .004265 clear .001 in fixed-root NNI.
Initial fast mean share .48970, recovery (+9872.87, RF 16 to 14)
and one topology move through round 71 are compatible with the gate.
J near -4198558.074768 at 7470 s is from the supplied run. Prior
weights, edge extrema and actual acceptance are unknown. A new process
starting at a recovered fit has no split history.

On Shirokane keep input hashes, 10000 tips, 1000 species, 768 AA sites,
eight threads, actual warm tree, D/T/L, R4 and fixed eta. Pair C/X on one
node, alternate after warm-up and retain no-restart, the six-round prefix
and 100000-round ceiling. Keep the original SPR/root/eta schedule in a
separate comparison. Record partial and failed runs, common prefix, stage
allowances, charges, independent final components, literal RF to truth
and control, time to control J, elapsed, CPU and peak RSS. Equal ceilings
do not match consumed time or work. Keep production unchanged pending
Linux evidence. Shared five-method and status work stays with the parent.
