"""Check native root averaging against every latent tree and X history in the six-copy suite."""

import argparse
import collections
import csv
import json
import math
from pathlib import Path

import conversion_tree as sim
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    args.directory.mkdir()
    exe = args.aioi.resolve()
    with (args.catalog / "draws.csv").open() as f:
        draws = list(csv.DictReader(f))
    output = []
    for group, mapping in enumerate(sim.CFG["mappings"]):
        cat = json.loads((args.catalog / (mapping + ".json")).read_text())
        forward = sim.distribution(cat)
        idx = {i: j for j, g in enumerate(sim.GROUPS) for i in g}
        grid = np.arange(11) / 10
        prior = np.array([0.5] + [0.05] * 10)
        mass = np.zeros((105, 11))
        count = np.zeros(105)
        calls = [collections.defaultdict(float) for _ in range(105)]
        for _, g, events, m, p in forward:
            j = idx[g]
            w = prior * p * (grid ** len(events)) * ((1 - grid) ** m)
            mass[j] += w
            count[j] += w.sum() * len(events)
            for x in events:
                calls[j][x] += w.sum()
        total = mass.sum(axis=1)
        mean = count / total
        wins = [
            {x for x, w in c.items() if w / t >= 0.35} for t, c in zip(total, calls)
        ]
        for i, g in enumerate(sim.GROUPS):
            for test in [g[0], g[-1]]:
                v = sim.native(
                    exe, mapping, test, None, extra=["--x-root-mixture", "on"]
                )["x1_root_mixture"]
                assert v["roots"] == 9 and not v["affects_primary_fit"]
                assert abs(v["log_marginal_reconciliation"] - math.log(total[i])) < 1e-8
                assert abs(v["mean_X"] - mean[i]) < 1e-8
                assert np.max(np.abs(v["eta_weights"] - mass[i] / total[i])) < 1e-8
        for flag, eta in enumerate(sim.CFG["eta"]):
            weights = np.array(
                [p * eta ** len(x) * (1 - eta) ** m for h, g, x, m, p in forward]
            )
            cdf = np.cumsum(weights / weights.sum())
            data = [
                r
                for r in draws
                if r["mapping"] == mapping
                and float(r["eta"]) == eta
                and float(r["prior"]) == 0
                and int(r["length"]) == 0
            ]
            assert len(data) == sim.CFG["replicates"]
            rows = []
            for r in data:
                rep = int(r["rep"])
                rng = np.random.default_rng([sim.CFG["seed"], group, flag, rep])
                h, g, x, _, _ = forward[
                    np.searchsorted(cdf, rng.random(), side="right")
                ]
                assert (h, g, len(x)) == tuple(
                    int(r[k]) for k in ["true_H", "true_G", "true_X"]
                )
                i = idx[int(r["winner"])]
                old = float(r["mean_X"])
                rows.append(
                    [
                        len(x),
                        old,
                        mean[i],
                        abs(old - len(x)),
                        abs(mean[i] - len(x)),
                        int(r["correct_calls"]),
                        len(wins[i] & set(x)),
                        int(r["false_calls"]),
                        len(wins[i] - set(x)),
                    ]
                )
            names = [
                "true_X",
                "ml_X",
                "mix_X",
                "ml_mae",
                "mix_mae",
                "ml_correct",
                "mix_correct",
                "ml_false",
                "mix_false",
            ]
            result = dict(zip(names, np.mean(rows, axis=0)))
            output.append(dict(mapping=mapping, eta=eta, n=len(data), **result))
            print(mapping, eta, np.round(list(result.values()), 4), flush=True)
    with (args.directory / "summary.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=output[0])
        w.writeheader()
        w.writerows(output)
    (args.directory / "manifest.json").write_text(json.dumps(sim.provenance(exe)))


if __name__ == "__main__":
    main()
