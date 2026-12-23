# Replaying a compact inherited SPR scan

23–24 December 2026 JST · supplied main snapshot `0dacff59`, 0.1.61-dev · opt-in C++20 experiment

**On complete 502-tip scans with unchanged inputs, replay saved a median
9.25% of paired two-pass wall time for DNA and 11.41% for AA.** Replay won all
eight measured pairs against fresh integrated screening. Every
measured pair matched its science digest. The Release controls and real
windows made 4,741,888 position comparisons with zero violations.
These numbers describe a fixed-source component. The frequency of useful
replays after real ML fitting remains unknown.

[Probe](../../benchmarks/streamed_spr/clade_replay.cpp) ·
[Integrated ranking](clade_joint-20261223.md) ·
[R ceiling](clade_rec-20261223.md) ·
[Native sequence filter with a clade R ceiling](clade_search-20261223.md) ·
[Where refitting happens](spr_revisit-20261223.md)

## What the pair measures

Both arms start with one parsed, immutable input. Each pass constructs its own
models, pattern compression, incumbent, cursors, ranking and scoring workspaces.
The probe includes `clade_joint.cpp` with its entry point renamed. It reuses its
input and fixture code, partition, cutoffs, candidate comparators, ordered
readout, small-workspace tie replay, digests and equivalence checks. There is
no patch or production dispatch change. This is M4/M6 component evidence for
AIOI_SPEC v0.3.0 §§8.2–8.5, 12–13 and 15.3, covering aspects of RQ-04, 05,
08–12, 16–18 and 20.

The stream is unrestricted rooted binary SPR on the same source, with
inherited branch lengths and zero-based legal ordinals. Detection is one,
origin uniform, exposure unit, ascertainment enabled, T = η = prior = 0.
Starting D/L is 1.84687/1.1681 for default GTR+R4 and 2.20077/1.564 for
default LG+R4. All sites count. The objective adds log sequence likelihood S
and log summed reconciliation R. There are no NNI seeds, root search, MAD,
local MSC, acceptance, convergence or terminal-tree accuracy measurements.

* `base` runs the same fresh screen twice. Both arms use the clade R bound
  and native site-block S filter from the `clade_search` experiment, with
  `clade_joint`'s panel sizes, rank gates and window semantics. This schedule
  evaluates exact R on the owner for survivors. Sequence scoring can use all
  requested workers. The experiment does not require production boundary
  admission. Positive loss rules out the zero-loss shortcut.
* `trial` additionally pays to record a pair of maxima per complete group in
  pass one. Pass two can substitute an R maximum for a new R query. Given
  a valid S maximum and either a reused or fresh R ceiling, it can also
  omit the entire group before sequence screening. Everything else takes the
  same fresh path. No maximum is ever used as a candidate score.
* A window has its own empty ranks and an exact seed of up to 4,096 moves.
  Subsequent panels contain at most 160,000 moves. Every tested ordinal,
  even a rejection, advances the canonical cursor and consumes one count.
  `stop=end` requires reaching the end and checking exhaustion. Otherwise
  `stop=count` is the requested prefix limit. Out-of-range windows fail.
  Exploration protects the four full-stream ordinals ⌊kN/4⌋, k = 0…3,
  whenever present. A nonzero offset imports no prior ranking.

### Why the maxima cover every member

`Partition::groups` reconstructs disjoint complete clades of 3–63 target
edges under a single cut. It checks consecutive endpoints against the fixed
postorder. Panel boundaries and holes can leave smaller clades. Eligible
pendant singletons outside the groups can receive a fresh R ceiling only.
An unavailable R bound leaves an open floor. No seed or singleton occupies
replay space.

Freeze the three full heap cutoffs at panel entry. Write J for the smaller
of the incumbent objective and the eighth joint score, S₄ and R₄ for the
fourth component scores. All cutoffs must be finite. A group can be
skipped only without protected entries and with all three strict tests

