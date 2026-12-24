# Linux ML results for the FreeRate scale step

25 December 2026, 06:23:19 JST · aioi 0.1.61-dev · production `07568a43` · main through `f9221473`

M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**27/27 ordinary searches finished.** On both 10,000-tip inputs,
the default search reproduced the original scores, trees, traces and work.
The [experimental step](freerate-scale-option-20261224.md) raised joint
log likelihood on both. Unrooted RF to truth improved from **16 to 14**
on LG and worsened from **4 to 6** on GTR. Both real-data fits kept
the same tree and scores. The evidence supports keeping the step opt-in.

The [December 24 snapshot](interval-linux-20261224.md) recorded 15/19
ordinary finishes. All four running LG jobs finished, bringing that cohort
to **19/19**. Array `137114867` added **8/8**. Pending, missing, failed,
partial, timed out and budget-limited counts were each **0/27**.
The earlier **306/306** specialist processes in 53 tasks count separately.

## Time and work

Each row sums one full run per input for the indicated arm. X1 covers
the two generated families. The full sum adds both OG inputs. Wall
includes overlapping process times on shared nodes. The original ID
is a CLI SHA-256 prefix. Integrated and final IDs are production commits.

| Arm | X1 wall s (2) | X1 CPU s (2) | All wall s (4) | All CPU s (4) | All evaluations (4) |
|---|---:|---:|---:|---:|---:|
| Original `744258438b93` | 57,163.47 | 248,976.75 | 59,514.21 | 256,939.74 | 5,293,144,054 |
| Integrated `6d795836` | 34,738.70 | 155,476.71 | 37,465.76 | 164,881.44 | 5,293,144,054 |
| Final off `07568a43` | 33,358.85 | 152,675.06 | 36,300.89 | 162,515.92 | 5,293,144,054 |
| Final on `07568a43` | 29,252.89 | 131,435.73 | 31,452.76 | 139,487.65 | 4,495,391,050 |

**Same algorithm, original to final off.** For X1 LG, wall and CPU fell
39.33% and 36.72%. For X1 GTR they fell 53.60% and 49.34%.
Across all four inputs the observed reductions were 39.00% and 36.75%.
Inclusive SPR midpoint time went from 42,681.65 to 25,498.81 s on LG and
7,284.81 to 2,631.97 s on GTR. Phase timers overlap. These runs span
several changes and different loads. They cannot isolate a causal speedup.

**Different optimizer, final off to on.** X1 LG used 398,632,451 fewer
evaluations, 8.09% less wall and 7.15% less CPU. X1 GTR used 399,120,988
fewer evaluations, 40.84% less wall and 59.98% less CPU. Both made more
branch updates. The four-input sums fell 13.36% for wall and 14.17% for
CPU. The search paths and work changed under equal ceilings.

**Node assignments.** In `137114867`, odd tasks explicitly enabled
`--freerate-scale-step` and even tasks disabled it. Tasks .1 and .2
ran on distinct Xeons, as did .7 and .8. Tasks .3 and .4 ran concurrently
on the same Xeon with separate eight-core allocations. OG DNA took 944.04 s
on Intel (.5, on) and 1,713.52 s on AMD (.6, off). OG LG took 27.31 s
longer with the step enabled. Neither OG comparison supports a speedup claim.

