"""Paired development experiment on observed finite sets of rooted trees."""
import argparse
import hashlib
import json
import math
import platform
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import trees
import xc_factorial as f
from event_accuracy import native_events
from x1_fit_prior import train

PLAN = Path(__file__).with_name("xc_calibrate_20261223.json")
P = json.loads(PLAN.read_bytes())
N = P["columns"]
E = np.array(P["eta"])
GRID = P["grid"]
BASE_X = np.array([0., 0., 1., 0.])
BASE_C = np.array([.5, .5, 0., 0., 0.])
CELLS = [(0, 0), (0, 1), (1, 0), (1, 1)]
assert N == f.N and E[2] == .2 and GRID[0] == [100, .01]


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def summary(nw):
    return trees.summary(trees.parse(nw))


def signature(h, g):
    """Recover the single changed join from the pruned, relabelled trees."""
    old, new = summary(h)[1], summary(g)[1]
    a, = old-new
    b, = new-old
    u = a | b
    assert u in old & new and a & b
    for v in (a & b, a-b, b-a):
        assert len(v) == 1 or v in old & new
    return list(map(sorted, (u, a, b, u-b)))


def generate(part, i):
    rng = np.random.default_rng([P["seed"], part, i])
    h = P["H"]
    lengths = {n: float(rng.uniform(*bounds)) for s, bounds in P["lengths"].items() for n in s}
    tips = "abcdefghij"
    lost = {rng.choice(list("ab")), "h"} if i & 1 else set()
    kept = sorted(set(tips)-lost)
    names = dict(zip(kept, rng.permutation(list(tips[:len(kept)])).tolist()))
    mapping = dict(sorted((names[n], P["mapping"][tips.index(n)]) for n in kept))
    alt = f.rotate(h, str(rng.choice(list("lr"))), int(rng.integers(2)))

    # Suppress lost descendants for tree truth only. Simulate through the
    # original AB stems, retaining the actual midpoint before either loss.
    def prune(tree, n):
        if n in lost:
            return None
        length = lengths.get(n, 0.)
        if n not in tree:
            return names[n], length
        children = list(filter(None, (prune(tree, v) for v in tree[n])))
        if len(children) == 1:
            label, edge = children[0]
            return label, edge+length
        return "(" + ",".join(f"{s}:{t}" for s, t in children) + ")", length

    latent = prune(h, "t")[0]+";"
    size = int(rng.choice(P["short" if i & 4 else "long"]))
    start = int(rng.integers(1, N-size))
    region = slice(start, start+size)
    distance = P["distances"][int(bool(i & 8))]
    pairs = [a+b for a, b in zip(tips[:5], tips[5:]) if a in kept and b in kept]
    d, a = rng.permutation(list("pq" if i & 2 else rng.choice(pairs)))
    donor, recipient = [sorted(names[v] for v in h.get(n, n) if v in kept) for n in (d, a)]
    tract = dict(scope="ancestral" if i & 2 else "terminal", donor=donor, recipient=recipient,
                 start=start+1, end=start+size)
    noise = {n: rng.random(N) for n in sorted(lengths)}
    mid = {n: rng.random(N) for n in "pq"}
    copy = rng.random(N)
    root = rng.integers(4, size=N)
    for x, tree in enumerate((h, alt)):
        state = {"t": root}
        midpoint = {}

        def descend(u):
            for v in tree.get(u, ""):
                base, edge = state[u], lengths[v]
                if v in mid:
                    edge /= 2
                    midpoint[v] = base = f.mutate(base, edge, mid[v])
                state[v] = f.mutate(base, edge, noise[v])
                descend(v)

        descend("t")
        g = prune(tree, "t")[0]+";"
        event = signature(latent, g) if x else None
        seq = {names[n]: state[n].copy() for n in kept}
        for c in (0, 1):
            if c:
                if i & 2:
                    state[a] = f.mutate(midpoint[d], distance+lengths[a]/2, copy)
                    descend(a)
                else:
                    state[a] = f.mutate(state[d], distance, copy)
                for n in h.get(a, a):
                    if n in kept:
                        seq[names[n]][region] = state[n][region]
            dna = {k: "".join(f.BASES[seq[k]]) for k in mapping}
            truth = dict(H=latent, G=g, X=event, C=tract if c else None, distance=distance)
            yield (x, c), ((dna, mapping), truth)


