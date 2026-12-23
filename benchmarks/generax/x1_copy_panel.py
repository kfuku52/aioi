"""Paired single-species controls, including rare X and count uncertainty."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import random
import statistics
import subprocess
import tempfile

from copy_background import NAMES, sizes
from x1_fit_prior import train
from x1_hierarchy_panel import CFG, report, sim, EXAMPLES, manifest


def generate(n, model, eta, seed):
    rng = random.Random(seed)
    labels = [f"g{i:05}" for i in range(n)]
    rng.shuffle(labels)
    events = set()

    def tree(a):
        if len(a) == 1:
            return a[0]
        j = rng.choices(range(1, len(a)), weights=sizes(len(a), model))[0]
        return tree(a[:j]), tree(a[j:])

    def tips(t):
        return [t] if isinstance(t, str) else tips(t[0])+tips(t[1])

    def rotate(t):
        if isinstance(t, str):
            return t
        inner = [i for i in (0, 1) if isinstance(t[i], tuple)]
        if inner and rng.random() < eta:
            k = rng.choice(inner)
            a, b = t[k][::rng.choice([-1, 1])]
            d = t[1-k]
            events.add(tuple(tuple(sorted(tips(v))) for v in (t, t[k], (a, d), b)))
            return f"(({rotate(a)}:.1,{rotate(d)}:.1):.1,{rotate(b)}:.1)"
        return f"({rotate(t[0])}:.1,{rotate(t[1])}:.1)"

    return labels, rotate(tree(labels))+";", events


def evaluate(exe, task, prior, draws, n, scale=False):
    model, rep, eta, seed = task
    labels, newick, truth = generate(n, model, eta, seed)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d/"g").write_text(newick+"\n")
        (d/"s").write_text(sim.CFG["species_tree"]+"\n")
        (d/"r").write_text(json.dumps(sim.CFG["rates"]))
        (d/"m").write_text("gene\tspecies\n"+"".join(f"{x}\tA\n" for x in labels))
        (d/"a").write_text("".join(f">{x}\nACGT\n" for x in labels))
        cmd = [exe, "evaluate", "--reconciliation", "DTLX", "--parameter-mode", "fixed",
               "--dtl-parameters", "r", "--x-rate", "fixed:0", "--datatype", "dna", "--model", "JC",
               "--alignment", "a", "--gene-tree", "g", "--species-tree", "s", "--mapping", "m",
               "--root-support", "off", "--support-draws", "0"]

        def invoke(k):
            options = [] if k is None else ["--x-posterior", prior, "--x-draws", str(k)]
            if k:
                options.extend(["--support-seed", str(seed)])
            return json.loads(subprocess.check_output(cmd+options, cwd=tmp, timeout=300))

        if scale:
            baseline = invoke(None)
            for k in [None, 0, 64]:
                times, peaks = [], []
                for i in range(4):
                    x = invoke(k)
                    for key in ["scores", "outputs", "reconciliation_state_sha256"]:
                        assert baseline[key] == x[key], key
                    if k is not None:
                        pair = [x["x1_posterior"][key] for key in ["expected_X", "probability_any_X"]]
                        if k == 0 and i == 0:
                            target = pair
                        assert target == pair
                    if i:
                        times.append(x["runtime"]["seconds"])
                        peaks.append(x["runtime"]["peak_rss_bytes"]/2**20)
                print(n, k, statistics.median(times), max(peaks), times, flush=True)
            return
        x = invoke(draws)
    v = x["x1_posterior"]
    if not draws:
        return v
    s = v["sample"]
    assert s["threshold"] == CFG["threshold"]
    found = {tuple(map(tuple, row["feature"][1:])) for row in s["calls"]}
    lo, hi = s["count_interval_95"]
    return dict(mapping=model, eta=eta, rep=rep, mode=prior.stem, truth=len(truth),
                mean=v["expected_X"], mae=abs(v["expected_X"]-len(truth)),
                tp=len(found & truth), fp=len(found - truth), fn=len(truth - found),
                p_any=v["probability_any_X"], coverage=lo <= len(truth) <= hi)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--directory", required=True, type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--scale", action="store_true")
    mode.add_argument("--oracle-check", action="store_true")
    args = p.parse_args()
    exe = args.aioi.resolve()
    directory = args.directory.resolve()
    directory.mkdir()
    (directory / "manifest.json").write_text(json.dumps(manifest(exe)))
    if args.scale:
        for n in CFG["scale_checks"]:
            evaluate(exe, (NAMES[2], 0, .05, CFG["seed"]+n),
                     EXAMPLES/"beta.json", 0, n, scale=True)
        return
    spec = CFG["single_species"]
    n = spec["tips"]
    shared = directory / "shared.json"
    shared.write_text(json.dumps({"background": "beta", "components": [
        dict(weight=.5 if i == 0 else .05, within=i/10, mixed=0, slope=0, beta=-1.5)
        for i in range(11)]}))
    dtl = directory / "dtl.json"
    dtl.write_text(json.dumps({"background": "dtl", "components": [
        dict(weight=.5 if i == 0 else .05, within=i/10, mixed=i/10, slope=0)
        for i in range(11)]}))
    # A deliberately informed diagnostic to test identifiability with known
    # parameters. Never pass generator information to a fitted method.
    oracle = {}
    for name, beta in zip(NAMES, [-1.5, -1., 0.]):
        for eta in spec["eta"]:
            folder = directory / f"{name}-{eta}"
            folder.mkdir()
            path = folder / "oracle.json"
            path.write_text(json.dumps({"background": "beta", "components": [
                dict(weight=1, within=eta, mixed=0, slope=0, beta=beta)]}))
            oracle[name, eta] = path
    train_cfg = CFG["training"]
    rates = train_cfg["eta_cycle"]
    train_cases = [(NAMES[i % 3], i, rates[i % len(rates)], CFG["seed"] + i)
                   for i in range(train_cfg["per_mapping"])]
    tests = [(model, i, eta, CFG["seed"] + 10000*(j+1) + i)
             for j, model in enumerate(spec["backgrounds"]) for eta in spec["eta"]
             for i in range(spec["replicates"])]
    if args.oracle_check:
        def known(t):
            return evaluate(exe, t, oracle[t[0], t[2]], CFG["oracle_check_draws"], n)
        with ThreadPoolExecutor(4) as pool:
            report(directory, list(pool.map(known, tests)))
        return
    learned = directory / "trained.json"
    with ThreadPoolExecutor(4) as pool:
        values = list(pool.map(lambda t: evaluate(exe, t, EXAMPLES/"beta.json", 0, n), train_cases))
        learned.write_text(json.dumps(train(values, train_cfg["em_strength"]), indent=2))
        jobs = [(t, path) for t in tests
                for path in (dtl, shared, EXAMPLES/"beta.json", learned, oracle[t[0], t[2]])]
        rows = list(pool.map(lambda j: evaluate(exe, j[0], j[1], CFG["draws"], n), jobs))
    report(directory, rows)
    for mode in ("dtl", "shared", "beta", "trained", "oracle"):
        group = [r for r in rows if r["mode"] == mode]
        hits = [r["p_any"] for r in group if r["truth"]]
        misses = [r["p_any"] for r in group if not r["truth"]]
        auc = statistics.mean((a > b) + .5*(a == b) for a in hits for b in misses)
        print(mode, "positives", len(hits), "AUC", auc,
              "coverage", statistics.mean(r["coverage"] for r in group))


if __name__ == "__main__":
    main()
