# Explicit initialization of the DTL SPR gap buffer

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

The [gap buffer](dtl-gap-frontier-20261230.md) is optional.
On Ubuntu 24.04 arm64, Clang 18.1.3 and libstdc++ 13 rejected
the zero-argument `emplace` in source snapshot `76cbb13e`.
The template checks default construction of the nested aggregate.
The same build accepted `emplace(Impl::SprGap{})` in `e81ab7b2`.
The two snapshots differ by one line. The first access still creates
empty vectors, zero counters and value-initialized edit slots.
Subsequent accesses still reuse that storage.

The integrated snapshots include separate experimental changes to
the sequence scorer and the DTL stream. Only the construction fix
is assigned to this change. Both Linux builds used C++20 and
`-O1 -g1` with AddressSanitizer and UndefinedBehaviorSanitizer.
The corrected build passed the following targeted CTests with leak
and stack-use-after-return detection enabled.

| Test | Wall s |
| --- | ---: |
| spr_dtl_neighborhood | 79.24 |
| candidate_dp_correctness | 39.80 |
| spr_stream_correctness | 54.40 |
| sequence_candidate_correctness | 335.26 |

The longer Linux `spr_boundary` test was still running at this
checkpoint. The Mac Release build with reference tests passed
121/121, including `spr_boundary`, in 448.62 s. The registered
[five-method check](../five_method_comparison.md) completed 560/560
fresh fits with the same results as the decoded-input control.
No performance change is inferred from these tests.
