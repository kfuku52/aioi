# Exact R queries across a ranked DNA refit

24 December 2026 JST · supplied `8bce7815` · aioi 0.1.61-dev · M4/M6
· AIOI_SPEC v0.3.0 §§3.2–3.5, 8.2–8.5, 12–13, 15.3
· RQ-04, 05, 08–12, 16–18, 20

**Keep the cache experimental.** With unchanged reconciliation rates
(D), B reused all 5,013 R queries and saved 16.25–18.00 ms in the
replay hierarchy walk. Median paired replay SPR wall time fell
**6.88%**. Including the first scan, the two passes took **2.50% less
time** across four pairs. With refitted rates (C), zero queries hit
and the two passes cost **2.51% more** across two pairs. All returned
scores and trees matched between arms. Unfiltered verification
found **zero false drops out of 1,248,607**. Shared-host variation and the
forced replay limit the conclusion to this prefix.

## Experiment

A is the supplied [hierarchy](../../src/search/clade_hierarchy.hpp).
B adds the [benchmark patch](../../benchmarks/streamed_spr/clade_rank_reuse.patch)
and [private header](../../benchmarks/streamed_spr/clade_rank_reuse.hpp).
Both retain the [production screen](clade-screen-production-20261223.md),
the isolated-zero mask and the fitted and exploratory protections.
The [earlier refit trial](clade-fit-reuse-20261224.md) used fixed groups
and also cached sequence rejections. Its times are excluded here.

Both arms take the same [forced stall control](../../benchmarks/streamed_spr/clade_rank_control.patch)
in scratch. This is a conditional test of the cost of recording and
using reconciliation (R) upper bounds on a real refit.
S denotes log sequence likelihood. The intervention changes when the
search enters rescoring and when it returns.

* Use the resumed X1 B DNA tree, branch lengths and original mapping
  from the [Linux receipt](clade-linux-20261224.md). Keep all 10,000
  labelled genes in 1,000 species. Use the **first 64 of 1,536 sites**
  as in the previous case D. All 64 patterns fit in one block. No optimizer state
  carries over. Retain the receipt's GTR+R4 parameters, then fit by ML.
  Use undated DLX with T = η = 0 and positive loss. D starts at
  D/L = 1.84687/1.1681. C changes only the initial duplication rate
  to 1.84 to exercise invalidation through the same fitter.
* Request eight threads, fixed root, seed 0, one unrestricted SPR
  round, K = 8, default caches, no sequence seed, staging, batching,
  traceback or root support. The CLI reports eight SPR workers and
  four fit workers. Give each search 20,000,000 evaluations and a
  cooperative 240 s wall limit. No CPU limit, explicit memory plan
  or core binding. The two arms have equal ceilings. Actual work
  and durations are reported below.
* Omit initial branch sweeps to preserve the supplied positive source
  lengths. Retain the initial sequence fit. Cap the declared and
  consumed SPR neighborhood at the first 321,024 of [399,526,802 legal
  moves](clade-hierarchy-20261224.md). Each pass scores 19,996 NNI positions, seeds the three heaps
  with 1,024 SPR positions, then processes **one full 320,000-position
  hierarchical panel**. Exploration uses the capped total of 341,020.
* After real shortlist refinement, force the stall path despite a gain.
  Run `fit()` and `all_branches(8)` and bypass the continuous-gain
  return. Reset the incumbent, rescore the NNIs and replay SPR inside
  `candidate_rescoring`, including three stored fitted trees. Commit
  and return `forced-replay` through CLI verification. No stall rescue,
  next round or convergence test. In an ordinary run the gains would
  prevent this exact replay. The control's completed-neighborhood
  count refers only to its artificial prefix.

## Cache contract

