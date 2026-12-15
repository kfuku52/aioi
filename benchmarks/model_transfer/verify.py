"""Verify one completed three-arm receipt with a separate fixed-model binary."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

import dendropy
from dendropy.calculate.treecompare import symmetric_difference as rf


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fixed_score(binary, case, data, tree, run, work):
    model = run["model"]
    rates = {k: model["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")}
    (work / "rates.json").write_text(json.dumps(rates))
    args = [binary, "evaluate", "--parameter-mode", "fixed", "--root-search", "fixed",
            "--root-support", "off", "--reconciliation", "DTLX", "--x-rate", "fixed:" + str(model["eta"]),
            "--dtl-parameters", work / "rates.json", "--datatype", case["datatype"],
            "--model", model["substitution"], "--gene-tree", tree, "--species-tree", data / "species.nwk",
            "--alignment", data / case["alignment"], "--mapping", data / "mapping.tsv"]
    fields = {"free-rate-rates": "category_rates", "free-rate-weights": "category_weights"}
    if case["datatype"] == "dna":
        fields.update(frequencies="frequencies", exchangeabilities="exchangeabilities")
    for option, field in fields.items():
        args.extend(["--" + option, ",".join(map(str, model[field]))])
    other = json.loads(subprocess.check_output(args))["scores"]
    diff = max(abs(other[k] - run["scores"][k]) for k in ("log_sequence", "log_reconciliation", "objective_value"))
    assert diff < 1e-6, diff
    return diff


def verify(args, work):
    meta = json.loads(args.receipt.read_bytes())
    plan = json.loads(Path(__file__).with_name("suite.json").read_bytes())
    case = plan["cases"][meta["task"] - 1]
    assert all(meta[k] == v for k, v in case.items())
    assert meta["version"] == plan["commit"] and meta["status"] == "finished"
    assert meta["scheduler_bound"] and len(set(meta["cores"])) == plan["threads"]
    data = args.data / case["dataset"]
    for name, expected in case["inputs"].items():
        assert sha((data / name).read_bytes()) == expected
    archive = args.receipt.with_suffix(".tar.gz")
    assert sha(archive.read_bytes()) == meta["archive_sha256"]
    with tarfile.open(archive) as tar:
        for name, expected in meta["members"].items():
            dest = work / name
            assert dest.resolve().is_relative_to(work.resolve())
            raw = tar.extractfile("result/" + name).read()
            assert sha(raw) == expected
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
    rows = meta["records"]
    assert [row["arm"] for row in rows] == case["arms"]
    if any(row["status"] not in ("normal", "partial") for row in rows):
        raise ValueError([(row["arm"], row["status"]) for row in rows])
    assert len({(r["binary_sha256"], r["cpu_plugin_sha256"]) for r in rows}) == 1
    model = plan["model"][case["datatype"]]
    donor = subprocess.check_output([sys.executable, args.helper, "--model", model, "iqtree", work / "donor.iqtree"])
    assert donor == (work / "start.model").read_bytes() and sha(donor) == meta["donor"]["sha256"]
    taxa = dendropy.TaxonNamespace(is_case_sensitive=True)

    def tree(p):
        obj = dendropy.Tree.get(path=str(p), schema="newick", rooting="force-unrooted", taxon_namespace=taxa,
                                preserve_underscores=True, case_sensitive_taxon_labels=True)
        assert len(obj.leaf_nodes()) == len(taxa) == case["tips"]
        return obj

    start = tree(data / "start.nwk")
    truth = tree(data / "truth.nwk") if "truth.nwk" in case["inputs"] else None
    ordinary = tree(work / "ordinary/aioi.gene_tree.nwk")
    for row in rows:
        arm = row["arm"]
        folder = work / arm
        gene = folder / "aioi.gene_tree.nwk"
        run = json.loads((folder / "aioi.run.json").read_bytes())
        assert sha(gene.read_bytes()) == row["tree_sha256"]
        assert sha((folder / "aioi.search.jsonl").read_bytes()) == row["trace_sha256"]
        assert run["exit_code"] == row["exit_code"] == (0 if row["status"] == "normal" else 6)
        assert run["scores"] == row["science"]["scores"] and run["model"]["substitution"] == model
        if arm == "ordinary":
            assert "initial_model" not in run
        else:
            assert run["initial_model"]["mode"] == arm and run["inputs"]["initial_model"]["sha256"] == sha(donor)
        fitted = tree(gene)
        assert rf(fitted, start) == row["rf_to_start"]
        assert (rf(fitted, truth) if truth is not None else None) == row["rf_to_truth"]
        delta = fixed_score(args.reference, case, data, gene, run, work)
        print(json.dumps(dict(job=meta["job"], dataset=case["dataset"], model=model, arm=arm,
                              status=row["status"], stop=run["search"]["stop_reason"], wall=row["wall"],
                              donor_wall=meta["donor"]["wall"], rss_mib=row["rss_kib"]/1024,
                              model_fit_s=row["phases"]["sequence_parameter_fit"]["inclusive_seconds"],
                              scores=run["scores"], rf_ordinary=rf(fitted, ordinary), rf_truth=row["rf_to_truth"],
                              max_rescore_delta=delta, selected=run.get("initial_model", {}).get("selected"))))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("receipt", "data", "reference", "helper"):
        parser.add_argument(arg, type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        verify(parser.parse_args(), Path(tmp))
