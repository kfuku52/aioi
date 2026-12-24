# Differential rejection inside guarded SPR intervals

24 December 2026 JST · 21efbbba · experiments on 12df4859 · production
a75a1723 · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0
· RQ-04, 05, 08–12, 16–18, 20

**Keep experimental.** On the saved full alignment with a small
controlled refit, the delta reused group bounds covering 143,505
placements in the first panel. Median two-pass wall time was 3.97% below
interval-only and 11.21% above production. Even the no-hit control
showed a similar wall difference. The evidence supports correct
reuse but does not establish a speed advantage over intervals.

## What crosses the refit

[The delta](../../benchmarks/streamed_spr/interval_delta.patch) applies
after [guarded intervals](spr-interval-20261224.md) alone. It adapts the
[refit experiment](spr-refit-delta-20261224.md) to the **integer reductions**
already computed before midpoint blocks. It stores no proposal scores
or reconciliation bounds.

* Attach only inside compact ranked clade search on the immutable round
  source. Require the same tree and pattern owners, legal size and NNI
  prefix on replay. Retain the interval gates including positive DNA
  R4 above 100, eight workers, 8,192–10,000 tips, no CPU limit or
  explicit memory plan. Further limit recording to 1,536 patterns.
  Every generation rebuilds conditioned summed R and the original
  incumbent, prior and three heap cutoffs still protect ties and rechecks.
* Only a complete group of at least three targets dropped by the native
  interval test can supply a record. Index by cut and subtree root.
  Keep its nonzero partial loss L, the cut's penalty table and one shared
  snapshot of the group codes. Publish after finite panel readout.
  Reserve room for the whole panel or decline new records. At most 160
  cut rows are retained. The tables take at most 30,718,464 bytes of
  codes plus 160 × (79,996 + 101,376) bytes before vector metadata.
  Keep only the first recorded fragment of a cut split across panels.
* Let P and Q be old and new unsigned penalty tables. For each site j
  take the largest positive decrease P[j,c] − Q[j,c] over all codes c,
  or zero. Sum these maxima once per cut to get D. Count sites H where
  the group's code differs after the last preparation barrier. With M
  the penalty type maximum, the current full reduction is at least
  **L − D − H × M**. Unchanged codes lose at most D in total. Each
  changed code loses at most M and omitted old sites were nonnegative.
  Both debits together fit uint32 even at 2 × 1,536 × 65,535.
* Only subtract when L exceeds the debits. Use the current ceiling,
  scale, reversal, split and comparison pads and strict current floor.
  Require the current complete interval and unchanged sister chain.
  All original source and fused matrix checks and every site scale test
  precede use. Missing certificates and failed comparisons follow the
  interval path. Fitted and exploratory ordinals still split intervals.
  Nonfinite readout discards speculative state. Only the real cursor
  charges moves and checks progress. No CLI, model or score change.

## Paired scans

A uses production, I uses intervals alone and D uses intervals plus the
delta. The [driver](../../benchmarks/streamed_spr/interval_delta.cpp)
uses the saved X1 B tree, positive lengths, 10,000 labels and 1,000 species,
complete detection, D/L 1.8469665432908 / 1.168193297651436, T = η = 0.
It reconstructs the saved GTR Q exactly. The fastest class is
5197.900692518969 at weight 0.0000882292805626613. Full initial joint
−6648076.6960514681 differs from Linux 137076894.1 by 3.73e−9.
That [earlier trace](matrix-linux-20261224.md) stopped during round 11.
Its 399,526,802 legal positions supply the denominator only.

Each pass starts empty with 1,024 exact seeds, then up to 320,000
positions per panel. Rank limits are 8/4/4. Protect real exploration
with the 19,996 NNI offset plus relative SPR 1,100 and, on replay,
1,150 as a fitted sentinel. Both sentinels use inherited scores here.
The branch control below uses actual fitted trees.

