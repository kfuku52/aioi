"""Diagnose joint T/eta boundaries on known rooted development trees."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from profiles import finite, save, server

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "free_rate"))
import study as free_rate

sys.path.insert(0, str(HERE.parent / "transfer_history_diagnostics"))
from masses import SplitMasses
from event_counts import shape
from event_accuracy import native_events
from run import execute


def history(binary, inputs, case, tree, folder, rates=None, eta=None):
    folder.mkdir()
    start = folder / "rates.json"
    save(
        start, dict(zip(("duplication", "transfer", "loss"), rates or [0.1, 0.1, 0.1]))
    )
    argv = [
        binary,
        "evaluate",
        "--species-tree",
        inputs / "species.nwk",
        "--gene-tree",
        tree,
        "--mapping",
        inputs / "mapping.tsv",
        "--alignment",
        inputs / "alignment.fasta",
        "--datatype",
        "aa",
        "--model",
        "LG",
        "--reconciliation",
        "DTLX",
        "--parameter-mode",
        "ml" if eta is None else "fixed",
        "--x-rate",
        "auto" if eta is None else f"fixed:{eta:.17g}",
        "--dtl-parameters",
        start,
        "--traceback-mode",
        "viterbi_derivation",
    ]
    result = execute(list(map(str, argv)), folder)
    if result["exit_code"]:
        raise ValueError((case["family"], result, (folder / "stderr.log").read_text()))
    doc = json.loads((folder / "stdout.log").read_text())
    values = doc["model"]["dtl_parameters"]
    return dict(
        rates=[values[k] for k in ("duplication", "transfer", "loss")],
        eta=doc["model"]["eta"],
        ll=doc["scores"]["log_reconciliation"],
        max_ll=doc["traceback"]["replayed_log_weight"],
        calls=native_events(doc["outputs"]["reconciliation_document"])["T2"],
    )


def support(inputs, case, state):
    rates = dict(zip(("duplication", "transfer", "loss"), state["rates"]))
    kernel = SplitMasses(
        (inputs / "species.nwk").read_text(),
        json.loads((inputs / "mapping.json").read_text()),
        rates,
    )
    g = shape(case["tree"])
    rows = []
    for event in case["truth"]["T2"]:
        pieces = tuple(map(tuple, json.loads(event)))
        daughters = tuple(sorted(pieces[:2]))
        scores = []
        for maximize in (False, True):
            ans = kernel.evaluate(g, state["eta"], daughters, maximize=maximize)
            ll, dup, spec, directed, absent = ans
            assert abs(ll - state["max_ll" if maximize else "ll"]) < 2e-8
            correct = directed.pop(pieces, 0.0)
            competitor = max([dup, spec, absent, *directed.values()])
            scores.append(
                dict(
                    correct=correct,
                    competitor=competitor,
                    gap_nat=math.log(competitor / correct)
                    if correct and competitor
                    else None,
                )
            )
        rows.append(
            dict(
                event=event,
                called=event in state["calls"],
                mass=scores[0],
                peak=scores[1],
            )
        )
    return rows


def run(args, case):
    inputs = args.inputs / "inputs" / case["family"]
    with TemporaryDirectory(dir=args.work) as temp:
        path = Path(temp)
        tree = path / "truth.nwk"
        tree.write_text(case["tree"])
        baseline = history(args.aioi, inputs, case, tree, path / "ml")
        d, t, l = baseline["rates"]
        cells = []
        with server(args.server, inputs, tree, "fixed") as profiler:
            assert (
                abs(profiler.values((d, t, l), baseline["eta"])[0] - baseline["ll"])
                < 1e-8
            )
            for transfer in sorted({0.0, 0.03, 0.12, t}):
                for eta in sorted({0.0, 0.25, 0.75, 1.0, baseline["eta"]}):
                    scores = [
                        profiler.refit(start, [0, 2], eta, "max")
                        for start in ((d, transfer, l), (0.1, transfer, 0.2))
                    ]
                    ll, rates = max(scores, key=lambda s: s[0])
                    cells.append(dict(rates=rates, eta=eta, ll=finite(ll)))
            valid = [
                c
                for c in cells
                if c["ll"] is not None and c["rates"][1] > 0 and 0 < c["eta"] < 1
            ]
            interior = max(valid, key=lambda c: c["ll"]) if valid else None
            n = profiler.calls
        baseline["events"] = support(inputs, case, baseline)
        if interior:
            candidate = history(
                args.aioi,
                inputs,
                case,
                tree,
                path / "interior",
                interior["rates"],
                interior["eta"],
            )
            assert abs(candidate["ll"] - interior["ll"]) < 2e-8
            candidate["events"] = support(inputs, case, candidate)
        else:
            candidate = None
        return dict(
            family=case["family"],
            generator_T=case["transfer"],
            truth=case["truth"]["T2"],
            baseline=baseline,
            interior=candidate,
            cells=cells,
            evaluations=n,
        )


def prepare_inputs(inputs, cases):
    design = json.loads(free_rate.DESIGN.read_text())
    groups = {g["name"]: (i, g) for i, g in enumerate(design["generators"])}
    for case in cases:
        i, g = groups[case["generator"]]
        folder = inputs / "inputs" / case["family"]
        if not folder.exists():
            generated = free_rate.generate(
                g, i, int(case["family"].split("-")[-1]), design, inputs
            )
            assert (
                generated["tree"] == case["tree"]
                and generated["truth"] == case["truth"]
            )
        for name, digest in case["inputs"].items():
            assert free_rate.sha(folder / name) == digest


def main():
    p = argparse.ArgumentParser()
    for name in ("aioi", "server", "work", "inputs"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    args.work.mkdir()
    data = (
        HERE.parents[1]
        / "docs/validation/joint-candidate-diagnostics-20261113/development-rows.jsonl.gz"
    )
    cases = [json.loads(line)["case"] for line in gzip.open(data, "rt")]
    assert len(cases) == 48
    prepare_inputs(args.inputs, cases)
    with (
        ThreadPoolExecutor(4) as pool,
        gzip.open(args.work / "rows.jsonl.gz", "wt") as output,
    ):
        for row in pool.map(lambda case: run(args, case), cases):
            output.write(json.dumps(row, allow_nan=False) + "\n")
            print(row["family"], row["evaluations"], flush=True)


if __name__ == "__main__":
    main()
