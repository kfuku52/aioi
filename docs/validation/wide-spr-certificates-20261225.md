# Reusing sequence bounds in unrestricted SPR

25 December 2026 JST · aioi 0.1.62-dev · snapshot 50fe0158 · M4/M6
AIOI_SPEC v0.3.0 §§7–8, 11–13, 15 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The [trial patch](../../benchmarks/streamed_spr/wide_spr_certificates.patch) reduced midpoint time in all six measured fixed-work pairs.**
On this shared Apple arm64 host, the median paired reduction was 31.71% on LG and 11.46% on high-rate DNA. Process CPU fell 32.13% and 25.66%. Total wall time fell in two of three pairs on each input. DNA used about 0.23 GiB more peak memory. In separate ranked replays including setup, median paired process wall time fell 31.79% on LG and 28.46% on DNA. The experiment covers bounded scans. It does not establish a Linux or full ML speedup.

## What changes

One scan fixes the rooted tree, lengths, compressed patterns, substitution and four-category mixture. All new data belong to that generation's native SPR sequence workspace. Suppressing a different parent changes the residual likelihood. A new cut always recomputes the fused edge, changed path, class weights and stem conditional. Refits and new rounds get new workspaces.

* **LG.** [Region reuse](lg-survivors-adoption-20261224.md) saves selected subtree roots. The old [conditional penalty](conditional-spr-bounds-20261220.md) required cached full **and** half projections for every site block, so the two optimizations did not run together. Build the byte table during the first dense measuring pass, while the half projections and both sisters are available. Keep only the codes and the chosen rate indices alongside the existing region bank. A subsequent sparse walk can use the codes without reconstructing omitted subtrees. It cannot build the table from partial rows.
* **Guarded DNA.** [Postorder intervals](interval-adoption-20261224.md) already reuse their target codes. They still walked all 19,998 source edges per block per panel to rebuild the peak and worst path used by the underflow guard. Keep those two integers at the original block and node indices. Each later panel reads the cut, sibling and off-path rows it actually needs. The fused projection and every ancestor on the suppression path still pass through the original scale recurrence. With 1,536 patterns, five reused panels avoid 153,584,640 source edge-pattern scale calculations.
* **Scope.** The cache expires with the source tree and model. The [refit cache](clade-rank-reuse-20261224.md) had mixed results after rate changes. The [positive-transfer clade test](clade-positive-20261224.md) added reconciliation work. Neither is needed here. The fixed LG groups and stem queries, ranked DNA hierarchy and high-rate intervals retain their existing domains and traversal order.

### Why a target can be rejected

For each pattern choose the class with the largest weighted **source** root contribution. This choice affects tightness only. Use the existing two-sister calculation at the target midpoint for that class. For a selected state s, it divides the contribution restricted to s by the unrestricted contribution for each possible outside state. Nonnegative mixtures preserve the minimum ratio. An unusable ratio gives no reduction. The code rounds down with the existing 10⁻⁷ guard. A changed target, suppressed parent, changed enclosing context or insufficient depth cannot supply a reduction.

Let Wₖ include the residual class likelihood and weight, Mₖ be the maximum projected stem entry and Sₖ(s) the entry for s. With a certified mass c in class h, the per-pattern ceiling before the existing matrix and summation allowances is

```text
sum_k W_k M_k  -  c W_h (M_h - S_h(s)).
```

All four classes contribute. Each cut regenerates the penalty from its own W, M and S. The old 10⁻⁸ log reduction guard, downward integer rounding, saturation and magnitude padding still apply. An exact block replaces its reduction once. Surviving scores sum in original block order. The [isolated-zero checks](clade-zero-20261224.md) still protect incident edges, positive source and fused matrices and all site scales. Identity entries are nonnegative. A vanishing conditional numerator or denominator gives code zero. A nonfinite measuring ceiling disables pruning on that cut before any release. This uses the existing nearest-rounding and gradual-underflow assumptions. It adds no approximate candidate scores.

The ranked scan seeds the heaps before freezing cutoffs. Clade rejection still needs an R ceiling below the reconciliation cutoff by 10⁻⁶ and an S ceiling below both the sequence cutoff and the joint residual, with the original 10⁻⁵ padding and incumbent protection. The unranked pass retains the incumbent test. Exploration positions, stored fits, ties, ordinary contender rechecks, summed reconciliation, final verification and stable ordinal tie breaks are unchanged. Only the ordinary readout charges evaluations. Early rejection changes when work stops inside the scorer. The new timing counters are diagnostic and never debit the budget.

