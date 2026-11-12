"""Replay sealed DL, DTL and DTLX fits with the same LOCUSKIT evidence."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np

from report import METRICS, intervals, optional, rates, split_keys
from run import anchored, sha

HERE = Path(__file__).resolve().parent
MODELS = ("DL", "DTL", "DTLX")
ARMS = ("baseline", "neutral", "synteny")


def run_case(archive, case, previous, work, probe, decoder):
    family = case["family"]
    target = work / family
    target.mkdir()
    inputs = target / "inputs"
    inputs.mkdir()
    for name in ("species.nwk", "mapping.tsv", "mapping.json"):
        path = inputs / name
        path.write_bytes(archive.read(f"inputs/{family}/{name}"))
        if sha(path) != case["inputs"][name]:
            raise ValueError(f"Archived input changed for {family}/{name}")
    context = previous["context"]
    rows = {row["method"]: row for row in previous["methods"]}
    recorded = archive.read(f"results/{family}/context/anchor.tsv")
    out = []
    for model in MODELS:
        fit = rows[f"aioi_{model}"]
        prefix = target / model
        prefix.mkdir()
        (prefix / "anchor.tsv").write_bytes(recorded)
        if sha(prefix / "anchor.tsv") != context["anchor_sha256"]:
            raise ValueError(f"Archived anchor changed for {family}")
        for name in ("aioi.gene_tree.nwk", "aioi.run.json"):
            (prefix / name).write_bytes(archive.read(f"results/{family}/aioi_{model}/{name}"))
        result = {"family": family, "stratum": case["stratum"], "model": model,
                  "anchor": context["anchor"], "baseline": fit["score"]}
        try:
            neutral, synteny = anchored(case, fit, {"probe": probe}, inputs, prefix, prefix, decoder, context)
            if neutral["status"] != "success" or synteny["status"] != "success":
                out.append(result | {"status": synteny["status"], "error": synteny.get("error")})
                continue
            for row in (neutral, synteny):
                candidate = row["candidate"]
                if model != "DTLX" and (candidate["X"] or candidate["eta"]):
                    raise ValueError(f"X activated for {model}")
                if model == "DL" and (candidate["T2"] or candidate["rates"][1]):
                    raise ValueError("Transfer activated for DL")
            if model == "DTLX":
                new = (prefix / "probe/stdout.log").read_bytes()
                old = archive.read(f"results/{family}/context/probe/stdout.log")
                if json.loads(new) != json.loads(old):
                    raise ValueError("DTLX regression output differs")
            out.append(result | {"status": "success", "neutral": neutral["score"], "synteny": synteny["score"],
                                 "resources": synteny["probe"], "profile": synteny["profile"]})
        except (KeyError, ValueError, OSError, RuntimeError) as error:
            out.append(result | {"status": "invalid_output", "error": str(error)})
    return out


def summarize(rows, rng):
    statuses = Counter(row["status"] for row in rows)
    ok = [row for row in rows if row["status"] == "success"]
    if not ok:
        return {"status": dict(statuses), "matched": 0}
    strata = sorted({row["stratum"] for row in ok})
    indices = []
    for stratum in strata:
        pool = [i for i, row in enumerate(ok) if row["stratum"] == stratum]
        indices.append(rng.choice(pool, size=(10000, len(pool)), replace=True))
    draws = np.concatenate(indices, axis=1)
    scopes = {}
    for scope in ("heldout", "all"):
        scores = np.asarray([[r[a][scope] for a in ARMS] for r in ok])
        totals = scores.sum(axis=0)
        point = rates(totals)
        boot = rates(scores[draws].sum(axis=1))
        scopes[scope] = {
            arm: {"counts": totals[i].tolist(),
                  "metrics": dict(zip(METRICS, map(optional, point[i]), strict=True)),
                  "ci95": dict(zip(METRICS, intervals(boot[:, i]), strict=True))}
            for i, arm in enumerate(ARMS)
        }
        scopes[scope]["synteny_minus_neutral"] = {
            "delta": dict(zip(METRICS, map(optional, point[2] - point[1]), strict=True)),
            "ci95": dict(zip(METRICS, intervals(boot[:, 2] - boot[:, 1]), strict=True)),
        }
    changed = [r["family"] for r in ok if split_keys(r["neutral"]["d_splits"]) != split_keys(r["synteny"]["d_splits"])]
    return {"status": dict(statuses), "matched": len(ok), "changed_D": changed,
            "neutral_changed_from_baseline": sum(split_keys(r["neutral"]["d_splits"]) !=
                                                split_keys(r["baseline"]["d_splits"]) for r in ok),
            "exact_D": {arm: np.sum([r[arm]["exact_D"] for r in ok], axis=0).tolist() for arm in ARMS},
            "probe_wall_median_s": median(r["resources"]["wall_seconds"] for r in ok), **scopes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("probe", type=Path)
    p.add_argument("decoder", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    design = json.loads((HERE / "dl_dtl_design.json").read_text())
    if sha(a.archive) != design["basis_sha256"]:
        raise ValueError("Unexpected parent evidence")
    a.work.mkdir(exist_ok=False)
    a.output.mkdir(exist_ok=False, parents=True)
    spec = importlib.util.spec_from_file_location("extension_history_decoder", a.decoder)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    with ZipFile(a.archive) as source:
        manifest = json.loads(source.read("manifest.json"))
        previous = {r["family"]: r for r in map(json.loads, source.read("results.jsonl").splitlines())}
        cases = manifest["cases"]
        if len(cases) != 166 or {c["family"] for c in cases} != previous.keys() or sha(a.decoder) != manifest["decoder_sha256"]:
            raise ValueError("Unexpected previous input or decoder inventory")
        with ThreadPoolExecutor(max_workers=4) as pool:
            groups = pool.map(lambda c: run_case(source, c, previous[c["family"]], a.work, a.probe.resolve(), decoder), cases)
            rows = [row for group in groups for row in group]
    if len(rows) != 498 or len({(r["family"], r["model"]) for r in rows}) != len(rows):
        raise ValueError("Incomplete extension inventory")
    rng = np.random.default_rng(110612411)
    scopes = ("sim_", "sim_full", "sim_masked", "yeast_full", "yeast_masked")
    summary = {scope: {m: summarize([r for r in rows if r["model"] == m and r["stratum"].startswith(scope)], rng)
                       for m in MODELS} for scope in scopes}
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    ledger = "".join(json.dumps(row, allow_nan=False) + "\n" for row in rows)
    with ZipFile(a.output / "probe-ledger.zip", "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("results.jsonl", ledger)
        archive.writestr("metadata.json", json.dumps({"design_sha256": sha(HERE / "dl_dtl_design.json"),
                                                     "probe_sha256": sha(a.probe), "decoder_sha256": sha(a.decoder),
                                                     "runner_sha256": sha(Path(__file__))}, indent=2))
        for row in rows:
            if row["status"] == "success":
                path = a.work / row["family"] / row["model"] / "probe/stdout.log"
                archive.write(path, f"{row['family']}/{row['model']}.json")
    with ZipFile(a.output / "probe-ledger.zip") as archive:
        assert archive.testzip() is None
    print(Counter((r["model"], r["status"]) for r in rows), flush=True)


if __name__ == "__main__":
    main()
