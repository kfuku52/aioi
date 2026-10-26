#!/usr/bin/env python3
"""Post-timing schema, output inventories and independent sequence likelihoods."""
import argparse
import collections
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f
from conditions_verify import independent_sequence
from edge_speed_aa_verify import independent, fasta
import jsonschema


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    a = p.parse_args()
    out = a.directory.resolve()
    schema = f.read(ROOT / "schemas/run.schema.json")
    cli = f.read(out / "cli/attempts.json")
    five = f.read(out / "five/results.json")
    assert len(cli) == 160 and len(five) == 560
    cache, maximum, checks = {}, 0., collections.Counter()
    for row in [*cli, *five]:
        if row["status"] != "success":
            continue
        folder = Path(row["folder"]) if "variant" in row else out / "five-cache/runs" / row["key"]
        if "variant" in row:
            assert f.inventory(folder) == row["output_inventory"]
            checks["cli_output_inventories"] += 1
        if not row["method"].startswith("aioi"):
            continue
        record = f.read(folder / "aioi.run.json")
        tree = folder / "aioi.gene_tree.nwk"
        jsonschema.validate(record, schema)
        model, alignment = record["model"], Path(record["inputs"]["alignment"]["path"])
        key = f.digest(dict(tree=f.sha(tree), model=model, alignment=f.sha(alignment)))
        if key not in cache:
            cache[key] = independent(tree.read_text(), fasta(alignment), model) if model["datatype"] == "aa" else independent_sequence(record, tree)
        difference = abs(cache[key] - record["scores"]["log_sequence"])
        assert difference < 1e-7, (row, difference)
        maximum = max(maximum, difference)
        checks["schema_and_independent_sequence"] += 1
    for phase in ("release", "scalar"):
        assert f.read(out / phase / "receipt.json")["status"] == "pass"
    assert f.read(out / "cli/receipt.json")["status"] == "passed"
    assert f.read(out / "five-audit.json")["status"] == "verified"
    f.dump(out / "sequence-audit.json", dict(status="pass", checks=dict(checks),
        maximum_absolute_sequence_error=maximum, independent_states=len(cache),
        cli_statuses=dict(collections.Counter(r["status"] for r in cli)),
        five_statuses=dict(collections.Counter(r["status"] for r in five))))


if __name__ == "__main__":
    main()