### Dispatch and fallback

* Long LG scans request the table with at least 960,000 evaluations left at scan entry, enough for three 320,000-position panels. The existing clade route requires T = η = 0 and positive D and L. Its isolated-zero masks remain mandatory. Fully funded [lossless sequence ranking](sequence-only-spr-ranks-20261220.md) with T = L = 0 can also use the table, including at positive η, on positive-length trees passing the LG admission checks. There the floor applies only to proven impossible reconciliations outside protected positions. Positive transfer has neither request.
* Production LG requires 8,192–10,000 tips, full-pattern LG+R4 with at least 128 patterns, eight workers, no explicit CPU or memory limit, finite floors, and a large panel (at least 120,000 placements to start region reuse). The table is limited to 8,192 patterns and 128 MiB of codes. Regions, cut penalties and scratch are separate. Short funding retains the ordinary path. The diagnostic `spr_lg_early_targets` counts early removals during measuring, including targets the plain ceiling could already reject. It is not an additional evaluation saving.
* The DNA cache is specific to positive-edge guarded intervals with maximum rate above 100, at least 150,000 positions in the panel and the existing workspace, matrix, size and clock gates. It is optional up to 256 MiB, including block padding. At 10,000 tips and 1,536 patterns it uses 245,747,712 bytes. `spr_reused_scale_blocks` counts block reads after a complete measuring pass. One full build followed by five more panels yields 5 × 96 reads.
* Failed scale allocation retains the block buffer. Failed LG hint allocation leaves ordinary ceilings. Partial table builds are never published. Block deadline polls, 1,024-position cursor limits, panel cancellation and speculative fallback at the canonical move are unchanged. No optimizer, η profile, CLI switch or work-limit change is included.

## Matched production prefixes

