# Isolated zero branches in the unrestricted SPR screen

24 December 2026 JST · aioi 0.1.61-dev · supplied 68b7f30b · M4/M6
· RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

On `resume-large-x1-a-aa` the candidate skipped **168,866 of 174,000**
placements and saved **49.60% median paired wall time** across three
eight-worker runs per build using all 768 sites. Scores, trees, history
and stops matched. A separate three-panel check on 144 sites used
3.16 GiB more peak memory.

## Eligibility and decision rules

This candidate extends the [production clade screen](clade-screen-production-20261223.md)
to isolated zero branches. The [Linux control](clade-linux-20261224.md)
had four such branches on the fitted X1 A protein tree. The 19,994
positive edges span 0.0007003006166178381 to 0.753908127373172.
The four zero edges have distinct endpoints below the root. Their
descendants are g04436, the pair g07516 and g07520, the triple g03131,
g03138 and g03139, and the triple g05872, g05876 and g05877.

* Keep the existing unrestricted binary, full-pattern DNA or LG FreeRate
  R4, 8,192–10,000 tip and 150,000 funded placement gates. The boundary
  requires eight workers, default caches, no CPU budget or explicit
  memory plan, positive loss and T = η = 0. The conditioned summed DL
  bound still checks the active rates, detection, origin, ascertainment
  and arithmetic. All positive lengths retain the old tests.
* A zero transition is exactly identity. Isolated identities connect at
  most one observed tip each. A zero at the root boundary, consecutive
  zeros or zero sisters keep the original scorer. Mark every edge
  incident to either endpoint of each zero. This marks the zero stem,
  its parent's edge, its sister and its children. A cut whose stem,
  suppressed parent edge or surviving sister is zero is therefore marked.
  A marked cut or target invalidates the group. Complete disjoint smaller
  groups can still qualify. For any screened placement the fused length
  is a sum of positives, both target halves are positive, the cut keeps
  a positive stem and every zero retains its endpoints. No zero paths can
  merge, split or introduce conflicting observations. The supplied tree
  has 18 marked edges.
* The sparse reconciliation envelope depends on topology and labels.
  Branch lengths have no role in that recurrence. The existing grouping,
  copy and conditioning corrections, prior, incumbent, strict joint and
  component margins, stable heaps, fitted ordinals and exploration with
  the NNI offset remain in force. No score, length or rate is substituted.
  Only the ordinary cursor spends evaluations. A nonfinite retained
  midpoint abandons the speculative panel before any of its drops are
  used. The ordinary scorer can recheck the full tree.

## Sequence arithmetic before any rejection

The [native upper bound](spr-bounds-20261216.md) uses the residual tree
and the maximum cut-stem conditional **within each rate**, then sums the
weighted classes. Reversing an identity has unit ratio on its diagonal
and zero support in both directions elsewhere. A positive-edge path uses
the stored matrices and existing reversal and split slack, including the
new fused edge. A finite score on the source or on retained rows alone
cannot rule out losing a whole class under shared scaling.

The additional guard runs on large filtered zero-edge scans with the
shared activity supplied by the boundary. Independent transfer and
lossless filters keep their old path. Positive trees allocate no extra
scale table. On the guarded path, disable the optional target penalties.
Check actual positive full and half matrices for entries at least 10⁻¹²,
diagonals at least 10⁻⁵ and row sums at most 1.000001. Uncertain source
matrices disable filtering. Check the fused matrices per cut. Require
positive stem and target and total log reversal and split slack below 0.5.

For each pattern, write M(v) for a power-of-two upper estimate of the
peak of the stored full projection at v, including its binary exponent.
A tip starts with inside peak one. For children a and b propagate

```text
K(tip) = max(1, M(tip))
K(v)   = max(M(v), K(a) M(b), M(a) K(b))
```

