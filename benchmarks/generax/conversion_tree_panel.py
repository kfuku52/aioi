"""Local C sensitivity on archived GTR+R4 fits from the terminal conversion panel."""

import argparse
import copy
import csv
import hashlib
import json
import math
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import trees
from conversion_tree import CFG, provenance


def render(tree):
    nodes, root = tree

    def emit(i):
        c = nodes[i]["children"]
        s = "(" + ",".join(map(emit, c)) + ")" if c else "'" + nodes[i]["label"].replace("'", "''") + "'"
        return s + (";" if i == root else ":" + str(nodes[i]["length"]))

    return emit(root)


def candidates(record):
    tree = trees.parse(record["outputs"]["gene_tree_newick"])
    yield "base", render(tree)
    for name in ["shared", "split"]:
        yield name, record["x1_scope_nni"][name]["newick"]
    for name in ["donor", "recipient"]:
        label = record["conversion_profile"]["candidate"][name]
        nodes, _root = tree
        i = next(x for x, a in enumerate(nodes) if not a["children"] and a["label"] == label)
        parent = nodes[i]["parent"]
        grand = nodes[parent]["parent"]
        if grand is None:
            continue
        for side in (0, 1):
            x = copy.deepcopy(tree)
            a = x[0][parent]["children"]
            b = x[0][grand]["children"]
            k = 1 - b.index(parent)
            a[side], b[k] = b[k], a[side]
            yield name + str(side), render(x)


def score(task):
    exe, record, output, og, tag, nw = task
    out = output / (og + "-" + tag)
    out.mkdir()
    (out / "g.nwk").write_text(nw + "\n")
    model = record["model"]
    files = record["inputs"]
    assert model["substitution"] == "GTR+R4" and model["reconciliation"] == "DTLX"
    assert model["origin"]["mode"] == "uniform" and not files["species_quality"]
    cmd = [
        str(exe),
        "evaluate",
        "--reconciliation",
        "DTLX",
        "--datatype",
        "dna",
        "--model",
        "GTR+R4",
        "--gene-tree",
        str(out / "g.nwk"),
        "--parameter-mode",
        "fixed",
        "--root-support",
        "off",
    ]
    for k in ("species_tree", "alignment", "mapping", "dtl_parameters"):
        cmd += ["--" + k.replace("_", "-"), files[k]["path"]]
    for k, option in [
        ("frequencies", "frequencies"),
        ("exchangeabilities", "exchangeabilities"),
        ("category_weights", "free-rate-weights"),
        ("category_rates", "free-rate-rates"),
    ]:
        cmd += ["--" + option, ",".join(map(str, model[k]))]

    def call(extra, stem):
        result = subprocess.run(cmd + extra, capture_output=True, check=False, timeout=600)
        (out / (stem + ".cmd")).write_text(json.dumps(cmd + extra))
        (out / (stem + ".json")).write_bytes(result.stdout)
        if result.returncode:
            raise ValueError(og, tag, result.stderr[:300])
        return json.loads(result.stdout)

    r = call(
        [
            "--x-rate",
            "fixed:" + str(model["eta"]),
            "--x-scope-profile",
            "on",
            "--conversion-profile",
            "on",
            "--support-draws",
            "0",
        ],
        "profile",
    )
    s = r["x1_scope_profile"]
    a = r["conversion_profile"]
    eta = s["eta_shared"] or 0.0
    assert s["status"] == a["status"] == "ok"
    if tag == "base":
        assert abs(a["log_likelihood_ratio"] - record["conversion_profile"]["log_likelihood_ratio"]) < 1e-7
        assert abs(s["log_shared"] - record["x1_scope_profile"]["log_shared"]) < 1e-7
        assert abs(r["scores"]["log_sequence"] - record["scores"]["log_sequence"]) < 1e-7
    v = call(
        [
            "--x-rate",
            f"fixed:{eta}",
            "--traceback-mode",
            "viterbi_derivation",
            "--support-draws",
            "512",
            "--support-roots",
            "fixed",
            "--support-seed",
            str(CFG["seed"]),
        ],
        "decode",
    )
    assert abs(v["scores"]["log_reconciliation"] - s["log_shared"]) < 1e-7
    support = v["outputs"]["observable_event_support"]
    assert support["draws_completed"] == 512
    rate = a["log_likelihood_ratio"]
    joint = r["scores"]["log_sequence"] + s["log_shared"]
    mixture = joint + max(0, rate) + math.log1p(math.exp(-abs(rate))) - math.log(2)
    return {
        "og": og,
        "tag": tag,
        "no": joint,
        "mixture": mixture,
        "rate": rate,
        "eta": eta,
        "mean": support["sample_mean_counts"]["X"],
        "calls": sum(x["feature"][0] == "X" for x in support["calls"]),
        "rep": len(v["outputs"]["reconciliation_document"]["transformations"][0]["blocks"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--panel", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--workers", default=1, type=int)
    args = parser.parse_args()
    exe = args.aioi.resolve()
    output = args.directory.resolve()
    output.mkdir()
    tasks = []
    for og in CFG["empirical_ogs"]:
        j = json.loads((args.panel / (og + "-dna.json")).read_bytes())
        for item in j["inputs"].values():
            if item:
                assert hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() == item["sha256"]
        seen = set()
        for tag, nw in candidates(j):
            key = frozenset(trees.summary(trees.parse(nw))[1])
            if key not in seen:
                seen.add(key)
                tasks.append((exe, j, output, og, tag, nw))
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(score, tasks))
    with (output / "scores.csv").open("x", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0])
        wr.writeheader()
        wr.writerows(rows)
    (output / "manifest.json").write_text(json.dumps(provenance(exe)))
    for og in CFG["empirical_ogs"]:
        fits = [r for r in rows if r["og"] == og]
        print(
            og,
            len(fits),
            *[max(fits, key=lambda x: x[k])["tag"] for k in ("no", "mixture")],
        )


if __name__ == "__main__":
    main()