1. The cache belongs to the search owner thread for one round. The
   same round-local `const Tree current` outlives both scans. It fixes
   root, ordered node IDs, topology, labels and inherited lengths.
   The fitter changes the separate incumbent. Both scans rebuild the
   boundary, sequence workspace and R bound. Only the existing
   full, compact ranked, unmasked DNA hierarchy reaches the store.
   Seed, short, fixed, masked and protein panels retain their paths.
2. Existing gates include a binary unrestricted scan, 8,192–10,000
   tips, full R4 patterns, eight requested SPR workers, default inside
   and root caches, at least 150,000 funded positions, finite midpoints,
   the branch and mixture guards, nearest rounding and gradual underflow.
   CPU limits, memory plans, MAD, local MSC, η profiling and failed
   admission exclude reuse. A speculative failure clears the store
   before ordinary fallback.
3. Only `CladeRecBound::make` issues the generation certificate. Pin
   the shared immutable context covering species layout, mapping,
   copy counts, observation, exposure and origin. Require identity and
   finite bitwise equality of D/T/L and η. Both backends must pass
   the existing triangular tree-elimination and inside-reuse checks,
   511–2,047 species nodes, D and L positive, T = η = 0, unit exposures,
   complete detection, uniform origin including the stem and at-least-one
   ascertainment. Under these gates the same inputs fix the extinction
   solve and correction. A new context misses even at equal rates.
   A changed generation releases the blocks before the replay walk.
4. Match source identity, stream size, NNI offset, first panel start,
   width and successive panel starts. The hierarchy checks complete
   ordered eligible intervals as before. A sparse record holds the
   absolute exclusive SPR end, cut, target stem and finite R upper
   value. The stem determines the entire postorder group including
   its own edge. Index each replay panel by stem position, then match
   both node IDs and the absolute end. An absent or different query
   calls ordinary `upper`. New child visits cannot shift later lookups.
   The same rule covers broad, ordinary and recursive queries.
5. Only the absolute upper value for the log of summed, conditioned
   histories is reused. It includes the copy and ascertainment corrections.
   The hierarchy still computes each floor from the current incumbent,
   prior and three ranks with the native 10⁻⁶ band and 10⁻⁵ padding,
   then decides whether to cap or descend. Open floors can have finite
   R queries. The value never substitutes for a placement score.
   Protection opens the fitted and exploratory lanes after grouping,
   even if an enclosing query hit. All S inputs pass through the native
   filter. The canonical cursor, charges, rechecks, stable rank order
   and 10⁻⁸ acceptance rule are unchanged. No sequence state, threshold,
   cutoff, fitted score or drop decision survives in the cache.
6. Up to 512 blocks of 8,192 records at 16 bytes give 4,194,304 records
   or 64 MiB maximum payload. Recording stops on exhaustion or block
   allocation failure. A matching replay uses a temporary index of up
   to 320,000 32-bit slots (1,280,000 bytes). Index allocation failure
   disables further lookups. Block handles, allocator overhead and the
   pinned context are additional. Each B run allocated one 131,072-byte
   block. Only D allocated the index. Process RSS includes all other work.

## Work and equivalence

These counts are per process. Each charged 642,048 SPR positions plus
two NNI passes. Walk queries include all broad and child calls.
Only B records or reuses values. The first pass always queries fresh.

| Case and pass | Queries | Broad | Child | Capped positions | Opened by children | Dominated | B hits | B fresh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D first | 5013 | 1856 | 26 | 203408 | 159 | 312154 | 0 | 5013 |
| D replay | 5013 | 1856 | 26 | 203408 | 159 | 312155 | 5013 | 0 |
| C first | 5025 | 1856 | 26 | 202914 | 159 | 312143 | 0 | 5025 |
| C replay | 5013 | 1856 | 26 | 203408 | 159 | 312155 | 0 | 5013 |

D hit 1,856 broad, 3,131 ordinary and 26 child queries. C hit zero
in every class. Neither walk stopped a child probe for low yield.
Both inputs had an empty zero-edge mask. The two fits changed S. D retained
its original D/L through 255 trial backend builds. C made 256 and
ended at **1.8469456501221166 / 1.1681926644849057**.