```text
U_R < R₄ − 10⁻⁶
U_S < S₄ − 10⁻⁵
U_R + U_S < J − 10⁻⁵
```

For an unprotected individual passing the R test, the native filter gets
`f = min(S₄, J − U_R) − 10⁻⁵`. Other floors are −∞. The filter retains
its matrix tests, summation safeguards and padding. Each evaluated member
contributes the maximum of its raw and any ordinary contender scores per
component. **Every filtered member** contributes the R ceiling used for its
floor and the binary64 predecessor of f. This uses the native contract
S < f, independently checked against the dense score. The componentwise
maximum includes these contributions even when no member survived.
Missing or nonfinite contributions fail the run. The two maxima can come
from different moves, making their sum conservative.

The joint gate protects the ordinary recheck at incumbent − 10⁻⁶, including
the integrated neutral zero-edge test. Improvements and running winner
changes use the original strict 10⁻⁸ rule. Heap insertion tracks the 10⁻⁶
tie band and stable ordinal tie breaks. Small-workspace tie replay happens
after the scan. The ordered shortlist deduplicates 8 joint, 4 sequence,
4 reconciliation and exploratory entries.

### Identity and changes between passes

The cache pins objects constructed const for this pair alone. The same
input owner binds rooted topology and node IDs, edge lengths, tip names,
species, detection, mapping, alphabet, masks and site order. Compression
is deterministic on that input. Separate immutable rate and substitution
owners cover D/T/L and all substitution tables, categories, rates and
weights. A different owner misses even for equal contents. The budget,
offset, workers, exception owner and round-to-nearest environment must
agree. Traversal, eligibility, panel schedule, scorer and other model
options are fixed in this executable. Each record also matches its exact
global half-open interval, cut and target root against the regenerated
complete clade. No hashes authorize reuse.

| Second pass | Actual change | Reuse allowed |
|---|---|---|
| `shared` | None | R and S |
| `r_changed` | D/L = 0.25/0.15, still T = η = 0 | S only |
| `s_changed` | R4 rates 0.7, 0.9, 1.1, 1.3 with weights 0.1, 0.4, 0.4, 0.1 | R only |
| `both_changed` | Both parameter updates | Neither |
| `fitted` | New stored tree at offset + min(count − 1, 4,133) | Neither |

The fitted control materializes the actual move and halves the pruned stem
(or sets a stem ≤ 0.001 to 0.003). Its original ordinal receives an open
floor, a full stored-tree score and protection from inherited tie replay.
This models a refinement without running an optimizer. It deliberately
invalidates the entire cache. In a true fit the incumbent could also change.

On this build each record has 48 bytes of payload. A 256 MiB payload cap
then leaves subsequent groups for fresh screening. Container overhead is
additional. There is no persistent per-move array. The verification oracle
and partial sorts retain one panel at a time. The integrated small-input
tie list is confined to fewer than 500 tips.

## Verification

In `verify`, every pass of both arms gets its own unscreened oracle.
A separate ordinary `next()` cursor, dense `SprSequenceLikelihood::score`
and owner `UndatedDtl::evaluate` score every placement, including every
proposed rejection. The recorded and active maxima must cover their
respective scores without tolerance. Each rejection must miss all three
cutoffs, have no oracle flags and, for an individual rejection, fall below
its actual floor. Retained raw scores, rechecks, correction, objective and
flags must match bitwise. The oracle independently partial-sorts each panel
together with the previous top k. A previously excluded candidate cannot
enter a later top k. Direct comparisons cover the shortlist, recheck and
improvement trace, logical counts, best objective and canonical rooted
winning topology. The oracle saves the cursor's winning tree independently
of the live winner's `apply_spr`.

