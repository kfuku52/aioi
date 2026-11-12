"""Separate ranking and threshold effects in the archived quartet diagnosis."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path


def classify(values):
    concordant, crossed, third = values
    if crossed < max(concordant, third):
        return "lower_rank"
    if crossed == max(concordant, third):
        return "tied_best"
    return "detected" if crossed - concordant >= 2 else "best_below_threshold"


def audit(document):
    if len(document["rows"]) != 5760 or document["statuses"] != {"success": 5760}:
        raise ValueError("Expected complete section 42 archive")
    output = defaultdict(lambda: {"single_rate": Counter(), "two_rates": Counter(),
                                  "upper_boundary": Counter()})
    for row in document["rows"]:
        if row["status"] != "success":
            raise ValueError("An archived result did not succeed")
        if row["profile"] != "unequal" or row["internal"] != 0.04:
            continue
        key = row["generator"], row["sites"], row["swapped"]
        item = output[key]
        single = classify(row["baseline_likelihoods"])
        mixture = classify(row["mixture_likelihoods"])
        if (row["baseline"], row["candidate"]) != (single == "detected", mixture == "detected"):
            raise ValueError(f"Stored call differs for {key}, family {row['family']}")
        item["single_rate"][single] += 1
        item["two_rates"][mixture] += 1
        if row["deltas"][1] >= 0.98 - 1e-7:
            item["upper_boundary"][mixture] += 1
    records = []
    for (generator, sites, swapped), item in sorted(output.items()):
        if any(sum(item[arm].values()) != 120 for arm in ("single_rate", "two_rates")):
            raise ValueError("Expected 120 families per arm")
        records.append({"generator": generator, "sites": sites, "swapped": swapped, **item})
    if len(records) != 12:
        raise ValueError("Expected six paired conditions")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = args.input.read_bytes()
    report = {"input_sha256": hashlib.sha256(payload).hexdigest(),
              "conditions": audit(json.loads(gzip.decompress(payload)))}
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