At the root use only the two products. This bounds the product along
**every** root-to-target path of the off-path sister peaks and the
unprojected target peak, up to roundoff. Stopping at an internal target
costs at most M(a) M(b) before rounding. Off-path projections are the
same stored rows in both evaluations, even if some rate entries vanished.
Recompute the fused sister peak and the ancestors of suppression for
each cut. Retaining the old sister K can only enlarge this bound. With
P equal to the residual root K times the cut stem M, require the measured
per-site ceiling W to satisfy log W > log P − 190 log 2. One uncertain
site forces **all** targets of the cut to ordinary midpoint scoring, even
if an earlier block alone would have dropped them.

The margin uses the scorer's binary64 scaling convention. Every nonzero
unprojected product has stored peak at least 10⁻⁶⁵ after rescaling. A
positive projection has peak at least about 10⁻⁷⁷ and an identity preserves
the peak. A zero vector on the residual tree or stem makes W unusable.
In units of P, the final join can magnify an absolute rounding loss by
about 10²⁰⁷ at most, allowing 10⁶⁵ each for the two pre-half-edge rows
and 10⁷⁷ for the projected stem. Earlier path products involve at most
two projected rows. The row-sum allowance across 20,000 edges contributes
less than a factor of 1.03. Even 10⁴ final operations at a subnormal unit
of about 5 × 10⁻³²⁴ leave an absolute error below 10⁻¹¹¹ P. The existing
relative rounding pads still apply. The reverse path retains at least
exp(−0.5) before rounding. In the midpoint split sum the term at the
original parent state alone retains at least 10⁻¹⁷ / 1.000001 of the
forward mass. The positive stem retains at least 10⁻¹² / 1.000001 of
its within-class peak. Thus a passing W above 2⁻¹⁹⁰ P leaves midpoint
mass above 10⁻⁸⁸ P before rounding. This is a conservative numerical
guard under the existing nearest-rounding, gradual-underflow and libm
assumptions. It gives no general interval guarantee for arbitrary
floating-point environments or for the ordinary scorer itself.

## Reproduction

A is the untouched project copied to private scratch before edits.
B is the working copy. Both reported 0.1.61-dev, unversioned. Shared
macOS 27.0.1 arm64, AppleClang 21.0.0.21000334, CMake 3.31.8, C++20
Release with `-O3 -DNDEBUG`, BEAGLE 4.1.0 CPU double from
`615c85312953c7febffc0d79b213d060e5302412`. Python 3.12.16 handled
development checks and timing only. No affinity or reserved cores.
Hardware counts were unavailable in the sandbox.

| SHA-256 | Artifact |
|---|---|
| `2d89e7cf9b832acf0b2f920cfec6fd93382972c160ff3b4a7c7d9fee0a741178` | A executable |
| `ff740f54f065918501e267cd3639923050e899d190487fd8e0573ca11dd1a577` | B executable |
| `32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8` | inputs.tar.gz |
| `d08d36db23b7f044990496736f9d4ad3c99ac6d55e0535465e8f97d8df9d0330` | linux.json |

Use the specified toolchain on PATH. S is fresh scratch with TMPDIR
inside it. Use the pinned BEAGLE source for both builds. Run these
commands with SRC and BUILD set to the source and scratch build of each
arm. A used the aioi and aioi_spr_boundary_tests targets.

```sh
export PYTHONDONTWRITEBYTECODE=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --parallel 4
```

Verify the archive hash first. Reject absolute names, parent traversal
and members other than regular files or directories. Extract to empty
scratch with Python tarfile's data filter. Run from that directory with
a fresh OUT per process. The fitted tree is a fresh start with all
10,000 labels and the original mapping to 1,000 species. The arguments
follow the receipt's fitted AA vector. For full sites set CAP to 193997
and ALIGN to the original alignment. For the controls take the first
144 residues of each FASTA row, preserving headers and LF endings
(SHA-256 `0afec7c727fbc6de1321e9f5e0b37e6b4c10d09bcf6c7381f9f09389f2998bcb`),
and use CAP 169996 or 680000.

