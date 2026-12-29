# Gzip input budgeting and file I/O, 29 December 2026 JST

A compressed file could pass the old load check when the equivalent
plain input failed. With `--memory-limit 128MiB`, adding 12 MiB of
legal blank lines to the example DNA alignment reproduced this with
12,583,117 raw bytes and 12,336 compressed bytes. The previous binary
rejected the plain file but evaluated the gzip file. The candidate
rejects both with exit 5.

## What is bounded

The loading allowance is the integer part of
`(limit − starting RSS − 16 MiB) / 24` when the subtraction is possible.
We count bytes across all inputs before text parsing and BOM removal.
For a gzip input the count includes all decoded members. Known sizes
can rule out plain inputs early. The actual read still checks its
remaining allowance. The CLI updates physical provenance hashes in
the same pass. The standalone C++ preflight uses a bounded scratch
buffer for regular gzip files and leaves FIFOs to the reader.

This is an input estimate. The later model and workspace plan and RSS
checks still apply. `--memory-limit` does not install a hard OS limit.
The separate 384 MiB ceiling for saved runs limits decoded bytes.
The input reader now fills fixed-size blocks, releasing them during
assembly. This avoids repeated reallocations of a growing string and
avoids building the final string when a file exceeds the limit.
Large JSON fields are streamed, and compressed diagnostics are copied
to the independent staged run file before transactional publication.
The output gzip level for data files changed from zlib's default to 4.

## Matched comparison

The baseline is the installed Release CLI from `25fca265` (0.1.72-dev).
The intervening 0.1.73 publication changed CI, README and version only.
The candidate is 0.1.74-dev. Both used AppleClang 21, CMake 3.31.8,
the pinned BEAGLE CPU subset and system zlib 1.2.12 on a shared Apple
M2 Max. One invocation at a time, one warmup per executable and
workload, then six pairs per workload with alternating order. Times
are medians from process launch to exit, including file I/O. Memory
is the median process peak RSS from Darwin `wait4`. Output checks ran
outside measured time. The I/O comparison followed CTest and the
standing suite. Other users of the Mac were not controlled.

| Workload | Before s | After s | Faster pairs | Before MiB | After MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Oversized FASTA | 0.9298 | 0.0049 | 6/6 | 227.0 | 6.7 |
| Validation, 10,000 tips | 0.2101 | 0.2142 | 2/6 | 196.2 | 182.1 |
| Repeated sites, 1,000 tips | 0.3424 | 0.3471 | 1/6 | 193.2 | 177.0 |
| X1-A, gzip output | 3.5289 | 3.4363 | 6/6 | 753.5 | 752.3 |
| X1-A, plain output | 3.5306 | 3.4909 | 4/6 | 756.1 | 754.8 |
| Plant OG, LG+R4, gzip output | 1.7890 | 1.7377 | 6/6 | 299.4 | 290.9 |
| Plant OG, GTR+R4, gzip output | 1.2989 | 1.2156 | 6/6 | 208.5 | 197.9 |
| Plant OG, GTR+R4, plain output | 1.2191 | 1.1900 | 5/6 | 168.1 | 156.9 |

Each of the three gzip output workloads finished faster in all six
pairs. The median wall reductions were 2.6% for X1-A, 2.9% for LG+R4
and 6.4% for GTR+R4. The four compressed X1-A files grew from 6,364,829
to 6,483,007 bytes. The two plant bundles also grew by about 1.9%.
The plain X1-A files stayed at 24,325,345 bytes. All six measured X1-A
gzip runs on the candidate peaked near 750 MiB. A much lower peak from
a pilot run did not recur. Plant RSS varied widely in both builds,
including LG+R4 peaks above 500 MiB. Do not use these medians as job
memory limits.

Validation and the repeated-site evaluation used 7.2% and 8.4% less
peak RAM respectively. Their median times increased by 1.9% and 1.4%.
Both timing ranges overlapped. We retained the memory savings and
make no claim of faster input-only processing.

## Workloads and checks

* **Oversized FASTA** uses the fixed JC sequence-only evaluation
  below with a 128 MiB budget. A first gzip member holds the example
  DNA FASTA and 48 more members each contain 2 MiB of newlines. This
  row measures refusal cost, with no likelihood result.
* **Validation** runs `validate` on 10,000 DNA sequences of 1,536
  sites in 1,000 species, using gzip for both trees, FASTA and mapping.
* **Repeated sites** runs `evaluate --datatype dna --model JC
  --reconciliation none --parameter-mode fixed --support-draws 0
  --memory-limit 2GiB` on 1,000 sequences and 16,384 sites. Each
  sequence repeats 64 bases 256 times.
* Both synthetic alignments use Python 3.12 `random.Random(20261229)`
  with consecutive `randbytes` draws in the order above. Map byte
  values modulo four to ACGT. Use G0 onward, groups of ten consecutive
  genes per species for validation and one per species for evaluation.
  Both trees split contiguous ranges at the integer midpoint. Leaf
  lengths are 0.1 and internal lengths 0.05 with no root length.
* **X1-A** uses `reconcile --run saved.run.json.gz --prefix test`
  with or without `--gzip` on the [normally stopped 10,000-tip
  137575126.1 B fit](history-10k-20261229.md). All 2,249 X blocks,
  trees, events and decoded history files matched byte for byte.
* **Plant OG** uses the [archived Triphyophyllum
  OG0000035](x1-species-20261223.md#triphyophyllum-check) protein
  and DNA inputs (600 tips, 584 and 1,752 columns). Both runs use
  `evaluate --parameter-mode fixed --reconciliation DTLX --x-rate fixed:1
  --traceback-mode viterbi_derivation --support-draws 256
  --root-support off --support-roots fixed --event-support dtx --prefix test` with
  archived trees, model parameters and DTL rates. Files are compressed
  on input. Only the rows marked gzip enable `--gzip` on output.
  Scores, state digests, support, models, trees and representative
  events (236 and 233 X blocks) matched after allowing for the
  software version in metadata. The two output JSON files match
  stdout and have independent file identities.

These exercises use fixed trees or validation. They do not measure
time to search for a tree. The [five-method comparison](../five_method_comparison.md)
checks search results separately.

## Scope and limitations

The 96 MiB case tests a deliberate refusal under a 128 MiB soft budget.
The baseline returned exit 5 at the later workspace check after loading
the file. The revision returned exit 5 while decoding. The separate
385 MiB saved-run test reached the same 384 MiB cutoff with 386 MiB
peak RSS versus 898 MiB previously in single runs. Neither published
a partial result.

The Release suite passed all 121 CTests. The Debug build passed five
gzip, input and memory tests with AddressSanitizer and
UndefinedBehaviorSanitizer. Independent checks exercised two 2.8 MiB
inputs that fit separately and fail together, large optional files,
mixed encodings, concatenated members, a FIFO, SHA-256 inventories,
malformed input and existing output protection. No CLI input is
decompressed in a separate sizing pass.
