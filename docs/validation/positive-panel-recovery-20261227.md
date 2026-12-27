# Recovering positive-rate LG+R4 placements on the late transfer prefixes

**The trial closed 108,762 additional Mosaic positions and 127,897 Skew positions at
the same 32,021,000 charges per run.** Ordinary sequence calls fell by 30,298 and
42,288. The accepted trees, ordered traces and joint scores matched the supplied
implementation. The measured bottleneck was the unconditional protection of placements
joining two zero-length edges, even with four strictly positive rates. Neither long
case failed a whole-cut scale test. The [standalone patch](../../benchmarks/streamed_spr/positive_panel_recovery.patch) leaves that test
intact. No production change is included.

## Fixed late prefixes on the shared Mac

Each row compares the supplied implementation A with trial B on the same case, model,
201 panels and 32,001,003 SPR positions. Early losses overlap dominated positions.
Open positions include ordinary midpoint survivors and are distinct from calls to the
full sequence evaluator.

| Metric | Mosaic A | Mosaic B | Skew A | Skew B |
| --- | ---: | ---: | ---: | ---: |
| Zero stem and zero target | 114,716 | 114,716 | 136,323 | 136,323 |
| Such pairs still open | 114,716 | 5,954 | 136,323 | 8,426 |
| Early LG targets | 27,269,002 | 27,346,850 | 29,052,980 | 29,137,806 |
| Dominated | 31,886,282 | 31,995,044 | 31,864,651 | 31,992,548 |
| All open | 114,721 | 5,959 | 136,352 | 8,455 |
| Nonfinite midpoints | 30,300 | 2 | 42,289 | 1 |
| Sequence calls | 30,342 | 44 | 42,354 | 66 |
| BEAGLE matrices | 260,153 | 259,996 | 260,212 | 260,004 |
| BEAGLE partials | 809,064 | 130,778 | 1,163,078 | 131,504 |
| Midpoint s | 772.34 | 274.06 | 714.36 | 290.17 |
| Sequence s | 358.25 | 20.71 | 529.13 | 21.53 |
| Process CPU s | 1,422.70 | 796.51 | 1,374.90 | 613.83 |
| Wall s | 1,347.68 | 469.65 | 1,400.36 | 484.67 |
| Peak GiB | 7.05 | 11.59 | 6.93 | 4.21 |

A kept all double identities plus just five other Mosaic positions and 29 other Skew
positions. All nonfinite midpoints were double identities. Their reduction exactly
accounts for the change in sequence calls. Finite losses also avoid work inside the
midpoint kernel. Open work fell 94.81% and 93.80%, sequence calls 99.85% and 99.84%.
Both new open counts are below even the former historical counts. This is a count
comparison across versions. Only the local A/B runs have a position-by-position audit.

**All concurrent timings are preliminary.** One instrumented pair per long case, Skew
AB and Mosaic BA by start order, overlapped other runs, builds or tests on the busy
Mac. Peak is RSS.

All 64,002,006 ordered endpoint pairs and original floor bits matched across arms. No
A rejection reopened. The 5,959 and 8,455 common survivors matched by bits. Every
changed decision was a double identity. A fresh ordinary scorer reproduced the open
midpoint by bits on every change, including negative infinity. Every changed score
remained strictly below its finite floor even after advancing one double toward
positive infinity. Previously rejected positions were compared by status, without
individual rescoring.

| Changed decision | Mosaic | Skew |
| --- | ---: | ---: |
| Exact mask contradiction | 30,298 | 42,288 |
| Finite, measured internal stem | 59,650 | 59,641 |
| Finite, tip stem with isolated target | 18,814 | 25,968 |
| Ordinary midpoint matches | 108,762 / 108,762 | 127,897 / 127,897 |
| Minimum finite loss in nats | 23.36078910 | 3.56545852 |
| Zero-based SPR position at minimum | 8,554,488 | 23,800,073 |

A separate ordinary BEAGLE audit returned exact negative infinity on **all 72,586 new
contradictions**. For the closest finite change per cut in each of two ranges, it
confirmed 93/93 Mosaic and 99/99 Skew losses. Minimum BEAGLE gaps were 23.3607890978
and 3.5654585180 nats.

