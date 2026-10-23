#!/usr/bin/env python3
"""Post-timing independent inventories, RF, pruning and final-state replay."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "benchmarks/results/performance-round2-20261023"
sys.path[:0] = [str(ROOT / "benchmarks/generax"), str(ROOT / "docs/validation")]
import fair_compare as fair
from candidate_policy_verify import rf, site_logs
from fig5_pilot_verify import likelihood as aa_likelihood, gamma_error
from fig5_pilot_study import fasta
import jsonschema


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    work = OUT / "audit-work"
    work.mkdir(exist_ok=False)
    replays = work / "replays"
    replays.mkdir()
    checks, panels = Counter(), {}
    maximum = dict(independent_JC=0., independent_AA=0., fresh_state=0.)
    sequence_cache = {}
    schema = fair.read(ROOT / "schemas/run.schema.json")
    for name in ("standing", "aa"):
        panel = OUT / ("five-" + name)
        protocol, rows = (fair.read(panel / p) for p in ("protocol.json", "results.json"))
        data = {d["id"]: d for d in protocol["datasets"]}
        assert len(rows) == len(data) * 5 * protocol["config"]["repetitions"]
        assert len({(r["dataset"], r["method"], r["repetition"]) for r in rows}) == len(rows)
        for engine in protocol["engines"].values():
            assert fair.engine(Path(engine["path"])) == engine
        for row in rows:
            d = data[row["dataset"]]
            engine = protocol["engines"][row["method"].split("_")[0]]
            key = fair.identity(d, row["method"], engine, protocol["config"], protocol["host"], row["repetition"])
            assert fair.digest(key) == row["key"]
            if row["status"] in ("missing", "unavailable", "cache-error"):
                continue
            cached = fair.cached(Path(row["folder"]), key)
            assert cached["measurement"]["status"] == row["status"]
            checks["exact_keys_complete_inventories"] += 1
            if row["status"] not in ("success", "partial"):
                continue
            tree = Path(row["tree_path"])
            assert fair.sha(tree) == row["tree_sha256"]
            for rooted, field in ((True, "rooted_rf"), (False, "unrooted_rf")):
                assert rf(d["paths"]["truth"], tree, rooted) == row["metrics"][field]
                checks["independent_RF"] += 1
            if not row["method"].startswith("aioi"):
                fair.outputs(Path(row["folder"]), row["method"], protocol["config"], d["model"])
                checks["GeneRax_saved_model_rate_contract"] += 1
                continue
            record = fair.read(Path(row["folder"]) / "aioi.run.json")
            jsonschema.validate(record, schema)
            trace = [json.loads(line) for line in (Path(row["folder"]) / "aioi.search.jsonl").read_text().splitlines()]
            assert all(b["objective"] >= a["objective"] - 1e-7 and b["evaluation"] >= a["evaluation"] for a, b in zip(trace, trace[1:]))
            assert abs(trace[-1]["objective"] - record["scores"]["objective_value"]) < 1e-7
            assert abs(record["final_reconciliation_log_difference"]) < 1e-7
            count = record["search"]["evaluations"] + 1 + (record["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
            assert count == row["counted_evaluations"] <= protocol["config"]["aioi_total_cap"]
            checks["native_schema_budget_trace_final_DTL"] += 1
            token = (fair.sha(d["paths"]["alignment"]), fair.sha(tree), fair.digest(record["model"]))
            kind = "independent_JC" if d["model"] == "JC" else "independent_AA"
            if token not in sequence_cache:
                if d["model"] == "JC":
                    logs, weights = site_logs(d["paths"]["alignment"], tree)
                    sequence_cache[token] = float(logs @ weights)
                else:
                    sequence_cache[token] = aa_likelihood(tree, fasta(d["paths"]["alignment"]), record["model"])
            error = abs(sequence_cache[token] - record["scores"]["log_sequence"])
            maximum[kind] = max(maximum[kind], error)
            assert error < 1e-7
            checks[kind] += 1
            if d["model"].startswith("LG"):
                assert gamma_error(record["model"]) < 1e-8
                checks["independent_gamma_I"] += 1
            model = record["model"]
            rates = replays / (name + "-" + row["key"] + "-rates.json")
            fair.dump(rates, {k: model["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")})
            command = [engine["path"], "evaluate", "--parameter-mode", "fixed", "--datatype", d.get("datatype", "dna"),
                "--model", d["model"], "--species-tree", d["paths"]["species"], "--gene-tree", str(tree),
                "--alignment", d["paths"]["alignment"], "--mapping", d["paths"]["mapping"], "--reconciliation", model["reconciliation"],
                "--dtl-parameters", str(rates), "--origin", model["origin"]["mode"], "--ascertainment", model["ascertainment"]]
            if model["reconciliation"] == "DTLX":
                command += ["--x-rate", "fixed:" + format(model["eta"], ".17g")]
            if "+G" in d["model"]:
                command += ["--gamma-shape", format(model["gamma_shape"], ".17g")]
            if "+I" in d["model"]:
                command += ["--invariant-fraction", format(model["invariant_fraction"], ".17g")]
            start = time.monotonic()
            completed = subprocess.run(command, check=False, text=True, capture_output=True)
            stem = name + "-" + row["key"]
            (replays / (stem + "-stdout.txt")).write_text(completed.stdout)
            (replays / (stem + "-stderr.txt")).write_text(completed.stderr)
            receipt = dict(dataset=row["dataset"], method=row["method"], key=row["key"],
                command=command, exit_code=completed.returncode, wall_seconds=time.monotonic() - start,
                sequence_oracle_absolute_error=error)
            fair.dump(replays / (stem + "-receipt.json"), receipt)
            assert completed.returncode == 0, receipt
            fresh = json.loads(completed.stdout)
            receipt["fresh_state_absolute_errors"] = {}
            for field in ("log_sequence", "log_reconciliation", "objective_value"):
                error = abs(fresh["scores"][field] - record["scores"][field])
                receipt["fresh_state_absolute_errors"][field] = error
                maximum["fresh_state"] = max(maximum["fresh_state"], error)
                assert error < 1e-7
            fair.dump(replays / (stem + "-receipt.json"), receipt)
            checks["fresh_fixed_final_state"] += 1
        panels[name] = dict(rows=len(rows), datasets=len(data), families=len({d["family"] for d in data.values()}),
            statuses=dict(Counter(r["status"] for r in rows)), reused=sum(r["reused"] for r in rows))
    frozen = fair.read(OUT / "source-manifest.json")
    for path, digest in frozen.items():
        assert fair.sha(OUT / "baseline-source" / path) == digest
    original = ROOT / "aioi_codex_spec_v0.3.0"
    bundle = fair.read(original / "manifest_sha256.json")
    for path, digest in bundle["files"].items():
        assert fair.sha(original / path) == digest
    fair.dump(OUT / "five-audit-inventory.json", fair.inventory(work))
    result = dict(status="pass", checks=dict(checks), panels=panels, maximum_absolute_errors=maximum,
                  audit_script_sha256=fair.sha(__file__),
                  replay_inventory_sha256=fair.sha(OUT / "five-audit-inventory.json"),
                  unchanged_frozen_files=len(frozen), preserved_original_bundle_files=len(bundle["files"]))
    fair.dump(OUT / "five-audit.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
