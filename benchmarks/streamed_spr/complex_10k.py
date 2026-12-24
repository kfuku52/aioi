"""Generate paired synthetic DNA and protein stress inputs for aioi."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np


SPECIES = [f"s{i:04d}" for i in range(1000)]
GENES = [f"g{i:05d}" for i in range(10000)]
PANELS = {"dna": (1536, b"ACGT"), "aa": (768, b"ACDEFGHIKLMNPQRSTVWY")}
RATES = (0.08, 0.32, 1.0, 2.6)
SEEDS = {"skew": 202612250, "mosaic": 202612260}


def spread(values):
    quantiles = np.percentile(values, [0, 50, 95, 100])
    return dict(zip(("min", "median", "p95", "max"), quantiles.round(8).tolist()))


# Tips are integer indices. Each internal node is a pair of subtrees.
def shape(items, rng):
    if len(items) == 1:
        return items[0]
    split = rng.integers(1, len(items))
    return shape(items[:split], rng), shape(items[split:], rng)


def graft(node, replacements):
    """Replace tips, pruning absent clades and suppressing unary nodes."""
    if isinstance(node, int):
        return replacements[node]
    a, b = (graft(child, replacements) for child in node)
    if a is None or b is None:
        return b if a is None else a
    return a, b


def occupancy(family, rng):
    if family == "skew":
        # Each clade keeps 1..8 layers. Fill one member of each ancient
        # pair before filling the other, with independent orientation.
        levels = rng.permutation(np.repeat(np.arange(1, 9), 5))
        layers = []
        for pair in range(4):
            first = rng.random(40) < 0.5
            both = levels > pair + 4
            layers.extend([both | ((levels > pair) & side) for side in (first, ~first)])
        return np.array(layers)

    layers = np.zeros((12, 40), dtype=bool)
    layers[0] = True
    for row in layers[1:]:
        for half in (0, 20):
            row[half + rng.choice(20, 12, replace=False)] = True
    return layers


def detach(node, rng):
    """Cut an internal subtree at a random depth, retaining its sibling."""
    a, b = node
    if isinstance(a, int) or (isinstance(b, tuple) and rng.integers(2)):
        a, b = b, a
    if any(isinstance(child, tuple) for child in a) and rng.random() < 0.5:
        moved, remainder = detach(a, rng)
        return moved, (remainder, b)
    return a, b


def tip_count(node):
    return 1 if isinstance(node, int) else sum(map(tip_count, node))


def relocate(blocks, active, rng):
    """Move six non-singleton subtrees each way across the species root."""
    left = rng.permutation(np.flatnonzero(active[:20]))
    right = rng.permutation(np.flatnonzero(active[20:]) + 20)
    sizes = []
    for donors, recipients in ((left, right), (right, left)):
        for source, target in zip(donors[:6], recipients[6:12]):
            moved, blocks[source] = detach(blocks[source], rng)
            blocks[target] = moved, blocks[target]
            sizes.append(tip_count(moved))
    return sizes


def family_trees(family, rng):
    crown = shape(range(20), rng), shape(range(20, 40), rng)
    clades = [shape(range(i, i + 25), rng) for i in range(0, 1000, 25)]
    active = occupancy(family, rng)
    copies = np.repeat(active, 25, axis=1).astype(int)
    bursts = 150 if family == "skew" else 500
    weights = rng.integers(1, 10, bursts) ** 2
    extra = 1 + rng.multinomial(len(GENES) - copies.sum() - bursts, weights / weights.sum())
    for species, n in zip(rng.choice(len(SPECIES), bursts, replace=False), extra):
        copies[rng.choice(np.flatnonzero(copies[:, species])), species] += n

    mapping = []
    layers = []
    moved_sizes = []
    for occupied, row in zip(active, copies):
        # Assign contiguous gene IDs to each layer before relocating any clades.
        tips = []
        for species, n in enumerate(row):
            first = len(mapping)
            mapping.extend([species] * n)
            tips.append(shape(range(first, len(mapping)), rng) if n else None)
        blocks = clades.copy()
        if family == "mosaic":
            moved_sizes.extend(relocate(blocks, occupied, rng))
        layers.append(graft(graft(crown, blocks), tips))

    if family == "skew":
        layers = list(zip(layers[::2], layers[1::2]))
    counts = copies.sum(axis=0)
    if family == "skew" and (counts.min() != 1 or counts.max() <= 60):
        raise ValueError("Expected singleton and high-copy species")
    stats = {
        "copies_per_species": spread(counts),
        "singletons": int(np.count_nonzero(counts == 1)),
        "species_over_60_copies": int(np.count_nonzero(counts > 60)),
        "bursts": bursts,
        "extra_copies_per_burst": spread(extra),
        "species_per_layer": (active.sum(axis=1) * 25).tolist(),
        "genes_per_layer": copies.sum(axis=1).tolist(),
        "absent_clades_per_layer": (~active).sum(axis=1).tolist(),
        "cross_root_relocations": len(moved_sizes),
    }
    if moved_sizes:
        stats["species_per_relocated_subtree"] = spread(moved_sizes)
    return graft(crown, clades), shape(layers, rng), mapping, stats


def perturb(node, rng):
    """Apply scattered nearest-neighbor interchanges to the generating tree."""
    if isinstance(node, int):
        return node
    a, b = (perturb(child, rng) for child in node)
    if isinstance(a, tuple) and rng.random() < 0.06:
        return (a[0], b), a[1]
    return a, b


def describe(tree, labels, rng):
    depths, lengths, splits = [], {}, set()
    full = (1 << len(labels)) - 1

    def visit(node, depth):
        if isinstance(node, int):
            depths.append(depth)
            mask, text = 1 << node, labels[node]
        else:
            (a, left), (b, right) = (visit(child, depth + 1) for child in node)
            mask, text = a | b, f"({left},{right})"
            if 1 < mask.bit_count() < len(labels) - 1:
                # The two root edges encode the same split. Orient away from tip zero.
                splits.add(full ^ mask if mask & 1 else mask)
        if depth:
            lengths[node] = round(0.002 + 0.23 * rng.random() ** 4, 6)
            text += f":{lengths[node]:.6f}"
        return mask, text

    mask, text = visit(tree, 0)
    if mask != full or len(depths) != len(labels) or len(splits) != len(labels) - 3:
        raise ValueError("Invalid leaf set or unrooted split count")
    stats = {"depth_edges": spread(depths), "branch_length": spread(list(lengths.values()))}
    return (text + ";\n").encode(), splits, lengths, stats


def alignment(tree, lengths, datatype, seed):
    rng = np.random.default_rng(seed)
    sites, alphabet = PANELS[datatype]
    states = len(alphabet)
    rates = rng.permutation(np.repeat(RATES, sites // len(RATES)))
    scale = -rates * states / (states - 1)
    rows = np.empty((len(GENES), sites), dtype=np.uint8)

    def draw():
        return rng.integers(states, size=sites, dtype=np.uint8)

    def evolve(node, sequence):
        if isinstance(node, int):
            rows[node] = sequence
            return
        for child in node:
            keep = rng.random(sites) < np.exp(scale * lengths[child])
            evolve(child, np.where(keep, sequence, draw()))

    evolve(tree, draw())
    rows = np.frombuffer(alphabet, dtype=np.uint8)[rows]
    widths = rng.integers(sites // 100, sites // 16 + 1, len(rows))
    for row, width in zip(rows, widths):
        start = rng.integers(sites - width + 1)
        row[start:start + width] = ord("-")
    stats = {
        "sites": sites,
        "sites_per_rate": {str(r): sites // len(RATES) for r in RATES},
        "unique_patterns": len({column.tobytes() for column in rows.T}),
        "gap_cells": int(widths.sum()),
        "gap_fraction": float(widths.sum() / rows.size),
        "sequence_seed": seed,
    }
    fasta = b"".join(b">" + name.encode() + b"\n" + row.tobytes() + b"\n"
                     for name, row in zip(GENES, rows))
    return fasta, stats


def generate(root, family, seed):
    rng = np.random.default_rng(seed)
    species, truth, mapping, stats = family_trees(family, rng)
    files = {}
    files["species.nwk"], _, _, stats["species_tree"] = describe(species, SPECIES, rng)
    files["truth.nwk"], ref, lengths, stats["truth"] = describe(truth, GENES, rng)
    files["start.nwk"], start, _, stats["start"] = describe(perturb(truth, rng), GENES, rng)
    rf = len(ref ^ start)
    if rf < 200:
        raise ValueError(f"Starting unrooted RF too low for {family} ({rf})")
    files["mapping.tsv"] = ("gene\tspecies\n" + "".join(
        f"{gene}\t{SPECIES[s]}\n" for gene, s in zip(GENES, mapping))).encode()
    stats.update(family=family, tree_seed=seed, species=len(SPECIES), tips=len(mapping),
                 starting_unrooted_rf=rf, splits_per_gene_tree=len(ref))

    for i, datatype in enumerate(PANELS, 1):
        directory = root / f"{family}-{datatype}"
        files["alignment.fa"], sequence = alignment(truth, lengths, datatype, seed + i)
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
        report = dict(stats, **sequence, datatype=datatype, sha256=hashes)
        metadata = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        for name, data in {**files, "stats.json": metadata}.items():
            with (directory / name).open("xb") as out:
                out.write(data)
        print(f"{directory.name}  {len(mapping)} tips  {sequence['sites']} sites  RF {rf}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Parent directory for four new folders")
    root = parser.parse_args().out
    if root.exists() and not root.is_dir():
        parser.error(f"expected a directory at {root}")
    folders = [root / f"{family}-{datatype}" for family in SEEDS for datatype in PANELS]
    for path in folders:
        if os.path.lexists(path):
            parser.error(f"refusing to overwrite {path}")
    for path in folders:
        path.mkdir(parents=True)
    for family, seed in SEEDS.items():
        generate(root, family, seed)


if __name__ == "__main__":
    main()
