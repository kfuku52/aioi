# Zero-transfer ROOT profile adoption

25 December 2026 JST · snapshot 17191158 · aioi 0.1.61-dev · M4/M6

AIOI_SPEC v0.3.0 §§3.4, 6.3, 8.4–5, 12–13 · RQ-04–07, 09–10, 12, 16–18, 20

Applied the [measured patch](../../benchmarks/streamed_spr/complex_root.patch)
with `patch -p1 -F0`. The five-file diff regenerated from the untouched
snapshot matches all 23,992 bytes, SHA-256
`24f7e6a3ce56aaaedc45bdbf782f3f05c6ae2fcb9dc22530625a9db74dbf89d8`.
All 21 specification bundle hashes match.

**Local scores and evaluation counts matched.** The supplied 10,000-tip
fixtures exercised fallback. The [earlier speed measurements](complex-root-20261225.md)
do not establish a speedup on these inputs.

## Ordered comparison

Compiled [`root_eta_share.cpp`](../../benchmarks/streamed_spr/root_eta_share.cpp)
against separate snapshot and patched cores as in the earlier report.
Both self-tests passed 141 roots. All paired TSVs matched byte for byte
with eight workers, D = 0.1, T = 0, L = 0.2, initial η = 0.35 and complete
detection. The last two inputs use the balanced trees and mappings in
`check_triangular_root_profile`, lengths 0.1 and ACGTACGT at every tip.

| DNA input | Rows | Pooled | Charges | Winning edge | Plan admission in prefix |
|---|---:|---:|---:|---:|---:|
| mosaic-dna | 128 | 128 | 2,176 | 8 | 0/128 |
| 8,192 tips, 32 copies per species | 16 | 16 | 236 | 1 | 16/16 |
| 12,288 tips, reversed pair | 16 | 16 | 240 | 16 | 16/16 |

Archive SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
`pass "$DATA/mosaic-dna" dna 2400 0 .35 128` gave η 0.057184921605437034,
joint −6625657.1630412061, no grid or skips and TSV SHA-256
`dbbbdc6318ee0075dd33d9baa8de8a597297b30f7d1bf7321a7e4eb9df767c7d`.

* Probed roots 1–128, every 2,000th and the last independently.
  Each of mosaic-dna, mosaic-aa, skew-dna and skew-aa admitted
  0/138. At root 1, mosaic and skew respectively have 86 and 745 reordered
  occurrences. Their distinct mapped forks have 7,259 and 6,503 internal
  children, below the 8,192 needed to turn over the directional FIFO.
* **Fallback can persist for the lane.** Swap mappings g0 and g4096 in
  the 8,192-tip fixture. The first scalar evaluation switches to compact
  rows and calls `clear_directions()`, clearing `active_root_eta_profile`.
  At root 25 a fresh scan admits a plan while the lane that scored roots
  1, 9 and 17 stays scalar. All six tested scores agree. Re-enabling plans
  mid-scan would require checking reuse across a warm scalar cache.

## Correctness and limits

* With T = 0, compact support runs from the species LCA to the root.
  Above the LCA both operands lie in one child, so the split vanishes.
  At the LCA the split, triangular solve and residual check remain.
  Ordered raw B pairs retain their own copy-count factors, including
  virtual pairs. F uses the original term order, latent denominators
  2 or 4, scaled sum, origin weights and ascertainment.
* The two balanced fixtures admitted 137/137 and 141/141 sampled roots.
  At every 32nd prefix row starting at 1 and the later samples, 360/360
  trials matched scalar unconditional, correction and corrected values
  exactly, including repeated endpoints and near-boundary η. Downward
  rounding disabled all 30 tested plans. Another 40/40 trials matched
  scalar and uncached dense evaluation across restricted support, crown
  and uniform origins, ascertainment on and off, zero duplication and
  zero detection. All 20 impossible outcomes retained negative infinity.
* Each plan borrows one lane's backend and checked cursor until the fit
  returns. Row IDs survive allocation and the view rejects cursor edits.
  The plan gets 64 MiB less retained inside bytes. A separate scalar
  η = 0 trial can use additional memory.
  Explicit memory or CPU limits exclude these large profiles.
  Eight injected allocation failures during construction allowed exact
  retry and scalar replay. A 500-tip
  comb species tree with 16,384 genes declined with no retained entries
  and matched five scalar trials.
* With a 256-trial cap, ten mosaic roots used eight pooled and two
  scalar rows, charging 170 in both builds. A 100-trial cap for 16 rows
  and a 0.01 s deadline for 64 rows each returned exit 1, `Partial pass`
  and empty output in both. A simulated wall expiry after one funded
  result prevented consumption of the next. With a prior and hint, a cap
  of 255 declined the batch. A cap of 256 admitted eight roots and both
  scorers charged 120. The consumer rechecks expiry before publication.
  Cancellation waits for workers. Binding deadlines can change the prefix.

## Verification

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake/CTest 3.31.8, Python 3.12.16.
Use fresh build directories and local CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412` at `$BE`.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
set -- -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BEAGLE_SOURCE_DIR="$BE"
cmake -S . -B "$R" "$@" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$R" --parallel 4
ctest --test-dir "$R" --parallel 4 --output-on-failure --no-tests=error
cmake -S . -B "$A" "$@" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
cmake --build "$A" --parallel 4 --target aioi_inside_reuse_tests \
  aioi_root_stream_tests aioi_directional_root_tests
ctest --test-dir "$A" --parallel 3 --output-on-failure --no-tests=error \
  -R '^(inside_reuse|root_stream|directional_root)_correctness$'
cmake -S . -B "$X" "$@" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
ctest --test-dir "$X" --output-on-failure --no-tests=error -R '^x1_exact_reference$'
```

Release passed 86/86 in 113.57 s, including 92,506 inside checks, 10,000
move/rollback sequences and native DTLX enumeration through six leaves.
ASan and UBSan passed all three selected tests in 460.68 s with no
diagnostics. The separate X1 oracle passed 4,280 rational checks.
No CTest failed or skipped. The control, Release and sanitizer builds
reported the same 102 compiler warnings. The Release version contract
emitted the existing CMake CMP0054 developer warning.

The plan has no Apple-specific arithmetic. CMake disables FP contraction
on supported x86 builds. Verify Linux against its own control, particularly
on Arm. The parent run covers Linux, full scans, the five-method comparison
and integrated status. No new timing claim.
