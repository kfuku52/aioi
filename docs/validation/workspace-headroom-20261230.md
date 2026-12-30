# Linux headroom for optional workspaces

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-08–12 and RQ-20

An unbudgeted fit can see more free host pages than its container
can allocate. Consult the kernel's membership for this process and
check visible ancestors at the standard v2 mount or v1 memory
controller. At each finite limit subtract the usage of the whole
group. A sibling can consume the parent's budget. Missing limit
files contribute no bound. A present finite limit with missing or
unusable accounting, arithmetic overflow or no remaining space
disables the optional allocation. Stay within the mount when a
cgroup namespace hides ancestors.

Use the smallest available estimate across free host pages,
visible groups and finite RLIMIT_AS headroom. The shared function
informs parallel rescue and admission to the larger LG source
bank. The explicit memory planner, existing smaller workspace and
fallback logic are unchanged. A snapshot cannot prevent a later
allocation failure. Custom mount layouts, invisible ancestors and
other unaccounted limits may still overstate headroom.

## Checks against the running kernel

Ubuntu 24.04 arm64 container on the M2 Max, Clang 18, cgroup v2.
Compile the actual memory implementation from 0c4e0b30 and
fc2e9da3 and read the optional estimate in the test process.
The values are bytes. Host supply and current usage were sampled
separately and can change between reads.

| Group limit | Address limit | Version | Host free | Group used | Available to optional workspace |
| ---: | ---: | --- | ---: | ---: | ---: |
| 134217728 | Unlimited | Before | 445214720 | 3252224 | 445214720 |
| 134217728 | Unlimited | After | 443715584 | 3235840 | 130981888 |
| 134217728 | 83886080 | After | 441659392 | 2699264 | 78028800 |
| 536870912 | Unlimited | Before | 469274624 | 1978368 | 469274624 |
| 536870912 | Unlimited | After | 476033024 | 2310144 | 476033024 |
| 536870912 | 83886080 | After | 475258880 | 2002944 | 78028800 |

The smaller container no longer reports 425 MiB of optional space
under a 128 MiB limit. A tighter address limit and host free-page
limit still win. No live v1 host was available. The workspace tests
cover nested bounds, missing, malformed and overflowing values,
exhaustion, unlimited groups and hidden parents.

Mac Release CTest passed 121/121. Shirokane GCC 13.2 passed
92/92 (137601149). The [five-method control](../five_method_comparison.md)
completed 560/560 fresh Mac fits. This is a resource decision,
with no claim of lower elapsed time.
