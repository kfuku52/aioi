"""Audit reused physical synteny anchors and cluster bootstrap sensitivity."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from itertools import combinations, product
import json
from pathlib import Path

import numpy as np

from audit_fish_inputs import sha
from compare_copy_links import copy_links_from_rows, pair


METHODS = ("aioi_DTLX", "aioi_DTL", "aioi_DL", "GeneRax_DTL")


def read_json(path):
    with gzip.open(path, "rt") as stream:
        return json.load(stream)


def inspect(context, expected, outgroup):
    with context.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    mapping = {row["focal_id"]: row["species_id"] for row in rows if row["record_type"] == "focal"}
    by_species = defaultdict(list)
    for gene, species in sorted(mapping.items()):
        if gene != outgroup:
            by_species[species].append(gene)
    predicted, _ = copy_links_from_rows(rows, mapping, {gene: gene for gene in mapping}, {outgroup})
    observed = set()
    for left, right in combinations((genes for genes in by_species.values() if len(genes) == 2), 2):
        pairs = [pair(a, b) for a, b in product(left, right)]
        if all(item in predicted for item in pairs):
            same = sorted(item for item in pairs if not predicted[item])
            if len(same) != 2 or len(set(same[0] + same[1])) != 4:
                raise ValueError("Inconsistent copy links")
            observed.add((tuple(sorted(left + right)), same[0]))
    if observed != {(tuple(tips), tuple(side)) for tips, side in expected}:
        raise ValueError(f"Stored evidence changed for {context}")

    groups = {gene: (defaultdict(set), defaultdict(set)) for gene in mapping}
    window = set()
    for row in rows:
        gene = row["focal_id"]
        neighbor = row["neighbor_id"]
        if row["record_type"] == "focal" and row["seqid"]:
            window.add((row["species_id"], row["assembly_id"], gene))
        if not neighbor:
            continue
        physical = row["species_id"], row["assembly_id"], neighbor
        window.add(physical)
        if neighbor not in mapping and row["group_id"]:
            groups[gene][int(int(row["offset"]) > 0)][row["group_id"]].add(physical)

    supports = []
    for tips, first in sorted(observed):
        second = tuple(sorted(set(tips) - set(first)))
        anchors = set()
        for matching, opposite in ((first, second), (second, first)):
            excluded = {group for gene in opposite for side in groups[gene] for group in side}
            for left, right in zip(*(groups[gene] for gene in matching), strict=True):
                shared = (left.keys() & right.keys()) - excluded
                if not shared:
                    raise ValueError("A supported quartet has an empty flank")
                anchors.update(site for group in shared for site in left[group] | right[group])
        supports.append(anchors)
    return window, supports


def components(by_family):
    members = defaultdict(set)
    for family, loci in by_family.items():
        for locus in loci:
            members[locus].add(family)
    adjacent = {family: set() for family in by_family}
    for families in members.values():
        for family in families:
            adjacent[family].update(families)
    blocks = []
    remaining = set(by_family)
    while remaining:
        block = {min(remaining)}
        visit = list(block)
        for family in visit:
            new = adjacent[family] - block
            block.update(new)
            visit.extend(sorted(new))
        remaining.difference_update(block)
        blocks.append(sorted(block))
    return blocks, sum(len(families) > 1 for families in members.values())


def counts_by_family(ordinary):
    counts = {}
    for result in ordinary["results"]:
        rows = {row["method"]: row for row in result["rows"]}
        if len(rows) != 6 or any(row["status"] != "success" for row in rows.values()):
            raise ValueError("Expected complete six-method archive")
        counts[result["family"]] = np.array([[rows[method][key] for key in ("tp", "fp", "different_pairs")]
                                             for method in METHODS], dtype=np.int64)
    return counts


def bootstrap(blocks, counts):
    totals = np.array([sum(counts[family] for family in block) for block in blocks])
    rng = np.random.default_rng(20261113)
    index = rng.integers(0, len(blocks), (10_000, len(blocks)))

    def f1(values):
        denominator = values.sum(axis=-1)
        if np.any(denominator == 0):
            raise ValueError("Undefined bootstrap F1")
        return 200 * values[..., 0] / denominator

    estimate = f1(totals.sum(axis=0))
    samples = f1(totals[index].sum(axis=1))
    return {method: {"difference_pp": estimate[0] - estimate[i],
                     "percentile_ci_pp": np.percentile(samples[:, 0] - samples[:, i], [2.5, 97.5]).tolist()}
            for i, method in enumerate(METHODS[1:], 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("panel", "evidence", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    context_file = args.evidence / "fish-context-audit.json.gz"
    quartets_file = args.evidence / "fish-nni-full.json.gz"
    ordinary_file = args.evidence / "fish-ordinary.json.gz"
    panel_file = args.evidence / "fish-panel-audit.json.gz"
    expected_hashes = read_json(context_file)["results"]
    references_path = args.panel / "reference.json"
    if sha(references_path) != read_json(panel_file)["outputs"]["reference.json"]:
        raise ValueError("Reference mapping changed")
    references = json.loads(references_path.read_text())
    rows = read_json(quartets_file)["rows"]
    windows, anchors = {}, {}
    reuse_within_family = {}
    n_quartets = 0
    for row in rows:
        family = row["family"]
        context = args.panel / "families" / family / "context.tsv"
        if row["status"] != "success" or sha(context) != expected_hashes[family]["sha256"]:
            raise ValueError(f"Input mismatch for {family}")
        window, supports = inspect(context, row["evidence"], references[family]["outgroup"])
        windows[family] = window
        n_quartets += len(supports)
        if supports:
            counts = Counter(site for group in supports for site in group)
            anchors[family] = set(counts)
            reuse_within_family[family] = {"quartets": len(supports), "unique_anchors": len(counts),
                                          "reused_anchors": sum(count > 1 for count in counts.values())}
    counts = counts_by_family(read_json(ordinary_file))
    if set(counts) != windows.keys() or (len(windows), len(anchors), n_quartets) != (120, 65, 105):
        raise ValueError("Frozen fish inventory did not reproduce")
    anchor_blocks, shared_anchors = components(anchors)
    window_blocks, shared_windows = components(windows)
    result = {
        "inputs_sha256": {path.name: sha(path) for path in (context_file, quartets_file, ordinary_file, panel_file)},
        "supported_quartets": n_quartets,
        "anchors": {"families": len(anchors), "shared_loci": shared_anchors, "blocks": anchor_blocks,
                    "within_family": reuse_within_family},
        "windows": {"families": len(windows), "shared_loci": shared_windows, "blocks": window_blocks},
        "paired_delta": {"family_resampling": bootstrap([[family] for family in sorted(windows)], counts),
                         "window_block_resampling": bootstrap(window_blocks, counts)},
    }
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(), mtime=0))
    for key in ("anchors", "windows"):
        record = result[key]
        print(key, {"families": record["families"], "shared_loci": record["shared_loci"],
                    "blocks": len(record["blocks"]), "largest_block": max(map(len, record["blocks"]))})
    print(json.dumps(result["paired_delta"], indent=2))


if __name__ == "__main__":
    main()
