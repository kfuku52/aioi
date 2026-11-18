"""Fresh, paired six-method normal searches with full event signatures."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rare_transfer_gate_20261113"))
from run import METHODS, counts, fit, generax_events, native_events, sha
from dcs_confirmation import SPECIES, forward, forward_x1, jc_sequences, nj_start
from dtlx_generate import newick
from event_accuracy import truth_events
import dated_expanded_common as dated

REGIMES = ("DL", "DTL", "DTLX", "ILS")


def generate(group, index, path):
    regime = REGIMES[group]
    seed = 851811000 + 100000 * group + index * 37
    rng = np.random.default_rng(seed)
    rand = random.Random(seed)
    large = index % 4 >= 2
    sites = (80, 240)[index % 2]
    species = SPECIES
    attempts = 1
    if regime == "ILS":
        species_nodes, root = dated.species_tree(10 if large else 6, rand)
        species = dated.species_nw(species_nodes, root)
        genealogy = dated.msc(species_nodes, root, rand)
        lengths = dated.gene_lengths(genealogy, rand)
        tree = dated.nw(genealogy, lengths)
        seq = dated.sequences(genealogy, lengths, rand, sites)
        mapping = {gene: gene for gene in seq}
        truth = {k: [] for k in ("D", "T", "T2", "X", "Lobs")}
    else:
        rates = dict(duplication=0.25, loss=0.35, transfer=0.12 if group else 0.0)
        low, high = (9, 12) if large else (6, 8)
        for attempts in range(1, 10001):
            h, events, mapping, _ = forward(species, rates, rng)
            if low <= len(mapping) <= high and len(set(mapping.values())) >= 4:
                break
        else:
            raise ValueError("Size/species admission exhausted")
        blocks = []
        g = (
            forward_x1(h, 0.2, np.random.default_rng(seed + 301), blocks)
            if regime == "DTLX"
            else h
        )
        seq = jc_sequences(g, sites, np.random.default_rng(seed + 701))
        tree = newick(g)
        truth = truth_events(species, {"events": events}, blocks)
    family = f"{regime}-{index:03d}"
    files = {
        "species.nwk": species + "\n",
        "mapping.json": json.dumps(mapping, sort_keys=True),
        "mapping.tsv": "gene\tspecies\n"
        + "".join(f"{g}\t{s}\n" for g, s in sorted(mapping.items())),
        "alignment.fasta": "".join(f">{g}\n{s}\n" for g, s in sorted(seq.items())),
        "initial.nwk": nj_start(seq, seed + 100),
    }
    for name, value in files.items():
        (path / name).write_text(value)
    return dict(
        family=family,
        seed=seed,
        cohort=regime,
        attempts=attempts,
        sites=sites,
        leaves=len(seq),
        datatype="dna",
        model="JC",
        tree=tree,
        truth=truth,
        inputs={name: sha(path / name) for name in files},
    )


def one(task, binaries, work):
    with TemporaryDirectory(dir=work) as temp:
        path = Path(temp)
        case = generate(*task, path)
        methods = list(METHODS)
        random.Random(case["seed"] + 211).shuffle(methods)
        runs = {}
        for method in methods:
            dest = path / method
            row = fit(binaries, method, case, path, dest)
            row.pop("T_signatures", None)
            if row["status"] == "success":
                if method.startswith("aioi"):
                    doc = json.loads((dest / "aioi.run.json").read_text())
                    events = native_events(doc["outputs"]["reconciliation_document"])
                else:
                    rec = dest / "generax/reconciliations"
                    events = generax_events(
                        rec / "family_reconciliated.xml", rec / "family_eventCounts.txt"
                    )
                if method.startswith("aioi"):
                    estimated = dest / "aioi.gene_tree.nwk"
                    history = doc["outputs"]["reconciliation_document"]
                else:
                    estimated = dest / "generax/results/family/geneTree.newick"
                    history = (rec / "family_reconciliated.xml").read_text()
                row["prediction"] = {
                    "returned_tree": estimated.read_text(),
                    "history": history,
                    "events": {k: events[k] for k in ("D", "T2", "X")},
                }
                for kind in ("T2", "D", "X"):
                    row[kind + "_strict"] = counts(
                        Counter(case["truth"][kind]), Counter(events[kind])
                    )
                row["negative_FP"] = (
                    bool(events["T2"]) if not case["truth"]["T2"] else None
                )
            runs[method] = row
        return dict(case=case, runs=runs)


def main():
    p = argparse.ArgumentParser()
    for k in ("aioi", "generax", "work"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    args.work.mkdir()
    bins = {"aioi": args.aioi.resolve(), "GeneRax": args.generax.resolve()}
    (args.work / "identity.json").write_text(
        json.dumps({k: sha(v) for k, v in bins.items()})
    )
    tasks = [(g, i) for i in range(120) for g in range(4)]
    with (
        ThreadPoolExecutor(args.workers) as pool,
        gzip.open(args.work / "rows.jsonl.gz", "wt") as out,
    ):
        for row in pool.map(lambda task: one(task, bins, args.work), tasks):
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()
            print(
                row["case"]["family"],
                [r["status"] for r in row["runs"].values()],
                flush=True,
            )


if __name__ == "__main__":
    main()
