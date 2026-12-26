# Reusing ordered X1 mixtures in medium root scans

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `4001ccfb` · M4/M6 · RQ-04–06, RQ-09–12, RQ-17–18, RQ-20 · [specification 0.3.0](../../AIOI_SPEC.md) §§3–4, 6, 8, 12–13, 15–16

**The 502-tip paired-copy scan saved 35.5% CPU and 37.8% wall time** by median paired change on synthetic data. Both arms scored all 1,001 roots in order, charged 16,783 trials and returned identical rows. The [standalone patch](../../benchmarks/streamed_spr/og_root_eta_cost.patch) changes only `src/reconciliation/undated.cpp` and `tests/unit/inside_reuse_tests.cpp` when applied. No integration or empirical speed estimate is implied.

## Why this work recurs

The supplied OG42 DNA aggregate records 502 tips, 24 species, 1,503 sites, 58.798% gaps and 581 rounds in 3,904.97 s. The 845.32 s of root scoring includes waiting for workers. Their inclusive η profiles summed to 5,142.29 s. These times overlap. The run ended at D/T/L = 19.443186101908974 / 0.565473409534165 / 20 and η = 0. The high-rate passes use those rates and generated inputs. The aggregate gives no individual trial stream.

The [eight-worker change](wide-roots-20261215.md) addressed concurrency when the contraction bound disables the nine-knot screen. [Recycling evicted B rows](small-join-reuse-20261223.md) reduced allocations while keeping the arithmetic. The [Linux handoff](handoff-linux-20261225.md#positive-transfer-η-replay) shares work on a committed large tree. The [six large-tree endpoints](handoff-endpoints-20261226.md) used no timed η handoff. Successive medium root cursors still lose work when the ordinary caches evict earlier rows. A scratch trial comparing both dense operands on raw misses saved some solves but increased CPU on the paired case. Copying and comparing those arrays on every miss was expensive.

## Dispatch and invariants

* The CLI permits the pool for constant undated DTLX, four FreeRate categories without invariants, no CPU or memory ceiling and no explicit cache options. Active auto-η scans also need a rooted tree, at least 128 known candidates, at least four requested workers, default caches and no MAD rooting. Positive transfer on 31–62 species nodes, at least 512 root positions and contraction bound ≥ 0.8 permit up to eight lanes. On the 24-species fixtures the high-rate bound was 0.94144945. No knot samples were taken.
* The new table runs only in a private worker during an active incumbent scan. It requires positive transfer, 31–62 species nodes, 799–1,199 gene nodes (400–600 binary tips), bound ≥ 0.8 and a live tree solver. Only positive η trials with default caches, no CPU or memory ceiling and round-to-nearest can use the table. A zero endpoint keeps the table for later trials. Zero transfer, scalar tails, inactive profiles, handoff, other sizes, explicit memory plans and the screened low-rate pass use ordinary scoring. No change touches SPR, substitution kernels or scheduling.
* Here B denotes a raw bilinear join and F its channel-weighted inside mixture. A primary F miss still visits the same children and grandchildren. The replay key uses exact η bits and the six **ordered** numerical input identities including absent slots. A cherry has no eligible child and one constant term, so its key omits η. A leaf identity belongs to one observed species in this rate generation. All other aliases trace to identical ordered inputs. Leaf and internal identities stay distinct, preserving both latent-child denominators. Hash collisions require full key equality. Displacing an alias can only cost a hit.
* The ordinary unordered shape cache can encounter the opposite orientation after eviction. Reuse by shape alone could change floating-point order. A repeated mixture therefore replays each direct and nested raw B access in scalar order, including LRU touches on hits and the ordinary charge and fresh token on misses. If a later consumer actually needs a deferred B, the original join computes it from that ordered pair. A separate table holds only constant B results, including inner virtual joins. Its shared owners prevent in-place overwrites. The raw B and channel-applied F identities stay separate.
* Each worker admits at most 16 distinct positive η columns, 8,192 mixtures, 2,048 constant pairs and 32,768 direct-mapped aliases. This workspace supplements the ordinary 3,840 inside/raw entries, 256 projections and 8,192 directions. `working_memory_bytes()` charges retained rows including shared owners. The workspace ends with the scan and cannot cross a rate generation. A failed initial allocation leaves the existing worker active. A failed table insertion stops growth. Existing worker error and serial retry paths remain in force.
* The likelihood still sums histories with the same normalization, ordered rotations, copy-count factors and ascertainment. No η trial, root, Brent update, deadline poll, budget charge, incumbent check or final verification is removed. Join and solve counts measure actual arithmetic. Raw hits include logical LRU touches. An equal wall limit can still stop at a different trial.

## Paired measurement

In the tables A denotes the supplied source and B denotes a clean scratch copy with only this patch. Both used macOS 27.3.1 arm64, AppleClang 21.0.0, Release C++20, CMake 3.31.8 and CPU BEAGLE 4.1.0 at `615c85312953c7febffc0d79b213d060e5302412`. Builds used four jobs. The benchmark requested eight threads on a shared machine without affinity. It ran one fresh process at a time with OpenMP and OpenBLAS set to one thread. Each case began with one excluded warmup pair. Order alternated within and across cases. No other builds or tests from this task overlapped the measurements.

The driver scores the starting tree once and performs one ordered all-root auto-η scan with fixed rates, branch lengths and sequence model. It uses synthetic 1,503-site GTR+R4 DNA with a seeded gap probability of 0.588, unit detection and 24 species. The **p** generator creates balanced pairs of paralogs mapped to the same species. The **u** generator uses uneven splits and cycles the mapping across species. High rates use the aggregate endpoint above and start at η = 0. Low uses D/T/L = 0.1 / 0.1 / 0.2 and η = 0.35. The 398-tip high-rate and 502-tip low-rate cases test the size and screening bypasses. Timing counters are enabled except in the off case.

Wall and process CPU seconds cover cursor and pool setup, root traversal, collection and teardown, excluding input setup, initial scoring and printing. CPU sums user and system time across threads. Peak RSS covers the entire process from Darwin `wait4` in bytes divided by 2²⁰. Each cell shows the arm medians. Saved is 100 × (1 − median of the within-pair B/A ratios). Negative values mean slower. Wins count pairs with lower wall time for B.

| Pass | Pairs | Wall s A / B | Saved | CPU s A / B | Saved | Peak MiB A / B | Wall wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| 502 p | 6 | 4.748 / 2.803 | +37.8% | 10.784 / 6.976 | +35.5% | 496.8 / 450.1 | 6/6 |
| 502 u | 6 | 1.552 / 1.076 | +33.0% | 3.024 / 2.367 | +20.7% | 347.2 / 372.2 | 6/6 |
| 502 p off | 4 | 6.171 / 3.992 | +34.6% | 10.949 / 6.932 | +36.7% | 476.9 / 467.4 | 4/4 |
| 400 p | 4 | 8.661 / 6.271 | +27.6% | 16.052 / 10.512 | +34.1% | 505.6 / 472.6 | 4/4 |
| 600 u | 4 | 14.368 / 10.234 | +26.1% | 35.729 / 28.554 | +21.2% | 852.1 / 974.0 | 4/4 |
| 502 p low | 4 | 1.164 / 1.218 | +5.0% | 2.222 / 2.171 | +2.1% | 274.4 / 273.2 | 2/4 |
| 398 p | 4 | 3.614 / 3.531 | +0.1% | 14.523 / 13.616 | +4.3% | 492.6 / 490.5 | 2/4 |

B used less CPU and wall time in all 24 measured eligible pairs. For 502 p, median whole-process time including setup and printing was 4.839 / 2.890 s wall and 10.862 / 7.046 s CPU. Across the four 400 p pairs, baseline wall ranged from 5.87 to 12.46 s. CPU and arithmetic counts are more informative about the kernel than small wall differences on this host.

**Memory is the main tradeoff.** The 502 u median rose by 25 MiB and 600 u rose by about 122 MiB, with 600 u maxima of 927.7 / 1,059.4 MiB. The extra tables coexist with retained directions and allocator storage. A discarded version with a separate deferred token in each raw entry and no deferred row recycling increased median peak by about 278 MiB on 600 u. The delivered patch leaves the ordinary entry layout unchanged and recycles dense storage on deferred misses. Only the final version contributes to the tables.

Each bypass won two of four wall comparisons. On 502 p low, comparing the arm medians suggests a slowdown while the paired measure suggests a gain. Each control ran again separately with one new warmup and eight alternating pairs. The repeated checks preserved work and output. The table below keeps those repeats separate from the original sample.

| Pass | Pairs | Wall s A / B | Saved | CPU s A / B | Saved | Peak MiB A / B | Wall wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| 502 p low | 8 | 1.113 / 1.173 | -5.4% | 2.092 / 2.109 | +0.8% | 275.5 / 275.5 | 2/8 |
| 398 p | 8 | 3.834 / 3.205 | +9.1% | 14.835 / 14.754 | +1.8% | 465.1 / 431.3 | 7/8 |

In the low-rate repeat B took 5.4% longer by the paired measure and used less CPU in four of eight pairs. Its baseline wall varied from 0.824 to 1.383 s. The screen and all 1,220,615 tree solves were identical. The replay allocation and lookup guards exclude both controls, though both still execute the edited join function. The 398-tip result also varied with little change in CPU. The additional 16,146 rows matched the original outputs exactly. These samples do not establish a speed difference for either bypass. A small overhead remains possible and warrants a check under controlled Linux scheduling.

## Correctness and limits

All 39 original pairs including warmups exited normally. All 37,959 ordered root rows matched byte for byte at 17 significant digits, including 31,168 measured rows. Each arm charged 585,881 trials including warmups. Width, pooled count, sampling, raw hits, directional hits and directional evictions matched. The off case reproduced the entire 502 p table digest. In the low-rate case the nine-knot screen skipped 906 roots and fully profiled 95. The η column counts reported zero endpoints. The screen left the 906 omitted rows at the positive starting η.

| Pass | Workers | Roots | η = 0 | Charges | Grid | Tree solves A / B | Table SHA-256 prefix |
|---|---:|---:|---:|---:|---:|---:|---|
| 502 p | 8 | 1,001 | 669 | 16,783 | 0 | 6,484,952 / 2,476,903 | `aca45ec56573` |
| 502 u | 8 | 1,001 | 968 | 16,950 | 0 | 1,607,750 / 879,816 | `5da72c0d31d7` |
| 400 p | 8 | 797 | 312 | 13,178 | 0 | 9,507,617 / 3,847,681 | `842f4e661aa5` |
| 600 u | 8 | 1,197 | 0 | 17,389 | 0 | 21,979,725 / 14,800,897 | `467cfa275963` |
| 502 p low | 4 | 1,001 | 0 | 10,449 | 9,009 | 1,220,615 / 1,220,615 | `04f5a8f0e815` |
| 398 p | 8 | 793 | 11 | 12,151 | 0 | 8,610,316 / 8,610,316 | `0aca88e6b75c` |

The paired case reduced actual joins from 6,484,511 to 2,476,462 and tree solves by 61.8%. It retained 2,042,875 logical raw hits, 91,802 directional hits and 2,343,183 directional evictions. All 1,197 profiles on the 600-tip tree returned positive η. Do not pool the timing rows or multiply these reductions by the overlapping OG42 timers.

* Fourteen additional 502 p caps matched all 6,567 returned rows at 1, 31, 32, 255, 256, 257, 421, 8,193, 16,689, 16,782, 16,783, 16,784, 32,032 and 41,041 evaluations. The pool first participated at 256. The last profile was incomplete at 16,782 and complete at 16,783. The check allows unused budget after completion.
* In a separate fixed-parameter `search_joint` test with eight workers, cap 421 charged one initial score and 420 η trials over 25 candidates. Cap 16,784 completed the paired scan. Both retained η = 0 and J = −466819.11696498562. At cap 17,390 the 600 u scan made one root move to η = 0.086558347348861781 and J = −557512.98428028543. Each pair matched the entire trace, canonical tree, counters and stop reason `max-evaluations`. Batched LU rescoring differed by zero in every case.
* A separate 502 p CLI run used the requested ML, screened sequence seed, all-root, adaptive SPR settings and high initial rates. Both arms reached the 100,000-evaluation cap before active η profiling, exited 6 as expected and reported J = −432943.25608971965 with final reconciliation difference zero. Tree, trace and species-quality files matched byte for byte. Only runtime and arguments differed in run JSON. Both had the same 29 warnings about search limits, history, candidate fitting, detection and species lengths. This checks the bypass only.
* The patch adds an eviction-heavy regression with opposite orientations, repeated leaves, changing and boundary η values, partial profiles, user cache budgets, memory and CPU guards, a clock deadline and cold rescoring. The focused exercise requires identical scalar scores and cache behavior and fewer joins only where eligible. Linked against A, the new exercise failed at the required join reduction. Linked against B, it passed 982 checks.
* A separate seed-37 stress check crossed 399, 400, 502, 600 and 601 tips with 15, 16, 24, 31 and 32 species. Fifteen species had no worker. Across the other 20 combinations, 2,160 trials matched the scalar likelihood components, cache occupancy, raw and subtree hits, LRU evictions, directional stores and directional evictions exactly. Only the nine eligible combinations reduced joins. The largest observed additional working-memory estimate at scan end before releasing the workspace was 9,139,036 bytes for one worker. An audit traced a 496-byte lower estimate after release in one case to 62 fewer retained projection doubles. Both replay tables were absent and a zero endpoint equalized the estimates in all cases.
* An injected allocation failure at 512 KiB or larger during worker evaluation preserved 128 trial results and all 9,078 scalar joins. A new scan on the same worker again matched 128 trials, this time with 7,862 versus 9,018 joins.

## Build and test evidence

The unified patch has SHA-256 `70d5a97c500f99b4ebb2a30a270448640faccdab2b069c8ddd7763ee6aab1449`. Application with zero fuzz in a fresh copy reproduced the tested sources exactly. The two full Release builds each reported the same 100 compiler warnings by message and multiplicity. Both configurations succeeded. The native selection passed 43/43 in 80.48 s, including 93,584 inside-reuse checks. Seven independent Python reference tests passed in 8.35 s with Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1 and jsonschema 4.26.0. No selected tests were skipped.

An initial scratch executable mixing sanitized and ordinary translation units reported an ASan container overflow in tree traversal before replay. A consistent ASan and UBSan build of the core and focused test passed 982 checks with no suppressions. The instrumented build used `-DAIOI_ENABLE_SANITIZERS=ON`, Release flags `-O1 -DNDEBUG -fno-sanitize-recover=all` and a scratch test main calling only `check_medium_profile_replay()`.

The approved input archive matched SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` before extraction. The checked scratch inventory matched all 30 files. No empirical sequences or topologies entered these measurements. The large-tree handoff plan provided context and the aggregate supplied dimensions and high rates. No benchmark scaffolding changed.

The parent run covers Linux GCC 13.2 measurements on eight physical cores, the real OG panel, full suite, five-method comparison and implementation status. Repeat with the same evaluation budgets and compare selected trees, scores, charged work, stop reason and independent rescoring before interpreting wall time. The synthetic fixed-rate scans do not measure full ML convergence, competing SPR changes or wide sequence kernels.

<details>
<summary>All paired measurements with warmups marked 0</summary>

```text
Pass    Pair  Order   Wall s A/B      CPU s A/B        RSS MiB A/B
502 p      0    AB  5.8377/3.7953  11.0998/7.0442  450.9/442.4
502 p      1    BA  4.4278/3.0032  10.9205/7.0616  484.1/439.9
502 p      2    AB  3.9874/2.3646  10.5381/6.3521  507.9/498.4
502 p      3    BA  4.8615/2.1853  10.7163/6.4374  485.6/482.0
502 p      4    AB  4.6348/3.1940  10.8513/7.0041  520.9/443.4
502 p      5    BA  5.3635/2.6031  10.9446/7.0556  452.9/437.2
502 p      6    AB  5.5670/3.6236  10.2498/6.9471  521.0/456.7
502 u      0    BA  2.5936/1.5454  3.0898/2.3523  334.9/376.1
502 u      1    AB  1.9510/1.1670  3.0976/2.3435  328.0/359.1
502 u      2    BA  1.5698/1.1642  3.0285/2.4242  344.4/372.3
502 u      3    AB  1.9264/1.0893  2.9285/2.3874  350.1/372.1
502 u      4    BA  1.2226/0.9825  3.0834/2.3641  337.9/375.1
502 u      5    AB  1.3130/1.0619  3.0203/2.3708  350.6/360.7
502 u      6    BA  1.5334/0.9007  2.8327/2.2746  361.7/377.3
502 p off  0    AB  5.8889/3.1564  10.6815/6.6835  483.3/467.4
502 p off  1    BA  5.6113/4.1090  10.3817/6.7686  478.1/480.8
502 p off  2    AB  5.5324/4.3947  10.6197/7.5098  482.8/419.1
502 p off  3    BA  6.7307/3.8745  11.2774/6.9275  457.9/475.1
502 p off  4    AB  8.2198/3.8253  11.3273/6.9365  475.7/459.7
400 p      0    BA  7.6011/4.9835  15.8532/10.2565  516.1/513.2
400 p      1    AB  6.7860/6.7764  14.7853/10.3779  583.6/476.6
400 p      2    BA  12.4613/7.9217  16.4588/10.6454  492.4/468.6
400 p      3    AB  10.5363/5.7652  15.9240/10.6910  518.8/462.7
400 p      4    BA  5.8693/4.7635  16.1799/10.1594  487.8/503.2
600 u      0    AB  15.7317/12.8745  36.5395/28.2460  922.0/1034.2
600 u      1    BA  14.9838/14.2809  35.5372/27.3994  927.7/932.5
600 u      2    AB  14.4701/9.6009  35.7543/28.1475  850.9/878.7
600 u      3    BA  14.2655/8.6408  35.7045/28.9991  853.2/1059.4
600 u      4    AB  13.3471/10.8667  36.6717/28.9596  804.5/1015.5
502 p low  0    BA  1.1365/1.2955  2.1104/2.1909  278.2/279.7
502 p low  1    AB  1.1632/1.0165  2.2211/2.0742  278.0/272.2
502 p low  2    BA  1.1657/1.0264  2.2228/2.2787  269.2/273.0
502 p low  3    AB  1.3837/1.4105  2.2272/1.9940  270.8/278.0
502 p low  4    BA  1.0831/2.0342  2.0326/2.2685  280.2/273.3
398 p      0    AB  4.1361/3.9065  13.4781/14.0203  569.1/467.2
398 p      1    BA  4.0532/4.1039  14.5531/14.3992  464.8/451.2
398 p      2    AB  2.8110/3.3665  13.4772/13.8187  517.1/486.8
398 p      3    BA  3.7528/3.6957  14.4928/13.4138  490.1/494.2
398 p      4    AB  3.4748/3.2638  15.4083/13.0128  495.1/551.0
low extra  0    AB  0.8850/0.8562  2.1924/2.1573  279.5/281.2
low extra  1    BA  0.8236/0.8699  2.0895/2.2289  279.3/274.9
low extra  2    AB  0.9906/1.1356  2.1627/2.2118  275.0/270.0
low extra  3    BA  1.1080/1.1647  2.0612/2.1181  283.7/275.4
low extra  4    AB  1.0771/1.1032  2.0715/1.9872  275.9/276.9
low extra  5    BA  1.1180/1.4121  2.0949/2.1007  276.4/275.7
low extra  6    AB  1.3833/1.3607  2.0487/2.0100  273.0/273.6
low extra  7    BA  1.2599/1.3569  2.2441/2.1166  272.3/276.0
low extra  8    AB  1.2562/1.1819  2.1732/2.0292  274.2/278.9
398 extra  0    AB  3.6760/3.3590  13.8558/12.9024  561.7/531.5
398 extra  1    BA  3.0349/2.8060  13.4709/14.6073  585.8/466.5
398 extra  2    AB  3.2230/2.7596  14.9056/13.7719  465.7/516.3
398 extra  3    BA  3.5078/3.2936  14.7634/14.4228  449.7/420.4
398 extra  4    AB  3.9147/3.1173  14.1879/14.7769  464.4/454.3
398 extra  5    BA  3.7535/3.8896  15.7545/15.3885  464.3/413.2
398 extra  6    AB  4.1799/3.7544  15.3976/15.1966  476.6/435.8
398 extra  7    BA  4.0716/3.7465  14.4470/15.6911  554.3/413.5
398 extra  8    AB  4.1533/2.9210  15.3923/14.7301  450.7/426.7
```

</details>

## Reproduction in private scratch

Set `SRC` to the provided snapshot, `S` to an empty scratch directory, `BG` to the pinned BEAGLE source and `PY` to the approved Python. Use CMake/CTest 3.31.8. Save the driver below as `$S/probe.cpp`. Use a scratch path outside the project. The driver compiles the unchanged search translation unit into a standalone executable to reach the same internal ordered pool as the CLI. The rest of the implementation comes from each arm's own core.

```sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cp -R "$SRC" "$S/patched"
patch -p1 -F0 -d "$S/patched" < "$SRC/benchmarks/streamed_spr/og_root_eta_cost.patch"
for arm in base candidate; do
    src=$SRC
    if [ "$arm" = candidate ]; then src=$S/patched; fi
    b=$S/$arm
    cmake -S "$src" -B "$b" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$b" --parallel 4
    c++ -O3 -DNDEBUG -std=c++20 -DAIOI_ORDERED_APPLE_TRANSITION=1 \
        -I"$src" -I"$src/include" -I"$BG" "$S/probe.cpp" "$b/libaioi_core.a" \
        -L"$b/lib" -lhmsbeagle -Wl,-rpath,"$b/lib" -o "$b/probe"
done
"$S/base/probe" 502 p 1 1 100000 > "$S/a.tsv"
"$S/candidate/probe" 502 p 1 1 100000 > "$S/b.tsv"
cmp "$S/a.tsv" "$S/b.tsv"
```

Arguments are tip count, tree generator, high-rate flag, timing flag and evaluation cap. Use 1 for both flags unless the row says low or off, respectively. The diagnostic line gives root wall and CPU seconds, worker count, pooled roots, total charges, contraction bound, initial J, grid samples, joins, tree solves, raw hits, directional hits and directional evictions. Each row has space-separated fields for ordinal, charges, completion, η, log sequence, log reconciliation, prior, ascertainment correction, MAD term and J. Read the row file only after normal exit.

<details>
<summary>Standalone C++20 driver</summary>

```cpp
#include "src/search/nni.cpp"
#include <iostream>
#include <iomanip>
#include <random>
using namespace aioi;
std::string tree(unsigned a,unsigned b,char mode) {
    if(b==a+1) {
        if(mode=='p') return tree(2*a,2*b,'b');
        return "g"+std::to_string(a)+":0.1";
    }
    unsigned m=(a+b)/2;
    if(mode=='u') m=a+1+((a+1)*333333333U+b*357727219U)%(b-a-1);
    return "("+tree(a,m,mode)+","+tree(m,b,mode)+"):0.1";
}
int main(int argc,char** argv) {
    if(argc!=6) return 2;
    unsigned n=std::stoul(argv[1]),width=0;
    char mode=argv[2][0];
    bool high=std::stoi(argv[3]);
    auto species=tree(0,24,'b')+";",gene=tree(0,mode=='p'?n/2:n,mode)+";";
    auto s=parse_newick(species,true),g=parse_newick(gene,false);
    QualityResult q;
    for(auto& label:s.leaf_labels()) q.species[label].detection=1.;
    std::map<std::string,std::string> map;
    std::mt19937 r(0);
    std::string fasta;
    for(unsigned i=0;i<n;++i) {
        auto label="g"+std::to_string(i);
        unsigned j=mode=='p'?((i/2)*2654435761U>>16)%24:i%24;
        map[label]="g"+std::to_string(j);
        fasta+=">"+label+"\n";
        for(unsigned k=0;k<1503;++k) fasta+=r()%1000<588?'-':"ACGT"[r()%4];
        fasta+='\n';
    }
    auto a=parse_fasta(fasta,"dna");
    SequenceLikelihood seq(a,make_substitution(parse_model("GTR+R4",a.datatype),a.datatype),true,true);
    DtlParameters rates=high?DtlParameters{19.443186101908974,.565473409534165,20.}:DtlParameters{.1,.1,.2};
    UndatedDtl dtl(s,q,map,rates);
    SearchModel model{seq,&dtl,high?0.:.35,{},{}};
    model.profile_root_eta=true;
    SearchOptions opt;
    opt.root_search="all";
    opt.spr_scoring_workers=8;
    opt.parallel_root_profiles=true;
    auto start=score_tree(g,seq,&dtl,model.eta);
    if(!std::isfinite(start.objective)) return 3;
    TimingSession timing(std::stoi(argv[4]));
    std::size_t cap=std::stoul(argv[5]),used=0,pooled=0;
    std::vector<RootEtaProfile> rows;
    auto cpu=detail::process_cpu_seconds(),t=detail::monotonic_seconds();
    {
        RootCandidates roots(g);
        RootCacheBudget budget(&dtl,opt.root_cache);
        InsideCacheBudget inside(opt.inside_cache);
        RootInsideReuse reuse(&dtl,g,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootProfileWorkers pool(model,opt,g,roots.size());
        while(used<cap && roots.next()) {
            auto f=pool.take(start,cap-used);
            if(f) {used+=f->evaluations;++pooled;}
            else f=profile_root_eta(roots.view(),dtl,start,model.eta,0.,used,cap);
            rows.push_back(*f);
            if(!f->complete) break;
        }
        width=pool.workers_used();
    }
    const auto wall=detail::monotonic_seconds()-t,work=detail::process_cpu_seconds()-cpu;
    std::cerr<<std::setprecision(10)<<wall<<" "<<work<<" "<<width<<" "<<pooled<<" "<<used
             <<" "<<dtl.linear_solver_statistics().contraction_bound<<" "<<start.objective;
    for(auto c:{TimingCounter::root_eta_bound_scores,TimingCounter::dtl_joins,
                TimingCounter::dtl_tree_solves,TimingCounter::dtl_raw_hits,
                TimingCounter::dtl_directional_hits,TimingCounter::dtl_directional_evictions})
        std::cerr<<" "<<timing.counters()[std::size_t(c)];
    std::cerr<<"\n";
    std::size_t index=0,total=0;
    std::cout<<std::setprecision(17);
    for(auto& f:rows) {
        total+=f.evaluations;
        auto& v=f.score;
        std::cout<<++index<<" "<<f.evaluations<<" "<<f.complete<<" "<<f.eta<<" "<<v.sequence<<" "
                 <<v.reconciliation<<" "<<v.parameter_prior<<" "<<v.ascertainment_correction<<" "
                 <<v.log_mad_root_weight<<" "<<v.objective<<"\n";
    }
    return total!=used || used>cap || (used<cap && (rows.size()!=2*n-3 || !rows.back().complete));
}
```

</details>

<details>
<summary>Paired process runner and test selection</summary>

Save the following as `$S/run.py` and run `"$PY" "$S/run.py" "$S"` with the same thread settings. For the control repeats, run the loop again with only one case in the list at a time and set its repeat count to eight. Use fresh row filenames. Index zero in each case is the warmup. The runner prints case, index, arm, whole wall and CPU seconds, peak MiB and the driver diagnostics. Compute paired reductions before rounding.

```python
from pathlib import Path
import os, sys, time
s = Path(sys.argv[1])
cases = [(502,'p',1,1,6), (502,'u',1,1,6), (502,'p',1,0,4),
         (400,'p',1,1,4), (600,'u',1,1,4), (502,'p',0,1,4), (398,'p',1,1,4)]
for j, (n, mode, high, timed, reps) in enumerate(cases):
    for i in range(reps+1):
        rows = []
        for arm in (('base','candidate') if (i+j)%2==0 else ('candidate','base')):
            exe = str(s/arm/'probe')
            path = s/f'{j}-{i}-{arm}'
            args = [exe,str(n),mode,str(high),str(timed),'100000']
            with path.open('wb') as out, path.with_suffix('.log').open('wb') as err:
                t = time.perf_counter()
                pid = os.posix_spawn(exe,args,os.environ,file_actions=[
                    (os.POSIX_SPAWN_DUP2,out.fileno(),1),(os.POSIX_SPAWN_DUP2,err.fileno(),2)])
                _,status,r = os.wait4(pid,0)
            assert os.waitstatus_to_exitcode(status)==0
            print(j,i,arm,time.perf_counter()-t,r.ru_utime+r.ru_stime,r.ru_maxrss/2**20,path.with_suffix('.log').read_text().strip())
            rows.append(path.read_bytes())
        assert rows[0]==rows[1] and len(rows[0].splitlines())==2*n-3
```

Run the following after the native builds above, with the approved development dependencies on `PYTHONPATH` for the reference arm.

```sh
ctest --test-dir "$S/candidate" --parallel 4 --output-on-failure --no-tests=error \
    -R '^(cpu_budget_correctness|memory_budget_correctness|memory_budget_contract|x1_scope_correctness|dlx_contract|dtlx_cache_failure|recipient_ranges_correctness|paired_recipients_correctness|tree_workspace_correctness|parallel_spr_reconciliation|spr_dtl_neighborhood|candidate_dp_correctness|progress_correctness|progress_contract|subcritical_certificate_correctness|lu_batch_correctness|positive_recipients_correctness|solver_layout_correctness|root_stream_correctness|root_output_correctness|mad_rooting_correctness|inside_reuse_correctness|directional_root_correctness|recipient_nni_correctness|dtl_graft_likelihood|tree_transfer_correctness|spr_stream_correctness|reconciliation_gradient|rate_reuse_correctness|timing_correctness|timing_contract|reconciliation_reuse_correctness|model_correctness|cli_contract|terminal_nni_contract|mad_rooting_contract|analysis_contract|spr_public_compatibility|parameter_bounds_correctness|ml_bounds_contract|shared_root_correctness|candidate_selection_correctness|optimizer_workspace_correctness)$'
cmake -S "$S/patched" -B "$S/reference" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$S/reference" --parallel 4
ctest --test-dir "$S/reference" --parallel 4 --output-on-failure --no-tests=error \
    -R '^(model_transfer|mixture_root|nonreversible_root|aa_cli_independent|free_rate_independent|x1_exact|native_directional_codon)_reference$'
```

</details>

<details>
<summary>Search and CLI cross-checks</summary>

For the fixed-parameter check replace the driver from `auto start=score_tree` through the end with the following and rebuild both executables as `integrate`. Compare stdout for arguments `502 p 1 1 421`, `502 p 1 1 16784` and `600 u 1 1 17390`.

```cpp
    opt.optimize_branches=false;
    opt.max_evaluations=std::stoul(argv[5]);
    opt.max_rounds=1;
    opt.topology_moves="spr";
    opt.spr_staging=true;
    opt.spr_adaptive_fitting=true;
    opt.spr_stop_gain=1.;
    opt.nni_batching=false;
    const auto result=search_joint(g,model,opt);
    const UndatedDtl verify(s,q,map,rates,"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
    const auto independent=verify.evaluate(result.tree,model.eta);
    auto diff=std::abs(independent.log_likelihood-result.score.reconciliation);
    std::cout<<std::setprecision(17)<<result.evaluations<<" "<<result.stop_reason<<" "<<result.root_eta_workers_used<<" "
             <<result.root_candidates<<" "<<result.root_eta_evaluations<<" "<<result.root_moves<<" "<<model.eta
             <<" "<<result.score.reconciliation<<" "<<result.score.objective<<" "<<diff<<"\n"
             <<canonical_newick(result.tree,true)<<"\n";
    for(auto& line:result.trace) std::cout<<line<<"\n";
    return !(diff<1e-6 && result.evaluations==opt.max_evaluations && result.root_eta_workers_used==8 &&
             result.root_eta_evaluations==opt.max_evaluations-1 && result.stop_reason=="max-evaluations");
}
```

For the CLI check set `arm` to `base` or `candidate` and save the 502 p driver's `species`, `gene` and `fasta` strings as `species.nwk`, `start.nwk` and `alignment.fa` in `$d`. Write the ordered mapping as tab-separated `gene` and `species` columns with a header. Use the high rates in `rates.json` under `duplication`, `transfer` and `loss`. Run each arm in a separate empty scratch directory and check for exit 6.

```sh
rc=0
 "$S/$arm/aioi" infer --species-tree "$d/species.nwk" --gene-tree "$d/start.nwk" --mapping "$d/mapping.tsv" --alignment "$d/alignment.fa" \
 --datatype dna --model GTR+R4 --reconciliation DTLX --parameter-mode ml --x-rate auto --seed 0 --threads 8 \
 --root-search all --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
 --spr-stop-gain 1 --spr-batching off --nni-batching off --sequence-seed screened --dtl-parameters "$d/rates.json" \
 --max-evaluations 100000 --max-rounds 100000 --profile-timing timing.json --progress-log progress.jsonl --progress-interval 10 --prefix aioi >out 2>err || rc=$?
test "$rc" -eq 6
```

</details>
