"""Measure topology recovery after true ancestral and terminal overwrites."""

import argparse
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import trees
from ancestral_conversion import CFG, call, dataset, inputs, write
from conversion_tree_panel import render


def perturb(rep):
    # Cycle over the eight starting NNIs without consulting the alignment.
    nodes, root = trees.parse(CFG["gene_tree"])
    j, side = divmod(rep % 8, 2)
    k = [i for i, node in enumerate(nodes) if node["children"] and i != root][j]
    p = nodes[k]["parent"]
    a, b = nodes[p]["children"], nodes[k]["children"]
    other = 1 - a.index(k)
    a[other], b[side] = b[side], a[other]
    return render((nodes, root))


def trial(exe, rep):
    rows = []
    truth = trees.summary(trees.parse(CFG["gene_tree"]))
    with tempfile.TemporaryDirectory() as tmp:
        cmd = inputs(tmp, exe, perturb(rep))
        cmd[1] = "infer"
        cmd += [
            "--root-search",
            "fixed",
            "--branch-optimization",
            "off",
            "--topology-moves",
            "nni",
            "--candidate-refinements",
            "8",
            "--x-root-mixture",
            "on",
            "--conversion-search",
        ]
        for label, seq, _, _ in dataset(rep):
            for mode in ["control", "terminal", "both"]:
                j = call(tmp, [*cmd, mode], seq)
                assert j["search"]["stop_reason"] == "no-improving-conversion-nni"
                s = j["conversion_search"]
                assert s["selection_joint"] >= s["initial_joint"] - 1e-8
                assert s["rescored_neighbors"] == 8 * j["search"]["rounds"]
                tree = trees.summary(trees.parse(j["outputs"]["gene_tree_newick"]))
                rows.append(
                    {
                        "rep": rep,
                        "condition": label,
                        "mode": mode,
                        "RF": len(tree[2] ^ truth[2]),
                        "rooted_RF": len(tree[1] ^ truth[1]),
                        "X": j["x1_root_mixture"]["mean_X"],
                        "rounds": j["search"]["rounds"],
                        "gain": s["selection_joint"] - s["initial_joint"],
                    }
                )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()
    with ThreadPoolExecutor(args.workers) as pool:
        rows = [
            r
            for batch in pool.map(lambda i: trial(exe, i), range(CFG["replicates"]))
            for r in batch
        ]
    write(args.directory, exe, rows)
    for label in CFG["conditions"]:
        for mode in ["control", "terminal", "both"]:
            a = [r for r in rows if r["condition"] == label and r["mode"] == mode]
            values = np.array([[r["RF"], r["rooted_RF"], r["X"]] for r in a])
            print(label, mode, len(a), values.mean(axis=0), (values[:, 0] == 0).sum())


if __name__ == "__main__":
    main()
