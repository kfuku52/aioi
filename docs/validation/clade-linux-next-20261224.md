# Shirokane Linux follow-up on isolated zeros and ranked DNA SPR

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Keep the isolated-zero screen and adopt the tested hierarchy for full
ranked DNA panels on positive trees.** Four zero edges had disabled
screening on fitted protein. Protecting their endpoints cut median paired
command time by 64.12% and 58.15% on separate allocations, at a cost
of about 8.13 GiB.
On fitted DNA, hierarchical grouping cut the SPR interval by 15.11%
and total search time by 2.92%. Both studies used deliberate partial stops.

## Evidence and pairing

The [combined receipt](clade-linux-next-20261224.json) covers 07:31–08:07
JST. Its SHA-256 is
`ab1250de923aa0d6819ffb58b571aeafe7acf72bee1acfda32783703baa02fed`.
Upstream reviewers verified per-job uploads, hashes, archive members
and matched outputs. Local checks confirmed receipt bytes, job counts,
component sums and paired statistics. The receipt retains exact timings
and fingerprints. Recomputing splits requires the upstream archives.

| Study | Build | Array | Tasks archived | Executions | Shared files | Program SHA-256 prefixes A / B |
|---|---|---|---:|---:|---:|---|
| zero | 137072887 | 137072888 | 4/4 | 32 | 31 | `4dbd554d9f60` / `35757cecc09a` |
| zrepeat | 137073049 | 137073050 | 1/1 | 8 | 22 | `4dbd554d9f60` / `35757cecc09a` |
| hier (H) | 137072893 | 137072894 | 11/11 | 99 | 52 | `6cfb6cb29d34` shared |
| positives (P) | 137073106 | 137073107 | 6/6 | 54 | 37 | `5690049d2921` shared |
| rank2 | 137073392 | 137073393 | 2/2 | 16 | 25 | `0bb9f7ae0bb2` / `b5b0dc0c83e3` |

Build **137073317 failed** because the scratch header went to the wrong
directory. Both tasks in **137073318** stopped before scoring and remain
unmeasured. The corrected build 137073392 supplied array 137073393.

All studies used GCC 13.2, CMake Release and [pinned CPU BEAGLE](../../dependencies.lock.json)
`615c8531`. Each task ran serial comparisons on eight scheduler-bound
physical cores on shared `mjobs.q` hosts with node-local XFS scratch and
a per-study working directory. H2, H9–H11, P5 and P6 used AMD EPYC 9654.
All others used Intel Xeon 6966P-C.

Each task excluded one BA warm-up and measured AB, BA, AB. The separate
zrepeat allocation inverted all four orders. A denotes plain or fixed
and B denotes probe or adaptive. Columns give arm medians in seconds,
maximum measured process RSS in GiB and the median of the three within-pair
B/A ratios. Change equals 100 × (median ratio − 1). Wins count pairs
with lower B time. Ratios use unrounded observations.

Both X1 families from the [previous Linux study](clade-linux-20261224.md)
retain 10,000 labelled tips in 1,000 species and all 1,536 DNA sites
(B) or 768 protein sites (A). Fitted runs start fresh on the `resume-`
tree and lengths without optimizer state. All 28 files matched the
[input manifest](spr-root-trials-20261223/inputs.sha256)
after excluding both `source.state` entries. The filtered manifest hashes
to `cc0753b720239cb94129fcb204ec3b5c17b87e8a8415d61fed1bee0d2d19525b`.
The approved fixture archive hashes to
`32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8`.

## Stage 1 · Fixed-branch CLI with isolated zeros

A is `68b7f30b`, with the previous Linux candidate's executable hash.
B is the [isolated-zero change](clade-zero-20261224.md) in `541df2cb`.
Both use fixed groups of at most 64. Run each [CLI vector](clade-linux-20261224.json)
under GNU time from a fresh scratch directory with the inputs, rate
files and an empty `result` directory. Use the full GTR+R4 or LG+R4 vectors,
`dna.json` with D/L = 1.84687/1.1681 or `aa.json` with 2.20077/1.564,
DTLX with T = η = 0, complete detection and seed 0 throughout.
The commands fix root, branches and parameters, disable support, traceback,
staging and both batching options, and request eight threads, one round
and unrestricted SPR with `--max-evaluations 680000` and
`--max-wall-seconds 2400`.

```sh
"$PY" - "$previous_receipt" "$case" "$exe" <<'PY'
import json, subprocess, sys
_, receipt, case, exe = sys.argv
with open(receipt) as f:
    args = json.load(f)["cli_plan_examples"][case]
result = subprocess.run(["/usr/bin/time", "-v", exe, *args[1:]])
assert result.returncode == 6
PY
```

