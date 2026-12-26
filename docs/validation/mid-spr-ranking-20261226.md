# Exact SPR ranking on medium gappy families

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `8d396cdd`
· M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16
· RQ-04–05, 08–12, 16–18, 20

A is the supplied source. B adds only the
[standalone patch](../../benchmarks/streamed_spr/mid_spr_ranking.patch).
Patch SHA-256 is
`bf1769162de64dd4b741a2d391c5ff495407185f3fa2bcb29556ba762e4dc0de`.

**The 504-tip synthetic searches used 21.5–23.2% less CPU for LG+R4
and 23.1–26.9% less for GTR+R4.** LG midpoint wall time fell 18.8–19.9%
across the two orders. DNA midpoint time changed direction. All five
pairs matched on the fitted state, ordered trace and charged work.

Elapsed time varied too much to infer a general speedup. LG went from
2.4% faster to 5.3% slower. DNA ran faster in both pairs but the
candidate's CPU-to-wall ratio nearly doubled between runs. The 408-tip
LG control used 105 MiB more peak memory. This is a candidate for
Linux validation on real families.

## Matched work

Results are A → B. Percentages are 100 × (B/A − 1). Each arm ran in
a fresh process, serially on a shared host without affinity. The first
automatic pair warmed each input for its reverse-order repeat. Both
pairs are shown. The smaller fixed-η case is a single dispatch check.
Development trials with overlapping work or earlier builds are excluded.

Wall time spans launch through exit using `perf_counter`. Darwin
`wait4` supplies child user plus system CPU and peak RSS in bytes
(divided by 2²⁰ for MiB). Midpoint is inclusive wall time from
`spr_midpoint_scoring`.

All runs reached the seven-round cap per stage with exit 6,
`budget_exhausted`, a feasible incumbent and one final verification.
Automatic DTLX ran seven boundary and seven main rounds under a shared
10¹² evaluation limit. These are matched search prefixes. No stopping
rule changed.

| Case | η flag | Order | Wall s | CPU s | Midpoint s | Peak MiB |
| --- | --- | --- | --- | --- | --- | --- |
| aa408 | `fixed:0.4` | BA | 135.05 → 79.86 (-40.9%) | 243.11 → 169.10 (-30.4%) | 64.44 → 25.41 (-60.6%) | 2124.1 → 2229.2 |
| aa | `auto` | AB | 213.76 → 208.54 (-2.4%) | 440.29 → 345.49 (-21.5%) | 85.15 → 69.15 (-18.8%) | 1329.0 → 1326.5 |
| aa | `auto` | BA | 154.21 → 162.43 (+5.3%) | 430.00 → 330.27 (-23.2%) | 56.97 → 45.65 (-19.9%) | 1330.5 → 1329.1 |
| dna | `auto` | BA | 246.51 → 237.12 (-3.8%) | 427.59 → 329.01 (-23.1%) | 64.41 → 94.33 (+46.5%) | 2323.3 → 1485.8 |
| dna | `auto` | AB | 236.21 → 114.62 (-51.5%) | 411.68 → 301.08 (-26.9%) | 72.16 → 40.90 (-43.3%) | 1419.7 → 2104.0 |

| Case | Rank rejections A → B | Proved conflicts A → B | Early LG targets A → B | Charged evaluations | Topology candidates |
| --- | --- | --- | --- | --- | --- |
| aa408 | 0 → 554,270 | 62,235 → 62,235 | 0 → 94,455 | 857,577 | 720,415 |
| aa | 844,636 → 1,667,528 | 252,287 → 252,287 | 0 → 159,098 | 2,503,007 | 2,171,024 |
| dna | 0 → 857,180 | 0 → 171,990 | 0 → 0 | 2,702,920 | 2,176,150 |

| Case | Sequence | Reconciliation | Joint | Verifier difference | Tree / trace SHA-256 prefixes |
| --- | --- | --- | --- | --- | --- |
| aa408 | -58182.9855093623 | -1635.0972099317 | -59818.0827192940 | 0 | `c7f953e3929b` / `199dc784e2da` |
| aa | -67199.3365361026 | -2252.2563780936 | -69451.5929141961 | 0 | `8dd4ab75a946` / `f894769e8491` |
| dna | -103550.6694023413 | -2325.4394106580 | -105876.1088129994 | 0 | `e56977efd4bb` / `a099e3eab29b` |