Same holds all inputs fixed. DTL changes only D/L to
1.8469456501221166 / 1.1681926644849057. Small also sets the fast
coordinate to 5197.748006 at 0.0000882301 from the rounded round 6
trace. Shift and Large instead use 101 and 100 at the saved weight.
These controlled perturbations scale the slower weights and rates
together to preserve total weight and mean one. Only Large leaves
the high-rate path. No second Linux fit is inferred.

### Two-pass times

The driver ran serially after checks in fresh processes on the
same shared host. The Release core flags matched. Both passes use
eight requested workers. Wall ns from steady_clock cover sequence
workspace and clade construction, attachment, generation, recording
or reuse, scoring, ordered readout, live R and ranking through the
rank digest. Excluded are input parsing, changing the model, scoring
the incumbent, seeking and teardown. A converts the dense panel to
ordered hits for the common readout. Audits are separate.

Small and Same use all sites and 321,024 placements per pass from
zero. Weak uses Small at 20,900,000 for 151,024. Long uses Small
on the first 120 sites over 1,601,024 positions. Shift uses 120 sites
over 321,024. Full repeats the Long window on all 1,536 sites.
Each row gives execution order, first / replay wall ns
and summed process CPU µs. Warm-ups are excluded from comparisons.

| Case and order | A | I | D | CPU A / I / D |
|---|---:|---:|---:|---:|
| Small DIA warm | 7836303291 / 5949241959 | 6743475750 / 8395391917 | 7043501625 / 7124679625 | 30823013 / 36457740 / 36684369 |
| Small AID | 7988445417 / 7707831125 | 8865509750 / 7390854042 | 8334204750 / 7276489416 | 32520831 / 36539471 / 36752942 |
| Small IDA | 3825267334 / 3741129125 | 7288694833 / 6766460708 | 7116269792 / 6106381666 | 29044237 / 35171709 / 35459082 |
| Small DAI | 3608726541 / 4386795542 | 4867781166 / 4165553708 | 4270857250 / 4620946166 | 28940154 / 33609953 / 33736080 |
| Same IDA | 3813401250 / 3890109875 | 4278602083 / 4073847750 | 4119730542 / 4276403709 | 28664647 / 32399481 / 32479633 |
| Weak IDA | 6547844417 / 8762196958 | 7197622250 / 7520537708 | 6904463625 / 7206241167 | 45345078 / 52327330 / 51967772 |
| Long DIA warm | 1456568792 / 1306380917 | 973667250 / 814830583 | 853661208 / 786122417 | 8530848 / 5227539 / 5109197 |
| Long AID | 1416857208 / 1289916792 | 885575333 / 814033084 | 897696500 / 743055541 | 8884723 / 5242850 / 4876613 |
| Long IDA | 1151432417 / 993172875 | 776836500 / 619241833 | 743746958 / 626521000 | 8615739 / 4971881 / 5166117 |
| Long DAI | 1254015917 / 1105843917 | 816800709 / 767124708 | 768585042 / 629999666 | 8895145 / 5288108 / 5234473 |
| Shift IDA | 431015792 / 387391500 | 440135917 / 427455416 | 799006541 / 724735000 | 2531640 / 2663746 / 2752763 |
| Shift DAI | 419266750 / 370824500 | 409044375 / 428179875 | 387413292 / 415168125 | 2440634 / 2530524 / 2489127 |
| Shift AID | 488802958 / 420329000 | 399465500 / 404522625 | 395762750 / 380347208 | 2620801 / 2437643 / 2445497 |
| Full IDA | 10276448375 / 11046345041 | 12036186041 / 8138475833 | 8630413708 / 10682196500 | 103877160 / 72750072 / 63627844 |

D and I agreed on early, grouped and total drops. All three arms
matched initial scores, recheck counts and ordered rank hashes on
both passes. Percentages use the paired ratio of **summed** walls
minus one, taking medians over repeats. Single triplets are descriptive.
A hit avoids a group reduction loop, without increasing the drop count.

