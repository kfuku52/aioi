"""Evaluate the effect of losing one physical neighbor protein at a time."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import time

from compare_copy_links import copy_links, copy_links_from_rows, pair


def compare(original, masked, labels):
    added = masked.keys() - original.keys()
    removed = original.keys() - masked.keys()
    flipped = {edge for edge in original.keys() & masked.keys() if original[edge] != masked[edge]}
    wrong = {edge for edge, value in masked.items() if edge in labels and labels[edge] != value}
    correct = {edge for edge, value in masked.items() if edge in labels and labels[edge] == value}
    return {"added": len(added), "removed": len(removed), "flipped": len(flipped),
            "wrong": len(wrong), "newly_wrong": len(wrong & (added | flipped)),
            "correct": len(correct), "unlabeled": len(masked.keys() - labels.keys()),
            "abstained": len(labels.keys() - masked.keys())}


def case_run(cohort, case, record):
    family = case["family"]
    deadline = time.monotonic() + 180
    context = cohort / "results" / family / "context/context.tsv"
    if not context.is_file():
        return {"family": family, "status": "missing"}
    digest = hashlib.sha256(context.read_bytes()).hexdigest()
    if record["status"] != "success" or digest != record["context_sha256"]:
        return {"family": family, "status": "invalid_baseline"}
    mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
    rename = {original: gene for gene, original in case["genes"].items()}
    outgroups = set(case["outgroups"])
    labels = {pair(a, b): truth for a, b, truth in case["reference"]}
    with context.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    full, _ = copy_links(context, mapping, rename, outgroups)

    def score(source, *, complete):
        return copy_links_from_rows(source, mapping, rename, outgroups,
                                    require_complete=complete)[0]

    assert full == score(rows, complete=False)
    result = {"family": family, "status": "success",
              "full": {"baseline": compare(full, full, labels),
                       "candidate": compare(full, score(rows, complete=True), labels)},
              "masks": []}
    loci = {(r["species_id"], r["neighbor_id"]) for r in rows
            if r["record_type"] == "neighbor" and r["neighbor_id"] not in rename and r["group_id"]}
    for taxon, neighbor in sorted(loci):
        if time.monotonic() > deadline:
            result["status"] = "timeout"
            result["missing_masks"] = len(loci) - len(result["masks"])
            break
        masked = [r | {"group_id": "", "group_size": ""}
                  if r["record_type"] == "neighbor" and (r["species_id"], r["neighbor_id"]) == (taxon, neighbor)
                  else r for r in rows]
        result["masks"].append({
            "locus": [taxon, neighbor],
            "baseline": compare(full, score(masked, complete=False), labels),
            "candidate": compare(full, score(masked, complete=True), labels),
        })
    return result


def summarize(rows):
    out = {"statuses": dict(Counter(row["status"] for row in rows))}
    for arm in ("baseline", "candidate"):
        successful = [row for row in rows if row["status"] == "success"]
        full = Counter()
        masked = Counter()
        newly_wrong_families = set()
        changed_families = set()
        for row in successful:
            full.update(row["full"][arm])
            for item in row["masks"]:
                counts = item[arm]
                masked.update(counts)
                if counts["newly_wrong"]:
                    newly_wrong_families.add(row["family"])
                if counts["added"] or counts["flipped"]:
                    changed_families.add(row["family"])
        out[arm] = {"full": dict(full), "masked": dict(masked),
                    "masks": sum(len(row["masks"]) for row in successful),
                    "newly_wrong_families": sorted(newly_wrong_families),
                    "families_with_addition_or_flip": len(changed_families)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = json.loads((args.cohort / "manifest.json").read_text())["cases"]
    records = {row["family"]: row["context"] for row in map(
        json.loads, (args.cohort / "results.jsonl").read_text().splitlines())}
    if len(cases) != 158 or {case["family"] for case in cases} != records.keys():
        raise ValueError("Wrong frozen yeast inventory")
    rows = [case_run(args.cohort, case, records[case["family"]]) for case in cases]
    summary = summarize(rows)
    args.output.write_bytes(gzip.compress((json.dumps({"summary": summary, "rows": rows},
                                                       sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