Early LG targets overlap the rank rejections. Lookahead generates
extra moves in `spr_candidates`. The denominator is `search.evaluations`.

Across arms and repeats the run report, diagnostics and stdout matched
as parsed JSON excluding only argv[0], elapsed seconds and peak RSS.
This includes fitted Q, reconciliation state, η, scores, solver checks,
budgets and all 28 warnings about bounded optimization, traceback,
shortlists, default quality and complete detection in 24 species.
Stderr was empty. Newick, search JSONL and used quality TSV matched
byte for byte. Hashes are abbreviated and scores rounded for display.
Timing profiles and progress timestamps are outside the comparison.

## Where the work changed

The automatic LG runs kept 17,111 ordinary sequence calls and
2,143,674 graft scores. B ruled out 822,892 additional placements.
The grouped η = 0 screen was already active. In AB then BA order
that boundary stage took 79.55 → 90.59 and 67.28 → 81.50 wall
seconds. The main stage took 132.71 → 116.11 and 85.82 → 79.78.
Main CPU fell from 288.25 to 183.73 and 278.31 to 172.59 seconds.
The slower boundary stage offset most or all of the main wall
saving. These stage intervals use the matched `search_start` and
`search_end` records in progress.jsonl.

In automatic DNA, `sequence_evaluate` calls fell from 195,323 to
23,333. The difference is exactly the 171,990 proved conflicts.
The two arms scored 1,150,372 DTL grafts each. DNA can spend more
time in `spr_midpoint_scoring` because the bound measures a residual
and checks scales before scoring survivors. That timer covers the
sequence fill across both stages and excludes ordinary rechecks.

In BA then AB order ordinary DNA sequence time fell from 113.56 to
44.08 and 104.80 to 21.40 seconds. Boundary CPU fell from 147.25 to
81.44 and 136.02 to 71.35 seconds. Main CPU fell from 279.20 to
246.44 and 274.66 to 228.70. B used 1.39 then 2.63 CPU seconds per
wall second against 1.73 then 1.74 for A. The two B runs made the
same 65 midpoint calls. Neither the 51.5% wall drop nor the opposing
midpoint deltas isolate an algorithmic speedup.

DNA peak RSS changed by −838 and +684 MiB. At boundary exit the
progress records show 600 → 505 and 603 → 533 MiB. Both high peaks
appeared later, during the main search in one arm of each pair.
No consistent whole-process memory saving follows.

## Dispatch

A already has the [medium worker policy](midsize-spr-workers-20261220.md),
[shortlist and site order](midsize-spr-bounds-20261220.md) and
[grouped zero-edge screen at η = 0](zero-edge-panels-20261220.md).
The patch targets adaptive binary full-pattern FreeRate R4 with a
finite incumbent, 400–999 tips, eight requested SPR workers,
and no MAD rooting, local MSC, explicit RAM plan or CPU cap. No changes to the
8,192+ paths are required.

* **Unbatched DNA** can avoid a full sequence recheck of a
  negative-infinity midpoint if zero-length paths force incompatible
  masks at a positive-weight pattern. This covers local and broad
  scans, including positive η. The 64 MiB mask limit and sibling
  exception still apply. A length of 1e-6 is positive. Neutral
  attachments keep their own arithmetic. The mask cache expires
  before refitting and replay.
* **Unrestricted unbatched DNA at η = 0 and grouped LG at η > 0**
  can use guarded rank bounds. This needs refinements, a fully
  funded first ranking, a sequence workspace and the existing
  undated graft scorer at the current η with its cache, work and
  species limits. A separate parallel DTLX cursor is ineligible.
  Positive-η unbatched DNA gets no new rank bound. At 400–499 tips
  positive LG may get its first batch through graft admission alone.
  B still requires independent sequence admission to batch replay.

## Why a placement can be rejected

Start with 8,192 positions and use up to 131,072 once the three
prefixes fill. Let R be the inherited graft score and J, S, C the
worst retained joint, sequence and reconciliation values. Only
finite R below C − 1e-6 can open a sequence floor of
`min(S, min(incumbent, J) − prior − R) − 1e-5`. Thresholds can only
improve. Rejection must clear the rounding pad as well. Preserve
stable ordinals including the NNI prefix, four exploratory positions,
smaller-tree near ties, fitted trees in place and possible greedy
improvements. Conflicts receive an explicit score and can rank on
reconciliation. Contender, group and final verification still run.