`AUDIT compared` counts live position comparisons, including both passes
and both arms, with repeated first passes. The five standard scenarios give
20 × COUNT. `--self-test` also includes four stress scans and a two-pass
offset control. Its adverse DNA generation uses D/L = 0.001/0.5 and FreeRate
inputs (0.001, 0.002, 0.003, 10) with weights (0.3, 0.3, 0.399, 0.001).
For each of the three parameter changes a separate shadow ranking blindly
using the old pair of maxima must lose a real top-k entry. A missing
counterexample fails the test. No shadow value sets a live cutoff. The
offset control materializes the last exploratory ordinal and checks its
presence after small-workspace refinement. Guard tests also exercise
nonfinite inputs, exact equalities, identity changes and interval mismatches.

### Observed coverage

The generated DNA and AA families have 64 tips, eight species, 201 sites,
ambiguities and two exchanged tips. OG denotes floored OG0000042 with
502 tips in 24 species, 1,503 DNA sites (1,500 patterns) or 501 AA sites
(501 patterns). There are 977,772 legal OG placements.

| Check | Offset | Count per scan | Workers | Position comparisons | Rejections audited |
|---|---:|---:|---:|---:|---:|
| Generated, both alphabets, standard cases | 0 | 14,620 | 8 | 584,800 | 392,984 |
| OG DNA | 0 | 84,113 | 8 | 1,682,260 | 1,506,103 |
| OG AA | 0 | 84,113 | 8 | 1,682,260 | 1,506,321 |
| OG DNA including exploratory 244,443 | 238,000 | 12,289 | 3 | 245,780 | 154,598 |
| OG DNA last position | 977,771 | 1 | 1 | 20 | 0 |
| X1 B DNA | 0 | 24,001 | 8 | 480,020 | 387,438 |

All listed audits finished with zero violations. The self-test total including
the stress and fitted controls was `AUDIT compared=651548 violations=0`.
The generated shared passes skipped 9,390 DNA and 9,436 AA placements by
whole groups on replay. Generated shared DNA also made 396 shortlist
rechecks. A one-position terminal window took the exact path, with zero
recorded groups. Invalid or out-of-range counts, negative offset, zero or
excessive workers, invalid alphabet and unknown mode failed. A missing input
returned aioi code 2.

X1 B DNA has 10,000 tips, 1,000 species and 1,536 patterns. Its prefix
covers 24,001 of 399,513,396 legal moves. The 527 recorded groups used
25,296 bytes and included 19,371 filtered positions. Shared replay and
R-changed replay both skipped 19,343 placements in groups, screened out
29 more and scored 4,629 exactly. With changed S, the R hits saved 527
bound queries but no groups could be skipped. All five cases kept the
incumbent. Verification peaked at about 5,802 MiB with the live and oracle
workspaces together.

Both 84,113-position OG prefixes stored 3,392 groups (162,816 payload bytes).
Of the 75,276 DNA and 75,286 AA sequence rejections on the recording pass,
74,079 and 74,077 respectively contributed certificates. The remainder
were outside recorded groups. No cap overflow occurred. Each column below
counts replay positions or group lookups in `trial`. The fresh arm makes
zero lookups. A hit means the component maximum is available, even if its
group cannot be skipped.

| Scenario | R hits / misses | S hits / misses | Group drops DNA / AA | Remaining S drops DNA / AA | Exact DNA / AA |
|---|---:|---:|---:|---:|---:|
| Shared | 3,392 / 0 | 3,392 / 0 | 73,980 / 73,438 | 1,303 / 1,853 | 8,830 / 8,822 |
| R changed | 0 / 3,392 | 3,392 / 0 | 31,136 / 31,520 | 44,299 / 43,913 | 8,678 / 8,680 |
| S changed | 3,392 / 0 | 0 / 3,392 | 0 / 0 | 75,268 / 75,288 | 8,845 / 8,825 |
| Both changed | 0 / 3,392 | 0 / 3,392 | 0 / 0 | 75,416 / 75,438 | 8,697 / 8,675 |
| Fitted | 0 / 3,392 | 0 / 3,392 | 0 / 0 | 75,275 / 75,285 | 8,838 / 8,828 |