The [earlier same-node checks](interval-linux-20261224.md#same-node-502-tip-confirmation)
in `137098261` compared original CLI `744258438b93` with `6d795836`.
Each task ran two serial pairs on one Xeon, AB then BA for DNA and BA
then AB for LG. Integrated wall was lower in 2/2 DNA and 1/2 LG pairs.
All eight runs belong to the 306. None tested `07568a43`.

## Fitted states

X1 A LG and X1 B GTR each have 10,000 genes in 1,000 species, with
768/768 and 1,536/1,536 sites/distinct patterns respectively.
[Triphyophyllum OG0000042](r4-fit-scaling-20261214.md#reproduction-and-interpretation)
uses the floored starts, 502 genes in 24 species, 1,503/1,500 for DNA
and 501/501 for protein. DNA uses GTR+R4 and protein uses LG+R4.

S is log sequence likelihood, R is log summed DTLX reconciliation with
conditioning and J = S + R with zero prior. Values below are rounded.
Robinson–Foulds distance (RF) counts the symmetric difference of
unrooted splits. For both arms, `ref_job` is the earliest baseline
for that input. Its self-distance is zero. OG has no known truth.
Its RF measures agreement with the baseline.

| Input and arm | Runs | S | R | J | RF truth | RF to ref | Reference job |
|---|---:|---:|---:|---:|---:|---:|---|
| X1 LG off | 4/4 | −4184356.025197 | −24075.155192 | −4208431.180388 | 16 | 0 | 137091579.1 |
| X1 LG on | 2/2 | −4174482.542869 | −24075.155192 | −4198557.698061 | 14 | 2 | 137091579.1 |
| X1 GTR off | 5/5 | −6623093.918284 | −24065.002009 | −6647158.920293 | 4 | 0 | 137080598.1 |
| X1 GTR on | 2/2 | −6600104.557299 | −24065.524105 | −6624170.081404 | 6 | 2 | 137080598.1 |
| OG DNA off | 5/5 | −151972.821860 | −2266.113735 | −154238.935595 | — | 0 | 137090044.1 |
| OG DNA on | 2/2 | −151972.821860 | −2266.113735 | −154238.935595 | — | 0 | 137090044.1 |
| OG LG off | 5/5 | −77963.392872 | −2275.689225 | −80239.082097 | — | 0 | 137090044.2 |
| OG LG on | 2/2 | −77963.392872 | −2275.689225 | −80239.082097 | — | 0 | 137090044.2 |

Within each of the eight groups, scores, rates, weights, DTLX parameters,
tree and trace hashes, work and stops matched exactly. The 19 off runs
include all four originals and their integrated and final matches.
The eight on runs pair four [patched trials](freerate-scale-20261224.md)
on `4d5dec01` with four exact reproductions by the final CLI.
In `137096425`, .1 was plain GTR and .2–.5 used the trial.
Only GTR had a plain control in that array. The LG comparison used
`137094762.1` on a different node. The production option defaults to off.

The step adjusts the fast class, its weight and branch scale together
after a joint refit. All four rate classes remain.

| Input | Fast rate off → on | Weight off → on | Rounds off → on | Accepts off → on | Branch updates off → on |
|---|---:|---:|---:|---:|---:|
| X1 LG | 28.947515 → 2.098825 | 0.01691687 → 0.24192038 | 22 → 21 | 18 → 17 | 630,985 → 750,522 |
| X1 GTR | 5197.982428 → 2.012934 | 0.00008824 → 0.27760819 | 17 → 17 | 13 → 11 | 160,504 → 234,815 |
| OG DNA | 2.215426 unchanged | 0.23484312 unchanged | 141 → 141 | 133 → 133 | 153,498 → 153,498 |
| OG LG | 2.335187 unchanged | 0.15349150 unchanged | 101 → 101 | 96 → 96 | 104,030 → 104,030 |

* X1 LG gained **9,873.482328** in J, almost entirely from S
  (ΔR ≈ −3.64 × 10⁻¹²). X1 GTR gained **22,988.838889** in J
  (ΔS +22,989.360985, ΔR −0.522096). Both X1 fits ended with
  transfer and loss at zero. Fitted η was about 0.546 on LG and 0.495
  on GTR in both arms.
* The [independent GTR crosscheck](freerate-scale-crosscheck-20261224.md)
  recovered the gain within 10⁻⁷. Applying the trial model and matching
  total length on the baseline tree left a gap of 1.248517. Two branch
  sweeps per topology reduced it to 0.389878. Residual length error is
  possible. Neither global optimality nor a general accuracy gain follows.
* OG retained both fitted mixtures. Transfer was 0.5521 for DNA and
  0.5939 for LG, with loss at 20 in both. Fitted η was zero for DNA
  and 0.9842 for LG. Enabling the step changed traces and added 255 DNA
  and 180 LG evaluations. These results give no basis for a new rate cap.

## Ordinary process measurements

Each row uses the corresponding fit above. F means
`free-rate-small-continuous-gain` (25/27) and N means
`no-improving-tested-move` (2/27). RSS is process maximum in GiB
(1,048,576 KiB). The first four X1 LG rows close the prior snapshot.
Its 7.164–7.216 GiB readings for the three later builds covered only
the earlier search stage. Across all six 10,000-tip LG runs, final
peaks ranged from **14.996 to 15.065 GiB**.

| Input | Job | Build and arm | Wall s | CPU s | Max RSS GiB | Evaluations | Stop |
|---|---|---|---:|---:|---:|---:|---|
| X1 LG | 137091579.1 | Original off | 47899.02 | 210400.20 | 14.996 | 2,816,357,933 | F |
| X1 LG | 137094762.1 | LG screen off | 29641.40 | 135919.22 | 15.051 | 2,816,357,933 | F |
| X1 LG | 137096425.3 | Trial on | 26707.42 | 120840.93 | 15.051 | 2,417,725,482 | F |
| X1 LG | 137096722.4 | Integrated off | 29743.25 | 134109.37 | 15.025 | 2,816,357,933 | F |
| X1 LG | 137114867.1 | Final on | 26709.77 | 123615.02 | 15.065 | 2,417,725,482 | F |
| X1 LG | 137114867.2 | Final off | 29060.24 | 133133.36 | 15.009 | 2,816,357,933 | F |
| X1 GTR | 137080598.1 | Original off | 9264.45 | 38576.55 | 11.521 | 2,415,356,086 | F |
| X1 GTR | 137091581.1 | Intervals off | 6140.88 | 20038.86 | 11.489 | 2,415,356,086 | F |
| X1 GTR | 137096425.1 | Trial off | 4562.77 | 19918.05 | 11.508 | 2,415,356,086 | F |
| X1 GTR | 137096425.2 | Trial on | 2491.57 | 7664.72 | 11.154 | 2,016,235,098 | N |
| X1 GTR | 137096722.3 | Integrated off | 4995.45 | 21367.34 | 11.547 | 2,415,356,086 | F |
| X1 GTR | 137114867.3 | Final on | 2543.12 | 7820.71 | 11.147 | 2,016,235,098 | N |
| X1 GTR | 137114867.4 | Final off | 4298.61 | 19541.70 | 11.492 | 2,415,356,086 | F |
| OG DNA | 137090044.1 | Original off | 1043.70 | 2960.72 | 0.895 | 31,647,264 | F |
| OG DNA | 137091581.2 | Intervals off | 923.99 | 2859.18 | 0.895 | 31,647,264 | F |
| OG DNA | 137094762.3 | LG screen off | 931.32 | 2864.83 | 0.895 | 31,647,264 | F |
| OG DNA | 137096425.4 | Trial on | 910.72 | 2873.64 | 0.889 | 31,647,519 | F |
| OG DNA | 137096722.1 | Integrated off | 1431.00 | 4409.83 | 0.899 | 31,647,264 | F |
| OG DNA | 137114867.5 | Final on | 944.04 | 2888.40 | 0.897 | 31,647,519 | F |
| OG DNA | 137114867.6 | Final off | 1713.52 | 4901.50 | 0.901 | 31,647,264 | F |
| OG LG | 137090044.2 | Original off | 1307.04 | 5002.27 | 1.286 | 29,782,771 | F |
| OG LG | 137091581.3 | Intervals off | 1294.88 | 5096.53 | 1.284 | 29,782,771 | F |
| OG LG | 137094762.2 | LG screen off | 1250.33 | 5059.48 | 1.284 | 29,782,771 | F |
| OG LG | 137096425.5 | Trial on | 1377.29 | 5322.92 | 1.284 | 29,782,951 | F |
| OG LG | 137096722.2 | Integrated off | 1296.06 | 4994.90 | 1.285 | 29,782,771 | F |
| OG LG | 137114867.7 | Final on | 1255.83 | 5163.52 | 1.275 | 29,782,951 | F |
| OG LG | 137114867.8 | Final off | 1228.52 | 4939.36 | 1.283 | 29,782,771 | F |

## Audit and replay

The [exact Linux receipt](scale-step-linux-20261225.json) is 57,253 bytes.
Its SHA-256 is `429bdc8e153bf7097deb9af954fd2fc6980d3323c5cb63e59948d5f8ede05df2`.
Its `source_receipt` matches the [prior JSON](interval-linux-20261224.json).
All 15 earlier finishes agree on all 26 shared fields. Receipt checks
also covered all job identities, first references, score sums, mixture
normalization, within-arm equality and all 32 entries in `option_delta`.
Differences use on minus off. Wall reduction is 1 − on/off.

The parent audit verified command equivalence within input apart from
the executable and optional switch, input member inventories, output
member digests, model parameters, work controls and exact labels.
It recomputed unrooted RF independently with DendroPy. Repeating those
file and split checks requires the archived inputs and outputs.

1. Match `inputs_hash`, `plan_hash`, `upload_hash` and per-run program
   and archive hashes. Use the [fixture inventory](spr-root-trials-20261223/inputs.sha256)
   and [earlier replay](interval-linux-20261224.md#replay) for historical
   plans. The matrix job has a different aggregate archive and a `-probe`
   name. Its five X1 GTR input hashes agree with the later inventory.
2. Use the matching Linux C++20 CMake Release built with GCC 13.2.0 and
   [pinned CPU BEAGLE](../../dependencies.lock.json) `615c8531`. Use shared
   `mjobs.q`, eight physically bound scheduler cores, local XFS and the
   same GNU `/usr/bin/time -v`. All rows used Intel Xeon 6966P-C except
   `137096722.1` and `137114867.6` on AMD EPYC 9654.
3. In a fresh directory with `ml/`, run the receipt's `sample_cli` argv
   for X1 LG on under GNU time. For each other case replace the four
   input directory names with its `cases` key and set datatype/model
   to `dna`/`GTR+R4` or `aa`/`LG+R4`. Use the same final executable
   `508ee538754b` for off and change the last token to `off`. For older
   binaries use `examples.ordinary` in the prior receipt, omit the flag
   and set `AIOI_EXPERIMENTAL_FREERATE_SCALE=1` only for the patched on
   trial `d707175d815d`.
4. Retain the original start, DTLX ML, seed 0, eight threads, all roots,
   automatic η, unrestricted SPR with `radius4-adaptive` staging, SPR
   batching and positive-start NNI batching.
   Root support, traceback and sequence seeding stay off. No run reached
   100,000 rounds, 10¹² evaluations or 169,200 s (47 h). Compare results
   within each input and arm before interpreting timings.

## Separate December 24 release checks

The [macOS Release checks](scale-step-checks-20261224.md) passed **91/91**
native, **116/116** with references and **4/4** selected ASan/UBSan
CTests. No CTest failed or was skipped. One Linux GNU time Python
subtest skipped on macOS. Each build emitted 102 compiler warnings
and both full suites reported CMP0054 warnings.

The [five-method table](../five_method_comparison.md) for `07568a43`
covers **560/560 fresh JC DNA fits** on 112 inputs in 20 families.
GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX each completed
112/112. Family-weighted mean normalized unrooted RF was 0.1300, 0.0981,
0.1336, 0.1046 and 0.0866 respectively. Missing, unavailable, failed,
partial, timed out, late, output error, cache error, resource fallback,
imported and reused counts were each 0/560. All trees and RF values
matched the previous suite. All 336 aioi fits retained their scores
and evaluation counts.

The [protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
used cyclic order, one run per method and input, shared NJ starts, seed 0,
SPR radius five, one worker and a 60 s ceiling. GeneRax 2.1.3 used native
stops. aioi allowed 100 rounds, K = 24 and 500,000 evaluations. Consumed
time and work varied. This small JC regression left the option inactive
and provides no timing comparison at 10,000 tips.
