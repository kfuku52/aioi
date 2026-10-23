#!/usr/bin/env python3
"""Independent post-timing verification of the five-method edge-speed refresh."""
import argparse
import collections
import json
from pathlib import Path
import subprocess

import dendropy
from dendropy.calculate import treecompare
import jsonschema
import fair_compare as fair
from conditions_verify import independent_sequence


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--publication", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--software-version", default="0.1.3-dev")
    args = parser.parse_args()
    panel = args.panel.resolve()
    protocol, rows = [fair.read(panel / name) for name in ["protocol.json", "results.json"]]
    datasets = {item["id"]: item for item in fair.datasets(protocol["config"])}
    assert len(datasets) == 112 and len(rows) == 560
    assert set(r["method"] for r in rows) == set(fair.METHODS)
    assert len({(r["dataset"], r["method"], r["repetition"]) for r in rows}) == 560
    schema = fair.read(args.publication / "schemas/run.schema.json")
    checks, statuses, maximum = collections.Counter(), collections.Counter(), collections.defaultdict(float)
    failures = []
    work = args.output.with_suffix(".work")
    work.mkdir(exist_ok=False)
    for engine in protocol["engines"].values():
        assert fair.sha(engine["path"]) == engine["executable_sha256"]
        for path, digest in engine["libraries"].items():
            assert fair.sha(path) == digest
    for row in rows:
        statuses[row["status"]] += 1
        try:
            item = datasets[row["dataset"]]
            engine = protocol["engines"][row["method"].split("_")[0]]
            identity = fair.identity(item, row["method"], engine, protocol["config"], protocol["host"], row["repetition"])
            assert fair.digest(identity) == row["key"]
            folder = Path(row["folder"])
            entry = fair.cached(folder, identity)
            assert fair.row(item, row["method"], row["repetition"], folder, entry, protocol["config"], False) == row
            assert not row["reused"]
            command = fair.read(folder / "command.json")
            expected = fair.command(item, row["method"], Path(engine["path"]), protocol["config"], folder)
            if row["method"].startswith("GeneRax"):
                expected[expected.index("--families") + 1] = str(folder.parent.parent / "inputs" / row["key"] / "families.txt")
            assert command == expected
            checks["exact_execution_keys_inventories_commands"] += 1
            if row["metrics"] is None:
                assert row["status"] != "success"
                checks["explicit_ineligible_rows"] += 1
                continue
            fair.outputs(folder, row["method"], protocol["config"])
            assert row["finished_before_deadline"]
            namespace = dendropy.TaxonNamespace()
            for rooted, field in [(False, "unrooted_rf"), (True, "rooted_rf")]:
                options = dict(schema="newick", taxon_namespace=namespace, preserve_underscores=True,
                               rooting="force-rooted" if rooted else "force-unrooted")
                truth, estimated = [dendropy.Tree.get(path=str(p), **options)
                                    for p in [item["paths"]["truth"], row["tree_path"]]]
                assert treecompare.symmetric_difference(truth, estimated) == row["metrics"][field]
                checks["independent_rf"] += 1
            if row["method"].startswith("GeneRax"):
                checks["external_model_rate_contracts"] += 1
                continue
            record = fair.read(folder / "aioi.run.json")
            jsonschema.validate(record, schema)
            assert record["software_version"] == args.software_version
            assert record["model"]["reconciliation"] == row["method"].split("_")[1]
            assert record["model"]["substitution"] == item.get("model", "JC")
            assert record["runtime"]["threads"] == 1
            assert record["scores"]["log_parameter_prior"] == 0
            assert record["search"]["final_verification_evaluations"] == 1
            assert abs(record["final_reconciliation_log_difference"]) < 1e-7
            trace = [json.loads(line) for line in (folder / "aioi.search.jsonl").read_text().splitlines()]
            assert all(b["objective"] >= a["objective"] - 1e-7 and b["evaluation"] >= a["evaluation"]
                       for a, b in zip(trace, trace[1:]))
            assert abs(trace[-1]["objective"] - record["scores"]["objective_value"]) < 1e-7
            error = abs(independent_sequence(record, row["tree_path"]) - record["scores"]["log_sequence"])
            assert error < 1e-7
            maximum["independent_JC_pruning"] = max(maximum["independent_JC_pruning"], error)
            maximum["final_DTL_difference"] = max(maximum["final_DTL_difference"], abs(record["final_reconciliation_log_difference"]))
            checks["native_schema_trace_independent_pruning_final_DTL"] += 1
            model = record["model"]
            rates = work / "rates.json"
            fair.dump(rates, {k: model["dtl_parameters"][k] for k in ["duplication", "transfer", "loss"]})
            command = [protocol["engines"]["aioi"]["path"], "evaluate", "--parameter-mode", "fixed",
                       "--datatype", "dna", "--model", model["substitution"], "--species-tree", item["paths"]["species"],
                       "--gene-tree", row["tree_path"], "--alignment", item["paths"]["alignment"],
                       "--mapping", item["paths"]["mapping"], "--reconciliation", model["reconciliation"],
                       "--dtl-parameters", str(rates), "--origin", model["origin"]["mode"],
                       "--ascertainment", model["ascertainment"], "--root-support", "off"]
            if model["reconciliation"] == "DTLX":
                command += ["--x-rate", "fixed:" + format(model["eta"], ".17g")]
            fresh = json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)
            difference = max(abs(fresh["scores"][k] - record["scores"][k])
                             for k in ["log_sequence", "log_reconciliation", "objective_value"])
            assert difference < 1e-7
            maximum["fresh_fixed_state_difference"] = max(maximum["fresh_fixed_state_difference"], difference)
            checks["fresh_fixed_state_replays"] += 1
        except Exception as error:
            failures.append(dict(dataset=row["dataset"], method=row["method"], error=repr(error)))
    summary = fair.aggregate(rows, list(datasets.values()))
    assert summary == fair.read(panel / "summary.json")
    bundle = args.publication / "aioi_codex_spec_v0.3.0"
    for name, digest in fair.read(bundle / "manifest_sha256.json")["files"].items():
        assert fair.sha(bundle / name) == digest
        checks["original_bundle_files"] += 1
    result = dict(status="pass" if not failures else "failed", planned=560, rows=len(rows),
                  statuses=dict(statuses), checks=dict(checks), maximum_differences=dict(maximum), failures=failures,
                  summary=summary, native_binary_sha256=protocol["engines"]["aioi"]["executable_sha256"])
    fair.dump(args.output, result)
    print(json.dumps({k: v for k, v in result.items() if k != "summary"}, indent=2))
    if failures:
        raise SystemExit("Five-method independent audit failed")


if __name__ == "__main__":
    main()
