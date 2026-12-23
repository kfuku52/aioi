# Adaptive clade grouping in ranked unrestricted SPR

24 December 2026 JST · aioi 0.1.61-dev · supplied snapshot `68b7f30b`

**Keep fixed 64 in production.** The hierarchy cut paired scoring wall
time by **20.63%** on the longer middle DNA sample, but took **1.53%
longer** on the late sample. Both used 120 sites. All three short
protein comparisons favored fixed grouping by median paired time.
This is a candidate for integrated tests on long ranked DNA panels only.

* The middle sample M crossed the 320,000 panel boundary and preserved
  one exploratory position and two improving moves. Trial reduced
  survivors from 19,844 to 8,259. Median readout fell from 424 to
  223 ms against about 5 ms of extra grouping. All three pairs saved
  time, with trial/base ratios of 0.794, 0.809 and 0.763.
* On L the guard withheld 600 child queries. Even with 105,670 finite
  floors, native S could drop only 4,623 placements, ten more than base.
  The extra grouping did little for the dominant survivor work.
* On short full-site DNA, D1 and D2 saved 1.14% and 2.38% respectively.
  Reduced-site protein A1 and A2 took 2.21% and 5.34% longer. A2 lost all three
  pairs despite 452 more drops. Median readout saved about 5 ms while
  native filter time rose by about 496 ms. Most short windows used only
  two sequence workers. Changing the surviving placement count alone
  cannot remove the cost of preparing the source and filtering sites.
* Shared-host variation limits attribution. The **inactive** Fa control
  appeared 10.86% faster despite identical work. D0's largest pair had
  7.059 s base wall against 5.713 s process CPU, with most of the
  difference between arms in the filter. Its 23.71% median saving is
  unreliable. Three pairs give little precision. Arm medians and the
  median of paired ratios can differ in direction, as in A1 and Od.

The timed set passed **641,047/641,047** oracle positions in each arm,
including 464,293 base and 480,449 trial drops. All 186 ordinary
rechecks were retained. There were 1,467,692 overlapping R checks.
All 12 audits, 12 warm-up pairs and 36 measured pairs completed with
matching scientific digests within case. No failures, timeouts or partial
windows entered this set. The measured rounds ran 07:22:39–07:26:40 JST.

## Cases

Each row uses the original `start.nwk` in the indicated directory.
D and A are the two 10,000-tip, 1,000-species X1 families. F uses the
respective resumed tree. O is floored OG0000042 with 502 tips and 24
species. OG DNA has 1,500 distinct patterns. Other pattern counts equal
the selected site count. The legal stream sizes are 399,513,396 for D,
399,513,858 for A, 399,526,802 for Fd, 399,516,058 for Fa and 977,772
for both OG cases.

| ID | Directory under scratch | Sites | Offset | Count |
|---|---|---:|---:|---:|
| D0, D1, D2 | `inputs/large-x1-b-dna` | 1,536 | 0, 199710000, 399390000 | 20,000 each |
| A0, A1, A2 | `reduced/large-x1-a-aa` | 144 | 0, 199710000, 399390000 | 20,000 each |
| Od | `inputs/floored-OG0000042-dna` | 1,503 | 0 | 20,000 |
| Oa | `inputs/floored-OG0000042-aa` | 501 | 0 | 20,000 |
| Fd | `reduced/resume-large-x1-b-dna` | 120 | 0 | 20,000 |
| Fa | `reduced/resume-large-x1-a-aa` | 144 | 0 | 20,000 |
| M | `reduced/large-x1-b-dna` | 120 | 199710000 | 321,047 |
| L | `reduced/large-x1-b-dna` | 120 | 399390000 | 120,000 |
| AF | `inputs/large-x1-a-aa` | 768 | 199710000 | 20,000 audit only |

Each round ran serially in order D0, A0, D1, A1, D2, A2, Od, Oa, Fd,
Fa, M, L. The first round verified equivalence. A trial then base pair
warmed each case. Three measured rounds alternated base then trial,
trial then base, base then trial. AF is a separate check. Some audit
runs overlapped compilation or sanitizer checks. No compilation or
sanitizer tests ran during the measured series.

## Matched measurements

Wall and CPU are per-arm medians in seconds. The ratio is the median
of the three within-pair trial/base wall ratios. Change is 100 × (ratio − 1).
A negative change means less time. Peak memory is the maximum process
peak for each arm across measured runs. A machine-wide effect or a
frequency change can move both the CPU and wall clocks.