With shared inputs, both prefixes retained 13 entries and one exploratory
position. DNA had 123 contender rechecks and AA had 88. Ordinal 1,999
won on both, at −168612.58310686244 and −82988.86594582675 respectively.
Their shared two-pass SHA-256 values were

```text
DNA 442b32e755083bbcd72f677c13aca3a884b75dfdc31f97d37be50a51e1c6e2ca
AA  bb6c2fba4edc867ee0d26fd4490fc525f81439ed4c8166d260d205e78cd290e8
```

## Performance

Each round uses the same Release build and eight-worker limit, all sites,
DNA then AA, a fresh process per arm and the same file inputs. Each shared
series starts with an excluded warmup. The changed cases follow those
warmups on the same prefixes. No other build, check or benchmark from this
task ran during the timed series. The host was shared and unpinned. Times
are seconds unless marked. RSS is the largest measured high-water mark in
MiB. Wall changes are the median of 100 × (trial/base − 1) within rounds.
Negative values mean lower wall time. The two passes include parsing once
per process, repeated setup, the exact seed twice and ordered readout.

### Fresh screen comparison

On the 84,113-position OG prefixes, I reran the three existing
[clade_joint](clade_joint-20261223.md) screen variants alongside the native
R ceiling plus native S filter used here. Medians below compare one actual
fresh scan per arm per measured round, including parsing. The native column
uses `base.first_s`. Its timer includes winner materialization and both
benchmark drivers include their own digest work. Only the two-pass
base/trial pair isolates the effect of recording and reusing maxima.

| Alphabet | Exact R + S filter | Group | Hybrid | R ceiling + S filter |
|---|---:|---:|---:|---:|
| DNA | 0.957 | 1.920 | 1.212 | 0.879 |
| AA | 1.957 | 4.744 | 2.377 | 1.607 |

The native R ceiling plus S filter had the lowest median on each
prefix here. It is the fresh schedule in **both passes** of the baseline.
The three existing controls agreed in their ranking and trace digests,
which also match the corresponding published prefix digests. All four
schedules agreed on the reported winner and objective. Parsing, worker
schedules and host load limit the precision of these one-pass comparisons.

### Shared parameters

Measured wall totals are for both passes. Brackets show the observed
minimum and maximum. Counts of faster runs use strictly lower trial time.

| Input | Base total | Trial total | Paired change [range] | Faster | CPU base / trial | RSS base / trial |
|---|---:|---:|---:|---:|---:|---:|
| OG DNA prefix | 1.814 [1.498, 2.125] | 1.367 [1.043, 1.597] | -27.4% [-38.7%, -5.4%] | 4/4 | 5.787 / 4.156 | 893 / 904 |
| OG AA prefix | 3.511 [2.663, 3.860] | 3.175 [2.133, 3.500] | -15.8% [-20.2%, 4.8%] | 3/4 | 11.549 / 9.483 | 1458 / 1437 |
| OG DNA full | 13.032 [12.871, 19.479] | 11.826 [11.595, 12.783] | -9.25% [-40.5%, -0.7%] | 4/4 | 41.928 / 33.005 | 983 / 951 |
| OG AA full | 28.951 [28.735, 34.358] | 25.647 [24.262, 33.139] | -11.41% [-15.6%, -3.5%] | 4/4 | 99.620 / 77.944 | 1510 / 1522 |

| Input | Base first / second | Trial first / second | Trial aggregation ms | Cache payload bytes |
|---|---:|---:|---:|---:|
| OG DNA prefix | 0.879 / 0.903 | 0.910 / 0.457 | 0.342 | 162,816 |
| OG AA prefix | 1.607 / 1.765 | 1.916 / 1.251 | 0.340 | 162,816 |
| OG DNA full | 6.662 / 6.415 | 6.745 / 5.107 | 4.062 | 1,999,440 |
| OG AA full | 14.467 / 14.660 | 14.490 / 11.157 | 3.964 | 1,999,440 |

