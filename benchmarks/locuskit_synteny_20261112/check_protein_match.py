"""Check FASTA identifier validation on the sealed fish panel."""

import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from audit_fish_inputs import ASSEMBLIES, sha


def run(locuskit, panel, expected, fasta, root, env, require):
    root.mkdir()
    manifest = root / "jobs.tsv"
    manifest.write_text("focal_tsv\tout_file\n" + "".join(
        f"{panel / 'families' / family / 'mapping.tsv'}\t{family}.tsv\n" for family in sorted(expected)
    ))
    args = [str(locuskit), "neighbors-batch", "--manifest_tsv", str(manifest), "--loci_tsv",
            str(panel / "loci.tsv"), "--protein_fasta", str(fasta), "--window", "4", "--threads",
            "1", "--evalue_cutoff", "0.01"]
    if require:
        args.extend(["--require_protein_match", "--jobs", "2"])
    start = time.monotonic()
    try:
        result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        row = {"status": "timeout"}
    else:
        row = {"status": "success" if result.returncode == 0 else "failed",
               "returncode": result.returncode, "error": result.stderr.strip()}
    row.update(wall_s=time.monotonic() - start,
               outputs={path.stem: sha(path) for path in sorted(root.glob("*.tsv"))
                        if path != manifest})
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("locuskit", "diamond", "release", "panel", "audit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    panel = args.panel.resolve()
    inventory = json.loads((panel / "audit.json").read_text())
    with gzip.open(args.audit, "rt") as stream:
        expected = {name: row["sha256"] for name, row in json.load(stream)["results"].items()}
    if len(expected) != 120:
        raise ValueError("Expected the 120 sealed families")
    for name in ("loci.tsv", "proteins.faa", *(f"families/{family}/mapping.tsv" for family in expected)):
        if sha(panel / name) != inventory["outputs"][name]:
            raise ValueError(f"Changed input {name}")
    diamond = args.diamond.resolve()
    if sha(diamond) != "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4":
        raise ValueError("Wrong DIAMOND build")
    env = os.environ | {"PATH": f"{diamond.parent}{os.pathsep}{os.environ['PATH']}"}
    with tempfile.TemporaryDirectory(prefix="locuskit-fish-require-match-") as temp:
        root = Path(temp)
        raw = root / "raw.faa.gz"
        with raw.open("wb") as output:
            for taxon, (stem, assembly) in ASSEMBLIES.items():
                path = args.release / f"{stem}.{assembly}.pep.all.fa.gz"
                if sha(path) != inventory["inputs"]["proteins"][taxon]:
                    raise ValueError(f"Changed raw protein file {path}")
                with path.open("rb") as source:
                    shutil.copyfileobj(source, output)
        inputs = (args.locuskit.resolve(), panel, expected)
        normalized = panel / "proteins.faa"
        rows = {
            "normalized_control": run(*inputs, normalized, root / "control", env, False),
            "normalized_required": run(*inputs, normalized, root / "required", env, True),
            "raw_required": run(*inputs, raw, root / "raw", env, True),
        }
        raw_sha256 = sha(raw)
    args.output.write_bytes(gzip.compress((json.dumps({"rows": rows, "raw_sha256": raw_sha256,
                                                       "panel_sha256": sha(panel / "audit.json")},
                                                      sort_keys=True) + "\n").encode(), mtime=0))
    for name, row in rows.items():
        print(name, row["status"], len(row["outputs"]), row.get("error"))
    assert all(rows[arm]["status"] == "success" and rows[arm]["outputs"] == expected
               for arm in ("normalized_control", "normalized_required"))
    failed = rows["raw_required"]
    assert failed["returncode"] == 2 and not failed["outputs"] and "no FASTA IDs match" in failed["error"]


if __name__ == "__main__":
    main()
