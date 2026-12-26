![aioi: Species-tree-aware gene tree inference with duplication, transfer, loss, and topological discordance](assets/readme/aioi-banner.png)

# aioi

aioi uses maximum likelihood to infer a gene tree for one family at a time.
Supply a fixed, rooted species tree, a starting gene tree, a sequence
alignment and a mapping from gene copies to species. For DNA, protein or
standard-code codon data, aioi returns the fitted tree, scores and diagnostics.

The default analysis uses an undated species tree. The DTLX model allows
gene duplication, transfer, loss and local changes in tree topology (X1).
X1 describes discordance without assigning a biological cause. A positive
estimate can arise from copy-tree shape alone and does not establish
incomplete lineage sorting.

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

## Further reading

- [Prepare input files](docs/guide.md#prepare-input-files) and [choose a model](docs/guide.md#choose-a-model)
- [Interpret roots and events](docs/guide.md#interpret-roots-and-events) and [manage long runs](docs/guide.md#manage-long-runs)
- [File formats](docs/file_formats.md), [scientific model](docs/model.md) and [implementation status](docs/implementation_status.md)
- [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES)