| ID | Wall s, base / trial | Paired ratio | Change | Trial faster | CPU s, base / trial | Peak MiB, base / trial |
|---|---:|---:|---:|---:|---:|---:|
| D0 | 3.62183 / 2.76315 | 0.76291 | -23.71% | 3/3 | 5.0847 / 3.9639 | 2922.3 / 2920.6 |
| A0 | 3.49076 / 3.73528 | 1.16980 | +16.98% | 1/3 | 4.6227 / 4.4668 | 2065.6 / 2064.3 |
| D1 | 3.26136 / 3.28105 | 0.98864 | -1.14% | 2/3 | 4.8172 / 4.8783 | 2923.6 / 2922.4 |
| A1 | 3.68166 / 3.63547 | 1.02213 | +2.21% | 1/3 | 4.9795 / 4.8588 | 2070.3 / 2068.8 |
| D2 | 3.53695 / 3.38177 | 0.97620 | -2.38% | 3/3 | 4.8716 / 4.8176 | 2927.0 / 2926.2 |
| A2 | 3.26543 / 3.75770 | 1.05336 | +5.34% | 0/3 | 4.4380 / 4.9854 | 2071.5 / 2068.6 |
| Od | 0.31946 / 0.34759 | 0.95336 | -4.66% | 2/3 | 1.1181 / 1.3652 | 697.3 / 697.3 |
| Oa | 0.67301 / 0.66775 | 0.99218 | -0.78% | 2/3 | 2.3801 / 2.2544 | 1091.9 / 1092.0 |
| Fd | 0.27721 / 0.26521 | 0.96984 | -3.02% | 3/3 | 0.3815 / 0.3617 | 459.2 / 457.2 |
| Fa | 3.68471 / 3.28471 | 0.89144 | -10.86% | 3/3 | 4.2580 / 3.9286 | 2060.7 / 2062.2 |
| M | 1.02501 / 0.78721 | 0.79373 | -20.63% | 3/3 | 2.3107 / 2.0211 | 635.5 / 636.2 |
| L | 1.89266 / 1.93965 | 1.01526 | +1.53% | 1/3 | 2.6704 / 2.7207 | 588.7 / 588.0 |

Component medians follow in base / trial order. Group includes endpoint
lookahead and masks. Filter includes checking the native result. Readout
includes the owner-side survivor scores and rechecks. Components exclude
initial workspace and certificate setup and need not sum to the wall median.

| ID | Group ms | Native filter s | Readout s |
|---|---:|---:|---:|
| D0 | 1.763 / 2.601 | 3.55551 / 2.69522 | 0.02813 / 0.02125 |
| A0 | 2.235 / 1.936 | 2.91117 / 3.02327 | 0.04322 / 0.03408 |
| D1 | 1.971 / 3.232 | 3.16651 / 3.20477 | 0.05568 / 0.04192 |
| A1 | 1.979 / 2.462 | 3.03117 / 2.96137 | 0.05551 / 0.04506 |
| D2 | 1.680 / 2.713 | 3.35933 / 3.28399 | 0.06969 / 0.06399 |
| A2 | 1.639 / 2.273 | 2.69032 / 3.18590 | 0.03479 / 0.02992 |
| Od | 1.663 / 2.484 | 0.26087 / 0.29489 | 0.05463 / 0.04749 |
| Oa | 1.648 / 2.401 | 0.54781 / 0.54933 | 0.09601 / 0.09064 |
| Fd | 1.593 / 1.581 | 0.21415 / 0.20781 | 0.03278 / 0.02681 |
| Fa | 0.116 / 0.148 | 2.85174 / 2.51466 | 0.28373 / 0.25017 |
| M | 24.291 / 28.932 | 0.57601 / 0.50973 | 0.42391 / 0.22282 |
| L | 8.238 / 11.430 | 0.32791 / 0.33350 | 1.55683 / 1.58105 |

### Scoring wall seconds as emitted

Columns are grouped by arm within pair for lookup. Execution order is
given above. Warm-up totals are included here for reproducibility only.

