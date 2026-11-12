"""Cross fixed root, transfer propensity and X on each saved fish DTLX tree."""

import argparse
import gzip
import io
import json
import math
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

from Bio import Phylo

from diagnose_fish_nni import graph, sha, split_key
from fish_ordinary_search import execute, module, native_splits, score


BASE = ("fit", "fit", "fit")
ARMS = tuple(product(("fit", "gar"), ("fit", "zero"), ("fit", "zero")))
SCORES = ("log_sequence", "log_reconciliation", "objective_value")


def with_gar_root(newick, name):
    tree = Phylo.read(io.StringIO(newick), "newick")
    root_key = split_key(*graph(tree))
    names = sorted(t.name for t in tree.get_terminals())
    distances = {(a, b): tree.distance(a, b) for a, b in combinations(names, 2)}
    tips = [tip for tip in tree.get_terminals() if tip.name == name]
    if len(tips) != 1:
        raise ValueError("Expected one gar tip")
    tip = tips[0]
    already_rooted = tip in tree.root.clades
    if already_rooted:
        sister, = [c for c in tree.root.clades if c is not tip]
        tip.branch_length = sister.branch_length = (tip.branch_length + sister.branch_length) / 2
    else:
        tree.root_with_outgroup(tip, outgroup_branch_length=tip.branch_length / 2)
    if split_key(*graph(tree)) != root_key or tip not in tree.root.clades:
        raise ValueError("Outgroup rooting changed the unrooted tree")
    max_delta = max(abs(tree.distance(a, b) - d) for (a, b), d in distances.items())
    if max_delta > 1e-10:
        raise ValueError(f"Outgroup rooting changed a leaf distance: {max_delta}")
    stream = io.StringIO()
    Phylo.write(tree, stream, "newick", format_branch_length="%.17g")
    return stream.getvalue(), already_rooted, max_delta


def transfer_list(history):
    return sorted((sorted(t.donor), sorted(t.recipient), sorted(t.genes)) for t in history.transfers)


def pair_types(document, history, tracks):
    descendants = history.descendants()
    pairs = {}
    for event in document["reconciliations"][0]["events"]:
        kind = event["type"]
        children = event.get("annotations", {}).get("ordered_gene_children", [])
        if kind not in {"duplication", "speciation", "transfer"} or len(children) != 2:
            continue
        left, right = [descendants[str(child)] for child in children]
        for a, b in product(left, right):
            if tracks is None or (a in tracks and b in tracks and tracks[a] != tracks[b]):
                key = tuple(sorted((a, b)))
                if key in pairs:
                    raise ValueError("An observed copy pair was assigned twice")
                pairs[key] = kind
    return pairs


