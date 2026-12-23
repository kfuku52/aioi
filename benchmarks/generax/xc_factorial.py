"""Paired synthetic X1 × C selection study. The four arm names are study labels."""

import argparse
import csv
import hashlib
import itertools
import json
import platform
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np
import trees
from ancestral_conversion import BASES, CFG, inputs, jc
from event_accuracy import key, native_events

PLAN = Path(__file__).with_name("xc_factorial_20261223.json")
P = json.loads(PLAN.read_bytes())
TIPS = "abcdefgh"
N = P["columns"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rng(rep, stream):
    return np.random.default_rng([P["seed"], rep, stream])


def newick(tree, lengths, node="t"):
    label = node
    if node in tree:
        label = "(" + ",".join(newick(tree, lengths, c) for c in tree[node]) + ")"
    return label + (";" if node == "t" else ":" + str(lengths[node]))


def rotate(h, u, side):
    """Consume u and its internal child v exactly once. Keep boundary subtrees."""
    v, c = h[u]
    a, b = h[v][::1 if side == 0 else -1]
    return {**h, u: v+b, v: a+c}


def rf(truth, tree):
    a, b = (trees.summary(trees.parse(t)) for t in (truth, tree))
    assert a[0] == b[0] == set(TIPS)
    return len(a[2] ^ b[2]), len(a[1] ^ b[1])


def x_truth(h, g, x):
    """Recover the unique changed join from the actual Newicks, independently."""
    if not x:
        assert h == g
        return None
    assert rf(h, g) == (2, 2)
    before, after = (trees.summary(trees.parse(t))[1] for t in (h, g))
    old, = before - after
    new, = after - before
    union = old | new
    assert union in before & after
    for part in (old & new, old - new, new - old):
        assert len(part) == 1 or part in before & after
    return list(map(sorted, (union, old, new, union-new)))


def tract(rep):
    r = rng(rep, 2)
    size = int(r.choice(P["length_choices"]))
    start = int(r.integers(2, N-size+1))
    i = int(r.integers(4))
    ends = ["p", "q"] if rep % 2 else [TIPS[i], TIPS[i+4]]
    r.shuffle(ends)
    d, a = ends
    donor, recipient = [sorted(P["H"].get(n, n)) for n in ends]
    species = dict(zip(TIPS, P["mapping"]))
    assert set(donor).isdisjoint(recipient)
    assert list(map(species.get, donor)) == list(map(species.get, recipient))
    return d, a, dict(scope="ancestral" if rep % 2 else "terminal",
                      donor=donor, recipient=recipient, start=start, end=start+size-1)


def mutate(parent, length, uniform):
    cdf = jc(length)[parent].cumsum(axis=1)
    return (uniform[:, None] > cdf[:, :3]).sum(axis=1)


def simulate(rep, tree, lengths, d, a, truth):
    # Index random variates by edge, independent of traversal order after X.
    r = rng(rep, 3)
    state = {"t": r.integers(4, size=N)}
    draws = {n: r.random(N) for n in sorted(lengths)}
    midpoint = {}

    def visit(u):
        for v in tree.get(u, ""):
            parent, length = state[u], lengths[v]
            if v in "pq":
                length /= 2
                midpoint[v] = parent = mutate(parent, length, r.random(N))
            state[v] = mutate(parent, length, draws[v])
            visit(v)

    visit("t")
    background = np.stack([state[n] for n in TIPS])
    region = slice(truth["start"]-1, truth["end"])
    assert 0 < region.start < region.stop < N
    noise = rng(rep, 4).random(N)
    if truth["scope"] == "ancestral":
        # Graft only the recipient. Reuse its descendants' JC innovations.
        state[a] = mutate(midpoint[d], P["distance"] + lengths[a]/2, noise)
        visit(a)
    else:
        state[a] = mutate(state[d], P["distance"], noise)
    copied = background.copy()
    for tip in truth["recipient"]:
        copied[TIPS.index(tip), region] = state[tip][region]
    return background, copied


def generate(rep):
    r = rng(rep, 0)
    lengths = {k: float(r.uniform(*bounds)) for group, bounds in P["length_uniform"].items()
               for k in group}
    h = P["H"]
    u, side = rng(rep, 1).integers(2, size=2)
    u = "lr"[u]
    latent = newick(h, lengths)
    start = newick(rotate(h, u, 1-side), lengths)
    d, a, tract_info = tract(rep)
    for x in (0, 1):
        tree = rotate(h, u, side) if x else h
        g = newick(tree, lengths)
        event = x_truth(latent, g, x)
        assert rf(g, start) == (2, 2)
        for c, seq in enumerate(simulate(rep, tree, lengths, d, a, tract_info)):
            truth = dict(H=latent, G=g, X=event, C=tract_info if c else None,
                         duplication=[list(TIPS[:4]), list(TIPS[4:])], start=start)
            fasta = "".join(f">{name}\n{''.join(BASES[row])}\n" for name, row in zip(TIPS, seq))
            yield (x, c), (truth, fasta)


def overlap(t, call):
    shared = max(0, min(t["end"], call["end"]) - max(t["start"], call["start"]) + 1)
    return shared / (sum(v["end"] - v["start"] + 1 for v in (t, call)) - shared)


def locate(t, calls):
    last = -1
    best = 0.
    for call in calls:
        assert last + 1 < call["start"] <= call["end"] <= N
        last = call["end"]
        if (t and t["scope"] == call["scope"] and
                all(t[k] == sorted(call[k]) for k in ("donor", "recipient"))):
            best = max(best, overlap(t, call))
    return best


def counts(prefix, total, hit, planted):
    tp = int(hit)
    assert 0 <= tp <= min(total, planted)
    return {prefix+"_"+k: v for k, v in
            dict(count=total, tp=tp, fp=total-tp, fn=planted-tp).items()}


def events(out, truth, eta, profile):
    doc = out["reconciliation_document"]
    raw = native_events(doc)["X"]
    support = out["observable_event_support"]
    assert support["status"] == "ok" and support["draws_completed"] == P["support_draws"]
    assert support["conditioning"] == "returned_rooted_tree_and_fitted_parameters"
    assert support["threshold"] == P["threshold"]
    sampled = [key(c["feature"][1:]) for c in support["calls"] if c["feature"][0] == "X"]
    mean = support["sample_mean_counts"]["X"]
    if eta == 0:
        assert not raw and not sampled and mean == 0
    calls = profile["map_tracts"] if profile else []
    iou = locate(truth["C"], calls)
    x, c = truth["X"], truth["C"]
    return dict(x_mean=mean, x_events=key(list(map(json.loads, raw))),
                support_events=key(list(map(json.loads, sampled))),
                c_events=key(calls), iou=iou if c and profile else None,
                c_mean=profile["mean_tracts"] if profile else None,
                p_no_c=profile["probability_no_c"] if profile else None,
                **counts("x", len(raw), key(x) in raw, int(bool(x))),
                **counts("support", len(sampled), key(x) in sampled, int(bool(x))),
                **counts("c", len(calls), iou >= P["iou"], int(bool(c))))


def command(folder, exe, start, eta, seed, mode=None):
    # Reuse the validated DNA CLI template, replacing its six-gene mapping.
    assert all(P[k] == CFG[k] for k in ("rates", "eta")) and P["species"] == CFG["species_tree"]
    cmd = inputs(folder, exe, start)
    (folder / "m").write_text("gene\tspecies\n" + "".join(
        f"{g}\t{s}\n" for g, s in zip(TIPS, P["mapping"], strict=True)))
    cmd[cmd.index("--x-rate")+1] = f"fixed:{eta}"
    cmd += ["--threads", "1", "--conversion-profile", "recurrent",
            "--conversion-distance", str(P["distance"]),
            "--conversion-mean-length", str(P["mean_length"])]
    if mode:
        cmd[1] = "infer"
        cmd[cmd.index("--support-draws")+1] = str(P["support_draws"])
        cmd += ["--root-search", "fixed", "--branch-optimization", "off",
                "--topology-moves", "nni", "--candidate-refinements", str(P["candidates"]),
                "--conversion-search", mode, "--conversion-guide", "off",
                "--max-rounds", str(P["rounds"]), "--max-evaluations", str(P["evaluations"]),
                "--traceback-mode", "viterbi_derivation", "--support-roots", "fixed",
                "--support-seed", str(seed)]
    return cmd


def invoke(cmd, folder, row, phase):
    row["phase"] = phase
    before = time.perf_counter()
    try:
        process = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=P["timeout_seconds"])
    finally:
        row[phase+"_seconds"] = time.perf_counter()-before
    rc = process.returncode
    row[phase+"_exit"] = rc
    if rc and rc != 6:
        raise RuntimeError(process.stderr.decode(errors="replace")[:500])
    j = json.loads(process.stdout)
    if phase == "infer":
        s = j["search"]
        row.update(stop=s["stop_reason"], rounds=s["rounds"], evaluations=s["evaluations"],
                   moves=s["accepted_moves"], rss=j["runtime"]["peak_rss_bytes"],
                   seconds=row["infer_seconds"])
    if rc == 6:
        row["status"] = "partial"
        raise RuntimeError("incomplete native result")
    assert j["exit_code"] == 0 and j["status"] == "success"
    for v in j["inputs"].values():
        if v:
            assert v["sha256"] == digest(Path(v["path"]))
    return j


