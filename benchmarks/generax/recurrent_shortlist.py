"""Compare the first recurrent NNI decision to all eight full-data scores."""

import json
import subprocess
import tempfile

from conversion_search_controls import perturb
from recurrent_conversion import CFG, call, data, inputs, run
import trees


def trial(exe, rep):
    rows = []
    truth = trees.summary(trees.parse(CFG["gene_tree"]))
    with tempfile.TemporaryDirectory() as tmp:
        cmd = inputs(tmp, exe, perturb(rep))
        cmd[1] = "infer"
        cmd += ["--root-search", "fixed", "--branch-optimization", "off", "--topology-moves",
                "nni", "--conversion-search", "recurrent", "--max-rounds", "1"]
        for label, seq in data(rep):
            scores = {}
            for k, guide in [(8, "off"), (1, "off"), (1, "on")]:
                try:
                    x = call(tmp, cmd + ["--candidate-refinements", str(k),
                                         "--conversion-guide", guide], seq)
                except subprocess.CalledProcessError as error:
                    if error.returncode != 6:
                        raise
                    x = json.loads(error.output)
                    assert x["search"]["stop_reason"] == "max-rounds"
                s = x["conversion_search"]
                assert x["search"]["topology_candidates"] == 8
                assert s["rescored_neighbors"] == k + s["guide_extra"]
                scores[k, guide] = s["selection_joint"]
                full = call(tmp, cmd[:-2] + ["--candidate-refinements", str(k),
                                             "--conversion-guide", guide,
                                             "--x-root-mixture", "on"], seq)
                assert full["search"]["stop_reason"] == "no-improving-conversion-nni"
                tree = trees.summary(trees.parse(full["outputs"]["gene_tree_newick"]))
                rows.append(dict(rep=rep, condition=label, k=k, guide=guide,
                                 RF=len(tree[2] ^ truth[2]), rooted_RF=len(tree[1] ^ truth[1]),
                                 X=full["x1_root_mixture"]["mean_X"],
                                 final=full["conversion_search"]["selection_joint"],
                                 capped=x["exit_code"] == 6, extra=s["guide_extra"],
                                 gap=scores[8, "off"] - s["selection_joint"]))
            assert scores[8, "off"] + 1e-7 >= scores[1, "on"] >= scores[1, "off"] - 1e-7
    return rows


def summarize(label, rows):
    for k, guide in [(8, "off"), (1, "off"), (1, "on")]:
        v = [r for r in rows if r["k"] == k and r["guide"] == guide]
        print(label, k, guide, len(v), sum(r["capped"] for r in v),
              sum(r["extra"] for r in v), sum(r["gap"] > 1e-7 for r in v),
              sum(r["RF"] == 0 for r in v), sum(r["rooted_RF"] == 0 for r in v))


if __name__ == "__main__":
    run(trial, summarize)