def neighbors(nw):
    """Anchor plus both rooted swaps at each internal child."""
    nodes, root = trees.parse(nw)

    def emit(i):
        n = nodes[i]
        subtree = n["label"] or "("+",".join(map(emit, n["children"]))+")"
        return subtree + (";" if i == root else ":"+str(n["length"]))

    yield nw
    for j, node in enumerate(nodes):
        kids = node["children"]
        if j == root or not kids:
            continue
        above = nodes[node["parent"]]["children"]
        s = 1-above.index(j)
        for k in range(2):
            above[s], kids[k] = kids[k], above[s]
            yield emit(root)
            above[s], kids[k] = kids[k], above[s]


def check(j, eta):
    m, s, run = j["model"], j["scores"], j["runtime"]
    assert (m["substitution"], m["reconciliation"], m["discordance_model"]) == ("JC", "DTLX", "X1")
    assert m["eta"] == eta and m["parameter_mode"] == "fixed" and m["ascertainment"] == "at-least-one"
    assert all(m["dtl_parameters"][k] == v for k, v in P["rates"].items())
    assert run["threads"] == 1 and run["sites"] == N and run["peak_rss_bytes"] > 0
    assert s["feasible"] and s["objective_kind"] == "joint_tree_ml"
    f.close(s["objective_value"], s["log_reconciliation"] + s["log_sequence"])


class Native:
    def __init__(self, folder, exe, dna, mapping):
        self.folder = folder
        self.start = trees.nj_start(dna, P["nj_seed"])
        self.cmd = f.inputs(folder, exe, self.start) + ["--threads", "1"]
        (folder/"a").write_text("".join(f">{k}\n{v}\n" for k, v in dna.items()))
        (folder/"m").write_text("gene\tspecies\n"+"".join(f"{k}\t{v}\n" for k, v in mapping.items()))
        (folder/"s").write_text(P["species"]+"\n")
        (folder/"r").write_text(json.dumps(P["rates"]))
        self.cost = []
        self.searches = []

    def call(self, nw, eta=.2, grid=None, search=None, decode=False):
        (self.folder/"g").write_text(nw+"\n")
        cmd = self.cmd.copy()
        cmd[cmd.index("--x-rate")+1] = f"fixed:{eta}"
        if grid is not None:
            cmd += ["--conversion-profile", "recurrent", "--conversion-ancestry", "expanded",
                    "--conversion-mean-length", str(grid[0]), "--conversion-distance", str(grid[1])]
        if search:
            cmd[1] = "infer"
            cmd += ["--root-search", search, "--topology-moves", "nni",
                    "--max-rounds", str(P["rounds"]), "--max-evaluations", str(P["evaluations"]),
                    "--branch-optimization", "on" if search == "all" else "off"]
            if grid:
                cmd += ["--conversion-search", "recurrent", "--conversion-guide", "off",
                        "--candidate-refinements", "32"]
        if decode:
            cmd += ["--traceback-mode", "viterbi_derivation"]
        log = {}
        j = f.invoke(cmd, self.folder, log, cmd[1])
        check(j, eta)
        if search:
            stop = "no-improving-conversion-nni" if grid else "no-improving-tested-move"
            assert log["stop"] == stop and j["search"]["root_search_mode"] == search
            self.searches.append([stop, log["rounds"]])
            if grid:
                v = j["conversion_search"]
                assert v["mode"] == "recurrent" and v["status"] == "ok"
                assert not (v["branch_trials"] or v["rate_trials"])
                assert v["rescored_neighbors"] == j["search"]["topology_candidates"]
                assert log["evaluations"] == 1+2*v["rescored_neighbors"]
        else:
            assert summary(nw) == summary(j["outputs"]["gene_tree_newick"])
        if decode:
            assert j["traceback"]["mode"] == "viterbi_derivation"
        phase = search or ("decode" if decode else "profile" if grid else "eta")
        self.cost.append([phase, log[cmd[1]+"_seconds"], j["runtime"]["peak_rss_bytes"],
                          log.get("evaluations", 1)])
        return j


def positive(p, grid):
    """Remove the empty path and divide by the prior probability of a start."""
    assert p["status"] == "ok" and p["ancestry"] == "expanded" and p["terminal_pairs"] > 0
    assert [p["mean_length"], p["distance"]] == grid
    f.close((1-p["start_probability"])**N, .5)
    y = math.log(2)+p["log_likelihood_ratio"]
    assert math.isfinite(y) and y > 0
    f.close(p["probability_no_c"], math.exp(-y))
    return y + math.log(-math.expm1(-y))


