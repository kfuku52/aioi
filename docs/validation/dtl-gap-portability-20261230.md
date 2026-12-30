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

## Follow-up on the timeouts

The Linux Clang `spr_boundary` CTest reached its 4,200 s limit
after 4,200.19 s. The original executable and shared libraries
passed the saved SHA-256 inventory check. A direct rerun of the
same executable with the sanitizer checks enabled completed in
5,441 s with exit 0. The CTest result remains 4/5 with one timeout.
All five individual tests have now completed without a sanitizer
diagnostic. The boundary test ran both 120,000-move transfer panels.

Two Apple arm64 development snapshots passed the smaller checks.
Their `src/sequence/spr_likelihood.cpp` files match the indicated
commits. Other files included concurrent experiments. The rows
identify the scorer under test, not a full build of either commit.
The Mac builds used C++20, `-O1 -g1`, ASan and UBSan.

| SPR source | Stream s | DTL neighborhood s | Sequence candidates s | Boundary CTest s | Direct boundary s | Direct max RSS bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `045a3a36` | 109.22 | 35.53 | 324.45 | 4,200.14 timeout | 4,881.34 | 4,937,744,384 |
| `5b20811e` | 111.32 | 23.94 | 228.14 | 4,200.14 timeout | 5,082.47 | 5,661,229,056 |

Both Mac direct reruns passed on the same binaries as their
respective CTests. No test size or timeout was changed. SHA-256
digests for the three boundary executables follow in order.

- Linux Clang `7a03905b90f3e152b500b029c9c2fb1106722762147c84ae4ca8fbc8be1ebfe1`
- Mac views `4dd33831069e2ac352bb24da4213c81754b9839fa08f14786660c9d401221628`
- Mac intervals `c2d60770a044d71f40ee3f77e2bf6f9be5c6258d1bffcae2d18e60c11e9f20c0`

## GCC 13 sanitizer follow-up on Ubuntu arm64

The original ASan and UBSan CTest run timed out on both
`spr_stream_correctness` (1,500.14 s) and `spr_boundary` (4,200.19 s).
The direct recheck uses a separate GCC 13.3 build with `-O1 -g1`.
The sources under src, include, cmake and tests and the top-level
CMake file match `8baed440` except for `src/sequence/likelihood.cpp`
and `tests/unit/sequence_branch_tests.cpp`, which match `4737fab8`.

Running `aioi_spr_stream_tests` directly passed all 1,548,957 checks
of candidate layouts, order, deduplication, lengths and search
states in 23,049.115 s. Its SHA-256 is
`4abb892bd1da6bc53b64887d384b61dfe9ec848fe6459f2b6dca297b314b51d5`.
The direct boundary binary started at 10:52 JST on 30 December.
Its SHA-256 is
`32622eef85ffd3653914c14b16dc0243e8198765882b04c881fc6358c69de50c`.
The boundary outcome remains open at this checkpoint. Neither
direct run changes the recorded CTest timeouts.
