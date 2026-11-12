"""Check evidence from matched copies in two species without fitting a tree."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path


def pair(a, b):
    return tuple(sorted((a, b)))


def has_block(left, right):
    """Check for two distinct, uniquely mapped flanking groups."""
    same_side = set()
    for group in left.keys() & right.keys():
        if len(left[group]) == len(right[group]) == 1:
            (a,), (b,) = left[group], right[group]
            if a == b and a[1] in {"+", "-"}:
                same_side.add(a[0])
    return same_side == {-1, 1}


def reference_predictions(groups, usable, mapping, candidates):
    votes = defaultdict(set)
    for left, right in usable:
        assignments = {}
        support = defaultdict(set)
        for gene in candidates:
            if mapping[gene] == mapping[left]:
                continue
            matches = []
            for reference, alternative in ((left, right), (right, left)):
                alternative_groups = set.union(*groups[alternative])
                if all((query & side) - alternative_groups for query, side in
                       zip(groups[gene], groups[reference], strict=True)):
                    matches.append(reference)
            if len(matches) == 1:
                assignments[gene] = matches[0]
                support[matches[0]].add(mapping[gene])
        if min(len(support[left]), len(support[right])) >= 2:
            for a, b in combinations(assignments, 2):
                if mapping[a] != mapping[b]:
                    votes[pair(a, b)].add(assignments[a] != assignments[b])
    return {p: next(iter(values)) for p, values in votes.items() if len(values) == 1}


def copy_links(context, mapping, rename, outgroups, *, require_block=False,
               allow_single_copy_queries=False):
    with context.open(newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        return copy_links_from_rows(rows, mapping, rename, outgroups, require_block=require_block,
                                    allow_single_copy_queries=allow_single_copy_queries)


def copy_links_from_rows(rows, mapping, rename, outgroups, *, require_block=False,
                         allow_single_copy_queries=False, require_complete=False,
                         unique_positive_anchors=False):
    species = defaultdict(list)
    for gene, taxon in sorted(mapping.items()):
        if gene not in outgroups:
            species[taxon].append(gene)
    groups = {g: (set(), set()) for g in mapping}
    neighbors = defaultdict(set)
    positions = defaultdict(lambda: defaultdict(list))
    orientation = {}
    observed = set()
    incomplete = set()
    anchor_loci = defaultdict(lambda: defaultdict(set))
    for row in rows:
        gene = rename[row["focal_id"]]
        if row["record_type"] == "focal":
            if row["status"] == "observed":
                observed.add(gene)
                orientation[gene] = row["strand"]
        else:
            neighbor = row["neighbor_id"]
            neighbors[gene].add(neighbor)
            if neighbor in rename:
                continue
            if not row["group_id"]:
                incomplete.add(gene)
                continue
            side = 1 if int(row["offset"]) > 0 else -1
            groups[gene][int(side > 0)].add(row["group_id"])
            if unique_positive_anchors:
                anchor_loci[gene][row["group_id"]].add(neighbor)
            if require_block:
                focal, strand = orientation.get(gene), row["strand"]
                relative = None
                if focal in {"+", "-"} and strand in {"+", "-"}:
                    relative = "+" if focal == strand else "-"
                positions[gene][row["group_id"]].append((side, relative))
    if require_complete:
        observed.difference_update(incomplete)
    physical = {new: old for old, new in rename.items()}
    usable = []
    for genes in species.values():
        if len(genes) != 2 or not set(genes) <= observed:
            continue
        a, b = genes
        if (min(map(len, groups[a] + groups[b])) < 2
                or neighbors[a] & neighbors[b]
                or physical[a] in neighbors[b] or physical[b] in neighbors[a]):
            continue
        usable.append(genes)

    if allow_single_copy_queries:
        return reference_predictions(groups, usable, mapping, observed - set(outgroups)), len(usable)

    # A repeated group stays visible when checking the opposite copy.
    positive_groups = groups
    if unique_positive_anchors:
        positive_groups = {
            gene: tuple({group for group in side if len(anchor_loci[gene][group]) == 1} for side in sides)
            for gene, sides in groups.items()
        }

    def supports(a, b, a_other, b_other):
        other = set.union(*groups[a_other], *groups[b_other])
        return all((x & y) - other for x, y in zip(positive_groups[a], positive_groups[b], strict=True))

    votes = defaultdict(set)
    for (a, a_other), (b, b_other) in combinations(usable, 2):
        straight = supports(a, b, a_other, b_other) and supports(b_other, a_other, b, a)
        crossed = supports(a, b_other, a_other, b) and supports(a_other, b, a, b_other)
        if straight != crossed:
            votes[pair(a, b)].add(not straight)
            votes[pair(a_other, b_other)].add(not straight)
            votes[pair(a, b_other)].add(straight)
            votes[pair(a_other, b)].add(straight)
    predictions = {p: next(iter(v)) for p, v in votes.items() if len(v) == 1}
    if require_block:
        with_block = {mapping[a] for a, b in usable if has_block(positions[a], positions[b])}
        predictions = {p: d for p, d in predictions.items()
                       if not d or any(mapping[g] in with_block for g in p)}
    return predictions, len(usable)


def audit(cohort, synthetic, *, require_block=False):
    cases = json.loads((cohort / "manifest.json").read_text())["cases"]
    records = {}
    for line in (cohort / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["family"] in records:
            raise ValueError(f"Duplicate context {row['family']}")
        records[row["family"]] = row["context"]
    rows = []
    totals = defaultdict(Counter)
    for case in cases:
        if synthetic and not ("truth_D" in case and case["mode"] == "full"):
            continue
        family = case["family"]
        record = records[family]
        mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
        rename = ({g: g for g in mapping} if synthetic
                  else {source: g for g, source in case["genes"].items()})
        if synthetic:
            truth = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
            labels = {pair(a, b): pair(a, b) in truth for a, b in combinations(mapping, 2)
                      if mapping[a] != mapping[b]}
        else:
            labels = {pair(a, b): different for a, b, different in case["reference"]}
        context = cohort / "results" / family / "context/context.tsv"
        if record["status"] != "success" or (
            hashlib.sha256(context.read_bytes()).hexdigest() != record["context_sha256"]
        ):
            raise ValueError(f"Unverified context {family}")
        predicted, usable = copy_links(context, mapping, rename, set(case.get("outgroups", ())),
                                       require_block=require_block)
        anchor = record["anchor"]
        baseline = {pair(*anchor[:2]): anchor[2] == "D"} if anchor else {}
        rows.append({"family": family, "usable_species": usable, "labels": len(labels),
                     "links": [[*key, different, labels.get(key)]
                               for key, different in sorted(predicted.items())]})
        for arm, calls in (("copy_links", predicted), ("single_anchor", baseline)):
            totals[arm]["families"] += 1
            totals[arm]["families_with_calls"] += bool(calls)
            totals[arm]["calls"] += len(calls)
            totals[arm]["labeled_available"] += len(labels)
            totals[arm]["labeled_abstained"] += len(labels.keys() - calls.keys())
            totals[arm]["labeled_families_with_calls"] += bool(calls.keys() & labels.keys())
            for key, value in calls.items():
                label = "different" if value else "same"
                outcome = ("unlabeled" if key not in labels
                           else "correct" if labels[key] == value else "wrong")
                totals[arm][f"{label}_{outcome}"] += 1
    if len(rows) != (60 if synthetic else 158):
        raise ValueError("Incorrect cohort size")
    return {"totals": totals, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("synthetic", type=Path)
    parser.add_argument("yeast", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--require-block", action="store_true")
    args = parser.parse_args()
    result = {"synthetic": audit(args.synthetic, True, require_block=args.require_block),
              "yeast": audit(args.yeast, False, require_block=args.require_block)}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({cohort: r["totals"] for cohort, r in result.items()}, indent=2))


if __name__ == "__main__":
    main()