def close(a, b):
    assert abs(a-b) <= 1e-7, (a, b)


def ordinary(j, eta):
    m, p = j["model"], j["recurrent_conversion_profile"]
    assert m["reconciliation"] == "DTLX" and m["eta"] == eta and m["parameter_mode"] == "fixed"
    assert m["discordance_model"] == "X1" and m["substitution"] == "JC"
    assert all(m["dtl_parameters"][k] == v for k, v in P["rates"].items())
    assert p["status"] == "ok" and p["ancestry"] == "lca"
    assert p["distance"] == P["distance"] and p["mean_length"] == P["mean_length"]
    assert 0 <= p["probability_no_c"] <= 1 and 0 <= p["mean_tracts"] <= N
    score = j["scores"]
    assert score["feasible"] and score["objective_kind"] == "joint_tree_ml"
    close(score["objective_value"], score["log_sequence"] + score["log_reconciliation"])
    return score["objective_value"]


def selection(j, eta, mode):
    base = ordinary(j, eta)
    s, v = j["search"], j["conversion_search"]
    assert s["stop_reason"] == "no-improving-conversion-nni"
    assert v["mode"] == mode and v["status"] == "ok"
    assert s["root_search_mode"] == "fixed" and not (v["branch_trials"] or v["rate_trials"])
    assert v["rescored_neighbors"] == s["topology_candidates"] == P["candidates"]*s["rounds"]
    assert s["evaluations"] == 1 + 2*v["rescored_neighbors"]
    correction = j["recurrent_conversion_profile"]["log_likelihood_ratio"] if mode == "recurrent" else 0
    close(correction, v["log_mixture_ratio"])
    close(v["selection_joint"], base + correction)
    assert v["initial_joint"] <= v["selection_joint"]+1e-7
    return v["selection_joint"]


