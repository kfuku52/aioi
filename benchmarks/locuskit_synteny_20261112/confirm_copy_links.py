"""Confirm matched-copy evidence on newly generated and degraded contexts."""

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess

from compare_copy_links import copy_links, pair
from run import GROUP_HEADER, LOCUS_HEADER, pick_anchor, synthetic_case


SEEDS = (713261001, 713926001)


def degrade(inputs, seed):
    rng = random.Random(seed + 82407)
    contigs = defaultdict(list)
    with (inputs / "loci.tsv").open(newline="") as stream:
        for row in csv.reader(stream, delimiter="\t"):
            if row[0] != "species_id":
                contigs[row[3]].append(row)
    masked = set()
    loci = []
    for name, contig in sorted(contigs.items()):
        focal = name.removeprefix("region_")
        ordered = sorted(contig, key=lambda row: int(row[4]))
        sides = (ordered[:4], ordered[5:])
        for row in sides[0] + sides[1]:
            if rng.random() < .20:
                masked.add(row[2])
        if rng.random() < .10:
            side = rng.randrange(2)
            del sides[side][slice(None, 2) if side == 0 else slice(-2, None)]
        if rng.random() < .10:
            selected = rng.choice(sides)
            offset = rng.randrange(len(selected) - 1)
            a, b = selected[offset:offset + 2]
            a[4:6], b[4:6] = b[4:6], a[4:6]
        if len(ordered) != 9 or ordered[4][2] != focal:
            raise ValueError(f"Unexpected simulation locus layout for {focal}")
        loci.extend(sides[0] + [ordered[4]] + sides[1])
    retained = {row[2] for row in loci} - masked
    groups = [line for line in (inputs / "groups.tsv").read_text().splitlines()[1:]
              if line.split("\t")[1] in retained]
    (inputs / "degraded-loci.tsv").write_text(LOCUS_HEADER + "".join(
        "\t".join(row) + "\n" for row in loci))
    (inputs / "degraded-groups.tsv").write_text(GROUP_HEADER + "".join(
        line + "\n" for line in groups))


def evidence(locuskit, inputs, case, mode):
    prefix = "degraded-" if mode == "degraded" else ""
    context = inputs / f"{prefix}context.tsv"
    subprocess.run([locuskit, "neighbors", "--window", "4",
                    "--focal_tsv", inputs / "mapping.tsv",
                    "--loci_tsv", inputs / f"{prefix}loci.tsv",
                    "--groups_tsv", inputs / f"{prefix}groups.tsv", "--out_file", context],
                   check=True, timeout=180, capture_output=True, text=True)
    mapping = json.loads((inputs / "mapping.json").read_text())
    rename = {g: g for g in mapping}
    predicted, usable = copy_links(context, mapping, rename, set())
    baseline, _ = pick_anchor(context, rename, mapping, sorted(mapping), .95)
    truth = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
    calls = {"copy_links": predicted,
             "single_anchor": {pair(*baseline[:2]): baseline[2] == "D"} if baseline else {}}
    return {"usable_species": usable, "context_sha256": hashlib.sha256(context.read_bytes()).hexdigest(),
            "evidence": {arm: [[*p, different, p in truth] for p, different in sorted(links.items())]
                         for arm, links in calls.items()}}


def generate(job):
    root, locuskit, batch, index = job
    output = root / str(batch)
    case = synthetic_case(output, index, {"synthetic": {"seed": SEEDS[batch], "sites": 100}})
    inputs = output / "inputs" / case["family"]
    degrade(inputs, case["seed"])
    return {"case": case, "batch": batch, **{
        mode: evidence(locuskit, inputs, case, mode) for mode in ("original", "degraded")}}


def summarize(rows):
    result = {}
    for mode, arm in product(("original", "degraded"), ("single_anchor", "copy_links")):
        families = [row[mode]["evidence"][arm] for row in rows]
        counts = Counter((different, truth) for links in families for _, _, different, truth in links)
        rng = random.Random(713261004)
        bootstrap = defaultdict(list)
        vectors = [Counter((d, t) for _, _, d, t in family) for family in families]
        for _ in range(10000):
            sample = Counter()
            for row in rng.choices(vectors, k=len(families)):
                sample.update(row)
            for label in (True, False):
                count = sample[label, label] + sample[label, not label]
                if count:
                    bootstrap[label].append(sample[label, label] / count)
        by_label = {}
        for label in (True, False):
            distribution = sorted(bootstrap[label])
            by_label["different" if label else "same"] = {
                "correct": counts[label, label], "wrong": counts[label, not label],
                "families": sum(any(d == label for _, _, d, _ in links) for links in families),
                "ci95": [distribution[int((len(distribution) - 1) * q)] for q in (.025, .975)]
                if distribution else None,
            }
        result[f"{mode}/{arm}"] = by_label
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("locuskit", type=Path)
    args = parser.parse_args()
    args.run.mkdir()
    for batch in range(len(SEEDS)):
        (args.run / str(batch) / "inputs").mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(generate, ((args.run, args.locuskit, batch, i)
                                       for batch in range(len(SEEDS)) for i in range(60))))
    summary = summarize(rows)
    (args.run / "evidence.json").write_text(json.dumps({"summary": summary, "rows": rows}) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