Times in each column are medians, so component medians need not sum to
the median total. Full DNA varied substantially. Its slowest fresh pair
took 19.479 s, while the other three were within 12.871–13.162 s. The
slow pair was retained. CPU time also fell for both full scans. Full AA
used 12 MiB more peak RSS, full DNA 32 MiB less. The small payload alone
cannot explain that variability in the larger scorer workspaces.

The complete OG scans visited all 977,772 legal moves on each pass,
1,955,544 charges per arm, in eight panels per pass. Each trial replay used
41,655 R hits and 41,655 S hits, no misses, and four exploratory ordinals.
No cap overflow occurred. Reusing maxima cut R ceiling queries from 56,401
to 14,746. The initial exact seed and ungrouped positions still cost time.

| Alphabet | Certified omissions | Replay group drops | Additional S drops | Exact first / second | Rechecks | Retained | Winner | Best joint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DNA | 898,054 | 889,087 | 23,163 | 65,717 / 65,522 | 5,028 | 16 | 403,885 | −168587.76156007606 |
| AA | 899,574 | 883,266 | 30,559 | 64,026 / 63,947 | 3,149 | 18 | 404,757 | −82926.212649089008 |

In both alphabets the baseline recomputed the first-pass counts on pass
two. Most group skips replace work that the fresh screen would already
have rejected partway through sequence scoring. DNA completed 195 fewer
midpoints and AA completed 79 fewer. Their gains cannot be estimated by
multiplying the number of group skips by a full likelihood cost.

The complete scans use the timing modes. The winners, objectives to printed
precision, rechecks, improvements and retained counts agree with the
[previous full dense audit](clade_joint-20261223.md). Independent per-drop
recomputation here covers the audit windows above. The complete timed
scans were compared by their two-pass science digests.

```text
DNA fb9492e266c932d37c620d7e1e0e81e578ea3c76b47e55a203a7aa88e38e05d0
AA  ed90d339aa02469f58f4f05b52f7131c90e5b56b0573c421acaac302a8321509
```

### Changes between passes

The four changed cases use the 84,113-position windows. Two measured
pairs per case illustrate the costs when one or both lookups miss.

| Input | Change | Base total | Trial total | Paired change [range] | Faster | CPU base / trial | RSS base / trial |
|---|---|---:|---:|---:|---:|---:|---:|
| DNA | R | 1.148 [1.122, 1.175] | 1.044 [1.018, 1.070] | -9.1% [-9.2%, -8.9%] | 2/2 | 5.114 / 4.732 | 872 / 750 |
| DNA | S | 1.177 [1.148, 1.206] | 1.284 [1.189, 1.378] | 9.3% [-1.4%, 20.0%] | 1/2 | 5.183 / 5.141 | 809 / 923 |
| DNA | Both | 1.126 [1.086, 1.166] | 1.109 [1.074, 1.145] | -1.2% [-7.9%, 5.5%] | 1/2 | 5.210 / 5.123 | 780 / 926 |
| DNA | Fitted | 1.092 [1.076, 1.109] | 1.116 [1.062, 1.169] | 2.1% [-1.3%, 5.4%] | 1/2 | 4.981 / 5.140 | 897 / 901 |
| AA | R | 2.406 [2.276, 2.536] | 2.232 [2.103, 2.361] | -6.7% [-17.1%, 3.7%] | 1/2 | 10.685 / 9.714 | 1439 / 1436 |
| AA | S | 2.329 [2.232, 2.425] | 2.182 [2.152, 2.211] | -6.1% [-11.3%, -0.9%] | 2/2 | 10.725 / 10.471 | 1305 / 1468 |
| AA | Both | 2.234 [2.199, 2.269] | 2.491 [2.318, 2.664] | 11.4% [5.4%, 17.4%] | 0/2 | 10.590 / 10.707 | 1279 / 1417 |
| AA | Fitted | 2.239 [2.204, 2.275] | 2.435 [2.339, 2.531] | 8.8% [2.8%, 14.8%] | 0/2 | 10.365 / 10.726 | 1201 / 1342 |

