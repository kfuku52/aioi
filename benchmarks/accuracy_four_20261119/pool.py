"""Bootstrap site weights on a bounded ordinary-search topology pool."""

import json
import re
import sys
from collections import Counter

import numpy as np
from common import (
    HERE,
    counts,
    make_command,
    native_events,
    parse,
    put,
    safe_unquote,
    score_tree,
    summary,
)

sys.path.insert(0, str(HERE.parent / "joint_candidate_diagnostics"))
from study import binary_root, nni


def fit(cfg, case, inp, dest, tree, ledger):
    dest.mkdir()
    path = dest / "candidate.nwk"
    path.write_text(safe_unquote(tree))
    prefix = dest / "iq"
    ledger.run(
        [
            cfg["iq"],
            "-s",
            inp / "alignment.fasta",
            "-m",
            "JC",
            "-nt",
            "1",
            "-seed",
            "7",
            "--keep-ident",
            "-te",
            path,
            "-n",
            "0",
            "-wsl",
            "-pre",
            prefix,
        ],
        dest,
    )
    fitted = binary_root(prefix.with_suffix(".treefile").read_text())
    hdr, values = prefix.with_suffix(".sitelh").read_text().splitlines()
    ll = np.array(values.split()[1:], dtype=float)
    assert tuple(map(int, hdr.split())) == (1, len(ll))
    total = float(
        re.search(
            r"Log-likelihood of the tree:\s+(-?[\d.]+)",
            prefix.with_suffix(".iqtree").read_text(),
        )[1]
    )
    assert abs(ll.sum() - total) < len(ll) * 0.00052
    assert summary(parse(fitted))[2] == summary(parse(tree))[2]
    path.write_text(fitted)
    sub = dest / "root"
    sub.mkdir()
    cmd = make_command("aioi_DTL", cfg, case, inp, sub, True)
    for k, v in [
        ("--gene-tree", path),
        ("--parameter-mode", "fixed"),
        ("--root-support", "conditional"),
        ("--traceback-mode", "off"),
    ]:
        put(cmd, k, v)
    ledger.run(cmd, sub)
    doc = json.loads((sub / "aioi.run.json").read_text())
    roots = doc["root_support"]["roots"]
    assert len(roots) == 2 * case["leaves"] - 3
    best = min(
        (r for r in roots if r["log_reconciliation"] is not None),
        key=lambda r: (
            -r["log_reconciliation"],
            summary(parse(r["gene_tree_newick"]))[3],
        ),
    )
    ledger.evals += len(roots) + 1
    return best["gene_tree_newick"], ll, total, best["log_reconciliation"]


def compare(cfg, case, inp, dest, base, ledger):
    ledger.inherit(base["resources"])
    initial = binary_root((inp / "initial.nwk").read_text())
    pool = [base["tree"], initial, *nni(base["tree"]), *nni(initial)]
    splits = []
    states = []
    for tree in pool:
        s = summary(parse(tree))[2]
        if s not in splits:
            states.append(fit(cfg, case, inp, dest / str(len(states)), tree, ledger))
            splits.append(s)
    rooted, sites, seq, rec = zip(*states)
    sites = np.array(sites)
    n = sites.shape[1]
    rng = np.random.default_rng(case["seed"] + 1881)
    resamples = rng.multinomial(n, np.full(n, 1 / n), size=512)
    # Use reported full precision total as the offset for rounded per-site values.
    joint = np.array(seq) + np.array(rec)
    scores = (resamples - 1) @ sites.T + joint
    weights = (
        np.bincount(np.argmax(scores, axis=1), minlength=len(pool))[: len(states)] / 512
    )
    rf = np.array([[len(a ^ b) / (2 * len(a)) for b in splits] for a in splits])
    risk = rf @ weights
    winners = {
        "max": int(np.argmax(joint)),
        "expected": min(range(len(states)), key=lambda i: (risk[i], -joint[i], i)),
    }
    traces = {}
    for i in set(winners.values()):
        sub = dest / f"trace{i}"
        sub.mkdir()
        tree = re.sub(r"(?<=[\)'])\s*(?=[,\)])", ":0.1", rooted[i])
        p = sub / "tree.nwk"
        p.write_text(tree)
        cmd = make_command("aioi_DTL", cfg, case, inp, sub, True)
        put(cmd, "--gene-tree", p)
        put(cmd, "--parameter-mode", "fixed")
        ledger.run(cmd, sub)
        doc = json.loads((sub / "aioi.run.json").read_text())
        ledger.evals += 1
        assert abs(doc["scores"]["log_reconciliation"] - rec[i]) < 1e-7
        pred = native_events(doc["outputs"]["reconciliation_document"])
        traces[i] = dict(
            tree=tree,
            events={k: pred[k] for k in ("D", "T2")},
            **score_tree(tree, case),
            **{
                k: counts(Counter(case["truth"][k]), Counter(pred[k]))
                for k in ("D", "T2")
            },
        )
    return dict(
        status="success",
        joint=joint.tolist(),
        weights=weights.tolist(),
        winner=winners,
        oracle_rf=min(score_tree(tree, case)["rf"] for tree in rooted),
        **{k: traces[i] for k, i in winners.items()},
    )
