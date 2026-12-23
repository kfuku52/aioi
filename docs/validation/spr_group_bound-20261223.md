# A shared sequence ceiling for sibling SPR targets

December 23, 2026 · main 196bed8d · aioi 0.1.60-dev · scratch experiment

**Keep this experimental.** A single conditional ceiling can eliminate both
placements before scoring their first exact site block. On the 256-tip X1
subsets it saved 40% of the DNA and 35% of the protein midpoint block work.
Most of those placements also lost to the existing filter after some exact
work. On 10,000 tips with 64 DNA sites and positive transfer the new pass
saved two additional complete scores in the joint scan and none in the
ranked scan. Both took longer overall. Every exclusion checked by full
scoring passed.

The [driver](../../benchmarks/streamed_spr/spr_group_bound.cpp) requires
the [scratch patch](../../benchmarks/streamed_spr/spr_group_bound.patch).
The original source and production dispatch remain unchanged. This tests
the inherited-branch, fixed-root part of M4. It makes no inference or
convergence claim.

## What the comparison measures

A uses the native unrestricted `SprCandidates` order, exact reconciliation
and `SprSequenceLikelihood::filter`. B adds the pair test inside the same
workspace, after any existing [target penalties](conditional-spr-bounds-20261220.md)
and before [ordered site blocks](ordered-spr-blocks-20261220.md). Both use
the same executable. Neither arm changes the radius, candidate identities,
model, site sums or order of readout.

The [positive-η path](positive-eta-spr-filter-20261219.md) computes
reconciliation **before** sequence scoring. The X1 graft traversal shares
outside rows, rotated joins and bypass terms. The large factored backend
also reuses equivalent cuts and mapped sister shapes. A bound on an
ordinary join alone would miss positive bypass contributions and could
discard a reconciliation-only nominee. This trial keeps the full
reconciliation, including ascertainment and label factors, and bounds the
remaining sequence work. At T = 0, L > 0 the large positive-transfer graft
workspace is unavailable. The driver uses ordinary scalar candidate-view
reconciliation there. The lossless disjoint-species rule does not apply.

The model has D = 0.1, adjustable T, L = 0.2, detection one, uniform origin,
fixed η = 0.35 with GTR+R4 or 0.45 with LG+R4, default substitution
parameters and zero prior. There is no MAD or local MSC term. The trial
isolates the filter even below the normal search dispatch thresholds.
It excludes fitting, rerooting, rescoring of fitted moves and prior NNI
entries. The [root study](ordered-dtlx-roots-20261220.md) uses the same
X1 inputs but varies η and the root.

## Why the pair shares an upper bound

Consider the two child edges of an unchanged parent p. Work at one
pattern and rate class. Choose s by the largest first-class inside entry
at p. Any choice works. Write I for an inside row, P for the full edge
transition, F = P I for its projection and H for the half transition.

1. For node v below parent state b the conditional mass on s is
   Kᵥ(b,s) = Pᵥ(b,s) Iᵥ(s) / Fᵥ(b). Starting at p, take a path of one,
   two or three edges upward. At the top edge take the minimum K over
   every b. Multiply by K(s,s) on the lower edges. This bounds the mass
   of an all-s path from below for any outside message. Take the largest
   of the available lower bounds to obtain h ≤ Pr(p = s).
2. For either target t, the part with p and the new midpoint both in s
   supplies a factor Hₜ(s,s) (Hₜ Iₜ)(s) / Fₜ(s) relative to the old
   edge given p = s. Multiply h by the smaller of these two factors,
   clipped at one. Thus one certificate covers both edges. The table
   stores one state and four class-specific downward-rounded masses per
   parent and pattern. It is reusable across cuts on this source tree.
3. Let A be the summed log reversal allowance above the target, B the
   log split allowance from the existing matrix check. The unstemmed
   split sum is at most exp(A+B) times the residual class likelihood.
   The all-s contribution can lose at most a factor exp(−A) on reversal.
   Thus the certified fraction of the padded sum can use a multiplier
   exp(−2A−B). Require A+B ≤ 10⁻⁶ on **both** edges and subtract 10⁻⁵
   from each mass before flooring to units of 1/256, clamping below at
   zero. This covers that multiplier and leaves numerical headroom.
4. With residual class weight wₖ including the mixture weight, maximum
   stem value Mₖ, actual value Sₖ(s) and certified fraction qₖ, replace
   the shared peak Σ wₖ Mₖ by Σ wₖ [Mₖ − qₖ (Mₖ − Sₖ(s))].
   Compute the fractional loss against the peak, then the weighted log
   reduction. Sum nonnegative reductions, testing every 32 patterns.
   An early stop leaves the unused reductions at zero. Restore the larger
   of the two path and summation allowances for the reported ceiling.

