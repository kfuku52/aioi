# Full-site Linux recheck of parallel SPR

On 10,000-tip X1 inputs, the trial finished sooner in **17 of 18 measured
pairs**. Median within-pair wall time reductions were **29.6%** for original
DNA and **27.4%** for fitted DNA. The corresponding protein reductions were
**13.9%** and **11.2%**, then **14.3%** and **10.9%** on independent
allocations. All 48 executions across six tasks passed.

## Production comparison

Shirokane Linux, December 23, 2026 JST. Each `mjobs` task ran on a shared
Intel Xeon 6966P-C node with eight scheduler-bound physical cores. Build
`137034398` used GCC 13.2 and CMake Release. Base A (`runtime/plain`) was
`9faf7367`. Trial B (`runtime/probe`) applied only the production `src` and
`include` changes through `19f3c017`. Both linked the same
[driver](../../benchmarks/streamed_spr/boundary_profile.cpp) from `19f3c017`
against their respective `aioi_core`. Neither includes the snapshot's
later small-join changes.

[Original probe build](parallel-boundary-spr-20261223.md#integrated-prefix-measurements)
· [Linux commands, hashes and exits](parallel-boundary-linux-20261223.json)
· [Paired measurements](parallel-boundary-linux-20261223.csv)

Both arms used the same [inputs](spr-root-trials-20261223/inputs.sha256)
as before, with all 1,536 DNA sites (GTR+R4) or 768 AA sites (LG+R4).
Fitted starts (`snapshot-*`) replaced only the original gene tree topology
and lengths. Arguments were `DIR dna|aa 319000 8 0 1200 [START_NWK]`.
The search used a fixed root and parameters, branch fitting off and one
round at most. Each run stopped intentionally at `max-evaluations` within
the 1,200 s wall cap.

**1 initial + 19,996 NNIs + 319,000 SPRs = 338,997 charged evaluations.**
This is a fixed prefix of the unrestricted SPR neighborhood.

## Measured pairs

Each task excluded warm-up pair 0 (BA), then ran AB, BA, AB in fresh
processes. Wall and process CPU cover the search from engine start after
input and likelihood setup. RSS includes setup (GNU time `%M`, KiB to GiB).
Cells show base / trial medians or maximum peak RSS over the three pairs.
Ratios are medians of within-pair trial/base ratios. CPU seconds are
approximate, reconstructed from wall seconds × average cores.

| Task | Start | Wall s | Wall ratio | CPU s | CPU ratio | Max RSS GiB |
|---|---|---:|---:|---:|---:|---:|
| 137034399.1 | DNA original | 21.128 / 14.898 | 0.704 | 50.626 / 49.455 | 0.977 | 2.908 / 2.959 |
| 137034399.2 | AA original | 53.099 / 45.707 | 0.861 | 165.946 / 165.590 | 0.976 | 6.385 / 6.439 |
| 137034399.3 | DNA fitted | 20.549 / 14.505 | 0.726 | 50.924 / 49.804 | 0.978 | 2.905 / 2.957 |
| 137034399.4 | AA fitted | 50.233 / 46.016 | 0.888 | 167.106 / 165.444 | 0.991 | 6.385 / 6.438 |
| 137034678.1 | AA original | 50.314 / 42.739 | 0.857 | 164.110 / 162.106 | 0.992 | 6.386 / 6.439 |
| 137034678.2 | AA fitted | 50.888 / 45.338 | 0.891 | 179.597 / 179.110 | 0.997 | 6.385 / 6.438 |

Median core use rose in every task. Paired CPU time fell only 0.3–2.4%
at the median, while maximum RSS rose 52–55 MiB.

The medians include **137034399.2 pair 3** on node-78718. Wall time rose from
61.698 to 82.767 s (1.341×) despite a CPU ratio of 0.973. Average cores
fell from 2.69 to 1.95. The pair's `other` was 5.52 versus 1.98 and 2.13
in pairs 1 and 2. This measures pinned-core activity less process CPU,
divided by total process elapsed time. It cannot establish the cause.
This reversal prompted `137034678` on both AA starts with the same binaries.
All six measured repeat pairs favored the trial.

## Output agreement

The parent run checked each pair individually, including warm-ups.
Sequence and reconciliation scores, objective, evaluation counts, trace
and SHA-256 fingerprint matched exactly. Each start retained one digest
across repeats. The fingerprint includes the ordered tree and unrounded
lengths, so **unrooted RF between paired outputs was zero**. Each search
accepted one NNI and no SPR.

| Start | Sequence | Reconciliation | Objective | Owner joins, base / trial |
|---|---:|---:|---:|---:|
| DNA original | -7061043.3192898892 | -25009.226341807149 | -7086052.5456316965 | 5,517,010 / 243,155 |
| DNA fitted | -6787929.7803894654 | -24982.777978458216 | -6812912.5583679238 | 5,239,111 / 242,136 |
| AA original | -4352586.8271729816 | -25063.189816477832 | -4377650.0169894593 | 5,330,763 / 247,455 |
| AA fitted | -4190052.7022920186 | -25033.985623064265 | -4215086.687915083 | 5,413,072 / 239,358 |

Owner joins count only the original reconciliation backend. The trial
overlaps reconciliation on private workers with sequence scoring. These
prefixes measure neither a whole SPR sweep nor end-to-end inference.
RF against truth and normal ML convergence were untested.