The approved input archive matched SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` before extraction. All 30 members were regular files with safe relative names. All ten X1 files matched the [recorded hashes](spr-root-trials-20261223/inputs.sha256). Each family has 10,000 tips in 1,000 species. The unrestricted streams contain 399,513,858 LG and 399,513,396 DNA proposals on the supplied starts.

These controls isolate the wide scan. The [hour plan](refine-linux-20261225.md) uses ML, all roots, adaptive staging, batching and automatic η. Here both arms run native `infer` on `start.nwk`, fixed parameters, root and branches, radius zero, no staging or batching, complete detection, T = η = 0, one round and a 2,400 s limit. LG uses the [positive control](clade-linux-20261224.md) with 768 patterns. DNA uses all 1,536 patterns and the same control's GTR matrix with the [high R4 mixture](matrix-linux-20261224.md) reaching 5197.900692518969. This transfers the mixture onto the available start. The historical fitted tree was unavailable.

A is pristine and B adds the patch. Processes from separate native Release builds ran serially with eight threads, no affinity, on shared macOS 27.3.1 arm64 with AppleClang 21.0.0, CMake 3.31.8 and pinned CPU BEAGLE. Python 3.12.16 measured fork through wait4 with the monotonic clock. CPU is child user plus system time and RSS is Darwin peak bytes divided by 2³⁰. Midpoint is inclusive `spr_midpoint_scoring` wall time. Each case excluded a BA warm-up from timing summaries, then ran AB, BA, AB. Savings use one minus the median paired B/A ratio. Measurements include setup. Background load varied.

| Input and pair | Wall s A / B | CPU s A / B | Midpoint s A / B | Peak GiB A / B |
|---|---:|---:|---:|---:|
| LG warm | 34.611 / 31.462 | 77.642 / 54.153 | 19.627 / 16.418 | 6.944 / 6.744 |
| LG 1 | 23.186 / 20.613 | 77.442 / 52.563 | 12.599 / 8.604 | 6.947 / 6.744 |
| LG 2 | 26.994 / 17.083 | 79.243 / 50.642 | 14.963 / 6.213 | 6.948 / 6.739 |
| LG 3 | 20.945 / 22.236 | 77.691 / 53.779 | 11.091 / 8.866 | 6.941 / 6.736 |
| DNA warm | 14.400 / 11.659 | 42.725 / 35.604 | 9.124 / 6.632 | 10.705 / 10.935 |
| DNA 1 | 15.655 / 14.975 | 44.166 / 32.833 | 9.322 / 7.697 | 10.704 / 10.940 |
| DNA 2 | 14.955 / 13.808 | 43.779 / 35.365 | 9.768 / 8.669 | 10.702 / 10.931 |
| DNA 3 | 11.291 / 15.880 | 43.863 / 30.187 | 6.923 / 6.130 | 10.703 / 10.933 |

Paired process wall savings were 11.10% LG and 4.34% DNA. The DNA arm medians were effectively tied (14.955 / 14.975 s). On pair 3 time outside midpoint rose by 3.52 s LG and 5.38 s DNA while midpoint and process CPU both fell. LG also pays for a dense first pass. The maximum individual LG midpoint call increased from 2.75 to 4.78 s on that pair. A short run or early deadline can lose.

All 16/16 commands ended at the evaluation cap with feasible exit 6 and zero final reconciliation difference. Both arms matched the full search record, stage ledger, fitted model, scores, numerical reconciliation, warnings, ordered search JSONL, Newick with lengths and quality table per input. All pairs retained the same single accepted move and zero SPR accepts. Each emitted 1,005 warnings about search and traceback scope, refinement, assumed complete detection and unused species lengths. There were no timeouts.

| Input | Evaluations | SPR charged | SPR dominated | B early LG / scale blocks | J | Tree SHA-256 prefix |
|---|---:|---:|---:|---:|---:|---|
| X1 A LG | 1,619,997 | 1,600,000 | 1,599,090 | 1,561,463 / 0 | −4368839.401830725 | `8b3100197ba8deae` |
| X1 B DNA | 1,939,997 | 1,920,000 | 1,916,006 | 0 / 480 | −6990942.630230608 | `2372a79786d94458` |

Initialization plus 19,996 NNIs account for the other 19,997 evaluations. The proposal counter includes one extra lookahead at the stop in these two cases.

## Ranked fixed-source replay

Each independent process read the original start with the same model as its matching fixed control. The replay started fresh 8/4/4 heaps, scored the 1,024 seeds and five full 320,000-position panels in order, including survivor reconciliation and contender rechecks. These are the adaptive shortlist sizes with eight refinements. The supplied starts have no zero edges. No preceding NNI, branch fit or parameter search was timed. Process measurements use the same BA warm-up and AB, BA, AB protocol as the CLI. Filter is cumulative measured filter wall time including the seed. Last four excludes the seed and first large panel to show reuse separately.

| Input and pair | Process wall s A / B | CPU s A / B | Peak GiB A / B | Filter s A / B | Last four s A / B |
|---|---:|---:|---:|---:|---:|
| LG warm | 23.706 / 15.418 | 85.959 / 38.676 | 6.949 / 6.855 | 20.665 / 12.407 | 10.608 / 2.862 |
| LG 1 | 23.052 / 16.267 | 85.907 / 38.987 | 6.948 / 6.851 | 20.158 / 13.365 | 10.292 / 2.945 |
| LG 2 | 25.395 / 15.713 | 86.848 / 39.620 | 6.950 / 6.855 | 22.452 / 12.980 | 12.097 / 3.253 |
| LG 3 | 29.920 / 20.408 | 92.819 / 43.515 | 6.952 / 6.864 | 26.979 / 16.954 | 13.879 / 3.777 |
| DNA warm | 13.878 / 9.277 | 39.595 / 29.902 | 10.865 / 11.096 | 12.074 / 7.841 | 5.973 / 2.758 |
| DNA 1 | 14.408 / 11.031 | 39.200 / 31.944 | 10.867 / 11.094 | 12.609 / 9.392 | 6.344 / 2.842 |
| DNA 2 | 18.074 / 12.554 | 40.238 / 30.074 | 10.869 / 11.099 | 16.045 / 10.651 | 7.807 / 3.763 |
| DNA 3 | 14.237 / 10.185 | 37.181 / 29.221 | 10.866 / 11.093 | 12.254 / 8.661 | 4.755 / 3.133 |

All eight replay pairs, including warm-ups, matched on the original shortlists and traces. LG dropped 1,598,743 of 1,601,024 positions with six rechecks and transcript SHA-256 prefix `b52cf85a9e966fe0`. DNA dropped 1,596,529 with one recheck, ranking `e86ea1030e4c8703` and trace `b3070ba2de4e8a80`. DNA kept identical interval counts, including 1,495,054 early and 1,179,479 grouped rejections. There were no timing exclusions beyond warm-up.

Process wall fell in 3/3 measured pairs per family. Median paired savings were **31.79% LG and 28.46% DNA**, with CPU savings of 54.38% and 21.41%. Cumulative filter savings were 37.16% and 29.32%. Restricting attention to the last four panels gives 72.79% and 51.80%. These latter values exclude setup and describe only the same panel positions on these starts.

To reconstruct the scratch replays, compile the following existing drivers as C++20 Release against each arm's own headers and `libaioi_core.a` with CPU BEAGLE and pthreads. Use `-Iinclude -Isrc/search -Isrc/sequence -Ibenchmarks/streamed_spr`. No driver changes enter the patch.

* LG uses [clade_hierarchy.cpp](../../benchmarks/streamed_spr/clade_hierarchy.cpp) in `DIR aa 0 1601024 base 8` mode with `SprScoringActivity activity` passed by address to the unrestricted batch constructor. Pass `{},true` after floors in the fixed walk to include production stem bounds. Call `batch.enable_lg_certificates()` on B. Log the filter elapsed time per panel after accumulating it. The exact audit uses [lg_survivors.cpp](../../benchmarks/streamed_spr/lg_survivors.cpp) with the same B request just after batch construction, first with `--self-test` and then `DIR 150000 audit`. Check the early counter before the open-floor replay.
* DNA uses [spr_interval.cpp](../../benchmarks/streamed_spr/spr_interval.cpp) with its replay function and the new start's legal stream count 399,513,396. Use the hierarchy driver's `load(DIR,"dna")` instead of the unavailable fitted-state file. Construct GTR+R4 with that loader's frequencies and exchangeabilities, replacing only rates and weights as in the CLI below. Pass the resulting tree, model, eight-worker sequence workspace and undated backend to `replay` with `"range",0,5` for timing or `"audit",0,2` for exhaustive checking. The small interval cursor self-test also passed.

## Branch-enabled native search

A separate check ran native `search_nni` with branch optimization. The [ranked driver](matrix-linux-20261224.json) in `examples.ranked_driver_source` funds 500 million evaluations and substitutes a clock that expires one proposal after the requested SPR prefix. It leaves the neighborhood incomplete and returns the verified incumbent. The cap is **1,281,024** SPR evaluations, one seed panel plus four ordinary panels. The test uses the standard unstaged 32/8/8 heap limits. It does not time an adaptive ML schedule.

For reproduction, wrap the driver's block from the `study` declaration through GTR construction in a DNA-only condition so LG retains the hierarchy loader's model. On B print the two new timing counters alongside drops. Link as above and run each binary with `DIR aa 1281024` using the original LG control directory. Use a directory name that does not start with `ml-`. I ran one fresh BA pair without a warm-up. SPR runs from the first proposal through return. Branch time includes initial optimization. The column times can overlap.

| Family | Wall s A / B | CPU s A / B | Peak GiB A / B | Branch s A / B | SPR s A / B | Midpoint s A / B |
|---|---:|---:|---:|---:|---:|---:|
| LG | 225.479 / 192.083 | 489.292 / 442.136 | 7.123 / 5.363 | 178.791 / 155.020 | 39.230 / 27.700 | 37.879 / 26.711 |

Both arms used eight scoring workers and charged 1,953,295 evaluations. They recorded 39,953 branch updates, 19,996 NNIs, 1,281,025 SPR proposals and 1,301,021 topology candidates. The returned tree had 47 zero edges and J −4226457.9668063158. The digest of the ordered trace, scores, tree with lengths, work counts and stop matched (`69d272da2052a046` prefix).

The comparison requiring equal `spr_dominated_bounds` failed on this pair. A recorded 1,263,547 and B recorded 1,263,551. This was the only difference among shared counters and scientific fields. In [the readout](../../src/search/nni.cpp), a dominated run advances the cursor and charges every placement to the ledger. B screened four more placements in total. Its early LG counter was 876,887. The driver stops before finalizing the neighborhood, so it cannot establish shortlist identity by itself. The ranked replays above compare the lists directly. This single pair establishes dispatch with branch optimization. Initial branch time also varied substantially, so the total time difference cannot be attributed to the patch.

## Equivalence and fallback checks

* On the original 10,000-tip LG family, the [survivor audit](../../benchmarks/streamed_spr/lg_survivors.cpp) checked 150,000 inherited midpoints against an unfiltered scorer and independently recomputed reconciliation. It kept 1,272, checked 4,026 individual stems, and recorded 42,541 early targets. An 8,192-tip, 129-pattern synthetic LG control with ambiguity and an isolated zero kept 1,350 of 150,000, protected all 30 affected moves and recorded 148,401 early targets. Both checked the three shortlist orders against successive stable sorts, protected replacements and exploration, an interruption and a replay opening every 97th floor. No violations.
* The adapted [interval audit](../../benchmarks/streamed_spr/spr_interval.cpp) checked 641,024 high-rate DNA placements, including two complete panels and six forced protected positions. It dropped 638,531, checked every loss and retained midpoint against unfiltered scoring, and matched the rank and recheck transcripts. All 156 sampled ordinary full-tree scores were within 2.24 × 10⁻⁸ of the midpoint result. The separate cursor self-test covered 106 positions.
* Positive η was tested separately in the lossless sequence scorer. The hierarchy fixture used 8,192 tips, 16 copies per species and the survivor self-test's 129-pattern LG conversion with an unknown residue. D = 0.1, T = L = 0, η = 0.35. A native lossless scorer gave 618 possible joins among 301,024 positions. After 1,024 exact seeds, two 150,000-position panels used the sequence cutoff minus 10⁻⁵ only at impossible joins, protecting every 9,997th index. All 299,386 drops were strictly below the floor, 298,724 occurred early, retained scores matched bitwise and the 8/4/4 ranking digest matched the unfiltered pass (`a936802388ebed9b`). This isolates the lossless rank gate. It does not measure positive-η ML.
* Positive transfer used the ordinary DNA control, η = 0, D/T/L = 0.1/0.01/0.2 and 1,019,997 evaluations, including 1,000,000 SPR placements. Both native CLIs returned feasible exit 6, J −6989659.219809577, final reconciliation difference −3.49 × 10⁻¹⁰, 999,423 dominated proposals and identical scientific outputs. Both new counters were zero in B. The older lookahead counts 2,999,425 proposals including speculative work. A/B wall 22.16/21.08 s, CPU 71.52/70.81 s and peak 10.97/10.97 GiB are control observations only. Tests overlapped. An initial A launch keeping D/L = 1.84687/1.1681 with T = 0.01 failed the subcriticality check at input validation (exit 2). Neither paired arm used that invalid combination.
* A separate scratch allocation probe forced a single allocation failure at the scale array size (16,383 nodes × 48 padded patterns × two integers). Two successive interval calls retained exact ties with no reported reuse. The same probe denied the LG byte table on a 35-pattern fixture. The first panel and its replay each dropped 118,188 of 120,000 positions using ordinary ceilings, with zero LG early targets. Every retained midpoint matched unfiltered scoring bitwise and every drop was below its threshold. No allocation hooks ship in the patch.

## Bounded Linux reproduction

Use two clean 50fe0158 trees A and B and an empty OUT. Set BG to the pinned BEAGLE source. Use GCC 13.2, Release and eight allocated physical Xeon 6966P-C cores in CORES. Set DATA to the extracted directory containing both X1 folders. Verify the archive hash above before extracting into an empty directory with Python 3.12 tarfile's data filter. Reject absolute paths, parent traversals and nonregular files. Run the following from the supplied snapshot. The build and test excerpt covers the affected areas.

```sh
set -e
export CXX=g++ CXXFLAGS=-I/usr/local/include
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
patch -d "$B" -p1 -F0 < benchmarks/streamed_spr/wide_spr_certificates.patch
for arm in A B
do
    tree=$A
    if test "$arm" = B
    then
        tree=$B
    fi
    cmake -S "$tree" -B "$OUT/$arm" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$OUT/$arm" --parallel 4
    ctest --test-dir "$OUT/$arm" --output-on-failure --no-tests=error \
        -R 'spr|timing_|sequence_preparation_correctness|candidate_|memory_budget_contract|cpu_budget_correctness|progress_'