| Case | Pre-fit objective | After parameters | After branches | ML trials | Fit / total branch updates | Evaluations |
|---|---:|---:|---:|---:|---:|---:|
| D | -344852.95016180148 | -344851.09272373212 | -334910.52680929651 | 4296 | 98027 / 98156 | 1836009 |
| C | -344853.02789923135 | -344851.09114578622 | -334910.52352826321 | 4295 | 98013 / 98142 | 1847426 |

First-pass best objectives were -344845.70737205795 and
-344845.79358232068. Neither replay beat its branch-fitted incumbent.
The returned tree has new lengths and zero accepted topology moves.
The final joint ML objective is S + R with unit weights and zero prior.
R already includes the reported correction.

| Case | S | R | Correction | Returned objective |
|---|---:|---:|---:|---:|
| D | -309927.74912697164 | -24982.77768232489 | 0.4657621021663038 | -334910.5268092965 |
| C | -309927.74584555125 | -24982.777682711923 | 0.46579075739973663 | -334910.5235282632 |

Across the six timed and two warm-up pairs the final reconciliation
log difference was zero. Within each case, run JSON agreed after
excluding argument paths, wall budget timings, runtime seconds and
peak RSS. Timing counters matched. Returned Newick including lengths,
search JSONL, species quality and ordered SPR rank logs were byte-identical.
The first pass retained 41 SPR entries and the replay retained 38. Rank logs
concatenate the LF-terminated `pass=` and `rank ` lines, including
ordinal, source variant, S, R, correction, prior and objective.

Rooted and unrooted RF were **0 / 0** between A and B and against the
resumed start. Both returned **6 / 4** versus the fixture truth.
I checked 10,000 unique labels and compared the symmetric differences
of 9,998 non-root internal clades and 9,997 nontrivial splits, using
integer leaf sets and the smaller integer of each split and complement.
Branch optimization accounts for the differing returned lengths.

| Case | Returned tree SHA-256 | Trace prefix | Rank prefix | Panel audit prefix |
|---|---|---|---|---|
| D | `431002830e72d694cdf40ef254a084e578aade8675a4cc14fbd52d82d2d94783` | `cba4aa3cc6cfbdea` | `1a8a07e9d1def04d` | `0ad6f0b7eb5bc508` |
| C | `72c6fa70386cc8864a03ae690a2cd9be9a2d0095e00c655ca23ae19ad1151e16` | `8d81394ca49a3688` | `8b0efe9a475c48c3` | `0488cf585124c269` |

Warm-up audits matched every position in both passes, including both
1,024-position seeds. Each host-native audit contained 642,048 records
of two 64-bit IDs and two binary64 values, namely cut, target, protected
floor and midpoint (−∞ marks a drop). Each pass had 3,261 open floors.
All exploratory SPR lanes remained open.

Two additional candidate runs (DXB and CXB) checked 1,284,096
positions with independent cursors. A fresh unfiltered
`SprSequenceLikelihood::score` recomputed every inherited midpoint,
including seeds. All 35,489 retained midpoints agreed. A separate
backend worker evaluated each dropped tree view at the active rates.
Every rejection had S below its floor, a finite joint objective below
both incumbent and original recheck references, and all three components
below their frozen ranks by the required 10⁻⁶ band. There were **zero
false drops in 624,309 D and 624,298 C drops**, including 312,155
on the D replay with 5,013 hits. This checks screening against ordinary
midpoint and summed-history scoring. It does not refit rejected trees.

The X runs matched the warm-up panel files, rank logs, scientific
outputs and search charges. The extra cursor work raised the X
profiling counter `spr_candidates` from 642,048 to 1,286,144, including
two extra 1,024-position seeks. The audit never feeds scores back to
the search. All 18 processes exited 0 at the forced stop. No failures,
missing results or timeouts.

