# Dated inference and species-substitution exposure pilot (2026-10-14)

The native dated DL/DTL/DTLX implementation and the experimental weighted
undated process are defined in [the model contract](dated_and_exposure_models.md).
This prespecified suite is a small sensitivity pilot, with one independently
sampled family per DL/DTL/DTLX/MSC regime. It does not establish general accuracy,
biological calibration, rate identifiability or production-scale performance.
All inputs and all nine methods were fixed before inference.

All **180/180** runs succeed: **0 partial, 0 failed, 0 timeout, 0 missing**.
There are **20/20** RF and root outputs for every method. Under the shared
60-second/20,000-total-trial ceilings, actual work and convergence differ.
Dates and species substitution errors affect only species inputs; each family's
alignment/NJ start is held fixed. Gene substitution branches are independent.

In this pilot, ordinary undated methods recover all unrooted trees; consequently
there is no RF improvement to establish for either new option. Dated DL with a crown point origin changes
the MSC family's unrooted tree to the species topology (RF1) and has mean RF.25;
this is a model-misspecification loss, not a benefit of true dates. The crown
point origin excludes pre-crown duplications; a stem is integrated only under
the uniform origin. A broader origin/stem sensitivity comparison is unperformed.
Dated DTL/DTLX recover all unrooted trees. Dated DTL gets16/20 roots, versus
undated DTL15/20; dated and undated X each get20/20. These paired conditions
share4 families; differences are descriptive, not independent sample counts.

The younger/older internal-age perturbations show no unrooted RF deterioration
in these four families. Younger ages change the MSC dated-DTL root from incorrect
to correct; that isolated result does not establish robustness to age errors.
Under heterogeneous species substitution speeds, weighted DTL and weighted X
change the DTLX family's root from correct to incorrect. Weighted X has19/20
correct roots versus20/20 for constant X, with no RF improvement. The chosen
branch-estimation error has no observed RF change in this pilot. Larger frozen
cohorts, heterogeneous rates/sequence lengths/sampling and joint DTL+MSC
conditions remain needed; none of these null/negative observations are removed.

Dated median command times are about1.04s (DL),1.86s (DTL),5.73s (DTLX), versus
.017/.019/.034s for ordinary undated here. Median peak RSS is17.0/18.9/25.9MiB
for dated. The time-function implementation has no inside reuse yet. These are
same-host shared-ceiling measurements for different models with unequal consumed
work, not same-work kernel benchmarks or a universal speed claim.

Independent audit passes180 exact execution keys/inventories,180 schema/caps/traces,
180 fixed-final-parameter score replays,360 DendroPy rooted/unrooted RF checks,
and180 root checks. Max joint replay difference2.27e-13; reconciliation1.78e-15.
The audit initially compared Python3.12 vs3.9 collector AST fingerprints and did
not handle null (-infinity) initial scores; the post-timing auditor now checks
the original primary interpreter and handles mathematical zero probabilities.
Timed inference, cohort, source/binary freeze and result inventories are unchanged.
The separate independent continuous ODE oracle passes96 conditions to3.13e-12;
fixed-final native replays are not substitutes for that independent calculation.

Numerical metadata: dated time samples [303, 1105], stored states [2121, 7735], active states [567, 2066]; maximum final half-step log difference 1.67e-09. Actual total evaluations range 2826–15544, all below20,000. Half-step differences are empirical, not rigorous bounds.

Frozen evidence: `benchmarks/results/dated-exposure-v1/{protocol,provenance,
families,datasets,input-sha256,results,numerical-summary,verification}.json`, full
inputs/histories/command arrays/stdout/stderr/output inventories and comparison.
Binary SHA-256 `4dbbe69b7749a2ca54cffeb39e317b84bba821ebc97e1b595901adbcbd200f6d`.
Logs `validation/dated-exposure-{generation,run,verification}.log`.
The benchmark's independent Kingman MSC sampler audit has20,000 draws:
concordant unrooted quartet fraction.7596 vs analytic.754747 (1.60 standard errors).
It verifies a zero-DTL MSC limit, not a joint DTL+MSC generator or inferred event
history accuracy. Event accuracy remains pending actual native history output.

