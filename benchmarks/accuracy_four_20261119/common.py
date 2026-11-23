"""Shared ordinary-search commands and a per-arm execution ledger."""

import json
import resource
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "generax_review_20261118"))
from cohort import counts, generate, native_events
from event_accuracy import key
from generax_newick import safe_unquote
from run_pilot import execute, make_command, sha
from trees import metrics, parse, summary

__all__ = [
    "HERE",
    "ROOT",
    "Ledger",
    "counts",
    "generate",
    "key",
    "make_command",
    "native",
    "native_events",
    "output",
    "parse",
    "put",
    "race",
    "safe_unquote",
    "score_tree",
    "sha",
    "summary",
]


def put(cmd, flag, value):
    if flag in cmd:
        cmd[cmd.index(flag) + 1] = str(value)
    else:
        cmd.extend([flag, str(value)])


class Ledger:
    def __init__(self):
        self.start = time.monotonic()
        self.cpu = time.process_time()
        self.calls = []
        self.evals = 0
        self.prior_cpu = 0
        self.prior_peak = 0

    def inherit(self, resources):
        self.start -= resources["wall"]
        self.prior_cpu += resources["cpu"]
        self.prior_peak = max(self.prior_peak, resources["child_peak"])
        self.evals += resources["evals"]

    def run(self, cmd, dest, partial=False):
        remaining = 180 - (time.monotonic() - self.start)
        if remaining <= 0:
            raise TimeoutError("whole-arm deadline")
        r = execute(list(map(str, cmd)), dest, wall_limit=remaining)
        self.calls.append(dict(stage=dest.name, **r))
        if r["limit_reason"] or r["wall_seconds"] > remaining:
            raise TimeoutError(str(r))
        if r["exit_code"] not in ((0, 6) if partial else (0,)):
            raise RuntimeError(
                f"{dest.name}: {r['exit_code']}: "
                + (dest / "stderr.log").read_text()[-550:]
                + (dest / "stdout.log").read_text()[-350:]
            )

    def stats(self):
        return {
            "wall": time.monotonic() - self.start,
            "cpu": self.prior_cpu
            + time.process_time()
            - self.cpu
            + sum(x["cpu_seconds"] for x in self.calls),
            "child_peak": max(
                [self.prior_peak] + [x["peak_rss_bytes"] for x in self.calls]
            ),
            "worker_peak": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "evals": self.evals,
            "calls": self.calls,
        }


def native(
    cfg, case, inp, dest, ledger, model="DTL", pilot=False, start=None, rates=None
):
    dest.mkdir()
    args = make_command("aioi_" + model, cfg, case, inp, dest, False)
    cap = min(500000 - ledger.evals - 29, 5000 if pilot else 499971)
    if cap < 10:
        raise RuntimeError("exhausted total evaluations")
    put(args, "--max-evaluations", cap)
    if start:
        p = dest / "start.nwk"
        p.write_text(start)
        put(args, "--gene-tree", p)
    if rates:
        (dest / "initial-rates.json").write_text(json.dumps(rates))
    if pilot:
        for k, v in [
            ("--sequence-seed", "off"),
            ("--max-rounds", "1"),
            ("--topology-moves", "nni"),
            ("--traceback-mode", "off"),
        ]:
            put(args, k, v)
    ledger.run(args, dest, True)
    doc = json.loads((dest / "aioi.run.json").read_text())
    n = (
        doc["search"]["evaluations"]
        + doc["search"]["final_verification_evaluations"]
        + (doc.get("parameter_diagnostics") or {}).get("diagnostic_evaluations", 0)
    )
    ledger.evals += n
    assert ledger.evals <= 500000
    return doc


def score_tree(tree, case):
    if "tree" not in case:
        return {}
    m = metrics(parse(case["tree"]), parse(tree))
    return {"rf": m["unrooted_rf_normalized"], "root": m["root_correct"]}


def output(doc, case):
    tree = doc["outputs"]["gene_tree_newick"]
    events = native_events(doc["outputs"]["reconciliation_document"])
    row = dict(
        tree=tree,
        events={k: events[k] for k in ("D", "T2")},
        objective=doc["scores"]["objective_value"],
        rec=doc["scores"]["log_reconciliation"],
        rates={
            k: doc["model"]["dtl_parameters"][k]
            for k in ("duplication", "transfer", "loss")
        },
        status="success" if doc["status"] == "success" else "partial",
        **score_tree(tree, case),
    )
    if "truth" in case:
        for k in ("D", "T2"):
            row[k] = counts(Counter(case["truth"][k]), Counter(events[k]))
    if "tracks" in case:
        splits = [json.loads(e)[0] for e in events["D"]]
        cross = {tuple(sorted((a, b))) for l, r in splits for a in l for b in r}
        tracks = case["tracks"]
        pairs = [(a, b) for a in sorted(tracks) for b in sorted(tracks) if a < b]
        true = {p for p in pairs if tracks[p[0]] != tracks[p[1]]}
        predicted = cross & set(pairs)
        row["copy"] = [
            len(true & predicted),
            len(predicted - true),
            len(true - predicted),
        ]
    return row


def race(cfg, case, inp, work, ledger, control):
    main = native(cfg, case, inp, work / "pilot1", ledger, pilot=True)
    other = native(
        cfg,
        case,
        inp,
        work / "pilot2",
        ledger,
        "DTL" if control else "DL",
        True,
        rates={"duplication": 0.02, "transfer": 0.01, "loss": 0.1} if control else None,
    )

    def signature(d):
        return summary(parse(d["outputs"]["gene_tree_newick"]))[1]

    distinct = signature(main) != signature(other)
    take = (
        distinct
        and other["scores"]["objective_value"] > main["scores"]["objective_value"]
    )
    winner = other if take else main
    rates = {
        k: winner["model"]["dtl_parameters"][k]
        for k in ("duplication", "transfer", "loss")
    }
    doc = native(
        cfg,
        case,
        inp,
        work / "final",
        ledger,
        start=winner["outputs"]["gene_tree_newick"],
        rates=rates,
    )
    assert (
        doc["scores"]["objective_value"] >= winner["scores"]["objective_value"] - 1e-6
    )
    return output(doc, case) | {
        "distinct": distinct,
        "second_selected": take,
        "pilot_status": [main["status"], other["status"]],
    }