## Measurements

Shared macOS 27.0.1 (26A434), Darwin 27.0.0 arm64, macOS 27 SDK,
AppleClang 21.0.0 (clang-2100.3.34.2), CMake 3.31.8, C++20 Release
`-O3 -DNDEBUG`, ordered Apple transitions, native CPU double with
CPU double BEAGLE 4.1.0 verification at
`615c85312953c7febffc0d79b213d060e5302412`.
Both CLIs reported `0.1.61-dev commit=unversioned`.
Python 3.12.16 handled development setup, timing and checks only.

SHA-256 prefixes for the candidate patch, header and distributed control
are `74365f636c09b883`, `211490889a051d95` and `0f29b2505122c996`.
The measured control (`c49596f071a86e2e`) included one extra blank
context line at EOF. The distributed patch removes it and adjusts the
last hunk counts. In scratch, both versions applied with `patch -F0 -p1`
and produced byte-identical source files within each arm (A and B).
The A, B, unfiltered audit and candidate-only binaries start
with `fe11e60cdecedd9a`, `e90ffe6a69d120c7`, `e32ed8794025b93c` and
`407c74118e563f04` respectively. Scratch paths affect executable hashes.
The reduced alignment starts with `b5ac5141f4001358`.

Each row represents a fresh process. Rows 0 warmed both cases and
wrote panel audits. They overlapped setup, builds or tests. X rows
add unfiltered verification and can overlap other checks. Neither
set enters the paired estimates. Numbered pairs ran serially without
overlapping builds or tests from this experiment. The table is in
execution order. Starts are JST on 24 December 2026.

Wall times are **ns**, CPU user and system are wait4 **µs**, and
RSS is Darwin peak **bytes**. `wall` is launch through wait4. `search`
is CLI `wall_budget.search_seconds` rounded to ns. `scan` is first
SPR including recording. `fit` covers parameter and branch fits.
`spr` is replay SPR within `replay`, the NNI plus SPR rescoring path.
`h1` and `h2` time the respective hierarchy walks after floor vector
initialization. They include interval validation, query or lookup,
floor calculation and descent. Replay index construction precedes
the walk and is included in `spr`. `mid` is the inclusive native
`spr_midpoint_scoring` time. Timers overlap.

```csv
tag,start,code,wall,usr,sys,rss,search,scan,fit,spr,replay,h1,h2,mid
D0A,08:25:30.525133,0,52396939625,115851495,780666,890535936,49543275792,571126041,30794106458,629779542,1165597458,18830959,18849416,520380083
C0A,08:26:22.925227,0,52566130250,121908076,836524,1127350272,50570974875,641476333,27523817583,511982875,1045981584,18996584,18659500,493948001
D0B,08:27:16.493923,0,41280335167,104589668,550472,901218304,39049733125,536380584,24510274500,484638000,1008001292,18984208,1760041,395199083
C0B,08:27:57.784365,0,36144471208,94116443,493671,1116585984,34157613708,500780708,21460968375,489160875,1018276125,19036750,18313417,357503085
D1A,08:28:43.596774,0,34165382625,92037294,374136,1115045888,32191673417,416216084,19915910917,411152042,936632125,17908750,18442333,351671750
D1B,08:29:17.764060,0,34108602416,91614692,366390,1110179840,32100514166,402704417,19799924292,409325000,926517250,17749708,1552541,346745209
D2B,08:29:51.874744,0,34600044291,92820712,418944,1112178688,32619931083,494989584,19863101291,409497875,916917875,20334042,1716334,406131250
D2A,08:30:26.476850,0,35336629375,94588562,449915,1114062848,33332658625,436509334,20448804541,444977375,969753458,18750708,17966792,385267083
C1B,08:31:01.815782,0,34714660334,93395049,415997,1141325824,32657993166,432336959,20031975833,495729416,1024796542,18700541,22981791,406039918
C1A,08:31:36.532689,0,36358861083,95581719,509692,1109458944,34274969375,415497208,20678976375,472745750,1027695500,18426542,18623667,388674917
C2A,08:32:12.893727,0,45050460000,107800612,573740,1112801280,42970829208,450305958,24910891209,454917000,1013236833,18544917,18321500,407287251
C2B,08:32:57.946385,0,37285013292,98260181,469382,1154088960,35247647750,451982417,20918730000,458138375,1000651500,19240167,18799083,395216541
D3A,08:33:35.233828,0,35701970750,94897395,470267,1115963392,33652660750,436191292,21023261042,475611125,1048375250,18656125,19655709,393929458
D3B,08:34:10.938716,0,36956264750,96318140,685493,1105100800,34829020333,435101084,21947057417,448050209,985567833,19274583,1658125,379834000
D4B,08:34:47.897747,0,35777393083,95944980,500625,1127612416,33618106292,458094333,20671244959,432336459,970778042,19023666,1679375,372390415
D4A,08:35:23.677298,0,40456246458,101270941,617674,1097531392,38343639750,539684666,22558670167,482125834,1058500000,19465458,18229875,465504625
DXB,08:36:10.616265,0,54383515250,119662164,717686,1276870656,51874300708,6844456458,24035793334,7171448209,7772580083,18670750,1837625,1600220709
CXB,08:37:05.005193,0,62155192416,134856263,892181,1465729024,60064696834,6603283458,22392542250,6278451167,6851621625,19909125,18421000,1323842752
```