The [residual ceiling](clade-zero-20261224.md) uses each rate's peak
stem value and sums all four terms. The [LG bound](wide-spr-certificates-20261225.md)
can subtract a downward-rounded loss for one class when two unchanged
sisters guarantee mass on a weaker state. It needs at least 8,192
pending moves, 128–8,192 patterns, eight active lanes, finite floors
and the 64 MiB cut penalty and 128 MiB hint limits. Dense rows per
block avoid adding the optional 1 GiB site bank. Survivors sum in
the original order.

Check nearest rounding, gradual underflow, weights and frequencies
≥ 1e-5. Require positive full and half projections with entries
≥ 1e-12, diagonals ≥ 1e-5 and column sums ≤ 1.000001 (also ≥ 0.999999
on all-positive trees). Check the fused edge or recognize two
identities. Require log reversal plus split slack below 0.5.
A positive stem supplies every state even at an identity target.
For an identity stem and positive target, taking the peak stem
state gives at least 1e-5 × (1e-12)² from its frequency and both
halves. Two identities stay open unless a conflict is proved.
If any site's ceiling fails to exceed 2⁻¹⁹⁰ times the path peak
bound after suppression, keep the whole cut open. This uses the
existing binary64 and libm assumptions.

Rebuild the guard for each fitted generation. Lookahead respects
remaining work. Readout charges each position, polls deadlines and
caps skipped runs at 1,024 or before a fitted position. Failed
admission keeps the ordinary path. Allocation or thread resource
failure in a guarded fetch discards speculative work and resumes
at the same readout position.

## Checks and follow-up

A clean application reproduced all five patched files byte for byte
without offsets or fuzz. Both builds emitted the same 100 compiler
warning messages, mainly conversions and shadowing. All 34 selected
CTests passed on B in 79.72 s with no test warnings. The two new
regressions also passed in the first 22-test run (29.04 s).

* `sequence_candidate_correctness` checks two passes over 24,577
  placements per model at 504 tips and 131 sites. Across 98,308
  decisions survivors must equal unfiltered midpoints bitwise and
  rejections must clear the floor by more than 1e-6. Cases cover gaps,
  repeated weights, zero and 1e-6 lengths, neutral moves, conflicts,
  protected ranks, LG early rejection and a short last block. It
  checks wall interruption and refusal under CPU or memory budgets
  and for an unsafe 1e-18 edge.
* `spr_boundary` compares seven and eight requested workers in a
  512-tip local DNA search with a fixed substitution callback.
  Only eight uses the new conflict check. Trace, scores, tree and
  charges must match, with no rank rejections.

The [Linux searches](handoff-linux-20261225.md) and
[endpoint trees](handoff-endpoints-20261226.md) are separate work.
The approved archive passed SHA-256 verification before safe extraction
and supplied only large cases. No raw empirical data were used.
Linux, real families, full suite, five-method comparison and
implementation status remain with the parent run.

## Reproduction

Use a clean source A at the stated snapshot, a disposable copy B,
two empty build directories and a separate scratch directory.
Set BEAGLE to the local source at
`615c85312953c7febffc0d79b213d060e5302412`.
Darwin 27.3.0 arm64, AppleClang 21.0.0, CMake 3.31.8, BEAGLE 4.1.0
pre-release CPU-Double, Python 3.12.16 and NumPy 2.5.4 were used.
Use absolute paths for the shell variables naming files or directories.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd "$B" && patch -p1 -F0 < "$A/benchmarks/streamed_spr/mid_spr_ranking.patch")
build_release() {
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_BUILD_BENCHMARKS=ON \
        -DAIOI_ENABLE_REFERENCE_TESTS=OFF
}
build_release "$A" "$BUILD_A"
cmake --build "$BUILD_A" --parallel 4 --target aioi
build_release "$B" "$BUILD_B"
cmake --build "$BUILD_B" --parallel 4
tests='spr|candidate|dtl_graft|cpu_budget|memory_budget|streaming_allocation'
tests="$tests"'|progress|timing|analysis_contract|ml_bounds|sequence_transaction'
tests="$tests"'|sequence_allocation|sequence_workspace|dtlx_cache_failure'
tests="$tests"'|leaf_projection|edge_exact|aa_correctness|terminal_nni|mad_rooting'
tests="$tests"'|optimizer_workspace|sequence_specialization|sequence_branch'
tests="$tests"'|rate_reuse|inside_reuse'
ctest --test-dir "$BUILD_B" --parallel 4 --output-on-failure -R "$tests"
```

Save as `generate.py` in scratch. Each invocation resets the generator.
The starting tree follows the simulation splits. Rates vary across
sites, gaps occur in runs and at individual sites, and the mapping
cycles through 24 species. These are synthetic stress cases with
simple random replacements. They do not model a specific family.

```python
from pathlib import Path
import numpy as np,sys
d=Path(sys.argv[1])
n,L=int(sys.argv[2]),int(sys.argv[3])
alphabet=np.array(list(sys.argv[4]))
r=np.random.default_rng(216)
d.mkdir()
def tree(names):
    k=len(names)//2
    return names[0] if k==0 else '('+tree(names[:k])+','+tree(names[k:])+')'