```sh
F=resume-large-x1-a-aa
printf '%s\n' '{"duplication":2.20077,"transfer":0,"loss":1.564}' > aa.json
"$BUILD/aioi" infer --species-tree "$F/species.nwk" --gene-tree "$F/start.nwk" \
  --alignment "$ALIGN" --mapping "$F/mapping.tsv" --datatype aa --model LG+R4 \
  --reconciliation DTLX --parameter-mode fixed --threads 8 --seed 0 \
  --root-search fixed --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging off --spr-batching off --nni-batching off \
  --max-evaluations "$CAP" --max-rounds 1 --max-wall-seconds 2400 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/result" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 30 \
  --x-rate fixed:0 --dtl-parameters aa.json --branch-optimization off \
  --free-rate-rates 0.13731480773498894,0.4126574221144735,1.207917253961966,3.277176902050291 \
  --free-rate-weights 0.3182108545679704,0.31347442231623485,0.18368169164140388,0.18463303147439086
```

## Production CLI results

Serial pairs on the same shared host, 07:21–07:25 JST. Start Python's
monotonic nanosecond clock just before fork and stop after wait4. Sum
child user and system seconds and take Darwin ru_maxrss in bytes.
Redirect both streams to fresh files. The excluded BA warm-up and all
three alternating measured pairs used 768 sites, 768 distinct patterns
and 174,000 SPR placements. The last two rows are single 144-site
controls without warm-up. Preliminary runs before narrowing the extra
checks to the boundary scorer are excluded.

| Series | Order | Wall s A / B | CPU s A / B | Peak bytes A / B | B drops / SPR |
|---|---|---|---|---|---|
| Warm-up | BA | 28.021163417 / 14.372004792 | 91.970718 / 44.917953 | 7184334848 / 7291748352 | 168866 / 174000 |
| 1 | AB | 28.541991875 / 14.213010791 | 93.001997 / 44.578717 | 7185563648 / 7297384448 | 168866 / 174000 |
| 2 | BA | 28.681078000 / 14.455728084 | 92.824017 / 45.527103 | 7185842176 / 7292698624 | 168866 / 174000 |
| 3 | AB | 29.001654042 / 15.750806583 | 92.995241 / 46.726177 | 7185285120 / 6886834176 | 168866 / 174000 |
| Below gate | AB | 8.825258333 / 8.476411125 | 22.410247 / 22.019540 | 2984804352 / 2984574976 | 0 / 149999 |
| Three panels | BA | 16.992001209 / 8.504138250 | 64.067401 / 18.374232 | 3056566272 / 6450053120 | 640538 / 660003 |

A dropped zero placements throughout. On full sites, median wall was
28.681078000 / 14.455728084 s and median CPU 92.995241 / 45.527103 s.
Savings computed as 100 × (1 − median of paired B/A) were **49.60%
wall and 50.95% CPU**. The median inclusive SPR midpoint phase was
19.662783333 / 5.259584791 s. These phases overlap other work.
The measured maximum peak rose 106.375 MiB. The longer 144-site control
used **3.16 GiB more** at peak. A second large panel permits the existing
projection cache of up to 8 GiB. Single control observations give no
speed estimate.

All 12/12 processes returned the intended partial result, exit 6,
`budget_exhausted` at `max-evaluations`. Each charged one initial score,
19,996 NNI and exactly the indicated SPR prefix. The next SPR was attempted
but uncharged. Each accepted one NNI and zero SPR moves. Search fields,
model, scores, reconciliation state digest, ordered Newick including
lengths and search JSONL matched within each condition. Corrections of
0.5748093658550862 are already included in R. Prior was zero.

| Sites | Log sequence | Log of summed reconciliation | Joint | Tree / history SHA-256 prefixes |
|---|---:|---:|---:|---|
| 768 | −4196960.858045846 | −25033.981643441202 | −4221994.839689287 | `431221180a879c0a` / `ffaae7a90ca0de5d` |
| 144 short | −758618.4461273054 | −25033.98521253872 | −783652.4313398441 | `a74803e8d445bfa8` / `0f9c22e430d1370e` |
| 144 long | −758618.4461273054 | −25033.98521253872 | −783652.4313398441 | `a74803e8d445bfa8` / `d07e0cb9604d490d` |

