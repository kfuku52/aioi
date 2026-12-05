# Stock LG+R4 final release allocator probe

The single registered glibc 2.28 trim cleared the instantaneous coexistence gate. The final dense CPU-AVX20-Double handle was 6. BEAGLE returned success, its workspace closed, and only the inference controller and original progress logger remained. All four allocator symbols resolved to libc.so.6.

| Measurement | Before trim | After trim |
| --- | ---: | ---: |
| VmRSS and rollup RSS | 6,061,464 KiB | 201,592 KiB |
| Rollup PSS | 6,057,205 KiB | 197,333 KiB |
| Rollup anonymous | 6,054,256 KiB | 194,384 KiB |
| GNU rusage high-water | 6,057,080 KiB | 6,057,080 KiB |
| Raw proc VmHWM | 6,061,464 KiB | 6,057,080 KiB |

The allocator call released 5,722.53 MiB of RSS, PSS and anonymous pages in 295.464 ms. It returned 1 and recorded zero minor or major faults during the call. RSS was 1,255,952 KiB after fresh sequence destruction and 1,312,216 KiB after parameter diagnostics. The intervening work incurred 357,982 minor and zero major faults in this process.

Exact search results include 81,089 charges, 39,994 roots, 39,992 NNI, two moves and no branch updates. Both NNI scan summaries, weighted objective −1322412.9725300674, fitted model, Q, accepted tree, search trace and fresh verification match the archived stock run. The scratch observer retained absolute GNU results only. It consumed 545.18 s wall and 1,269.68 s CPU with GNU peak 6,057,080 KiB. The historical observer reported 537.20 s wall, 1,259.43 s CPU and 6,306,984 KiB peak. These observations do not establish a whole-run latency or peak improvement. The peak was already reached before the trim call.

Job 134487466 preserved wrapper exit 1 after the expected application exit 6. The registered verifier reached its extra proc-status monotonicity assertion after scientific comparison and rejected an observed 4,384 KiB drop in raw VmHWM. The post-run offline verifier retains both proc readings and independently checks the GNU/rusage peak. GNU time and the call-site rusage value both retain the same high-water reading. The unchanged archive passes the registered scientific, RSS, PSS and duration checks under the separately recorded offline verification.

This one-shot result supports testing memory co-residency at finalization. It does not measure a trim before the main fit or a whole-process performance effect against a contemporary control.

[Machine-readable evidence](lg-dtlx-final-allocator-release-20261206.json.gz)
