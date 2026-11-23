"""Prepare registered starting trees for an existing asymmetric AliSim family."""

import argparse
import gc
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import dendropy
from dendropy.calculate import treecompare

from asymmetric_control import write_trees


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_panel(suite_path, inputs, output):
    panel = json.loads(suite_path.read_text())
    family = json.loads((suite_path.parent / panel["base_suite"]).read_text())
    datatypes = tuple(family["panels"])
    if not datatypes or any(datatype not in ("dna", "aa") for datatype in datatypes):
        raise ValueError("Asymmetric start panels require DNA or protein data")
    shared_names = ("truth.nwk", "species.nwk", "mapping.tsv")
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "panel"
        shared = stage / "shared"
        shared.mkdir(parents=True)
        for datatype in datatypes:
            expected = family["panels"][datatype]["sha256"]
            for name in (*shared_names, "alignment.fa"):
                source = inputs / datatype / name
                if digest(source) != expected[name]:
                    raise ValueError(f"Input hash mismatch for {datatype}/{name}")
                destination = shared / (f"{datatype}.fa" if name == "alignment.fa" else name)
                if destination.exists():
                    if digest(destination) != expected[name]:
                        raise ValueError(f"Inconsistent shared {name} across panels")
                else:
                    shutil.copyfile(source, destination)
                    if digest(destination) != expected[name]:
                        raise ValueError(f"Shared copy hash mismatch for {datatype}/{name}")

        truth = dendropy.Tree.get(path=str(shared / "truth.nwk"), schema="newick", rooting="force-unrooted")
        for variant in panel["starts"]:
            intervals = variant["cut_size_intervals"]
            target = stage / str(len(intervals))
            target.mkdir()
            spec = dict(family, perturbation_seed=panel["perturbation_seed"],
                        cut_size_intervals=intervals)
            labels = write_trees(target, spec)
            if len(labels) != family["tips"] or digest(target / "gene.nwk") != variant["gene_tree_sha256"]:
                raise ValueError(f"Unexpected starting tree for {len(intervals)} displacements")
            for name in shared_names:
                if digest(target / name) != digest(shared / name):
                    raise ValueError(f"Reconstructed family differs at {name}")
                (target / name).unlink()

            start = dendropy.Tree.get(path=str(target / "gene.nwk"), schema="newick",
                                      rooting="force-unrooted", taxon_namespace=truth.taxon_namespace)
            if treecompare.symmetric_difference(start, truth) != variant["starting_unrooted_rf"]:
                raise ValueError(f"Unexpected RF for {len(intervals)} displacements")
            del start
            gc.collect()
            for datatype in datatypes:
                directory = target / datatype
                directory.mkdir()
                (directory / "gene.nwk").symlink_to("../gene.nwk")
                for name in shared_names:
                    (directory / name).symlink_to(Path("../../shared") / name)
                (directory / "alignment.fa").symlink_to(Path("../../shared") / f"{datatype}.fa")

        # Claim the destination exclusively after every input and variant has passed.
        output.mkdir()
        try:
            stage.replace(output)
        except OSError:
            output.rmdir()
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path, help="Previously generated family directory")
    parser.add_argument("--directory", required=True, type=Path, help="New output directory")
    parser.add_argument("--suite", type=Path, default=Path(__file__).with_name("asymmetric_start_panel.json"))
    args = parser.parse_args()
    prepare_panel(args.suite, args.inputs, args.directory)
