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

## Separate option controls and clean timing

Job 134491783 reused the sealed observer. Its real main-entry predicate reported disabled at 168.300 s with explicit 12 GiB application memory and at 70.873 s with explicit 900 s application CPU. Each run logged zero trim calls. The controller stopped the isolated test process after reading its flushed decision. This resolved the setup omission in the earlier option control.

Job 134491785 reused the exact previously sealed A/B executables and BEAGLE libraries on one fixed eight-core HC011i tuple. The clean stock arm reached the same independently verified 81,089-evaluation endpoint, with 537.33 s GNU wall, 1,260.05 s process CPU and 6,312,716 KiB GNU peak RSS. Estimated competing activity was 8.00%. The candidate's preregistered preview observed 2.559–6.700 busy core equivalents across six attempts against a 1.2 ceiling. That arm and both reverse arms were omitted. The clean study has one measured arm and zero qualifying pairs, so the candidate's whole-process elapsed and maximum RSS remain unmeasured.

[Reuse and explicit-option evidence](lg-dtlx-main-fit-allocator-crossover-20261206-reuse.json.gz)
