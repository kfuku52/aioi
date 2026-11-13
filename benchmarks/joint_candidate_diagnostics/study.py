"""Reconcile a shared candidate pool and compare how sequence models rank it."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
for name in ("rare_transfer_gate_20261113", "free_rate"):
    sys.path.insert(0, str(HERE.parent / name))
from run import (
    DESIGN as PLANT_DESIGN, counts, d_signature, event_score, execute, make_command,
    native_events, plant_score, prepare_plant, read, save, sha,
)
from dcs_confirmation import INPUTS, SPECIES, forward
from dtlx_generate import forward_x1, newick
from event_accuracy import truth_events
from generax_newick import safe_unquote
from trees import nj_start, parse, summary

MODELS = ("LG+G4", "LG+R4", "LG+C20+G4")


def binary_root(tree):
    nodes, root = parse(tree)
    children = nodes[root]["children"]
    if len(children) == 2:
        return tree
    assert len(children) == 3
    a, b, c = children

    def emit(i, length):
        node = nodes[i]
        label = ("(" + ",".join(emit(j, nodes[j]["length"]) for j in node["children"]) + ")"
                 if node["children"] else "'" + node["label"].replace("'", "''") + "'")
        return f"{label}:{length:.17g}"

    half = nodes[a]["length"] / 2
    return f"({emit(a, half)},({emit(b, nodes[b]['length'])},{emit(c, nodes[c]['length'])}):{half:.17g});"


def unroot(tree):
    nodes, root = parse(tree)
    edges = [dict() for _ in nodes]

    for i, node in enumerate(nodes):
        for child in node["children"]:
            if i != root:
                edges[i][child] = edges[child][i] = nodes[child]["length"]
    a, b = nodes[root]["children"]
    edges[a][b] = edges[b][a] = nodes[a]["length"] + nodes[b]["length"]
    return nodes, edges


def root_on(nodes, edges, a, b):
    def emit(i, parent, branch):
        others = [j for j in edges[i] if j != parent]
        label = ("(" + ",".join(emit(j, i, edges[i][j]) for j in others) + ")"
                 if others else "'" + nodes[i]["label"].replace("'", "''") + "'")
        return label + f":{max(branch, 1e-7):.17g}"

    half = edges[a][b] / 2
    return f"({emit(a, b, half)},{emit(b, a, half)});"


def nni(tree):
    nodes, edges = unroot(tree)
    if len(nodes) < 7:
        return []

    def link(a, b, length):
        edges[a][b] = edges[b][a] = length

    def unlink(a, b):
        return edges[b].pop(a), edges[a].pop(b)

    def side(i, parent):
        if len(edges[i]) == 1:
            return (nodes[i]["label"],)
        return tuple(sorted(g for j in edges[i] if j != parent for g in side(j, i)))

    edge = min((length, tuple(sorted((side(i, j), side(j, i)))), i, j)
               for i, neighbors in enumerate(edges) if len(neighbors) == 3
               for j, length in neighbors.items() if i < j and len(edges[j]) == 3)
    _, _, a, b = edge
    x = min((side(j, a), j) for j in edges[a] if j != b)[1]
    result = []

    for y in sorted((j for j in edges[b] if j != a), key=lambda j: side(j, b)):
        lx, _ = unlink(a, x)
        ly, _ = unlink(b, y)
        link(a, y, ly)
        link(b, x, lx)
        result.append(root_on(nodes, edges, a, b))
        unlink(a, y)
        unlink(b, x)
        link(a, x, lx)
        link(b, y, ly)
    return result


def call(argv, path, timing):
    row = execute(list(map(str, argv)), path)
    status = next(iter(row["limit_reason"]), None)
    if status is None:
        status = {0: "success", 6: "partial"}.get(row["exit_code"], "failed")
    name = path.name if path.parent.name.startswith("family-") else str(Path(path.parent.name) / path.name)
    timing[name] = row | {"status": status}
    return status


def iq(iqtree, inputs, path, seed, timing, model, tree=None):
    path.mkdir()
    prefix = path / "iq"
    args = [iqtree, "-s", inputs / "alignment.fasta", "-st", "AA", "-nt", "1",
            "-seed", str(seed), "--keep-ident", "-m", model, "-pre", prefix]
    if tree is not None:
        iq_input = path / "candidate.nwk"
        iq_input.write_text(safe_unquote(tree.read_text()))
        args += ["-te", iq_input, "-n", "0", "-wsl"]
    else:
        initial = path / "initial.nwk"
        initial.write_text(safe_unquote((inputs / "initial.nwk").read_text()))
        args += ["-t", initial]
    if call(args, path, timing) != "success":
        return None
    fitted = binary_root(prefix.with_suffix(".treefile").read_text().strip())
    if tree is None:
        return fitted
    assert summary(parse(fitted))[2] == summary(parse(tree.read_text()))[2]
    header, values = prefix.with_suffix(".sitelh").read_text().splitlines()
    n_trees, n_sites = map(int, header.split())
    site_ll = np.array(values.split()[1:], dtype=float)
    total = float(re.search(r"Log-likelihood of the tree:\s+(-?[0-9.]+)",
                           prefix.with_suffix(".iqtree").read_text())[1])
    assert n_trees == 1 and n_sites == len(site_ll) and np.isfinite(site_ll).all()
    assert abs(site_ll.sum() - total) < n_sites * .00052
    return total, site_ll


def native_args(aioi, inputs, tree, rates, eta, root_support):
    return [aioi, "evaluate", "--species-tree", inputs / "species.nwk",
            "--gene-tree", tree, "--alignment", inputs / "alignment.fasta",
            "--mapping", inputs / "mapping.tsv", "--datatype", "aa", "--model", "LG",
            "--parameter-mode", "fixed", "--reconciliation", "DTLX", "--threads", "1",
            "--dtl-parameters", rates, "--x-rate", f"fixed:{eta:.17g}",
            "--root-support", root_support]


def root_history(aioi, inputs, path, tree, rates, eta, timing):
    path.mkdir()
    root_file = path / "stdout.log"
    status = call(native_args(aioi, inputs, tree, rates, eta, "conditional"), path, timing)
    if status != "success":
        if timing[path.name]["exit_code"] != 4:
            return None
        nodes, edges = unroot(tree.read_text())
        for a, neighbors in enumerate(edges):
            for b in neighbors:
                if a >= b:
                    continue
                attempt = path / f"root-{a}-{b}"
                attempt.mkdir()
                rerooted = attempt / "candidate.nwk"
                rerooted.write_text(root_on(nodes, edges, a, b))
                status = call(native_args(aioi, inputs, rerooted, rates, eta, "conditional"), attempt, timing)
                if status == "success":
                    root_file = attempt / "stdout.log"
                    break
                if timing[str(Path(path.name) / attempt.name)]["exit_code"] != 4:
                    return None
            if status == "success":
                break
        if status != "success":
            return None, tree, {"T": [], "T2": [], "D": [], "X": []}
    roots = read(root_file)["root_support"]["roots"]
    leaves, _, splits, _ = summary(parse(tree.read_text()))
    assert len(roots) == 2 * len(leaves) - 3
    assert len({summary(parse(r["gene_tree_newick"]))[3] for r in roots}) == len(roots)
    assert all(summary(parse(r["gene_tree_newick"]))[2] == splits for r in roots)
    finite = [r for r in roots if r["log_reconciliation"] is not None]
    if not finite:
        return None, tree, {"T": [], "T2": [], "D": [], "X": []}
    best = min(finite, key=lambda r: (-r["log_reconciliation"], summary(parse(r["gene_tree_newick"]))[3]))
    # The undated score and history are invariant to the positive lengths assigned here.
    rooted = path / "rooted.nwk"
    rooted.write_text(re.sub(r"(?<=[\)'])\s*(?=[,\)])", ":0.1", best["gene_tree_newick"]))
    trace = path / "trace"
    trace.mkdir()
    args = native_args(aioi, inputs, rooted, rates, eta, "off") + ["--traceback-mode", "viterbi_derivation"]
    if call(args, trace, timing) != "success":
        return None
    result = read(trace / "stdout.log")
    assert abs(result["scores"]["log_reconciliation"] - best["log_reconciliation"]) < 1e-8
    return best["log_reconciliation"], rooted, native_events(result["outputs"]["reconciliation_document"])


def event_metrics(case, tree, events):
    if "truth" in case:
        return event_score(case, tree, events) | {
            "D_counts": counts(Counter(map(d_signature, case["truth"]["D"])), Counter(map(d_signature, events["D"]))),
            "X_counts": counts(Counter(case["truth"]["X"]), Counter(events["X"])),
        }
    return plant_score(case, {"status": "success", "method": "aioi_DTLX",
                             "transfers": [{"genes": g, "donor": a, "recipient": b}
                                           for _, g, a, b in map(json.loads, events["T"])]})


def generate(iqtree, case, path, timing):
    seed = case["seed"]
    rng = np.random.default_rng(seed)
    transfer = case["transfer"]
    for _ in range(10000):
        h, events, mapping, _ = forward(SPECIES, {"duplication": .25, "transfer": transfer, "loss": .35}, rng)
        if 6 <= len(mapping) <= 12 and 4 <= len(set(mapping.values())) < len(mapping):
            break
    else:
        raise RuntimeError("History admission exhausted")
    blocks = []
    g = forward_x1(h, .2, np.random.default_rng(seed + 301), blocks) if case["index"] % 2 else h
    tree = newick(g)
    (path / "truth.nwk").write_text(tree)
    args = [iqtree, "--alisim", path / "sim", "-t", path / "truth.nwk", "-m", case["generating_model"],
            "--length", str(case["sites"]), "--seqtype", "AA", "-nt", "1", "-seed", str(seed + 571),
            "--out-format", "fasta"]
    if call(args, path, timing) != "success":
        return None
    log = (path / "stdout.log").read_text()
    assert "Gamma shape alpha: 0.700" in log
    assert ("FC10pi10" in log) == (case["generator"] == "profile")
    sequences = {}
    for item in (path / "sim.fa").read_text().strip().split(">")[1:]:
        name, *lines = item.splitlines()
        sequences[name.strip()] = "".join(lines)
    assert set(sequences) == set(mapping) and {len(seq) for seq in sequences.values()} == {case["sites"]}
    (path / "alignment.fasta").write_text("".join(f">{name}\n{seq}\n" for name, seq in sorted(sequences.items())))
    (path / "species.nwk").write_text(SPECIES + "\n")
    (path / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g,s in sorted(mapping.items())))
    save(path / "mapping.json", mapping)
    (path / "initial.nwk").write_text(nj_start(sequences, seed + 100))
    return case | {"tree": tree, "truth": truth_events(SPECIES, {"events": events}, blocks),
                   "inputs": {name: sha(path / name) for name in INPUTS}}


def choose(rows, site_logs, rng_seed, threshold):
    eligible = [row for row in rows if not row["oracle"]]
    sequence = np.array([row["sequence"] for row in eligible])
    recon = np.array([row["reconciliation"] if row["reconciliation"] is not None else -np.inf for row in eligible])
    assert np.isfinite(recon).any()
    winner = int(sequence.argmax())
    logs = np.asarray(site_logs)[:len(eligible)]
    draws = np.random.default_rng(rng_seed).multinomial(logs.shape[1], np.full(logs.shape[1], 1 / logs.shape[1]), size=1024)
    difference = (logs - logs[winner]) @ draws.T
    support = (difference >= -1e-8).mean(axis=1)
    plausible = np.flatnonzero(support >= threshold)
    supported = plausible[np.isfinite(recon[plausible])]
    joint = {str(w): int((sequence + w * recon).argmax()) for w in (.5, 1., 2.)}
    result = {"sequence": winner, **joint,
              "branch_support": int(supported[recon[supported].argmax()]) if len(supported) else joint["1.0"]}
    return {method: eligible[i]["id"] for method, i in result.items()}, support.tolist()


def family(aioi, iqtree, work, source, case):
    timing = {}
    def failed(stage):
        return {"family": case["family"], "generator": case["generator"], "status": stage, "timing": timing}
    with TemporaryDirectory(dir=work, prefix="family-") as temp:
        path = Path(temp)
        if source is None:
            inputs = path / "inputs"
            inputs.mkdir()
            case = generate(iqtree, case, inputs, timing)
            if case is None:
                return failed("simulation")
        else:
            inputs = source / "inputs" / case["family"]
        assert all(sha(inputs / name) == digest for name, digest in case["inputs"].items())
        if "truth" not in case:
            case = case | {"gene_species": read(inputs / "mapping.json")}
        seed = case.get("seed", 936131300)
        out = path / "baseline"
        out.mkdir()
        args = make_command("aioi_DTLX", {"aioi": aioi}, case | {"datatype": "aa", "model": MODELS[0]}, inputs, out, False)
        status = call(args, out, timing)
        if status != "success":
            return failed("baseline_" + status)
        baseline = read(out / "aioi.run.json")
        search = baseline["search"]
        evaluations = search["evaluations"] + search["final_verification_evaluations"]
        evaluations += (baseline["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
        assert evaluations <= 500000
        baseline_tree = out / "aioi.gene_tree.nwk"
        base_result = event_metrics(case, baseline_tree, native_events(baseline["outputs"]["reconciliation_document"]))
        seq = iq(iqtree, inputs, path / "sequence_search", seed, timing, MODELS[0])
        if seq is None:
            return failed("sequence_search")
        rates = path / "rates.json"
        model = baseline["model"]
        save(rates, {k: model["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")})
        trees = [("baseline", baseline_tree.read_text()), ("sequence", seq), ("NJ", (inputs / "initial.nwk").read_text())]
        for name, tree in trees[:2]:
            trees.extend((f"{name}_NNI{i}", nwk) for i, nwk in enumerate(nni(tree)))
        if "truth" in case:
            trees.append(("truth", case["tree"]))
        candidates, seen = [], set()
        for name, nwk in trees:
            splits = frozenset(summary(parse(nwk))[2])
            if splits in seen:
                continue
            seen.add(splits)
            candidate = path / f"{name}.nwk"
            candidate.write_text(nwk)
            history = root_history(aioi, inputs, path / f"{name}_root", candidate, rates, model["eta"], timing)
            if history is None:
                return failed("root_history")
            score, rooted, events = history
            metrics = event_metrics(case, rooted, events)
            if score is None:
                if isinstance(metrics, dict):
                    metrics["root_correct"] = False
                    metrics["RF"] = 1.0
                else:
                    metrics = "no_legal_history"
            candidates.append({"id": name, "path": candidate, "tree": rooted.read_text(), "oracle": name == "truth",
                               "reconciliation": score, "metrics": metrics})
        models = {}
        for i, substitution in enumerate(MODELS):
            rows, site_logs = [], []
            for candidate in candidates:
                fit = iq(iqtree, inputs, path / f"{candidate['id']}_model{i}", seed, timing, substitution, candidate["path"])
                if fit is None:
                    return failed(f"candidate_model{i}")
                score, sites = fit
                rows.append({k: v for k, v in candidate.items() if k != "path"} | {"sequence": score})
                site_logs.append(sites)
            selections, bootstrap = choose(rows, site_logs, seed, .05)
            models[substitution] = {"rows": rows, "selected": selections, "bootstrap": bootstrap}
        return {"family": case["family"], "generator": case["generator"], "transfer": case.get("transfer"),
                "status": "success", "case": case, "baseline": base_result, "models": models, "timing": timing,
                "baseline_evaluations": evaluations, "fixed_rates": read(rates) | {"eta": model["eta"]}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("development", "confirmation", "plant"))
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--iqtree", required=True, type=Path)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--generator", choices=("homogeneous", "profile"))
    p.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    a = p.parse_args()
    if a.generator is not None and a.phase != "confirmation":
        p.error("--generator applies to confirmation only")
    design = read(HERE / "design.json")
    a.output.mkdir()
    source = None
    if a.phase == "development":
        source = a.archive / "simulation"
        cases = [c for c in read(source / "manifest.json") if c["datatype"] == "aa"
                 and int(c["family"].rsplit("-", 1)[1]) % 60 < 16]
        assert len(cases) == 48
    elif a.phase == "plant":
        source = a.output
        cases = [c | {"generator": c["cohort"]} for c in prepare_plant(source, read(PLANT_DESIGN))
                 if c["positive"] and c["datatype"] == "aa"]
        assert len(cases) == 2
    else:
        confirmation = design["confirmation"]
        cases = [{"family": f"{g}-{i:03d}", "generator": g, "generating_model": m,
                  "seed": confirmation["first_seed"] + k * 10_000_000 + i * 10000,
                  "index": i, "transfer": .06 if i >= 60 else 0,
                  "sites": 240 if i % 4 < 2 else 600}
                 for k, (g, m) in enumerate(confirmation["generators"].items())
                 if a.generator is None or g == a.generator
                 for i in range(confirmation["families_per_generator"])]
    save(a.output / "registration.json", {"phase": a.phase, "design_sha256": sha(HERE / "design.json"),
         "code_sha256": sha(Path(__file__)), "aioi_sha256": sha(a.aioi), "iqtree_sha256": sha(a.iqtree),
         "families": [c["family"] for c in cases], "workers": a.workers, "host": sys.platform})

    def fit(c):
        try:
            return family(a.aioi.resolve(), a.iqtree.resolve(), a.output, source, c)
        except (AssertionError, KeyError, ValueError, OSError, TypeError, IndexError) as e:
            import traceback
            return {"family": c["family"], "generator": c["generator"], "status": "invalid_output",
                    "error": repr(e), "details": traceback.format_exc()}

    with (a.output / "rows.jsonl").open("x", buffering=1) as ledger, ThreadPoolExecutor(max_workers=a.workers) as pool:
        for i, row in enumerate(pool.map(fit, cases), 1):
            ledger.write(json.dumps(row, allow_nan=False) + "\n")
            print(i, row["family"], row["status"], row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