The R-only change still allowed the S certificate to eliminate over 31,000
positions in each replay. Changing S removed that opportunity. An R hit
can then avoid a query or tighten the individual floor. DNA wall time rose
in one of those pairs despite a similar CPU total. With neither component
reusable, both AA pairs slowed for each of the two complete-miss cases.
Recording alone took around 0.33 ms on these prefixes. The observed
variation includes much larger differences in first-pass scoring time,
even on identical work. Two pairs cannot isolate a small lookup penalty
or establish a general speedup after a fit.

The Release timing series ran from 00:04:06 to 00:14:18 JST on December 24.
All 32 measured base/trial pairs matched their two-pass digests. Every
timed prefix row also matched its corresponding audited digest, physical
drop and hit counts, rechecks, best objective and winner. The shared
warmups matched too.

### Implications for ML

The shared case measures the opportunity when a replay is certain and
both effective inputs stay fixed. An actual optimizer can record a scan
without ever replaying it. Fitting D or L can invalidate R even when T
and η remain zero. A change in FreeRate categories, Q, patterns or branch
lengths can invalidate S. A new tree owner here conservatively invalidates
both, even for a length-only change. Accepted moves, new roots, different
mappings and new fitted exceptions also prevent reuse. The fixed-rate
prefixes do not estimate how often ML reaches the same generation.
[The earlier replay experiment](spr_revisit-20261223.md) describes real
refits that change the effective inputs.

Before any adoption decision, instrument actual refits and count replays,
component matches, stored exceptions and time saved per attempted first
pass. Check large complete neighborhoods, memory budgets and error paths
inside the production search. The full 10,000-tip sweep, terminal trees,
RF, Linux, ThreadSanitizer, the full native and reference suites and the
five-method integration are outside this component comparison.

## Reproduction and counters

Darwin 27.0.0 arm64, AppleClang 21.0.0.21000334, CMake 3.31.8,
C++20 Release, local BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
Use a disposable source copy. `BEAGLE` points to that pinned source.
`DATA` names the supplied positive-transfer fixture root. Each directory
is read only for `start.nwk`, `mapping.tsv`, `alignment.fa` and
`species.nwk`. The second executable below is the unchanged one-pass control.

```sh
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/clade_replay.cpp)
target_link_libraries(probe PRIVATE aioi_core)
add_executable(joint benchmarks/streamed_spr/clade_joint.cpp)
target_link_libraries(joint PRIVATE aioi_core)
CMAKE
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cmake -S . -B release -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build release -j3 --target probe joint aioi_spr_boundary_tests \
  aioi_parallel_spr_reconciliation_tests aioi_sequence_candidate_tests \
  aioi_spr_stream_tests aioi_spr_compatibility_tests aioi_spr_dtl_neighborhood_tests
ctest --test-dir release --output-on-failure \
  -R '^(sequence_candidate_correctness|spr_stream_correctness|spr_public_compatibility|spr_boundary|parallel_spr_reconciliation|spr_dtl_neighborhood)$'
release/probe --self-test
D="$DATA/floored-OG0000042-dna"
A="$DATA/floored-OG0000042-aa"
X="$DATA/large-x1-b-dna"
release/probe "$D" dna 0 84113 verify
release/probe "$A" aa 0 84113 verify
release/probe "$D" dna 238000 12289 verify 3
release/probe "$D" dna 977771 1 verify 1
release/probe "$X" dna 0 24001 verify
cmake -S . -B sanitized -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON
cmake --build sanitized --target probe -j3
UBSAN_OPTIONS=halt_on_error=1 sanitized/probe --self-test
```

All six selected native CTests passed. Release and ASan/UBSan self-tests
each passed all 651,548 comparisons. The ten DNA rows had identical digests
between builds. The ten AA rows had different digests between builds and
the same winners. The largest absolute difference in reported AA best
objective was 9.1 × 10⁻¹². The project enables
`AIOI_ORDERED_APPLE_TRANSITION` for this AppleClang Release configuration
and excludes it under sanitizers. Cross-build identity is not assumed.
Within each build the bitwise checks passed without a tolerance.

