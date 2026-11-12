"""Run the sealed plant comparisons with a common deadline and score emitted histories."""

import argparse
import importlib.util
import json
import math
import os
import random
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from Bio import Phylo

from prepare_pilot import sha


METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
MEMORY = 6 * (1 << 30)
SECONDS = 180


def make_command(method, binaries, family, inputs, output, fixed):
    engine, model = method.split("_")
    binary = str(binaries[engine])
    alignment, mapping, gene_tree, species_tree = (str(inputs / name) for name in
        ("alignment.fasta", "mapping.tsv", "initial.nwk", "species.nwk"))
    if engine == "aioi":
        rates = output / "initial-rates.json"
        rates.write_text(json.dumps({"duplication": .1, "loss": .1, "transfer": .1 if "T" in model else 0}) + "\n")
        args = [binary, "evaluate" if fixed else "infer", "--species-tree", species_tree, "--gene-tree", gene_tree,
                "--alignment", alignment, "--mapping", mapping, "--datatype", family["datatype"], "--model", family["model"],
                "--parameter-mode", "ml", "--reconciliation", model, "--dtl-parameters", str(rates),
                "--threads", "1", "--seed", "0", "--traceback-mode", "viterbi_derivation", "--event-inference", "off",
                "--prefix", str(output / "aioi")]
        if "X" in model:
            args += ["--x-rate", "auto", "--x-penalty", "0"]
        if not fixed:
            args += ["--root-search", "all", "--root-support", "off", "--topology-moves", "spr", "--spr-radius", "5",
                     "--candidate-refinements", "24", "--max-evaluations", "499971", "--max-rounds", "100"]
        return args
    mapping_link = output / "mapping.link"
    linked = json.loads((inputs / "mapping.json").read_text())
    mapping_link.write_text("".join(f"{gene} {species}\n" for gene, species in sorted(linked.items())))
    config = output / "families.txt"
    config.write_text(f"[FAMILIES]\n- family\nstarting_gene_tree = {gene_tree}\nalignment = {alignment}\n"
                      f"mapping = {mapping_link}\nsubst_model = {family['model']}\n")
    args = [binary, "--families", str(config), "--species-tree", species_tree, "--strategy", "EVAL" if fixed else "SPR",
            "--rec-model", "Undated" + model, "--prefix", str(output / "generax"), "--seed", "0", "--max-spr-radius", "5",
            "--dup-rate", "0.1", "--loss-rate", "0.1", "--transfer-rate", "0.1", "--transfer-constraint", "PARENTS"]
    if fixed:
        args += ["--enforce-gene-tree-root"]
    return args


def execute(args, path, *, wall_limit=SECONDS):
    env = {**os.environ, **dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
                                          "MKL_NUM_THREADS"], "1"), "LC_ALL": "C"}
    stopped = threading.Event()
    limit_reason = []
    with (path / "stdout.log").open("wb") as out, (path / "stderr.log").open("wb") as err:
        start = time.monotonic()
        child = subprocess.Popen(args, stdout=out, stderr=err, env=env, start_new_session=True)

        def guard():
            while not stopped.wait(.25):
                if time.monotonic() - start >= wall_limit:
                    reason = "timeout"
                else:
                    raw = subprocess.run(["ps", "-o", "rss=", "-p", str(child.pid)], capture_output=True, text=True).stdout.strip()
                    reason = "memory" if raw.isdecimal() and int(raw) * 1024 > MEMORY else None
                if reason:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                        limit_reason.append(reason)
                    except ProcessLookupError:
                        pass
                    return

        watchdog = threading.Thread(target=guard)
        watchdog.start()
        try:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            wall = time.monotonic() - start
        finally:
            stopped.set()
            watchdog.join()
    rss = int(usage.ru_maxrss) * (1 if sys.platform == "darwin" else 1024)
    return {"exit_code": child.returncode, "wall_seconds": wall, "peak_rss_bytes": rss,
            "cpu_seconds": usage.ru_utime + usage.ru_stime,
            "limit_reason": (limit_reason or (["memory"] if rss > MEMORY else []))}


def branch_sets(tree):
    return {frozenset(tip.name for tip in node.get_terminals()) for node in tree.find_clades()}


