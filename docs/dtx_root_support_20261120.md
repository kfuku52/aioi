# Root uncertainty in duplication, directed transfer and local discordance calls

On the same 600 simulated families used to test loss reporting, marginalising over root edges improved pooled DTLX event F1 at the prespecified 35% support threshold. D and X gained true positives and lost false positives. Directed T2 lost both true and false positives. This analysis holds each ordinary-search fitted tree topology and rates fixed. The production loss-reporting change itself leaves the ordinary D/T/X representative history unchanged.

| Event | Representative F1 | Fixed-root support F1 | Mixed-root support F1 | Mixed minus fixed, points (95% interval) | TP fixed → mixed | FP fixed → mixed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D | 78.83% | 79.32% | 80.26% | +0.94 (+0.41 to +1.53) | 1,120 → 1,122 | 287 → 257 |
| Directed T2 | 40.18% | 43.01% | 44.05% | +1.04 (−0.36 to +2.40) | 163 → 161 | 174 → 149 |
| X | 67.66% | 67.94% | 69.25% | +1.31 (+0.33 to +2.33) | 443 → 446 | 183 → 164 |

The simulations contain 1,417 observable duplications, 421 directed transfers with sampled descendants on both sides, and 678 X events. Scoring requires both daughter clades and the species branch for D, donor and recipient gene clades and species branches in the correct order for T2, and the matching source and target clades for the local X block. Family-specific rates and the unrooted topology come from ordinary DTLX search. Neither arm sees generating event labels. The first column scores the primary joint representative. The other columns apply identical per-event calling rules, changing which roots contribute to support. Each family has 256 conditional histories in total. In the mixture these are systematically allocated by reconciliation likelihood under an equal edge prior. Individually supported events may be incompatible within a single joint history. The existing experimental CLI event companion also integrates over roots but has a separate legal-history decoder. The main comparison here uses individual event calls.

![Paired event F1 contrasts with 95% intervals](validation/dtx-root-support-20261120/f1-by-event.png)

Increasing sampling depth to 1,024 with a separate seed gave mixture-minus-fixed differences of +0.41 points for D, +1.57 for T2 and +0.99 for X at 35%. Raising the threshold to 50% on the original 256 histories gave +0.70, −0.69 and +1.44 points, respectively. At 50%, T2 true positives fell from 147 to 137 while false positives fell from 113 to 87. Among the 300 undated-generator families at the primary threshold, D and X F1 rose by 1.38 and 1.96 points. Among the 300 finite-time families the differences were −0.13 and +0.40 points. The results support use of root uncertainty for individual D and X calls on this panel, with generator dependence. For T2, the F1 gain depends on the reporting threshold.

All 600 fitted states passed likelihood and allocation replay. Counts of failed, partial, missing and timed-out families were zero. One sampled reconciliation per arm and family was independently decoded from its serialized document, verifying 2,795 D, 968 T2 and 1,444 X signatures. The 95% intervals use 4,000 paired family bootstrap draws within generator and regime, one interval per endpoint. Both cohorts of 300 families are simulations. This is the same panel as the loss experiment and no threshold was fitted to its D/T/X outcomes. [Frozen design](../benchmarks/dtx_root_support_20261120/design.md) · [All metrics, uncertainty and fingerprints](validation/dtx-root-support-20261120/summary.json) · [Family-level counts and support votes](validation/dtx-root-support-20261120/families.jsonl.gz) · [Vector figure](validation/dtx-root-support-20261120/f1-by-event.pdf) · [Six-method ordinary-search context](loss_roots_20261120.md)

## Reproduction

Using the measured release build and Python environment from the loss experiment, compile the standalone probe against the same native core, then replay the verified ordinary fits and render the figure.

```sh
study=benchmarks/dtx_root_support_20261120
c++ -std=c++20 -O3 -DNDEBUG -Iinclude "$study/probe.cpp" "$build/libaioi_core.a" \
    "$build/lib/libhmsbeagle.1.dylib" -Wl,-rpath,"$build/lib" -o /tmp/aioi-dtx-root-study
python "$study/compare.py" /tmp/aioi-dtx-root-study
python "$study/figure.py"
```