Only two requested targets of the same cut and panel with finite protected
floors can form a pair. A suppressed parent, changed enclosing row, root
pair, failed matrix check or already eliminated target prevents pairing.
An edge needed for surviving descendants still propagates its outside row.
There is no addition of overlapping savings from the old conditional test
and the new one. The code subtracts 10⁻¹² from usable fractional cost
coefficients and 10⁻¹⁰ from usable log reductions. Bad or tiny ratios
contribute no guaranteed mass. The test keeps the existing 10⁻⁴ plus
magnitude padding and a further 10⁻⁷ comparison margin. Nonfinite ceilings
abstain. The proof uses nonnegative likelihood arithmetic. Floating-point
padding is empirical, without a directed-rounding proof.

The scratch path requires positive lengths, nearest rounding, no fast
math, no active time or memory limit, at most 8,192 patterns and at most
128 MiB for the mass table. Per-cut costs use four doubles per state and
pattern plus a slack vector. Reports and the driver's per-move rows add
memory. The 128 MiB cap applies only to the shared table.

## Ordering and guards

`joint` tests the capped pass with floor incumbent − reconciliation − 10⁻⁵.
`rank` samples a prefix of a funded, compact adaptive scan with eight
refinements. It snapshots the 8/4/4 joint, sequence and reconciliation
heap thresholds before each panel. All must be full and finite. The
reconciliation score must trail its cutoff by more than 10⁻⁶. The floor
is the smaller of the sequence cutoff and min(incumbent, joint cutoff)
minus reconciliation, with 10⁻⁵ subtracted from that smaller value.
Four exploration positions use the full neighborhood's quarter ordinals.
Nonfinite reconciliation keeps an open floor. A group must lose against
**both** floors. One excluded move still charges one position. No panel
extends past the requested prefix. The native graft backend can prepare
whole cuts internally.

To omit a group **before reconciliation**, protect exploratory and
fitted positions and abstain on numerical uncertainty. Let I be the
incumbent and J, S, R the full, finite joint, sequence and reconciliation
cutoffs. This zero-prior `rank` scan needs padded bounds on the group maxima
such that `U_R < R − 10⁻⁶`, `U_S < S − 10⁻⁵` and
`U_J < min(I, J) − 10⁻⁵`. The sum `U_S + U_R` bounds the maximum joint
score. A joint bound alone cannot rule out either component nominee.
The first 160,000 ranked DNA positions had empty heaps at panel entry,
so none qualified. In `joint` mode only `U_J < I − 10⁻⁵` is needed.
This patch supplies only the sequence bound and skips no reconciliation.

The driver checks the ordinary recheck band of 10⁻⁶, improvements over
the incumbent by more than 10⁻⁸, ordinal tie breaks and insertion-time
near ties within 10⁻⁶. It uses the production heap comparator. A truncated
rank run reports diagnostic prefix heaps only. It never commits a winner
or uses an unfinished ranking to refine a tree.

## Checks on macOS

Release build on arm64 macOS 27.0.1, AppleClang 21.0.0.21000334, CMake
3.31.8, pinned CPU BEAGLE, three build jobs. Applying the patch to a
second clean disposable copy reproduced the tested sources. The rebuilt
`probe --self-test` returned 0 in 2.19 s with a 40 s timeout. Six targeted
CTest cases passed in 31.35 s, covering sequence candidates, parallel SPR
reconciliation, the DTL neighborhood, stream, public compatibility and
selection. No full CTest or reference suite was run.

After timing, the driver gained a guard to keep the floor open if a graft
fails and ordinary evaluation recovers. No positive-transfer run reported
a scalar fallback. Zero transfer uses the scalar backend throughout.
With this guard the self-test passed in 3.47 s. All four ordinary audits
reproduced their TSV files byte for byte, and all six scaled `verify`
workloads reproduced the original work counts and bound checks. A separate
523-move test at T = 0.06 confirmed BA then AB execution.

The self-test used a deterministic 64-tip, eight-species DNA tree, uneven
lengths and ambiguous observations. It checked all 14,620 unrestricted
moves at T = 0.1 and 0 on 201 sites against unfiltered midpoint scores
and ordinary candidate-view likelihoods. Both runs tested 5,545 pairs,
removed 5,543 and preserved the four exploratory positions. On a
729-position single-block prefix at T = 0.04, A dropped 212 and B dropped
574. Those 362 additional exclusions were required for the test to pass.
It also checks a partial final panel, tied and near-tied floors, nonfinite
floors and the CPU guard.