def read_history(method, family, inputs, output, fixed, decoder):
    mapping = json.loads((inputs / "mapping.json").read_text())
    if method.startswith("aioi_"):
        source = output / "aioi.run.json"
        data = json.loads(source.read_text())
        if data["status"] != "success":
            raise ValueError("aioi reported " + data["status"])
        model = data["model"]
        if (model["reconciliation"], model["substitution"], model["parameter_mode"]) != (method.split("_")[1], family["model"], "ml"):
            raise ValueError("aioi model differs from the sealed model")
        scores = [data["scores"][key] for key in ("log_sequence", "log_reconciliation", "objective_value")]
        search = data.get("search") or {}
        total = search.get("evaluations", 0) + search.get("final_verification_evaluations", 0) + (data.get("parameter_diagnostics") or {}).get("diagnostic_evaluations", 0)
        if total > 500_000:
            raise ValueError("aioi exceeded the total evaluation cap")
        history = decoder.native_history(data["outputs"]["reconciliation_document"], mapping)
        gene_tree = output / "aioi.gene_tree.nwk"
    else:
        source = output / "generax/reconciliations/family_reconciliated.xml"
        history = decoder.generax_history(source.read_bytes(), mapping)
        scores = [float(line.split(":", 1)[1]) for line in (output / "generax/stats.txt").read_text().splitlines()]
        gene_tree = output / "generax/results/family/geneTree.newick"
        total = None
    result_tree = Phylo.read(gene_tree, "newick")
    if len(scores) != 3 or not all(math.isfinite(score) for score in scores):
        raise ValueError("Non-finite likelihoods")
    if {tip.name for tip in result_tree.get_terminals()} != set(mapping):
        raise ValueError("Estimated gene tree has wrong leaf inventory")
    if fixed and branch_sets(result_tree) != branch_sets(Phylo.read(inputs / "initial.nwk", "newick")):
        raise ValueError("Fixed search returned a different rooted tree")
    species = branch_sets(Phylo.read(inputs / "species.nwk", "newick"))
    transfers = [{"donor": sorted(t.donor), "recipient": sorted(t.recipient), "genes": sorted(t.genes)} for t in history.transfers]
    if any(frozenset(t[key]) not in species for t in transfers for key in ("donor", "recipient")):
        raise ValueError("Predicted transfer does not map to an input species branch")
    return {"transfers": transfers, "likelihoods": scores, "history_sha256": sha(source), "gene_tree_sha256": sha(gene_tree),
            "total_evaluations": total}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--generax", required=True, type=Path)
    p.add_argument("--history-decoder", required=True, type=Path)
    p.add_argument("--search-only", action="store_true")
    args = p.parse_args()
    inputs, output = args.inputs.resolve(), args.output.resolve()
    binaries = {"aioi": args.aioi.resolve(), "GeneRax": args.generax.resolve()}
    spec = importlib.util.spec_from_file_location("natural_hgt_history", args.history_decoder)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    output.mkdir(parents=True, exist_ok=False)
    manifest = inputs / "manifest.json"
    metadata = {"input_manifest_sha256": sha(manifest), "history_decoder_sha256": sha(args.history_decoder),
                "binaries": {key: {"path": str(path), "sha256": sha(path)} for key, path in binaries.items()},
                "wall_limit_seconds": SECONDS, "memory_watchdog_bytes": MEMORY, "machine": os.uname().machine}
    (output / "execution.json").write_text(json.dumps(metadata, indent=2) + "\n")
    data = json.loads(manifest.read_text())
    rng = random.Random(20261111)
    with (output / "results.jsonl").open("w", buffering=1) as result:
        for family in data["families"]:
            name = family["family"]
            directory = inputs / name
            if {filename: sha(directory / filename) for filename in family["inputs"]} != family["inputs"]:
                raise ValueError(f"Sealed input differs for {name}")
            modes = (False,) if args.search_only else (True, False)
            jobs = [(method, fixed) for method in METHODS for fixed in modes]
            rng.shuffle(jobs)
            for method, fixed in jobs:
                mode = "fixed" if fixed else "search"
                folder = output / name / mode / method
                folder.mkdir(parents=True)
                command = make_command(method, binaries, family, directory, folder, fixed)
                record = {"cohort": data["cohort"], "family": name, "method": method, "mode": mode, "argv": command}
                record.update(execute(command, folder))
                status = (record["limit_reason"] or [None])[0]
                if status is None and record["exit_code"] == 0:
                    try:
                        record.update(read_history(method, family, directory, folder, fixed, decoder))
                        status = "success"
                    except (ValueError, KeyError, OSError, RuntimeError) as error:
                        record["validation_error"] = str(error)
                        status = "invalid_output"
                if status is None:
                    status = "partial" if method.startswith("aioi_") and record["exit_code"] == 6 else "failed"
                record["status"] = status
                result.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                print(name, mode, method, status, f"{record['wall_seconds']:.3f}s", flush=True)


if __name__ == "__main__":
    main()
