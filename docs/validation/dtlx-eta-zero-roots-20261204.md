# Conditional DTLX root scoring at eta zero

For constant undated DTLX with final eta exactly zero, the CLI can reuse the
independent dense directional scorer already used by DL and DTL. It supplies
the ordered root likelihoods for diagnostics and mixed-root sampling. The
existing scorer can decline if its workspace allowance is too small, in which
case the report evaluates each root separately.

## Matched 502-copy reports

Triphyophyllum OG0000042 has 502 gene copies, 24 species and 1,503 nucleotide
sites. Each arm evaluated the same starting tree under JC with one worker,
fixed duplication 0.12, transfer 0.04, loss 0.20, and eta zero. Both report
modes retained the default 256 mixed-root draws and seed 21. The baseline was
`df463936`. Each row is one paired process measurement.

| Platform | Root diagnostics | Baseline wall s | Candidate wall s | Baseline peak MiB | Candidate peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| Apple M2 Max, AppleClang Release | Conditional | 2.46 | 1.34 | 88.72 | 135.59 |
| Apple M2 Max, AppleClang Release | Off | 1.89 | 0.74 | 135.50 | 94.20 |
| Xeon 6966P-C, GCC 13.2 Release | Conditional | 3.79 | 2.04 | 78.00 | 78.00 |
| Xeon 6966P-C, GCC 13.2 Release | Off | 2.84 | 1.11 | 78.00 | 78.00 |

All 1,001 root log likelihoods, diagnostic weights and event-sampling weights
matched exactly. Both modes completed all 256 loss and event draws on both
hosts, and the corresponding report records matched. Four asymmetric
multicopy fixtures with 32, 33, 67 and 100 tips covered another 452 root
scores and weights, with the same seeded report agreement. On Linux the
root-diagnostic phase took 1.7352 and 0.0088 seconds in the conditional pair,
and 1.7343 and 0.0061 seconds in the off pair.

## Bounded 10,000-copy check

On registered simulation A with 10,000 gene tips and 1,000 species, the
directional probe returned 19,997 finite likelihoods and normalized weights.
The baseline probe completed independent dense full-tree scores at edge
indices 0, 9,998 and 19,996. Each matched the directional score exactly on
both hosts. Baseline timings cover those three evaluations only. All-root
and subset timings are listed here with their separate denominators.

| Platform | Full directional scorer s | Peak MiB | Baseline three-root scorer s | Peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Apple M2 Max | 29.42 | 689.48 | 16.55 | 293.98 |
| Xeon 6966P-C | 28.12 | 702.90 | 15.81 | 293.19 |

The Apple M2 Max candidate CLI evaluated the same 10,000-copy input under
fixed JC with root diagnostics off and default draws. It completed its
root-weight calculation in 30.65 seconds. It exited 0 in 39.15 seconds with
1,799.19 MiB peak RSS. The loss and event reports each
returned `status: unavailable` with `Event decision expression ceiling
exceeded`. Root-weight completion and sampling completion are measured
separately.

Shirokane job `134385610` reported ordered AVX enabled and AVX and AVX512
available. OG0000042 exercised AVX dense tiles and scalar singleton tails.
The 1,999-state matrix also used AVX512 forward substitution. The Xeon
reported the EPYC paired backward selector disabled.

## Verification and reproduction

The actual combined Release build passed 111/111 CTests with the benchmarks
and reference oracles enabled. Both GCC arms passed the event-decision and
DTLX-cache-failure tests. All 560 fresh standing fits matched their previous
trees, model, scores, search and support records where applicable. The
independent audit checked 560 complete inventories, 560 command and peak
RSS records, 336 native schema/budget/trace contracts and 1,120 RF scores.

Run both executables on the same files and select `conditional` and `off`
in separate invocations. Use one worker, retain the time output and compare
the root rows and two support reports directly.

```sh
aioi evaluate --species-tree species.nwk --gene-tree gene.nwk \
  --mapping mapping.tsv --alignment alignment.fa --datatype dna --model JC \
  --reconciliation DTLX --parameter-mode fixed --dtl-parameters rates.json \
  --x-rate fixed:0 --root-support conditional --loss-support-seed 21
```

For the bounded probe, build the independent `UndatedDtl` reference with
positive subtree recipient aggregation and batched dense LU. Evaluate the
three selected native `RootCandidates` indices through `evaluate` and
run `independent_root_likelihoods` to obtain the full table. Compare the
ordered log scores and normalize all finite scores with their maximum
subtracted. The Linux probe capped the full directional invocation at
180 seconds and the three-root baseline invocation at 90 seconds.

| Artifact | SHA-256 |
| --- | --- |
| OG0000042 DNA alignment | `457e0c225ba41af359130a31dbbab568a627540789b71a6652ef02b6b2493a34` |
| OG0000042 starting tree | `e737e5335e928e20c465a385fa02c924697ce6b7896a065bb588b37d638c17be` |
| 10,000-copy starting tree | `9118281497b18dedee583d85cf432f39857c0c7012866d7f5af51c2d9b09328a` |
| macOS candidate executable | `f7f51367882d271098fd8f128b12a5aa9ccbd3167927a9fb5736f45528cacb28` |
| GCC candidate executable | `873f6429e1efd83b54af58a9a12e23505ac4261ce81ca8d871c5f3bea0e3cba4` |
| Shirokane job evidence archive | `b53f1150bcd285c2c554c56edce5e5014d92f74025726a8003500d4cf3a923ce` |
| Standing comparison protocol | `bf20c65a737a4aedc3132d703f2cd877597df19a4a56b0c5a2b927f18f8461d5` |
| Standing comparison results | `68a146cab1ab4cd5e6860e5d5c07352e0cb748f734d500772bb7141048a0f404` |
