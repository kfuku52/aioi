"""Generate a fresh multicopy DTL/X1 panel and fit ordinary DTLX."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np

BENCHMARKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCHMARKS / "generax"))
sys.path.insert(0, str(BENCHMARKS / "natural_hgt_20261111"))
from dtlx_generate import forward_x1, jc_sequences
from event_accuracy import species_clades
from event_confidence_study import forward
from run_pilot import execute, make_command, sha
from trees import nj_start

SPECIES = "(((S0,S1),S2),((S3,S4),S5));"
INPUTS = ("species.nwk", "alignment.fasta", "mapping.tsv", "mapping.json", "initial.nwk")
RATES = {"duplication": .25, "transfer": .12, "loss": .35}


def generate(folder, index):
    seed = 911261110 + 10000 * index
    eta = 0. if index < 60 else .2
    rng = np.random.default_rng(seed)
    for attempt in range(1, 10001):
        h, events, mapping, origin = forward(SPECIES, RATES, rng)
        species_count = len(set(mapping.values()))
        if 6 <= len(mapping) <= 12 and 4 <= species_count < len(mapping):
            break
    else:
        raise RuntimeError("Synthetic family admission exhausted")
    species = species_clades(SPECIES)
    truth = []
    for event in events:
        if event["event"] == "D" and event.get("observed_children") == 2:
            sides = [sorted(events[child]["observed_genes"]) for child in event["children"]]
            truth.append([*sorted(sides), sorted(species[event["species_node"]])])
    blocks = []
    g = forward_x1(h, eta, np.random.default_rng(seed + 301), blocks)
    sequences = jc_sequences(g, 100, np.random.default_rng(seed + 701))
    folder.mkdir()
    (folder / "species.nwk").write_text(SPECIES + "\n")
    (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in mapping.items()))
    (folder / "mapping.json").write_text(json.dumps(mapping, sort_keys=True) + "\n")
    (folder / "alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g, s in sequences.items()))
    (folder / "initial.nwk").write_text(nj_start(sequences, seed + 100))
    return {"family": folder.name, "seed": seed, "eta": eta, "origin": origin, "attempt": attempt,
            "datatype": "dna", "model": "JC", "truth": truth, "true_x_count": len(blocks),
            "inputs": {name: sha(folder / name) for name in INPUTS}}


def fit(base, binary, case):
    inputs = base / "inputs" / case["family"]
    if {name: sha(inputs / name) for name in INPUTS} != case["inputs"]:
        raise RuntimeError("Synthetic inputs changed after sealing")
    output = base / "fit" / case["family"]
    output.mkdir()
    argv = make_command("aioi_DTLX", {"aioi": binary}, case, inputs, output, False)
    row = execute(argv, output)
    row.update(family=case["family"])
    if row["limit_reason"]:
        row["status"] = row["limit_reason"][0]
    elif row["exit_code"] == 0:
        run = output / "aioi.run.json"
        info = json.loads(run.read_text())
        if info["status"] != "success":
            raise RuntimeError("Unexpected native status")
        search = info["search"]
        count = search["evaluations"] + search["final_verification_evaluations"]
        count += (info["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
        if count > 500_000:
            raise RuntimeError("Exceeded total evaluation ceiling")
        row.update(status="success", total_evaluations=count, run_sha256=sha(run),
                   tree_sha256=sha(output / "aioi.gene_tree.nwk"))
    else:
        row["status"] = "partial" if row["exit_code"] == 6 else "failed"
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    base, binary = args.base.resolve(), args.binary.resolve()
    (base / "inputs").mkdir(parents=True, exist_ok=False)
    (base / "fit").mkdir()
    cases = [generate(base / "inputs" / f"sim-{i:03}", i) for i in range(120)]
    (base / "manifest.json").write_text(json.dumps({"binary_sha256": sha(binary), "cases": cases}, indent=2) + "\n")
    with ThreadPoolExecutor(max_workers=4) as pool, (base / "fit.jsonl").open("w") as stream:
        for row in pool.map(lambda case: fit(base, binary, case), cases):
            print(json.dumps(row), file=stream, flush=True)


if __name__ == "__main__":
    main()
