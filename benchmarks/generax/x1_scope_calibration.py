"""Controlled X1 nulls and positive controls, with D/T/L and the gene tree fixed."""
import argparse
import bisect
import concurrent.futures
import csv
import functools
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile

SUITE = Path(__file__).with_name("x1_scope_calibration_20261223.json")


def generator(d):
    # Ordered offspring, full detection and no T/L. Given n tips in a
    # terminal branch, every full plane binary tree has the same mass.
    pd, ps = d / (1 + d), 1 / (1 + d)

    @functools.cache
    def terminal(n):
        return math.comb(2*n-2, n-1) / n * pd**(n-1) * ps**n

    @functools.cache
    def weights(a, b):
        if not b:
            if a == 1:
                return [ps], [None]
            pairs = [(i, 0) for i in range(1, a)]
            values = [pd * terminal(i) * terminal(a-i) for i, _ in pairs]
            assert math.isclose(sum(values), terminal(a), rel_tol=1e-12)
        else:
            # Both species observed implies crown origin. Either an S
            # or a D with both species represented in both descendants.
            pairs = [None]
            values = [ps * terminal(a) * terminal(b)]
            for i in range(1, a):
                for j in range(1, b):
                    pairs.append((i, j))
                    values.append(pd * weights(i, j)[0][-1] * weights(a-i, b-j)[0][-1])
        return list(itertools.accumulate(values)), pairs

    def draw(rng, a, b, sp="A"):
        cdf, pairs = weights(a, b)
        pair = pairs[bisect.bisect_left(cdf, rng.random() * cdf[-1])]
        if pair is None:
            return (draw(rng, a, 0), draw(rng, b, 0, "B")) if b else sp
        i, j = pair
        return draw(rng, i, j, sp), draw(rng, a-i, b-j, sp)
    return draw


def leaves(t):
    return t if isinstance(t, str) else leaves(t[0]) + leaves(t[1])


def rotate(t, rng, within, mixed):
    if isinstance(t, str):
        return t
    children = [i for i in (0, 1) if isinstance(t[i], tuple)]
    rate = within if len(set(leaves(t))) == 1 else mixed
    def recurse(child):
        return rotate(child, rng, within, mixed)
    if children and rng.random() < rate:
        i = rng.choice(children)
        x, y = rng.sample(t[i], 2)
        return (recurse(x), recurse(t[1-i])), recurse(y)
    return recurse(t[0]), recurse(t[1])


def shape(n, balanced):
    if n == 1:
        return "A"
    left = n//2 if balanced else 1
    return shape(left, balanced), shape(n-left, balanced)


def inputs(suite):
    draw = generator(suite["duplication"])
    for a, b, w, m in suite["cases"]:
        for rep in range(suite["replicates"]):
            # Use paired latent trees across the two-species controls.
            seed = f"{suite['seed']}/{a}/{b}/{rep}"
            tree = draw(random.Random(seed), a, b)
            yield (a, b, w, m, "sample", rep), rotate(tree, random.Random(seed+"/x"), w, m)
    for n in suite["shape_controls"]:
        for balanced in (False, True):
            yield (n, 0, 0, 0, "balanced" if balanced else "comb", 0), shape(n, balanced)


def evaluate(exe, cfg, item):
    (a, b, w, m, series, rep), tree = item
    genes = []
    def emit(t):
        if isinstance(t, str):
            genes.append(t)
            return f"g{len(genes)}"
        return f"({emit(t[0])}:0.1,{emit(t[1])}:0.1)"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/"g").write_text(emit(tree)+";\n")
        assert genes.count("A") == a and genes.count("B") == b
        (p/"s").write_text(cfg["species"]+"\n")
        (p/"a").write_text("".join(f">g{i+1}\nACTG\n" for i in range(a+b)))
        (p/"m").write_text("gene\tspecies\n"+"".join(f"g{i}\t{s}\n" for i,s in enumerate(genes,1)))
        (p/"r").write_text(json.dumps({k:cfg[k] for k in ("duplication","transfer","loss")}))
        # Interior eta makes even observations impossible at eta=0 scorable.
        cmd = [exe] + ("evaluate --species-tree s --gene-tree g --mapping m --alignment a "
                "--datatype dna --model JC --parameter-mode fixed --dtl-parameters r "
                "--reconciliation DTLX --x-rate fixed:0.5 --root-support off "
                "--support-draws 0 --x-scope-profile on").split()
        result = subprocess.run(cmd, cwd=p, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError((item[0], result.returncode, result.stderr[:250]))
        j = json.loads(result.stdout)
        z = j["x1_scope_profile"]
        assert z["status"] == "ok" and z["log_split"] >= z["log_shared"]
        assert z["log_shared"] >= j["scores"]["log_reconciliation"]-1e-8
        if not b:
            assert z["eta_mixed"] is None and z["gain_over_shared"] < 1e-8
        if w == m == 0:
            assert z["log_no_x"] is not None
        # A positive estimate need not produce a positive call. Decode
        # the fitted shared model, still conditioning on the true root.
        calls, blocks = None, None
        if z["eta_shared"] is not None:
            calls, blocks = 0, 0
            if z["eta_shared"] > 0:
                fixed = cmd[:cmd.index("--x-rate")] + [
                    "--x-rate", f"fixed:{z['eta_shared']}", "--root-support", "off",
                    "--support-draws", str(cfg["support_draws"]), "--support-roots", "fixed",
                    "--support-seed", str(cfg["seed"]+rep), "--traceback-mode", "viterbi_derivation"]
                decoded = json.loads(subprocess.check_output(fixed,cwd=p,timeout=60))
                assert abs(decoded["scores"]["log_reconciliation"]-z["log_shared"]) < 1e-7
                out = decoded["outputs"]
                report = out["observable_event_support"]
                assert report["status"] == "ok" and report["draws_completed"] == cfg["support_draws"]
                assert report["threshold"] == cfg["support_threshold"]
                calls = sum(x["feature"][0]=="X" for x in report["calls"])
                blocks = len(out["reconciliation_document"]["transformations"][0]["blocks"])
        return dict(a=a,b=b,true_within=w,true_mixed=m,series=series,rep=rep,
                    shared_X_calls=calls,shared_X_blocks=blocks,**z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    cfg = json.loads(SUITE.read_bytes())
    exe = args.aioi.resolve()
    print("executable",hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
    run = functools.partial(evaluate,exe,cfg)
    group = []
    with args.output.open("x", newline="") as f, concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for i,row in enumerate(pool.map(run,inputs(cfg))):
            if i == 0:
                writer = csv.DictWriter(f,fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            if row["series"] == "sample":
                group.append(row)
            if len(group) == cfg["replicates"]:
                f.flush()
                assert all(x["eta_shared"] is not None for x in group)
                print(row["a"], row["b"], row["true_within"], row["true_mixed"],
                      "shared_gain", sum(x["log_no_x"] is None or
                          x["log_shared"] - x["log_no_x"] > cfg["positive_gain"] for x in group),
                      "split_gain", sum(x["gain_over_shared"] > cfg["positive_gain"] for x in group),
                      "any_block", sum(x["shared_X_blocks"] > 0 for x in group),
                      "any_call", sum(x["shared_X_calls"] > 0 for x in group), flush=True)
                group.clear()
    assert not group


if __name__ == "__main__":
    main()