## Complete results

Frozen metadata suite dated-exposure-pilot-v1; 4 independent families, 20 paired inputs, 180 scheduled runs. One family per regime gives descriptive results only. All nine methods run on every input. Shared ceilings: 60 seconds, at most 20,000 counted evaluations; consumed time/work differ. No history accuracy is reported without inferred histories.

| Method | Success | Partial | Failed | Timeout | Missing | RF output denominator | Mean unrooted RF | Root correct | Median seconds | Median peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dated_DL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0.25 | 10/20 | 1.04437 | 17.0234 |
| dated_DTL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 16/20 | 1.86113 | 18.8672 |
| dated_DTLX | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 20/20 | 5.72654 | 25.9062 |
| undated_DL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 15/20 | 0.0171972 | 3.48438 |
| undated_DTL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 15/20 | 0.019341 | 3.51562 |
| undated_DTLX | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 20/20 | 0.0335335 | 3.83594 |
| scaled_DL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 15/20 | 0.0184105 | 3.46875 |
| scaled_DTL | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 14/20 | 0.0214604 | 3.5625 |
| scaled_DTLX | 20 | 0 | 0 | 0 | 0 | 20/20 | 0 | 19/20 | 0.0353678 | 3.875 |

All emitted successful/partial trees are included above; timeout/failed/missing outputs have no imputed RF. Conditions share the same families and alignments, so they are not independent replicates.