```csv
id,warm_base,warm_trial,base1,trial1,base2,trial2,base3,trial3
D0,3.09383937484,3.41206724988,3.08471820829,2.67893079203,3.62182874978,2.76314645819,7.05854308326,4.22433604114
A0,2.91084058303,2.97138733324,3.49075574987,3.15683974978,3.19308754196,3.73527525039,3.78460224997,4.57625245862
D1,4.135108958,3.98627912533,3.19752162509,3.28105224995,3.26136162458,3.17243174976,4.68494145805,4.63173345802
A1,3.20836183289,3.17537204176,3.68166354066,3.76312537538,3.26384787494,3.35416720901,4.0682453746,3.63546504127
D2,4.30606708303,3.2076334171,3.46421262529,3.38176799985,3.53694795864,3.46593362512,3.72340641636,3.22046333319
A2,3.77953604097,3.9296830832,3.26543266606,3.75769691681,3.62597033288,3.81943525001,3.13522862503,3.14612249983
Od,0.314476500265,0.305455999915,0.431025625207,0.356594834011,0.319460208062,0.304559207987,0.306594834197,0.347587499768
Oa,0.662578791846,0.641585667152,0.772108207922,0.947454791982,0.657859084196,0.636285667308,0.673007249832,0.667747374624
Fd,0.286804541945,0.273021667264,0.388606374618,0.383862416726,0.277205666061,0.265212916769,0.272985207848,0.264751291834
Fa,3.34680045769,3.28040666692,4.02313712519,3.54863783298,3.68470766582,3.28471079189,3.30477479193,3.23738616612
M,0.94321466703,0.755229083356,0.99178337492,0.787212832831,1.55097916722,1.25516283279,1.02500962513,0.782374375034
L,1.93986104196,2.14167212509,1.89265916683,1.93964525033,3.06914116582,2.94945341675,1.81497491617,1.84267091611
```

## Exact replay

Used is the maximum number of sequence workers reported by the probe.
Broad counts outer queries above 64, and child probes count additional
queries inside open groups. Guard stops count withheld child calls. R
checks count overlapping positions across both partitions. The gap is
the minimum of the three frozen cutoff deficits on trial drops, rounded
to five significant digits. Digest prefixes identify the common science
result within each case.

| ID | Used | Base / trial drops | More | Broad | Child probes | Guard stops | R checks | Rechecks | Min rank gap | Digest prefix |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| D0 | 2 | 18474 / 18842 | 368 | 110 | 0 | 0 | 54922 | 0 | 5.3504 | `e1c8edfdd49e4701` |
| A0 | 2 | 18444 / 18831 | 387 | 115 | 0 | 0 | 40503 | 0 | 18.53 | `ac85e767ded90a78` |
| D1 | 2 | 17848 / 18465 | 617 | 110 | 80 | 0 | 54055 | 0 | 2.2997 | `d6d24e9108cd01b5` |
| A1 | 2 | 17672 / 18297 | 625 | 113 | 100 | 0 | 43276 | 0 | 0.25002 | `8d73611660d2bead` |
| D2 | 2 | 14816 / 15221 | 405 | 109 | 48 | 70 | 55439 | 0 | 3.9962 | `3740bf63a7f883b9` |
| A2 | 2 | 17461 / 17913 | 452 | 114 | 24 | 48 | 50337 | 0 | 1.4795 | `5b8772596fc70ec3` |
| Od | 8 | 17636 / 18307 | 671 | 102 | 52 | 0 | 51052 | 111 | 0.16453 | `ead5b08616d2ef00` |
| Oa | 8 | 17657 / 18327 | 670 | 102 | 52 | 0 | 49964 | 73 | 0.18302 | `c40b02eb743208de` |
| Fd | 2 | 18469 / 18835 | 366 | 109 | 0 | 0 | 38846 | 0 | 18.769 | `ae8e1935d33bbc5d` |
| Fa | 2 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | 0 | — | `ee66e2c990dd38dd` |
| M | 8 | 301203 / 312788 | 11585 | 1840 | 1292 | 0 | 721999 | 2 | 0.00019787 | `1bda8c90f7908aad` |
| L | 7 | 4613 / 4623 | 10 | 680 | 206 | 600 | 307299 | 0 | 1.9456 | `7dbb76c1f8d13f0f` |
| AF | 2 | 17711 / 18411 | 700 | 113 | 100 | 0 | 55200 | 0 | 0.25002 | `c1c2dc58ec51d35d` |

The additional 768-site AF audit also passed all 20,000 placements,
bringing both arms to **661,047 positions each with zero violations**
across the 13 cases. Base dropped 482,004 and trial dropped 498,860.
AF ran concurrently with native build and test work. Instrumented
scoring times were 22.886087792 s exact, 16.1800410408 s base and
16.2559646247 s trial. These give no paired speed estimate.

