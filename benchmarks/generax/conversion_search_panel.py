"""Paired conversion-aware rooted NNI to normal stopping on archived Triphyophyllum DNA fits."""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import trees
from ancestral_conversion import CFG, write


def run(exe, panel, directory, og, mode):
    source = json.loads((panel / (og + "-dna.json")).read_bytes())
    inputs = source["inputs"]
    for item in inputs.values():
        if item:
            assert (
                hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest()
                == item["sha256"]
            )
    model = source["model"]
    assert model["substitution"] == "GTR+R4" and model["reconciliation"] == "DTLX"
    assert model["origin"]["mode"] == "uniform" and not inputs["species_quality"]
    cmd = [
        str(exe),
        "infer",
        "--datatype",
        "dna",
        "--model",
        "GTR+R4",
        "--reconciliation",
        "DTLX",
        "--parameter-mode",
        "fixed",
        "--root-search",
        "fixed",
        "--topology-moves",
        "nni",
        "--branch-optimization",
        "off",
        "--candidate-refinements",
        "4",
        "--threads",
        "4",
        "--root-support",
        "off",
        "--x-rate",
        "fixed:" + str(model["eta"]),
        "--conversion-search",
        mode,
        "--x-root-mixture",
        "on",
        "--traceback-mode",
        "viterbi_derivation",
        "--support-draws",
        "512",
        "--support-roots",
        "fixed",
        "--support-seed",
        str(CFG["seed"]),
    ]
    for key in ("species_tree", "alignment", "gene_tree", "mapping", "dtl_parameters"):
        cmd += ["--" + key.replace("_", "-"), inputs[key]["path"]]
    for key, opt in [
        ("frequencies", "frequencies"),
        ("exchangeabilities", "exchangeabilities"),
        ("category_weights", "free-rate-weights"),
        ("category_rates", "free-rate-rates"),
    ]:
        cmd += ["--" + opt, ",".join(map(str, model[key]))]
    stem = directory / (og + "-" + mode)
    cmd += [
        "--progress-log",
        str(stem.with_suffix(".progress.jsonl")),
        "--progress-interval",
        "15",
    ]
    stem.with_suffix(".cmd").write_text(json.dumps(cmd))
    with (
        stem.with_suffix(".json").open("xb") as f,
        stem.with_suffix(".err").open("xb") as err,
    ):
        subprocess.run(cmd, stdout=f, stderr=err, check=True)
    v = json.loads(stem.with_suffix(".json").read_bytes())
    a = v["conversion_search"]
    s = v["search"]
    assert s["stop_reason"] == "no-improving-conversion-nni"
    assert a["selection_joint"] >= a["initial_joint"] - 1e-8
    assert v["outputs"]["observable_event_support"]["draws_completed"] == 512
    if mode == "control":
        expected = sum(
            source["scores"][k] for k in ["log_sequence", "log_reconciliation"]
        )
        assert abs(expected - a["initial_joint"]) < 1e-7
    summary = trees.summary(trees.parse(v["outputs"]["gene_tree_newick"]))
    before = trees.summary(trees.parse(source["outputs"]["gene_tree_newick"]))
    assert summary[0] == before[0]
    row = {
        "og": og,
        "mode": mode,
        "wall": v["runtime"]["seconds"],
        "rss": v["runtime"]["peak_rss_bytes"],
        "rounds": s["rounds"],
        "moves": s["accepted_moves"],
        "checked": a["rescored_neighbors"],
        "RF_start": len(summary[2] ^ before[2]),
        "rooted_RF_start": len(summary[1] ^ before[1]),
        "delta": a["selection_joint"] - a["initial_joint"],
        "sequence": v["scores"]["log_sequence"],
        "reconciliation": v["scores"]["log_reconciliation"],
        "mixture_delta": a["log_mixture_ratio"],
        "X": len(
            v["outputs"]["reconciliation_document"]["transformations"][0]["blocks"]
        ),
        "mean_X": v["outputs"]["observable_event_support"]["sample_mean_counts"]["X"],
        "root_mean_X": v["x1_root_mixture"]["mean_X"],
    }
    print(row, flush=True)
    return row, summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ["--aioi", "--panel", "--directory"]:
        p.add_argument(k, required=True, type=Path)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    exe = args.aioi.resolve()
    args.directory.mkdir()

    def pair(og):
        rows = []
        for mode in ["control", "both"]:
            row, s = run(exe, args.panel, args.directory, og, mode)
            if mode == "control":
                baseline = s
            row["RF_control"] = len(s[2] ^ baseline[2])
            row["rooted_RF_control"] = len(s[1] ^ baseline[1])
            rows.append(row)
        return rows

    with ThreadPoolExecutor(args.workers) as pool:
        combined = [
            row for group in pool.map(pair, CFG["empirical_ogs"]) for row in group
        ]
    write(args.directory, exe, combined)


if __name__ == "__main__":
    main()
