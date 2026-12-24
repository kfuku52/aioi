# Complex 10,000-tip inputs · 2026-12-25 JST

aioi 0.1.61-dev snapshot `2db9fa93` · AIOI_SPEC v0.3.0 RQ-01–04, RQ-09,
§§9.1 and 16.2. These synthetic fixtures exercise input size and topology.
Only the generating tree is known. The construction supplies no biological
event labels, accuracy evidence or inference timings.

## Reproduce from the project root

```sh
PY=${PY:-python3}
TD=$(mktemp -d /private/tmp/aioi-complex-10k.XXXXXXXX)
for run in warm first second third
do
    "$PY" -I -B benchmarks/streamed_spr/complex_10k.py --out "$TD/$run" || exit 1
done
for run in first second third
do
    diff -r "$TD/warm" "$TD/$run" || exit 1
done
```

One invocation writes all four folders below and refuses any existing target
folder. Each family shares `species.nwk`, `truth.nwk`, `start.nwk` and
`mapping.tsv` across alphabets. Use `start.nwk` for inference. Each
`stats.json` records seeds, distributions, layer sizes and SHA-256 for
those four files and `alignment.fa`.

| Folder | Sites | Distinct columns | Gap cells | SHA-256 of stats.json |
|---|---:|---:|---:|---|
| skew-dna | 1,536 | 1,536 | 554,419 | `f998ef35092b3bf22fcd410519a8ba89f3e0c40bb6c21530b8a8806cf3f16241` |
| skew-aa | 768 | 768 | 274,985 | `933a16961d91abf2389347b471ee590f2d434cd55a70b370ff8da68a26e6c1b2` |
| mosaic-dna | 1,536 | 1,536 | 553,856 | `001c6af4e874aefa3511883d1a8aeddd3f3907fd31d96bca2f1553ad110e357d` |
| mosaic-aa | 768 | 768 | 275,518 | `76fadf2daf072eca94181c12facf2b783906a9ab6b8ea5d39b655aa3229e83d4` |

## Construction and measurements

Each family has 1,000 species in 40 clades of 25 and exactly 10,000 genes.
A layer is a copy of the species tree with selected clades removed. Gene
IDs are contiguous within layers in the order recorded in `stats.json`.

* **Skew** pairs eight ancient copies. Each pair shares some clades and
  retains others on only one side. The layers cover 800, 700, 675, 575,
  425, 575, 200 and 550 species. Bursts add 5,500 genes in 150 species.
  There are 115 singletons and 41 species with more than 60 copies.
* **Mosaic** retains one complete layer and 11 with 600 species each.
  Bursts add 2,400 genes in 500 species. Each layer moves six intact
  subtrees in each direction across the species root. The 144 moves span
  2–24 species each, with median 7.

| Family | Copies min / median / max | Truth depth in edges min / median / max | Truth branch range | Start RF |
|---|---|---|---|---:|
| Skew | 1 / 5 / 113 | 6 / 18 / 33 | 0.002–0.231975 | 626 |
| Mosaic | 3 / 9 / 26 | 6 / 17 / 31 | 0.002–0.231994 | 602 |

Scattered nearest-neighbor interchanges perturb each start. RF counts the
symmetric difference of the two sets of 9,997 nontrivial unrooted splits.
All trees draw independent lengths `0.002 + 0.23 U⁴` for uniform U on
[0, 1), rounded to six decimals. Species lengths carry no time calibration.

DNA and protein evolve independently from uniform root states on the same
truth tree. Equal numbers of shuffled sites have rates 0.08, 0.32, 1 and
2.6. For alphabet size K, rate r and length t, keep the parent state with
probability `exp(-rtK/(K-1))`, otherwise redraw uniformly, allowing the
same state. Each tip then masks one random contiguous block with gaps,
15–96 DNA sites or 7–48 residues. Gaps represent missing data.

## Checks

On macOS 27.0.1 arm64, Python 3.12.16 and NumPy 2.3.5, one warmup and
three fresh processes produced byte-identical results for all 24 files.
Wall times including startup and writes were 1.779, 1.779 and 1.723 s
after warmup. Peak child RSS across all four runs was 169.3 MiB.
Other NumPy versions and hosts remain untested.

Independent reads checked hashes, labels, binary trees, branches, depths,
layer membership, bursts, relocations, RF and every alignment column.
Replaying the seeds on the serialized trees reproduced all states and gaps.
Existing targets, including a dangling link in the last position, caused
exit 2 before any writes.

The offline Release build with testing on and reference tests off passed
86/86 native CTests. AppleClang emitted 102 warnings in unchanged code.
`aioi validate` accepted all eight start and truth combinations with
GTR+R4 for DNA and LG+R4 for protein. Each report gave 1,003 expected
notices covering the complete detection assumption, its 1,000 species,
unused species lengths and M0 syntax-only scope.
