# Large X1 inside-row lifetime

This candidate starts from `aff12cd5` and changes only
`src/reconciliation/undated.cpp::evaluate_optimized`. For lazy inside
evaluation with positive eta, at least 511 species-tree nodes, and at least
8,191 gene-tree nodes, it drops the memo owners for the current node's
grandchildren after computing all X1 terms. Child rows remain available
for rotations at the next ancestor. Raw joins, LRU entries and directional
entries keep their independent owners. The original eta-zero child release
and proposal retention policy, memo lookup, cache admission and numerical
calculation are preserved.

Patch SHA-256 `7943561c49518c807d7f4c97762ace6a5ca4e408578de8b6307ebd54667de2a2`.

## Fixed-tree exactness and peak RSS

Shirokane job `134383900`, host node-96dc3 and physical CPUs 0–7. The GCC
13.2.0 Release probes used simulation A from the verified
`large.input.tar.gz` with SHA-256
`57136b9af76fd89b37134c95c8f7133c7c9678840a9bed4b3eb01c9b68db8dd2`.
It has 10,000 gene copies from 1,000 species. Each process created one
backend and evaluated the same rooted tree twice for an empty and a warm
cache. D=.4 and L=.2 were held fixed at T=0 and .001. Each transfer value
was crossed with eta=.2, .5 and 1, under both the standard 64-MiB / 4,096-entry
cache and a 1-MiB / 64-entry budget. The before/after arm order alternated
by cell; every cell got its own process per arm.

All 24 cold/warm rows agreed bitwise on unconditional likelihood,
ascertainment correction and resulting likelihood. All cache hit, join,
eviction, entry, byte and topology counters and solver counts in the
probe records matched. Default-inventory cold fits had 30,212 joins and
34,202 evictions. Low-inventory cold fits had 30,219 joins and 37,467
evictions.

| Transfer | Cache | Baseline → candidate process peak RSS MiB | Baseline → candidate cold evaluation wall, range s |
| --- | --- | ---: | ---: |
| 0 | Default | 212.9 → 79.4 | 0.656–0.661 → 0.602–0.606 |
| 0 | Low | 158.9 → 14.9 | 0.563–0.566 → 0.500–0.500 |
| .001 | Default | 205.4 → 77.9 | 3.225–3.227 → 3.233–3.242 |
| .001 | Low | 154.4 → 14.9 | 3.150–3.151 → 3.143–3.164 |

The isolated measurements target reconciliation process RSS. A CLI
can peak in a different phase, so these figures do not predict the full
process RSS reduction. The [machine-readable receipt](x1-memo-lifetime-20261204.json)
contains the exact outputs, per-phase wall, process RSS, probe binary
digests and hardware allocation.

## Ordinary GTR+R4 DTLX CLI searches

Shirokane job `134384943` uses the same registered simulation A tree,
mapping and DNA alignment (768 sites and 768 patterns). Each pair uses
two fresh processes and reserves the same eight physical cores across
the pair. The runtime reports one active worker during these bounded
single-threaded search paths. Both protocols run `aioi infer` with
`--datatype dna --model GTR+R4 --reconciliation DTLX --threads 8
--root-search fixed --root-support off --support-draws 0 --event-support off
--branch-optimization off --nni-batching off --topology-moves nni
--max-rounds 1 --max-wall-seconds 1000`, D=.4, T=.001 and L=.2
as start rates, and normal independent final verification. They record
one-second progress telemetry and GNU time process measurements. The
fixed protocol sets `--parameter-mode fixed --x-rate fixed:0.5
--max-evaluations 40` with explicit frequencies, exchangeabilities,
four FreeRate rates and four weights listed in the command receipt. The auto
control fits parameters with `--x-rate auto --max-evaluations 240
--sequence-seed off --root-eta-profile off`; it records the complete
boundary/main/positive-start diagnostics and does not require a positive
fitted eta. These are controlled short searches and do not establish
convergence or whole-default DTLX runtime.

The [command receipt](x1-memo-lifetime-20261204.json) lists the CLI
arguments, input and executable hashes, output state hashes, and stage
measurements. CLI runtime archive SHA-256
`534e53aeb71c466429318e4951aede2b7216c9196f8411928b4c024da967eb7b`.

| Protocol | Host | Work / NNI proposals | Baseline → candidate search wall s | Optimized inside wall s | Search sampled peak RSS MiB | Whole wall s | Process peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed eta=.5 | node-af65d | 40 / 40 | 89.349 → 87.971 | 87.647 → 86.292 | 2293.76 → 2166.89 | 114.90 → 113.45 | 2291.84 → 2165.84 |
| Fitted eta auto | node-b9efa | 240 / 0 | 66.712 → 66.418 | 21.211 → 21.089 | 2163.25 → 2163.27 | 96.73 → 96.53 | 2161.34 → 2161.33 |

