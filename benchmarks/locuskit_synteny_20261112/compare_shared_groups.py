"""Benchmark reuse of provided fish atlas and yeast pillar groups in LOCUSKIT."""

import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import pstats
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import zlib

from audit_fish_inputs import sha
from compare_indexed_hits import panel


def atlas_members(path):
    with tarfile.open(path, "r:bz2") as archive:
        with archive.extractfile("output/comparative_atlas.tsv") as stream:
            for line in stream:
                group, genes, _ = line.decode().rstrip("\n").split("\t")
                yield group, genes.split()


def pillar_members(path):
    with sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True) as db:
        checksum, blob = db.execute(
            "SELECT o.sha256, o.data_zlib FROM acquisitions a JOIN objects o USING(sha256) "
            "WHERE a.name = 'YGOB-v7-Pillars.tab' ORDER BY a.id DESC LIMIT 1"
        ).fetchone()
    data = zlib.decompress(blob)
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError("YGOB source checksum does not match the acquisition inventory")
    for number, line in enumerate(data.decode().splitlines(), 1):
        yield f"pillar{number:05}", line.split("\t")


def prepare(root, loci, focals, memberships):
    root.mkdir()
    species = {}
    with loci.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            gene = row["gene_id"]
            if gene in species:
                raise ValueError(f"Ambiguous gene ID {gene} in {loci}")
            species[gene] = row["species_id"]
    groups = defaultdict(set)
    for group, genes in memberships:
        for gene in genes:
            if gene in species:
                groups[gene].add(group)
    group_path = root / "groups.tsv"
    with group_path.open("w") as out:
        out.write("species_id\tgene_id\tgroup_id\n")
        for gene, group in sorted(groups.items()):
            if len(group) == 1:
                out.write(f"{species[gene]}\t{gene}\t{next(iter(group))}\n")
    manifest = root / "jobs.tsv"
    focal_hashes = {}
    with manifest.open("w") as out:
        out.write("focal_tsv\tout_file\n")
        for focal in sorted(focals):
            out.write(f"{focal}\tprofile/{focal.parent.name}.tsv\n")
            focal_hashes[focal.parent.name] = sha(focal)
    return manifest, group_path, sum(len(group) == 1 for group in groups.values()), focal_hashes


def profile(manifest, loci, groups, source):
    profile_file = manifest.parent / "baseline.prof"
    command = [sys.executable, "-m", "cProfile", "-o", profile_file, "-m", "locuskit",
               "neighbors-batch", "--manifest_tsv", manifest, "--loci_tsv", loci,
               "--groups_tsv", groups, "--window", "4", "--jobs", "1"]
    subprocess.run(command, env=os.environ | {"PYTHONPATH": str(source)}, check=True, timeout=180)
    stats = pstats.Stats(str(profile_file))
    (group_stats,) = [v for (path, _, fn), v in stats.stats.items()
                      if path.endswith("/locuskit/neighbors.py") and fn == "read_groups"]
    return {"group_calls": group_stats[1], "group_cumulative_s": group_stats[3],
            "total_s": stats.total_tt, "group_sha256": sha(groups)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("fish", "atlas", "yeast", "ygob", "baseline", "candidate", "output"):
        parser.add_argument("--" + name, required=name != "candidate", type=Path)
    args = parser.parse_args()
    reports = {"python": sys.version, "platform": platform.platform(), "panels": {}}
    datasets = {
        "fish": (args.fish / "loci.tsv", (args.fish / "families").glob("*/mapping.tsv"),
                 atlas_members(args.atlas), 120),
        "yeast": (args.yeast / "yeast/loci.tsv", (args.yeast / "inputs").glob("*/physical-focals.tsv"),
                  pillar_members(args.ygob), 158),
    }
    with tempfile.TemporaryDirectory(prefix="locuskit-batch-groups-") as temp:
        for name, (loci, focals, groups, count) in datasets.items():
            root = Path(temp) / name
            manifest, group_path, group_rows, focal_hashes = prepare(root, loci, focals, groups)
            if len(focal_hashes) != count:
                raise ValueError(f"Unexpected family inventory in {name}")
            if args.candidate:
                sources = {"baseline": args.baseline.resolve(), "candidate": args.candidate.resolve()}
                result = panel(root, manifest, loci, group_path, count, sources, "--groups_tsv")
                result["group_sha256"] = result.pop("hits_sha256")
            else:
                result = profile(manifest, loci, group_path, args.baseline.resolve())
            reports["panels"][name] = result | {"group_rows": group_rows, "focal_hashes": focal_hashes}
            print(name, {key: value for key, value in result.items() if key not in ("pairs", "parallel")},
                  flush=True)
    args.output.write_bytes(gzip.compress((json.dumps(reports, sort_keys=True) + "\n").encode(), mtime=0))


if __name__ == "__main__":
    main()