## What was measured

This M4/M6 experiment covers parts of RQ-04, RQ-05, RQ-08–12, RQ-16–18 and
RQ-20 under AIOI_SPEC v0.3.0 §§3, 4.2, 8.3, 8.5, 12–13 and 15.3. The
[probe](../../benchmarks/streamed_spr/clade_hierarchy.cpp) links the same
Release core for both arms. The [hierarchy](../../benchmarks/streamed_spr/clade_hierarchy.hpp)
has no dependency on benchmark scores. No production source or gate changed.

* Base calls [SprClade::floors](../../src/search/spr_clade.hpp) from the
  adopted `38059c8c` path. Both arms use the [conditioned R upper bound](../../include/aioi/detail/clade_rec_bound.hpp)
  and [native sequence filter](../../src/sequence/spr_likelihood.cpp).
  The earlier standalone sequence ceiling and replay cache play no part.
* Trial walks backwards like base. A group must match every ordered
  target and cut in a complete eligible source subtree. A partial tree,
  hole, cut change or ineligible edge can still leave valid smaller groups.
  On a ranked panel, try one outer interval of 65–255 edges per disjoint
  region. Keep its floor across the interval. If the sequence cutoff binds,
  no child can improve it. Otherwise walk the interior at the fixed limit
  of 64 and retain the stronger valid floor at each position.
* Within an eligible group of at most 64 edges, subdivide only if the
  finite R upper leaves the ranked floor open. A postorder interval ends
  with its stem after the left and right children. Each child gets its own
  upper and can cover only its own interval. Its parent stem retains the
  parent result. Stop below seven edges or after four child levels. Per
  cut and panel, after 16 extra child queries, stop if the average yield
  falls below two positions with a finite child floor per query. The guard
  controls work only. No sample, score estimate or cache hit rejects a move.
* Each fresh window starts with empty heaps. The first min(1,024, COUNT)
  moves have open floors. Freeze 8 joint, 4 sequence and 4 reconciliation
  positions at each subsequent panel of up to 320,000 moves. The probe
  calls the production floor calculation. It requires U < R₄ − 10⁻⁶ and
  uses min(S₄, min(I, J₈) − P − U) − 10⁻⁵ with its rounded comparison
  checks. I is the lower of the original and best objectives, P is zero
  here, and U includes copy and ascertainment corrections. This uses
  summed reconciliation histories with unit weights for S and R.
  Nonfinite thresholds cannot license a drop. The native filter applies
  its own numerical padding. Only its missing entries count as drops.
* Exploration uses quarter points of the full NNI plus SPR stream,
  subtracting the NNI prefix to obtain SPR ordinals. Stored branch fits
  use SPR ordinals directly. Both are protected after grouping. Only
  the canonical cursor charges proposals. A rejected run stops before
  a fit or at 1,024 entries. Survivors use the actual owner-side
  `UndatedDtl::evaluate`, ordinary sequence rechecks within 10⁻⁶ of the
  initial joint or better, and a 10⁻⁸ improvement test. The isolated
  replay has fixed roots, zero η, no batching, no prior and no branch
  optimization. The self-test alone injects three stored branch lengths.