| Task | Input | Wall A / B | B/A | Change | Wins | CPU A / B | RSS A / B | Rejections A / B |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 137072888.1 | DNA | 13.63 / 13.41 | 0.97168 | -2.83% | 3/3 | 45.12 / 45.11 | 10.4604 / 10.4609 | 642,524 / 642,524 |
| 137072888.2 | Fitted DNA | 12.65 / 12.92 | 1.10435 | +10.43% | 1/3 | 34.31 / 34.88 | 10.4565 / 10.4558 | 642,654 / 642,654 |
| 137072888.3 | AA | 36.63 / 39.13 | 1.00279 | +0.28% | 1/3 | 106.64 / 114.76 | 14.3254 / 14.3222 | 641,795 / 641,795 |
| 137072888.4 | Fitted AA | 108.30 / 42.91 | 0.35879 | -64.12% | 3/3 | 449.43 / 125.73 | 6.1986 / 14.3251 | 0 / 640,538 |
| 137073050.1 | Fitted AA repeat | 84.66 / 35.67 | 0.41855 | -58.15% | 3/3 | 359.54 / 104.33 | 6.2008 / 14.3252 | 0 / 640,538 |

On fitted AA the mask protects 18 edges incident to four isolated
zeros. B rejected 97.05% of 660,003 placements and won all six pairs.
The existing projection cache can use up to 8 GiB on repeated panels.
Median background CPU time fell from 193.45 / 98.07 to 78.80 / 54.67 s
across allocations. Both arms already screened all
three positive-tree controls. Fitted DNA wall ratios ranged from 0.805
to 1.150 with identical rejection counts and a median CPU ratio of 0.9997.

All **40/40** commands including warm-ups intentionally returned exit 6,
`budget_exhausted` at `max-evaluations`. One initial score, 19,996 NNI
and 660,003 SPR charges total 680,000. The next proposal was uncharged.
Tree and history hashes, scores and stops matched across arms. The
scientific fields also match the earlier CLI receipt. Upstream DendroPy
checks gave raw unrooted Robinson–Foulds distance zero between arms.
No SPR move was accepted. The fourth row covers both allocations.

| Input | Joint | Sequence | Summed reconciliation (log) | Accepted | RF to truth / input | Tree / history SHA-256 prefixes |
|---|---:|---:|---:|---:|---:|---|
| DNA | -6977936.505329127 | -6952927.27898732 | -25009.22634180715 | 1 | 126 / 2 | `2372a79786d9` / `84afae80da66` |
| Fitted DNA | -6726911.683588284 | -6701928.905905959 | -24982.77768232489 | 0 | 4 / 0 | `4f63430e60cc` / `c3424a130f1b` |
| AA | -4368839.401830726 | -4343776.212014249 | -25063.189816477832 | 1 | 120 / 2 | `8b3100197ba8` / `fbd5eb136683` |
| Fitted AA | -4221994.839689288 | -4196960.858045847 | -25033.981643441202 | 1 | 8 / 2 | `431221180a87` / `dab5b0bd9c28` |

## Stage 2 · Standalone ranked windows

On `aad6ac01`, the [standalone driver](clade-hierarchy-20261224.md)
`clade_hierarchy.cpp` (SHA-256 prefix `12e7af019824`) compares fixed
groups (A) with adaptive grouping (B). Run `base` and `trial` in paired
order, then `verify` separately in the same task.

```sh
clade_hierarchy "$dir" "$type" "$offset" "$count" "$mode" 8
```

The same fixed model values apply. Each window seeds 8/4/4 joint,
sequence and reconciliation (R) heaps with 1,024 exact placements.
Internal scoring time includes workspace,
grouping, filtering and readout. It excludes loading, seeking, initial
scoring and verification. H1 and H7 use initial trees. H2 uses fitted
DNA. H3–H5 and H8–H10 use **resumed** trees. The standalone probe
lacks endpoint protection, so the four protein zeros turn both arms off
in H8–H10. P1–P6 repeat those offsets on the original positive trees.
H6 and H11 use floored OG0000042, 502 tips in 24 species with 1,503 DNA
or 501 AA sites, outside production size gates.