| Case | A drops | I and D drops | Hits / covered | I/A | D/A | D/I |
|---|---:|---:|---:|---:|---:|---:|
| Small | 317737 / 317736 | 319283 / 319281 | 143505 / 143505 | +12.98% | +11.21% | −3.97% |
| Same | 317737 / 317736 | 319283 / 319281 | 143505 / 143505 | +8.42% | +8.99% | +0.52% |
| Weak | 39511 / 39510 | 39673 / 39666 | 0 / 0 | −3.87% | −7.83% | −4.13% |
| Long | 1588946 / 1588945 | 1596770 / 1596768 | 1208252 / 1208290 | −34.90% | −39.38% | −3.46% |
| Shift | 317666 / 317667 | 319209 / 319207 | 188268 / 226235 | +5.97% | +1.58% | −3.47% |
| Full | 1589027 / 1589026 | 1596854 / 1596852 | 1144096 / 1144103 | −5.38% | −9.43% | −4.27% |

In Small, D/I wall changes ranged from −5.92% to −1.57%. Median
recording wall fell 5.99% while replay fell only 1.55% and combined
CPU rose 0.58%. Production varied from 7.57 to 15.70 s for the same
work. Even Weak, with no reuse, showed a 4.13% wall reduction. For
Long, D/I combined CPU fell 1.01%, first-pass wall fell 4.26% and
replay fell 8.72% at the median. The extra check can avoid just 128
lookups when a group already loses in the first chunk.

For Full, D's recording pass was 28.30% faster but replay was
31.26% slower than I. The apparent total gain came from the pass
without reuse. Peak RSS across the measured runs was
11,844,173,824 / 11,501,551,616 / 11,722,293,248 bytes for A / I / D.
These peaks include the native projection cache.

Timing ran 12:40–12:46 JST. Shift IDA showed a 75.63% D/I regression
with only 3.34% more CPU. Both passes slowed, including the identical
starting scan. After Full, rotating the order gave −4.14% and −3.47%.
All three observations remain in the median. This reversal and the
no-hit control limit attribution on this host.

## Equivalence

Audit mode walks every legal endpoint, checks offsets and protected
floors, and evaluates the unfiltered native midpoint and live summed R.
A drop must miss its floor, the incumbent and every ranked component.
Survivors must match bitwise. Compare ordered heaps and the trace of
near-cutoff, obligatory and rechecked scores against the unfiltered
stream. Check each recorded and reused padded upper against its actual
midpoint and floor. On reuse also sum **all** current group penalties
and require the claimed lower bound to hold.

On 1,536 sites and 321,024 positions per pass with Small, all three
arms agreed on both ordered unfiltered score hashes
`849f398a555c / df3eafa61aff` and rank traces
`8542fc482c0d / c912dcc3eb88`. I and D also matched every aligned
floor and survivor digest, respectively `8c2fee0cfe60 / 52111239c3a7`
and `5f0706eb0525 / 49cdd76b5720`. A used its original hierarchy
and dropped 317,737 / 317,736. Hashes are SHA-256 prefixes.

These rows cover D only and overlap. Groups are saved certificates.
Coverage and hits count placements recorded and reused, respectively.
Gap is the smallest reused upper bound minus the new midpoint in log
units.

| Change | Sites | Offset | Per pass | Drops first / replay | Groups | Coverage | Hits | Gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Small | 1536 | 0 | 321024 | 319283 / 319281 | 35815 | 143505 | 143505 | 1265.68725 |
| Same | 120 | 0 | 321024 | 319209 / 319207 | 35337 | 226235 | 226235 | 81.18089 |
| DTL | 120 | 0 | 321024 | 319209 / 319207 | 35337 | 226235 | 226235 | 81.18089 |
| Shift | 120 | 0 | 321024 | 319209 / 319207 | 35337 | 226235 | 188268 | 89.92598 |
| Large | 120 | 0 | 321024 | 319209 / 317667 | 35337 | 226235 | 0 | — |
| Small | 120 | 0 | 641024 | 638600 / 638598 | 70655 | 474159 | 474159 | 60.66620 |
| Small | 1536 | 20900000 | 151024 | 39673 / 39666 | 0 | 0 | 0 | — |