`probe DIR dna|aa OFFSET COUNT verify|base|trial [WORKERS]` accepts one to
eight workers, default eight. `verify` always runs the five scenarios. Timing
modes default to shared. Set `AIOI_TEST_REPLAY_SCENARIO` for a specific
alternative from the table. Each timing command runs one pair of passes
in a fresh process, without an oracle.

* `tested` counts positions per pass. `charged` sums both, excluding
  incumbent evaluations and ordinary rechecks. Fields suffixed 1 or 2
  identify passes. `group_drop` counts replay positions skipped outright,
  `seq_drop2` counts additional native rejections, `exact2` counts complete
  placements. They sum to `tested`. `audited_drops` spans both passes.
* `groups`, hits, misses, `queries`, ranking and winner describe pass two.
  Queries include pendant attempts. `stored`, `bytes`, `overflow` and
  `certified` describe the pass-one cache. `certified` counts omitted
  positions contributing ceilings. `stale_rank` indicates loss of a prefix
  entry in the hypothetical stale replay during verification only.
* `first_s` starts before loading. `second_s` includes setting up the new
  generation, eligibility checks and final teardown. `total` and `cpu_s`
  cover the whole pair, including digest construction inside the scans,
  topology materialization and cache teardown. They exclude printing, final
  pair comparisons and the outer SHA-256. `record_s` times the aggregation
  loop. `screen_s` covers pass-two queries, lookups and floor construction.
  These are subsets of the totals. `peak_mib` is process high-water RSS.
  Verification includes the extra oracle workspaces and validation overhead.
* The final SHA-256 covers window and logical counts, incumbents, best
  objectives, winners, both integrated rank and ordered trace digests, fitted
  scores and canonical rooted winner topologies. Floating-point scores enter
  as binary64 bits. Physical pruning counts, timings and RSS are excluded.

For the timing commands below, use the same D and A directories as above.
Use each order first on DNA and then on AA with a fresh process per command.
Round 0 of each shared series is excluded. The following zsh loops reproduce the
order. No `AIOI_TEST_REPLAY_SCENARIO` override is set for shared scans.

```zsh
for round in 0 1 2 3 4; do
  case "$round" in
    0) order=(filter hybrid group base trial) ;;
    1) order=(base trial filter hybrid group) ;;
    2) order=(group hybrid filter trial base) ;;
    3) order=(trial base group filter hybrid) ;;
    4) order=(hybrid filter group base trial) ;;
  esac
  for dt in dna aa; do
    dir="$D"
    if test "$dt" = aa; then dir="$A"; fi
    for arm in "${order[@]}"; do
      case "$arm" in
        base|trial) release/probe "$dir" "$dt" 0 84113 "$arm" ;;
        *) release/joint "$dir" "$dt" 0 84113 "$arm" ;;
      esac
    done
  done
done
for round in 0 1 2 3 4; do
  case "$round" in
    1|4) order=(base trial) ;;
    *) order=(trial base) ;;
  esac
  for dt in dna aa; do
    dir="$D"
    if test "$dt" = aa; then dir="$A"; fi
    for arm in "${order[@]}"; do
      release/probe "$dir" "$dt" 0 977772 "$arm"
    done
  done
done
for round in 1 2; do
  case "$round" in
    1) order=(base trial) ;;
    *) order=(trial base) ;;
  esac
  for dt in dna aa; do
    dir="$D"
    if test "$dt" = aa; then dir="$A"; fi
    for scenario in r_changed s_changed both_changed fitted; do
      for arm in "${order[@]}"; do
        AIOI_TEST_REPLAY_SCENARIO="$scenario" release/probe "$dir" "$dt" 0 84113 "$arm"
      done
    done
  done
done
```