| Task | Window | Offset | Count | Scoring A / B | B/A | Change | Wins | Drops A / B | R checks | RSS A / B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H1 | start DNA | 0 | 341,000 | 9.0531 / 8.2133 | 0.94755 | -5.25% | 2/3 | 330,803 / 337,460 | 967,958 | 3.167 / 3.168 |
| H2 | fit DNA | 0 | 341,000 | 8.2525 / 7.4497 | 0.90271 | -9.73% | 3/3 | 330,812 / 337,568 | 971,322 | 3.168 / 3.169 |
| H3 | mid DNA | 199,710,000 | 341,000 | 13.6099 / 12.9807 | 0.95765 | -4.24% | 2/3 | 137,684 / 174,076 | 1,155,817 | 3.169 / 3.171 |
| H4 | late DNA | 399,390,000 | 90,001 | 4.7553 / 4.4436 | 1.01989 | +1.99% | 1/3 | 85,883 / 88,164 | 237,674 | 2.945 / 2.946 |
| H5 | contender DNA | 20,900,000 | 341,000 | 14.4726 / 13.5941 | 0.96125 | -3.87% | 2/3 | 165,262 / 168,799 | 1,012,663 | 3.169 / 3.168 |
| H6 | OG DNA | 0 | 240,003 | 1.2797 / 1.1719 | 0.92833 | -7.17% | 3/3 | 224,398 / 231,253 | 626,686 | 0.725 / 0.727 |
| H7 | start AA | 0 | 90,001 | 18.9691 / 16.8803 | 0.88988 | -11.01% | 3/3 | 86,423 / 88,295 | 257,527 | 6.317 / 6.317 |
| H8 | mid AA (off) | 199,710,000 | 90,001 | 23.7575 / 24.2430 | 1.02278 | +2.28% | 1/3 | 0 / 0 | 0 | 6.298 / 6.298 |
| H9 | late AA (off) | 399,390,000 | 90,001 | 31.7855 / 30.8199 | 0.97169 | -2.83% | 2/3 | 0 / 0 | 0 | 6.299 / 6.299 |
| H10 | contender AA (off) | 229,260,000 | 90,001 | 31.9910 / 25.4024 | 0.79405 | -20.60% | 3/3 | 0 / 0 | 0 | 6.299 / 6.298 |
| H11 | OG AA | 0 | 240,003 | 2.2967 / 2.0399 | 0.88821 | -11.18% | 3/3 | 224,515 / 231,371 | 598,670 | 1.135 / 1.135 |
| P1 | mid DNA | 199,710,000 | 341,000 | 7.1844 / 6.8578 | 0.96015 | -3.98% | 3/3 | 321,818 / 334,174 | 957,942 | 3.171 / 3.170 |
| P2 | late DNA | 399,390,000 | 90,001 | 6.4032 / 6.3356 | 0.98943 | -1.06% | 2/3 | 52,463 / 52,721 | 258,826 | 2.944 / 2.947 |
| P3 | contender DNA | 20,900,000 | 341,000 | 9.2940 / 9.2564 | 0.97492 | -2.51% | 2/3 | 317,741 / 330,128 | 968,570 | 3.168 / 3.167 |
| P4 | mid AA | 199,710,000 | 90,001 | 20.6885 / 20.9735 | 1.01259 | +1.26% | 1/3 | 82,570 / 85,598 | 259,965 | 6.317 / 6.317 |
| P5 | late AA | 399,390,000 | 90,001 | 40.6809 / 27.9711 | 0.78712 | -21.29% | 3/3 | 76,891 / 77,756 | 258,292 | 6.369 / 6.369 |
| P6 | contender AA | 229,260,000 | 90,001 | 28.8126 / 28.1835 | 0.97816 | -2.18% | 2/3 | 58,129 / 60,138 | 270,149 | 6.319 / 6.319 |

All 17 audits matched the unfiltered oracle on **3,336,015 placements
per arm**. Verification checked endpoints, survivors, rejection margins,
protected entries, stable ranks and the decision digest. Overlapping
intervals produced 8,802,061 reconciliation bound checks with zero
violations. A dropped 2,495,392 placements and B dropped 2,597,501.
H3 gained 36,392 drops. H4 gained 2,281 yet took 1.99% longer by paired
ratio. The inactive H10 appeared 20.60% faster with no bounds at all.
P5's 21.29% decrease and P4's 1.26% increase leave the protein benefit
uncertain. Short standalone windows also permit adaptive grouping where
production retains fixed groups.

## Integrated ranked DNA · 137073393