The four source files per X1 fixture matched the
[input inventory](ordered-dtlx-roots-inputs-20261220.json) by SHA-256.
For reduced trees we kept the first N postorder gene tips and induced the
species tree on their mappings, suppressing unary paths by adding lengths.
Site prefixes take the first columns before compression. All scaled
comparisons use actual moves on the resulting tree.

### Ordinary likelihood replay

For each 128-tip, 192-site input we ran `audit` over 7,501 moves, panel
2,048, ranked, eight workers requested. All 30,004 full rows agreed with
ordinary evaluation within 2.92 × 10⁻¹¹ for sequence and 2.85 × 10⁻¹³ for
reconciliation. A separate sort of the TSV rows reproduced the three
prefix memberships and checked every drop against its floor. B had zero
false exclusions. All surviving scores, flags and ordinals agreed exactly
with the unfiltered arm. The table gives prefix maxima only.

| X1 | T | Finite floors | Pairs removed / tested | A and B drops | Best ordinal | Joint log L |
|---|---:|---:|---:|---:|---:|---:|
| B DNA | 0.1 | 5,438 | 2,387 / 2,404 | 5,342 | 1,006 | −12442.954892 |
| B DNA | 0 | 5,438 | 2,388 / 2,404 | 5,343 | 1,006 | −12426.610306 |
| A AA | 0.1 | 5,449 | 2,327 / 2,329 | 5,436 | 4,702 | −13882.219520 |
| A AA | 0 | 5,449 | 2,327 / 2,329 | 5,437 | 4,702 | −13865.674683 |

### Paired work and time

For each workload we excluded one `verify` warmup from the timings, ran
six pairs alternating AB and BA, then used fresh processes for peak RSS.
All 36 pairs completed. The warmups replayed every position with full
site scoring and the same exact reconciliation backend. No bound violation
or false exclusion occurred. Each tested pair represents two eligible
targets after the original first-pass checks. Pair drops count **early**
rejections. The difference in final drop counts measures **additional**
exclusions. Midpoints count target × site-block evaluations, excluding
ancestor-only propagation.

| Case | Moves / possible | Finite floors | Pairs removed / tested | Final drops A → B | Midpoints A → B | Smallest upper − full |
|---|---:|---:|---:|---:|---:|---:|
| DNA 128, 1 or 8 | 12,289 / 61,292 | 8,184 | 3,678 / 3,698 | 8,174 → 8,174 | 160,980 → 109,436 | 229.32 |
| DNA 256 | 24,577 / 253,044 | 18,424 | 8,492 / 8,500 | 18,411 → 18,411 | 275,516 → 164,777 | 345.26 |
| AA 256 | 24,577 / 253,444 | 18,429 | 8,418 / 8,439 | 18,414 → 18,414 | 501,175 → 326,448 | 163.18 |
| DNA 128, T = 0 | 12,289 / 61,292 | 8,184 | 3,681 / 3,698 | 8,174 → 8,174 | 159,613 → 109,317 | 229.32 |
| DNA 128, 48 sites | 12,289 / 61,292 | 12,289 | 5,348 / 5,429 | 234 → 10,930 | 12,055 → 1,359 | 2.09 |

Defaults here are T = 0.1, eight requested workers, ranked, all 1,536 DNA
or 768 AA sites. The 48-site case used joint only and fits in one block.
At these sizes the native sequence team used at most four workers.
The DNA subsets represent 12 and 23 species, the protein subset 26.
The following times in seconds are arm medians. The ratio is the median
of within-pair A/B wall ratios with the range in brackets. Peaks in MiB
come from the separate processes and include loading the full input.

| Case | Reconciliation A → B | Sequence A → B | Wall A → B | CPU A → B | Wall ratio [range] | B faster | Peak MiB A → B |
|---|---:|---:|---:|---:|---:|---:|---:|
| DNA 128, 1 worker | .041 → .041 | .388 → .309 | .445 → .357 | .404 → .340 | 1.21 [1.02, 1.51] | 6/6 | 305 → 309 |
| DNA 128, 8 | .030 → .040 | .259 → .259 | .305 → .310 | .681 → .551 | 1.05 [.82, 1.69] | 3/6 | 309 → 314 |
| DNA 256 | .111 → .109 | .520 → .457 | .667 → .590 | 1.279 → 1.089 | 1.09 [.93, 1.44] | 5/6 | 454 → 460 |
| AA 256 | .119 → .099 | 2.224 → 1.625 | 2.397 → 1.804 | 4.447 → 3.553 | 1.45 [.88, 1.86] | 4/6 | 750 → 763 |
| DNA 128, T = 0 | .443 → .424 | .276 → .288 | .769 → .815 | .948 → .857 | 1.07 [.62, 1.60] | 4/6 | 313 → 315 |
| DNA 128, 48 sites | .020 → .019 | .010 → .004 | .033 → .025 | .075 → .057 | 1.17 [1.02, 1.98] | 6/6 | 186 → 187 |