The full neighborhood is assumed funded at scan entry. These are fresh
windows with local ranks and the supplied tree as incumbent. Earlier
NNI and SPR scores do not seed them. A 20,000-evaluation production cap
would not admit this screen. Production still requires the
[existing admission checks](clade-linux-20261224.md#implementation-decision-and-limits),
including a minimum of 150,000 funded placements, 8,192–10,000 tips,
511–2,047 species nodes, eight requested workers, complete R4 patterns,
default caches, positive lengths, safe arithmetic, and no explicit CPU
or memory budget. A wall deadline can change the prefix. OG uses the
standalone R certificate outside the size gates as a diagnostic. The
four zero edges of fitted AA disable both groupers. This negative control
uses open native floors and serial R in both arms. Production dispatch
to the unscreened boundary team is outside the probe.

## Audit and timing protocol

`verify` first materializes each candidate in order and evaluates every
unfiltered native midpoint and conditioned R on a fresh model. It then
runs both arms independently. It checks endpoint order, every queried
R upper against inherited R, fixed partition agreement, and that no
trial floor is weaker. Nested bounds count overlapping positions multiple
times. Each rejection must have S strictly below its own floor and miss
the incumbent and all three frozen cutoffs by more than 10⁻⁶. Every
surviving midpoint, inherited R where used, correction, final component,
joint and selection flag must match bitwise. Three successive independent
stable sorts on the full oracle check the ordered heap prefixes. There is
no ULP allowance. Any discrepancy fails the run.

The SHA-256 digest covers the window and legal size, source score, best
and winning move, ordered 8/4/4 lists, exploratory positions, deduplicated
shortlist and the ordered transcript of near ties, improvements, rechecks
and protected moves with their scores. It excludes differing physical
work. `audited=0` identifies a timing run. Only `verify` runs the full
oracle. Its instrumented totals are excluded from performance claims.

`total` is wall time from native SPR workspace creation through final
panel readout. It includes R certificate setup, endpoint lookahead,
grouping, masks, native filtering, cursor advances, actual survivor scores,
rechecks and streamed ranking. It excludes input loading, initial tree
score, seeking and copying cursors, final sorting, digest finalization
and teardown. No prior window warms the scoring state. The sequence team
can use fewer than eight workers for short windows with few cuts.

## Reproduction and checks

Run in a fresh private temporary directory S. P denotes the provided
project copy, CM the CMake binary directory, PY the supplied Python
3.12.16 and BEAGLE the pinned CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`. Measurements used shared
macOS 27.0.1 arm64, AppleClang 21.0.0.21000334, the macOS 27 SDK,
CMake 3.31.8 and C++20 Release `-O3 -DNDEBUG`. The sandbox did not
expose the CPU model through sysctl. There was no affinity or exclusive
allocation. Python only prepared and checked fixtures and ran the
comparison. No network, installation or production build edits are needed.

```sh
export TMPDIR="$S" CLANG_MODULE_CACHE_PATH="$S/modules" PYTHONDONTWRITEBYTECODE=1
mkdir "$S/src"
cd "$P"
cp -R CMakeLists.txt cmake include src benchmarks tests examples assets schemas \
  licenses README.md LICENSE dependencies.lock.json THIRD_PARTY_NOTICES "$S/src/"
cd "$S"
cat >> src/CMakeLists.txt <<'CMAKE'

add_executable(clade_hierarchy benchmarks/streamed_spr/clade_hierarchy.cpp)
target_link_libraries(clade_hierarchy PRIVATE aioi_core)
set_target_properties(clade_hierarchy PROPERTIES CXX_EXTENSIONS OFF)
target_compile_options(clade_hierarchy PRIVATE -Wall -Wextra -Wpedantic -Wshadow)
add_test(NAME clade_hierarchy_self COMMAND clade_hierarchy --self-test)
CMAKE
"$CM/cmake" -S src -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CM/cmake" --build build --target clade_hierarchy --parallel 4
build/clade_hierarchy --self-test
```

The release binary SHA-256 was
`de18972fb1f4ac2fea90de593753268b75a13edc4ad84d3404b25bff9db44427`.
The source SHA-256 prefixes are `12e7af0198247a18` for the probe and
`1bd956cc792b50d8` for the header. All 21 original bundle hashes passed.
The copied production `src` and `include` files matched the project byte for byte.

Use the approved sanitized `inputs.tar.gz` as ARCHIVE. The approved
`linux.json` matched the [production CLI receipt](clade-linux-20261224.json)
byte for byte. Use its fixed GTR+R4 and LG+R4 values embedded in the
probe. The respective D/L pairs are 1.84687/1.1681 and 2.20077/1.564.
T and η are zero with complete detection, uniform origin including the
stem, and at-least-one conditioning. The original labels, species trees,
mappings, topologies and lengths are retained. The two reduced alignments
take the first 120 DNA or 144 AA columns, including on resumed starts.
All 28 archive members were plain files.

```sh
"$PY" -B - "$ARCHIVE" <<'PY'
import hashlib, pathlib, sys, tarfile
a = pathlib.Path(sys.argv[1])
assert hashlib.sha256(a.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(a) as t:
    for m in t:
        p = pathlib.PurePosixPath(m.name)
        assert m.isfile() and not p.is_absolute() and ".." not in p.parts
    t.extractall("inputs", filter="data")
for d in pathlib.Path("inputs").iterdir():
    out = pathlib.Path("reduced") / d.name
    out.mkdir(parents=True)
    for f in ("start.nwk", "mapping.tsv", "species.nwk"):
        (out/f).write_bytes((d/f).read_bytes())
    k = 120 if d.name.endswith("dna") else 144
    rows = (d/"alignment.fa").read_text().splitlines()
    assert all(rows[i].startswith(">") and not rows[i+1].startswith(">") and
               len(rows[i+1]) >= k for i in range(0, len(rows), 2))
    (out/"alignment.fa").write_text("".join((r if r.startswith(">") else r[:k])+"\n" for r in rows))
PY
build/clade_hierarchy inputs/large-x1-b-dna dna 199710000 20000 verify 8
build/clade_hierarchy inputs/large-x1-b-dna dna 199710000 20000 base 8
build/clade_hierarchy inputs/large-x1-b-dna dna 199710000 20000 trial 8
```

The command form is `clade_hierarchy DIR dna|aa OFFSET COUNT base|trial|verify 8`.
Use zero-based offsets. Substitute each directory, alphabet, offset and count from the tables
above. Each invocation starts a new process. Require exit zero, one
result line, the requested count, zero violations and one common digest
per case across all invocations. Timing uses only `base` and `trial`.

```sh
"$CM/cmake" -S src -B sanitize -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CM/cmake" --build sanitize --target clade_hierarchy --parallel 4
export UBSAN_OPTIONS=halt_on_error=1
"$CM/ctest" --test-dir sanitize --output-on-failure -R '^clade_hierarchy_self$'
sanitize/clade_hierarchy reduced/large-x1-b-dna dna 199710000 6007 verify 8
```

Release and ASan/UBSan self-tests passed. The generated 512-tip replay
tested 6,007 positions, including 4,884 trial drops, three exploratory
positions and three fitted trees. The canonical counter equalled
3 × 6,007 across exact, base and trial. Another 2,784 sparse endpoints
exercised holes, changes of cut, nested intervals, a nonzero prior, a
binding R tie, the ineffective sampling stop and joint-only equivalence.
The test also checked a wall interruption, CPU budget exclusion and a
zero edge. The instrumented middle DNA replay passed 6,007/6,007,
with 3,967 base and 4,256 trial drops and 14,283 overlapping bound checks.

The native Release suite passed **87/87** in 56.53 s, including the
added self-test, `spr_boundary` and `parallel_spr_reconciliation`.
Release and sanitizer core builds each emitted 102 warnings. The probe
compiled without warnings. Separate negative CLI checks rejected zero
count, an offset at the legal size and a negative count with exit 1,
and unsupported worker count, datatype and arm with exit 3. A separate
end-of-stream check on OG DNA (`dna 977771 1 verify 8`) retained the
last placement and matched the unfiltered result.

```sh
"$CM/cmake" --build build --parallel 4
"$CM/ctest" --test-dir build --parallel 4 --output-on-failure
```

## Limits and next run

An earlier child-only prototype on 20,000 reduced-site DNA placements
gained 258 drops in the middle and zero late. That motivated the wider
outer tier. Those development runs are excluded from the paired series.
The guard estimates new finite floors, before protection, and cannot
predict S rejection. It may spend extra time when a large interval
needs a second walk or when the sequence cutoff is weak.

This checks the fixed-source native scorer, subject to the
[existing numerical assumptions](clade_rec-20261223.md). It does not
prove a universal floating-point bound or address the historical
[raw R differences](clade-linux-20261224.md#parity-diagnostics--137046374).
The probe fails on a nonfinite survivor or a failed panel. Production
must keep its original discard and ordinary fallback behavior. The
tests cover selected windows, with overlapping ordinals across different
site counts. They do not establish complete neighborhood, convergence,
refitted ML, cross-platform bitwise or end-to-end speed results.

For a follow-up, repeat the same windows at full sites on Linux with
bound cores, including unfavorable late and protein cases. Measure longer
panels with persistent ranks and cache state. If that supports a narrow
trial, the only integration point needed is the ranked floor call
`CladeHierarchy{}.floors(screen, *clade, panel, floors)` before
`SprClade::protect`. Keep admission, joint-only grouping, original stop
and fallback behavior and the zero-edge gate intact. The parent owns
Linux runs, implementation status and the standing five-method comparison
on an integrated executable. No five-method run, release, reference suite,
ThreadSanitizer or leak audit was performed for this isolated component.
