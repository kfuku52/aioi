"""Rebuild the registered 10,000-species Kew sequence-only control."""

import argparse
import collections
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import tempfile
import urllib.request

import dendropy


CODONS = map("".join, itertools.product("TCAG", repeat=3))
GENETIC_CODE = dict(zip(CODONS, "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRR"
                                "IIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch(source, directory):
    path = directory / source["file"]
    if path.is_file():
        data = path.read_bytes()
    else:
        with urllib.request.urlopen(source["source"], timeout=120) as response:
            data = response.read()
    if sha256(data) != source["sha256"]:
        raise ValueError(f"Published file differs from registered SHA-256: {path.name}")
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
            temporary = Path(tmp.name)
            try:
                tmp.write(data)
                tmp.flush()
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
    return path


def read_records(path, prefix):
    records = []
    for record in path.read_text().split(">")[1:]:
        header, *lines = record.splitlines()
        species = re.search(r" Species:(\S+)", header)[1]
        accession = re.search(r" Sequence_ID:(\S+)", header)[1]
        rank = sha256((prefix + header).encode())
        sequence = "".join(lines).upper()
        records.append((rank, species, accession, sequence))
    return sorted(records)


def select_records(records, tree, suite):
    suffixes = {f"{species}_{acc}" for _, species, acc, _ in records}
    tree_labels = {}
    for leaf in tree.leaf_node_iter():
        label = leaf.taxon.label
        matches = [label[i + 1:] for i, c in enumerate(label)
                   if c == "_" and label[i + 1:] in suffixes]
        if len(matches) == 1:
            if matches[0] in tree_labels:
                raise ValueError(f"Ambiguous deposited label: {matches[0]}")
            tree_labels[matches[0]] = label

    selected = {}
    exclusions = collections.Counter()
    eligible = set()
    for _, species, accession, sequence in records:
        if len(sequence) != suite["expected"]["dna_columns"]:
            raise ValueError(f"Unexpected alignment length for {species}")
        codons = [sequence[i:i + 3] for i in range(0, len(sequence), 3)]
        tree_label = tree_labels.get(f"{species}_{accession}")
        if any("-" in c and c != "---" for c in codons):
            exclusions["partial_gap"] += 1
        elif any(GENETIC_CODE.get(c) == "*" for c in codons):
            exclusions["stop"] += 1
        elif sum(c in GENETIC_CODE for c in codons) < suite["minimum_called_codons"]:
            exclusions["coverage"] += 1
        elif tree_label is None:
            exclusions["unmatched_tree"] += 1
        elif species in eligible:
            exclusions["duplicate_species"] += 1
        else:
            eligible.add(species)
            if len(selected) < suite["taxa"]:
                selected[tree_label] = (species, accession, sequence)
    if len(selected) != suite["taxa"]:
        raise ValueError("Too few eligible species for the registered sample")
    return selected, len(eligible), dict(exclusions)


def root_sample(tree, aliases):
    tree.retain_taxa_with_labels(set(aliases))
    for node in tree.internal_nodes():
        node.label = None
    root = tree.seed_node
    if len(root.child_nodes()) == 3:
        child = min(root.child_nodes(), key=lambda n: min(v.taxon.label for v in n.leaf_iter()))
        half = child.edge_length / 2
        tree.reroot_at_edge(child.edge, length1=half, length2=half, update_bipartitions=False)
    if any(len(n.child_nodes()) != 2 for n in tree.internal_nodes()):
        raise ValueError("The induced gene tree must be binary")
    for leaf in tree.leaf_node_iter():
        leaf.taxon.label = aliases[leaf.taxon.label]
    tree.seed_node.edge_length = None


def prepare(suite, sources, destination):
    locus = suite["locus_id"]
    tree = dendropy.Tree.get(path=str(sources[f"{locus}.tree"]), schema="newick",
                             preserve_underscores=True, rooting="force-rooted")
    records = read_records(sources[f"{locus}.dna.aln.fasta"], suite["rank_prefix"])
    tips = sum(1 for _ in tree.leaf_node_iter())
    sample, eligible, exclusions = select_records(records, tree, suite)
    aliases = {label: f"k{i:05d}" for i, label in enumerate(sample)}
    root_sample(tree, aliases)
    label_table = destination / "labels.tsv"
    with label_table.open("w") as output:
        output.write("alias\tspecies\taccession\ttree_label\n")
        for label, (species, accession, _) in sample.items():
            output.write(f"{aliases[label]}\t{species}\t{accession}\t{label}\n")

    observed = [i for i in range(suite["expected"]["protein_columns"])
                if any(sequence[3*i:3*i+3] in GENETIC_CODE for _, _, sequence in sample.values())]
    inputs = {}
    for kind in ("dna", "aa"):
        target = destination / kind
        target.mkdir()
        tree.write(path=str(target / "gene.nwk"), schema="newick", suppress_rooting=True,
                   unquoted_underscores=True)
        shutil.copyfile(target / "gene.nwk", target / "species.nwk")
        mapping = "".join(f"{alias}\t{alias}\n" for alias in aliases.values())
        (target / "mapping.tsv").write_text("gene\tspecies\n" + mapping)
        with (target / "alignment.fa").open("w") as alignment:
            for label, (_, _, sequence) in sample.items():
                codons = (sequence[3*i:3*i+3] for i in observed)
                if kind == "dna":
                    row = "".join(c if c == "---" or c in GENETIC_CODE else "NNN"
                                  for c in codons)
                else:
                    row = "".join(GENETIC_CODE.get(c, "-" if c == "---" else "X")
                                  for c in codons)
                alignment.write(f">{aliases[label]}\n{row}\n")
        inputs[kind] = {name: sha256((target / name).read_bytes())
                        for name in ("alignment.fa", "gene.nwk", "species.nwk", "mapping.tsv")}
    result = dict(locus=suite["expected"]["locus"], records=len(records),
                  unique_species=len({species for _, species, _, _ in records}), tree_tips=tips,
                  eligible=eligible, excluded=exclusions, tips=len(aliases), dna_columns=3 * len(observed),
                  protein_columns=len(observed), label_map_sha256=sha256(label_table.read_bytes()), inputs=inputs)
    if result != suite["expected"]:
        raise ValueError("Generated sample differs from the registered inputs")
    (destination / "inputs.json").write_text(json.dumps(result, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locus", choices=("4471", "4691", "4757"), default="4471",
                        help="Registered Kew release 4.0 coding locus (default 4471)")
    parser.add_argument("--directory", type=Path, required=True, help="New output directory")
    parser.add_argument("--source-cache", type=Path, required=True, help="Cache for the two Kew files")
    args = parser.parse_args()
    if args.directory.exists():
        parser.error("Choose a new output directory")
    suite = json.loads(Path(__file__).with_name(f"kew_{args.locus}_suite.json").read_text())
    args.source_cache.mkdir(parents=True, exist_ok=True)
    sources = {source["file"]: fetch(source, args.source_cache) for source in suite["sources"]}
    args.directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.directory.parent) as temporary:
        sample = Path(temporary) / "sample"
        sample.mkdir()
        prepare(suite, sources, sample)
        sample.rename(args.directory)


if __name__ == "__main__":
    main()
