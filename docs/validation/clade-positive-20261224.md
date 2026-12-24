# Positive transfer and X1 in an inherited SPR clade bound

24 December 2026 JST · supplied 8bce7815 · aioi 0.1.61-dev · M4/M6 prototype

**Keep this as a prototype.** The 9,466 group ceilings covered all
291,212 recomputed scores in their groups. Across 303,429 placements
the screen rejected 260,088 with no violations and preserved the
ranked outputs. The existing fast reconciliation scorer followed by
the native sequence filter was faster in both rounds of all nine
timed cases. On the widest DNA run the trial took 6.639 s against
4.901 s for that control, including setup.

On the 40,064-position DNA prefix, the bound spared the fast scorer
38,928 requests. Its median scoring time fell from 0.150 s with the
existing sequence filter to 0.034 s. Building and querying the bound
cost 1.023 s in summed phase medians. On the 2,048-position DNA X1
prefix at η = 0.35, the bound left just 121 requests but still required
the same entire cut. These costs are included in the
[timing comparison](#timing-protocol).

The [driver](../../benchmarks/streamed_spr/clade_positive.cpp) and
[bound](../../benchmarks/streamed_spr/clade_positive.hpp) link against
the unmodified core. They use the existing [partition and ranking helpers](../../benchmarks/streamed_spr/clade_joint.hpp).
There is no production patch. Scope follows AIOI_SPEC v0.3.0 §§3.2–3.5,
4.2, 6.3, 8.5, 12–13 and A.1, RQ-04, 05, 08–12, 16–18 and 20.
This tests placements at a fixed root with inherited lengths, fixed parameters,
no prior and one alignment. It makes no inference about convergence or tree accuracy.

## What is bounded

Use the undated binary model with complete detection, unit exposures and
uniform origin including the stem. D = 0.1 and L = 0.2. The T = 0.3
control alone uses L = 0.5 as in the [transfer study](transfer-screen-20261223.md).
That contrast varies two rates. T and η are CLI inputs. The probe accepts
zero or [10⁻⁸, 0.3] for T and zero or [10⁻⁸, 1] for η, subject to the
core's finite-process test and the additional checks below.

**Incomparable recipients.** At branch i, Wᵢ(v) averages all branches
in the sibling subtrees along the path to the root. Postorder computes
subtree sums and a preorder walk adds each sibling's entire sum to
the parent's outside sum. The same sweeps count recipients. This is
linear in species nodes, uses additions throughout and includes eligible
internal branches. If the set is empty Wᵢ and Tᵢ are zero. Divide
(1, D, Tᵢ, L) by their local sum to get (s, d, t, l).

**Hidden histories.** Start from the production extinction iterate
inflated by 10⁻¹⁰ and rounded up. Verify componentwise that

```text
l + d E² + t E W(E) + s E_left E_right ≤ E .
```

The last term is zero at tips. Monotonicity from zero encloses the
minimal fixed point. This also covers the supplied numerical iterate.
The constructor requires a core finite-process bound below one, residual
below 10⁻¹¹ and all inflated extinctions strictly between zero and one.
No triangular-path assumption enters this calculation.

For a gene tip the source is s on its mapped terminal branch. For
two normalized inside vectors U,V before the copy adjustment, the raw
join B solves the following system, restoring both input exponents.

```text
b = 2d U V + t [U W(V) + V W(U)] + s [U_left V_right + V_left U_right]
a y = b + p y_left + q y_right + c sum_incomparable(y)
a = 1 − 2d E − t W(E)
p = s E_right      q = s E_left      c = t E / recipient_count
```

Missing child terms and empty-set c vanish. This includes both assignments
at duplication, both transfer orientations, speciation, loss and all
hidden propagations through the inverse. Each clade keeps the original
gene labels. Equal ordered mapped subtrees share numeric rows only.

For an outside sum w, let the solved node be z + h w and its whole
subtree u + g w. At leaves z = u = b/a and h = g = c/a. Given the two
child responses, eliminate their coupled sibling sums. For left child L
and right child R, the left subtree sum is vL + GL w where

```text
k  = 1 − gL gR
vL = (uL + gL uR) / k       GL = gL (1 + gR) / k
vR = (uR + gR uL) / k       GR = gR (1 + gL) / k
z  = [b + p (zL + hL vR) + q (zR + hR vL)] / a
h  = [c + p hL (1 + GR) + q hR (1 + GL)] / a
u  = z + vL + vR            g = h + GL + GR
```

Start w at zero at the stem. Descend with wL = vR + (1 + GR) w and
wR = vL + (1 + GL) w. Diagonals and sibling pivots must have positive
lower bounds above 0.01. The remaining expressions are increasing in
the nonnegative coefficients and reciprocal pivots. Thus the upper
solve dominates the required sum over histories without truncation.
This is the same elimination principle as
[TreeTransferSolve](../../src/numerics/tree_transfer_solve.cpp).

**X1.** F stores the channel-applied vector and its possible root
splits. Start with B(F_L,F_R) times 1 when neither child is internal,
and times 1 − η otherwise. For each internal child with split (A,B)
and sibling C, add both inverse rotations

```text
η / [2 (1 + internal(B))] · raw(raw(F_A,F_C),F_B)
η / [2 (1 + internal(A))] · raw(raw(F_B,F_C),F_A).
```

These denominators count eligible internal children of the latent
parent. The inner raw join never applies X again. At η = 1 the
eligible direct term vanishes. F still sums all latent histories.
No latent-tree enumeration is required.

**Placement alternatives.** Walk backwards over the native postorder
stream. Accept complete eligible target subtrees of 3–63 edges including
the stem, one fixed cut per group. The helper checks every endpoint,
excludes overlapping and local cases and never crosses a panel boundary.
Suppress the cut parent, rebuild affected inside rows and cache that path
per lane. For target clade V, the graft goes on its stem, in its left
child, or in its right child. Recursively form F for each case.
Their componentwise maximum covers every alternative, since each has
the same leaf multiset. Also retain the union of their possible splits.
When rotating through such a child, sum the two terms for each split,
then take a componentwise maximum over splits. The two sides and direct
term are added. Maximizing them independently can loosen the ceiling.
Induction using positivity of the raw solve, mixture and ascent in the
reduced tree proves domination for every grouped placement.

**Root and arithmetic.** Scales are integer powers of two. Contributions
are aligned before addition or maximization. Clamping a relative exponent
below −1022 upwards is conservative. With nₛ labelled copies per species,
the conditioned log ceiling before the extra comparison margin is

```text
log sum_i F_root(i) + power · log 2 − log sum_i (1 − E_i) − sum_s log(nₛ!) .
```

The uniform origin cancels, the denominator uses a lower sum, and
the factorial is applied exactly once at the root. The underlying
mass is nonnegative. Negative log ceilings are expected. η changes
neither the copy factor nor the at-least-one conditioning.

The calculation assumes IEEE binary64 nearest rounding, gradual
underflow and ordinary compiler semantics. Coefficients use outward
successors or predecessors. All solves can use per-operation outward
rounding. A faster path takes a single allowance per solve when both
normalized operands have minimum ≥ 2⁻¹⁸⁰ and every nonzero stored
coefficient is in [2⁻⁴⁸, 2¹⁶]. In particular every branch has positive
duplication source ≥ 2⁻⁴⁰⁸. Inverse diagonals and inverse sibling pivots
are ≥ 1. Each total and each non-root outside sum contains at least one
such source. Smaller intermediate products include at most a few further
coefficient factors before addition to a fresh positive term. They stay
normal. Nonfinite scales abort the run.

For N species nodes each positive monomial goes through at most 3N + 1
rounded operations in W, at most 6 more in the visible source, at most
11 per level ascending, then at most 2 per level descending and 2 in
the final node. The two input rows are already upper bounds. After
source formation all variable terms are linear with fixed upper
coefficients, so products of two uncertain solved rows never occur.
Even 24(N + 1) roundings each losing one machine epsilon are covered
by inflating by 1 + 64(N + 1) epsilon at normalization for N ≤ 2,047,
including the last multiplication. Other rows use the outward path.
For log conversion the mantissa m in [1,2) uses 18 positive terms
of 2 atanh((m−1)/(m+1)) with an upper remainder of three times the
next power. The code brackets log 2 with adjacent doubles.

An additional 10⁻⁵ in log R separates the ceiling from production
floating scores. That margin is empirical for the production solver,
libm and alternative accumulation orders. The native sequence filter
retains its own numerical assumptions. No end-to-end floating-point
certificate is claimed. A failed process, bracket, pivot, scale or
oracle check terminates this standalone run. Uncovered targets have
open floors.

### Failed alternative kept out of the driver

In a scratch build I deleted only the `f->splits.insert(...)` line in
`Bound::merge`, leaving the stem split alongside the maximum F.
With T = 0.1, η = 0.35 the clustered self-test failed at zero-based
ordinal 6, cut 4, target 10. The incorrect ceiling was
−50.385447532665395 against direct R −49.733193361141154.
A parent can rotate through the changed child and bypass its F.
Keeping all splits gave −49.723714124171259 on that placement.
The exhaustive test covers this counterexample, including the original
and cold dense oracle. No unsafe switch or patch is shipped.

## Readout and controls

All arms take a fresh zero-based window of the unrestricted SPR cursor.
They use the supplied lengths, the same placements in the same order,
a fixed cut stem and a bisected target edge. There are no stored fits,
NNI prefix, eta profiling, branch updates, tree substitutions, search
deadlines or CPU and memory budgets. The starting tree is the incumbent.
Earlier ordinals do not seed the ranks after a seek.

* **B, `base`** uses fast production R followed by an unfiltered native
  [S midpoint panel](../../src/sequence/spr_likelihood.cpp).
* **P, `post`** uses those R values for the production-style S floor.
  This control isolates what existing post-reconciliation filtering
  can already save.
* **T, `trial`** passes the clade R ceilings to the same S filter first.
  Only survivors request actual R. No bound is used as a score.
  The letter T in timing columns denotes the trial arm.

Large T-positive, η-zero cases use
[SprDtlNeighborhood](../../src/reconciliation/undated.cpp) on the
requested endpoints. It can skip unrequested targets and already
shares some equivalent ones. OG and large positive η use
[DtlGraftLikelihood](../../src/reconciliation/dtl_graft.cpp), which
scores a whole cut and may look ahead or reuse equivalent cuts.
The component allows 4 GiB for graft admission. When neither scorer
is available, ordinary `UndatedDtl` supplies the same R and the engine
field identifies this path. All timed arms used the fast engines.
Physical solve counts cannot be inferred from the number of returned
scores.

Freeze thresholds after 64 open placements and then before each
panel of at most 160,000. Protect ordinal 0 and the three quarter
points of the full SPR stream. Let U denote the conditioned R ceiling
or the computed R for P. When all heaps are full and finite, U must
miss R₄ by more than 10⁻⁶. With incumbent I, use

```text
floor = min(S₄, min(I, J₈) − U) − 10⁻⁵ .
```

Check the rounded floor still misses both bands. Otherwise keep
the floor open. J = S + R with unit weights. A missing entry from
the native filtered panel counts as a drop. Rank every survivor,
recomputing the ordinary objective within 10⁻⁶ of the incumbent
or better. An improvement requires more than 10⁻⁸. These fixed
8/4/4 heaps reproduce the adaptive component ranking contract.
Only the original SPR ordinals break residual ties.

### Actual gates

These are component experiments on the same core, outside normal
search dispatch. The [production clade screen](clade-linux-20261224.md)
requires T = η = 0, the triangular backend, 511–2,047 species nodes,
8,192–10,000 tips, at least 150,000 funded moves and further numerical,
workspace and search gates. None of the positive cases can enter it.
In [search](../../src/search/nni.cpp) the large positive DTL neighborhood
requires at least 4,096 tips, 511 species nodes and 1,024 remaining
evaluations among other conditions. Large unrestricted X1 grafts require
at least 8,192 tips, eight available workers, two gene-node counts of
work, an eligible solver and no CPU or memory limit. Large post-R
screening has minimum budgets of 1,000,000 (DTL) or 640,000 (X1).
OG has 47 species nodes and qualifies for the small graft component.
Its normal compact screen has additional adaptive, batching, fitting
and η-zero gates. Neither the narrow windows nor forced component
comparisons establish CLI activation.

The study requires rooted binary trees, matching labels, at most
10,000 gene tips and 2,047 species nodes, non-root lengths in
[10⁻⁸, 10] with the native 0.1 default, complete R4 patterns and eight
requested workers. The probe also requires a finite incumbent and
checks that its singleton ceiling is at least the original R with
less than 0.01 log units of slack. Timings include source and scorer
construction.
The number of active sequence workers can be smaller on short windows.
Clade scoring and the large neighborhood use up to eight lanes.
The graft engine caps OG at four lanes and large X1 at eight.
The driver uses one team at a time. It calls the neighborhood on a
whole panel, while the production stream requests blocks up to 8,192.
It omits production checkpoint, deadline, recovery and proposal-budget
logic.

## Validation design

`verify` builds independent B and T scans. For every ordinal it also
materializes a fresh cursor proposal with `next()` and evaluates
ordinary conditioned R on its view, allowing native cache reuse.
It compares every finite bound directly with this R, the fast R and
the rechecked R. B computes S without any screening at every position.
The verifier checks S below each rejected floor, the three frozen
cutoffs, the incumbent, every exploratory flag and every retained
midpoint. It requires identical survivor R, S, correction and final
objective bits between B and T. Three successive independent stable
sorts of all B final scores check joint, sequence and reconciliation
ranks. The digest includes the ordered heaps, de-duplicated shortlist,
exploratory rows and ordered trace of flagged entries, including raw
scores, rechecks and improvements. A separate trace digest, winner,
best score and counts must agree.

Cold checks independently copy the source and apply `apply_spr`.
Every child list, parent, label and length must match the cursor.
Full sequence pruning uses `SequenceLikelihood` with incremental
reuse off and blocks of 64 patterns. Cold R disables inside reuse
and both cache allowances. Up to 63 species nodes it uses dense LU
and explicit recipient sums. Larger cases use the ordinary optimized
full-tree solver with no inside cache. Each direct recomputation tests
the bound and unconditional plus correction identity. Absolute
differences must be below 10⁻⁶ for R, S and J and below 10⁻¹² for
the correction. ΔS measures cold versus midpoint S. ΔJ also includes
the effect of ordinary finalist rechecks. The cold oracle checks
scores within tolerance. The bitwise rank comparison is between the
fast arms on identical endpoints.

The cold oracle covers every self-test position and every real
position for families of at most 512 tips in windows of at most 64.
Otherwise it checks the first survivor, first drop if present and
last position, counting coincidences once. The bulk of large-window
S checks therefore use the unfiltered native scorer. Rebuilding all
10,000-tip trees at every position was outside this probe.

### Exhaustive and negative checks

The 18-tip, eight-species DNA fixture uses 137 sites, repeated copies,
unused species, clustered or interleaved mappings and a deterministic
seed of 41. All six complete 884-placement streams passed, including
4,674 finite bounds and 2,635 actual drops across 5,304 cold checks.
There were 23 ordinary rechecks, one adjacent exact rank tie and zero
survivor bit mismatches. Maximum absolute R, S and J differences were
5.69 × 10⁻¹⁴, 5.69 × 10⁻¹³ and 6.83 × 10⁻¹³ or smaller. Explicit cutoff
tests cover equality, the band edge, nonfinite bounds and forced retention.

| Mapping | T | η | Bounded | Dropped | Minimum joint gap |
|---|---:|---:|---:|---:|---:|
| Clustered | .1 | 0 | 779 | 491 | 7.85086 |
| Clustered | .1 | .35 | 779 | 514 | 9.50910 |
| Interleaved | .01 | .45 | 779 | 455 | 9.83281 |
| Interleaved | .1 | 1 | 779 | 430 | 11.25822 |
| Clustered | 0 | .35 | 779 | 497 | 9.01594 |
| Interleaved | .0001 | 0 | 779 | 248 | 6.19216 |

A scratch copy invoking `execute` with its fourth argument `true`
also checked **every** placement of the first 193 in OD, OX and PX.
All 579 cold rows, 510 finite ceilings and 94 drops passed. These
overlap the main windows. The three drop counts were 31, 31 and 32.
Maximum absolute R and J differences were 2.73 × 10⁻¹² and 6.12 × 10⁻¹⁰
or less. The failed-split mutation described above was separate.

I also ranked the **cold** scores independently on these nine exhaustive
cases. A scratch harness called `run` with records in B, P and T, rebuilt
each tree with `apply_spr`, and collected S from a nonincremental
64-pattern workspace and R from nonoptimized, nonreusing `UndatedDtl`.
Starting in ordinal order it applied stable descending sorts by J, then
S, then R, comparing the respective first 8, 4 and 4 ordinals after
each sort. All 144 slots and nine winners matched. No cold nominee
was rejected. Across 5,883 rows all 2,729 T drops and 3,525 P drops
missed the cold component and joint cutoffs and the S floor. The
44 improvements over the starting score also matched. This comparison
does not extend the cold ranking check to large X1 windows.

The driver refused NaN T, η = 1.01, nine workers and the zero-edge
`resume-large-x1-a-aa` tree with exit 3. OG offset 977771, count 2
exceeded the legal stream and exited 1. No invalid case entered timing.

### Full-site cases

The [Linux receipt](clade-linux-20261224.json) supplied the fixed
GTR+R4 and LG+R4 values, also listed in
[big-fixed](../../benchmarks/streamed_spr/large_freerate_20261219.json).
I applied those same substitution profiles to OG for this comparison.
T and η replace the receipt's reconciliation settings. No input was
refitted, trimmed, relabelled or floored again. The two OG families
have 502 tips in 24 species and 977,772 legal positions each. DNA
has 1,503 sites and 1,500 patterns, AA 501 sites and patterns.
X1 has 10,000 tips in 1,000 species with 399,513,396 legal B DNA moves
and 399,513,858 legal A AA moves. All 1,536 DNA and 768 AA sites are
distinct patterns. Each row uses `start.nwk` from the named directory.

| ID | Directory | Offset | Count | T | η | Engine |
|---|---|---:|---:|---:|---:|---|
| OD | floored-OG0000042-dna | 0 | 24577 | .1 | 0 | Graft |
| OX | floored-OG0000042-dna | 0 | 24577 | .1 | .35 | Graft |
| PA | floored-OG0000042-aa | 0 | 24577 | .1 | 0 | Graft |
| PX | floored-OG0000042-aa | 0 | 24577 | .1 | .45 | Graft |
| BD | large-x1-b-dna | 0 | 40064 | .1 | 0 | Neighborhood |
| BW | large-x1-b-dna | 0 | 160064 | .1 | 0 | Neighborhood |
| BX | large-x1-b-dna | 0 | 2048 | .1 | .35 | Graft |
| AA | large-x1-a-aa | 19900 | 1024 | .1 | 0 | Neighborhood |
| AX | large-x1-a-aa | 0 | 512 | .1 | .45 | Graft |
| c1 | floored-OG0000042-dna | 369363 | 64 | .01 | .35 | Graft |
| c2 | floored-OG0000042-aa | 369363 | 64 | .1 | 0 | Graft |
| c3 | floored-OG0000042-dna | 403800 | 256 | .3 | .35 | Graft |
| c4 | floored-OG0000042-aa | 488830 | 512 | 0 | .45 | Graft |
| c5 | floored-OG0000042-dna | 977259 | 513 | .0001 | 0 | Graft |

### Results by window

All **14/14** passed with zero violations. The checks cover 303,429
placements, 291,212 finite ceilings in 9,466 groups and 260,088 drops.
The counts include overlapping prefixes and repeated windows across
parameters. All 557 ordinary rechecks and seven adjacent exact rank
ties were preserved. Correction differences were zero. The largest
core finite-process bound was
0.99954532618893455. The 162 cold checks include 15 drops.
The extra exhaustive checks above are excluded from these totals.
Cases c1 and c2 cover only the open seed. Case c3 never cleared the
rank gate and c4 had five finite floors but no sequence rejection.

| ID | Tested | Cuts | Groups | Bounded | Floors | Dropped | R requests | Cold | Cold drops |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| OD | 24577 | 25 | 996 | 22928 | 12262 | 12232 | 12345 | 3 | 2 |
| OX | 24577 | 25 | 996 | 22928 | 18675 | 18633 | 5944 | 3 | 2 |
| PA | 24577 | 25 | 996 | 22928 | 12262 | 12242 | 12335 | 3 | 2 |
| PX | 24577 | 25 | 996 | 22928 | 19524 | 19495 | 5082 | 3 | 2 |
| BD | 40064 | 3 | 1065 | 38999 | 38930 | 38928 | 1136 | 3 | 2 |
| BW | 160064 | 9 | 4238 | 155816 | 155719 | 155685 | 4379 | 3 | 1 |
| BX | 2048 | 1 | 60 | 1986 | 1927 | 1927 | 121 | 3 | 1 |
| AA | 1024 | 2 | 38 | 976 | 446 | 221 | 803 | 3 | 1 |
| AX | 512 | 1 | 15 | 483 | 430 | 430 | 82 | 3 | 1 |
| c1 | 64 | 1 | 4 | 52 | 0 | 0 | 64 | 64 | 0 |
| c2 | 64 | 1 | 4 | 52 | 0 | 0 | 64 | 64 | 0 |
| c3 | 256 | 1 | 13 | 229 | 0 | 0 | 256 | 2 | 0 |
| c4 | 512 | 2 | 24 | 456 | 5 | 0 | 512 | 2 | 0 |
| c5 | 513 | 6 | 21 | 451 | 398 | 295 | 218 | 3 | 1 |

Gaps use the worst tested position. Floor gap is floor minus S.
Joint and R gaps use frozen cutoffs. Dashes indicate no rejections.
Slack compares the ceiling with the larger of the fast and oracle R at
the minimum, and with fast R at the maximum. Values are rounded.

| ID | Min slack | Max slack | Floor gap | Joint gap | R gap | Max abs ΔR | Max abs ΔS | Max abs ΔJ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OD | 1.00673e-05 | 10.1749 | 1.42734 | 2.75442 | 0.0157712 | 2.72848e-12 | 1.74623e-10 | 4.36557e-10 |
| OX | 1.00667e-05 | 8.53417 | 0.958838 | 1.08274 | 0.0365504 | 2.27374e-12 | 1.74623e-10 | 4.36557e-10 |
| PA | 1.00673e-05 | 10.1749 | 0.0555727 | 0.555518 | 0.0157712 | 2.72848e-12 | 7.27596e-11 | 1.01863e-10 |
| PX | 1.00669e-05 | 8.3401 | 0.352413 | 0.519935 | 0.0851072 | 2.72848e-12 | 7.27596e-11 | 1.01863e-10 |
| BD | 1.1194e-05 | 6.06587 | 75.9259 | 78.0013 | 4.18237 | 2.91038e-11 | 9.31323e-09 | 9.31323e-09 |
| BW | 1.11933e-05 | 6.06587 | 4.29774 | 4.29776 | 0.00111463 | 3.63798e-11 | 9.31323e-09 | 9.31323e-09 |
| BX | 0.000194282 | 6.48548 | 347.336 | 347.837 | 4.93205 | 2.91038e-11 | 9.31323e-09 | 9.31323e-09 |
| AA | 1.12447e-05 | 8.6074 | 9.65467 | 9.66474 | 0.0435953 | 2.18279e-11 | 4.65661e-09 | 4.65661e-09 |
| AX | 1.08289e-05 | 6.31642 | 478.738 | 478.743 | 3.11988 | 2.91038e-11 | 2.79397e-09 | 2.79397e-09 |
| c1 | 1.00985e-05 | 6.85697 | — | — | — | 1.81899e-12 | 4.94765e-10 | 4.94765e-10 |
| c2 | 1.26658e-05 | 4.14818 | — | — | — | 2.72848e-12 | 1.30967e-10 | 1.30967e-10 |
| c3 | 1.0065e-05 | 3.90544 | — | — | — | 1.81899e-12 | 4.07454e-10 | 4.36557e-10 |
| c4 | 1.02475e-05 | 61.7009 | — | — | — | 2.27374e-12 | 1.45519e-11 | 1.45519e-11 |
| c5 | 1.0182e-05 | 14.9373 | 8.84095 | 12.9359 | 0.884999 | 1.43928e-09 | 2.03727e-10 | 1.45519e-09 |

The incumbent is the original tree. Winners are absolute zero-based SPR
ordinals. Ties count adjacent equal primary scores within the three
ordered prefixes. Near counts rows entering any component recheck band.
The last column gives the first 16 hexadecimal digits of the combined
ordered score and diagnostic digest. Comparisons use all 256 bits.

| ID | Initial J | Best J | Winner | Rechecks | Improving | Near | Ties | Digest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OD | -165308.32646620937 | -165117.83158476604 | 1999 | 122 | 122 | 83 | 0 | c2cc5b6d9c652ba4 |
| OX | -165300.71110365714 | -165109.56707588476 | 1999 | 123 | 123 | 70 | 0 | 69d556f450671d1a |
| PA | -83522.649682399118 | -83408.426675627765 | 1999 | 72 | 72 | 87 | 0 | e3014defb1d09325 |
| PX | -83516.239556343455 | -83401.229208984267 | 1999 | 77 | 77 | 74 | 0 | 8665a4a841a3bc24 |
| BD | -6991353.8883467596 | -6991353.8883467596 | incumbent | 0 | 0 | 34 | 2 | c489fa8881fe2a60 |
| BW | -6991353.8883467596 | -6991353.8883467596 | incumbent | 0 | 0 | 63 | 2 | b8f1ba9156df4bc9 |
| BX | -6990436.3821729012 | -6990436.3821729012 | incumbent | 0 | 0 | 23 | 1 | 0f871735541b7c4b |
| AA | -4382294.1199085554 | -4382294.1199085554 | incumbent | 0 | 0 | 49 | 0 | 38ab24e1906ac6f5 |
| AX | -4381241.9530704925 | -4381241.9530704925 | incumbent | 0 | 0 | 11 | 0 | b983cb4deffd4145 |
| c1 | -165373.03765044166 | -165373.03765044166 | incumbent | 0 | 0 | 33 | 1 | ae232d46113db709 |
| c2 | -83522.649682399118 | -83517.228095717859 | 369399 | 6 | 6 | 32 | 1 | 18656d36863e501f |
| c3 | -165424.16464147205 | -165198.40611048022 | 403830 | 150 | 150 | 26 | 0 | 0c7d6f6b70ad0eca |
| c4 | -83814.268112213089 | -83814.268112213089 | incumbent | 0 | 0 | 81 | 0 | c6682ab0d7956508 |
| c5 | -165617.16131430186 | -165572.27339861705 | 977600 | 7 | 7 | 74 | 0 | 2717410a93519d34 |

The initial log likelihoods, normalization and transfer checks follow.
The residual is the core extinction residual. The pivot column gives the
smallest downward-rounded sibling pivot. Z is the native ascertainment
probability. Pair counts describe the eligible set even for the T = 0 control.

| ID | Initial S | Initial R | Z | −log Z | Pairs | Min pivot | Residual | Initial slack |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OD | -162510.944397 | -2797.38206926 | 0.845198535618 | 0.168183725829 | 1490 | 0.999959908822 | 8.60422844084e-16 | 1.00673519228e-05 |
| OX | -162510.944397 | -2789.7667067 | 0.845198535618 | 0.168183725829 | 1490 | 0.999959908822 | 8.60422844084e-16 | 1.00673360066e-05 |
| PA | -80725.2676131 | -2797.38206926 | 0.845198535618 | 0.168183725829 | 1490 | 0.999959908822 | 8.60422844084e-16 | 1.00673519228e-05 |
| PX | -80725.2676131 | -2790.9719432 | 0.845198535618 | 0.168183725829 | 1490 | 0.999959908822 | 8.60422844084e-16 | 1.00673400993e-05 |
| BD | -6953360.08392 | -37993.8044225 | 0.845130943635 | 0.168263700749 | 3952766 | 0.99996864638 | 7.21644966006e-16 | 1.11939370981e-05 |
| BW | -6953360.08392 | -37993.8044225 | 0.845130943635 | 0.168263700749 | 3952766 | 0.99996864638 | 7.21644966006e-16 | 1.11939370981e-05 |
| BX | -6953360.08392 | -37076.2982486 | 0.845130943635 | 0.168263700749 | 3952766 | 0.99996864638 | 7.21644966006e-16 | 1.08239109977e-05 |
| AA | -4344173.56106 | -38120.5588453 | 0.845130908543 | 0.168263742272 | 3952134 | 0.999968091637 | 7.49400541622e-16 | 1.12446505227e-05 |
| AX | -4344173.56106 | -37068.3920073 | 0.845130908543 | 0.168263742272 | 3952134 | 0.999968091637 | 7.49400541622e-16 | 1.08288659249e-05 |
| c1 | -162510.944397 | -2862.09325349 | 0.834872372926 | 0.180476412609 | 1490 | 0.999999472733 | 4.99600361081e-16 | 1.00983806988e-05 |
| c2 | -80725.2676131 | -2797.38206926 | 0.845198535618 | 0.168183725829 | 1490 | 0.999959908822 | 8.60422844084e-16 | 1.00673519228e-05 |
| c3 | -162510.944397 | -2913.22024452 | 0.692326875235 | 0.367697071837 | 1490 | 0.999011439934 | 2.27595720048e-15 | 1.00649122032e-05 |
| c4 | -80725.2676131 | -3089.00049907 | 0.833646328458 | 0.181946033163 | 1490 | 1 | 4.16333634234e-16 | 1.02481849353e-05 |
| c5 | -162510.944397 | -3106.21691735 | 0.833658671493 | 0.181931227191 | 1490 | 0.999999999946 | 4.16333634234e-16 | 1.01830642052e-05 |

## Timing protocol

Fresh processes ran serially after validation. An excluded warm-up
B, P, T preceded measured B, P, T then T, P, B for each case.
The c controls were verification only. Each subprocess had a 420 s
external wall limit. Verification overlapped some builds or cold tests,
so its durations are excluded. For measured rows I checked both full
digests, initial S, R, J, correction, best score, winner, rechecks,
improvements and near counts against verification. Matching logical
outputs for P do not constitute a separate audit of all P drops.

Total wall seconds run from cursor creation through final ranked
digests. The interval includes seek, starting score, model and native
workspaces, clade setup, screening, scoring and readout. Input parsing,
destruction of the main workspaces and printing are outside that
interval. CPU seconds cover the same interval on the process CPU
clock. The raw table also gives whole-command wall seconds.
`verify` prints the inner trial time as `total` and the overall
comparison time as `elapsed`. Only `verify` audits rejected placements.

The tables use per-arm medians and the median of the two paired
percentage changes, 100 × (trial / control − 1). Positive means slower.
These can differ from ratios of medians. S workers are the maximum
reported by the sequence scorer. Short panels cannot fill all lanes.
Two pairs on an unpinned shared host leave substantial timing uncertainty.
BD spanned just three cuts. I added the overlapping BW after inspecting
the first timing results to test one complete 160,000-position panel
after seeding. The study kept both windows and all three arms.

The first eight timing sets ran between 08:35:24 and 08:43:22 JST.
BW ran between 08:46:12 and 08:47:06. All 27 warm-up and 54 measured
commands completed and matched the verification digests. No timing
row failed, timed out or stopped early. Verification also completed
on all 14 windows. Values below are seconds except percentages,
counts and peak memory.

| ID | P drops | T drops | S workers | Total B · P · T | T vs B | T vs P | CPU B · P · T |
|---|---:|---:|---:|---:|---:|---:|---:|
| OD | 21059 | 12232 | 8 | 0.374991 / 0.358697 / 0.420433 | +12.12% | +17.21% | 1.649145 / 1.568773 / 2.063106 |
| OX | 23647 | 18633 | 8 | 0.428347 / 0.366824 / 0.536938 | +25.35% | +46.37% | 1.842078 / 1.455604 / 2.511887 |
| PA | 21072 | 12242 | 8 | 0.971309 / 0.767198 / 0.917092 | -5.53% | +19.56% | 4.374413 / 2.741570 / 3.796107 |
| PX | 23825 | 19495 | 8 | 1.096939 / 0.746273 / 0.934463 | -14.78% | +25.26% | 4.645523 / 2.369307 / 3.570385 |
| BD | 39984 | 38928 | 3 | 4.726245 / 4.164153 / 5.210531 | +10.42% | +25.14% | 7.893667 / 7.330265 / 11.362316 |
| BX | 1984 | 1927 | 1 | 9.588094 / 10.588957 / 12.290259 | +29.24% | +17.16% | 11.578840 / 12.442863 / 16.407966 |
| AA | 359 | 221 | 2 | 11.689911 / 13.293163 / 13.628924 | +16.66% | +2.53% | 14.940923 / 18.444325 / 18.851788 |
| AX | 448 | 430 | 1 | 17.928253 / 20.803617 / 23.252563 | +29.70% | +11.77% | 20.511177 / 23.449212 / 26.309812 |
| BW | 159902 | 155685 | 8 | 5.910220 / 4.900962 / 6.639130 | +12.35% | +35.47% | 20.691330 / 14.728169 / 28.435100 |

Setup includes the bound build in T. Query includes grouping and
all parallel bound evaluations. R is the fast scorer phase. S includes
floor construction and the native midpoint panel. Ordered readout,
ordinary rechecks and ranking also contribute to total. Independent
phase medians need not sum to a total. Peak is the larger process RSS
in GiB per arm from getrusage, including input and setup.

| ID | Setup B · P · T | T bound build | T query | R B · P · T | S B · P · T | Peak B · P · T |
|---|---:|---:|---:|---:|---:|---:|
| OD | 0.047655 / 0.046965 / 0.046963 | 0.000634 | 0.018811 | 0.009076 / 0.008806 / 0.008106 | 0.281294 / 0.266627 / 0.310500 | 0.288 / 0.684 / 0.685 |
| OX | 0.051088 / 0.048881 / 0.053378 | 0.003043 | 0.119410 | 0.054121 / 0.049999 / 0.049072 | 0.281402 / 0.227776 / 0.274504 | 0.293 / 0.687 / 0.688 |
| PA | 0.126959 / 0.127169 / 0.127854 | 0.000637 | 0.020159 | 0.007007 / 0.007260 / 0.007421 | 0.761161 / 0.555170 / 0.685338 | 0.444 / 1.069 / 1.070 |
| PX | 0.130178 / 0.129451 / 0.132900 | 0.003050 | 0.117451 | 0.054169 / 0.051717 / 0.050050 | 0.828344 / 0.481315 / 0.550672 | 0.447 / 1.074 / 1.076 |
| BD | 1.591253 / 1.566235 / 1.861281 | 0.320322 | 0.702592 | 0.170530 / 0.149832 / 0.033833 | 2.962778 / 2.446804 / 2.611617 | 3.189 / 3.217 / 3.362 |
| BX | 3.746651 / 3.986474 / 5.712254 | 2.295123 | 0.318469 | 3.703949 / 3.581689 / 3.433174 | 2.137352 / 3.020667 / 2.826252 | 4.472 / 4.473 / 4.603 |
| AA | 3.125492 / 3.008514 / 3.312890 | 0.300336 | 0.026825 | 0.045984 / 0.044837 / 0.039123 | 8.518307 / 10.239689 / 10.249972 | 6.441 / 6.441 / 6.572 |
| AX | 4.663589 / 4.667497 / 6.955978 | 2.193148 | 0.118516 | 3.318004 / 3.341710 / 3.214359 | 9.946589 / 12.794348 / 12.963640 | 7.718 / 7.719 / 7.846 |
| BW | 1.518887 / 1.478921 / 1.779295 | 0.310042 | 2.372974 | 0.968316 / 0.937209 / 0.036154 | 3.416373 / 2.480080 / 2.446183 | 3.324 / 3.442 / 3.578 |

### Both measured rounds in execution order within each arm

Values preserve the printed precision. Command wall is from the Python
clock around the whole subprocess. Total and CPU use the driver clocks.

| ID | Arm | Total 1 | CPU 1 | Command wall 1 | Total 2 | CPU 2 | Command wall 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| OD | base | 0.37320137489587069 | 1.65459 | 0.3875197907909751 | 0.37678087502717972 | 1.643699 | 0.3912200420163572 |
| OD | post | 0.36029587499797344 | 1.6004800000000001 | 0.37697841599583626 | 0.35709820920601487 | 1.5370650000000001 | 0.3751511247828603 |
| OD | trial | 0.42183700017631054 | 2.1010600000000004 | 0.4383255001157522 | 0.41902970802038908 | 2.0251519999999998 | 0.4356613331474364 |
| OX | base | 0.43073645839467645 | 1.8670180000000001 | 0.4453392908908427 | 0.42595833307132125 | 1.817137 | 0.44052091613411903 |
| OX | post | 0.37009941739961505 | 1.4814640000000001 | 0.38725487515330315 | 0.36354849999770522 | 1.429743 | 0.38266775012016296 |
| OX | trial | 0.54213595809414983 | 2.4485999999999999 | 0.559495999943465 | 0.53174058394506574 | 2.5751740000000001 | 0.5500427079387009 |
| PA | base | 0.98369591683149338 | 4.4180200000000003 | 0.9955000407062471 | 0.95892141666263342 | 4.3308059999999999 | 0.9709467086941004 |
| PA | post | 0.77134149987250566 | 2.726915 | 0.7880427078343928 | 0.76305550010874867 | 2.7562250000000001 | 0.7812681253999472 |
| PA | trial | 0.88981004199013114 | 3.7180279999999999 | 0.9067517500370741 | 0.94437429122626781 | 3.874187 | 0.965663084294647 |
| PX | base | 1.1153186671435833 | 4.6561149999999998 | 1.1277203750796616 | 1.0785588752478361 | 4.6349299999999998 | 1.090858208015561 |
| PX | post | 0.73096454190090299 | 2.368932 | 0.7482698331587017 | 0.76158212497830391 | 2.3696829999999998 | 0.7797419996932149 |
| PX | trial | 0.92936833295971155 | 3.550217 | 0.9468164169229567 | 0.93955775024369359 | 3.5905530000000003 | 0.9568220409564674 |
| BD | base | 4.5077629997394979 | 7.7583579999999994 | 4.753609249833971 | 4.9447265421040356 | 8.0289769999999994 | 5.19938658317551 |
| BD | post | 4.1901455000042915 | 7.3021879999999992 | 4.44034433318302 | 4.1381612080149353 | 7.3583420000000004 | 4.392422375269234 |
| BD | trial | 5.1509187920019031 | 11.170210000000001 | 5.410335625056177 | 5.2701440420933068 | 11.554421999999999 | 5.534195833373815 |
| BX | base | 10.474909333977848 | 11.679687999999999 | 10.802396042272449 | 8.7012783749960363 | 11.477993 | 9.034818958956748 |
| BX | post | 11.632915334310383 | 12.656732999999999 | 11.958885500207543 | 9.5449992497451603 | 12.228992 | 9.846996207721531 |
| BX | trial | 12.33784812502563 | 16.499599 | 12.698824792169034 | 12.242669666651636 | 16.316332000000003 | 12.556544124614447 |
| AA | base | 11.97776341624558 | 15.271659000000001 | 12.1563067920506 | 11.4020577496849 | 14.610187 | 11.576422249898314 |
| AA | post | 13.339109791908413 | 18.508827 | 13.515338208060712 | 13.247217166237533 | 18.379823000000002 | 13.42296841694042 |
| AA | trial | 13.609766417182982 | 18.843069 | 13.806265624705702 | 13.648081040941179 | 18.860506999999998 | 13.830882834270597 |
| AX | base | 17.968050499912351 | 20.523576000000002 | 18.182565832976252 | 17.888455457985401 | 20.498778000000001 | 18.106353959068656 |
| AX | post | 20.907679374795407 | 23.492647999999999 | 21.128468291833997 | 20.699553749989718 | 23.405775999999999 | 20.922583874780685 |
| AX | trial | 23.404436624608934 | 26.388427999999998 | 23.640597625169903 | 23.100689500104636 | 26.231197000000002 | 23.320446917321533 |
| BW | base | 5.8616987499408424 | 20.510278 | 6.10622225003317 | 5.9587413328699768 | 20.872381000000001 | 6.212449333164841 |
| BW | post | 4.8918710839934647 | 14.615788999999999 | 5.152155749965459 | 4.9100532089360058 | 14.84055 | 5.155401958152652 |
| BW | trial | 6.7247690828517079 | 28.522832000000001 | 6.984365041833371 | 6.5534913749434054 | 28.347368000000003 | 6.803236000239849 |

### What the costs show

* **BW** used eight sequence workers. The clade filter removed 97.26%
  of reconciliation requests. The median R phase fell from 0.937209
  to 0.036154 s relative to P, but bound construction and queries
  took 0.310042 and 2.372974 s. The sequence phase differed by only
  0.034 s. Both paired totals regressed, by 37.47% and 33.47%.
  Process CPU rose from 14.73 to 28.44 s. Longer panels did not
  rescue the approach here.
* The extra R arithmetic is substantial. For η = 0 a complete group
  of n targets costs n stem joins and n − 1 child joins before
  rebuilding the cut path or ascending to the root. BW alone therefore
  spent 2 × 155,816 − 4,238 = 307,394 raw bound joins inside the
  groups. The production neighborhood shares transposed outside
  messages and mapped symmetries. Fewer submitted targets need not
  mean less total reconciliation work.
* **OG** retained at least one request for every cut. Its whole-cut
  scorer therefore did not avoid cuts. Protein T saved 5.53% and
  14.78% against B, but cost 19.56% and 25.26% more than P. P
  supplied tighter floors, dropped more targets and avoided the
  additional bound work. DNA T also lost to B. Filtered OG panels
  can trigger the existing 1 GiB projection cache, increasing RSS.
* **Large X1** at positive η used just one cut per window. T reduced
  requests by 1,927 of 2,048 on DNA and 430 of 512 on AA. The graft
  engine still scored the whole cut. Bound setup alone cost over
  two seconds in each case. The sequence filter also has extra site
  work, with one active sequence worker on these windows. Even P
  was slower than B on these two cases and on the two-cut AA window.
  BX had substantial round-to-round variation. Neither these short
  comparisons nor the two pairs establish a general speed ordering.

## Reproduction

macOS 27.0.1 build 26A434, arm64, 12 logical CPUs visible to Python,
AppleClang 21.0.0 (clang-2100.3.34.2), SDK 27.0, CMake 3.31.8 Unix
Makefiles, C++20 Release `-O3 -DNDEBUG`, CPU double BEAGLE 4.1.0
at `615c85312953c7febffc0d79b213d060e5302412`. The CLI reports
`0.1.61-dev commit=unversioned`. No CPU affinity was set. The sandbox
denied the hardware-model query. Python 3.12.16 was used for extraction,
development references and measurement. Native scoring has no Python
dependency.

Use the project root with `C` set to the specified CMake executable,
`CT` to its sibling CTest, `B` to the pinned BEAGLE source, `P` to the
specified Python, `A` to the approved input archive and `W` to a new
private temporary directory. The receipt matched the repository copy
with SHA-256 `d08d36db23b7f044990496736f9d4ad3c99ac6d55e0535465e8f97d8df9d0330`.

| Measured item | SHA-256 |
|---|---|
| clade_positive.cpp | `5abc898aa5fc9b0fb38be17105fe8fc3fecf97b9437be8a5381a47d0876ec46c` |
| clade_positive.hpp | `b528fe996834523c1ab4eaef42a07afae3657d275127b6843a1f332135565375` |
| clade_joint.hpp | `96b64fc278b7f05efe28c625afd461a90c940ca5af45c3a221856edbd1c1cab3` |
| Release core archive | `300a20e52f6e72720d9d194b1fa3938efe786996c1ebda9eee98b8ee17ce1e2a` |
| Measured executable | `e9865e7afdf7c37b9c5a94c9476dbface9cda37e3ef2b1beabcaac185361a17f` |

```sh
export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
"$P" - "$A" "$W/input" <<'PY'
import hashlib, pathlib, sys, tarfile
src = pathlib.Path(sys.argv[1])
assert hashlib.sha256(src.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(src) as archive:
    assert all(m.isfile() and len(pathlib.PurePosixPath(m.name).parts) == 2
               and ".." not in m.name and not m.name.startswith("/") for m in archive)
    archive.extractall(sys.argv[2], filter="data")
PY
"$C" -S . -B "$W/b" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$B" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
"$C" --build "$W/b" --parallel 4
"$CT" --test-dir "$W/b" --parallel 3 --output-on-failure

S=benchmarks/streamed_spr
c++ -std=c++20 -O3 -DNDEBUG -Wall -Wextra -Wpedantic -Iinclude \
  "$S/clade_positive.cpp" "$W/b/libaioi_core.a" -L"$W/b/lib" -lhmsbeagle \
  -Wl,-rpath,"$W/b/lib" -o "$W/clade_positive"
"$W/clade_positive" --self-test
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$W/clade_positive" "$W/input/large-x1-b-dna" dna 0 40064 verify 8 .1 0
```

For each case use `clade_positive DIR dna|aa OFFSET COUNT MODE 8 T ETA`
with the table inputs. The directory suffix supplies the datatype.
The timed sequence after `verify` was
`base post trial base post trial trial post base`, one call per mode.
The following reproduces the measurement loop for one case from the
temporary directory. Each output line retains the driver fields.

```python
import subprocess, time
for mode in "base post trial base post trial trial post base".split():
    cmd = ["./clade_positive", "input/large-x1-b-dna", "dna", "0", "40064",
           mode, "8", "0.1", "0"]
    start = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=420)
    wall = time.monotonic() - start
    p.check_returncode()
    print(wall, p.stdout.strip())
```

### Checks

Native Release passed **86/86** CTests in 90.04 s with references
disabled. The native project build logged 102 warnings. The standalone
compile had no diagnostics. A separate Release build passed **4/4**
targeted mathematical and substitution references in 10.43 s.
Set `DEV_MODULES` to the two approved development module directories
in the supplied order.

```sh
export PYTHONPATH="$DEV_MODULES"
"$C" -S . -B "$W/ref" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$B" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$P"
"$C" --build "$W/ref" --parallel 4
"$CT" --test-dir "$W/ref" --output-on-failure \
  -R 'x1_exact_reference|model_transfer_reference|free_rate_independent_reference|aa_cli_independent_reference'
```

A separate ASan and UBSan Release build passed the complete self-test
and a full-site OG DNA check of 513 moves, 483 finite ceilings and
162 drops without a sanitizer diagnostic.

```sh
"$C" -S . -B "$W/san" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
  -DAIOI_BEAGLE_SOURCE_DIR="$B" -DBUILD_TESTING=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_ENABLE_SANITIZERS=ON
"$C" --build "$W/san" --target aioi_core --parallel 3
c++ -std=c++20 -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -DNDEBUG \
  -Wall -Wextra -Wpedantic -Iinclude "$S/clade_positive.cpp" "$W/san/libaioi_core.a" \
  -L"$W/san/lib" -lhmsbeagle -Wl,-rpath,"$W/san/lib" -o "$W/san/clade_positive"
UBSAN_OPTIONS=halt_on_error=1 "$W/san/clade_positive" --self-test
UBSAN_OPTIONS=halt_on_error=1 "$W/san/clade_positive" \
  "$W/input/floored-OG0000042-dna" dna 246 513 verify 8 .1 .35
```

### Limits and next run

This component measures fixed-parameter inherited scores only. The
panels sample small parts of a neighborhood. A binding search deadline,
refitted rates, new branches, zero edges, alternative observation or
origin rules and other substitution models need separate checks.
Large cold oracles share production solver code. Explicit dense transfer
enumeration and independent full pruning at every large position remain
untested. The short controls cannot establish general rank stability
on other compilers. The largest window covered about 0.0401% of its legal stream.
For another prototype, measure reuse of mapped clade envelopes across
equivalent cuts and the cost of a genuinely sparse positive-η scorer
before considering integration. Keep the direct and post-R controls.
No production change, Linux validation, integrated search,
implementation-status edit, publication or five-method comparison
was performed. The parent owns integrated checks and the standing study.
