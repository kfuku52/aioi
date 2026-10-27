#!/usr/bin/env python3
"""Audit the unchanged standing panel, retaining every failure denominator."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))

import dendropy
from dendropy.calculate import treecompare
import jsonschema

import fair_compare as fair
from conditions_verify import independent_sequence


def verify(panel, output):
    protocol = fair.read(panel / "protocol.json")
    rows = fair.read(panel / "results.json")
    data = {d["id"]: d for d in fair.datasets(protocol["config"])}
    planned = {(d, m, 0) for d in data for m in fair.METHODS}
    actual = [(r["dataset"], r["method"], r["repetition"]) for r in rows]
    if (len(data) != 112 or len({d["family"] for d in data.values()}) != 20
            or len(rows) != 560 or len(set(actual)) != 560 or set(actual) != planned):
        raise ValueError("Standing matrix differs from112 inputs/20 families/allfive methods")
    if tuple(protocol["config"].get("methods", fair.METHODS)) != fair.METHODS:
        raise ValueError("Registered method scope differs")
    validator = jsonschema.Draft202012Validator(fair.read(ROOT / "schemas/run.schema.json"))
    checks = Counter()
    maximum_jc_error = 0.0
    provenance = []
    for engine in protocol["engines"].values():
        if fair.engine(Path(engine["path"])) != engine:
            raise ValueError("Measured engine/library changed")
    for row in rows:
        dataset = data[row["dataset"]]
        engine = protocol["engines"][row["method"].split("_")[0]]
        checks["planned_slot"] += 1
        if row["status"] in ("unavailable", "missing"):
            if row.get("metrics") is not None:
                raise ValueError("Missing/unavailable inference has metrics")
            checks["explicit_missing_or_unavailable"] += 1
            continue
        key = fair.identity(dataset, row["method"], engine,
                            protocol["config"], protocol["host"], row["repetition"])
        folder = Path(row["folder"])
        entry = fair.cached(folder, key)
        if (fair.digest(key) != row["key"]
                or fair.row(dataset, row["method"], row["repetition"], folder,
                            entry, protocol["config"], row["reused"]) != row):
            raise ValueError("Cache key/inventory/row differs")
        checks["execution_key_inventory_row"] += 1
        provenance.append(dict(dataset=row["dataset"], method=row["method"],
                               reused=row["reused"], provenance=entry["provenance"]))
        if row.get("resource_fallback") or row.get("process_peak_rss_bytes") is None:
            raise ValueError("Resource measurement unavailable")
        checks["resource_receipt"] += 1
        if row["status"] != "success":
            continue
        namespace = dendropy.TaxonNamespace()
        for rooted, field in [(False, "unrooted_rf"), (True, "rooted_rf")]:
            opts = dict(schema="newick", taxon_namespace=namespace,
                        preserve_underscores=True,
                        rooting="force-rooted" if rooted else "force-unrooted")
            truth, estimate = [dendropy.Tree.get(path=p, **opts)
                               for p in (dataset["paths"]["truth"], row["tree_path"])]
            if treecompare.symmetric_difference(truth, estimate) != row["metrics"][field]:
                raise ValueError("Independent RF differs")
            checks["independent_RF"] += 1
        if row["method"].startswith("aioi"):
            doc = fair.read(folder / "aioi.run.json")
            validator.validate(doc)
            if ("event_inference" in doc or doc["model"]["x_penalty"] != 0
                    or doc["model"]["criterion"] != "ml"):
                raise ValueError("Standing default ML contract changed")
            if abs(doc["final_reconciliation_log_difference"]) > 1e-7:
                raise ValueError("Native final dense reconciliation verification differs")
            error = abs(independent_sequence(doc, row["tree_path"])
                        - doc["scores"]["log_sequence"])
            maximum_jc_error = max(maximum_jc_error, error)
            if error > 1e-7:
                raise ValueError("Independent JC sequence likelihood differs")
            checks["native_schema_default_ML_JC_final_DTL"] += 1
        else:
            checks["GeneRax_output_contract"] += 1
    summary = fair.aggregate(rows, list(data.values()))
    if summary != fair.read(panel / "summary.json"):
        raise ValueError("Aggregate differs")
    statuses = ("success", "partial", "failed", "timeout", "missing",
                "unavailable", "late-output", "cache-error")
    counts = Counter(r["status"] for r in rows)
    by_method = {}
    for method in fair.METHODS:
        chosen = [r for r in rows if r["method"] == method]
        method_counts = Counter(r["status"] for r in chosen)
        by_method[method] = dict(planned=len(chosen),
                                statuses={s: method_counts[s] for s in statuses},
                                reused=sum(r["reused"] for r in chosen))
    result = dict(status="audit-passed", all_inferences_success=counts["success"] == 560,
                  rows=len(rows), inputs=len(data), families=20,
                  statuses={s: counts[s] for s in statuses}, by_method=by_method,
                  reused=sum(r["reused"] for r in rows), checks=dict(checks),
                  maximum_independent_JC_error=maximum_jc_error,
                  protocol_sha256=fair.sha(panel / "protocol.json"),
                  measurement_provenance=provenance,
                  limits="One repeat; equal wall ceilings do not match consumed time/CPU/evaluations")
    output.parent.mkdir(parents=True, exist_ok=True)
    fair.dump(output, result)
    print({k: v for k, v in result.items() if k != "measurement_provenance"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    verify(args.panel.resolve(), args.output.resolve())