Each process completed native reports, an output tree, search trace, and
independent final verification at its evaluation ceiling (exit 6,
`baseline-partial`). No accepted topology move was recorded under these
short caps. The two arms of each pair matched bitwise on serialized tree
and search trace and exactly on the full model, likelihood components,
substitution Q, work counters, DTLX initialization and final score
verification. Cache statistics also matched in each pair. The fixed
endpoint was −2787704.578075189 with an independent reconciliation
difference of 2.3283064365e−10 in both arms.

The fixed panel executed 40 optimized inside recurrence calls with eta=.5
and the large-family lazy path. The candidate reduced process peak RSS by
126.00 MiB (5.50%). The paired process wall was 1.26% lower in this single
pair, so there is no general speed estimate. The auto control reached its
180-trial eta-zero boundary cap and exhausted the remaining 60 trials in
the main stage before topology evaluation. Both arms returned fitted eta=0,
with zero trials in the independent positive-start branch. This control does
not establish performance for an auto fit that enters a positive-eta basin.

Search RSS is the maximum of one-second progress samples in the selected
search stages. Whole-process RSS is GNU time's maximum RSS. The two
measurements use different Linux reporting mechanisms and can differ by a
few MiB even in the same process. The exact fixed and auto records are in the command receipt.

## Separate diagnostic attempts

Job `134384155.1` rejected the first fixed FreeRate command with argument
exit 2 because it omitted the required rates and weights. The corrected
model supplies both. Jobs `134384232.1–2` and `134384155.2` were
cancelled after checking the support-enabled protocol. The live telemetry receipt shows the candidate reached its 40-trial
fixed-search ceiling and passed independent final verification, then
entered root support. Defaults include 256 loss-support draws and mixed
roots, which launched an all-root calculation despite `--root-support off`.
These attempts have no completed native command outputs and are outside
the matched timing table. The ordinary corrected comparisons disable this
optional diagnostic for both arms.

## Regression checks

The actual candidate macOS Release executable passed 111/111 tests with
benchmark and Python reference tests enabled. Both Linux arms passed the
`dtlx_cache_failure` focused CTest from the ordinary CLI build. The
macOS binary SHA-256 is
`0bffee941ac0f53b6435fe0e8cef74f0e00884d46afbccbdc3a767b33bcc8e6f`.

The standing comparison on December 4 JST completed all 560 fresh fits
across 112 inputs from 20 families at the shared one-worker, 60-second
ceiling. There were no reused, missing, failed, partial or timed-out fits.
All 560 scientific records matched the previous verified panel. The
independent verifier checked 560 complete inventories, process RSS and
argument records and recomputed 1,120 RF values. Differences in consumed
times and trial counts between engines are unrestricted.

| Method | Successful / planned | Normalized unrooted RF | Family-mean wall s |
| --- | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1717 |
| GeneRax DTL | 112/112 | 0.0981 | 0.1780 |
| Aioi DL | 112/112 | 0.1336 | 0.2544 |
| Aioi DTL | 112/112 | 0.1046 | 0.2311 |
| Aioi DTLX | 112/112 | 0.0866 | 0.5701 |

## Reproduction

Build the baseline at `aff12cd5` and the candidate from this change with the
same compiler, CMake Release configuration and pinned BEAGLE source.
Extract the recorded `large.input.tar.gz` into a local `data` directory and
verify the SHA-256 listed above. Compile the repository's
[fixed-tree probe](../../benchmarks/x1_memo_lifetime_probe.cpp) against each
build's `libaioi_core.a` and matching BEAGLE library. On Linux, for example:

```sh
c++ -O3 -std=c++20 -pthread -I "$AIOI_SOURCE/include" \
    "$AIOI_SOURCE/benchmarks/x1_memo_lifetime_probe.cpp" \
    "$AIOI_BUILD/libaioi_core.a" -L "$AIOI_BUILD/lib" \
    -Wl,-rpath,"$AIOI_BUILD/lib" -lhmsbeagle -ldl -o x1-memo-lifetime-probe
/usr/bin/time -v ./x1-memo-lifetime-probe .001 .5 default
```

Run every T/eta/cache combination above in a fresh process per arm with
single-worker BLAS and OpenMP settings. Compare probe stdout byte for byte.
For the CLI pairs, use the receipt's argument arrays with local executable,
input and output paths. Use a common eight-physical-core allocation within
each pair, alternating the binary order across the fixed and fitted
protocols. Retain each progress log, tree, trace, report and GNU time record.
Refresh the standing suite with the actual candidate executable and audit
it with `benchmarks/generax/fair_compare_verify.py`.
