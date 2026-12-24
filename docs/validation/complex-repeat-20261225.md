# X1 root profiles with repeated mapped clades

25 December 2026 JST · aioi 0.1.61-dev · snapshot `17191158` · M4/M6
AIOI_SPEC v0.3.0 §§3.4, 6.3, 8.4–8.5, 12–13 · RQ-04/05/09/10/12/16–18/20

The [replacement trial](../../benchmarks/streamed_spr/complex_repeat.patch)
cut median profile CPU time **85–87%** on the four complex prefixes.
All 256 ordered rows and 4,592 adaptive trials matched pristine source
exactly. Apply this patch alone with `patch -p1 -F0`.

## Why the first trial fell back

The [original trial](complex-root-20261225.md) underestimated turnover
of the 8,192-entry direction FIFO. It counted internal children of distinct
mapped forks. Edge 1 yielded 6,503 on skew and 7,259 on mosaic. Positive
scalar trials stored 13,008 and 14,520 directions, including leaves,
mapped hits and delayed grandchildren. Switching to scalar ancestor rows
cleared the lane's active-profile flag. Later roots stayed scalar. This
explains the reported 42–49 s parity on Shirokane 137131284.1–4.

Rebuilding reversed copies in their own order at η = 0.35 on edge 1
changed 223/745 skew and 11/86 mosaic normalized inside rows. When the
original count falls short, the extension requires the positive column
to fit both cache limits. It replays physical requests once per root for
positive η and zero, checks operand order on misses, models the 4,096-entry
zero LRU and bounds possible leaf hits using FIFO suffixes. Uncertified
plans or ambiguous zero endpoints retain scalar scoring. Existing fast
cases bypass replay. The joins, priors, budgets and selection rules stay intact.

## Local 64-edge prefixes

A is pristine, B uses `complex_root.patch` and C uses the replacement.
Use the [Release build and unmodified driver](complex-root-20261225.md#reproduction)
with archive SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.

```sh
"$R/pass" "$DIR" "$type" 900 0 "$eta" 64 > "$out.tsv"
```

[10,000 genes, 1,000 species](complex-inputs-20261225.md), eight workers,
complete detection, D = 0.1, T = 0, L = 0.2, cap 2,000,000 trials.
Use dna (GTR+R4, 1,536 sites, η = 0.35) or aa (LG+R4, 768 sites, η = 0.45).
Discard one 16-edge warm-up per arm. Run ABC then CBA in fresh processes.
Medians follow A / B / C order. Times include pool setup, lookahead and
teardown. RSS includes initial scoring. Concurrent work made wall times noisy.

| Input | Wall s | CPU s | Peak RSS MiB | Trials | Best edge |
|---|---:|---:|---:|---:|---:|
| skew-dna | 10.24 / 10.73 / 1.80 | 35.82 / 37.36 / 5.46 | 951 / 887 / 743 | 1208 | 3 |
| mosaic-dna | 18.73 / 15.99 / 2.09 | 40.35 / 40.66 / 5.15 | 886 / 944 / 772 | 1088 | 8 |
| skew-aa | 19.79 / 20.98 / 2.94 | 36.80 / 36.60 / 5.48 | 1605 / 1570 / 1603 | 1208 | 3 |
| mosaic-aa | 17.03 / 17.89 / 2.24 | 39.66 / 42.36 / 5.49 | 1621 / 1660 / 1636 | 1088 | 8 |
| large-x1-b-dna | 11.02 / 1.86 / 1.91 | 26.22 / 4.49 / 4.47 | 808 / 750 / 750 | 832 | 2 |
| large-x1-a-aa | 14.24 / 2.15 / 2.59 | 29.34 / 5.04 / 5.09 | 1610 / 1601 / 1600 | 923 | 2 |

All equal-length TSVs matched bytewise. Every row was pooled, with zero
grid samples, skips or violations. Winners fitted η = 0.049947392444899277
on skew and 0.057184921605437034 on mosaic. The higher short X1 AA wall
time did not recur over 256 edges in BCCB order. Median B / C wall was
7.73 / 7.05 s for DNA and 8.05 / 7.57 s for AA. CPU was 16.78 / 16.02
and 19.01 / 18.55 s. All eight runs matched the published X1 TSV hashes.

## Checks and limits

* On roots 1–128, every 2,000th and the last, admission rose from 0/138
  to 138/138 on both complex topologies. Both controls stayed at 138/138.
  Scalar probes matched 528/528 trials across these trees and 216/216 on
  a balanced 10k case with reversed triples at tips 31 and 9,972.
* Separate traces matched η, reconciliation, correction, prior and joint
  score by edge and trial, including 312 extra trials with a hint and
  penalties. No lane's last two η values overlapped its next two starts.
  Skew DNA at 360 trials matched eight pooled and eight scalar rows.
  Starts at 0 and 1 matched. At 100 trials or 0.01 s both builds returned
  exit 1 and no partial rows.
* Shared macOS 27.0.1 arm64, AppleClang 21, CMake 3.31.8, pinned CPU BEAGLE,
  Python 3.12.16. Release passed 86/86 including 92,561 inside checks and
  10,000 rollbacks. ASan/UBSan passed 3/3 under the original protocol.
  Install, installed resources, three 141-root self-tests and 4,280 rational
  X1 checks passed. Existing warnings included 102 on clean builds, six on
  core recompilation and a CMP0054 notice in the version test.
* All four [ordinary ML runs](complex-fit-20261225.md#ordinary-inference)
  hit 655,360 evaluations (exit 6) before any root profiles. Scores matched
  that report at its printed precision. Each run emitted 1,005 advisories,
  including 1,000 on complete detection.
* Forward and reverse patching matched all source, headers and tests.
  All 21 bundle hashes matched. Patch SHA-256
  `76e0ff139177f33c3ef4582f39fd17b224f540cc65be8d7651427820e15a3475`.

Full-scan and end-to-end gains remain unmeasured. Binding deadlines may
change completed work. Cluster tests, integration, five-method comparison
and status reporting remain separate.