A uses `866a596f` including isolated zeros. B adds the exact
[trial patch](../../benchmarks/streamed_spr/clade_hierarchy.patch)
and [hierarchy header](../../src/search/clade_hierarchy.hpp).
Both cores used the [common C++ driver](clade-integrate-20261224.md#reproduction)
verbatim, SHA-256
`c554bd5a57917a156e9ffd8ad3ae3dcf32af731bc831638424fdf09882779961`.
Run one input per task in paired order. AA was deliberately excluded.

```sh
"$driver" inputs/resume-large-x1-b-dna dna 1601024
"$driver" inputs/large-x1-b-dna dna 1601024
```

`search_nni` fits branches with a fixed root, eight workers and a
500,000,000 evaluation allowance. This funds ordinary compact 32/8/8
ranking. A simulated clock trips the 3,600 s wall limit on proposal
1,601,025. Each arm charges 1,601,024 SPR placements across the
1,024-placement seed and five complete panels of 320,000.
The 1,621,021 topology proposals include 19,996 NNI and the uncharged
stop. A steady clock measures search time and the interval from the first
SPR proposal to return. Process wall includes startup. These are
matched prefixes of about 0.401% of each legal stream.

| Time | Fitted A / B | B/A | Change | Wins | Initial A / B | B/A | Change | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SPR interval | 12.528254 / 10.641068 | 0.84891 | -15.11% | 3/3 | 16.603291 / 16.654855 | 1.00311 | +0.31% | 1/3 |
| Midpoint scoring | 10.459078 / 9.858140 | 0.93751 | -6.25% | 2/3 | 13.642369 / 13.914586 | 1.01995 | +2.00% | 1/3 |
| Branch fitting | 63.152145 / 62.116211 | 0.99159 | -0.84% | 3/3 | 68.852505 / 68.027011 | 0.98749 | -1.25% | 3/3 |
| Search | 78.291367 / 76.270431 | 0.97081 | -2.92% | 3/3 | 88.095819 / 86.301570 | 0.98876 | -1.12% | 2/3 |
| Process wall | 78.80 / 76.78 | 0.97057 | -2.94% | 3/3 | 88.59 / 86.80 | 0.98881 | -1.12% | 2/3 |
| Search CPU | 172.051423 / 166.732195 | 0.96888 | -3.11% | 3/3 | 197.347567 / 188.062414 | 1.00528 | +0.53% | 1/3 |

| Start | Pair | SPR interval ns A / B | Search ns A / B |
|---|---|---:|---:|
| Fitted | warm-up | 13543587325 / 10592406500 | 78462090341 / 72838406858 |
| Fitted | 1 | 12450026468 / 10568902151 | 77576944631 / 75312543413 |
| Fitted | 2 | 14567935409 / 10641067956 | 82029558182 / 77455721774 |
| Fitted | 3 | 12528254167 / 11659762908 | 78291367129 / 76270431265 |
| Initial | warm-up | 15160156592 / 16102373565 | 81518134826 / 80350340526 |
| Initial | 1 | 15184170330 / 14604975205 | 86172182487 / 85203353556 |
| Initial | 2 | 16603291156 / 16654854614 | 88095819286 / 86301569924 |
| Initial | 3 | 19068287078 / 22547933524 | 91066634825 / 94333221586 |

On fitted DNA, B rejected **31,071 more** placements, leaving
44,187 / 13,116 survivors. SPR ratios were 0.849, 0.730 and 0.931.
Search and SPR each improved in 3/3 pairs. Median SPR time excluding
midpoint scoring fell from 2.082 to 0.763 s, including grouping and
survivor readout. Branch fitting precedes the change, consumed about
80% of A's search time and also ran faster in B. The
[earlier two-panel Mac trial](clade-integrate-20261224.md) saved 7.21%
in SPR while total search rose 1.92%. The Linux result supports a local
benefit with uncertain whole-search impact.

On initial DNA, fitting produced **52 zero edges**. Both arms used
the fixed masked walk. SPR ratios ranged from 0.962 to 1.182. Maximum
RSS was 10.7924 / 10.7893 GiB fitted and 10.9798 / 10.9786 initial.
All 16 runs matched within start on scores, tree, trace and accounting
fingerprints, with `max-wall-seconds` and zero accepted SPR moves.

| Start | Legal SPR | Evaluations | Branch updates | Accepted | Rejections A / B | Joint | Sequence | Log reconciliation | Digest / tree prefixes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Fitted | 399,526,802 | 2,198,410 | 39,699 | 0 | 1,556,837 / 1,587,908 | -6726525.5279857302 | -6701542.7503034053 | -24982.77768232489 | `771a508ac20e` / `3ebaa844e90b` |
| Initial | 399,513,396 | 2,266,066 | 39,958 | 1 | 1,528,537 / 1,528,537 | -6733156.3473236924 | -6708147.1206335435 | -25009.226690148782 | `55773250edc6` / `1c476f9e045d` |

## Local integration checks

On macOS 27.0.1 arm64, AppleClang 21.0.0.21000334 and CMake 3.31.8,
the Release CLI reported 0.1.61-dev and BEAGLE 4.1.0 CPU double.
The build emitted 102 warnings, none in the added code. All 21 bundle
hashes matched. Python 3.12.16 verified data and receipts. Build in a
fresh directory `B` under scratch `W` with a temporary CMake include.

```bash
cat > "$W/probe.cmake" <<'CMAKE'
function(add_probe)
  add_executable(clade_hierarchy benchmarks/streamed_spr/clade_hierarchy.cpp)
  target_link_libraries(clade_hierarchy PRIVATE aioi_core)
  set_target_properties(clade_hierarchy PROPERTIES CXX_EXTENSIONS OFF)
  target_compile_options(clade_hierarchy PRIVATE -Wall -Wextra -Wpedantic -Wshadow)
  add_test(NAME clade_hierarchy_self COMMAND clade_hierarchy --self-test)
endfunction()
cmake_language(DEFER CALL add_probe)
CMAKE
"$CMAKE" -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DCMAKE_PROJECT_aioi_INCLUDE="$W/probe.cmake"
"$CMAKE" --build "$B" --parallel 4 --target aioi clade_hierarchy \
  aioi_{spr_boundary,spr_stream,streaming_allocation,parallel_spr_reconciliation,sequence_candidate,candidate_dp,candidate_selection,spr_dtl_neighborhood,cpu_budget}_tests
"$B/clade_hierarchy" --self-test
"${CMAKE%/*}/ctest" --test-dir "$B" --parallel 2 --output-on-failure \
  -R '^(clade_hierarchy_self|spr_boundary|spr_stream_correctness|streaming_allocation_recovery|parallel_spr_reconciliation|sequence_candidate_correctness|candidate_dp_correctness|candidate_selection_correctness|spr_dtl_neighborhood|cpu_budget_correctness)$'
```

Release passed **10/10** in 25.56 s. With `-DAIOI_ENABLE_SANITIZERS=ON`
in a separate Release build, ASan and UBSan passed `spr_boundary`
and `clade_hierarchy_self` serially in 78.00 s. The self-test covered
6,007 placements, 4,884 drops, 2,784 sparse moves and 11,722 overlapping
checks with zero violations. New [native tests](../../tests/unit/spr_boundary_tests.cpp)
compare fixed floors, cap a 127-edge interval, reject a cut change, retain
stronger inner floors, test a tied parent against 62 separately regrafted
placements and cancel before descent.

One local `"$driver" inputs/resume-large-x1-b-dna dna 321024` check per
arm linked the saved fixed search object or integrated core. Scores,
tree, digest `94e32ed61a0e743b` and 919,299 evaluations matched. Drops
were 310,503 / 316,634. Search took 51.849230416 / 45.749705667 s and
SPR took 4.726155041 / 4.296695750 s. This single unwarmed comparison
checks dispatch only.

## Decisions, tradeoffs and limits

Apply the [historical patch](../../benchmarks/streamed_spr/clade_hierarchy.patch)
only to `866a596f` using `patch -F 0 -p1` after copying
its benchmark header beside `nni.cpp`. The integrated
[search](../../src/search/nni.cpp) and header match the
[trial hashes](clade-integrate-20261224.md#build-identities) byte for byte.
The benchmark now forwards to production.

Keep [all admission and numerical guards](clade-screen-production-20261223.md#when-search-can-skip-a-placement).
Require unrestricted rooted binary SPR, 8,192–10,000 tips, at least
150,000 funded placements, full-pattern R4, eight workers, default caches
and the eligible undated backend with positive D and L and T = η = 0.
CPU budgets and explicit memory plans exclude the screen. Only full
320,000-placement compact ranked DNA panels with an empty endpoint mask
try 65–255-edge groups. A binding sequence cutoff ends descent.
Otherwise the walk preserves the strongest valid floor and subdivides
open groups to depth four. After 16 extra queries on a cut, subdivision
stops if finite child floors cover fewer than two positions per query.
Seeds stay exact.
AA, masked, unranked and partial panels retain fixed grouping where
eligible. Extra queries cost time. A child cannot cover its parent's
stem. Conditioned summed histories, copy corrections, native sequence
filtering, protected ordinals and canonical charging remain unchanged.

These small samples on shared hosts cannot establish full-neighborhood
speed, convergence or equal work under a real deadline. The earlier
strict raw AA discrepancies remain open. Separate all-root LG ML job
137073330 launched on `541df2cb` against `68b7f30b`. Its outcome is
absent here. The parent run owns independent integration checks, the
final native and reference suites, the standing five-method comparison
on the integrated binary and the implementation status update.