done
export OUT DATA CORES
python3 - <<'PY'
import json, os, pathlib, subprocess
P = pathlib.Path
out = P(os.environ['OUT']).resolve()
data = P(os.environ['DATA']).resolve()
def load(f):
    return json.loads(P(f).read_text())

plans = load('docs/validation/clade-linux-20261224.json')['cli_plan_examples']
fit = load('docs/validation/matrix-linux-20261224.json')['fit']
for case, d, loss, n, dropped in [
    ('large-x1-a-aa', 2.20077, 1.564, 1600000, 1599090),
    ('large-x1-b-dna', 1.84687, 1.1681, 1920000, 1916006),
]:
    ref = None
    for pair, order in enumerate(['BA', 'AB', 'BA', 'AB']):
        for arm in order:
            path = out / (case + '-' + str(pair) + arm)
            path.mkdir()
            args = plans[case].copy()
            args[0] = str(out / arm / 'aioi')
            def option(key, value):
                args[args.index('--' + key) + 1] = str(value)
            for key in ['prefix', 'profile-timing', 'progress-log']:
                option(key, path / P(args[args.index('--' + key) + 1]).name)
            option('max-evaluations', n + 19997)
            par = path / 'dtl.json'
            par.write_text(json.dumps(dict(duplication=d, transfer=0, loss=loss)))
            option('dtl-parameters', par)
            if case.endswith('dna'):
                for k in ['rates', 'weights']:
                    option('free-rate-' + k, ','.join(map(str, fit[k])))
            cmd = ['taskset', '-c', os.environ['CORES'], '/usr/bin/time',
                   '-f', '%e %U %S %M', '-o', str(path / 'time'), *args]
            with (path / 'log').open('wb') as f:
                rc = subprocess.run(cmd, cwd=data, stdout=f, stderr=f).returncode
            def file(suffix):
                return next(path.glob('*.' + suffix))
            j = load(file('run.json'))
            t = load(next(path.glob('timing*.json')))
            c = t['counters']
            assert rc == j['exit_code'] == 6 and j['scores']['feasible']
            assert j['search']['stop_reason'] == 'max-evaluations'
            assert j['search']['evaluations'] == n + 19997
            assert abs(j['final_reconciliation_log_difference']) < 1e-6
            assert c['spr_candidates'] == n + 1
            if arm == 'B':
                if case.endswith('aa'):
                    assert c['spr_lg_early_targets'] > 0
                else:
                    assert c['spr_reused_scale_blocks'] == 480
            obs = [j[k] for k in ('scores', 'model', 'search', 'search_budget',
                   'numerical_reconciliation', 'final_reconciliation_log_difference')]
            obs += [file(s).read_bytes() for s in
                    ('gene_tree.nwk', 'search.jsonl', 'species_quality.used.tsv')]
            obs += [c['spr_dominated_bounds']]
            if ref is None:
                ref = obs
            assert obs == ref
            print(case, pair, arm, (path / 'time').read_text().strip(),
                  t['phases']['spr_midpoint_scoring']['inclusive_seconds'],
                  c['spr_dominated_bounds'], dropped)
