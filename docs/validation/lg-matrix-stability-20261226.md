# Protein transition stability on the 10,000-tip fits

26 December 2026 JST · aioi 0.1.62-dev · snapshot `9a3b5b9d` · [standalone patch](../../benchmarks/streamed_spr/lg_matrix_stability.patch)

**Experimental.** The two [independent pruning failures](weekend-first-20261226.md#freerate-fit-limits)
reproduced on the snapshot (A). The patch (B) passed the unchanged
**10⁻⁷ nat** check on all six original states and all six refits.

At 655,360 charges, substituting the independent sequence score into the
joint objective J gave B an advantage of **6.97 nats on Mosaic and 5.30 on
Skew** with unchanged topology. B used more CPU in both pairs and returned
lower J in a short wall-limited control. Keep the patch experimental
pending cross-platform checks and longer matched searches. No production
source changed in the project copy.

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15.2–15.3 ·
RQ-04–06, 08–12, 16–18. The target is still P(t) = exp(tQ) for the
unit-mean reversible generator. Paired values use A / B order.

## Where the discrepancy enters

For the symmetric transform with eigenvectors U, the original off-diagonal
sum combines nearly cancelling terms of order one when the effective time
t = branch length × category rate is small. Even exact summation of the
stored binary64 eigenvector products would leave a C→E constant term of
+3.364 × 10⁻¹⁶ after frequency scaling. At t = 0 the implementation already
returns the exact identity. The error enters at **positive** times in the
ordinary spectral path. The tiny-time uniformization path ends at 10⁻⁸
for these models.

| Fixed LG+R4 state | Distinct t | Positive t ≤ 0.01 | Worst t in A | Maximum relative P error A / B |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 43,186 | 13,217 | 0.000357070 | 4.646e-9 / 1.297e-12 |
| Skew | 57,684 | 19,908 | 0.000286669 | 6.007e-9 / 1.295e-12 |
| X1-A | 4 | 0 | 0.01027036 | 7.551e-11 / 6.277e-13 |

The worst A entry is C→E in each case. On Mosaic, the high-precision
reference at that time is about 9.155e-8. A overshoots by 4.253e-16 and B
differs by −1.11e-20. Skew gives +4.395e-16 and +6.21e-21 respectively.
Absolute row checks alone miss this. Rare observations can amplify the
relative errors when taking logs. Gaps are all-state masks. No gap handling
change was needed.

Two controls keep the pruning code and fitted models fixed.

* Replacing only the matrices at t ≤ 0.01 reduced the score residuals to
  +9.59e-8 and +9.31e-8 on Mosaic and Skew. This diagnostic cutoff has no
  role in the patch.
* Reconstructing I plus the transform of `expm1(tλ)` with **A's own
  eigenvectors** gave residuals of +9.31e-9 and +8.38e-9. Its worst relative
  entry errors were about 6.1e-12. The spectral reconstruction of Q
  differs from Q by up to 7.15e-15. Taking the linear term directly from Q
  further protects small entries.

## Implementation and dispatch

When t max |λ| ≤ 1, B forms I + tQ plus the reversible transform of
`expm1(x) - x`, x = tλ. It adds the identity last. The subtraction inside
the scalar remainder can lose relative digits in that remainder, but its
absolute rounding scale now follows |x|. Above unit spectral radius the
ordinary decays avoid cancellation with a growing linear term and preserve
the stationary limit. This choice depends on the generator and effective
time alone. It covers both supported 20-state models, LG and WAG, across
ASRV choices. Zero, the existing guarded short series, invalid-input
rejection and the −10⁻¹² negative-entry check remain in place. No row
renormalization, probability floor, new parameter or generator change.

* In [likelihood.cpp](../../src/sequence/likelihood.cpp) the public path
  transposes the eigenvectors locally. The cached path can use owned
  columns and precomputed frequency factors. Both call the same four-lane
  protein reconstruction. Native partials, class-based fit trials, matrix
  batches and CPU BEAGLE uploads all reach it. The SPR scorer uses public
  transitions at full and half lengths. The specialized four-state fit and
  codon transitions are unchanged.
* The 10k fit probe used shared native root partials, eight workers and
  pattern classes in all cases. Its separate uncached verifier used CPU
  BEAGLE. AppleClang 21 Release uses the ordered protein path, with 16
  rounded products and four explicit fused accumulations. Linux AVX20,
  private padded uploads and Linux Arm band dispatch were not run here.
* Branch profiles normally contract signed coefficients directly. With
  only the matrix correction, 768 repeated C/E mismatches against an
  identity sister still missed the LG+R4 full score by 9.36e-5 at length
  5e-6. Raising every category's retry threshold to 1e-5 broke the frozen
  edge regression. That approach was discarded. B retains the 1e-9
  category guard and retries a **site** when its centered mixture total
  is below K × 2⁻¹⁸ for K categories. Each scale is at most one after
  centering. This is a conservative trigger for potential loss of about a
  third of the binary64 significand. The trigger is heuristic. Packed and paired
  kernels return to scalar evaluation, which retries once with the existing
  nonnegative contractions and rQP, r²Q²P derivatives. The uncached path
  compares in log space. No probability is raised to the threshold.
* Retry work stays inside the same likelihood request. Search charges,
  deadline polling, incumbent verification, cache keys, allocation recovery,
  memory restrictions and ranking margins are unchanged. More work within
  an in-flight evaluation can still affect a timed stop.

## Independent scoring

The unchanged [fit probe](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
reproduced all six A model hashes, scores and the 216,142 distinct
case/time matrices by hash. A and B each returned six **incomplete**
fixed-tree fits with process exit 0. DNA used 112/112 evaluations per
case, AA 18/18. Every site is a distinct pattern, 1,536 DNA or 768 AA.
Fresh BEAGLE differed from the corresponding fitted score by at most
9.32e-10. A second B build from the applied patch reproduced every
non-timing probe field.

Signed differences below are independent score minus tested score in nats.
The first two numeric columns use A's parameters throughout. The second uses
uncompressed pruning with B's public matrices. The final three compare
against the actual B fit at **its own** returned parameters. U uses the
25-term uniformization, E uses the independent centered eigensystem and
H uses the higher-precision matrices described below.

| Start | U − A fit | U − B public at A | U − B fit | E − B fit | H − B fit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | +3.166e-8 | +3.818e-8 | +3.166e-8 | +3.166e-8 | +3.166e-8 |
| Skew DNA | −1.863e-9 | +9.313e-9 | −1.863e-9 | −1.863e-9 | −1.863e-9 |
| X1-B DNA | −2.794e-9 | −1.863e-9 | −2.794e-9 | −9.313e-10 | −1.863e-9 |
| Mosaic AA | **−1.531e-6** | 0 | +9.313e-9 | +1.863e-9 | +9.313e-9 |
| Skew AA | **−1.205e-6** | 0 | −9.313e-10 | −8.382e-9 | −9.313e-10 |
| X1-A AA | −2.235e-8 | −9.313e-10 | −1.863e-9 | −1.863e-9 | −9.313e-10 |

Mosaic AA alone changed fitted parameters. Its zero rate stayed zero.
Maximum absolute rate and weight changes were 7.79e-11 and 3.15e-11.
H rose from −5356821.611316122 to −5356821.611313464, a 2.66e-6 nat
increase. H was unchanged on the other five, including Skew AA at
−5274510.506160406. A lower printed score on Skew reflects correction
of the earlier overestimate. The small X1-A difference from the weekend
U value is one binary64 step in the total.

### How to reproduce the independent calculation

Parse the FASTA and binary Newick independently. Use the probe's unrounded
Q, frequencies, rates and weights. Use ACGT and ARNDCQEGHILKMFPSTWYV in
that order. Cache by distinct products of non-root lengths and rates.
For every uncompressed site and category multiply the two projected child
vectors, divide by their maximum and add log maxima with compensation.
Leave impossible vectors zero. Contract the root with the frequencies,
mix in log space and sum site logs with `math.fsum`. Compare with the
public matrix stream in sorted-time, row-major binary64 order.

* For U use μ = max(−Qᵢᵢ), R = I + Q/μ, recursively multiply powers of R
  and use Poisson weights from order 0 through 24. All μt < 1 here.
  For E use NumPy `eigh` on √D Q √D⁻¹, D = diag(π), then transform
  `expm1(tλ)` back and add I.
* For H start from exact binary64 inputs. Halve t until μt ≤ 1.
  Form (Q + μI)ᵏ/k! and μᵏ/k! through order 34, evaluate the two
  polynomials by Horner, divide the matrix by the scalar and square back
  once per halving. Use two doubles per value, error-free sums and
  explicit FMA product residuals with implicit contraction disabled.
  Round each entry once for the same binary64 pruning. For 52 sampled
  matrices across both sets of fits, a separate 64-digit Decimal Taylor
  series in tQ through order 60 gave identical rounded entries. Sample
  the first, first positive, middle and last distinct times and those
  nearest 0.0003570696634257692 and 0.00028666852162765113, deduplicated
  per fit. This increases matrix precision only.
* As a sensitivity check, recompute every original AA matrix with either
  fully rounded or fully fused dot products, keeping this host's libm and
  basis. Maximum entry change was 2.23e-16. All six resulting totals
  matched H at binary64 precision. Other compilers, libraries, FP modes
  and Linux dispatch still require native checks.

## Full likelihood on fixed inputs

Each process loads **A's fixed-tree fit**, constructs a new likelihood
engine and evaluates the entire start tree once. Native used the shared
root path, BEAGLE the fresh CPU double path. Evaluation wall excludes
parsing and engine construction. Process wall and CPU include setup and
exit. Peak is the largest measured process RSS per arm in GiB. Times in
seconds are arm medians. Percentages are 100 × (median paired B/A − 1).
Positive means more time. There was no pinning. The host was shared.
No other benchmark from this task ran alongside the measured repeats.

| Case and backend | Evaluation wall A / B | Process wall A / B | CPU A / B | Peak A / B | Paired wall / CPU change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic AA native | 2.019 / 2.062 | 2.231 / 2.286 | 2.208 / 2.262 | 5.324 / 5.324 | +2.5% / +2.7% |
| Mosaic AA BEAGLE | 2.874 / 2.398 | 3.803 / 3.352 | 3.141 / 3.211 | 9.679 / 9.680 | +8.2% / +6.2% |
| Skew AA native | 2.585 / 3.041 | 2.816 / 3.262 | 2.703 / 2.813 | 5.324 / 5.324 | −15.8% / −2.3% |
| Skew AA BEAGLE | 3.016 / 4.080 | 3.923 / 5.183 | 3.719 / 3.766 | 9.679 / 9.681 | +34.6% / +1.3% |

One warm pair preceded three measured pairs per row. Orders including
warm-ups were AB/BA/AB/BA for Mosaic native and Skew BEAGLE, reversed
for the other two. The three DNA cases and X1-A each had one additional
pair per backend for correctness. All 48 processes exited 0. Scores
repeated exactly within each arm and backend. Against H, A passed 8/24
and missed every gappy AA check. B passed 24/24 with maximum absolute
error 3.17e-8. At A's parameters B returned −5356821.611316113 and
−5274510.506160405 on the gappy proteins in both backends.

B had lower process wall in 5/12 measured pairs. Wall noise was large.
For Skew BEAGLE the paired process walls were 4.41 / 3.94, 3.85 / 5.18
and 3.92 / 5.72, despite a small median CPU difference. Paired ratios
can differ in sign from ratios of medians. No outliers were removed.

To isolate public construction, call the public `transition` method once per
sorted distinct effective time in Mosaic AA then Skew AA at A's fits,
100,870 calls. Load the times before the loop. Accumulate the C→E entry
for observability and check the full matrices separately as above. Use
one warm AB pair, then BA/AB/BA/AB/BA. Loop wall medians were 0.389 /
0.277 s, process wall 0.425 / 0.313 s, CPU 0.339 / 0.271 s, maximum
measured RSS 3.72 / 3.61 MiB. Paired CPU fell 19.9% in this diagnostic.
B uses the four-lane calculation even for a public call. This result
does not predict fit or search time. The cached path already shared
columns, and sensitive profile retries can add work.

As a separate dispatch check, construct the Mosaic AA probe's incremental
engine with sharing off and no class opt-in. With eight workers requested,
this host reported CPU-Double, one fit worker and no classes. It stopped
at 18 evaluations with −5356821.611313448, matching fresh BEAGLE and
within 9.32e-10 of H on its own parameters. This path does not demonstrate
Linux band execution.

## Bounded searches on the gappy proteins

Use the default policy command from each AA entry in the verified
etahour plan. Substitute the binary and fresh output paths, set
`--max-evaluations 655360`, retain `--max-wall-seconds 3600` and run from
the extraction root. This is the [short Linux fit workload](handoff-linux-20261225.md#fitted-model-work)
with eight threads, seed 0, LG+R4, DTLX ML, all roots, adaptive radius-4
staging, unrestricted SPR, batching on, positive-start NNI, automatic η,
sequence seed off, FreeRate scale step off and 100,000 rounds allowed.
The 491,520-charge boundary and main stage together used all 655,360
charges. No run finished a round. The trace records one accepted SPR
per run. The term J adds log sequence likelihood and log **summed**
reconciliation, with zero prior contribution. The table substitutes H
on the actual returned tree and parameters for the sequence term.
RF is the raw symmetric difference of nontrivial unrooted splits to
truth and to the start. Each tree has 9,997 splits.

| Case | Checked J A / B | ΔJ | H − reported sequence A / B | RF truth / start, both | Zero edges, both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | −4297652.141463 / −4297645.174716 | +6.966747 | −1.602e-7 / −1.863e-9 | 600 / 2 | 1,204 |
| Skew | −4234784.374153 / −4234779.076277 | +5.297876 | −1.425e-7 / −3.725e-9 | 626 / 4 | 1,323 |

Both A returns again miss 10⁻⁷. Both B returns pass. Reconciling the
committed trees gave final differences at most 1.10e-11. The unrooted
topologies agree across arms, RF 0. Start-to-truth RF was 602 and 626.
The seven actions remain in the same order. The complete traces and
length-bearing Newicks differ. The largest corresponding length changes
are 0.05699 and 0.03583. Maximum rate changes are 1.76e-7 and 3.27e-8,
and maximum weight changes 8.20e-7 and 5.45e-8 respectively.

The B trace reached the first fit update at charge 415,128 instead of
415,299 on Mosaic, and 415,718 instead of 415,914 on Skew. Scores at that
point differed by under 0.007 nat in each pair. At the boundary B was
ahead by 2.402 and 3.365 nats. Final branch updates were 34,231 / 34,244
and 34,312 / 34,325. The matched charge cap thus allowed **different
work**. These are changes in partial fit outcomes. They do not establish
a better optimum or a general search speedup.

### Live process observations

| Case and order | Process wall s A / B | CPU s A / B | Peak GiB A / B | Fit wall s A / B |
| --- | ---: | ---: | ---: | ---: |
| Mosaic AB | 212.30 / 295.64 | 806.72 / 930.43 | 5.489 / 5.509 | 106.08 / 132.29 |
| Skew BA | 187.28 / 434.67 | 769.01 / 850.77 | 5.492 / 5.434 | 76.30 / 137.08 |

Each pair ran once without warm-up. Other checks and builds overlapped
these runs, especially B. Fit wall is the inclusive sequence parameter
fit phase. B used more CPU and wall in both pairs. The work, host load
and partial trajectories differ, so these observations cannot establish
the cost of the matrix change in isolation.

### Earlier stop in reverse order

An extra pair per case used **65,536** charges, no warm-up and reversed
arm order. Host load had increased, so this was a separate shorter
comparison. The longer searches have one observation per arm. Both
short pairs retained the starting topology and substitution parameters.
They finished zero rounds with zero accepted topology moves. All four
traces record initial and branch scores for each stage. Mosaic used
49,151 / 49,152 charges at the boundary and 16,385 / 16,384 in main.
Skew used 49,152 and 16,384 in both arms.

| Case | Checked J A / B | H − sequence A / B | Branch updates A / B | Wall s A / B | CPU s A / B | Peak GiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic BA | −5263547.815010 / −5263510.001869 | −1.188e-6 / +9.313e-10 | 3,279 / 3,291 | 92.47 / 112.82 | 55.21 / 54.57 | 5.436 / 5.430 |
| Skew AB | −5191785.930188 / −5191459.302069 | −1.102e-6 / −7.451e-9 | 3,232 / 3,237 | 73.57 / 89.20 | 56.37 / 57.98 | 5.444 / 5.423 |

To test the large differences, match lengths by unrooted split, including
tips and summing the two root-adjacent lengths. In each case B changed
five lengths still equal to the start in A. Restore just those five
in a scratch copy of B, then evaluate H without refitting. This took
32.166 of 37.813 nats off the Mosaic advantage and 326.627 of 326.628
off Skew. Thus a change in how far branch optimization got under the
cap matters much more here than the direct numerical correction. At
655,360 charges only two Mosaic and ten Skew lengths differed by more
than 0.001 across arms.

### Deadline control

A separate **4.5 s** wall check kept the 655,360-charge Mosaic cap. One AB pair under load stopped on the wall with feasible
incumbents and no topology changes, RF 602 to truth. A / B used 4,568 /
1,710 charges, 221 / 81 branch updates and 4.847 / 4.889 s of search.
Verification took 12.14 / 10.08 s. Process wall was 19.26 / 16.98 s, CPU
25.35 / 21.44 s, peak RSS 5.942 / 5.943 GiB. Reported J was
−5376140.758275 / −5383219.918191. H minus reported sequence was
−1.291e-6 / −6.519e-9. B returned the lower J here. The wall check
covers termination and verification under unequal work. The internal
deadline does not cap process time.

## Fixed CLI controls and ranking

Use `funded_prefix_checks[case].installed.argv` from the
[weekend receipt](weekend-first-20261226.json), with the selected binary,
fresh outputs and the recorded `dtl_parameters` serialized as JSON.
These are X1-A AA and X1-B DNA, fixed model and root, branches off,
DTLX with T = η = 0, one round allowed, eight threads and a 2,400 s
ceiling. Use the [three isolated zero recipe](weekend-first-20261226.md#zero-edges-and-later-panels)
for LG0. Also run LG with `--free-rate-rates 0,.5,1,10000`,
`--free-rate-weights .25,.5,.24995,.00005` and
`--max-evaluations 39997` for the high-rate control. Its normalized
maximum was 10000.500025. All four controls returned one accepted NNI.

| Control | Charges | B reported J | ΔJ B − A | RF truth / start | Screening counter |
| --- | ---: | ---: | ---: | ---: | --- |
| LG | 1,619,997 | −4368839.401830745 | −1.96e-8 | 120 / 2 | 1,561,463 early targets |
| LG0 | 1,619,997 | −4369269.389088420 | −1.96e-8 | 120 / 2 | 1,560,573 early targets |
| LG with zero and high rates | 39,997 | −4405388.929541963 | −2.33e-8 | 120 / 2 | 0 early targets |
| High-rate GTR | 1,939,997 | −6990942.630230608 | 0 | 126 / 2 | 480 reused scale blocks |

All arms used CPU BEAGLE for the fixed-root engine. A and B agreed on
length-bearing Newick, fixed model fields, charge ledger, ordered action
and evaluation records, warnings and all 78 counters. Only the objective
values in the AA traces changed. DNA traces were identical.
H agreed exactly across arms within each case. All eight checks
passed 10⁻⁷, including the high-rate products near 390 and 750.
Maximum absolute H residual was 2.24e-8 for A and 2.80e-9 for B.

High-rate or zero-rate LG is ineligible for clade screening. The short
high-rate CLI cap alone cannot test admission. A direct check separately
rejected each at a 960,000-placement budget. The guarded high-rate DNA
path remained active.

| Control and order | Wall s A / B | CPU s A / B | Peak GiB A / B |
| --- | ---: | ---: | ---: |
| LG, BA | 23.65 / 18.91 | 49.21 / 48.57 | 6.741 / 6.736 |
| LG0, measured | 34.14 / 49.96 | 49.98 / 50.73 | 6.743 / 6.746 |
| LG with zero and high rates, AB | 33.02 / 40.38 | 45.08 / 45.68 | 6.334 / 6.334 |
| High-rate GTR, AB | 17.68 / 13.46 | 20.55 / 20.00 | 7.855 / 10.936 |
| High-rate GTR, BA | 46.98 / 51.08 | 20.25 / 19.56 | 10.182 / 8.888 |

For LG0 one warm AB pair preceded BA, AB and BA. Its row gives arm
medians and maximum measured RSS. Other rows show single observations. All four pairs reproduced each arm's
tree, trace, model, scores, ledger and counters. B took less wall time
in two measured pairs. Median paired wall and CPU changes were −8.46%
and −0.62%. Wall A / B varied from 31.13 / 28.50 through 34.14 / 49.96
to 92.34 / 66.74 s. The reverse DNA pair investigated the first pair's
RSS gap. The sign reversed with order, while scientific outputs and
counters repeated. These data do not isolate a memory or speed benefit.

For a separate identical-input check, take the LG0 model, modified
start and all 768 patterns. Follow the [panel replay](weekend-first-20261226.md#zero-edges-and-later-panels)
with the `SprClade` append operation, `score_selected` and `filter` on B.
Use three
320,000-move panels and a replay of the last 150,000. Run both independent
and shared scoring. Seed shared scoring with 1,024 open scores on eight
workers. With each panel's maximum minus 1e-5 as the default floor,
open incident moves on the shared path and challenge them with zero on
the independent path. Otherwise open every 1,021st, tie every 251st,
and put every 257th one step toward zero, in that priority order.
Reopen every 97th on replay. Of 2,220,000 decisions, 24,122 survivors
matched bitwise and 2,195,878 drops remained strictly below their floors
after one step toward zero. No incident edge, tie or near tie was dropped.
The counts reproduce the earlier replay.

## Accounting and limits

All 26 CLI processes returned feasible partial results with exit 6,
24 on evaluations and two on wall time. None were missing, crashed or
timed out externally. Each stdout matched its run JSON and passed the
run schema. Each stage ledger summed to the reported evaluations.
Each run had 1,005 warnings, including 1,000 species detection notices.
These were retained. Across nine distinct tested CLI returns per arm,
H passed 9/9 for B (maximum absolute difference 7.46e-9) and 4/9 for A. The
four fixed controls count once per arm after exact within-arm repeat
checks. A missed all four gappy ML returns and the wall return.
Independent audit commands containing those A rows exited 1. The original
six-fit A audit also exited 1. All B numerical comparisons passed.
Reconciliation evidence here includes the CLI's final verification.
The independent calculation replaces only the sequence component.

The controls exercise particular short-time, screening, derivative,
deadline and resource paths. They cannot certify every near-tie decision,
resource limit or long-run ranking. In particular, the two higher checked
655,360-charge scores came with more branch updates and CPU. A short wall
allowance can favor a different trajectory. Keep the original controls
and compare verified scores and RF under both budgets before adoption.

## Reproduction and checks

Use two clean source copies A and B. Keep builds, outputs and test code
in fresh private scratch. The original project source stays unchanged.
Use the local pinned CPU BEAGLE source at
`615c85312953c7febffc0d79b213d060e5302412` for BG. Its API header and MIT
license were checked. The adapter requests CPU and double precision,
no BEAGLE threading, manual scaling and log scalers. The native builds
need no Python. Use the supplied Python 3.12.16 with NumPy 2.5.4, SciPy
1.18.1 and jsonschema for development, with the DTLX package directory
before the general package directory.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
patch -d "$B" -p1 -F0 -i "$A/benchmarks/streamed_spr/lg_matrix_stability.patch"
for arm in A B
do
  src="$A"
  if test "$arm" = B
  then
    src="$B"
  fi
  build="$TMP/$arm"
  cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
  cmake --build "$build" --parallel 4
  c++ -std=c++20 -O3 -DNDEBUG -I"$src/include" "$src/benchmarks/cpu_budget_r4/model_fit_probe.cpp" \
    "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle "-Wl,-rpath,$build/lib" -o "$build/fit"
done
cmake -S "$B" -B "$TMP/ref" -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$TMP/ref" --parallel 4
ctest --test-dir "$TMP/B" --parallel 4 --timeout 1500 --output-on-failure \
  -R '^(sequence_|aa_|edge_|spr_|shared_root|large_native|native_|beagle_|model_|memory_|streaming_|optimizer_|candidate_|parameter_|ml_bounds|cpu_budget|rate_reuse|cli_contract|analysis_contract|validate_|progress_|timing_|directional_root)'
ctest --test-dir "$TMP/ref" --parallel 4 --timeout 1500 --output-on-failure \
  -R '^(aa_cli_independent|free_rate_independent|native_directional_codon|mixture_root|nonreversible_root|model_transfer)_reference$|^aa_correctness$|^edge_exact_regression$'
```

Apple arm64, Darwin 27.3.0, AppleClang 21.0.0, CMake/CTest 3.31.8.
Each clean build emitted 100 compiler warnings, including 51 signedness
conversions and 23 shadowed names. The counts and warning categories
matched. CTest passed **48/48** focused native tests and **6/6** selected
references. The final expanded AA and exact-edge tests passed again in
both builds, 25,938 and 36,240 checks respectively. The new relative
transition test failed against A. All 49 core objects matched between
the two B builds. The patch applied at zero fuzz and the resulting sources
matched the tested files. Patch SHA-256 is
`57cbe398ac8b8910bf689bdf6d92ab9f1fc21dc8655986013c1fe8a5fa82bcfe`.
All 21 specification manifest entries matched.

The AA tests compare LG and WAG with 120-term uniformization, including
signed zero, 1e-200, both sides of dispatch boundaries, ordinary lengths,
reversibility, row sums and the long-time limit. They exercise invalid
distances, ambiguous and missing tips, zero and high category rates,
an identity edge, cached and fresh likelihoods, expanded trials and
compressed profiles. QP and Q²P applied to independent matrices check
the rare-event gradient and curvature alongside the existing finite
differences. The 5e-6 example above now agrees within 4e-12 nats.

Before extraction verify SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Use an empty scratch directory, only safe unique regular-file names and
Python's tar data filter. All 30 files matched
[the inventory](handoff-linux-20261225.json). The etahour plan matched
`cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`.
Use DIR for each case, TYPE for aa or dna and N for 18 or 112 respectively.

```sh
"$build/fit" "$DIR/alignment.fa" "$DIR/start.nwk" "$TYPE" "$N" 8 classes > "$FIT"
```

For the repeated AA likelihood measurements, compile the following
standalone body with the same command as the probe, using `full.cpp`
and output `full`. Pass the rates and weights from **A's** FIT directly
to both arms to avoid a second normalization. Start a fresh process per
observation. Time through exit using a monotonic clock and collect user
plus system CPU and peak resident bytes from Darwin `wait4`.

```cpp
#include "aioi/likelihood.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
int main(int, char** argv) {
    using namespace aioi;
    auto m = make_substitution(parse_model("LG+R4", Datatype::aa), Datatype::aa);
    for (int i = 0; i < 4; ++i) {
        m.rates[i] = std::stod(argv[i+4]);
        m.weights[i] = std::stod(argv[i+8]);
    }
    auto data = parse_fasta(read_text(argv[1]), "aa");
    auto tree = parse_newick(read_text(argv[2]), false);
    bool native = std::string(argv[3]) == "native";
    SequenceLikelihood engine(data, m, native, native);
    auto start = std::chrono::steady_clock::now();
    double score = engine.evaluate(tree);
    auto elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-start);
    std::cout << std::setprecision(17) << score << " " << elapsed.count()
              << " " << engine.backend() << "\n";
}
```

```sh
"$PY" - "$FIT" "$build/full" "$DIR" "$MODE" <<'PY'
import json, pathlib, subprocess, sys
_, fit, binary, case, mode = sys.argv
d = pathlib.Path(case)
with open(fit) as f:
    m = json.load(f)
subprocess.run([binary, d/'alignment.fa', d/'start.nwk', mode,
                *map(str, m['rates']+m['weights'])], check=True)
PY
```

MODE is `native` or `beagle`. The measurement driver also read the
serialized Q and checked it against the reconstructed model before
timing evaluation. For DNA controls supply A's GTR frequencies and
exchangeabilities to `make_substitution` and use the DNA alphabet.

The [endpoint receipt](handoff-endpoints-20261226.md) concerns older,
ungapped Linux searches. Its timings and results are separate. Linux,
the full suite, the five-method comparison and implementation status
remain with the integrating run. No long sanitizer run or convergence
claim is included here.