def run_arm(args, work, inputs, mapping, reference, parameters, newick, arm, decoder,
            *, model="DTLX", refit=False):
    root, transfer, discordance = arm
    dest = work / "-".join(arm)
    dest.mkdir()
    rates = {key: parameters["dtl_parameters"][key] for key in ("duplication", "loss", "transfer")}
    if transfer == "zero":
        rates["transfer"] = 0
    eta = parameters["eta"] if discordance == "fit" else 0
    if refit:
        for key in ("duplication", "loss"):
            rates[key] = max(rates[key], .1)
    (dest / "gene.nwk").write_text(newick)
    (dest / "rates.json").write_text(json.dumps(rates) + "\n")
    command = [str(args.aioi), "evaluate", "--species-tree", str(inputs / "species.nwk"),
               "--gene-tree", str(dest / "gene.nwk"), "--alignment", str(inputs / "alignment.fasta"),
               "--mapping", str(inputs / "mapping.tsv"), "--datatype", "aa", "--model", "WAG",
               "--parameter-mode", "ml" if refit else "fixed", "--reconciliation", model, "--dtl-parameters",
               str(dest / "rates.json"), "--x-rate", f"fixed:{eta}", "--x-penalty", "0",
               "--threads", "1", "--seed", "0", "--root-support", "off", "--traceback-mode",
               "viterbi_derivation", "--event-inference", "off"]
    if refit:
        command += ["--rate-optimizer", "legacy"]
    row = {"arm": arm, "rates": rates, "eta": eta, **execute(command, dest)}
    payload = (dest / "stdout.log").read_bytes()
    row["stdout_sha256"] = sha(payload)
    if row["limit_reason"]:
        return row | {"status": row["limit_reason"][0]}
    try:
        result = json.loads(payload) if payload else {}
        if row["exit_code"] == 4 and result.get("scores", {}).get("feasible") is False:
            return row | {"status": "infeasible"}
        if row["exit_code"] != 0:
            return row | {"status": "partial" if row["exit_code"] == 6 else "failed",
                          "stderr": (dest / "stderr.log").read_text()[-1400:]}
        if not result["scores"]["feasible"] or any(not math.isfinite(result["scores"][k]) for k in SCORES):
            raise ValueError("Expected finite likelihoods")
        document = result["outputs"]["reconciliation_document"]
        history = decoder.native_history(document, mapping)
        tracks = {gene: track for track, key in enumerate(("A", "B")) for gene in reference[key]}
        labels = {tuple(sorted((a, b))) for a, b in product(reference["A"], reference["B"])}
        kinds = pair_types(document, history, tracks)
        fitting = {}
        if refit:
            search = result["search"]
            evaluations = (search["evaluations"] + search["final_verification_evaluations"]
                           + (result.get("parameter_diagnostics") or {}).get("diagnostic_evaluations", 0))
            estimated = result["model"]["dtl_parameters"]
            if evaluations > 5000 or result["model"]["eta"] != eta or (model == "DLX" and estimated["transfer"] != 0):
                raise ValueError("Refit violated the frozen X, transfer or evaluation budget")
            all_pairs = pair_types(document, history, None)
            fitting = {"model": model, "total_evaluations": evaluations, "estimated_rates": estimated,
                       "all_pair_events": [[*p, kind] for p, kind in sorted(all_pairs.items())]}
        return row | {"status": "success", "scores": {key: result["scores"][key] for key in SCORES},
                      **score(native_splits(dest / "stdout.log"), tracks), "transfers": transfer_list(history),
                      "representative_history_sha256": sha(json.dumps(document, sort_keys=True).encode()),
                      "different_copy_pairs": [[*p, kinds.get(p, "unassigned")] for p in sorted(labels)],
                      **fitting}
    except (ValueError, KeyError, OSError) as error:
        return row | {"status": "invalid_output", "error": str(error)}


def run_family(job):
    args, name, ordinary, reference, decoder = job
    source = args.ordinary / name
    inputs = source / "inputs"
    for file, digest in ordinary["input_hashes"].items():
        if sha((inputs / file).read_bytes()) != digest:
            raise ValueError(f"Ordinary input changed: {name} {file}")
    baseline = next(row for row in ordinary["rows"] if row["method"] == "aioi_DTLX")
    state_path = source / "aioi_DTLX/aioi.run.json"
    state_bytes = state_path.read_bytes()
    if sha(state_bytes) != baseline["history_sha256"]:
        raise ValueError(f"Ordinary DTLX state changed: {name}")
    fitted = json.loads(state_bytes)
    newick = fitted["outputs"]["gene_tree_newick"]
    rooted, already, distance_delta = with_gar_root(newick, reference["outgroup"])
    mapping = json.loads((inputs / "mapping.json").read_text())
    work = args.output / name
    work.mkdir()
    arms = [run_arm(args, work, inputs, mapping, reference, fitted["model"],
                    newick if arm[0] == "fit" else rooted, arm, decoder) for arm in ARMS]
    control = arms[0]
    diagonal = {"status": control["status"]}
    if control["status"] == "success":
        expected = decoder.native_history(fitted["outputs"]["reconciliation_document"], mapping)
        diagonal.update({"max_score_delta": max(abs(control["scores"][k] - fitted["scores"][k]) for k in SCORES),
                         "splits_equal": {frozenset(map(frozenset, s)) for s in control["d_splits"]}
                         == {frozenset(map(frozenset, s)) for s in baseline["d_splits"]},
                         "transfers_equal": control["transfers"] == transfer_list(expected)})
    return {"family": name, "already_gar_root": already, "max_distance_delta": distance_delta,
            "ordinary_sha256": baseline["history_sha256"], "diagonal": diagonal, "arms": arms}