def fit(folder, exe, row, truth, fasta):
    eta, mode = P["arms"][row["arm"]]
    seed = P["seed"] + row["rep"]
    (folder / "a").write_text(fasta)
    cmd = command(folder, exe, truth["start"], eta, seed, mode)
    j = invoke(cmd, folder, row, "infer")
    score = selection(j, eta, mode)
    assert row["rss"] > 0 and j["runtime"]["sites"] == N and j["runtime"]["threads"] == 1
    out, v = j["outputs"], j["conversion_search"]
    assert j["traceback"]["mode"] == "viterbi_derivation"
    assert out["observable_event_support"]["seed"] == seed
    tree = out["gene_tree_newick"]
    profile = j["recurrent_conversion_profile"]
    stats = events(out, truth, eta, profile if mode == "recurrent" else None)
    unrooted, rooted = rf(truth["G"], tree)
    row.update(eta=eta, mode=mode, alignment=digest(folder/"a"), start=digest(folder/"g"),
               scope=truth["C"]["scope"] if truth["C"] else "none",
               log_sequence=j["scores"]["log_sequence"], log_reconciliation=j["scores"]["log_reconciliation"],
               rf=unrooted, rooted_rf=rooted, estimate=tree.strip(), score=score,
               ordinary=j["scores"]["objective_value"], correction=v["log_mixture_ratio"],
               initial=v["initial_joint"], **stats)
    # Common scoring is separate from timed selection and never changes a call.
    check = command(folder, exe, tree, P["eta"], seed)
    replay = invoke(check, folder, row, "evaluate")
    common = ordinary(replay, P["eta"])
    close(j["scores"]["log_sequence"], replay["scores"]["log_sequence"])
    close(profile["log_likelihood_ratio"], replay["recurrent_conversion_profile"]["log_likelihood_ratio"])
    if eta == P["eta"]:
        close(common, row["ordinary"])
    row["common"] = common + replay["recurrent_conversion_profile"]["log_likelihood_ratio"]
    if row["arm"] == "DTLXC":
        close(score, row["common"])
    row.update(status="ok", phase="complete")