Arm medians are in seconds except peak RSS in GiB. Change is the
median of 100 × (B/A − 1) within pairs. The range covers individual
paired changes. CPU sums user and system. The two-pass SPR total adds
`scan` and `spr`. Scan + rescoring includes the repeated NNI pass as well.

| Case | Measure | A | B | Paired change | Range | B lower |
|---|---|---:|---:|---:|---:|---:|
| D | First walk | 0.018703 | 0.019149 | +1.21% | -2.27 to +8.44% | 2/4 |
| D | Replay walk | 0.018336 | 0.001669 | -91.18% | -91.58 to -90.45% | 4/4 |
| D | Both walks | 0.037206 | 0.020818 | -45.22% | -46.90 to -39.95% | 4/4 |
| D | First SPR | 0.436350 | 0.446598 | -1.75% | -15.12 to +13.40% | 3/4 |
| D | Replay SPR | 0.460294 | 0.420917 | -6.88% | -10.33 to -0.44% | 4/4 |
| D | Both SPR passes | 0.896645 | 0.886791 | -2.50% | -12.86 to +2.61% | 3/4 |
| D | Rescoring | 1.009064 | 0.948648 | -5.72% | -8.29 to -1.08% | 4/4 |
| D | Scan + rescoring | 1.445415 | 1.416288 | -3.03% | -10.59 to +0.40% | 3/4 |
| D | Fit | 20.736033 | 20.267173 | -1.72% | -8.37 to +4.39% | 3/4 |
| D | Search | 33.492660 | 33.119019 | -1.21% | -12.32 to +3.50% | 3/4 |
| D | Process | 35.519300 | 35.188719 | -1.13% | -11.57 to +3.51% | 3/4 |
| D | CPU | 95.203069 | 94.842630 | -1.18% | -5.34 to +1.72% | 3/4 |
| D | Peak RSS | 1.038010 | 1.034866 | -0.30% | -0.97 to +2.74% | 3/4 |
| C | First walk | 0.018486 | 0.018970 | +2.62% | +1.49 to +3.75% | 0/2 |
| C | Replay walk | 0.018473 | 0.020890 | +13.00% | +2.61 to +23.40% | 0/2 |
| C | Both walks | 0.036958 | 0.039861 | +7.84% | +3.18 to +12.50% | 0/2 |
| C | First SPR | 0.432902 | 0.442160 | +2.21% | +0.37 to +4.05% | 0/2 |
| C | Replay SPR | 0.463831 | 0.476934 | +2.78% | +0.71 to +4.86% | 0/2 |
| C | Both SPR passes | 0.896733 | 0.919094 | +2.51% | +0.54 to +4.48% | 0/2 |
| C | Rescoring | 1.020466 | 1.012724 | -0.76% | -1.24 to -0.28% | 2/2 |
| C | Scan + rescoring | 1.453368 | 1.454884 | +0.11% | -0.75 to +0.97% | 1/2 |
| C | Fit | 22.794934 | 20.475353 | -9.58% | -16.03 to -3.13% | 2/2 |
| C | Search | 38.622899 | 33.952820 | -11.35% | -17.97 to -4.72% | 2/2 |
| C | Process | 40.704661 | 35.999837 | -10.88% | -17.24 to -4.52% | 2/2 |
| C | CPU | 102.232882 | 96.270304 | -5.64% | -8.90 to -2.37% | 2/2 |
| C | Peak RSS | 1.034821 | 1.068886 | +3.29% | +2.87 to +3.71% | 0/2 |

