# Product candidate for allocator release at the LG+R4 main fit

Job 134490597 completed the exact production observer. Clean comparison is held. The first explicit application memory-limit control timed out before it could observe main-fit admission. Primary placement and all four paired timing arms were omitted.

| Receipt | Observed result |
| --- | --- |
| Native correctness | 78/78 Release CTests passed. The canonical allocator probe resolved libc. The preload probe declined the interposed symbol, preserving errno, rounding and exception flags. |
| Exact production observer | 81,089 evaluations, 39,994 root candidates, 39,992 NNI, two moves and no branch changes. Completion was at the configured round limit with verified exit 6. Both native capture files matched exactly, including 276 weighted rechecks and 70,656 sites. |
| Intended handoff | The sole eligible event was inside dtlx_main. Dense handle 3 became −1 after BEAGLE_SUCCESS. The workspace was closed and there were two ordinary fit lanes. The one trim returned 1. |
| Observer memory samples | VmRSS ran from 4,334,208 KiB immediately before the trim to 233,380 KiB afterward. The separately instrumented process used 537.868 s app wall and 5,870,145,536 bytes app peak RSS. No GNU time was collected in this arm. |
| Explicit memory control | With 12 GiB app memory and a 220-charge ceiling, the run reached its 180 s app wall cap at 161 evaluations. At the last periodic record, it was still in final parameter diagnostics at 198.020 s. The 200 s supervisor returned 124. Main-fit eligibility was never observed. |
| Explicit CPU control and primary timing | The memory control stopped the controller, so the CPU control and AB-A, AB-B, BA-B and BA-A were never enrolled. |

Whole candidate and reference executables were archived before observer instrumentation. Both selected GNU CPU BEAGLE libraries matched byte-for-byte across the clean arms. The native wrapper exited 1 on its negative-control completion assertion. All 49 files in the sealed study result verified.

The product observer reproduced the early allocator handoff and retained the exact search. Whole-process measurement against a matching clean control remains pending.

[Machine-readable evidence](lg-dtlx-main-fit-allocator-crossover-20261206.json.gz) · [Earlier scratch observer](lg-dtlx-main-fit-allocator-release-20261206.md)