The bounded conflict test also missed real contradictions safely. In Mosaic the two
orders of `g09635` and `g09637` first disagree at zero-based column 167. In Skew
`g01458` and `g02261` first disagree at 71. All three passed through to ordinary
rescoring. Neither arm reused any scale blocks on the long prefixes.

## Separating the historical comparison from this trial

In the [integrated Linux report](weekend-integrated-linux-20261227.md) and
[receipt](weekend-integrated-linux-20261227.json), `wrap/overall` charged 32,021,000
evaluations per arm. Of 32,001,003 SPR positions the former and integrated versions
left 15,720 and 114,721 open on Mosaic, 22,601 and 136,352 on Skew. The differences
are +99,001 and +113,751. The supplied follow-up archive audit reports +14,585 and
+19,718 sequence calls, CPU BEAGLE and zero native preparation. The checked-in summary
gives sequence **seconds** but omits those call counts. It confirms no branch updates.

Here **A** means the supplied current screen and **B** adds only this trial. The
measured backend was BEAGLE 4.1.0 pre-release CPU-Double on arm64, with positive
BEAGLE partial and matrix counts and zero native matrices, partials and
`native_prepare` calls. The panel midpoint kernel is aioi code. The ordinary
whole-candidate rechecks here use BEAGLE. There is no equivalent native fixed-rate
pair in this evidence.

## What failed and what can be proved

A positive rate still gives the identity matrix on a branch of length zero. Mosaic has
1,173 such edges and Skew has 1,301. In `protect_floors`, A protects every placement
that keeps a zero stem and bisects a zero target. The usual lower bound relies on at
least one positive edge. Even on a compatible alignment that leaves the midpoint
exposed to underflow. An incompatible observation can instead make the likelihood
exactly zero. At readout an unproved nonfinite midpoint goes back through
`seq.evaluate`. In these fixed searches that means CPU-double BEAGLE.

B keeps the original no-argument screen and enables the additional tests only for a
fixed incumbent comparison with no refit, retained ranking or replay. All four rates
must be positive. Admission still requires the existing wide transfer guard, including
the actual full and half projection tests, eight workers, round-to-nearest, gradual
underflow, positive weights and frequencies, no CPU or explicit memory limit, safe
fused sister and path slack below 0.5. An obligatory floor stays open. The optional
two-index table costs 319,984 bytes at 19,999 nodes with 64-bit IDs. If allocation
fails the original screen continues. B leaves the exact-zero class path, the original
scale cache policy and the BEAGLE adapter unchanged.

### Exact contradiction

Postorder saves one descendant observation reachable solely through zero edges, or the
root sentinel. Reverse postorder finds the top of each zero component. Suppression
adds two nonnegative lengths. It preserves zero paths between remaining tips, and the
original sibling is excluded as a target. For distinct components a witness below the
cut and a witness in the target component remain on opposite sides of the new join.
Both identity arms require the same state at the join. Disjoint masks on even one
positive-weight pattern prove zero probability in **every** category. This justifies
dropping an impossible placement against a finite floor independently of the
floating-point ceiling. A gap or overlapping ambiguity cannot prove a conflict.
Inspection stops after 64 patterns to bound extra work. A missed contradiction stays
open.

### Finite placements