def evaluate(cli, nw):
    profiles, rec = [], []
    for grid in GRID:
        j = cli.call(nw, grid=grid)
        s = j["scores"]
        if not profiles:
            seq, fixed = s["log_sequence"], s["log_reconciliation"]
        f.close(seq, s["log_sequence"])
        f.close(fixed, s["log_reconciliation"])
        profile = j["recurrent_conversion_profile"]
        if profiles:
            for key in ("added_pairs", "ancestral_pairs", "terminal_pairs"):
                assert profile[key] == profiles[0][key]
        f.locate(None, profile["map_tracts"])
        profiles.append(profile)
    for e in E:
        if e == .2:
            rec.append(fixed)
        else:
            s = cli.call(nw, e)["scores"]
            f.close(seq, s["log_sequence"])
            rec.append(s["log_reconciliation"])
    return dict(tree=nw, seq=seq, rec=rec, profiles=profiles)


def candidates(cli):
    ordinary = cli.call(cli.start, search="all")
    anchor = cli.call(ordinary["outputs"]["gene_tree_newick"], grid=GRID[0], search="fixed")
    nw = anchor["outputs"]["gene_tree_newick"]
    proposals = list(neighbors(nw))
    assert len({frozenset(summary(t)[1]) for t in proposals}) == len(proposals) == 2*len(summary(nw)[0])-3
    rows = [evaluate(cli, t) for t in proposals]
    scores = [r["seq"]+r["rec"][2]+r["profiles"][0]["log_likelihood_ratio"] for r in rows]
    f.close(scores[0], anchor["conversion_search"]["selection_joint"])
    f.close(scores[0], max(scores))
    return rows


def logsum(a, axis):
    return np.logaddexp.reduce(a, axis=axis)


def posterior(logs, weights):
    keep = weights > 0
    assert np.all(weights >= 0) and math.isclose(sum(weights), 1)
    v = np.zeros_like(weights, dtype=float)
    z = logs[keep]+np.log(weights[keep])
    v[keep] = np.exp(z-logsum(z, 0))
    return v/v.sum()


def surface(rows):
    rec = np.array([r["rec"] for r in rows])
    q = rec-logsum(rec, 0)
    pos = [[0.] + [positive(p, g) for p, g in zip(r["profiles"], GRID, strict=True)] for r in rows]
    likelihood = np.array(pos)+np.array([r["seq"] for r in rows])[:, None]
    assert np.isfinite(likelihood).all() and np.isfinite(q).all()
    return q, likelihood


def mix(a, weights):
    keep = weights > 0
    return logsum(a[:, keep]+np.log(weights[keep]), 1)


def evidence(q, l, part):
    if part == 0:
        return logsum(q+mix(l, BASE_C)[:, None], 0)
    assert part == 1
    return logsum(l+mix(q, BASE_X)[:, None], 0)


def fit(data, center):
    reports = [dict(status="ok", background="finite", components=[
        dict(weight=w, log_evidence=v) for w, v in zip(center, row, strict=True)]) for row in data]
    result = train(reports, P["strength"])
    return np.array([c["weight"] for c in result["components"]])


def predict(cli, rows, q, l, wx, wc):
    scores = mix(q, wx)+mix(l, wc)
    k = int(np.argmax(scores))
    row = rows[k]
    nw = row["tree"]
    ex, ec = posterior(q[k], wx), posterior(l[k], wc)
    # Conditional on a given tree, zero blocks implies H=G and a skip
    # at every eligible parent. The native ascertainment factor cancels.
    nodes, _ = trees.parse(nw)
    m = sum(any(nodes[c]["children"] for c in n["children"]) for n in nodes)
    r = np.array(row["rec"])
    p0 = np.exp(r[0]-r+m*np.log1p(-E))
    assert max(p0) <= 1+1e-8
    eta = float(ex @ E)
    j = cli.call(nw, eta, decode=True)
    f.close(j["scores"]["log_sequence"], row["seq"])
    events = native_events(j["outputs"]["reconciliation_document"])["X"]
    cond = ec[1:]/ec[1:].sum()
    prof = row["profiles"][int(cond.argmax())]
    calls = prof["map_tracts"] if 1-ec[0] >= P["occurrence_cut"] else []
    return dict(tree=nw, x_calls=list(map(json.loads, events)), c_calls=calls,
                px=float(max(0, 1-ex @ p0)), pc=float(1-ec[0]), eta=eta,
                params=(cond @ GRID).tolist(), added=prof["added_pairs"], winner=k)


