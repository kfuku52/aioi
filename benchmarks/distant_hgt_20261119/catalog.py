"""Export a human-readable evidence registry next to the frozen inputs."""

import csv
import json
import sys
from pathlib import Path
from zipfile import ZipFile


def export(out):
    with ZipFile(out / "inputs.zip") as z:
        manifest = json.loads(z.read("manifest.json"))
        screen = json.loads(z.read("whitefly-inventory.json"))
        oro = json.loads(z.read("oro-inventory.json"))
    accession = {
        "oro-4067": "PhAeBC5_9762.1",
        "oro-806": "PhAeBC5_4239.1",
        "oro-2270": "StHeBC3_2868.1",
    }
    evidence = {
        "oro-4067": "Yang Fig. 3, independent intron tree and genomic structure",
        "oro-806": "Yang SI Fig. S7A, independently resolved intron tree",
        "oro-2270": "Yang SI Fig. S7B, independently resolved intron tree",
    }
    with (out / "positive-evidence.tsv").open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "case",
                "accepted",
                "label_resolution",
                "donor_lineage",
                "recipient",
                "evidence",
                "replicated_assemblies",
                "flanks",
                "scaffold_component",
                "source",
            ]
        )
        for k, v in sorted(screen.items()):
            reason = v["reason"]
            if v.get("retained"):
                reason = "published internal plant placement, recipient genomic integration and restricted animal distribution"
            elif v["reason"] == "eligible":
                reason = "merged with scaffold component representative"
            w.writerow(
                [
                    k,
                    int(v.get("retained", False)),
                    "kingdom to recipient lineage",
                    "plant lineage",
                    "Bemisia tabaci",
                    reason,
                    ",".join(v["assemblies"]),
                    ",".join(v["animal_flanks"]),
                    ",".join(v.get("component", [])),
                    "10.1093/gbe/evac141",
                ]
            )
        for og in oro:
            if "oro-" + og not in accession:
                w.writerow(
                    [
                        "oro-" + og,
                        0,
                        "",
                        "",
                        "",
                        "outside the three independently resolved intron phylogenies",
                        "",
                        "",
                        "",
                        "10.1073/pnas.1608765113",
                    ]
                )
        for c in manifest:
            f = c["family"]
            if f not in accession:
                continue
            source_names = {c["source_gene_names"][g] for g in c["recipient_genes"]}
            assert len(source_names) == 1 and next(iter(source_names)).endswith(
                accession[f]
            )
            w.writerow(
                [
                    f,
                    1,
                    "named donor lineage to recipient copy",
                    ",".join(c["donor_species"]),
                    ",".join(c["recipient_species"]) + "/" + accession[f],
                    evidence[f],
                    "",
                    "",
                    "",
                    "10.1073/pnas.1608765113",
                ]
            )


if __name__ == "__main__":
    export(Path(sys.argv[1]))