| Family | Condition | Method | Status | Unrooted RF | Root correct | Seconds | Peak MiB |
|---|---|---|---|---:|---|---:|---:|
| DL | correct | dated_DL | success | 0 | True | 0.621901 | 12.3125 |
| DL | correct | dated_DTL | success | 0 | True | 1.71982 | 17.8125 |
| DL | correct | dated_DTLX | success | 0 | True | 7.67409 | 23.4688 |
| DL | correct | undated_DL | success | 0 | True | 0.0124973 | 3.42188 |
| DL | correct | undated_DTL | success | 0 | True | 0.0140865 | 3.39062 |
| DL | correct | undated_DTLX | success | 0 | True | 0.0269036 | 3.76562 |
| DL | correct | scaled_DL | success | 0 | True | 0.0168785 | 3.40625 |
| DL | correct | scaled_DTL | success | 0 | True | 0.0203301 | 3.5 |
| DL | correct | scaled_DTLX | success | 0 | True | 0.0324564 | 3.875 |
| DL | young_dates | dated_DL | success | 0 | True | 0.606042 | 13.8438 |
| DL | young_dates | dated_DTL | success | 0 | True | 1.17053 | 15.3281 |
| DL | young_dates | dated_DTLX | success | 0 | True | 5.4354 | 21.3906 |
| DL | young_dates | undated_DL | success | 0 | True | 0.0134674 | 3.42188 |
| DL | young_dates | undated_DTL | success | 0 | True | 0.0154109 | 3.48438 |
| DL | young_dates | undated_DTLX | success | 0 | True | 0.0285244 | 3.96875 |
| DL | young_dates | scaled_DL | success | 0 | True | 0.0125793 | 3.42188 |
| DL | young_dates | scaled_DTL | success | 0 | True | 0.0150532 | 3.5 |
| DL | young_dates | scaled_DTLX | success | 0 | True | 0.027991 | 3.89062 |
| DL | old_dates | dated_DL | success | 0 | True | 0.615264 | 11.1719 |
| DL | old_dates | dated_DTL | success | 0 | True | 1.48549 | 16.5469 |
| DL | old_dates | dated_DTLX | success | 0 | True | 7.11253 | 26.8906 |
| DL | old_dates | undated_DL | success | 0 | True | 0.0129922 | 3.3125 |
| DL | old_dates | undated_DTL | success | 0 | True | 0.015891 | 3.42188 |
| DL | old_dates | undated_DTLX | success | 0 | True | 0.0285471 | 3.84375 |
| DL | old_dates | scaled_DL | success | 0 | True | 0.0121642 | 3.32812 |
| DL | old_dates | scaled_DTL | success | 0 | True | 0.0144496 | 3.46875 |
| DL | old_dates | scaled_DTLX | success | 0 | True | 0.0279472 | 3.875 |
| DL | species_speed_heterogeneity | dated_DL | success | 0 | True | 0.618326 | 13.8594 |
| DL | species_speed_heterogeneity | dated_DTL | success | 0 | True | 1.5228 | 15.7344 |
| DL | species_speed_heterogeneity | dated_DTLX | success | 0 | True | 7.44904 | 24.125 |
| DL | species_speed_heterogeneity | undated_DL | success | 0 | True | 0.0137151 | 3.42188 |
| DL | species_speed_heterogeneity | undated_DTL | success | 0 | True | 0.0157258 | 3.5 |
| DL | species_speed_heterogeneity | undated_DTLX | success | 0 | True | 0.0277849 | 3.82812 |
| DL | species_speed_heterogeneity | scaled_DL | success | 0 | True | 0.0118638 | 3.29688 |
| DL | species_speed_heterogeneity | scaled_DTL | success | 0 | True | 0.0141988 | 3.48438 |
| DL | species_speed_heterogeneity | scaled_DTLX | success | 0 | True | 0.0296734 | 3.75 |
| DL | species_length_error | dated_DL | success | 0 | True | 0.610673 | 11.1562 |
| DL | species_length_error | dated_DTL | success | 0 | True | 1.52363 | 17.4062 |
| DL | species_length_error | dated_DTLX | success | 0 | True | 7.43435 | 21.2188 |
| DL | species_length_error | undated_DL | success | 0 | True | 0.0124827 | 3.39062 |
| DL | species_length_error | undated_DTL | success | 0 | True | 0.0155198 | 3.4375 |
| DL | species_length_error | undated_DTLX | success | 0 | True | 0.0287989 | 3.76562 |
| DL | species_length_error | scaled_DL | success | 0 | True | 0.012363 | 3.39062 |
| DL | species_length_error | scaled_DTL | success | 0 | True | 0.0147277 | 3.51562 |
| DL | species_length_error | scaled_DTLX | success | 0 | True | 0.0292365 | 3.89062 |
| DTL | correct | dated_DL | success | 0 | True | 1.72222 | 18.6875 |
| DTL | correct | dated_DTL | success | 0 | True | 2.33598 | 20.0625 |
| DTL | correct | dated_DTLX | success | 0 | True | 6.53469 | 27.4688 |
| DTL | correct | undated_DL | success | 0 | True | 0.0229126 | 3.79688 |
| DTL | correct | undated_DTL | success | 0 | True | 0.0236032 | 3.84375 |
| DTL | correct | undated_DTLX | success | 0 | True | 0.0387979 | 3.96875 |
| DTL | correct | scaled_DL | success | 0 | True | 0.0234356 | 3.78125 |
| DTL | correct | scaled_DTL | success | 0 | True | 0.0239615 | 3.875 |
| DTL | correct | scaled_DTLX | success | 0 | True | 0.038996 | 3.98438 |
| DTL | young_dates | dated_DL | success | 0 | True | 1.79968 | 18.2188 |
| DTL | young_dates | dated_DTL | success | 0 | True | 2.39674 | 19.3594 |
| DTL | young_dates | dated_DTLX | success | 0 | True | 5.72906 | 26 |
| DTL | young_dates | undated_DL | success | 0 | True | 0.0235838 | 3.75 |
| DTL | young_dates | undated_DTL | success | 0 | True | 0.0238791 | 3.85938 |
| DTL | young_dates | undated_DTLX | success | 0 | True | 0.0389379 | 4 |
| DTL | young_dates | scaled_DL | success | 0 | True | 0.0226468 | 3.79688 |
| DTL | young_dates | scaled_DTL | success | 0 | True | 0.0245895 | 3.8125 |
| DTL | young_dates | scaled_DTLX | success | 0 | True | 0.038417 | 4.03125 |
| DTL | old_dates | dated_DL | success | 0 | True | 1.75298 | 19.2969 |
| DTL | old_dates | dated_DTL | success | 0 | True | 2.83926 | 24.0469 |
| DTL | old_dates | dated_DTLX | success | 0 | True | 5.80163 | 27.7812 |
| DTL | old_dates | undated_DL | success | 0 | True | 0.0248743 | 3.875 |
| DTL | old_dates | undated_DTL | success | 0 | True | 0.0251817 | 3.92188 |
| DTL | old_dates | undated_DTLX | success | 0 | True | 0.0419575 | 4.07812 |
| DTL | old_dates | scaled_DL | success | 0 | True | 0.0243834 | 3.78125 |
| DTL | old_dates | scaled_DTL | success | 0 | True | 0.0247448 | 3.89062 |
| DTL | old_dates | scaled_DTLX | success | 0 | True | 0.0386342 | 4.04688 |
| DTL | species_speed_heterogeneity | dated_DL | success | 0 | True | 1.7304 | 18.6875 |
| DTL | species_speed_heterogeneity | dated_DTL | success | 0 | True | 2.39151 | 18.5312 |
| DTL | species_speed_heterogeneity | dated_DTLX | success | 0 | True | 6.73734 | 30.8125 |
| DTL | species_speed_heterogeneity | undated_DL | success | 0 | True | 0.0245368 | 3.75 |
| DTL | species_speed_heterogeneity | undated_DTL | success | 0 | True | 0.0251824 | 3.875 |
| DTL | species_speed_heterogeneity | undated_DTLX | success | 0 | True | 0.0410437 | 4.0625 |
| DTL | species_speed_heterogeneity | scaled_DL | success | 0 | True | 0.0252195 | 3.76562 |
| DTL | species_speed_heterogeneity | scaled_DTL | success | 0 | True | 0.031438 | 3.96875 |
| DTL | species_speed_heterogeneity | scaled_DTLX | success | 0 | True | 0.0482248 | 4.07812 |
| DTL | species_length_error | dated_DL | success | 0 | True | 1.73715 | 20.5 |
| DTL | species_length_error | dated_DTL | success | 0 | True | 2.3658 | 27.2344 |
| DTL | species_length_error | dated_DTLX | success | 0 | True | 6.47411 | 28.25 |
| DTL | species_length_error | undated_DL | success | 0 | True | 0.0234761 | 3.75 |
| DTL | species_length_error | undated_DTL | success | 0 | True | 0.0237291 | 3.78125 |
| DTL | species_length_error | undated_DTLX | success | 0 | True | 0.0395039 | 3.95312 |
| DTL | species_length_error | scaled_DL | success | 0 | True | 0.0224847 | 3.73438 |
| DTL | species_length_error | scaled_DTL | success | 0 | True | 0.0277909 | 3.875 |
| DTL | species_length_error | scaled_DTLX | success | 0 | True | 0.0445397 | 4.14062 |
| DTLX | correct | dated_DL | success | 0 | False | 1.38049 | 20.1562 |
| DTLX | correct | dated_DTL | success | 0 | True | 1.85758 | 26.875 |
| DTLX | correct | dated_DTLX | success | 0 | True | 4.85768 | 27.0469 |
| DTLX | correct | undated_DL | success | 0 | False | 0.0192833 | 3.5625 |
| DTLX | correct | undated_DTL | success | 0 | True | 0.0219239 | 3.59375 |
| DTLX | correct | undated_DTLX | success | 0 | True | 0.0349268 | 3.82812 |
| DTLX | correct | scaled_DL | success | 0 | False | 0.0182155 | 3.46875 |
| DTLX | correct | scaled_DTL | success | 0 | True | 0.021412 | 3.60938 |
| DTLX | correct | scaled_DTLX | success | 0 | True | 0.0350833 | 3.85938 |
| DTLX | young_dates | dated_DL | success | 0 | False | 1.47853 | 16.8906 |
| DTLX | young_dates | dated_DTL | success | 0 | True | 2.68418 | 22.4375 |
| DTLX | young_dates | dated_DTLX | success | 0 | True | 5.72401 | 25.8125 |
| DTLX | young_dates | undated_DL | success | 0 | False | 0.024858 | 3.5 |
| DTLX | young_dates | undated_DTL | success | 0 | True | 0.0280486 | 3.59375 |
| DTLX | young_dates | undated_DTLX | success | 0 | True | 0.0427036 | 3.875 |
| DTLX | young_dates | scaled_DL | success | 0 | False | 0.0229432 | 3.48438 |
| DTLX | young_dates | scaled_DTL | success | 0 | True | 0.0263207 | 3.60938 |
| DTLX | young_dates | scaled_DTLX | success | 0 | True | 0.0394333 | 3.9375 |
| DTLX | old_dates | dated_DL | success | 0 | False | 1.39776 | 18.5781 |
| DTLX | old_dates | dated_DTL | success | 0 | True | 1.87203 | 25.7656 |
| DTLX | old_dates | dated_DTLX | success | 0 | True | 4.8339 | 27.6406 |
| DTLX | old_dates | undated_DL | success | 0 | False | 0.018988 | 3.53125 |
| DTLX | old_dates | undated_DTL | success | 0 | True | 0.0218672 | 3.65625 |
| DTLX | old_dates | undated_DTLX | success | 0 | True | 0.034615 | 3.79688 |
| DTLX | old_dates | scaled_DL | success | 0 | False | 0.0186055 | 3.46875 |
| DTLX | old_dates | scaled_DTL | success | 0 | True | 0.0213735 | 3.59375 |
| DTLX | old_dates | scaled_DTLX | success | 0 | True | 0.0356522 | 3.84375 |
| DTLX | species_speed_heterogeneity | dated_DL | success | 0 | False | 1.39096 | 19.3594 |
| DTLX | species_speed_heterogeneity | dated_DTL | success | 0 | True | 1.86467 | 22.4531 |
| DTLX | species_speed_heterogeneity | dated_DTLX | success | 0 | True | 4.85584 | 18.8906 |
| DTLX | species_speed_heterogeneity | undated_DL | success | 0 | False | 0.0204285 | 3.51562 |
| DTLX | species_speed_heterogeneity | undated_DTL | success | 0 | True | 0.0234466 | 3.59375 |
| DTLX | species_speed_heterogeneity | undated_DTLX | success | 0 | True | 0.0375175 | 3.89062 |
| DTLX | species_speed_heterogeneity | scaled_DL | success | 0 | False | 0.0205105 | 3.59375 |
| DTLX | species_speed_heterogeneity | scaled_DTL | success | 0 | False | 0.0251762 | 3.625 |
| DTLX | species_speed_heterogeneity | scaled_DTLX | success | 0 | False | 0.0362633 | 3.875 |
| DTLX | species_length_error | dated_DL | success | 0 | False | 1.37188 | 17.1562 |
| DTLX | species_length_error | dated_DTL | success | 0 | True | 1.88977 | 21.8906 |
| DTLX | species_length_error | dated_DTLX | success | 0 | True | 4.94133 | 26.9531 |
| DTLX | species_length_error | undated_DL | success | 0 | False | 0.0498932 | 3.5 |
| DTLX | species_length_error | undated_DTL | success | 0 | True | 0.0607659 | 3.53125 |
| DTLX | species_length_error | undated_DTLX | success | 0 | True | 0.0372224 | 3.9375 |
| DTLX | species_length_error | scaled_DL | success | 0 | False | 0.0215225 | 3.57812 |
| DTLX | species_length_error | scaled_DTL | success | 0 | True | 0.0243187 | 3.64062 |
| DTLX | species_length_error | scaled_DTLX | success | 0 | True | 0.0368063 | 3.95312 |
| MSC | correct | dated_DL | success | 1 | False | 0.716869 | 17.6875 |
| MSC | correct | dated_DTL | success | 0 | False | 1.19286 | 14.125 |
| MSC | correct | dated_DTLX | success | 0 | True | 3.9327 | 22.4531 |
| MSC | correct | undated_DL | success | 0 | True | 0.0145162 | 3.32812 |
| MSC | correct | undated_DTL | success | 0 | False | 0.0155341 | 3.45312 |
| MSC | correct | undated_DTLX | success | 0 | True | 0.0309329 | 3.71875 |
| MSC | correct | scaled_DL | success | 0 | True | 0.04259 | 3.46875 |
| MSC | correct | scaled_DTL | success | 0 | False | 0.0406175 | 3.53125 |
| MSC | correct | scaled_DTLX | success | 0 | True | 0.0467874 | 3.8125 |
| MSC | young_dates | dated_DL | success | 1 | False | 0.652763 | 13.2031 |
| MSC | young_dates | dated_DTL | success | 0 | True | 2.70278 | 19.2031 |
| MSC | young_dates | dated_DTLX | success | 0 | True | 10.2737 | 27.4375 |
| MSC | young_dates | undated_DL | success | 0 | True | 0.0146107 | 3.35938 |
| MSC | young_dates | undated_DTL | success | 0 | False | 0.0152359 | 3.5 |
| MSC | young_dates | undated_DTLX | success | 0 | True | 0.0303547 | 3.71875 |
| MSC | young_dates | scaled_DL | success | 0 | True | 0.0135299 | 3.375 |
| MSC | young_dates | scaled_DTL | success | 0 | False | 0.019235 | 3.42188 |
| MSC | young_dates | scaled_DTLX | success | 0 | True | 0.0315559 | 3.78125 |
| MSC | old_dates | dated_DL | success | 1 | False | 0.659607 | 15.1875 |
| MSC | old_dates | dated_DTL | success | 0 | False | 1.32558 | 13.9062 |
| MSC | old_dates | dated_DTLX | success | 0 | True | 4.25789 | 21.3281 |
| MSC | old_dates | undated_DL | success | 0 | True | 0.0150277 | 3.46875 |
| MSC | old_dates | undated_DTL | success | 0 | False | 0.0168147 | 3.5 |
| MSC | old_dates | undated_DTLX | success | 0 | True | 0.0323128 | 3.78125 |
| MSC | old_dates | scaled_DL | success | 0 | True | 0.014856 | 3.45312 |
| MSC | old_dates | scaled_DTL | success | 0 | False | 0.0167967 | 3.46875 |
| MSC | old_dates | scaled_DTLX | success | 0 | True | 0.0301866 | 3.75 |
| MSC | species_speed_heterogeneity | dated_DL | success | 1 | False | 0.654237 | 13.3906 |
| MSC | species_speed_heterogeneity | dated_DTL | success | 0 | False | 1.20905 | 14.4219 |
| MSC | species_speed_heterogeneity | dated_DTLX | success | 0 | True | 3.93559 | 20.4531 |
| MSC | species_speed_heterogeneity | undated_DL | success | 0 | True | 0.0153865 | 3.46875 |
| MSC | species_speed_heterogeneity | undated_DTL | success | 0 | False | 0.016539 | 3.46875 |
| MSC | species_speed_heterogeneity | undated_DTLX | success | 0 | True | 0.032452 | 3.82812 |
| MSC | species_speed_heterogeneity | scaled_DL | success | 0 | True | 0.0147818 | 3.45312 |
| MSC | species_speed_heterogeneity | scaled_DTL | success | 0 | False | 0.0215088 | 3.51562 |
| MSC | species_speed_heterogeneity | scaled_DTLX | success | 0 | True | 0.0320946 | 3.70312 |
| MSC | species_length_error | dated_DL | success | 1 | False | 0.649403 | 11.0469 |
| MSC | species_length_error | dated_DTL | success | 0 | False | 1.21016 | 13.9375 |
| MSC | species_length_error | dated_DTLX | success | 0 | True | 3.93729 | 20.4375 |
| MSC | species_length_error | undated_DL | success | 0 | True | 0.0154064 | 3.35938 |
| MSC | species_length_error | undated_DTL | success | 0 | False | 0.0166944 | 3.46875 |
| MSC | species_length_error | undated_DTLX | success | 0 | True | 0.0316173 | 3.73438 |
| MSC | species_length_error | scaled_DL | success | 0 | True | 0.0149913 | 3.35938 |
| MSC | species_length_error | scaled_DTL | success | 0 | False | 0.0188353 | 3.48438 |
| MSC | species_length_error | scaled_DTLX | success | 0 | True | 0.0314213 | 3.75 |
