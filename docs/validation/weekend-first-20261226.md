# Interim integrated validation of aioi 0.1.62-dev

26 December 2026 JST · macOS arm64 · snapshot `45a1a85e` · [audit JSON](weekend-first-20261226.json) · [five-method results](../five_method_comparison.md)

**The integrated and reconstructed builds agreed on all three capped
10,000-tip SPR searches.**
The zero-edge check covered both independent ranking and shared LG scoring.
Two independent protein checks still exceed the 10⁻⁷ absolute score tolerance
on Mosaic and Skew. The fresh JC comparison reproduced 560/560 trees
and 560/560 normalized unrooted RF values from the [25 December handoff](handoff-final-20261225.json).

The supplied revision labels identify `f7490b23` as the last production
change. Later work through `45a1a85e` is experimental. The changes under
test are [DNA panel reuse](dna-rescore-work-adoption-20261226.md)
(`b83bdcee`), [isolated LG zero edges](lg-rescore-integrated-adoption-20261226.md)
(`4001ccfb`) and [late LG subtree reuse](late-lg-clades-adoption-20261226.md)
(`f7490b23`). This check covers M1/M4/M6 and parts of M7 under
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13 and 15–16,
RQ-04–06, 08–12, 16–18 and 20–21. No production or benchmark source changed.

## Funded 10,000-tip checks

Each pair used the reconstructed `0e412dae` source and the installed build.
Both used a fixed root and model, positive loss, T = η = 0, eight workers
and unrestricted SPR. Each start has 1,000 species. All **6/6** CLI runs
returned feasible partial results at the evaluation limit (exit 6), with
zero missing, failed or timed out. These checks cover prefixes of one round.
The [six completed Linux searches](handoff-endpoints-20261226.md) belong to
earlier builds and different stopping conditions.

| Start | Sites / patterns | Evaluations | J | Raw RF to truth / start | Screening |
| --- | ---: | ---: | ---: | ---: | --- |
| X1-B GTR+R4 | 1,536 / 1,536 | 1,939,997 | −6990942.630230608 | 126 / 2 | 480 reused scale blocks |
| X1-A LG+R4 | 768 / 768 | 1,619,997 | −4368839.401830725 | 120 / 2 | 1,561,463 early targets |
| X1-A LG+R4 with three isolated zeros | 768 / 768 | 1,619,997 | −4369269.389088401 | 120 / 2 | 1,560,573 early targets |

J adds the sequence log likelihood and log summed reconciliation likelihood.
The prior term was zero. Each pair matched on scores, parameters, ledger,
tree, ordered trace, species quality, all 78 counters and 1,005 warnings.
Only arguments, runtime and wall accounting differed. Final reconciliation
differences were zero. The original starts reproduced both published tree
hash prefixes. RF here is the symmetric difference of nontrivial unrooted
split sets, with 9,997 splits per tree. Component checks overlapped other
local work and supply no timing comparison.

### Zero edges and later panels

