"""Preserve the frozen inputs and verify the scientific outputs of the plant runs."""
import argparse
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import METHODS, read_history
from prepare_pilot import sha


class Archive:
    def __init__(self, output):
        self.path = output
        self.zip = ZipFile(output, "x")
        self.digests = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.zip.close()
        if exc_type is None:
            with ZipFile(self.path) as opened:
                if opened.testzip() is not None:
                    raise ValueError(f"Corrupt archive {self.path}")
                restored = {name: sha256(opened.read(name)).hexdigest() for name in opened.namelist()}
                if restored != self.digests:
                    raise ValueError(f"Restored inventory differs for {self.path}")

    def add(self, path, label, expected=None):
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        if label in self.digests or (expected is not None and digest != expected):
            raise ValueError(f"Archive member inventory mismatch: {label}")
        item = ZipInfo(label)
        item.compress_type = ZIP_DEFLATED
        self.zip.writestr(item, raw)
        self.digests[label] = digest

    def summary(self):
        return {"filename": self.path.name, "sha256": sha(self.path), "members": len(self.digests)}


def verify_cohort(root, cohort, inputs, results, decoder):
    prepared = root / "prepared" / cohort
    run = root / f"{cohort}-results"
    manifest_file = prepared / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    execution = json.loads((run / "execution.json").read_text())
    if sha(manifest_file) != execution["input_manifest_sha256"]:
        raise ValueError(f"Input manifest changed after inference: {cohort}")
    selected = root / "selected" / f"{cohort}-selection.json"
    prepared_selection = root / "prepared" / selected.name
    if sha(selected) != sha(prepared_selection):
        raise ValueError(f"Prepared and preregistered selections differ: {cohort}")
    registered = json.loads(selected.read_text())["selection"]
    actual = [{key: family[key] for key in ("source", "vertical_evidence", "orthogroups")}
              for family in manifest["families"]]
    if registered != actual:
        raise ValueError(f"Manifest differs from preregistered loci: {cohort}")
    inputs.add(selected, f"{cohort}/selection.json")
    inputs.add(manifest_file, f"{cohort}/manifest.json")
    results.add(run / "execution.json", f"{cohort}/execution.json")
    results.add(run / "results.jsonl", f"{cohort}/results.jsonl")

    families = {family["family"]: family for family in manifest["families"]}
    for name, family in families.items():
        for file, digest in family["inputs"].items():
            inputs.add(prepared / name / file, f"{cohort}/{name}/{file}", digest)

    rows = [json.loads(line) for line in (run / "results.jsonl").read_text().splitlines()]
    expected_slots = {(name, method, "search") for name in families for method in METHODS}
    actual_slots = {(row["family"], row["method"], row["mode"]) for row in rows}
    if len(rows) != len(expected_slots) or actual_slots != expected_slots:
        raise ValueError(f"Unexpected normal-search row inventory: {cohort}")

    for row in rows:
        family = row["family"]
        method = row["method"]
        label = f"{family}/search/{method}"
        folder = run / label
        if row["status"] == "success":
            replay = read_history(method, families[family], prepared / family, folder, False, decoder)
            if any(row[key] != value for key, value in replay.items()):
                raise ValueError(f"Result re-read disagrees with runner: {cohort}/{label}")
            if method.startswith("aioi_"):
                files = {
                    "aioi.run.json": row["history_sha256"], "aioi.gene_tree.nwk": row["gene_tree_sha256"],
                    "initial-rates.json": None,
                }
            else:
                files = {
                    "generax/reconciliations/family_reconciliated.xml": row["history_sha256"],
                    "generax/results/family/geneTree.newick": row["gene_tree_sha256"],
                    "generax/stats.txt": None, "families.txt": None, "mapping.link": None,
                }
        else:
            files = {name: None for name in ("stdout.log", "stderr.log")}
        for file, digest in files.items():
            results.add(folder / file, f"{cohort}/{label}/{file}", digest)

    return {
        "families": len(families), "rows": len(rows),
        "statuses": dict(Counter(row["status"] for row in rows)),
        "max_aioi_total_evaluations": max((row.get("total_evaluations") or 0) for row in rows),
        "max_wall_seconds": max(row["wall_seconds"] for row in rows),
        "max_peak_rss_bytes": max(row["peak_rss_bytes"] for row in rows),
        "execution": execution,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not (args.root / "verification-complete.txt").is_file():
        raise ValueError("Wait for both cohorts to complete")
    args.output.mkdir(parents=True, exist_ok=True)
    decoder_path = args.root / "prepared" / "metrics.py"
    spec = importlib.util.spec_from_file_location("heldout_plant_metrics", decoder_path)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    with Archive(args.output / "inputs.zip") as inputs, Archive(args.output / "run-evidence.zip") as results:
        inputs.add(decoder_path, "decoder/metrics.py")
        cohorts = {
            name: verify_cohort(args.root, name, inputs, results, decoder)
            for name in ("grass", "dodder")
        }
    report = {"cohorts": cohorts, "archives": [inputs.summary(), results.summary()]}
    (args.output / "execution-audit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
