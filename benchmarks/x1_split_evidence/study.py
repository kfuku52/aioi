"""Evaluate one preregistered X1 decoding rule on paired family inputs."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "joint_candidate_diagnostics"))
from study import INPUTS, SPECIES, call, event_metrics, forward, forward_x1, newick, read, save, sha
from root_refit import fit
sys.path.insert(0, str(HERE.parent / "transfer_history_diagnostics"))
from masses import SplitMasses
from event_counts import shape
from event_accuracy import truth_events
from trees import nj_start
from decoder import decode


def generate(case, iqtree, inputs, timing):
    rng = np.random.default_rng(case["seed"])
    rates = {"duplication": .25, "transfer": case["transfer"], "loss": .35}
    for _ in range(10000):
        h, events, mapping, _ = forward(SPECIES, rates, rng)
        if 6 <= len(mapping) <= 12 and 4 <= len(set(mapping.values())) < len(mapping):
            break
    else:
        raise ValueError("History admission exhausted")
    blocks = []
    eta = case["eta"]
    g = forward_x1(h, eta, np.random.default_rng(case["seed"] + 301), blocks)
    tree = newick(g)
    (inputs / "truth.nwk").write_text(tree)
    argv = [iqtree, "--alisim", inputs / "sim", "-t", inputs / "truth.nwk",
            "-m", case["substitution"], "--length", str(case["sites"]), "--seqtype", "AA",
            "-nt", "1", "-seed", str(case["seed"] + 571), "--out-format", "fasta"]
    if call(argv, inputs, timing) != "success":
        raise ValueError("AliSim failed")
    log = (inputs / "stdout.log").read_text()
    assert "Gamma shape alpha: 0.700" in log
    assert ("FC10pi10" in log) == (case["cohort"] == "profile")
    sequences = {}
    for record in (inputs / "sim.fa").read_text().strip().split(">")[1:]:
        label, *lines = record.splitlines()
        sequences[label.strip()] = "".join(lines)
    assert set(sequences) == set(mapping) and {len(s) for s in sequences.values()} == {case["sites"]}
    (inputs / "alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g, s in sorted(sequences.items())))
    (inputs / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g,s in sorted(mapping.items())))
    (inputs / "species.nwk").write_text(SPECIES + "\n")
    save(inputs / "mapping.json", mapping)
    (inputs / "initial.nwk").write_text(nj_start(sequences, case["seed"] + 100))
    return case | {"tree": tree, "truth": truth_events(SPECIES, {"events": events}, blocks),
                   "inputs": {name: sha(inputs / name) for name in INPUTS}}


def fit_pair(aioi, case, inputs, path, tree, arm, timing):
    generating = arm == "generating"
    rates_path = path / f"{arm}.json"
    rates = ({"duplication": .25, "transfer": case["transfer"], "loss": .35} if generating
             else dict.fromkeys(("duplication", "transfer", "loss"), .1))
    save(rates_path, rates)
    out = path / arm
    native = fit(aioi, inputs, out, tree, rates_path, case["eta"], "fixed" if generating else "refit", timing)
    if native["status"] != "success":
        return {"native": {"status": native["status"]}, "candidate": {"status": "no_native_fit"}}
    native_data = read(out / "stdout.log")
    fitted = native["model"]
    rates = {k: fitted["dtl_parameters"][k] for k in rates}
    species = (inputs / "species.nwk").read_text()
    kernel = SplitMasses(species, read(inputs / "mapping.json"), rates)
    g = shape(case["tree"])
    eta = fitted["eta"]
    control = decode(kernel, g, eta)
    expected = native_data["traceback"]["replayed_log_weight"]
    assert control is not None and abs(control["log_weight"] - expected) < 2e-9
    assert abs(kernel.base.evaluate(g, eta)["log_likelihood"] - native["scores"]["log_reconciliation"]) < 2e-9
    start = perf_counter()
    candidate = decode(kernel, g, eta, evidence_ratio=2.)
    elapsed = perf_counter() - start
    types = ("D", "T2", "X")
    def metrics(events):
        result = event_metrics(case, tree, events)
        result["T_recipient_signature"] = result["T"]
        expected, predicted = (Counter(tuple(tuple(part) for part in json.loads(item))
                                       for item in calls["T2"]) for calls in (case["truth"], events))
        correct = sum((expected & predicted).values())
        result["T"] = [correct, sum(predicted.values()) - correct, sum(expected.values()) - correct]
        return result
    native_events = native["events"]
    native["metrics"] = metrics(native_events)
    native["representative_weight"] = expected
    out = {"native": native,
           "python_baseline_changed_events": [k for k in types if Counter(control["events"][k]) != Counter(native_events[k])],
           "python_baseline_metrics": metrics(control["events"])}
    if candidate is None:
        return out | {"candidate": {"status": "no_legal_history", "seconds": elapsed}}
    if eta == 0:
        assert candidate["events"] == control["events"] and candidate["log_weight"] == control["log_weight"]
    candidate["status"] = "success"
    candidate["seconds"] = elapsed
    candidate["metrics"] = metrics(candidate["events"])
    return out | {"candidate": candidate}


def family(aioi, iqtree, archive, work, case, development):
    timing = {}
    with TemporaryDirectory(dir=work, prefix="family-") as folder:
        path = Path(folder)
        if development:
            inputs = archive / "simulation" / "inputs" / case["family"]
        else:
            inputs = path / "inputs"
            inputs.mkdir()
            case = generate(case, iqtree, inputs, timing)
        assert all(sha(inputs / name) == h for name, h in case["inputs"].items())
        tree = path / "truth.nwk"
        tree.write_text(case["tree"])
        arms = {arm: fit_pair(aioi, case, inputs, path, tree, arm, timing) for arm in ("fitted", "generating")}
        return {"family": case["family"], "case": case, "status": "success", "arms": arms, "timing": timing}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("development", "confirmation"))
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--iqtree", required=True, type=Path)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    args = p.parse_args()
    development = args.phase == "development"
    if development:
        p = ROOT / "docs/validation/joint-candidate-diagnostics-20261113/development-rows.jsonl.gz"
        with gzip.open(p, "rt") as handle:
            cases = [json.loads(line)["case"] for line in handle]
        assert len(cases) == 48
        for case in cases:
            i = int(case["family"].rsplit("-", 1)[1])
            case.update(cohort=case["generator"], eta=.2 if i % 2 else 0.)
    else:
        models = {"homogeneous": "LG+G4{0.7}", "profile": "LG+G4{0.7}+C10"}
        cases = [{"family": f"x1-{c}-{i:03}", "seed": 968131300 + k*10000000 + i*10000,
                  "transfer": 0. if i < 60 else .06, "eta": (0., .2, .7, 1.)[i % 4],
                  "sites": 240 if (i // 4) % 2 else 600, "cohort": c, "substitution": model}
                 for k, (c, model) in enumerate(models.items()) for i in range(120)]
    args.output.mkdir()
    save(args.output / "registration.json", {
        "phase": args.phase, "design_sha256": sha(HERE / "design.json"), "aioi_sha256": sha(args.aioi),
        "iqtree_sha256": sha(args.iqtree), "source": {name: sha(HERE / name) for name in ("study.py", "decoder.py")},
        "families": [case["family"] for case in cases],
    })

    def run(case):
        try:
            return family(args.aioi.resolve(), args.iqtree.resolve(), args.archive, args.output, case, development)
        except (AssertionError, OSError, ValueError, KeyError):
            import traceback
            return {"family": case["family"], "status": "invalid_output", "details": traceback.format_exc()}

    with (args.output / "rows.jsonl").open("x", buffering=1) as ledger, ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, row in enumerate(pool.map(run, cases), 1):
            ledger.write(json.dumps(row, allow_nan=False) + "\n")
            print(i, row["family"], row["status"], row.get("details", ""), flush=True)


if __name__ == "__main__":
    main()