The repeatable effect in D is local to the walk. B saved 14.67–17.38 ms
over both walks in all four pairs. The full two-pass SPR difference
ranged from 131.38 ms faster to 23.00 ms slower. D2 paid 58.48 ms more
on the first scan, only 1.58 ms of it in the walk. D4's 131.38 ms
two-pass advantage included a 93.11 ms reduction in inclusive midpoint
time. The same positions were filtered. D4 also spent 4.38 s less
fitting the sequence parameters, compared with 4.68 s less process time.

In C the second walk calls the same fresh path in both arms. Its
difference varied from 0.48 to 4.36 ms. In C2, inclusive sequence fitting
took 31.657 s in A and 23.983 s in B, accounting for 7.674 s of the
7.765 s process gap despite zero hits. RSS varied by more than the
record payload even in this case. No pair was discarded for noise.
These data support a reduction in repeated R work under matching rates.
They do not establish a general search speedup or a reliable RSS change.

## Reproduction

Start at the supplied project root with `CMAKE` set to CMake 3.31.8,
`BEAGLE` to the pinned source, `PY` to Python 3.12.16 and `F` to the
read-only directory containing `inputs.tar.gz` and `linux.json`.
All paths below the new temporary directory are disposable. The receipt
matched the [repository copy](clade-linux-20261224.json) byte for byte.
The two patches apply independently to A and the test build as shown.
Apply reuse before the control on B. Use the same Release flags throughout.

