"""Compare restricted shortlists, C models and branch sweeps on paired controls."""

import numpy as np
import trees
from conversion_search_controls import perturb
from recurrent_conversion import CFG, call, data, inputs, run
import tempfile
import json
import subprocess

# mode, topology, branch optimization, recipient guide
SETTINGS = {
    "ordinary_nni": ("control", "nni", "on", "off"),
    "one_nni": ("both", "nni", "on", "off"),
    "ordinary": ("control", "spr", "on", "off"),
    "one": ("both", "spr", "on", "off"),
    "nni": ("recurrent", "nni", "on", "on"),
    "fixed": ("recurrent", "spr", "off", "on"),
    "plain": ("recurrent", "spr", "on", "off"),
    "guided": ("recurrent", "spr", "on", "on"),
}


def options(setting):
    mode, move, fit, guide = SETTINGS[setting]
    args = [
        "--root-search", "fixed", "--topology-moves", move,
        "--candidate-refinements", "4", "--branch-optimization", fit,
        "--conversion-search", mode, "--conversion-guide", guide,
        "--x-root-mixture", "on", "--max-rounds", "1000", "--max-evaluations", "200000",
        "--conversion-profile", "recurrent",
    ]
    return args + (["--spr-radius", "4"] if move == "spr" else [])


def trial(exe, rep):
    truth = trees.summary(trees.parse(CFG["gene_tree"]))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        cmd = inputs(tmp, exe, perturb(rep))
        cmd[1] = "infer"
        for label, seq in data(rep):
            for setting, (mode, move, fit, guide) in SETTINGS.items():
                try:
                    output = call(tmp, cmd + options(setting), seq, timeout=300)
                except subprocess.CalledProcessError as error:
                    if error.returncode != 6:
                        raise
                    output = json.loads(error.output)
                search = output["search"]
                s = output["conversion_search"]
                if search["rounds"] >= 100 or output["exit_code"]:
                    print(rep, label, setting, search["rounds"], search["stop_reason"],
                          search["accepted_moves"], search["branch_updates"], flush=True)
                assert (search["stop_reason"] == "no-improving-conversion-" + move
                        or output["exit_code"] == 6)
                assert s["selection_joint"] >= s["initial_joint"] - 1e-8
                assert (s["branch_trials"] > 0) == (fit == "on")
                assert search["evaluations"] == (
                    1 + search["topology_candidates"] + s["rescored_neighbors"] +
                    s["branch_trials"] + s["guide_trials"] +
                    (search["rounds"] if guide == "on" else 0)
                )
                tree = trees.summary(trees.parse(output["outputs"]["gene_tree_newick"]))
                correction = output["recurrent_conversion_profile"].get("log_likelihood_ratio", 0.)
                joint = output["scores"]["objective_value"] + correction
                if mode == "recurrent":
                    assert abs(joint - s["selection_joint"]) < 1e-7
                rows.append(dict(
                    rep=rep, condition=label, setting=setting, RF=len(tree[2] ^ truth[2]),
                    rooted_RF=len(tree[1] ^ truth[1]), X=output["x1_root_mixture"]["mean_X"],
                    common_joint=joint, selected=s["selection_joint"], rounds=search["rounds"],
                    stop=search["stop_reason"], trials=s["branch_trials"], extra=s["guide_extra"], added_wins=s["guide_moves"],
                    seconds=output["runtime"]["seconds"],
                ))
    if rep % 10 == 0:
        print("finished", rep, flush=True)
    return rows


def summarize(label, rows):
    print("condition setting n means(RF, rooted_RF, X, common joint, s) extra wins")
    for setting in SETTINGS:
        a = [r for r in rows if r["setting"] == setting]
        print(label, setting, len(a), *[round(np.mean([r[k] for r in a]), 5)
              for k in ("RF", "rooted_RF", "X", "common_joint", "seconds")],
              sum(r["extra"] for r in a), sum(r["added_wins"] for r in a))


if __name__ == "__main__":
    run(trial, summarize)
