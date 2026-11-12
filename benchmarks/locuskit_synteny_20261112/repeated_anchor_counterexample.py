"""Compare repeated-anchor filtering under paired histories of focal-copy exchange."""

import argparse
from collections import Counter
import csv
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

from adjacency_counterexample import write_table
from compare_copy_links import copy_links_from_rows, pair


AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"
FOCALS = ("a0", "a1", "b0", "b1")
MAPPING = {gene: gene[0] for gene in FOCALS}
DIAMOND_SHA256 = "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4"


def proteins(seed):
    rng = random.Random(seed)
    ancestors = {}
    descendants = {}

    def mutate(sequence, changes):
        bases = list(sequence)
        for index in rng.sample(range(len(bases)), changes):
            bases[index] = rng.choice(AMINO_ACIDS.replace(bases[index], ""))
        return "".join(bases)

    def sequence(marker, species):
        if marker not in ancestors:
            ancestors[marker] = (mutate(ancestors["focal0"], 50) if marker == "focal1"
                                 else "".join(rng.choices(AMINO_ACIDS, k=200)))
        key = marker, species
        if key not in descendants:
            descendants[key] = mutate(ancestors[marker], 20)
        return descendants[key]

    # Allocate sequences in fixed order so paired interventions preserve every retained sequence.
    for marker in ["left0", "left1", "right0", "right1", "backup0", "focal0", "focal1",
                   *(f"private-{focal}-{side}" for focal, side in product(FOCALS, "LR"))]:
        for species in "ab":
            sequence(marker, species)
    return sequence


def inputs(folder, sequence, repeated, redundant):
    loci, fasta = [], []
    for focal, species in MAPPING.items():
        copy = focal[1]
        left = [f"private-{focal}-L"]
        if copy == "0" and redundant:
            left.append("backup0")
        left.append(f"left{copy}")
        if focal == "b0" and repeated:
            left.append("left0")
        right = [f"right{copy}", f"private-{focal}-R"]
        for offset, marker in enumerate(left + [None] + right, -len(left)):
            gene = focal if marker is None else f"{focal}_{offset:+d}"
            start = 1000 * (offset + 10) + 1
            loci.append((species, species, gene, f"slot_{copy}", start, start + 602, "+"))
            if marker is not None:
                fasta.append(f">{gene}\n{sequence(marker, species)}\n")
    write_table(folder / "loci.tsv",
                ("species_id", "assembly_id", "gene_id", "seqid", "start", "end", "strand"), loci)
    write_table(folder / "focals.tsv", ("gene", "species"), MAPPING.items())
    (folder / "neighbors.faa").write_text("".join(fasta))


def origin(focal, exchanged):
    copy = int(focal[1])
    return 1 - copy if exchanged and focal.startswith("b") else copy


