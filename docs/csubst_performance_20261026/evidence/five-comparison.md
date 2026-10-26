# CSUBST study: standing five-method regression

Existing112 inputs/20 families; one repeat per method. Fresh timings.

Common60-second wall ceilings do not match consumed time, CPU or likelihood evaluations.
A pre-existing unrelated one-worker aioi job remains active on this shared host.

| Method | Success / partial / failed / timeout / missing / other | Common RF | Family-mean wall s | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.12999 | 0.18561 | 11.28 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.09807 | 0.19300 | 11.31 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.13355 | 0.33152 | 6.85 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.10458 | 0.32557 | 6.87 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.08661 | 0.97444 | 8.58 |

Planned/observed:560/560; reuse:0; common pairs:112/112; complete pairs:112/112.
Family means use equal family weighting after averaging conditions within each family.
This one-repeat regression is separate from paired optimization timings; it establishes no general speed advantage.