Use the [existing peak product and path
argument](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection) and [stored
stem error bound](zero-class-recovery-20261227.md#error-allowance). For each pattern
let W be the weighted residual likelihood times the stem peak within each rate, summed
over rates. P bounds the unscaled product of the stem, off-path siblings and target
inside peaks. With `zero_classes == 0`, use `scale.peak`, never
`guarded_peak`. Require W > 2^-190 P per site for finite losses.

* Without a zero-linked cut tip, require min * 1e27 >= max over states
  in every class and pattern. Retention >= 2^-90 leaves over 2^-281 P
  after exp(-0.5) reversal.
* Tip on isolated internal identity. Require positive target children,
  sister and incoming parent edge (unit outside at root). Each supplies
  2^-40 of peak at any allowed state by entry and row bounds 1e-12 and
  1.000001. Frequency costs 17 bits. Boundary classes below 2^-960 cost
  under 2^-727 P each before row sums since nonzero rows peak above 2^-233.
  Over 2^-369 P survives. Tip peak one tightens only the error estimate.
  Two factors cost at most 2^466. Allowing 2^593, 2^30 operations losing
  2^-1074 and eightfold propagation cost at most 2^-448 P.

Floors, ties, order, charges and deadline polls remain.

Short calls fell from 1,975 to 40 and 771 to 54. Zero kept 62 with identical
SPR work. CPU rose in 6/6 pairs (medians 1.44%, 1.81%). Recheck CPU and RSS before adoption.

28 verified partials (exit 6), 1,005 matching warnings each.
No failures, omissions or timeouts. Native A/B each passed 86/86
(100 build warnings each). B passed focused Release and ASan/UBSan.

## Reproduction

Use the supplied 0.1.65-dev copy labelled `bedaff30` (production label `70622e07`).

Use CMake and CTest 3.31.8 from the provided toolchain. The pinned BEAGLE source is
`615c85312953c7febffc0d79b213d060e5302412`. CMake verified the source hashes including
the MIT license and C header. Both Release builds used AppleClang 21.0.0.21000503,
macOS arm64, SDK 27.3, C++20, `-O3 -DNDEBUG` and the ordered Apple projection path.
The adapter requests CPU double, manual log scaling, no internal threading and
synchronous execution. All builds and runs used private scratch on a busy shared Mac
without affinity or reserved cores.

```sh
# Patch B only.
(cd "$S" && patch -p1 -F0 < "$PATCH")

"$C/cmake" -S "$S" -B "$OUT" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$C/cmake" --build "$OUT" --parallel 3
# The separate focused run is for B. Run the full suite on both.
"$C/ctest" --test-dir "$OUT" -R '^spr_boundary$' --output-on-failure
"$C/ctest" --test-dir "$OUT" --output-on-failure
```

| File | SHA-256 |
| --- | --- |
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `deep-return.tar.gz` | `4009ae3daef0806e86a530a2d43d7d09bab85e70a6adb1c57eff9c422f8184d8` |
| `deep-return.json` | `c22ba6216aff8bf64ad2187b0845cdc4b31103b444c88b9aa681c979a47db16a` |

Use new private directories per archive. Check every member before extraction,
allowing only relative regular files and directories resolving under that destination
with no parent traversal. The unpacked totals were 30 members and 73,603,606 bytes for
inputs, eight and 2,042,001 bytes for deep returns. Both were below the 2 GiB guard.
Extraction used Python's tar data filter. The fitted rates, weights and D/T/L were
checked against the AA entries of the return JSON.

The [checked-in receipt](weekend-integrated-linux-20261227.json) has SHA-256
`0c7371206860fc4daa6613201a9a191bdd08c0325fdcbd3da15c6097ce1afabb`. To repeat the
runs, read `runs[group].finished[key].first_commands.B` as an argument list. Use the
following settings, replacing the binary and output locations per launch. Absolute
input paths select the matching case under the two extracted roots. The gene tree and
D/T/L JSON for deep are under `deep-return`. Use the same D/T/L on Zero with
`inputs/<case>/start.nwk`. Species tree, alignment and mapping always come from
`inputs/<case>`. Keep the recipe's full-precision decimal rates and weights.

| Work | Group | Key with case `mosaic-aa` or `skew-aa` | Evaluation limit | Wall s |
| --- | --- | --- | ---: | ---: |
| Long | `wrap/overall` | `<case>-deep-32021000` | 32,021,000 | 5,100 |
| Short | Same | Same, change only the evaluation cap | 2,581,000 Mosaic or 1,139,997 Skew | 5,100 |
| Zero | `zcheck/zero27` | `<case>-zero-1139997` | 1,139,997 | 3,600 |

Fixed DTLX, T > 0, eta 0. Zero uses Mosaic's zero-rate fit for both.