On a scratch copy of X1-A, replace the lengths at zero-based occurrences
126, 1,029 and 6,154 of `:0.075` in `start.nwk` with zero. These are one
terminal and two internal edges. Leave all frozen files untouched. Use the
[fixed prefix recipe](wide-spr-certificates-20261225.md#bounded-linux-reproduction)
for one process per case and arm without Linux pinning or GNU time. The audit lists
the full argument arrays under `funded_prefix_checks`. Resolve case inputs
from the extraction root and output paths from scratch. Apply the modified
tree only to LG0. The two LG controls fund 1.6 million placements each,
above the 960,000-placement gate.

A separate Release driver used the [fixed input reader](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
and the production scorer on all 768 patterns. Compare `score_selected` on
the first three 320,000-move panels with `filter` after enabling LG
certificates, once without activity and once with shared activity. The
shared path first verified 1,024 open seed scores on eight workers.
Replay the last 150,000 moves with every 97th floor reopened. For each
panel use its maximum unfiltered score minus 10⁻⁵. Protect incident moves
with an open floor on the shared path and challenge the independent mask
with a zero floor. Otherwise open every 1,021st, then use exact ties every
251st and the next double toward zero every 257th, in that priority order.

Across **2,220,000** decisions including replays, 24,122 survivors matched
bitwise. All 2,195,878 drops lay strictly below their floors even after one
step toward zero. No incident move or tie was lost. The counts matched
between paths on all four passes. This checks the scorer separately from
end-to-end search dispatch.

The [previous Arm allocation concern](wide-spr-certificates-adoption-20261225.md)
involved rounding the penalty array up to 16 lanes on a worker. The
[integrated code](../../src/sequence/spr_likelihood.cpp) now reserves the
padded size. In a separate Release probe, deny the first 80,000-byte
allocation after the 15,360,000-byte hint allocation in each path on the
first 150,000 moves. Use the same threshold and tie rules as above.
On the first call, open only protected edges on the shared path. Keep
the zero floor on protected edges in independent ranking. Reopen every
97th floor for the retry. Both failures occurred on the calling thread.
The fallback and retries passed the bit and floor checks on all 600,000
decisions. Neither pass counted early LG targets. This targeted injection leaves other allocation failures untested.

## FreeRate fit limits

The six fixed-tree probes exited normally with **six incomplete fits**.
Mosaic and Skew contain gaps. Both DNA and protein inputs have one
distinct pattern per site, 1,536 for DNA and 768 for AA.
DNA reached 112 evaluations and AA reached 18 in every case. All fitted
models and scores matched the handoff. Fresh BEAGLE evaluation differed
by at most 9.32 × 10⁻¹⁰. The four positive-transfer replays matched the
prior stdout exactly across 70 trials and four verification charges.

**Two cases failed the independent 10⁻⁷ check.** The table shows the signed
difference between uncompressed pruning and the fitted score in nats.
The last column uses the production transition matrices in the same
independent pruning loop. All 216,142 distinct case and time combinations
gave byte-identical matrices on the reconstructed and current builds.

| Start | Uniformization | Stable eigensystem | Public matrices |
| --- | ---: | ---: | ---: |
| Mosaic DNA | +3.166e-08 | +3.166e-08 | -6.519e-09 |
| Skew DNA | -1.863e-09 | -1.863e-09 | -1.118e-08 |
| X1-B DNA | -2.794e-09 | -9.313e-10 | -9.313e-10 |
| Mosaic AA | -1.531e-06 | -1.539e-06 | 0 |
| Skew AA | -1.205e-06 | -1.213e-06 | +4.657e-09 |
| X1-A AA | -2.142e-08 | -2.235e-08 | +9.313e-10 |

Uniformization and the stable eigensystem agreed within 7.46 × 10⁻⁹.
The two AA discrepancies persist from the earlier
[fit investigation](fitted-model-work-adoption-20261225.md#local-evidence).
Using the public matrices brought all six differences below 1.12 × 10⁻⁸.
This isolates sensitivity to matrix construction without assigning a cause
to the new SPR paths. Direct exponentiation of the eigenvalues was more
sensitive to cancellation. It gave differences of +1.36 × 10⁻⁶ on Mosaic AA
and +8.01 × 10⁻⁷ on Skew AA. Both additional numerical scripts exited 1. Their
per-case results and the initial failures are retained in `independent_pruning`.

For reproduction use each fitted Q, stationary frequencies, rates and
weights. Evaluate each site and category on the original tree, treating
gaps as all states. Normalize each conditional vector by its maximum and
accumulate log scales with compensation. Sum category likelihoods in log
space and use `math.fsum` across sites. For uniformization use μ = max(−Qᵢᵢ)
and terms 0 through 24 of the Poisson series for I + Q/μ. All μt were
below one. For the stable eigensystem use NumPy `eigh` on the reversible
symmetric transform of Q and reconstruct I plus the transform of
`expm1(tλ)`. Compare against direct exponentiation and against
`Substitution::transition` at every distinct edge length times rate.

The first harness assertion caught −5.55 × 10⁻¹⁷ on the unused root
identity. Assigning the exact identity at the root preserved all real
edge checks without clipping. Initial ordinary log summation also missed
the tolerance on X1-B DNA by giving an absolute difference up to
1.66 × 10⁻⁷. Compensated summation reduced it below 5 × 10⁻⁹. Both
summations failed on Mosaic and Skew AA. The tolerance stayed fixed.

## Wall limits and η

The ten seed-η checks on the build and installed executables matched the
handoff on the selected fields and wall records excluding elapsed time.
All ten returned feasible exit 6 after 200 evaluations, with 74 warnings
in total. The four installed Mosaic DNA runs below were also partial
(exit 6). None of the **20** budgeted CLI checks including the six
prefixes were missing, failed or externally timed out. Each large run
reported 1,005 warnings, including 1,000 strict complete-detection notices.

| Internal limit s | Evaluations | Search s | Process s | Verified η | Stop |
| ---: | ---: | ---: | ---: | ---: | --- |
| 300 | 200 | 18.161 | 124.251 | 0.043887 | max-evaluations |
| 4.5 | 1 | 4.605 | 18.611 | 0.000000 | max-wall-seconds |
| 4.5 | 8 | 4.907 | 13.659 | 0.000000 | max-wall-seconds |
| 4.5 | 9 | 4.711 | 13.942 | 0.000000 | max-wall-seconds |

The 300 s run matched the prior tree, scores, ledger charges, trace and
counters. At 4.5 s the first run stopped during the boundary phase. The
repeats reached the handoff and tested positive η without a completed
verification. All three retained the same η = 0 tree and score as
the 13-evaluation run on 25 December. Work and trace differed. The
largest search overshoot was 0.407 s. Final verification and reporting
extend process time beyond the search allowance. No run establishes
convergence.

## Installed five-method regression

The [comparison](../five_method_comparison.md) ran at 16:09:59.745–16:14:06.926 JST
in 247.181 s. The verifier took 43.034 s. Each method finished
112/112 before the external 60 s deadline. Missing, unavailable, failed,
partial, late, timeout, censored, resource fallback, output error, cache
error, imported and reused counts were all 0/560. No timed handoff ran.
All 20 families contribute equally. These JC fits with 6–20 genes do not
exercise the large FreeRate paths.

The verifier checked 13,440 inventoried files across 560 runs, 560 peak RSS
records, 560 command contracts, 224 GeneRax model and rate configurations,
336 aioi schema, budget and trace records, 1,120 rooted and unrooted RF
distances and five family means. Each of the 336 aioi objectives equaled the sum of its score terms.
Standard output matched the saved run in every case. Models, ordered
traces and evaluation counts matched the handoff. Pairing
by dataset and method reproduced the prior inventory, tree and cache-entry
digests from the old rows. All 22 nonresource fields agreed on every pair.
The audit retains the other seven fields, including actual resource use
and execution keys.

There were 5,626 aioi warning occurrences across 28 messages and
224 GeneRax notices about running without MPI. η reached its upper bound
on 10/112 DTLX fits, eight from the DTLX regime and two from MSC. Load
ranged from 19.02 to 58.03 with median 33.10, compared with
6.59 previously. Mean wall time increased 20.1–27.6% for aioi and
39.3–40.3% for unchanged GeneRax. Mean CPU time also rose, by 11.0–12.3%
and 24.6–25.0% respectively. All aioi fits stopped for lack of an improving
tested move. The longest process took 5.757 s. The higher load and the
slowdown in both engines limit attribution to any specific change.

| SHA-256 | Digest |
| --- | --- |
| Frozen suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Installed aioi | `2097d52c57ba3d6fce53f16f82b007935bbb349119bbe0c6c1c578cd40aff469` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| New protocol | `fd15dbede11cd94fe7dd2bf7f277cf5ba74c0c9ab402ea3885ba0160bf0b5d55` |

The suite, input inventories, truth hashes, host identity, toolchain,
runner, verifier and GeneRax binary matched the handoff. The installed
aioi and the BEAGLE CPU plugin changed hashes. The BEAGLE core library
matched. All 336 aioi execution keys changed. All 224 GeneRax keys
matched, but every fit was measured anew.
The protocol hash is the digest of the new session’s actual
`protocol.json`, which records the installed executable. All five report
copies matched the immutable session. Session ID was `20261226T161000-131c7e86`.

## Build and safety evidence

The shared Apple M2 Max has 12 cores and 64 GiB RAM. The build used
macOS 27.3.1 arm64, SDK 27.3, AppleClang 21.0.0, C++20, CMake 3.31.8
and CPU BEAGLE 4.1.0 from `615c85312953c7febffc0d79b213d060e5302412`.
Development checks used Python 3.12.16 with NumPy 2.5.4, SciPy 1.18.1,
jsonschema 4.26.0 and DendroPy 5.0.8.

| CTest selection | Passed / run | Real s |
| --- | ---: | ---: |
| Release, references off | 91/91 | 174.82 |
| Release, references on | 116/116 | 158.19 |
| Release, repeated large workspace | 1/1 | 68.22 |
| Debug, focused ASan and UBSan | 31/31 | 1354.13 |

All 239 CTest executions passed with a 1,500 s limit per case.
None failed, timed out or skipped at the CTest level. Debug
`spr_boundary` passed in 446.61 s. A separate ordered Arm
ASan/UBSan process ran both DNA and both LG regressions in 162 s.
Neither sanitizer run reported a finding.

Both complete Release suites included benchmark tests. The reference
build ran 25 oracles, including 4,280 exact X1 checks. A Linux-only GNU
time subtest skipped on macOS. Both Release suites emitted CMP0054
warnings in the version and unknown MSC contracts. The installed version
contract repeated the warning. The three builds and the reconstructed
CLI build each emitted 100 compiler warnings, including 51 signedness
conversions and 23 shadowed names. All 51 core, CLI and boundary test
objects matched between Release builds.

The native and reference static library archive digests differed despite
identical object files. The fresh installation passed version, resources,
CLI and analysis checks.
The CLI reported 0.1.62-dev, schema 0.1.0 and spec 0.3.0. Linkage used
the BEAGLE runtime via `@rpath` and system libraries. This run did not test
an isolated compiler-free distribution, TSan, leaks, Linux or x86 dispatch.
The historical TSan inside-reuse timeout at 1,500.04 s predates worker
synchronization.

## Reproduction and provenance

1. Follow the [Release and installation recipe](main-delivery-062-20261225.md#hashes-and-reproduction)
   in fresh private scratch. Use `--parallel 4` for every build and CTest,
   `--timeout 1500` per CTest and benchmarks on. Configure separate Release
   trees with reference tests off and on. Supply the Python executable only
   for the latter and install that build to the fresh prefix. Keep Python assertions
   enabled and order the two development package directories as `dtlx-python`
   then `python`. Repeat `large_native_workspace_correctness` in Release.
2. Use the recipe's Debug configuration with `-g0 -O1`, ASan and UBSan,
   references off, both halt options enabled and the exact
   `macos_debug.filter` regex in the audit. Also use the
   [ordered Arm driver](late-lg-clades-20261226.md#focused-sanitizer-check)
   with this instrumented core. Add `high_rate_guards` and `dna_panel_reuse`
   on a separate 8,192-tip fixture using the high rates, weights and
   identical sister rows from `activated_screen` in
   [spr_boundary_tests.cpp](../../tests/unit/spr_boundary_tests.cpp).
3. Before opening the six-case archive verify SHA-256
   `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
   Reject absolute paths, traversal, duplicates, links and special entries.
   Use the Python tarfile data filter into an empty directory. All 30
   extracted hashes and the ordered digest matched the
   [Linux inventory](handoff-linux-20261225.json). The hour plan hash
   matched the previous audit. Use the argument arrays in
   `large_case_checks` for the shorter checks. Compile
   [the fit probe](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
   and [the replay](../../tests/unit/transfer_handoff_replay.cpp) separately
   with C++20, `-O3 -DNDEBUG`, the project include directory, Release
   `libaioi_core.a`, and BEAGLE linked with the build library rpath.
   Set OpenMP and OpenBLAS to one thread. Repeat the 4.5 s control twice
   with fresh output directories.
4. For the baseline reverse the three adoption patches in scratch in
   reverse order with `patch -p1 -R -F0`. BSD patch rejected one
   context-free DNA deletion. Removing the unique eight exact lines
   from the reject restored the prior scorer hash. Exclude temporary
   patch backups and rejects by hashing only the original file list.
   The reconstructed 133-file production digest matched the handoff.
   All three forward steps reproduced their recorded stages exactly.
   Build the baseline CLI in Release with testing off. Its binary digest
   differs from the historical build. The local comparison uses its
   measured outputs only.
5. Finish local checks before running the [unchanged timing and verifier commands](main-delivery-062-20261225.md#hashes-and-reproduction).
   Use byte-identical runner sources, the original two read-only cohort
   links and `fair-current-relocated-suite.json`. Use the installed CLI,
   optimized GeneRax 2.1.3, an empty cache and `--no-import`. The sandbox
   denied the CPU identity query. Local execution allowed the unchanged
   runner to query it. Record JST windows, monotonic durations and one-minute
   load every five seconds.

All 21 preserved specification files matched their SHA-256 digests.
The [audit](weekend-first-20261226.json)
records the production inventory, binaries, dependencies, suite, protocol,
verifier, individual results, warnings, counters and prior comparisons.
The original 745,727 bytes of the comparison are preserved after the new
entry. The next numerical check should examine the two AA matrix discrepancies
at the same tolerance. Separate Linux comparisons and implementation
status remain with the integrating run.