species=['s'+str(i) for i in range(24)]
(d/'species.nwk').write_text(tree(species)+';\n')
rate=r.choice([.05,.3,1.,2.65],L)
rows=[]
lengths=[]
def grow(lo,hi,a):
    b=float(r.choice([1e-6,1e-6,.015,.06,.16]))
    lengths.append(b)
    a=np.where(r.random(L)<1-np.exp(-rate*b),r.choice(alphabet,L),a)
    if hi-lo==1:
        mask=(r.random((L+16)//17)>.46).repeat(17)[:L] | (r.random(L)<.1)
        rows.append('>g%d\n%s\n'%(lo,''.join(np.where(mask,'-',a))))
        t='g'+str(lo)
    else:
        m=(lo+hi)//2
        t='('+grow(lo,m,a)+','+grow(m,hi,a)+')'
    return t if hi-lo==n else t+':'+str(b)
(d/'start.nwk').write_text(grow(0,n,r.choice(alphabet,L))+';\n')
(d/'alignment.fa').write_text(''.join(rows))
(d/'mapping.tsv').write_text('gene\tspecies\n'+''.join('g%d\ts%d\n'%(i,i%24) for i in range(n)))
print(d.name,n,L,lengths[1:].count(1e-6),''.join(rows).count('-')/(n*L))
```

```sh
cd "$SCRATCH"
python3 generate.py aa408 408 503 ARNDCQEGHILKMFPSTWYV
python3 generate.py aa 504 501 ARNDCQEGHILKMFPSTWYV
python3 generate.py dna 504 1503 ACGT
```

SHA-256 covers the concatenated bytes of species.nwk, start.nwk,
mapping.tsv and alignment.fa in that order.

| Case | Gaps | Edges at 1e-6 | SHA-256 |
|---|---|---|---|
| aa408 | 58.59% | 330 | `00996f4060f7332f094b6a483a86f9d7c84735a728b2d2a7d1a69adbe844ef23` |
| aa | 58.59% | 439 | `0e7c45d05eb3ce8c109dee91439c0b47d738a7c10b140e33ee067a39fb0c2958` |
| dna | 58.89% | 430 | `8be197055f155ee1947efdfef5155dffeb97953afdff84bcf161c3117ea2e891` |

Run in a fresh directory for every arm. Set BIN to the respective
`aioi`, F to the case directory and ETA as in the table.
Use `aa LG+R4 on` or `dna GTR+R4 off` for TYPE, MODEL and BATCH.

```sh
"$BIN" infer --species-tree "$F/species.nwk" --gene-tree "$F/start.nwk" \
    --mapping "$F/mapping.tsv" --alignment "$F/alignment.fa" \
    --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
    --parameter-mode ml --x-rate "$ETA" --threads 8 --seed 0 \
    --root-search all --root-support off --traceback-mode off \
    --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
    --spr-stop-gain 1 --spr-batching "$BATCH" --nni-batching off \
    --sequence-seed screened --max-evaluations 1000000000000 --max-rounds 7 \
    --profile-timing timing.json --prefix aioi --progress-log progress.jsonl \
    --progress-interval 10 --freerate-scale-step off
```