def f1(rows):
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    pos = sum(r["different_pairs"] for r in rows)
    return 2 * tp / (tp + fp + pos)


def summarize(results):
    arms = [{tuple(row["arm"]): row for row in family["arms"]} for family in results]
    complete = [family for family in arms if all(row["status"] == "success" for row in family.values())]
    summaries = {}
    for arm in ARMS:
        rows = [family[arm] for family in arms]
        matched = [family[arm] for family in complete]
        summaries["/".join(arm)] = {"statuses": dict(Counter(r["status"] for r in rows)),
                                     "copy_f1_complete": f1(matched) if matched else None,
                                     "transfers_complete": sum(len(r["transfers"]) for r in matched)}
    rng = random.Random(20261113)
    contrasts = {}
    if complete:
        samples = [rng.choices(complete, k=len(complete)) for _ in range(10000)]
        for target in (("gar", "fit", "fit"), ("fit", "zero", "fit"), ("fit", "fit", "zero")):
            def contrast(subset):
                return f1([r[target] for r in subset]) - f1([r[BASE] for r in subset])

            distribution = sorted(contrast(subset) for subset in samples)
            transitions = Counter()
            for family in complete:
                previous = {(a, b): kind for a, b, kind in family[BASE]["different_copy_pairs"]}
                for a, b, kind in family[target]["different_copy_pairs"]:
                    transitions[f"{previous[a, b]}->{kind}"] += 1
            contrasts["/".join(target)] = {"delta": contrast(complete),
                                          "bootstrap_95": [distribution[250], distribution[9749]],
                                          "pair_event_transitions": dict(transitions)}
    diagonals = [family["diagonal"] for family in results]
    replayed = [d for d in diagonals if d["status"] == "success"]
    return {"families": len(results), "complete_families": len(complete),
            "max_distance_delta": max(f["max_distance_delta"] for f in results),
            "diagonals_success": len(replayed),
            "max_diagonal_score_delta": max((d["max_score_delta"] for d in replayed), default=None),
            "same_diagonal_splits": sum(d["splits_equal"] for d in replayed),
            "same_diagonal_transfers": sum(d["transfers_equal"] for d in replayed),
            "arms": summaries, "contrasts": contrasts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("ordinary", "archived", "panel", "aioi", "decoder", "output"):
        parser.add_argument(path, type=Path)
    args = parser.parse_args()
    with gzip.open(args.archived, "rb") as stream:
        archived = stream.read()
    if archived != (args.ordinary / "summary.json").read_bytes():
        raise ValueError("Ordinary run inventory differs from its recorded copy")
    data = json.loads(archived)
    if sha(args.aioi.read_bytes()) != data["binaries"]["aioi"] or sha(
            args.decoder.read_bytes()) != data["decoder_sha256"]:
        raise ValueError("Wrong aioi binary or history decoder")
    decoder = module(args.decoder)
    reference_file = args.panel / "reference.json"
    if sha(reference_file.read_bytes()) != json.loads(
            (args.panel / "audit.json").read_text())["outputs"]["reference.json"]:
        raise ValueError("Wrong atlas reference panel")
    references = json.loads(reference_file.read_text())
    if len(references) != 120 or {f["family"] for f in data["results"]} != references.keys():
        raise ValueError("Expected all 120 registered fish families")
    args.output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as workers:
        jobs = ((args, f["family"], f, references[f["family"]], decoder) for f in data["results"])
        results = list(workers.map(run_family, jobs))
    summary = summarize(results)
    (args.output / "summary.json").write_text(json.dumps({"summary": summary, "results": results},
                                                         indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
