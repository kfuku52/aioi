# Sequence-only likelihood and SPR controls

All three studies used aioi 0.1.39-dev and a shared Apple M2 Max. The original
method notes, binary fingerprints, model settings and measured outcomes are
stored inside each gzip-compressed JSON file. The archive keys are the original
filenames. Each entry contains its source SHA-256 and parsed JSON or text.

- [Initial ML comparison](initial-ml.json.gz) covers four DNA and protein cases,
  the run journals, independent IQ-TREE scoring and the initial-tree provenance.
- [Search profiles](search-profiles.json.gz) covers six GTR/LG conditions
  with Gamma or FreeRate, four native search settings and IQ-TREE 3.1.4.
- [Radius 4 versus radius 5](spr4-vs-spr5.json.gz) covers ten paired conditions
  and four repeated pairs. Aioi completed 13 of 14 radius-four and 12 of 14
  radius-five runs under the 90-second wall limit. Among eight completed
  first-block pairs, the median wall-time ratio for radius five over four
  was 1.082. Timeout progress and final scores have separate fields.

The subsequent [SPR4 policy study](../spr-policy-screen-20261121/README.md)
and [two-round seed study](../two-round-seed-20261121/README.md) report the
later search variants and their fixed-state checks.
