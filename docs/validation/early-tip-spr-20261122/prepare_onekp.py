"""Fetch the pinned 1KP files and prepare the first eligible empirical locus."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
from urllib.parse import urlsplit

import dendropy


def read_tree(text):
    return dendropy.Tree.get(data=text, schema="newick", preserve_underscores=True, rooting="default-rooted")


def labels(tree):
    return {n.taxon.label for n in tree.leaf_node_iter()}


def alignments(archive):
    for member in archive:
        if not member.isfile() or not member.name.endswith(".fasta"):
            continue
        sequences = {}
        for record in archive.extractfile(member).read().decode().split(">")[1:]:
            label, *sequence = record.splitlines()
            if label in sequences:
                raise ValueError(f"Duplicate label {label} in {member.name}")
            sequences[label] = "".join(sequence).upper()
        yield member.name.split("/")[1], sequences


def export_tree(tree, aliases, destination):
    tree.retain_taxa_with_labels(aliases)
    for node in tree.internal_nodes():
        node.label = None
    root = tree.seed_node
    if len(root.child_nodes()) == 3:
        edge = root.child_nodes()[0].edge
        half = edge.length / 2 if edge.length is not None else None
        tree.reroot_at_edge(edge, length1=half, length2=half, update_bipartitions=False)
    tree.is_rooted = True
    if labels(tree) != set(aliases) or any(len(n.child_nodes()) != 2 for n in tree.internal_nodes()):
        raise ValueError("Taxon set or binary topology changed during preparation")
    for node in tree.leaf_node_iter():
        node.taxon.label = aliases[node.taxon.label]
    tree.seed_node.edge_length = None
    tree.write(path=str(destination), schema="newick", suppress_rooting=True, unquoted_underscores=True)


def prepare(directory):
    directory.mkdir(parents=True, exist_ok=False)
    for source in json.loads(Path(__file__).with_name("onekp-sources.json").read_text()):
        dest = directory / Path(urlsplit(source["url"]).path).name
        subprocess.run(["curl", "-fsSL", "--retry", "2", source["url"], "-o", str(dest)], check=True)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Source checksum mismatch for {dest.name}")
    order = [s for s in (directory/"order.txt").read_text().splitlines() if s.isdigit()]
    gene = {dt: (directory/name).read_text().splitlines() for dt, name in
            [("aa", "Best.FAA.tre"), ("dna", "Best.FNA2AA-C12.tre")]}
    if order != sorted(order) or any(len(v) != len(order) for v in gene.values()):
        raise ValueError("Published tree index does not match the ordered gene list")
    species = (directory/"estimated_species_tree.tree").read_text()
    occupancy = []
    with ExitStack() as stack:
        aa = alignments(stack.enter_context(tarfile.open(directory/"alignments-FAA-masked.tar.bz", "r|*")))
        dna = alignments(stack.enter_context(tarfile.open(directory/"alignments-C12-masked.tar.bz", "r|*")))
        for i, name in enumerate(order):
            a, proteins = next(aa)
            d, nucleotides = next(dna)
            if a != name or d != name:
                raise ValueError("Published alignment order does not match the tree index")
            trees = {dt: read_tree(text[i]) for dt, text in gene.items()}
            common = sorted(set(proteins) & set(nucleotides) & labels(read_tree(species)) &
                            labels(trees["aa"]) & labels(trees["dna"]))
            occupancy.append([name, len(common)])
            if len(common) < 1000:
                continue
            aliases = {label: f"t{j:04d}" for j, label in enumerate(common)}
            for dt, alignment in [("aa", proteins), ("dna", nucleotides)]:
                out = directory / dt
                out.mkdir()
                export_tree(trees[dt], aliases, out/"gene.nwk")
                export_tree(read_tree(species), aliases, out/"species.nwk")
                (out/"alignment.fa").write_text("".join(f">{aliases[k]}\n{alignment[k]}\n" for k in common))
                (out/"mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{aliases[k]}\t{aliases[k]}\n" for k in common))
            (directory/"labels.json").write_text(json.dumps(aliases, indent=2) + "\n")
            (directory/"selection.json").write_text(json.dumps(occupancy, indent=2) + "\n")
            return
    raise ValueError("No eligible locus")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    prepare(parser.parse_args().directory)
