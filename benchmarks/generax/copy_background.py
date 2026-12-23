"""Test conditional duplication shapes by exact enumeration and independent forward draws."""

import argparse
import csv
import json
import math
import random
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

import conversion_tree as sim
import numpy as np

NAMES = ["uniform_labelled", "harmonic_split", "uniform_split"]


@cache
def trees(n):
    return math.prod(range(1, 2 * n - 2, 2))


@cache
def sizes(n, name):
    if name == NAMES[0]:
        p = [math.comb(n, i) * trees(i) * trees(n - i) for i in range(1, n)]
    elif name == NAMES[1]:
        p = [1 / (i * (n - i)) for i in range(1, n)]
    else:
        p = [1] * (n - 1)
    return [x / sum(p) for x in p]


def probability(t, name):
    if isinstance(t, str):
        return 1.0
    n = len(sim.leaves(t))
    i = len(sim.leaves(t[0]))
    return (
        2
        * sizes(n, name)[i - 1]
        / math.comb(n, i)
        * math.prod(probability(c, name) for c in t)
    )


def verify(exe):
    group = {k: j for j, g in enumerate(sim.GROUPS) for k in g}
    index = {t: i for i, t in enumerate(sim.ROOTS)}
    mass = np.zeros((105, 3, 11))
    count = np.zeros((105, 3))
    grid = np.arange(11) / 10
    for t in sim.ROOTS:
        p = np.array([probability(t, name) for name in NAMES])
        for u, x, m, w in sim.histories(t):
            h = group[index[u]]
            v = p[:, None] * w * grid ** len(x) * (1 - grid) ** m
            mass[h] += v
            count[h] += len(x) * (v @ np.array([0.5] + [0.05] * 10))
    assert np.max(abs(mass.sum(axis=0) - 1)) < 1e-10
    mass *= np.array([0.5] + [0.05] * 10)
    for j, g in enumerate(sim.GROUPS):
        for i in [g[0], g[-1]]:
            obj = sim.native(
                exe, "AAAAAA", i, None, extra=["--x-root-mixture", "shape"]
            )["x1_copy_background"]
            assert abs(obj["mean_X"] - count[j].sum() / mass[j].sum()) < 1e-8
            for k, b in enumerate(obj["backgrounds"]):
                s = mass[j, k].sum()
                assert b["background"] == NAMES[k]
                assert abs(b["log_shape_probability"] - math.log(s)) < 1e-8
                assert abs(b["mean_X"] - count[j, k] / s) < 1e-8
                assert np.max(abs(b["eta_weights"] - mass[j, k] / s)) < 1e-8
                assert abs(b["weight"] - s / mass[j].sum()) < 1e-8


def draw(exe, task, mode="shape"):
    k, eta, rep = task
    rng = random.Random(2026122302 + 10000 * k + rep)
    labels = [f"g{i}" for i in range(32)]
    rng.shuffle(labels)

    def generate(a):
        if len(a) == 1:
            return a[0]
        i = rng.choices(range(1, len(a)), weights=sizes(len(a), NAMES[k]))[0]
        return generate(a[:i]), generate(a[i:])

    count = 0

    def forward(t):
        nonlocal count
        if isinstance(t, str):
            return t
        internal = [i for i in [0, 1] if isinstance(t[i], tuple)]
        if internal and rng.random() < eta:
            count += 1
            side = rng.choice(internal)
            a, b = t[side][:: rng.choice([-1, 1])]
            return f"(({forward(a)}:.1,{forward(t[1 - side])}:.1):.1,{forward(b)}:.1)"
        return f"({forward(t[0])}:.1,{forward(t[1])}:.1)"

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "g").write_text(forward(generate(labels)) + ";\n")
        (d / "m").write_text("gene\tspecies\n" + "".join(f"{x}\tA\n" for x in labels))
        (d / "a").write_text("".join(f">{x}\nACGT\n" for x in labels))
        (d / "s").write_text(sim.CFG["species_tree"])
        (d / "p").write_text(json.dumps(sim.CFG["rates"]))
        cmd = [
            str(exe),
            "evaluate",
            "--gene-tree",
            "g",
            "--species-tree",
            "s",
            "--mapping",
            "m",
            "--alignment",
            "a",
            "--datatype",
            "dna",
            "--model",
            "JC",
            "--reconciliation",
            "DTLX",
            "--parameter-mode",
            "fixed",
            "--dtl-parameters",
            "p",
            "--x-rate",
            "fixed:0",
            "--support-draws",
            "0",
            "--root-support",
            "off",
            "--x-root-mixture",
            mode,
        ]
        data = json.loads(subprocess.check_output(cmd, cwd=d, timeout=60))
    if mode == "beta":
        return data["x1_beta_profile"]
    fit = data["x1_copy_background"]
    return {
        "model": NAMES[k],
        "eta": eta,
        "rep": rep,
        "truth": count,
        "original": data["x1_root_mixture"]["mean_X"],
        "mixture": fit["mean_X"],
        "matched": fit["backgrounds"][k]["mean_X"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()
    verify(exe)
    print("exact enumeration passed", flush=True)
    tasks = [(k, eta, i) for k in range(3) for eta in (0, 0.4) for i in range(100)]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda task: draw(exe, task), tasks))
    with (args.directory / "draws.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    for k in range(0, len(rows), 100):
        x = np.array(
            [
                [r[t] for t in ["truth", "original", "mixture", "matched"]]
                for r in rows[k : k + 100]
            ]
        )
        print(
            rows[k]["model"],
            rows[k]["eta"],
            x.mean(axis=0),
            abs(x[:, 1:] - x[:, 0, None]).mean(axis=0),
        )


if __name__ == "__main__":
    main()
