#!/usr/bin/env python3
"""Targeted numerical recovery checks, separate from tree-accuracy cohorts."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import audit as oracle

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--cmake", required=True, type=Path)
    args = parser.parse_args()
    binary, out = args.binary.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    data = ROOT / "tests/fixtures/ml_bounds"
    paths = dict(species=str(data / "species.nwk"), initial=str(data / "gene.nwk"),
                 alignment=str(data / "alignment.fasta"), mapping=str(data / "mapping.tsv"))
    oracle.fair.dump(out / "design.json", dict(kind="targeted-known-failure-regression-not-accuracy-confirmation",
        models=["GTR+G4", "HKY"], reconciliation="DTLX", wall_seconds=60,
        total_native_evaluation_ceiling=500000, fixture_sha256=oracle.fair.read(data / "sha256.json"),
        binary=oracle.fair.engine(binary), oracle_sha256=oracle.fair.sha(oracle.__file__)))
    for name, digest in oracle.fair.read(data / "sha256.json").items():
        assert oracle.fair.sha(data / name) == digest
    rows = []
    replay = out / "replays"
    replay.mkdir()
    for index, model in enumerate(("GTR+G4", "HKY")):
        folder = out / model.replace("+", "_")
        folder.mkdir()
        command = [str(binary), "infer", "--species-tree", paths["species"], "--gene-tree", paths["initial"],
            "--alignment", paths["alignment"], "--mapping", paths["mapping"], "--datatype", "dna", "--model", model,
            "--parameter-mode", "ml", "--reconciliation", "DTLX", "--x-rate", "auto", "--root-search", "all",
            "--root-support", "off", "--topology-moves", "spr", "--spr-radius", "5", "--candidate-refinements", "24",
            "--max-evaluations", "499971", "--max-rounds", "100", "--threads", "1", "--seed", "0",
            "--prefix", str(folder / "aioi")]
        result = subprocess.run(command, text=True, capture_output=True, timeout=60)
        oracle.fair.dump(folder / "command.json", command)
        (folder / "stdout.log").write_text(result.stdout)
        (folder / "stderr.log").write_text(result.stderr)
        assert result.returncode == 0, result.stderr
        run = json.loads(result.stdout)
        oracle.jsonschema.validate(run, oracle.fair.read(ROOT / "schemas/run.schema.json"))
        assert run["model"]["substitution"] == model and run["scores"]["feasible"]
        fitted = run["model"]
        if model.startswith("GTR"):
            assert all(1e-4 <= value <= 1e4 for value in fitted["exchangeabilities"])
        else:
            assert .01 <= fitted["kappa"] <= 100
        tree = folder / "aioi.gene_tree.nwk"
        error = abs(oracle.likelihood(tree, oracle.fasta(paths["alignment"]), fitted) - run["scores"]["log_sequence"])
        gamma_error = oracle.category_error(fitted)
        assert error < 1e-6 and gamma_error < 1e-8
        row = dict(dataset="known-boundary-" + model, method="aioi_DTLX", key=oracle.fair.sha(tree),
                   tree_path=str(tree), status="success")
        fresh = oracle.fresh_replay(row, dict(paths=paths), dict(path=str(binary)), run, replay, index, 60)
        rows.append(dict(model=model, exit_code=0, scores=run["scores"], independent_pruning_error=error,
                         gamma_error=gamma_error, fresh_state_error=fresh))
    no_path = out / "installed-no-path"
    no_path.mkdir()
    version = subprocess.check_output([str(args.installed.resolve()), "--version"], text=True).split()[1]
    command = [str(args.cmake.resolve()), "-DAIOI_EXECUTABLE=" + str(args.installed.resolve()),
        "-DAIOI_EXPECTED_VERSION=" + version, "-P", str(ROOT / "tests/integration/version_contract.cmake")]
    environment = {k: v for k, v in os.environ.items() if k not in
                   ("PYTHONPATH", "DYLD_LIBRARY_PATH", "DYLD_FALLBACK_LIBRARY_PATH", "DYLD_INSERT_LIBRARIES",
                    "DYLD_FRAMEWORK_PATH", "LD_LIBRARY_PATH", "LD_PRELOAD")}
    environment["PATH"] = ""
    result = subprocess.run(command, cwd=no_path, env=environment, capture_output=True, text=True, timeout=60)
    (no_path / "stdout.log").write_text(result.stdout)
    (no_path / "stderr.log").write_text(result.stderr)
    oracle.fair.dump(no_path / "command.json", command)
    assert result.returncode == 0, result.stderr
    inventory = oracle.fair.inventory(out)
    oracle.fair.dump(out / "inventory.json", inventory)
    report = dict(status="pass", rows=rows, installed_empty_PATH_contract_exit_code=result.returncode,
                  installed_binary_sha256=oracle.fair.sha(args.installed.resolve()),
                  inventory_excludes=["inventory.json", "verification.json"],
                  script_sha256=oracle.fair.sha(__file__), inventory_sha256=oracle.fair.sha(out / "inventory.json"))
    oracle.fair.dump(out / "verification.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
