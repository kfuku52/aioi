"""Paired conversion searches with known tracts. Run from a clean output directory."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import statistics
import tempfile

import trees
from conversion_search_controls import perturb
from recurrent_conversion import CFG, data, inputs, call

SUITE = Path(__file__).with_name("conversion_extensions_20261223.json")
PLAN = json.loads(SUITE.read_text())


def settings(rates):
    if rates:
        for fit in ("off", "on"):
            for refit in (False, True):
                yield f"branch-{fit}-rates-{int(refit)}", "spr", 8, True, True, fit, refit
    else:
        for move in ("nni", "spr"):
            for k in ([1] if move == "nni" else PLAN["controls"]["shortlists"]):
                for local, guide in [(False, True), (True, True)]:
                    yield f"{move}-{k}-local-{int(local)}", move, k, local, guide, "off", False
            yield f"{move}-all", move, 500, False, False, "off", False


def trial(exe, rep, rates):
    truth = trees.summary(trees.parse(CFG["gene_tree"]))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        base = inputs(tmp, exe, perturb(rep))
        base[1] = "infer"
        for label, seq in data(rep):
            assert label in PLAN["controls"]["conditions"]
            for name, move, k, local, guide, fit, refit in settings(rates):
                cmd = base + ["--topology-moves", move, "--root-search", "fixed",
                              "--conversion-guide", "on" if guide else "off",
                              "--conversion-search", "recurrent", "--conversion-profile", "recurrent",
                              "--candidate-refinements", str(k), "--branch-optimization", fit,
                              "--conversion-local-nni", "on" if local else "off",
                              "--max-rounds", "1000", "--max-evaluations", "200000",
                              "--x-root-mixture", "on"]
                if move == "spr":
                    cmd += ["--spr-radius", str(PLAN["controls"]["radius"])]
                if rates:
                    cmd[cmd.index("--x-rate")+1] = "fixed:0.05"
                if refit:
                    cmd[cmd.index("--parameter-mode")+1] = "ml"
                    cmd[cmd.index("--x-rate")+1] = "auto"
                    cmd += ["--conversion-refit", "on"]
                x = call(tmp, cmd, seq, timeout=300)
                s = x["conversion_search"]
                q = x["search"]
                assert q["stop_reason"] == "no-improving-conversion-"+move
                assert s["selection_joint"] >= s["initial_joint"] - 1e-7
                assert abs(s["selection_joint"] - x["scores"]["objective_value"] -
                           x["recurrent_conversion_profile"]["log_likelihood_ratio"]) < 1e-7
                assert q["evaluations"] == (1 + q["topology_candidates"] + s["rescored_neighbors"]
                    + s["branch_trials"] + s["guide_trials"] + s.get("rate_trials", 0)
                    + (q["rounds"] if guide or local else 0))
                if refit:
                    assert s["rate_trials"] > 0
                topo = trees.summary(trees.parse(x["outputs"]["gene_tree_newick"]))
                rows.append(dict(rep=rep, condition=label, arm=name, RF=len(topo[2]^truth[2]),
                                 rooted_RF=len(topo[1]^truth[1]), score=s["selection_joint"],
                                 start=s["initial_joint"], rounds=q["rounds"], candidates=q["topology_candidates"],
                                 rescored=s["rescored_neighbors"], local=s["local_nni_extra"],
                                 local_moves=s["local_nni_moves"], branches=s["branch_trials"],
                                 rates=s.get("rate_trials", 0), eta=x["model"]["eta"],
                                 mean_X=x["x1_root_mixture"]["mean_X"],
                                 seconds=x["runtime"]["seconds"], rss=x["runtime"]["peak_rss_bytes"]))
    return rows


def summarize(rows):
    by_case = {(r["rep"], r["condition"], r["arm"]): r for r in rows}
    print("arm n rooted_correct unrooted_correct gap_vs_all added moves med_seconds mean_score mean_X")
    for arm in dict.fromkeys(r["arm"] for r in rows):
        a = [r for r in rows if r["arm"] == arm]
        misses = 0
        for r in a:
            if not arm.startswith("branch"):
                ref = by_case[r["rep"], r["condition"], arm.split("-")[0]+"-all"]
                misses += int(r["score"] < ref["score"] - 1e-7)
        print(arm, len(a), sum(not r["rooted_RF"] for r in a), sum(not r["RF"] for r in a),
              misses, sum(r["local"] for r in a), sum(r["local_moves"] for r in a),
              round(statistics.median(r["seconds"] for r in a), 5),
              round(statistics.mean(r["score"] for r in a), 6),
              round(statistics.mean(r["mean_X"] for r in a), 6))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--directory", required=True, type=Path)
    p.add_argument("--workers", default=4, type=int)
    p.add_argument("--rates", action="store_true")
    a = p.parse_args()
    a.directory.mkdir()
    exe = a.aioi.resolve()
    (a.directory/"manifest.json").write_text(json.dumps({
        "exe": hashlib.sha256(exe.read_bytes()).hexdigest(),
        "suite": hashlib.sha256(SUITE.read_bytes()).hexdigest(), "rates": a.rates}))
    n = PLAN["rates" if a.rates else "controls"]["indices"]
    with ThreadPoolExecutor(a.workers) as pool:
        rows = [r for batch in pool.map(lambda i: trial(exe, i, a.rates), range(n)) for r in batch]
    assert len(rows) == n * len(PLAN["controls"]["conditions"]) * len(list(settings(a.rates)))
    with (a.directory/"results.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    summarize(rows)
