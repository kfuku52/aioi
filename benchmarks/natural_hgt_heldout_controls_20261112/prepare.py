"""Seal vertical controls before inspecting any inference outputs."""
import argparse
from collections import defaultdict
import csv
import gzip
from io import StringIO
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

from Bio import Phylo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from prepare_pilot import prepare, read_fasta, sha
from syntenic_controls import gff_index


def locus(label):
    return label.rsplit(".t", 1)[0]


def cerda_groups(path):
    prefix = "Cuscuta_campestris_Cerda_"
    result = defaultdict(set)
    with path.open() as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            for gene in row["Cuscuta_campestris_Cerda.prot"].split(","):
                gene = gene.strip()
                if gene.startswith(prefix):
                    result[locus(gene.removeprefix(prefix))].add(row["Orthogroup"])
    return result


def cerda_positions(source, refs):
    with gzip.open(source / "Ccam-genes.gff.gz", "rt") as lines:
        genes, parents = gff_index(lines)
    by_chr = defaultdict(list)
    for label in refs:
        chrom, start = genes[parents[label]]
        by_chr[chrom].append((start, parents[label], locus(label)))
    return {
        gene: (chrom, index)
        for chrom, locations in by_chr.items()
        for index, (_, _, gene) in enumerate(sorted(locations))
    }


def holdout(cohort, source, control_dir, previous):
    rows = json.loads((control_dir / "syntenic.json").read_text())
    grass = cohort == "grass"
    spacing = 1_000_000 if grass else 30
    excluded_positions = [
        family["vertical_evidence"]["position"] for family in previous if not family["recipient_species"]
    ]
    used_names = {family["source"] for family in previous if not family["recipient_species"]}
    groups = defaultdict(set)
    used_groups = set()
    if grass:
        for row in rows.values():
            row["position"] = row["positions"]["Asem"][:2]
        tips = {
            name: [(name + "_" + species, species, seq, False) for species, seq in row["alignment"].items()]
            for name, row in rows.items()
        }
    else:
        refs = {
            species: read_fasta(control_dir / f"{species}.faa")
            for species in next(iter(rows.values()))["members"]
        }
        groups = cerda_groups(source / "Cerda_orthogroups.tsv")
        positions = cerda_positions(source, refs["Ccam"])
        if any(tuple(row["position"]) != positions[locus(name)] for name, row in rows.items()):
            raise ValueError("Cerda rank does not reproduce the sealed synteny screen")
        positive_loci = {
            "CuCa.doddi.v1a1.Cuca_chr12.g004860", "CuCa.doddi.v1a1.Cuca_chr12.g004880",
            "CuCa.doddi.v1a1.Cuca_chr13.g012320", "CuCa.doddi.v1a1.Cuca_chr7.g014020",
        }
        excluded_positions += [positions[name] for name in positive_loci]
        used_groups = {"OG0019910"} | set().union(*(groups[locus(name)] for name in used_names | positive_loci))
        tips = {
            name: [(member, species, refs[species][member], False) for species, member in row["members"].items()]
            for name, row in rows.items()
        }

    def separate(name, positions):
        chrom, coordinate = rows[name]["position"]
        return all(chrom != other or abs(coordinate - offset) >= spacing for other, offset in positions)

    remaining = {
        name for name in rows if name not in used_names and separate(name, excluded_positions)
        and (grass or (len(groups[locus(name)]) == 1 and groups[locus(name)].isdisjoint(used_groups)))
    }
    lengths = {
        name: sorted(len(tip[2].replace("-", "")) for tip in tips[name])[len(tips[name]) // 2]
        for name in remaining
    }
    sizes = sorted(family["sites"] for family in previous if family["recipient_species"])
    result = []
    while remaining and len(result) < 100:
        size = sizes[len(result) % len(sizes)]
        name = min(remaining, key=lambda x: (abs(math.log(lengths[x] / size)), x))
        result.append((name, {key: value for key, value in rows[name].items() if key != "alignment"},
                       tips[name], sorted(groups[locus(name)])))
        remaining = {
            other for other in remaining - {name}
            if separate(other, [rows[name]["position"]])
            and (grass or groups[locus(other)].isdisjoint(groups[locus(name)]))
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mafft", type=Path, required=True)
    parser.add_argument("--iqtree", type=Path, required=True)
    parser.add_argument("--selection-only", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.pilot) as pilot:
        decoder = args.output / "metrics.py"
        decoder.write_bytes(pilot.read("decoder/metrics.py"))
        for cohort, control in (("grass", "grass-controls"), ("dodder", "dodder-controls-v2")):
            control_dir = args.source / control
            previous = json.loads(pilot.read(f"{cohort}/manifest.json"))
            tree = Phylo.read(StringIO(pilot.read(f"{cohort}/reference_panel.nwk").decode()), "newick")
            selected = holdout(cohort, args.source / "assembly", control_dir, previous["families"])
            selection = [{"source": name, "vertical_evidence": evidence, "orthogroups": orthogroups}
                         for name, evidence, _, orthogroups in selected]
            inputs = sorted(control_dir.glob("*.faa")) if cohort == "dodder" else []
            if cohort == "dodder":
                inputs += [args.source / "assembly" / name
                           for name in ("Cerda_orthogroups.tsv", "Ccam-genes.gff.gz")]
            record = dict(cohort=cohort, count=len(selection), selection=selection,
                          sources_sha256={path.name: sha(path) for path in [control_dir / "syntenic.json", *inputs]},
                          pilot_sha256=sha(args.pilot), iqtree_sha256=sha(args.iqtree), mafft_sha256=sha(args.mafft))
            (args.output / f"{cohort}-selection.json").write_text(json.dumps(record, indent=2) + "\n")
            print(cohort, len(selection), flush=True)
            if args.selection_only:
                continue
            output = args.output / cohort
            output.mkdir()
            dataset = []
            for number, (name, evidence, tips, orthogroups) in enumerate(selected, 1):
                grass = cohort == "grass"
                item = prepare(f"{cohort}-heldout-{number:03d}", [], [], tips, name, tree, output,
                               args.mafft, args.iqtree, grass, "dna" if grass else "aa")
                item.update(vertical_evidence=evidence, orthogroups=orthogroups)
                dataset.append(item)
            (output / "manifest.json").write_text(json.dumps({
                "cohort": cohort, "families": dataset,
            }, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
