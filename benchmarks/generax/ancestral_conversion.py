"""Paired terminal and inherited conversion controls on known DNA genealogies."""

import argparse
import csv
import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import trees
from conversion_tree import BASES, TIPS, jc

SUITE = Path(__file__).with_name("ancestral_conversion_20261223.json")
CFG = json.loads(SUITE.read_text())
N = CFG["columns"]


def simulate(rng, nw, tips=TIPS, columns=N):
    nodes, root = trees.parse(nw)
    seq = np.empty((len(tips), columns), dtype=int)
    for i, node in enumerate(nodes):
        if i == root:
            node["value"] = rng.integers(4, size=columns)
        else:
            cdf = jc(node["length"])[nodes[node["parent"]]["value"]].cumsum(axis=1)
            node["value"] = (rng.random((columns, 1)) > cdf[:, :3]).sum(axis=1)
        if not node["children"]:
            seq[tips.index(node["label"])] = node["value"]
    return seq


def dataset(rep):
    rng = np.random.default_rng([CFG["seed"], rep])
    seq = simulate(rng, CFG["gene_tree"])
    copied = simulate(rng, CFG["grafted_tree"])
    terminal = (rng.random((N, 1)) > jc(0.01)[seq[0]].cumsum(axis=1)[:, :3]).sum(axis=1)
    start = int(rng.integers(N - 240 + 1))
    for label in CFG["conditions"]:
        data = seq.copy()
        n = {"none": 0, "terminal80": 80, "ancestral80": 80, "ancestral240": 240}[label]
        region = slice(start, start + n)
        if label.startswith("terminal"):
            data[2, region] = terminal[region]
        else:
            data[:, region] = copied[:, region]
        yield label, data, start + 1, n


def inputs(tmp, exe, nw):
    p = Path(tmp)
    for name, t in [
        ("s", CFG["species_tree"]),
        ("g", nw),
        ("r", json.dumps(CFG["rates"])),
        (
            "m",
            "gene\tspecies\n"
            + "".join(f"{x}\t{y}\n" for x, y in zip(TIPS, CFG["mapping"])),
        ),
    ]:
        (p / name).write_text(t + "\n")
    return [
        str(exe),
        "evaluate",
        "--datatype",
        "dna",
        "--model",
        "JC",
        "--alignment",
        "a",
        "--species-tree",
        "s",
        "--gene-tree",
        "g",
        "--mapping",
        "m",
        "--reconciliation",
        "DTLX",
        "--dtl-parameters",
        "r",
        "--parameter-mode",
        "fixed",
        "--x-rate",
        f"fixed:{CFG['eta']}",
        "--support-draws",
        "0",
        "--root-support",
        "off",
    ]


def call(tmp, cmd, data, timeout=60):
    (Path(tmp) / "a").write_text(
        "".join(f">{x}\n{''.join(BASES[v])}\n" for x, v in zip(TIPS, data))
    )
    return json.loads(subprocess.check_output(cmd, cwd=tmp, timeout=timeout))


def profile(exe, rep):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        cmd = inputs(tmp, exe, CFG["gene_tree"]) + ["--conversion-profile", "both"]
        for tag, data, start, n in dataset(rep):
            j = call(tmp, cmd, data)
            a = j["ancestral_conversion_profile"]
            t = j["conversion_profile"]
            assert a["ordered_pairs"] == 2 and t["ordered_pairs"] == 4
            vals = [0, t["log_likelihood_ratio"], a["log_likelihood_ratio"]]
            choice = int(np.argmax(vals))
            c = a["candidate"]
            correct = False
            if c and choice == 2 and tag.startswith("ancestral"):
                assert c["species_clade"] == ["A", "B"]
                overlap = max(0, min(start + n, c["end"] + 1) - max(start, c["start"]))
                correct = (
                    c["donor"] == ["a", "b"]
                    and c["recipient"] == ["c", "d"]
                    and overlap / (n + c["end"] + 1 - c["start"] - overlap) >= 0.5
                )
            rows.append(
                {
                    "rep": rep,
                    "condition": tag,
                    "terminal": vals[1],
                    "ancestral": vals[2],
                    "choice": choice,
                    "correct": int(correct),
                }
            )
    return rows


def write(out, exe, rows):
    with (out / "results.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    (out / "manifest.json").write_text(
        json.dumps(
            {
                k: hashlib.sha256(p.read_bytes()).hexdigest()
                for k, p in [("exe", exe), ("suite", SUITE)]
            }
        )
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--directory", required=True, type=Path)
    p.add_argument("--workers", default=4, type=int)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()
    with ThreadPoolExecutor(args.workers) as pool:
        rows = [
            r
            for batch in pool.map(lambda i: profile(exe, i), range(CFG["replicates"]))
            for r in batch
        ]
    write(args.directory, exe, rows)
    for label in CFG["conditions"]:
        sample = [r for r in rows if r["condition"] == label]
        print(
            label,
            np.bincount([x["choice"] for x in sample], minlength=3),
            sum(r["correct"] for r in sample),
            np.median([x["ancestral"] for x in sample]),
        )


if __name__ == "__main__":
    main()