The independent check used the repository's trees.py parser and sorted
unique labels. Require 19,999 binary-tree nodes and 9,998 internal
non-root clades. Discard terminal splits and take the smaller bit-set
integer of each complementary pair to get 9,997 unrooted splits.
Raw symmetric differences between arms were **0 rooted and 0 unrooted**
in all six pairs. Unrooted RF to start was 2 and to truth 8 throughout.

## Checks and limits

A scratch C++20 replay linked B's core and CPU library. Use the same
LG rates and weights, complete detection and the initial objective
−4221994.9550335715. Take 174,000 moves with `SprClade::append`. Apply
the source mask, conditioned floors and shared-activity sequence filter.
Separately call `score_selected` without floors in a fresh eight-worker
workspace. Advance a materializing SprCandidates cursor and compare
every endpoint, evaluating UndatedDtl on each view with η = 0.
All 174,000 sequence, conditioned R, correction and joint scores were
finite. All 5,134 survivors matched bit for bit, including 157 masked
positions. Every one of 168,866 rejections had a finite floor. Minimum
floor minus unfiltered sequence was 99.746668244712055. Minimum incumbent
minus unfiltered joint was 99.746678301133215. This audit compares the
ordinary midpoint decisions that trigger full rechecks. It does not
evaluate every placement with BEAGLE.

The new isolated-tip admission assertion failed on A with
`Isolated zero disabled the entire scan`. The [boundary test](../../tests/unit/spr_boundary_tests.cpp)
compares eight workers with seven unfiltered workers on 8,192-tip DNA,
including an isolated tip, the four stem sizes, a chain, a conflict
requiring panel fallback, the positive winner and budget stops. It also
checks zero sisters, last-block impossibility, a tiny matrix entry
despite passing model and length tests, and opposing rate classes.
The ranked replay checks all 18,323 positions in each of three rate
generations on both the original positive fixture and the new four-zero
fixture, including fitted branches, exploration, near ties and the
three stable shortlists.

Use the B build for native tests, then reconfigure it with reference
tests and the specified Python. Use separate scratch for sanitizers.

```sh
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure
cmake -S "$SRC" -B "$BUILD" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$BUILD" --parallel 4 --target aioi aioi_history_tests
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure \
  -R '^(native_history|model_transfer|representative_derivation|x1_exact)_reference$'
cmake -S "$SRC" -B "$S/san" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$S/san" --parallel 4 --target aioi_spr_boundary_tests \
  aioi_parallel_spr_reconciliation_tests aioi_sequence_candidate_tests
UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir "$S/san" --parallel 3 --output-on-failure \
  -R '^(spr_boundary|parallel_spr_reconciliation|sequence_candidate_correctness)$'
```

Native Release passed **86/86** in 61.11 s and the selected development
references passed **4/4** in 2.44 s. ASan and UBSan passed **3/3** in
161.22 s. The 21 preserved bundle hashes and the manifest matched.
Compilation retained existing warnings. Checks overlapped each other
after the timed pairs.

### Scope for integration

The longest prefix covers 0.1652% of 399,516,058 placements. Only the
174,000-placement series used all 768 sites. Wall deadlines can change
the prefix reached. Complete neighborhoods, branch-optimized convergence
and machine-independent gains remain unverified. The full Python suite
was outside this run. The supplied Python lacks SciPy and jsonschema for
the independent AA and FreeRate scripts. No ThreadSanitizer run here.

The parent run owns Linux testing, the five-method comparison on the
integrated executable and the implementation status entry. Retest after
integration with any grouping changes. Keep the endpoint mask and shared
boundary activity on replay and check memory on long full-site panels.
