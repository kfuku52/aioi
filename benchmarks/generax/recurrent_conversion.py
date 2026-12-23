"""Paired recurrent conversion controls, with independent known tracts."""

import argparse
import hashlib
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from ancestral_conversion import CFG, N, call, inputs, jc, simulate, write

SUITE = Path(__file__).with_name("recurrent_conversion_20261223.json")
PLAN = json.loads(SUITE.read_text())


def data(rep):
    rng = np.random.default_rng([PLAN["seed"], rep])
    bg = simulate(rng, CFG["gene_tree"])
    graft = simulate(rng, CFG["grafted_tree"])
    terminal = (rng.random((N, 1)) > jc(.01)[bg[0]].cumsum(axis=1)[:, :3]).sum(axis=1)
    for name, tracts in PLAN["conditions"].items():
        seq = bg.copy()
        for scope, start, end in tracts:
            sites = slice(start - 1, end)
            if scope == "terminal":
                seq[2, sites] = terminal[sites]
            else:
                seq[:, sites] = graft[:, sites]
        yield name, seq


def trial(exe, rep):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        cmd = inputs(tmp, exe, CFG["gene_tree"]) + ["--conversion-profile", "recurrent"]
        for label, seq in data(rep):
            v = call(tmp, cmd, seq)["recurrent_conversion_profile"]
            hits = v["map_tracts"]
            assert v["terminal_pairs"] == 4 and v["ancestral_pairs"] == 2
            last = -1
            for h in hits:
                assert last + 1 < h["start"] <= h["end"] <= N
                last = h["end"]

            def match(scope, start, end):
                d, r = (["a"], ["c"]) if scope == "terminal" else (["a", "b"], ["c", "d"])
                return any(
                    h["scope"] == scope and h["donor"] == d and h["recipient"] == r
                    and min(end, h["end"]) - max(start, h["start"]) + 1 >= 40
                    for h in hits
                )

            truth = PLAN["conditions"][label]
            rows.append(dict(rep=rep, condition=label, mean=v["mean_tracts"], count=len(hits),
                             exact_count=len(hits) == len(truth), p0=v["probability_no_c"],
                             located=len(hits) == len(truth) and all(match(*t) for t in truth)))
    return rows


def run(trial_fn, summarize):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()
    with ThreadPoolExecutor(args.workers) as pool:
        def record(i):
            values = trial_fn(exe, i)
            (args.directory / f"rep-{i:03d}.json").write_text(json.dumps(values))
            return values

        rows = [r for batch in pool.map(record, range(PLAN["replicates"])) for r in batch]
    write(args.directory, exe, rows)
    (args.directory / SUITE.name).write_bytes(SUITE.read_bytes())
    print("suite", hashlib.sha256(SUITE.read_bytes()).hexdigest())
    for label in PLAN["conditions"]:
        summarize(label, [r for r in rows if r["condition"] == label])


def report(label, rows):
    print(label, len(rows), np.mean([r["mean"] for r in rows]),
          [sum(r[key] for r in rows) for key in ("count", "exact_count", "located")])


if __name__ == "__main__":
    run(trial, report)