**Zero violations** in 4,794,336 visits including 4,547,225 drops
and 1,258,402 replay hits. No ordinary contender triggered a full
recheck in these windows. Shift exercised both reuse and recomputation.
Large returned to the ordinary hierarchy. In the deep window neither
pass rejected anything before block scoring. The empty record set
disabled replay. The two-panel row tests a cut split across panels.

The earlier per-target Small experiment reused 104 of 317,736 recorded
positions at full length. Here all 143,505 covered positions were
reusable. The denominator is narrower and the skipped work is smaller.
Both I and D reject these groups
before the first exact block.

### Branch refinement in search

In a separate scratch control, all three arms used the existing
[forced stall](clade-rank-reuse-20261224.md#experiment) with the
saved tree and first 120 DNA columns. Use fixed substitution and DTLX
parameters with branch optimization on. Preserve starting lengths,
cap both searches at 321,024 SPR positions, force refinement despite
a gain and return after rescoring. Three fitted SPR entries were
restored in place. D recorded 25,915 groups, covered 100,915 targets
and reused all 100,915. A dropped 316,680 per pass and I and D
317,770 each.

All exited 0 with 1,894,546 evaluations, 93,222 branch updates, zero
accepts, joint −579856.0849648403 and zero final reconciliation
difference. All 79 rank lines, tree, history and quality bytes matched
(`3a005c8ed895`, `70fb472fb6b3`, `88e68a8ce668`, `1e75b6f215d7`).
All scientific run fields, budgets and 1,005 warnings agreed, including
1,000 complete-detection notices. Differences were runtime, arguments,
wall budget and A's solver work counters. Scan / replay ns were
819247000 / 765791667, 750147750 / 799422458 and 747408333 / 1593042167
for A, I and D. Checks overlapped these runs. They test integration
and provide no speed estimate.

## Reproduction and checks

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, C++20 Release, CMake
3.31.8, CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412. No
affinity. The sandbox denied the CPU brand query. CM and CT denote
the supplied CMake and CTest, BG the pinned source, PY Python 3.12.16
with the supplied development modules. Use a private temporary S
outside P, the project copy. Follow the [verified extraction recipe](spr-refit-delta-20261224.md#reproduction)
using just its Python block from S. All three input SHA-256 checks
passed and linux.json matched
the repository receipt byte for byte. STATE is previous.state. The
[130-file source digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
was `f0c006d80e8570c8` for A, `5857c7e3aedcfaf7` for I and
`75372bf8fa74233e` for D. All 21 bundle hashes matched.

```sh
set -e
export TMPDIR="$S/tmp" CLANG_MODULE_CACHE_PATH="$S/modules" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
B="$P/benchmarks/streamed_spr"
X="$S/inputs/large-x1-b-dna"
for k in A I D
do
  t="$S/src$k"
  b="$S/build$k"
  cp -R "$P" "$t"
  cd "$t"
  if [ "$k" != A ]; then patch -F0 -p1 < "$B/spr_interval.patch"; fi
  if [ "$k" = D ]; then patch -F0 -p1 < "$B/interval_delta.patch"; fi
  case "$k" in
    A) flags=-DPRODUCTION; bench=OFF ;;
    I) flags=-DINTERVAL_ONLY; bench=OFF ;;
    D) flags=; bench=ON ;;
  esac
  "$CM" -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BUILD_BENCHMARKS="$bench" -DCMAKE_INSTALL_PREFIX="$S/install$k"
  "$CM" --build "$b" --parallel 4
  "$CT" --test-dir "$b" -j4 --output-on-failure
  c++ -std=c++20 -O3 -DNDEBUG -Iinclude -Isrc/search -Isrc/sequence $flags \
    "$B/interval_delta.cpp" "$b/libaioi_core.a" -L"$b/lib" -Wl,-rpath,"$b/lib" \
    -lhmsbeagle -pthread -o "$S/run$k"
done
"$S/runD" --self-test
"$S/runD" "$X" "$STATE" 1536 321024 small audit 0
"$CM" --install "$b"
"$CM" -DAIOI_EXECUTABLE="$S/installD/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P tests/integration/version_contract.cmake
"$CM" -S . -B "$b" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
"$CM" --build "$b" --parallel 4
"$CT" --test-dir "$b" -j4 --output-on-failure
```

Substitute arm, columns, positions per pass, lowercase change name,
`audit` or `time`, then zero-based offset from the tables. Use `small`
for Weak, Long and Full. For the branch control apply
`clade_rank_control.patch` last to each scratch tree. Follow the
[control link command](spr-refit-delta-20261224.md#reproduction).
Print `interval_delta.records`, `.covered` and `.hits` before
`restore_ranked` in D. Use [the matrix receipt](matrix-linux-20261224.json) entry
`examples["cli/one"]` with each control executable and unique output
paths. Copy X to ml-x1-b-dna, take the first 120 FASTA columns per
label and line two of STATE as start.nwk. Write duplication, transfer
and loss as above in dna-ml.json. Change only branch optimization to
on and max evaluations to 20000000 among the search options.

| Check | Passed | Seconds |
|---|---:|---:|
| A Release | 86/86 | 55.66 |
| I Release | 86/86 | 58.07 |
| D Release including benchmark targets | 91/91 | 124.94 |
| D with references | 116/116 | 99.68 |
| D ASan + UBSan | 3/3 | 334.58 |

Fresh builds each had 102 matching compiler warnings. CMake reported
existing CMP0054 warnings. A Python subtest for GNU time integration
self-skipped on macOS. Installation and installed version checks
passed. The ranked regression now requires nonzero reuse across
successive D/L changes with six protected positions, a nonzero prior
and a binding R tie. Release and sanitizer self-tests checked 6,007
positions, 14 records and 159 hits with zero violations, including
owner and budget rejection, opening a previously covered position
and an unsafe fused edge. The sanitizer audit checked 298,678 drops
with 90,207 hits and no diagnostic.

Development fixes included a missing memory header, a wrong scratch
link directory and a reserved shell array name. Independent random
tips produced no records in the first self-test. Identical quartets
gave an informative positive control. Enabling the audit buffer before
attachment lost the buffer on initialization and tripped its count
check. Moving allocation after attachment fixed it. The installed
version script initially wrote ten generated files in the project.
They were moved to scratch, the check passed there and all 6,720
original project files matched the initial inventory.

Use the [sanitizer recipe](spr-interval-20261224.md#checks) on D with
references off. Link the driver with `-O1 -fsanitize=address,undefined
-fno-omit-frame-pointer` replacing `-O3` and run both `--self-test`
and `48 151024 small audit 0` with both sanitizers set to halt on error.
The interval, high_rate and clade_hierarchy drivers also passed their
self-tests on D, including 106 cursor positions and 11,722 hierarchy
visits. Compile each with the same Release link line and its own source.

### Limits and next run

These bounded windows share one saved source. Their ranks start empty
even at depth. Reuse saves only the inner integer summation for
certified groups. Both passes still prepare the codes, compute the
residual, check scales, generate R floors and score unresolved targets.
The storage cap leaves most of a full neighborhood without records.
Rounds that accept early may pay recording with no replay. No claim
about end-to-end ML, natural stall frequency, Linux, LG speed, a binding
clock or the entire neighborhood follows. No ThreadSanitizer run.
Production is unchanged. The parent owns any integrated Linux trial,
implementation status and the standing five-method comparison.