def evaluate(folder, locuskit, env, sequence, seed, repeated, redundant, exchanged):
    folder.mkdir()
    inputs(folder, sequence, repeated, redundant)
    row = {"seed": seed, "repeated": repeated, "redundant": redundant, "exchanged": exchanged}
    command = [locuskit, "neighbors", "--window", "4", "--threads", "1", "--evalue_cutoff", "0.01",
               "--loci_tsv", "loci.tsv", "--focal_tsv", "focals.tsv",
               "--protein_fasta", "neighbors.faa", "--out_file", "context.tsv"]
    begin = time.monotonic()
    try:
        process = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return row | {"status": "timeout"}
    row["wall_s"] = time.monotonic() - begin
    if process.returncode:
        return row | {"status": "failed", "stderr": process.stderr}
    context = folder / "context.tsv"
    if not context.is_file():
        return row | {"status": "missing"}
    with context.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    repeated_groups = Counter((record["focal_id"], record["group_id"]) for record in rows
                              if record["record_type"] == "neighbor" and record["group_id"])
    expected_repeats = [("b0", 2)] if repeated else []
    if sorted((focal, count) for (focal, _), count in repeated_groups.items() if count > 1) != expected_repeats:
        return row | {"status": "invalid_grouping"}
    focal_sequences = "".join(sequence(f"focal{origin(focal, exchanged)}", focal[0]) for focal in FOCALS)
    truth = {pair(a, b): origin(a, exchanged) != origin(b, exchanged)
             for a, b in product(FOCALS[:2], FOCALS[2:])}
    baseline, n_baseline = copy_links_from_rows(rows, MAPPING, {gene: gene for gene in FOCALS}, set())
    candidate, n_candidate = copy_links_from_rows(rows, MAPPING, {gene: gene for gene in FOCALS}, set(),
                                                  unique_positive_anchors=True)
    if n_baseline != n_candidate or n_baseline != 2:
        return row | {"status": "invalid_pair_eligibility"}
    events = ["focal_duplication_before_speciation"]
    if exchanged:
        events.append("B_focal_copy_exchange")
    if repeated:
        events.append("B0_left_anchor_tandem_duplication")
    return row | {
        "status": "success",
        "events": events,
        "withheld_focal_sequence_sha256": hashlib.sha256(focal_sequences.encode()).hexdigest(),
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in sorted(folder.iterdir()) if path.is_file()},
        "true_links": [[*edge, label] for edge, label in sorted(truth.items())],
        "baseline": [[*edge, label, truth[edge]] for edge, label in sorted(baseline.items())],
        "candidate": [[*edge, label, truth[edge]] for edge, label in sorted(candidate.items())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("locuskit", "diamond", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    locuskit, diamond = args.locuskit.resolve(), args.diamond.resolve()
    if diamond.name != "diamond" or hashlib.sha256(diamond.read_bytes()).hexdigest() != DIAMOND_SHA256:
        raise ValueError("Unexpected DIAMOND binary")
    env = os.environ | {"PATH": f"{diamond.parent}{os.pathsep}{os.environ['PATH']}"}
    statuses = Counter()
    observations, rows = [], []
    deadline = time.monotonic() + 300
    with tempfile.TemporaryDirectory(prefix="repeated-anchor-counterexample-") as tmp:
        for seed in range(39101, 39113):
            sequence = proteins(seed)
            for repeated, redundant in product((False, True), repeat=2):
                pair_rows = []
                for exchanged in (False, True):
                    if time.monotonic() > deadline:
                        row = {"seed": seed, "repeated": repeated, "redundant": redundant,
                               "exchanged": exchanged, "status": "missing_budget"}
                    else:
                        row = evaluate(Path(tmp) / f"{seed}-{repeated}-{redundant}-{exchanged}",
                                       locuskit, env, sequence, seed, repeated, redundant, exchanged)
                    statuses[row["status"]] += 1
                    pair_rows.append(row)
                    rows.append(row)
                a, b = pair_rows
                if a["status"] == b["status"] == "success":
                    observation = {"seed": seed, "repeated": repeated, "redundant": redundant,
                                   "identical_observations": a["sha256"] == b["sha256"],
                                   "different_focal_sequences": (a["withheld_focal_sequence_sha256"] !=
                                                                 b["withheld_focal_sequence_sha256"]),
                                   "opposite_truth": all(x[:2] == y[:2] and x[2] != y[2]
                                                         for x, y in zip(a["true_links"], b["true_links"], strict=True)),
                                   "baseline_links": len(a["baseline"]), "candidate_links": len(a["candidate"])}
                    observations.append(observation)
    report = {"statuses": dict(statuses), "paired_observations": observations, "rows": rows,
              "diamond_sha256": DIAMOND_SHA256}
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"statuses": report["statuses"], "pairs": len(observations),
                      "linked_pairs_with_opposite_truth": sum(row["identical_observations"] and
                        row["opposite_truth"] and row["baseline_links"] > 0 for row in observations)}))


if __name__ == "__main__":
    main()