def panel(exe, directory, n):
    rows = []
    with (directory/"truth.jsonl").open("x") as truths, (directory/"runs.jsonl").open("x") as runs:
        for rep in range(n):
            cells = dict(generate(rep))
            for (x, c), (truth, _) in cells.items():
                print(key(dict(rep=rep, x=x, c=c, **truth)), file=truths)
            order = list(itertools.product(cells, P["arms"]))
            rng(rep, 5).shuffle(order)
            for (x, c), arm in order:
                row = dict(rep=rep, x=x, c=c, arm=arm, status="failed", stop=None,
                           score=None, seconds=None, rss=None, rf=None, rooted_rf=None)
                try:
                    with tempfile.TemporaryDirectory() as tmp:
                        fit(Path(tmp), exe, row, *cells[x, c])
                except subprocess.TimeoutExpired:
                    row["status"] = "timeout"
                except Exception as error:
                    row["error"] = repr(error)
                    if not any("error" in v for v in rows):
                        traceback.print_exc()
                rows.append(row)
                print(key(row), file=runs, flush=True)
            if rep == 0 or (rep+1) % 8 == 0 or rep+1 == n:
                print(rep+1, "backgrounds", sum(r["status"] == "ok" for r in rows),
                      "complete of", len(rows), flush=True)
    with (directory/"results.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=dict.fromkeys(k for r in rows for k in r))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--replicates", type=int, default=P["replicates"])
    args = parser.parse_args()
    if not __debug__ or args.replicates < 1:
        parser.error("use a positive count and enable Python assertions")
    exe, d = args.aioi.resolve(strict=True), args.directory
    sha = digest(exe)
    if sha != P["binary_sha256"]:
        parser.error("executable SHA-256 differs from the recorded baseline")
    d.mkdir()
    (d/PLAN.name).write_bytes(PLAN.read_bytes())
    manifest = dict(exe=sha, plan=digest(PLAN), driver=digest(Path(__file__)),
                    replicates=args.replicates, python=sys.version, numpy=np.__version__,
                    system=platform.platform(), version=subprocess.check_output(
                        [exe, "--version"], text=True, timeout=P["timeout_seconds"]).strip())
    rows = panel(exe, d, args.replicates)
    manifest["outputs"] = {p.name: digest(p) for p in d.iterdir()}
    (d/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    if len(rows) != 16*args.replicates or any(r["status"] != "ok" for r in rows):
        raise SystemExit("incomplete panel, see results.csv")


if __name__ == "__main__":
    main()
