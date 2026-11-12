"""Construct opposite D/T histories with the same observed neighborhood tables."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import tempfile
import time


SPECIES = ("O", "R", "S", "D", "C")
HISTORIES = ("ancestral_duplication", "D_to_R", "R_to_D")


def ancestor(cassette):
    return {"source": ["source_left", *cassette, "source_right"],
            "target": ["target_left", "target_right"]}


def insert(genome, cassette):
    if genome["target"] != ["target_left", "target_right"]:
        raise ValueError("Insertion site is occupied")
    genome["target"][1:1] = cassette


def histories(cassette, history):
    genomes = {species: ancestor(cassette) for species in SPECIES}
    events = []
    if history == "ancestral_duplication":
        for species in ("R", "S", "D", "C"):
            insert(genomes[species], cassette)
        events.append(("D", "ingroup_stem", "source", "target"))
        for species in ("S", "C"):
            del genomes[species]["target"][1:-1]
            events.append(("L", species, "target"))
    else:
        donor, _, recipient = history.split("_")
        insert(genomes[donor], genomes[donor]["source"][1:-1])
        insert(genomes[recipient], genomes[donor]["target"][1:-1])
        events.extend([("D", donor, "source", "target"),
                       ("T", donor, recipient, "target")])
    for species in ("R", "D"):
        del genomes[species]["source"][1:-1]
        events.append(("L", species, "source"))
    return genomes, events


def write_table(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def inputs(folder, genomes):
    loci = []
    groups = []
    focals = []
    for species, genome in genomes.items():
        for contig, order in genome.items():
            for index, marker in enumerate(order):
                gene = f"{species}_{marker}"
                start = 100 * index + 1
                loci.append((species, species, gene, contig, start, start + 49, "+"))
                groups.append((species, gene, marker))
                if marker == "focal":
                    focals.append((gene, species))
    write_table(folder / "loci.tsv",
                ("species_id", "assembly_id", "gene_id", "seqid", "start", "end", "strand"), loci)
    write_table(folder / "groups.tsv", ("species_id", "gene_id", "group_id"), groups)
    write_table(folder / "focals.tsv", ("gene", "species"), focals)


def shared_adjacencies(path):
    profiles = {species: {} for species in SPECIES}
    with path.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            profile = profiles[row["species_id"]]
            if row["record_type"] == "focal":
                if row["status"] != "observed":
                    raise ValueError("Expected all five loci to be observed")
                profile[0] = "focal"
            else:
                profile[int(row["offset"])] = row["group_id"]
    adjacencies = {}
    for species, profile in profiles.items():
        ordered = [profile[i] for i in sorted(profile)]
        adjacencies[species] = set(zip(ordered, ordered[1:]))
    return sorted((adjacencies["R"] & adjacencies["D"]) -
                  (adjacencies["S"] | adjacencies["C"] | adjacencies["O"]))


def case(locuskit, root, cassette, history):
    folder = root / f"{len(cassette)}-{history}"
    folder.mkdir()
    genomes, events = histories(cassette, history)
    inputs(folder, genomes)
    command = [str(locuskit), "neighbors", "--window", "4", "--threads", "1",
               "--loci_tsv", "loci.tsv", "--groups_tsv", "groups.tsv",
               "--focal_tsv", "focals.tsv", "--out_file", "context.tsv"]
    row = {"cassette": cassette, "history": history, "events": events}
    started = time.monotonic()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        result = subprocess.run(command, cwd=folder, text=True, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired:
        row["status"] = "timeout"
    else:
        if result.returncode:
            row.update(status="failed", stderr=result.stderr)
        elif not (folder / "context.tsv").is_file():
            row["status"] = "missing"
        else:
            row.update(status="ok", derived=shared_adjacencies(folder / "context.tsv"),
                       sha256={path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                               for path in sorted(folder.glob("*.tsv"))})
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    row["wall_s"] = time.monotonic() - started
    row["cpu_s"] = used.ru_utime - usage.ru_utime + used.ru_stime - usage.ru_stime
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locuskit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    with tempfile.TemporaryDirectory(prefix="adjacency-counterexample-") as tmp:
        for cassette in (["focal"], ["u", "focal", "v"]):
            for history in HISTORIES:
                rows.append(case(args.locuskit.resolve(), Path(tmp), cassette, history))
    args.output.write_text(json.dumps({"species_tree": "(O,((R,S),(D,C)));", "rows": rows},
                                      indent=2) + "\n")
    if any(row["status"] != "ok" for row in rows):
        raise SystemExit("Incomplete witness; inspect all rows before drawing conclusions")
    for length in (1, 3):
        arms = [row for row in rows if len(row["cassette"]) == length]
        print(length, len({row["sha256"]["context.tsv"] for row in arms}),
              arms[0]["derived"])


if __name__ == "__main__":
    main()
