"""Verify protein ID export against the sealed fish neighborhood inputs."""

import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from audit_fish_inputs import ASSEMBLIES, sha
from prepare_fish_panel import proteins


def sequences(path):
    records = {}
    with path.open() as stream:
        for line in stream:
            if line.startswith(">"):
                key = line[1:].strip()
                if key in records:
                    raise ValueError(f"Duplicate sequence {key}")
                records[key] = []
            else:
                records[key].append(line.strip())
    return {key: "".join(pieces).rstrip("*") for key, pieces in records.items()}


def prepare(release, panel, root, hashes):
    reference = sequences(panel / "proteins.faa")
    sources = []
    aliases = {}
    for taxon, (stem, assembly) in ASSEMBLIES.items():
        source = release / f"{stem}.{assembly}.pep.all.fa.gz"
        if sha(source) != hashes[taxon]:
            raise ValueError(f"Unexpected protein file {source}")
        sources.append(source)
        for gene, (protein, sequence) in proteins(source).items():
            if gene in reference:
                if protein in aliases or sequence != reference[gene]:
                    raise ValueError(f"Representative selection disagrees for {gene}")
                aliases[protein] = gene
    if len(aliases) != len(reference) or set(aliases.values()) != reference.keys():
        raise ValueError("Did not reproduce the reference sequence inventory")
    alias_path = root / "aliases.tsv"
    alias_path.write_text("protein_id\tgene_id\n" +
                          "".join(f"{protein}\t{gene}\n" for protein, gene in sorted(aliases.items())))
    return sources, alias_path, reference


def run(command, env):
    result = subprocess.run(["/usr/bin/time", "-lp", *map(str, command)], env=env,
                            capture_output=True, text=True, timeout=180, check=True)
    stderr = result.stderr
    result = {key: float(re.search(rf"^{key}\s+(\d+\.\d+)$", stderr, re.M)[1])
              for key in ("real", "user", "sys")}
    result["rss_bytes"] = int(re.search(r"(\d+)\s+maximum resident set size", stderr)[1])
    return result


def batch(locuskit, panel, env, fasta, root, expected):
    root.mkdir()
    jobs = root / "jobs.tsv"
    names = sorted(expected)
    jobs.write_text("focal_tsv\tout_file\n" + "".join(
        f"{panel / 'families' / name / 'mapping.tsv'}\t{name}.tsv\n" for name in names))
    timing = run([locuskit, "neighbors-batch", "--manifest_tsv", jobs, "--loci_tsv",
                  panel / "loci.tsv", "--protein_fasta", fasta, "--window", "4",
                  "--threads", "1", "--evalue_cutoff", "0.01"], env)
    rows = {}
    for name in names:
        output = root / f"{name}.tsv"
        with output.open() as stream:
            data = list(csv.DictReader(stream, delimiter="\t"))
        rows[name] = {"sha256": sha(output), "rows": len(data),
                      "grouped_neighbors": sum(row["record_type"] == "neighbor" and bool(row["group_id"])
                                               for row in data)}
    return {"timing": timing, "families": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("locuskit", "diamond", "release", "panel", "audit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    panel = args.panel.resolve()
    inventory = json.loads((panel / "audit.json").read_text())
    for name in ("loci.tsv", "proteins.faa"):
        if sha(panel / name) != inventory["outputs"][name]:
            raise ValueError(f"Unexpected panel input {name}")
    with gzip.open(args.audit, "rt") as stream:
        expected = {name: row["sha256"] for name, row in json.load(stream)["results"].items()}
    if len(expected) != 120:
        raise ValueError("Expected the 120 sealed families")
    for family in expected:
        path = f"families/{family}/mapping.tsv"
        if sha(panel / path) != inventory["outputs"][path]:
            raise ValueError(f"Changed focal input {family}")
    diamond_sha = sha(args.diamond)
    if diamond_sha != "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4":
        raise ValueError("Wrong DIAMOND build")
    env = os.environ | {"PATH": f"{args.diamond.resolve().parent}{os.pathsep}{os.environ['PATH']}"}
    with tempfile.TemporaryDirectory(prefix="locuskit-fish-map-proteins-") as temp:
        root = Path(temp)
        sources, aliases, reference = prepare(args.release.resolve(), panel, root,
                                              inventory["inputs"]["proteins"])
        raw = root / "raw.faa.gz"
        with raw.open("wb") as out:
            for source in sources:
                with source.open("rb") as stream:
                    shutil.copyfileobj(stream, out)
        mapped = root / "mapped.faa"
        map_args = [argument for source in sources for argument in ("--protein_fasta", source)]
        export = run([args.locuskit, "map-proteins", *map_args, "--aliases_tsv", aliases,
                      "--out_file", mapped], env)
        sequence_match = sequences(mapped) == reference
        result = {"map_timing": export, "sequences": len(reference), "aliases_sha256": sha(aliases),
                  "sequence_match_ignoring_terminal_stop": sequence_match,
                  "diamond_sha256": diamond_sha, "panel_sha256": sha(panel / "audit.json"),
                  "raw": batch(args.locuskit, panel, env, raw, root / "raw", expected),
                  "mapped": batch(args.locuskit, panel, env, mapped, root / "mapped", expected)}
    for arm in ("raw", "mapped"):
        families = result[arm]["families"]
        result[arm]["expected_matches"] = sum(row["sha256"] == expected[name]
                                               for name, row in families.items())
        result[arm]["grouped_neighbors"] = sum(row["grouped_neighbors"] for row in families.values())
        result[arm]["success"] = len(families)
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps({key: {field: val for field, val in result[key].items() if field != "families"}
                      for key in ("raw", "mapped")}, indent=2))
    if not sequence_match or result["mapped"]["expected_matches"] != len(expected):
        raise SystemExit("Did not reproduce the frozen normalized input")


if __name__ == "__main__":
    main()
