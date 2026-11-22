"""Generate the registered 10,000-tip AliSim +R4 topology-recovery control."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import subprocess

import dendropy
from dendropy.calculate import treecompare


def make_shape(labels, rng):
    if len(labels) == 1:
        content = labels[0]
    else:
        n = len(labels)
        split = rng.randrange(max(1, math.ceil(.17 * n)), min(n - 1, math.floor(.83 * n)) + 1)
        content = make_shape(labels[:split], rng), make_shape(labels[split:], rng)
    length = min(.35, max(.004, rng.lognormvariate(math.log(.045), .60)))
    return content, f"{length:.9f}"


def newick(shape, replacements):
    content, edge = shape
    if isinstance(content, str):
        node = replacements.get(content, content)
    else:
        node = "(" + ",".join(newick(child, replacements) for child in content) + ")"
    return node + ":" + edge


def write_trees(directory, suite):
    rng = random.Random(suite["tree_seed"])
    species = [f"s{i:04d}" for i in range(suite["species"])]
    counts = []
    for _ in range(len(species) // 2):
        count = rng.randrange(4, 17)
        counts.extend((count, 20 - count))
    rng.shuffle(counts)
    rng.shuffle(species)
    species_tree = make_shape(species, rng)
    copies = {}
    mapping = []
    for count, name in zip(counts, sorted(species)):
        genes = [f"g{i:05d}" for i in range(len(mapping), len(mapping) + count)]
        mapping.extend((gene, name) for gene in genes)
        rng.shuffle(genes)
        copies[name] = newick(make_shape(genes, rng), {}).rsplit(":", 1)[0]
    truth = newick(species_tree, copies) + ";\n"
    (directory / "species.nwk").write_text(newick(species_tree, {}) + ";\n")
    (directory / "truth.nwk").write_text(truth)
    (directory / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in mapping))

    tree = dendropy.Tree.get(data=truth, schema="newick", rooting="force-rooted")
    rng = random.Random(suite["perturbation_seed"])
    moved = set()
    for low, high in suite["cut_size_intervals"]:
        descendants = {}
        for node in tree.postorder_node_iter():
            descendants[node] = ({node.taxon.label} if node.is_leaf() else
                                 set().union(*(descendants[c] for c in node.child_node_iter())))
        cut = rng.choice([node for node, tips in descendants.items() if low <= len(tips) <= high
                          and node.parent_node and node.parent_node.parent_node and tips.isdisjoint(moved)])
        excluded = moved | descendants[cut]
        target = rng.choice([leaf for leaf in tree.leaf_node_iter() if leaf.taxon.label not in excluded
                             and leaf.parent_node is not cut.parent_node])
        moved.update(descendants[cut])
        moved.add(target.taxon.label)
        parent = cut.parent_node
        grandparent = parent.parent_node
        sibling, = cut.sister_nodes()
        grandparent.remove_child(parent)
        parent.remove_child(sibling)
        sibling.edge_length += parent.edge_length
        grandparent.add_child(sibling)
        recipient = target.parent_node
        recipient.remove_child(target)
        target.edge_length /= 2
        parent.edge_length = target.edge_length
        recipient.add_child(parent)
        parent.add_child(target)
    tree.write(path=str(directory / "gene.nwk"), schema="newick", suppress_rooting=True)
    return {gene for gene, _ in mapping}


def write_alignment(iqtree, directory, datatype, spec, gene_labels):
    sites = spec["sites"]
    cmd = [str(iqtree), "--alisim", str(directory / "sim"), "-t", str(directory / "truth.nwk"),
           "-m", spec["simulation_model"], "--seqtype", datatype.upper(), "--length", str(sites),
           "--out-format", "fasta", "-seed", str(spec["simulation_seed"]), "-T", "1"]
    with (directory / "alisim.log").open("w") as log:
        subprocess.run(cmd, cwd=directory, stdout=log, stderr=subprocess.STDOUT, check=True)
    rng = random.Random(spec["simulation_seed"] + 5100)
    records = {}
    for record in (directory / "sim.fa").read_text().split(">")[1:]:
        header, *lines = record.splitlines()
        name = header.strip()
        row = "".join(lines).upper()
        if len(row) != sites or name in records:
            raise ValueError(f"Unexpected AliSim record for {name}")
        width = rng.randint(max(1, sites // 100), max(2, sites // 50))
        start = rng.randrange(sites - width + 1)
        records[name] = row[:start] + "?" * width + row[start + width:]
    if records.keys() != gene_labels:
        raise ValueError("Simulated tips differ from the gene/species mapping")
    (directory / "alignment.fa").write_text("".join(f">{g}\n{records[g]}\n" for g in sorted(records)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--iqtree", type=Path, required=True, help="IQ-TREE 3.1.4 with AliSim")
    cli.add_argument("--directory", type=Path, required=True, help="New output directory")
    cli.add_argument("--suite", type=Path, default=Path(__file__).with_name("asymmetric_suite.json"),
                     help="Suite manifest with simulation seeds, expected RF distance and input hashes")
    args = cli.parse_args()
    suite = json.loads(args.suite.read_text())
    output = args.directory.resolve()
    output.mkdir(parents=True)
    gene_labels = write_trees(output, suite)
    if len(gene_labels) != suite["tips"]:
        raise ValueError("Unexpected gene count")
    taxa = dendropy.TaxonNamespace()
    start, truth = (dendropy.Tree.get(path=str(output / name), schema="newick", rooting="force-unrooted",
                                      taxon_namespace=taxa) for name in ("gene.nwk", "truth.nwk"))
    if treecompare.symmetric_difference(start, truth) != suite["starting_unrooted_rf"]:
        raise ValueError("Unexpected distance between the starting and generating trees")
    for datatype, spec in suite["panels"].items():
        directory = output / datatype
        directory.mkdir()
        for name in ("species.nwk", "gene.nwk", "truth.nwk", "mapping.tsv"):
            shutil.copyfile(output / name, directory / name)
        write_alignment(args.iqtree.resolve(), directory, datatype, spec, gene_labels)
        for name, expected in spec["sha256"].items():
            if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"{datatype}/{name} differs from the registered SHA-256")
        print(f"{datatype}: verified {len(gene_labels)} tips, {spec['sites']} sites, {len(spec['sha256'])} input hashes")


if __name__ == "__main__":
    main()