def metrics(t, pred):
    x, c = t["X"], t["C"]
    xs, cs = pred["x_calls"], pred["c_calls"]
    a, b = summary(t["G"]), summary(pred["tree"])
    assert a[0] == b[0]
    iou = f.locate(c, cs)
    sites = sum(v["end"]-v["start"]+1 for v in cs)
    hit = sum(max(0, min(v["end"], c["end"])-max(v["start"], c["start"])+1)
              for v in cs if c and f.locate(c, [v]))
    size = c["end"]-c["start"]+1 if c else 0
    return dict(rf=len(a[2]^b[2]), rooted_rf=len(a[1]^b[1]), iou=iou,
                xb=(pred["px"]-bool(x))**2, cb=(pred["pc"]-bool(c))**2,
                **f.counts("x", len(xs), x in xs, int(bool(x))),
                **f.counts("pos", len(xs), bool(x) and any(v[0] == x[0] for v in xs), int(bool(x))),
                **f.counts("c", len(cs), iou >= P["iou"], int(bool(c))),
                **f.counts("site", sites, hit, size))


def process(folder, exe, obs, part, weights):
    cli = Native(folder, exe, *obs)
    rows = candidates(cli)
    q, l = surface(rows)
    out = dict(input=sha(obs), inventory=sha(rows), candidates=len(rows), cost=cli.cost, searches=cli.searches)
    if part < 2:
        out["evidence"] = evidence(q, l, part).tolist()
    else:
        out["arms"] = {name: predict(cli, rows, q, l, weights[0] if x else BASE_X,
                                     weights[1] if c else BASE_C)
                       for name, (x, c) in P["arms"].items()}
    return out


def panel(exe, directory, repeat):
    weights = []
    with (directory/"runs.jsonl").open("x") as log:
        for part, (name, n) in enumerate(P["partitions"].items()):
            data = []
            ids = P["repeat"] if repeat and part == 2 else range(n)
            for i in ids:
                for (x, c), (obs, t) in generate(part, i):
                    if part < 2 and (x, c) != divmod(i//16, 2):
                        continue
                    key = [part, i, x, c]
                    try:
                        with tempfile.TemporaryDirectory() as d:
                            out = process(Path(d), exe, obs, part, weights)
                        if part < 2:
                            data.append(out["evidence"])
                        else:
                            for pred in out["arms"].values():
                                pred.update(metrics(t, pred))
                            out["truth"] = t
                        print(json.dumps(dict(key=key, **out), allow_nan=False), file=log, flush=True)
                    except Exception as error:
                        print(json.dumps(dict(key=key, error=repr(error))), file=log)
                        raise
                if (i+1) % 8 == 0:
                    print(name, i+1, flush=True)
            if part < 2:
                assert len(data) == n
                weights.append(fit(data, [.25]*4 if part == 0 else [.5]+[.125]*4))
    return [w.tolist() for w in weights]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--repeat", action="store_true", help="Retrain and repeat the frozen test subset")
    a = p.parse_args()
    exe, d = a.aioi.resolve(strict=True), a.directory
    if not __debug__ or f.digest(exe) != P["binary_sha256"] or P["timeout_seconds"] != f.P["timeout_seconds"]:
        p.error("Require assertions, recorded timeout and baseline SHA-256")
    d.mkdir()
    driver = f.digest(Path(__file__))
    plan = f.digest(PLAN)
    start = time.perf_counter()
    weights = panel(exe, d, a.repeat)
    assert plan == f.digest(PLAN) and driver == f.digest(Path(__file__))
    info = dict(weights=weights, repeat=a.repeat, wall=time.perf_counter()-start,
                python_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                python=sys.version, numpy=np.__version__, system=platform.platform(),
                version=subprocess.check_output([exe, "--version"], text=True).strip(),
                plan=plan, driver=driver, exe=f.digest(exe),
                results=f.digest(d/"runs.jsonl"))
    (d/"manifest.json").write_text(json.dumps(info, indent=2)+"\n")


if __name__ == "__main__":
    main()
