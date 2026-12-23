"""Reopen the ordinary exhaustive winners with fixed-rate rooted NNI and no truth input."""

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import conversion_tree as sim
import numpy as np
import trees

CFG = sim.CFG
ROOTED = {frozenset(trees.summary(t)[1]): i for i, t in enumerate(sim.TREES)}
assert len(ROOTED) == 945


def alignment(row, cdf, patterns):
    # Regenerate the old paired input given its generating topology. The
    # first uniform variate selected the archived (H,G,history) tuple.
    group = CFG["mappings"].index(row["mapping"])
    flag = CFG["eta"].index(float(row["eta"]))
    rng = np.random.default_rng([CFG["seed"], group, flag, int(row["rep"])])
    rng.random()
    n = CFG["columns"]
    j = sim.UNROOTED.index(sim.SPLITS[int(row["true_G"])])
    data = patterns[:, np.searchsorted(cdf[j], rng.random(n), side="right")]
    pairs = sim.pairs(row["mapping"])
    d, r = pairs[rng.integers(len(pairs))]
    start = rng.integers(n - max(CFG["tract_lengths"]) + 1)
    probs = sim.jc(CFG["copy_distance"])[data[d]]
    copy = (rng.random((n, 1)) > np.cumsum(probs, axis=1)[:, :3]).sum(axis=1)
    span = slice(start, start + int(row["length"]))
    data[r, span] = copy[span]
    return data


def summarize(directory):
    """Use paired changes within each mapping and length."""
    with (directory / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    keys = {
        (r["mapping"], float(r["eta"]), int(r["length"]), int(r["rep"]), r["mode"]): r
        for r in rows
    }
    assert len(rows) == len(keys) == 7200
    result = []
    for names in (CFG["mappings"][:1], CFG["mappings"][1:]):
        n = CFG["replicates"]
        rng = np.random.default_rng(CFG["seed"])
        w = rng.multinomial(n, [1 / n] * n, size=(CFG["bootstrap_draws"], len(names)))
        weights = w.reshape(len(w), -1).astype(float) / (n * len(names))
        for eta in CFG["eta"]:
            for length in [0, 80, 160]:
                fields = [
                    "RF",
                    "profile_X",
                    "mix_X",
                    "abs_profile_error",
                    "abs_mix_error",
                ]
                fits = []
                for mode in ["control", "both"]:
                    batch = [
                        keys[m, eta, length, i, mode] for m in names for i in range(n)
                    ]
                    x = np.array([[float(r[k]) for k in fields[:3]] for r in batch])
                    truth = np.array([int(r["true_X"]) for r in batch])
                    fits.append(np.column_stack([x, abs(x[:, 1:] - truth[:, None])]))
                a, b = fits
                delta = b - a
                low, high = np.quantile(weights @ delta, [0.025, 0.975], axis=0)
                row = {
                    "stratum": "single" if len(names) == 1 else "multi",
                    "eta": eta,
                    "length": length,
                    "n": len(a),
                    "better": sum(delta[:, 0] < 0),
                    "worse": sum(delta[:, 0] > 0),
                }
                for i, k in enumerate(fields):
                    row[k + "_base"] = a[:, i].mean()
                    row[k + "_C"] = b[:, i].mean()
                    row[k + "_lo"] = low[i]
                    row[k + "_hi"] = high[i]
                result.append(row)
    with (directory / "summary.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=result[0])
        writer.writeheader()
        writer.writerows(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ["--aioi", "--catalog", "--directory"]:
        p.add_argument(k, type=Path, required=True)
    p.add_argument("--workers", type=int, default=2)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()
    logp, _, patterns = sim.pattern_tables()
    cdf = np.exp(logp).cumsum(axis=1)
    cdf[:, -1] = 1
    cats = {}
    for m in CFG["mappings"]:
        cats[m] = json.loads((args.catalog / (m + ".json")).read_bytes())
        sim.distribution(cats[m])
    with (args.catalog / "draws.csv").open() as f:
        inputs = [
            r
            for r in csv.DictReader(f)
            if float(r["prior"]) == 0 and int(r["length"]) in [0, 80, 160]
        ]
    assert len(inputs) == 3600

    def run(row):
        data = alignment(row, cdf, patterns)
        m = row["mapping"]
        first = int(row["winner"])
        truth = sim.SPLITS[int(row["true_G"])]
        values = []
        for mode in ("control", "both"):
            j = sim.native(
                exe,
                m,
                first,
                row["estimate"],
                data,
                extra=[
                    "--x-root-mixture",
                    "on",
                    "--conversion-search",
                    mode,
                    "--root-search",
                    "fixed",
                    "--topology-moves",
                    "nni",
                    "--branch-optimization",
                    "off",
                    "--candidate-refinements",
                    "8",
                ],
                command="infer",
            )
            a = j["conversion_search"]
            assert j["search"]["stop_reason"] == "no-improving-conversion-nni"
            assert a["rescored_neighbors"] == 8 * j["search"]["rounds"]
            if mode == "control":
                assert abs(float(row["joint"]) - a["initial_joint"]) < 1e-7
            winner = trees.summary(trees.parse(j["outputs"]["gene_tree_newick"]))
            index = ROOTED[frozenset(winner[1])]
            values.append(
                {
                    "mapping": m,
                    "eta": row["eta"],
                    "length": row["length"],
                    "rep": row["rep"],
                    "mode": mode,
                    "RF": len(truth ^ winner[2]),
                    "winner": index,
                    "profile_X": cats[m][index]["mean"],
                    "mix_X": j["x1_root_mixture"]["mean_X"],
                    "true_X": row["true_X"],
                    "rounds": j["search"]["rounds"],
                }
            )
        return values

    with (
        (args.directory / "results.csv").open("x") as f,
        ThreadPoolExecutor(args.workers) as pool,
    ):
        writer = None
        for i, rows in enumerate(pool.map(run, inputs)):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            if (i + 1) % 200 == 0:
                f.flush()
                print("paired inputs", i + 1, flush=True)
    summarize(args.directory)
    (args.directory / "manifest.json").write_text(json.dumps(sim.provenance(exe)))


if __name__ == "__main__":
    main()