```sh
set -e
export P="$PWD" W="$(mktemp -d)"
export X="$P/benchmarks/streamed_spr" TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
export CLANG_MODULE_CACHE_PATH="$W/clang-cache" CMAKE BEAGLE PY F
CTEST="$(dirname "$CMAKE")/ctest"
cmp "$F/linux.json" docs/validation/clade-linux-20261224.json
for v in A B reuse
do
  mkdir "$W/$v"
  cp -R CMakeLists.txt cmake dependencies.lock.json src include tests examples assets schemas licenses README.md LICENSE THIRD_PARTY_NOTICES "$W/$v/"
  (
    cd "$W/$v"
    if [ "$v" != A ]
    then
      cp "$X/clade_rank_reuse.hpp" src/search/
      patch -F0 -p1 < "$X/clade_rank_reuse.patch"
    fi
    if [ "$v" != reuse ]
    then
      patch -F0 -p1 < "$X/clade_rank_control.patch"
    fi
  )
  "$CMAKE" -S "$W/$v" -B "$W/$v-out" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  "$CMAKE" --build "$W/$v-out" --parallel 4 --target aioi
done
"$PY" - <<'PY'
import hashlib, os, pathlib, tarfile
archive = pathlib.Path(os.environ["F"]) / "inputs.tar.gz"
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(archive) as src:
    assert all(m.isfile() or m.isdir() for m in src)
    src.extractall(pathlib.Path(os.environ["W"]) / "inputs", filter="data")
PY
cat > "$W/run.py" <<'PY'
import os,pathlib,json,datetime,time,subprocess,sys,hashlib
W=pathlib.Path(os.environ['W'])
os.chdir(W/'inputs')
name='resume-large-x1-b-dna'
folder=pathlib.Path(name)
fasta=folder/'64.fa'
if not fasta.exists():
    lines=(folder/'alignment.fa').read_text().splitlines()
    assert len(lines)==20000 and all(len(s)==1536 for s in lines[1::2]) and len(set(lines[::2]))==10000
    fasta.write_text("".join((s if s.startswith(">") else s[:64])+"\n" for s in lines))
assert hashlib.sha256(fasta.read_bytes()).hexdigest().startswith("b5ac5141f4001358")
plan=json.loads((pathlib.Path(os.environ['F'])/'linux.json').read_bytes())['cli_plan_examples'][name]
for tag in sys.argv[1:]:
    arm=tag[-1]
    d=1.84687 if tag[0]=='D' else 1.84
    pathlib.Path('dna.json').write_text(json.dumps(dict(duplication=d,transfer=0,loss=1.1681)))
    out=W/tag
    out.mkdir()
    args=plan[1:]
    def setopt(key,val):
        args[args.index('--'+key)+1]=str(val)
    setopt('prefix',out/'run')
    setopt('profile-timing',out/'timing')
    setopt('progress-log',out/'progress')
    setopt('progress-interval',2)
    setopt('alignment',fasta)
    setopt('max-wall-seconds',240)
    setopt('max-evaluations',20000000)
    setopt('branch-optimization','on')
    setopt('parameter-mode','ml')
    setopt('reconciliation','DLX')
    args.extend(['--sequence-seed','off'])
    env=os.environ.copy()
    if tag[1] in '0X': env['AIOI_RANK_AUDIT']=str(out/'audit')
    (out/'args').write_text(json.dumps(args))
    with (out/'log').open('w') as log:
        start=datetime.datetime.now().isoformat()
        print(tag,start,flush=True)
        t=time.perf_counter_ns()
        proc=subprocess.Popen([W/(arm+'-out')/'aioi',*args],stdout=log,stderr=log,env=env)
        _,status,u=os.wait4(proc.pid,0)
        ns=time.perf_counter_ns()-t
        proc.returncode=os.waitstatus_to_exitcode(status)
        data=[start,proc.returncode,ns,round(u.ru_utime*1e6),round(u.ru_stime*1e6),u.ru_maxrss]
        (out/'time').write_text(json.dumps(data))
        print(tag,data,flush=True)
        assert proc.returncode==0
    print(''.join(l for l in (out/'log').read_text().splitlines(True) if l.startswith(('pass=','same_R=','hierarchy_ns','replay_spr','fit_ns','scan_ns'))),flush=True)
PY
"$PY" "$W/run.py" D0A C0A D0B C0B
"$PY" "$W/run.py" D1A D1B D2B D2A C1B C1A C2A C2B D3A D3B D4B D4A
```

Run the extra unfiltered checks after timing. The control gained this
compile-time-only audit after the timed build. Removing that conditional
block reproduced the timed source byte for byte. Define it locally in
the scratch translation unit to preserve the usual CMake flag checks.

```sh
(
  cd "$W/B/src/search"
  mv nni.cpp nni.before
  ( echo '#define AIOI_RANK_CHECK_DROPS' && cat nni.before ) > nni.cpp
)
"$CMAKE" --build "$W/B-out" --parallel 4 --target aioi
"$PY" "$W/run.py" DXB CXB
for c in D C
do
  cmp "$W/${c}0A/audit" "$W/${c}0B/audit"
  cmp "$W/${c}0A/audit" "$W/${c}XB/audit"
  for dir in "$W/$c"[0-4X][AB]
  do
    for file in run.gene_tree.nwk run.search.jsonl run.species_quality.used.tsv
    do
      cmp "$W/${c}0A/$file" "$dir/$file"
    done
  done
done
```