Setup of the shared table alone took median 0.056 s on DNA 256 and
0.171 s on AA 256, included in sequence time. CPU fell more consistently
than wall time. Load varied on this shared Mac, with substantial swings
even in unchanged reconciliation work. In particular the zero-transfer
median wall time rose despite fewer midpoint calls. A short, 513-move
10,000-tip T = 0 DNA check with 64 sites dropped 26 pairs and saved 69
midpoints, but table construction alone took 0.088 s against 0.081 s
for A's entire sequence phase. Short prefixes can lose on setup alone.

### Full tree, first 64 DNA sites

These are three single `verify` runs on 10,000 genes in 1,000 species.
Each used the original 399,513,396-move neighborhood, in order, without a
tip subset. All three arms completed the stated prefix. The 120,000 panels
used seven sequence workers and the 160,000 panels used eight. In the
ranked case the first 160,000 had open floors. Subsequent panels used
the existing conditional hints. In the joint cases hints covered the last
120,013 positions. The last 13 moves test a partial panel.

| Policy, T | Moves | Finite floors | Pairs dropped / eligible | Of those with hints, dropped / eligible | Drops A → B | Midpoints A → B | Min slack |
|---|---:|---:|---:|---:|---:|---:|---:|
| Joint, .1 | 240,013 | 240,013 | 39,686 / 39,686 | 113 / 113 | 239,990 → 239,992 | 80,777 → 1,333 | 11.95 |
| Joint, 0 | 240,013 | 240,013 | 84 / 84 | 12 / 12 | 239,989 → 239,991 | 1,004 → 788 | 11.95 |
| Ranked, .1 | 320,013 | 160,005 | 12,714 / 12,723 | 12,714 / 12,723 | 159,984 → 159,984 | 671,910 → 646,230 | 9.53 |

There were zero false exclusions and zero upper-bound violations in the
three unfiltered replays. In the ranked run, **25,428 targets** passed the
old initial tests and were removed as pairs. A had to visit at least one
block of each. The old block loop eventually removed all of them. This
distinguishes work saved before exact scoring from the two extra complete
scores saved in each joint run.

| Policy, T | Rec s A → B | Seq s A → B | Pair setup s in B | Wall s A → B | CPU s A → B | Process peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Joint, .1 | 11.72 → 12.21 | .324 → .261 | .035 | 16.46 → 17.77 | 45.81 → 46.88 | 2,923 |
| Joint, 0 | 18.35 → 17.53 | .207 → .189 | .031 | 18.65 → 17.79 | 17.56 → 17.99 | 1,106 |
| Ranked, .1 | 12.18 → 14.71 | .362 → .374 | .037 | 15.97 → 18.64 | 43.83 → 44.51 | 2,923 |

Peaks here are cumulative over full, A and B. Load was uncontrolled.
The ranked sequence saving in work was too small to recover table setup
in this observation. Reconciliation cost more than 97% of combined
reconciliation and sequence time in each filtered arm. There is no
evidence here of an overall large-search speedup.

## Reproduction

Apply the patch once to a clean disposable copy of source revision
`196bed8d` with both benchmark files present. Set `BEAGLE` to the audited
dependency tree and `DATA` to the directory containing the two X1
directories. The patch changes one scratch implementation file and
adds a private reporting header.

```sh
git apply benchmarks/streamed_spr/spr_group_bound.patch
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/spr_group_bound.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build build --target probe -j3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
build/probe --self-test
```

The positional CLI is

```text
probe DIR dna|aa T WORKERS PREFIX MODE [REPS [PANEL [rank|joint [TIPS [SITES]]]]]
```

Defaults are one repetition, 160,000 per panel (maximum), joint only,
and zero for each subset size, meaning all tips and sites. Prefix is a
positive cap on logical SPR positions, separate from the model evaluation
used to obtain the incumbent. Workers range from 1 to 8. The number of
cuts, workspace and backend can limit concurrency. `scalar_rec` counts
ordinary reconciliation calls in the initial pass.

