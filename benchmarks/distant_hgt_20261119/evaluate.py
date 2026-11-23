"""Paired normal searches and frozen support decoding for real HGT labels."""

import argparse
import gzip
import hashlib
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "accuracy_four_20261119"))
from common import make_command, native, native_events, sha

# isort: split
from cohort import generax_events
from rate import integrate
from run import DESIGN, plant_score, prepare_plant
from trial import run_arm

METHODS = ["GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX"]
LOCK = ROOT / "docs/validation/accuracy-four-20261119/development-decision.json"


def score(case, events):
    called = [
        {"genes": b, "donor": d, "recipient": t}
        for _, b, d, t in map(json.loads, events)
    ]
    return plant_score(
        case, {"method": "aioi_DTL", "status": "success", "transfers": called}
    )


def infer(cfg, case, inp, dest, method, ledger):
    if method.startswith("GeneRax"):
        dest.mkdir()
        cmd = make_command(method, cfg, case, inp, dest, False)
        ledger.run(cmd, dest)
        rec = dest / "generax/reconciliations"
        pred = generax_events(
            rec / "family_reconciliated.xml", rec / "family_eventCounts.txt"
        )
        tree = (dest / "generax/results/family/geneTree.newick").read_text()
        hist = (rec / "family_reconciliated.xml").read_bytes()
        extra = {}
        status = "success"
    else:
        doc = native(cfg, case, inp, dest, ledger, method.split("_")[1])
        extra = {
            "objective": doc["scores"]["objective_value"],
            "rec": doc["scores"]["log_reconciliation"],
            "rates": {
                k: doc["model"]["dtl_parameters"][k]
                for k in ("duplication", "transfer", "loss")
            },
            "stop": doc["search"].get("stop_reason"),
        }
        status = "success" if doc["status"] == "success" else "partial"
        if status != "success":
            return {"status": status, **extra}
        rec = doc["outputs"]["reconciliation_document"]
        hist = json.dumps(rec, sort_keys=True).encode()
        pred = native_events(rec)
        tree = doc["outputs"]["gene_tree_newick"]
    if "T" not in method.split("_")[-1]:
        assert not pred["T2"]
    return {
        "status": status,
        "score": score(case, pred["T2"]),
        "events": pred["T2"],
        "tree": tree,
        "history_sha256": hashlib.sha256(hist).hexdigest(),
        **extra,
    }


def family(job):
    case, inp, cfg, lock = job
    assert all(sha(inp / k) == v for k, v in case["inputs"].items())
    case = case | {"gene_species": json.loads((inp / "mapping.json").read_text())}
    methods = METHODS.copy()
    random.Random(case["family"]).shuffle(methods)
    result = {}
    with TemporaryDirectory(dir=cfg["scratch"]) as local:
        root = Path(local)
        for method in methods:
            result[method] = run_arm(
                lambda led, m=method: infer(cfg, case, inp, root / m, m, led)
            )
        base = result["aioi_DTL"]
        if base["status"] == "success":

            def decode(ledger):
                ledger.inherit(base["resources"])
                posterior = integrate(base, inp)
                row = {"status": "success", "states": posterior["states"]}
                for arm in ("plugin", "mixture"):
                    events = [
                        e for e, p in posterior[arm] if p >= lock[arm]["threshold"]
                    ]
                    row[arm] = {
                        "score": score(case, events),
                        "events": events,
                        "supports": posterior[arm],
                    }
                return row

            result["support"] = run_arm(decode)
        else:
            result["support"] = {"status": "missing", "reason": "DTL incomplete"}
    return {"case": case, "runs": result}


def main():
    p = argparse.ArgumentParser()
    for k in ("inputs", "out", "scratch", "aioi", "generax"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--cohort", choices=["new", "original", "all"], required=True)
    args = p.parse_args()
    cfg = {"aioi": args.aioi, "GeneRax": args.generax, "scratch": args.scratch}
    lock = json.loads(LOCK.read_text())["rates"]
    with TemporaryDirectory(dir=args.scratch) as local:
        folder = Path(local)
        if args.cohort in ("new", "all"):
            with ZipFile(args.inputs) as z:
                cases = json.loads(z.read("manifest.json"))
                for case in cases:
                    for k in case["inputs"]:
                        z.extract(case["family"] + "/" + k, folder)
        else:
            cases = prepare_plant(folder, json.loads(DESIGN.read_text()))
            folder = folder / "inputs"
        assert len({c["family"] for c in cases}) == len(cases)
        jobs = [(c, folder / c["family"], cfg, lock) for c in cases]
        with ProcessPoolExecutor(4) as pool, gzip.open(args.out, "xt") as out:
            for result in pool.map(family, jobs):
                out.write(json.dumps(result, allow_nan=False) + "\n")
                out.flush()
                print(
                    result["case"]["family"],
                    {k: v["status"] for k, v in result["runs"].items()},
                    flush=True,
                )


if __name__ == "__main__":
    main()
