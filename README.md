![aioi: Species-tree-aware gene tree inference with duplication, transfer, loss, and topological discordance](assets/readme/aioi-banner.png)

# aioi

[![CI](https://github.com/kfuku52/aioi/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/kfuku52/aioi/actions/workflows/ci.yml)
[![C++20](https://img.shields.io/badge/C%2B%2B-20-blue.svg)](CMakeLists.txt)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

aioi uses maximum likelihood to infer a gene tree for one family at a time.
Supply a fixed, rooted species tree, a starting gene tree, a sequence
alignment and a mapping from gene copies to species. For DNA, protein or
standard-code codon data, aioi returns the fitted tree, scores and diagnostics.

The name `aioi` comes from [Aioi no Matsu (相生の松)](https://www.mlit.go.jp/tagengo-db/en/R5-00194.html#nativeLang),
the twin pines that grow from the same roots at Takasago Shrine.

## Why gene trees can differ from species trees

Thin lines trace gene lineages inside shaded species branches. The panels
show duplication, transfer, loss and local discordance.
[Four scenarios (PDF)](assets/readme/four-scenarios-compact.pdf)

![A gains a second copy, A transfers a copy to C, B loses a copy, or genes a and c group together.](assets/readme/four-scenarios-compact.png)

In the last panel, species A and B are sisters, but genes a and c are
sisters. X1 allows this local rearrangement of the copy tree. Tree shape
alone can yield a positive X1 estimate, so it cannot establish incomplete
lineage sorting.

![The same trees require one duplication and three losses under DL, one transfer and one loss under DTL, or one X1 block under DTLX.](assets/readme/discordance-dl-dtl-dtlx-compact.png)

With all surviving copies detected, the minimum counts here are **4 events
under DL**, **2 under DTL** and **1 under DTLX**.
[Model comparison (PDF)](assets/readme/discordance-dl-dtl-dtlx-compact.pdf)

Counts alone cannot rank these models. aioi combines sequence evidence
with a sum over [possible histories](docs/guide.md#choose-which-events-to-allow)
on the species tree, which is undated by default.

## Build and test

Run these commands from the repository root with CMake 3.20 or later and a
C++20 compiler. CMake downloads a pinned copy of BEAGLE if needed.
See [offline builds and installation](docs/guide.md#build-offline-and-install).

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

## Infer a gene tree

The example alignment contains five DNA sequences from four species.
The mapping assigns both `A1` and `A2` to species `A`.

```sh
build/aioi infer --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment examples/family.dna.fasta \
  --mapping examples/gene_to_species.tsv \
  --species-quality examples/species_quality.tsv \
  --datatype dna --model JC --reconciliation DTLX --prefix family
```

The inferred tree and reports appear in the current directory as `family.*`.
`family.run.json` records the fitted parameters, likelihoods and
[reason the search stopped](docs/guide.md#read-the-results).
Use a new prefix for each run to keep earlier results.

To sample duplication, directed transfer, X1 and empty observation
boundaries from this fit, keep the original inputs and use a fresh prefix.

```sh
build/aioi support --run family.run.json --prefix family-calls \
  --event-support dtx --support-draws 512 --support-seed 7 --memory-limit 2GiB
```

This verifies the saved fit and writes `family-calls.support.json` without
running the search again. See [DTLX support](docs/dtlx_support.md) for
partial fits, memory planning and representative branch correspondence.

## Further reading

- [Prepare input files](docs/guide.md#prepare-input-files) and [choose a model](docs/guide.md#choose-a-model)
- [Interpret roots and events](docs/guide.md#interpret-roots-and-events) and [manage long runs](docs/guide.md#manage-long-runs)
- [File formats](docs/file_formats.md), [scientific model](docs/model.md) and [implementation status](docs/implementation_status.md)
- [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES)

### Optional FreeRate restart

For undated DTLX fits with `GTR+R4` (DNA) or `LG+R4` (protein), add
`--freerate-restart` to `aioi infer` to try an alternative set of rates and
weights when a rare, fast class carries a large share of the mean rate.
The option is off by default. The search tries at most one split. After an
accepted split, large fixed-root LG+R4 NNI fits with fixed positive η may
also adjust weights and branch lengths together when progress slows.
Each change requires a verified improvement in the joint score. See the
[restart guide](docs/validation/r4-restart-20261227.md) for eligibility,
incompatible options and how to check the result.