* `base`, `group` and `full` run one arm. Full disables all sequence
  exclusions. `ab` and `ba` run paired comparisons starting in the
  indicated order and reverse each repetition. They check A's survivors
  including any extra removals, flags, scores and floors.
* `verify` adds the unfiltered arm first, checking **every** drop and
  reported bound. `audit` also computes ordinary sequence and reconciliation
  for every full row with a 10⁻⁷ absolute discrepancy guard. It can be
  very slow at full size. These checks run outside the paired timings.
* Standard output is TSV with zero-based repetition, arm, ordinal, cut,
  target, floor, reconciliation, sequence, objective, flags, pair ceiling
  and pair-drop indicator. NaN denotes missing sequence or objective after
  screening, or an absent ceiling. Flag bits 1/2/4 mark the final joint,
  sequence and reconciliation prefixes, 8 exploration, 16 ordinary recheck,
  32 improving and 64 near at insertion. Scores use 17 significant digits.
* Standard error reports preparation, reconciliation including stream and
  floor construction, sequence including table setup, and ordered readout
  in wall seconds. Total wall and process CPU cover construction through
  readout, excluding input parsing, certificate mapping, verification
  across arms, TSV output and final destruction. Peak RSS uses getrusage
  and includes input parsing. An `audited=0` pair lacks full replay.

### Linux trials still to run

The following uses every original site. Choose scratch and memory for
the native projection caches, sequence and DTL tables, plus O(prefix)
driver storage. The full AA and DNA cases can exceed the local 6 GiB
limit. Use a fresh output directory. Change `POSITIVE` to test another
positive transfer propensity. A short scalar zero-transfer run is useful
before scheduling the full prefix.

```sh
set -eu
POSITIVE=${POSITIVE:-0.1}
for input in large-x1-b-dna large-x1-a-aa; do
    dt=${input##*-}
    for t in 0 "$POSITIVE"; do
        for policy in joint rank; do
            name="$dt-$t-$policy"
            build/probe "$DATA/$input" "$dt" "$t" 8 320013 verify 1 160000 "$policy" \
                > "$name.verify.tsv" 2> "$name.verify.log"
            build/probe "$DATA/$input" "$dt" "$t" 8 320013 ab 6 160000 "$policy" \
                > /dev/null 2> "$name.pairs.log"
            for arm in base group; do
                build/probe "$DATA/$input" "$dt" "$t" 8 320013 "$arm" 1 160000 "$policy" \
                    > "$name.$arm.tsv" 2> "$name.$arm.log"
            done
        done
    done
done
```

### Local workloads

```sh
dna="$DATA/large-x1-b-dna"
aa="$DATA/large-x1-a-aa"
for t in .1 0; do
    build/probe "$dna" dna "$t" 8 7501 audit 1 2048 rank 128 192 > "dna-$t.tsv"
    build/probe "$aa" aa "$t" 8 7501 audit 1 2048 rank 128 192 > "aa-$t.tsv"
    build/probe "$dna" dna "$t" 8 240013 verify 1 120000 joint 0 64 > /dev/null
done
build/probe "$dna" dna .1 8 320013 verify 1 160000 rank 0 64 > /dev/null
build/probe "$dna" dna 0 8 513 verify 1 120000 joint 0 64 > /dev/null
build/probe "$dna" dna .06 4 523 ba 2 127 rank 128 96 > /dev/null

measure_spr_pair() {
    for mode in verify ab base group; do
        repeats=1
        if [ "$mode" = ab ]; then repeats=6; fi
        build/probe "$1" "$2" "$3" "$4" "$5" "$mode" "$repeats" "$6" "$7" "$8" "$9" > /dev/null
    done
}
measure_spr_pair "$dna" dna .1 8 12289 4096 rank 128 0
measure_spr_pair "$dna" dna .1 8 24577 6144 rank 256 0
measure_spr_pair "$aa" aa .1 8 24577 6144 rank 256 0
measure_spr_pair "$dna" dna 0 8 12289 4096 rank 128 0
measure_spr_pair "$dna" dna .1 1 12289 4096 rank 128 0
measure_spr_pair "$dna" dna .1 8 12289 4096 joint 128 48
```

Pending work includes full-site 10,000-tip comparisons on Linux, testing
amortization over longer prefixes and measuring dispatch in an actual
optimizer. No production change, standing five-method run or adoption
decision is included. Integration would need fitted-position protection,
end-to-end regression tests and the same-binary standing comparison.
