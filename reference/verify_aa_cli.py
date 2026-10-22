"""Development-only AA joint-inference and fixed-state replay oracle."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--executable", type=Path, required=True)
parser.add_argument("--source", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.source / "benchmarks/generax"))
from edge_speed_aa_verify import independent, fasta
import jsonschema

args.output.mkdir(parents=True, exist_ok=True)
schema = json.loads((args.source / "schemas/run.schema.json").read_text())
version = subprocess.check_output([str(args.executable), "--version"], text=True).split()[1]
inputs = ["--species-tree", str(args.source / "examples/species.nwk"),
          "--alignment", str(args.source / "examples/family.aa.fasta"),
          "--mapping", str(args.source / "examples/gene_to_species.tsv"), "--datatype", "aa"]
maximum, records = 0., []
for model in ["LG+G4+I", "WAG"]:
    for reconciliation in ["DL", "DTL", "DTLX"]:
        prefix = args.output / (model + "-" + reconciliation)
        command = [str(args.executable), "infer", *inputs, "--model", model,
                   "--gene-tree", str(args.source / "examples/initial_gene.nwk"),
                   "--reconciliation", reconciliation, "--parameter-mode", "ml",
                   "--root-search", "all", "--root-support", "off", "--max-evaluations", "500000",
                   "--max-rounds", "100", "--prefix", str(prefix), "--force"]
        if reconciliation == "DTLX":
            command += ["--x-rate", "auto"]
        if reconciliation == "DL":
            command += ["--traceback-mode", "viterbi_derivation"]
        process = subprocess.run(command, capture_output=True, text=True, timeout=90)
        assert process.returncode == 0, (command, process.returncode, process.stderr)
        record = json.loads(process.stdout)
        jsonschema.validate(record, schema)
        assert record["software_version"] == version
        assert record["model"]["datatype"] == "aa" and record["model"]["substitution"] == model
        assert record["model"]["reconciliation"] == reconciliation
        assert record["model"]["kappa"] is None and len(record["model"]["frequencies"]) == 20
        assert len(record["model"]["exchangeabilities"]) == 190
        assert record["search"]["final_verification_evaluations"] == 1
        assert abs(record["final_reconciliation_log_difference"]) < 1e-7
        tree = Path(str(prefix) + ".gene_tree.nwk")
        error = abs(independent(tree.read_text(), fasta(args.source / "examples/family.aa.fasta"), record["model"])
                    - record["scores"]["log_sequence"])
        assert error < 1e-7, (model, reconciliation, error)
        maximum = max(maximum, error)
        parameters = record["model"]
        rates = Path(str(prefix) + ".rates.json")
        rates.write_text(json.dumps({k: parameters["dtl_parameters"][k] for k in ["duplication", "transfer", "loss"]}))
        replay = [str(args.executable), "evaluate", *inputs, "--gene-tree", str(tree), "--model", model,
                  "--reconciliation", reconciliation, "--parameter-mode", "fixed", "--dtl-parameters", str(rates),
                  "--origin", parameters["origin"]["mode"], "--ascertainment", parameters["ascertainment"]]
        if "+G" in model:
            replay += ["--gamma-shape", format(parameters["gamma_shape"], ".17g")]
        if "+I" in model:
            replay += ["--invariant-fraction", format(parameters["invariant_fraction"], ".17g")]
        if reconciliation == "DTLX":
            replay += ["--x-rate", "fixed:" + format(parameters["eta"], ".17g")]
        fresh = json.loads(subprocess.check_output(replay, text=True, timeout=90))
        for field in ["log_sequence", "log_reconciliation", "objective_value"]:
            assert abs(fresh["scores"][field] - record["scores"][field]) < 1e-7
        restoration = None
        if reconciliation == "DL":
            restoration = [str(args.executable), "reconcile", "--run", str(prefix) + ".run.json",
                           "--prefix", str(prefix) + ".restored", "--force"]
            restored = json.loads(subprocess.check_output(restoration, text=True, timeout=90))
            assert not restored["refitted"]
            document = json.loads(Path(str(prefix) + ".restored.reconciliation.json").read_text())
            original = record["outputs"]["reconciliation_document"]
            for field in ["trees", "reconciliations", "transformations"]:
                assert document[field] == original[field]
        records.append(dict(command=command, replay=replay, history_restoration=restoration,
                            independent_AA_error=error))
result = dict(status="pass", inference_commands=6, fixed_state_replays=6, history_restorations=2,
              maximum_independent_AA_error=maximum, records=records)
(args.output / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