PY
```

The last two printed values are the local run's dominated count and the Mac observation. Require within-host parity. Do not assume identical cross-platform floating-point results. GNU time reports wall, user, system and peak KiB. Pair 0 is warm-up. To repeat locally omit taskset, use the native compiler defaults and collect child CPU and peak bytes with wait4.

## Build and handoff

The patch uses six existing files with `a/` and `b/` labels and 33 zero-context hunks. SHA-256 is `b4a5eb0fb462e7115ec3f2c4cf6f7a0557826f6ad000d15e9443a20250e1eb98`. Applying it to a separate clean source copy with zero fuzz reproduced all 227 files under src, include and tests byte for byte. An initial zero-context split moved a closing brace on reverse application. Combining those edits into one hunk restored exact reverse application. An independent line-number reconstruction of the final patch matched the tested files. The fresh Release build reproduced all 49 measured B core objects and the CLI main object. The linked CLI UUID and build-directory rpath differed. Native builds used C++20, BUILD_TESTING on, reference tests off and CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412. A and the clean patch build each emitted 100 compiler warnings with identical message counts, mainly conversions and shadowing.

**15/15 focused CTests passed**, including all SPR, timing, candidate, sequence preparation, memory budget, CPU budget and progress checks. The initial run passed 11/12. The new LG regression assigned synthetic residues in lexicographic name order and failed its early-dispatch assertion. Assigning observations within the fixture's actual numeric copy groups exercised the certificate and retained the assertion. The test now compares 240,000 placements over two panels with ties, masks, unknowns, a short final site block and cancellation before retry. The DNA test changes the cut under a binding floor and checks explicit memory exclusion. The corrected test passed individually, then 12/12 and 3/3 passed on the fresh application. No tests in those selections were skipped.

This is an independent patch trial. Linux replication, the full suite, standing five-method comparison and implementation status remain with the integrating run. This run excluded sanitizers and stopped before a complete unrestricted scan. Convergence and safety across model generations remain outside the measurements.