Use the separate candidate with the original search control flow for
the native tests. Only this build and the sanitizer build run the
expanded boundary test.

```sh
"$CMAKE" --build "$W/reuse-out" --parallel 4 --target \
  aioi_spr_boundary_tests aioi_spr_stream_tests aioi_spr_compatibility_tests \
  aioi_spr_dtl_neighborhood_tests aioi_parallel_spr_reconciliation_tests \
  aioi_candidate_selection_tests aioi_sequence_candidate_tests aioi_rate_reuse_tests \
  aioi_inside_reuse_tests aioi_cpu_budget_tests aioi_memory_budget_tests
"$CTEST" --test-dir "$W/reuse-out" -V -R '^(spr_boundary|dlx_contract|spr_stream_correctness|spr_public_compatibility|spr_dtl_neighborhood|parallel_spr_reconciliation|candidate_selection_correctness|sequence_candidate_correctness|rate_reuse_correctness|inside_reuse_correctness|cpu_budget_correctness|memory_budget_correctness)$'
"$CMAKE" -S "$W/reuse" -B "$W/san" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_SANITIZERS=ON
"$CMAKE" --build "$W/san" --parallel 4 --target aioi_spr_boundary_tests
UBSAN_OPTIONS=halt_on_error=1 "$CTEST" --test-dir "$W/san" -V -R '^spr_boundary$'
```

## Verification and limits

All three scratch layouts applied at zero fuzz. The test build used
the candidate alone. The integrated source, spec bundle, public CLI
and native dependency graph remain untouched in this project.

Release passed **12/12 targeted native CTests** in 95.13 s,
including `spr_boundary` in 14.17 s. They checked 1,812,566 sequence
candidates, 10,000 move and rollback sequences, 1,068 rate reuse
cases and 5,762 ordered selections. The Release build emitted the
same warning counts by file and diagnostic as the original build.
The separate Release build with AddressSanitizer and
UndefinedBehaviorSanitizer passed `spr_boundary` in 81.81 s,
with the same hit and rejection counts and no sanitizer diagnostics.

The expanded `spr_boundary` uses the actual hierarchy and bound.
A 127-edge group capped on recording opens below the parent on replay
after a rank change. The first panel hits 1/7 and freshly evaluates
the six missing queries. The next hits 7/7. Every observed upper
matches a direct query bit for bit. The fresh and cached floors agree.
Tests also change just the cut, just the target, one ULP of loss,
the context owner, source and length, NNI prefix, stream size,
panel start and η including signed zero. An uncertified standalone
bound cannot authorize replay.

The independent 4,096-tip cursor test deliberately invokes the hierarchy
below the production admission size. It tests 18,323 positions per
pass including 1,024 seed moves. Across the three passes the cache
hit 124/124, zero with a changed D/L of 0.37/0.53, then 124/124.
The changed-rate pass recorded 400 queries at the original rates.
The ordinary unfiltered cursor found **zero false drops among 26,871**
(8,959 + 8,953 + 8,959). All protected positions, retained midpoints
and ordered joint and component heaps passed. Existing tests retain
the 8,192-tip isolated-zero fixture, fallback and budget checks.

**Limits for the next run.** This one reduced-site prefix does not
measure natural stall frequency, the fraction of recordings never
read, memory at the cap, late panels, full 1,536-site DNA, free T or
other models. Full scans can exhaust the store. Future integrated
measurements should track these cases, hit rates, allocation cost
and whole-search wall and peak RSS. No full native suite, Python
oracles, TSan, allocation fault injection or full-cap stress test
ran here. Linux jobs, the standing five-method benchmark on the
actual integrated binary and implementation status belong to the
parent task. No production or publishing work is included.
