"""Audit the grass control-panel topology using only unevaluated marker trees."""

import argparse
import json
import re
from collections import Counter
from io import StringIO
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

from Bio import Phylo

from grass_marker_controls import TIPS


def bipartitions(tree, names):
    edges = []

    def visit(node):
        if node.is_terminal():
            return {names[node.name]} if node.name in names else set()
        children = [visit(child) for child in node.clades]
        edges.extend(children)
        return set().union(*children)

    return visit(tree.root), edges


def split_on(quartet, edges):
    splits = set()
    for edge in edges:
        side = quartet & edge
        if len(side) == 2:
            splits.add("|".join(sorted([",".join(sorted(side)), ",".join(sorted(quartet - side))])))
    if len(splits) > 1:
        raise ValueError("Non-tree quartet")
    return next(iter(splits), "unresolved")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("marker_trees", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    manifest = json.loads((args.inputs / "manifest.json").read_text())
    controls = [f for f in manifest["families"] if not f["donor_species"]]
    base = lambda marker: re.sub(r"_\d+P$", "", marker)
    excluded = {base(f["source"]) for f in controls}
    if len(excluded) != len(controls) or any(set(f["taxa"]) != set(TIPS) for f in controls):
        raise ValueError("Expected distinct markers on the common six-taxon panel")
    reference = Phylo.read(args.inputs / controls[0]["family"] / "species.nwk", "newick")
    _, ref_edges = bipartitions(reference, {species: species for species in TIPS})
    quartets = [set(group) for group in combinations(sorted(TIPS), 4)]
    counts = [Counter() for quartet in quartets]
    with ZipFile(args.marker_trees) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".support"):
                continue
            marker = re.search(r"\.alignment_(.+)_dataset1_main\.fasta", name)[1]
            if base(marker) in excluded:
                continue
            tree = Phylo.read(StringIO(archive.read(name).decode()), "newick")
            names = {tip.name: species for tip in tree.get_terminals() for species, source in TIPS.items()
                     if tip.name.startswith(source + "__") or tip.name.endswith("__" + source)}
            inventory = Counter(names.values())
            covered, edges = bipartitions(tree, {tip: species for tip, species in names.items() if inventory[species] == 1})
            for quartet, counter in zip(quartets, counts):
                if quartet <= covered:
                    counter[split_on(quartet, edges)] += 1
    rows = []
    for quartet, counter in zip(quartets, counts):
        expected = split_on(quartet, ref_edges)
        resolved = {key: n for key, n in counter.items() if key != "unresolved"}
        highest = max((n for key, n in resolved.items() if key != expected), default=0)
        rows.append({"quartet": sorted(quartet), "reference_split": expected, "counts": dict(counter),
                     "reference_has_plurality": counter[expected] > highest})
    args.output.write_text(json.dumps({"excluded_control_markers": sorted(excluded), "quartets": rows}, indent=2) + "\n")
    print(f"Unevaluated markers favor {sum(row['reference_has_plurality'] for row in rows)}/{len(rows)} reference quartets")


if __name__ == "__main__":
    main()
