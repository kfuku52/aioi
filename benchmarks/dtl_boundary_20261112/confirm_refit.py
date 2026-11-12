"""Independent simulated confirmation of one local DTL rate refit."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
import json
from pathlib import Path
import random
import statistics
import sys
import xml.etree.ElementTree as ET

import numpy as np

from local_refit import HERE, assess, execute, make_command, sha, status

sys.path.insert(0, str(HERE.parent / "yeast_duplication_20261111"))
from dcs_confirmation import INPUTS, SPECIES, forward, forward_x1, jc_sequences, nj_start
from dtlx_generate import newick
from event_accuracy import generax_events, native_events, truth_events
from trees import metrics, parse

METHODS = ("baseline", "refit", "GeneRax")


def d_signature(raw):
    children, _ = json.loads(raw)
    return tuple(tuple(side) for side in children)


def t_signature(raw):
    _, genes, donor, recipient = json.loads(raw)
    return tuple(genes), tuple(donor), tuple(recipient)


def generate(cohort, index, output):
    family = f"{cohort['name']}-{index:03d}"
    seed = cohort["first_seed"] + index * 10000
    rng = np.random.default_rng(seed)
    rates = {name: cohort[short] for name, short in zip(("duplication", "transfer", "loss"), "DTL")}
    for attempt in range(1, 10001):
        tree, events, mapping, _ = forward(SPECIES, rates, rng)
        if 6 <= len(mapping) <= 12 and 4 <= len(set(mapping.values())) < len(mapping):
            break
    else:
        raise RuntimeError(f"Simulation admission exhausted: {family}")
    blocks = []
    observed_tree = forward_x1(tree, cohort["eta"], np.random.default_rng(seed + 301), blocks) if "eta" in cohort else tree
    seq = jc_sequences(observed_tree, 150, np.random.default_rng(seed + 701))
    truth = truth_events(SPECIES, {"events": events}, blocks)
    d_pairs = {tuple(sorted((a, b))) for signature in truth["D"]
               for a, b in product(*d_signature(signature))}
    folder = output / "inputs" / family
    folder.mkdir(parents=True)
    (folder / "species.nwk").write_text(SPECIES + "\n")
    (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in sorted(mapping.items())))
    (folder / "mapping.json").write_text(json.dumps(mapping, sort_keys=True) + "\n")
    (folder / "alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g, s in sorted(seq.items())))
    (folder / "initial.nwk").write_text(nj_start(seq, seed + 100))
    case = {"family": family, "cohort": cohort["name"], "seed": seed, "attempt": attempt,
            "datatype": "dna", "model": "JC", "leaves": len(mapping), "sites": 150,
            "reference": [(a, b, (a, b) in d_pairs) for a, b in combinations(sorted(mapping), 2)],
            "truth": truth, "tree": newick(observed_tree), "inputs": {k: sha(folder / k) for k in INPUTS}}
    if "eta" in cohort:
        case.update(latent_tree=newick(tree), generating_eta=cohort["eta"], x_blocks=blocks)
    return case


def event_score(case, tree, calls):
    truth_t = Counter(map(t_signature, case["truth"]["T2"]))
    calls_t = Counter(map(t_signature, calls["T2"]))
    tp = sum((truth_t & calls_t).values())
    d = Counter(map(d_signature, case["truth"]["D"]))
    pred_d = Counter(map(d_signature, calls["D"]))
    phylo = metrics(parse(case["tree"]), parse(tree.read_text()))
    return {
        "T": [tp, sum(calls_t.values()) - tp, sum(truth_t.values()) - tp],
        "D": [sum((d & pred_d).values()), sum(d.values())], "RF": phylo["rooted_rf_normalized"],
        "RF_unrooted": phylo["unrooted_rf_normalized"], "root_correct": phylo["root_correct"],
    }


def fit_native(binary, helper, case, output):
    folder = output / "runs" / case["family"]
    trial = assess(binary, helper, case, output)
    result = {"extra_status": trial["extra_status"], "chosen": trial["chosen"]}
    for method, tag in (("baseline", "ordinary"), ("refit", "refit" if trial["chosen"] == "refit" else "ordinary")):
        state = trial["baseline"]
        final_status = state["status"] if method == "baseline" else trial["extra_status"]
        row = {"status": final_status}
        if final_status == "success":
            path = folder / tag
            document = json.loads((path / "aioi.run.json").read_text())
            tree = path / "aioi.gene_tree.nwk"
            row |= event_score(case, tree, native_events(document["outputs"]["reconciliation_document"]))
            row.update(score=document["scores"]["objective_value"], tree_sha256=sha(tree),
                       **{k: (state if method == "baseline" else trial)[k]
                          for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes", "evaluations")})
        result[method] = row
    return result


def fit_generax(binary, case, output):
    folder = output / "runs" / case["family"] / "generax-fit"
    folder.mkdir(parents=True)
    argv = make_command("GeneRax_DTL", {"GeneRax": binary}, case, output / "inputs" / case["family"], folder, False)
    timing = execute(argv, folder)
    row = {"status": status(timing), **timing}
    if row["status"] == "success":
        try:
            rec = folder / "generax" / "reconciliations"
            calls = generax_events(rec / "family_reconciliated.xml", rec / "family_eventCounts.txt")
            tree = folder / "generax" / "results" / "family" / "geneTree.newick"
            row |= event_score(case, tree, calls) | {"tree_sha256": sha(tree)}
        except (AssertionError, ValueError, OSError, ET.ParseError) as error:
            row |= {"status": "invalid_output", "error": repr(error)}
    return row


def evaluate(binary, helper, generax, case, output):
    inputs = output / "inputs" / case["family"]
    assert {k: sha(inputs / k) for k in INPUTS} == case["inputs"]
    native = lambda: fit_native(binary, helper, case, output)
    reference = lambda: {"GeneRax": fit_generax(generax, case, output)}
    order = [native, reference]
    random.Random(case["seed"] + 211).shuffle(order)
    row = {"family": case["family"], "cohort": case["cohort"]}
    for fit in order:
        row.update(fit())
    return row


def rates(vectors):
    t = vectors[..., :3].sum(axis=-2)
    d = vectors[..., 3:5].sum(axis=-2)
    tp, fp, fn = np.moveaxis(t, -1, 0)
    d_tp, d_n = np.moveaxis(d, -1, 0)
    f1 = np.divide(2 * tp, 2 * tp + fp + fn, out=np.full(tp.shape, np.nan), where=2 * tp + fp + fn > 0)
    recall = np.divide(d_tp, d_n, out=np.full(d_n.shape, np.nan), where=d_n > 0)
    return np.stack((f1, recall, vectors[..., 5].mean(axis=-1)), axis=-1)


def summarize(rows):
    shared = [r for r in rows if all(r[k]["status"] == "success" for k in METHODS)]
    both = [r for r in rows if all(r[k]["status"] == "success" for k in METHODS[:2])]
    s = {"statuses": {k: dict(Counter(r[k]["status"] for r in rows)) for k in METHODS},
         "common_all": len(shared), "common_native": len(both)}

    def sample(case, arm):
        r = case[arm]
        return [*r["T"], *r["D"], r["RF"]]

    def describe(group, methods):
        result = {}
        for method in methods:
            v = np.asarray([sample(r, method) for r in group], dtype=float)
            data = rates(v)
            result[method] = dict(
                T=list(map(int, v[:, :3].sum(axis=0))), D=list(map(int, v[:, 3:5].sum(axis=0))),
                f1=float(data[0]) if np.isfinite(data[0]) else None,
                d_recall=float(data[1]) if np.isfinite(data[1]) else None, rf=float(data[2]),
                family_t_positive=sum(sum(r[method]["T"][:2]) > 0 for r in group),
                median_wall=statistics.median(r[method]["wall_seconds"] for r in group),
                median_cpu=statistics.median(r[method]["cpu_seconds"] for r in group),
                median_rss=statistics.median(r[method]["peak_rss_bytes"] for r in group),
            )
        return result

    s["all_methods"] = {k: describe(group, METHODS) for k, group in (
        ("all", shared), *[(cohort, [r for r in shared if r["cohort"] == cohort]) for cohort in ("DTL", "DL")],
    ) if group}
    s["native"] = describe(both, METHODS[:2])
    native = np.asarray([[sample(r, k) for r in both] for k in METHODS[:2]], dtype=float)
    rng = np.random.default_rng(784126411)
    strata = [[i for i, r in enumerate(both) if r["cohort"] == k] for k in ("DTL", "DL")]
    draws = np.concatenate([rng.choice(ids, size=(10000, len(ids)), replace=True) for ids in strata if ids], axis=1)
    signs = np.asarray([1, 1, -1])
    points = rates(native)
    effects = (points[1] - points[0]) * signs
    samples = rates(native[:, draws, :])
    bounds = np.nanquantile((samples[1] - samples[0]) * signs, [.0125, .9875], axis=0)
    names = ("T_f1", "D_recall", "rooted_rf_improvement")
    s["effects"] = {key: {"point": float(effects[i]), "ci97_5": bounds[:, i].tolist()} for i, key in enumerate(names)}
    dl = [r for r in both if r["cohort"] == "DL"]
    s["DL_family_fpr"] = {k: sum(r[k]["T"][1] > 0 for r in dl) / len(dl) for k in METHODS[:2]}
    s["median_paired_cpu_ratio"] = statistics.median(r["refit"]["cpu_seconds"] / r["baseline"]["cpu_seconds"] for r in both)
    s["changed"] = [r["family"] for r in both if r["chosen"] == "refit"]
    s["advance"] = bool(
        (bounds[0, 0] > 0 or bounds[0, 2] > 0) and min(effects) >= -.01
        and s["DL_family_fpr"]["refit"] - s["DL_family_fpr"]["baseline"] <= .02
        and s["median_paired_cpu_ratio"] <= 1.25 and len(both) == s["statuses"]["baseline"].get("success", 0)
    )
    return s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for k in ("aioi", "generax", "helper"):
        parser.add_argument("--" + k, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir()
    binaries = {key: getattr(args, key).resolve() for key in ("aioi", "generax", "helper")}
    design = HERE / "refit_confirmation_design.json"
    cases = [generate(cohort, i, output) for cohort in json.loads(design.read_text())["cohorts"]
             for i in range(cohort["families"])]
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps(cases, allow_nan=False) + "\n")
    with ThreadPoolExecutor(max_workers=4) as pool, (output / "rows.jsonl").open("w", buffering=1) as stream:
        rows = []
        for row in pool.map(lambda case: evaluate(binaries["aioi"], binaries["helper"], binaries["generax"], case, output), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    report = summarize(rows)
    report["hashes"] = {key: sha(v) for key, v in binaries.items()} | {
        "inputs": sha(manifest), "design": sha(design), "script": sha(Path(__file__)),
        "local_refit": sha(HERE / "local_refit.py"), "local_proposal": sha(HERE / "local_proposal.cpp"),
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
