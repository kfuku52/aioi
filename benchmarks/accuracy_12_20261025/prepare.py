#!/usr/bin/env python3
"""Prepare immutable standing and fresh all-five accuracy cohorts; run no inference.

Use the development Python environment, with the original checkout's
``.bench-deps/dtlx-python`` and ``.bench-deps/python`` on PYTHONPATH. The result
directory must be new and beneath this checkout's ignored benchmarks/results/.
"""

import argparse
from collections import Counter
import hashlib
import importlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys


ROOT = Path(__file__).resolve().parents[2]
GENERATOR_DIRECTORY = ROOT / "benchmarks/generax"
METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DTL", "aioi_DTLX")
DESIGN = {
    "seed": 2026102519,
    "pure_families": 4,
    "DTLX_families": 8,
    "MSC_controls": 4,
    "DL_controls": 4,
    "eta": [0, .15, .3, .6],
    "sites": [100, 500],
}
INPUT_ROLES = ("species", "mapping", "initial", "alignment", "truth")
COPY_NAMES = {
    "species": "species.nwk", "mapping": "mapping.tsv",
    "initial": "initial.nwk", "alignment": "alignment.fasta", "truth": "truth.nwk",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write_new(path, value):
    # Even a partial setup is retained. A retry must choose another directory.
    with Path(path).open("x") as output:
        json.dump(value, output, indent=2, allow_nan=False)
        output.write("\n")


def inventory(directory, relative_to=None):
    relative_to = directory if relative_to is None else relative_to
    return {
        str(path.relative_to(relative_to)): sha(path)
        for path in sorted(directory.rglob("*")) if path.is_file()
    }


def local_modules():
    sys.path.insert(0, str(GENERATOR_DIRECTORY))
    modules = tuple(importlib.import_module(name) for name in
                    ("fair_compare", "recipient_nni_study", "recipient_nni_fresh"))
    for module in modules:
        require(Path(module.__file__).resolve().parent == GENERATOR_DIRECTORY,
                f"Expected clean-checkout generator module: {module.__name__}")
        require(module.ROOT.resolve() == ROOT, f"Unexpected module ROOT: {module.__name__}")
    require(tuple(modules[0].METHODS) == METHODS, "All-five method contract changed")
    return modules


def suite(source, namespace, epoch, description, manifest="datasets.json"):
    return {
        "schema": "aioi-five-method-suite-1",
        "description": description,
        "sources": [{"directory": str(source.relative_to(ROOT)), "select": "all",
                     "namespace": namespace, "manifest": manifest}],
        "budget_seconds": 60.0,
        "aioi_total_cap": 500000,
        "repetitions": 1,
        "seed": 0,
        "spr_radius": 5,
        "candidate_refinements": 24,
        "methods": list(METHODS),
        "timing_epoch": epoch,
        "budget_interpretation": "Matched wall ceilings; not matched consumed time, CPU or evaluation counts.",
    }


def copy_standing(base, original, fair):
    """Verify frozen source inventories, then copy only the five used input roles."""
    recipe_path = original / "benchmarks/generax/fair_suite.json"
    recipe_digest = sha(recipe_path)
    recipe = read(recipe_path)
    require(len(recipe["sources"]) == 2, "Standing source scope changed")
    source_metadata = []
    for source in recipe["sources"]:
        source_base = (original / source["directory"]).resolve()
        manifest_path = source_base / source.get("manifest", "datasets.json")
        hashes_path = source_base / "input-sha256.json"
        source_metadata.append({
            "recipe_source": source,
            "source_base": str(source_base),
            "manifest_path": str(manifest_path), "manifest_sha256": sha(manifest_path),
            "inventory_path": str(hashes_path), "inventory_sha256": sha(hashes_path),
        })
    # This is the clean fair_compare implementation. Only its input lookup root
    # changes while it validates the original standing manifests and file bytes.
    saved_root = fair.ROOT
    try:
        fair.ROOT = original
        source_rows = fair.datasets(recipe)
    finally:
        fair.ROOT = saved_root
    require(len(source_rows) == 112 and len({d["family"] for d in source_rows}) == 20,
            "Expected standing 112 inputs / 20 families")

    destination = base / "standing"
    destination.mkdir()
    copies, sources = [], []
    for source, metadata in zip(recipe["sources"], source_metadata):
        namespace = source["namespace"]
        require(namespace and ":" not in namespace and Path(namespace).name == namespace,
                "Standing source namespaces must be plain unique names")
        folder = destination / namespace
        folder.mkdir()
        selected = [d for d in source_rows if d["id"].startswith(namespace + ":")]
        require(selected, f"No standing datasets for {namespace}")
        source_inventory = read(metadata["inventory_path"])
        manifest = []
        for data in selected:
            raw_id = data["original_id"]
            require(Path(raw_id).name == raw_id and raw_id not in (".", ".."),
                    f"Unsafe dataset identifier: {raw_id}")
            case = folder / "data" / raw_id
            case.mkdir(parents=True)
            paths = {}
            for role in INPUT_ROLES:
                source_path = Path(data["paths"][role]).resolve()
                source_hash = sha(source_path)
                relative = str(source_path.relative_to(Path(metadata["source_base"])))
                require(source_inventory[relative] == source_hash,
                        f"Source inventory mismatch: {source_path}")
                target = case / COPY_NAMES[role]
                shutil.copyfile(source_path, target)
                require(sha(target) == source_hash and sha(source_path) == source_hash,
                        f"Byte-preserving copy failed: {source_path}")
                paths[role] = target
                copies.append({
                    "dataset": data["id"], "family": data["family"], "role": role,
                    "original_path": str(source_path), "source_relative_path": relative,
                    "source_inventory_path": metadata["inventory_path"],
                    "sha256": source_hash, "copied_path": str(target.relative_to(base)),
                })
            row = {k: v for k, v in data.items()
                   if k not in ("paths", "mapping_link", "original_id")}
            row.update(id=raw_id, family=data["family"][len(namespace) + 1:],
                       directory=str(case), initial=str(paths["initial"]),
                       alignment=str(paths["alignment"]), truth=str(paths["truth"]))
            manifest.append(row)
        write_new(folder / "datasets.json", manifest)
        write_new(folder / "input-sha256.json", inventory(folder / "data", folder))
        sources.append({"directory": str(folder.relative_to(ROOT)), "select": "all",
                        "namespace": namespace, "manifest": "datasets.json"})

    configuration = suite(destination, "standing", "accuracy12-20261025-standing-v1",
                          "Unchanged standing 112 inputs / 20 families; byte-identical copies of the five used input files only; all five methods, no outcome selection.")
    configuration["sources"] = sources
    replay = fair.datasets(configuration)
    expected = {d["id"]: d for d in source_rows}
    require(set(expected) == {d["id"] for d in replay}, "Standing identifier preservation failed")
    for data in replay:
        old = expected[data["id"]]
        for key in ("family", "suite", "sites", "genes", "species", "model", "eta_true", "mapping_link"):
            require(data[key] == old[key], f"Standing metadata changed: {data['id']}/{key}")
        for role in INPUT_ROLES:
            require(sha(data["paths"][role]) == sha(old["paths"][role]),
                    f"Standing input changed: {data['id']}/{role}")
    require(sha(recipe_path) == recipe_digest, "Original standing recipe changed during setup")
    for metadata in source_metadata:
        require(sha(metadata["manifest_path"]) == metadata["manifest_sha256"],
                "Original source manifest changed during setup")
        require(sha(metadata["inventory_path"]) == metadata["inventory_sha256"],
                "Original source inventory changed during setup")
    for record in copies:
        require(sha(record["original_path"]) == record["sha256"],
                f"Original input changed during setup: {record['original_path']}")
    write_new(destination / "copy-provenance.json", {
        "recipe_path": str(recipe_path), "recipe_sha256": recipe_digest,
        "source_manifests": source_metadata, "copies": copies,
        "checked_input_role_instances": len(copies), "inputs": len(replay),
        "families": len({d["family"] for d in replay}),
    })
    write_new(destination / "five-suite.json", configuration)
    return configuration


def setup(result_directory, original_root):
    base, original = Path(result_directory).resolve(), Path(original_root).resolve()
    require(base.is_relative_to(ROOT / "benchmarks/results") and base != ROOT / "benchmarks/results",
            "Choose a new directory beneath the clean checkout's ignored benchmarks/results/")
    require(not base.exists(), "Preserve earlier or partial setup outputs; choose a new result directory")
    require(original != ROOT and (original / "benchmarks/generax/fair_suite.json").is_file(),
            "Original checkout with standing fair_suite.json is required")
    base.mkdir(parents=True)
    # Save design and exact seed schedule before importing or invoking generators.
    write_new(base / "design.json", {
        "schema": "aioi-accuracy12-cohort-design-1", "design": DESIGN,
        "fresh_inputs": 112, "fresh_families": 20,
        "standing_inputs": 112, "standing_families": 20,
        "seed_schedule": {
            "pure_lengths": "seed + family_index + 90000",
            "DTLX_history": "seed + family_index + 50000; continued RNG across metadata-only rejection attempts",
            "sequence_and_X1": "drawseed = seed + accepted_family_number_1_based * 100000 + eta_index * 1000; X1 RNG drawseed; JC RNG drawseed + 123",
            "NJ": "drawseed + sites",
            "MSC_ancestry": "seed + 2000000 + family_index",
            "DL_history": "seed + 3000000 + family_index; continued RNG across metadata-only rejection attempts",
            "DL_sequence": "seed + 4000000 + family_index",
            "DL_NJ": "seed + 5000000 + family_index + sites",
        },
        "admission": "DL/DTLX gene count 6..24 and observed species >=4 only; no inference or accuracy selection. Family is the independent unit; eta/site conditions share a family. MSC has no eta truth.",
        "methods": list(METHODS),
        "budgets": {"wall_ceiling_seconds": 60, "aioi_total_counted_evaluations": 500000,
                    "repetitions": 1, "inference_seed": 0, "spr_radius": 5,
                    "candidate_refinements": 24, "max_rounds": 100, "threads": 1},
        "clean_root": str(ROOT), "original_root": str(original),
        "generator_sha256": {name: sha(GENERATOR_DIRECTORY / name) for name in (
            "recipient_nni_study.py", "recipient_nni_fresh.py", "inside_reuse_study.py",
            "trees.py", "fair_compare.py")},
        "prepare_sha256": sha(__file__),
        "state": "Design recorded before generation; setup-complete.json alone confirms successful preparation.",
    })
    fair, generator, dl_generator = local_modules()
    versions = {name: importlib.metadata.version(name)
                for name in ("numpy", "scipy", "msprime", "DendroPy")}
    write_new(base / "generation-environment.json", {"python": sys.version,
              "executable": sys.executable, "development_package_versions": versions})
    fresh = base / "fresh"
    fresh.mkdir()
    generator.generate(fresh, dict(DESIGN))
    dl_generator.generate_dl(fresh, dict(DESIGN))
    # Preserve the generator's historical default suite, then write this study's
    # explicit one-repetition epoch. No pre-existing study directory is reused.
    (fresh / "five-suite.json").rename(fresh / "generator-default-suite.json")
    write_new(fresh / "input-sha256.json", inventory(fresh / "data", fresh))
    fresh_suite = suite(fresh, "fresh", "accuracy12-20261025-fresh-v1",
                        "Fresh seed2026102519: 112 inputs / 20 independent DL, pure-X1, DTLX and MSC families; frozen metadata-only admission; all five methods, no accuracy selection.",
                        manifest="five-datasets.json")
    fresh_suite.update(fresh_family_seed=DESIGN["seed"],
                       admission="DL/DTLX count6..24 and observed_species>=4 only; eta/sites share family; MSC eta truth undefined.",
                       datasets_manifest="five-datasets.json")
    write_new(fresh / "five-suite.json", fresh_suite)
    fresh_rows = fair.datasets(fresh_suite)
    require(len(fresh_rows) == 112 and len({d["family"] for d in fresh_rows}) == 20,
            "Fresh cohort denominator mismatch")
    require(Counter(d["suite"] for d in fresh_rows) ==
            {"pure-X1": 32, "DTLX": 64, "MSC": 8, "DL": 8}, "Fresh regime denominator mismatch")
    standing_suite = copy_standing(base, original, fair)
    write_new(base / "setup-complete.json", {
        "schema": "aioi-accuracy12-setup-receipt-1", "status": "pass",
        "design_sha256": sha(base / "design.json"),
        "fresh_suite": str(fresh / "five-suite.json"),
        "fresh_suite_sha256": sha(fresh / "five-suite.json"),
        "standing_suite": str(base / "standing/five-suite.json"),
        "standing_suite_sha256": sha(base / "standing/five-suite.json"),
        "fresh_inputs": len(fresh_rows), "fresh_families": 20,
        "standing_inputs": 112, "standing_families": 20,
        "planned_methods": list(METHODS), "planned_slots_per_cohort": 560,
        "timing_epochs": [fresh_suite["timing_epoch"], standing_suite["timing_epoch"]],
        "inference_executed": False,
        "generax_execution_argument": str(original / ".bench-deps/GeneRax-2.1.3/build-optimized/bin/generax"),
        "copy_provenance_sha256": sha(base / "standing/copy-provenance.json"),
        "fresh_inventory_sha256": sha(fresh / "input-sha256.json"),
    })
    return read(base / "setup-complete.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_directory", type=Path)
    parser.add_argument("original_root", type=Path)
    options = parser.parse_args()
    print(json.dumps(setup(options.result_directory, options.original_root), indent=2))


if __name__ == "__main__":
    main()
