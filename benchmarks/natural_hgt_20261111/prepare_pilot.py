"""Prepare the paired natural-HGT inputs and seal the label and input inventory."""

import argparse
import hashlib
import json
import math
import re
import subprocess
from collections import defaultdict
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

from Bio import Phylo
from Bio.SeqIO.FastaIO import SimpleFastaParser


GRASS_NAMES = {
    "Asem": "Alloteropsis_semialata", "Aang": "Alloteropsis_angusta",
    "Acim": "Alloteropsis_cimicina", "Sita": "Setaria_italica", "Sbic": "Sorghum_bicolor",
    "Ttri": "Themeda_triandra", "Imem": "Iseilema_membranaceum", "Imac": "Iseilema_macratherum",
    "Osat": "Oryza_sativa", "Taes": "Triticum_aestivum", "Zmay": "Zea_mays",
    "Etef": "Eragrostis_tef", "Otho": "Oropetium_thomaeum", "Msin": "Miscanthus_sinensis",
}
DODDER_NAMES = {
    "Ccam": "Cuscuta_campestris", "Caus": "Cuscuta_australis", "Inil": "Ipomoea_triloba",
    "Slyc": "Solanum_lycopersicum", "Sind": "Sesamum_indicum", "Dcar": "Daucus_carota",
    "Atha": "Arabidopsis_thaliana", "Ahyp": "Amaranthus_tricolor", "Csat": "Cucumis_sativus",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_fasta(path):
    with path.open() as handle:
        return {name.split()[0]: sequence for name, sequence in SimpleFastaParser(handle)}


def build_species_tree(archive, member, names, outgroup, grass=False):
    with ZipFile(archive) as z:
        # Kew publishes unestimated branch lengths as :NaN. Biopython treats
        # NaN as a tip name. These lengths are discarded for both engines.
        tree = Phylo.read(StringIO(z.read(member).decode().replace(":NaN", ":0")), "newick")
    tips = sorted(tip.name for tip in tree.get_terminals())
    selected = {}
    for short, long in names.items():
        candidates = [tip for tip in tips if tip.endswith("_" + long) or tip == long] if not grass else [
            tip for tip in tips if re.search(r"(?:^|__)" + long + r"(?:__|_|$)", tip)
            or (short == "Aang" and tip == "Alloteropsis_angustareseq__PAC")
        ]
        reference = [tip for tip in candidates if tip == "REF___" + long + "__genome"]
        if reference:
            candidates = reference
        if not candidates:
            raise ValueError(f"No independent species-tree tip for {long}")
        selected[short] = candidates[0]
    tree.root_with_outgroup(outgroup)
    keep = {tip: short for short, tip in selected.items()}
    for tip in tree.get_terminals():
        if tip.name not in keep:
            tree.prune(tip)
        else:
            tip.name = keep[tip.name]
    for node in tree.find_clades():
        node.confidence = None
        node.branch_length = None
        if not node.is_terminal():
            node.name = None
            if len(node.clades) != 2:
                raise ValueError("Species tree is not binary in the registered panel")
    return tree, selected


def grass_cases(path):
    cases = []
    specs = [
        ("A", "12633", ["Ttri"]),
        ("B", "07324", ["Ttri"]),
        ("C", "20548", ["Imem", "Imac", "Ttri", "Sbic", "Zmay", "Msin"]),
    ]
    with ZipFile(path) as z:
        for block, locus, donors in specs:
            gene = "ASEM_AUS1_" + locus
            member = f"Alignments/{gene}.phy"
            rows = [row.split() for row in z.read(member).decode().splitlines()[1:] if row.strip()]
            tips = []
            for name, seq in rows:
                normalized = name.replace("-", "_")
                hits = [short for short, long in GRASS_NAMES.items()
                        if re.search(r"(?:^|_)" + long + r"(?:_|$)", normalized, re.I)]
                if len(hits) != 1:
                    continue
                species = hits[0]
                if species == "Asem" and not re.search(r"(?:_AUS1_|_AUS1RA_)", normalized):
                    continue
                if species == "Ttri" and "_Australia" not in normalized:
                    continue
                seq = seq.upper()
                if len(seq.replace("-", "").replace("N", "")) < 90:
                    continue
                target = species == "Asem" and re.search(rf"_AUS1_{locus}(?:RA)?(?:_|$)", normalized) is not None
                tips.append((name, species, seq, target))
            cases.append((f"grass-{block}", donors, ["Asem"], tips, member))
    return cases


def pick_positive_homologs(diamond, controls, query, target):
    data = subprocess.check_output([str(diamond), "blastp", "--quiet", "--threads", "1", "--query", str(query),
                                    "--db", str(controls / target), "--evalue", "1e-10", "--query-cover", "65",
                                    "--subject-cover", "65", "--max-target-seqs", "5", "--outfmt", "6", "sseqid", "bitscore"],
                                   text=True)
    scores = [(float(score), name) for name, score in (line.split("\t") for line in data.splitlines())]
    return min(scores, key=lambda pair: (-pair[0], pair[1]))[1] if scores else None


def dodder_cases(raw, controls, diamond, work):
    with ZipFile(raw / "dodder-vogel-alignments.zip") as z:
        m = next(name for name in z.namelist() if "/seq_41." in name)
        daucus = dict(SimpleFastaParser(StringIO(z.read(m).decode())))
        m = next(name for name in z.namelist() if "/seq_42." in name)
        other = dict(SimpleFastaParser(StringIO(z.read(m).decode())))
    refs = {name: read_fasta(controls / f"{name}.faa") for name in ("Ccam", "Inil", "Slyc", "Sind", "Dcar", "Atha")}
    daucus_seed = [("Cc021599_t1", "Ccam", daucus["Cc021599_t1"], True),
                   ("Cc021601_t1", "Ccam", other["Cc021601_t1"], True),
                   ("Dcarota", "Dcar", daucus["Dcarota"], False),
                   ("Ahypochondriacus", "Ahyp", daucus["Ahypochondriacus"], False),
                   ("Csativus", "Csat", daucus["Csativus"], False)]
    legacy_map = {
        "Cc015414_t1": "CuCa.doddi.v1a1.Cuca_chr7.g014020.t1",
        "Cc046292_t1": "CuCa.doddi.v1a1.Cuca_chr13.g012320.t1",
    }
    cyp = [(ref, "Ccam", refs["Ccam"][ref], True) for ref in legacy_map.values()]
    sesame = read_fasta(raw / "BAE48234.1.faa")
    australis = read_fasta(raw / "RAL50776.1.faa")
    cyp.extend((name, "Sind", seq, False) for name, seq in sesame.items())
    cyp.extend((name, "Caus", seq, True) for name, seq in australis.items())
    cases = [
        ("dodder-carrot", ["Dcar"], ["Ccam"], daucus_seed, "Vogel Fig. 5c, alignments seq_41 and seq_42"),
        ("dodder-CYP81Q", ["Sind"], ["Ccam", "Caus"], cyp, "Ono Fig. 4 and Cerda orthogroup OG0019910"),
    ]
    for family, _, _, tips, _ in cases:
        query = work / f"{family}.query.faa"
        query.write_text(">query\n" + tips[0][2].replace("-", "").rstrip("*") + "\n")
        for species in refs.keys() - {tip[1] for tip in tips}:
            best = pick_positive_homologs(diamond, controls, query, species)
            if best:
                tips.append((best, species, refs[species][best], False))
    return cases


def remove_empty_columns(rows, datatype):
    missing = {"-", "?", "N"} if datatype == "dna" else {"-", "?", "X"}
    keep = [i for i, column in enumerate(zip(*rows)) if set(column) - missing]
    return ["".join(row[i] for i in keep) for row in rows]


def prepare(family, donor, recipient, tips, provenance, tree, output, mafft, iqtree, aligned, datatype):
    panel = {tip[1] for tip in tips}
    if len(panel) < 4 or not set(recipient) <= panel or (donor and not set(donor) & panel):
        raise ValueError(f"Inadequate donor/recipient or outgroup sampling for {family}: {sorted(panel)}")
    folder = output / family
    folder.mkdir()
    ordered = sorted(tips, key=lambda row: (row[1], row[0]))
    names = [f"g{i:04d}" for i in range(len(ordered))]
    mapping = dict(zip(names, (row[1] for row in ordered)))
    sequences = [row[2].upper().rstrip("*").replace("*", "-") for row in ordered]
    model = "GTR+G4" if datatype == "dna" else "LG+G4"
    if not aligned:
        unaligned = folder / "unaligned.fasta"
        unaligned.write_text("".join(f">{name}\n{seq.replace('-', '')}\n" for name, seq in zip(names, sequences)))
        aligned_text = subprocess.check_output([str(mafft), "--quiet", "--thread", "1", "--auto", str(unaligned)], text=True)
        by_name = dict(SimpleFastaParser(StringIO(aligned_text)))
        sequences = [by_name[name].upper() for name in names]
    sequences = remove_empty_columns(sequences, datatype)
    alignment = folder / "alignment.fasta"
    alignment.write_text("".join(f">{name}\n{seq}\n" for name, seq in zip(names, sequences)))
    (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in mapping.items()))
    (folder / "mapping.json").write_text(json.dumps(mapping) + "\n")
    # Retain the same reference topology in all six programs, restricted to the
    # observed species of the family before inference or label matching.
    import copy
    species_tree = copy.deepcopy(tree)
    for tip in species_tree.get_terminals():
        if tip.name not in panel:
            species_tree.prune(tip)
    species_path = folder / "species.nwk"
    Phylo.write(species_tree, species_path, "newick", plain=True)
    with (folder / "iqtree.log.stdout").open("w") as log:
        subprocess.run([str(iqtree), "-s", str(alignment), "-m", model, "-T", "1", "--seed", "1",
                        "--prefix", str(folder / "seed")], stdout=log, stderr=subprocess.STDOUT, check=True)
    initial = Phylo.read(folder / "seed.treefile", "newick")
    if {tip.name for tip in initial.get_terminals()} != set(names):
        raise ValueError(f"IQ-TREE changed leaf inventory for {family}")
    initial.root_at_midpoint()
    # A zero midpoint child can be serialized on an exact internal midpoint.
    for edge in initial.find_clades():
        if edge is not initial.root:
            edge.branch_length = max(edge.branch_length, 1e-8)
    Phylo.write(initial, folder / "initial.nwk", "newick", format_branch_length="%1.12f")
    return {"family": family, "model": model, "datatype": datatype, "source": provenance,
            "donor_species": sorted(set(donor) & panel), "recipient_species": sorted(recipient),
            "recipient_genes": [g for g, row in zip(names, ordered) if row[3]],
            "source_gene_names": dict(zip(names, (row[0] for row in ordered))),
            "taxa": sorted(panel), "leaves": len(names), "sites": len(sequences[0]),
            "inputs": {name: sha(folder / name) for name in ("alignment.fasta", "mapping.tsv", "mapping.json", "species.nwk", "initial.nwk")}}


def select_controls(rows, sizes, lengths, limit, pos):
    candidates = set(rows)
    selected = []
    targets = sizes * math.ceil(limit / len(sizes))
    for target in targets[:limit]:
        if not candidates:
            break
        choice = min(candidates, key=lambda name: (abs(math.log(lengths[name] / target)), name))
        selected.append(choice)
        chromosome, coordinate = rows[choice]["position"]
        candidates = {name for name in candidates - {choice} if rows[name]["position"][0] != chromosome
                      or abs(rows[name]["position"][1] - coordinate) >= pos}
    return selected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cohort", choices=["grass", "dodder"])
    p.add_argument("raw", type=Path)
    p.add_argument("controls", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--grass-archive", type=Path)
    p.add_argument("--iqtree", required=True, type=Path)
    p.add_argument("--mafft", required=True, type=Path)
    p.add_argument("--diamond", required=True, type=Path)
    args = p.parse_args()
    raw, output, controls = args.raw.resolve(), args.output.resolve(), args.controls.resolve()
    output.mkdir(parents=True, exist_ok=False)
    rows = json.loads((controls / "syntenic.json").read_text())
    grass = args.cohort == "grass"
    if grass:
        tree, selected_tips = build_species_tree(raw / "astralpro_trees.zip",
            "astralpro_trees/trees_Ang353_grasses_dataset1_main_gtrcat.astralpro", GRASS_NAMES,
            "Streptochaeta_spicata_Str__HM", grass=True)
        cases = grass_cases(args.grass_archive)
        for row in rows.values():
            row["position"] = row["positions"]["Asem"][:2]
        negative = {gene: [(gene + "_" + species, species, seq, False)
                          for species, seq in row["alignment"].items()] for gene, row in rows.items()}
    else:
        tree, selected_tips = build_species_tree(raw / "Kew-trees.zip", "Trees/2_global_tree.tre", DODDER_NAMES,
            "Nymphaeales_Nymphaeaceae_Nymphaea_tetragona")
        cases = dodder_cases(raw, controls, args.diamond, output)
        refs = {name: read_fasta(controls / f"{name}.faa") for name in next(iter(rows.values()))["members"]}
        negative = {gene: [(id_, species, refs[species][id_], False)
                          for species, id_ in row["members"].items()] for gene, row in rows.items()}
    Phylo.write(tree, output / "reference_panel.nwk", "newick", plain=True)
    datatype = "dna" if grass else "aa"
    dataset = [prepare(*case, tree, output, args.mafft, args.iqtree, grass, datatype) for case in cases]
    sizes = [item["sites"] for item in dataset]
    lengths = {gene: sorted(len(row[2].replace("-", "")) for row in tips)[len(tips)//2]
               for gene, tips in negative.items()}
    for i, gene in enumerate(select_controls(rows, sizes, lengths, 24, 1_000_000 if grass else 30), 1):
        item = prepare(f"{args.cohort}-vertical-{i:02d}", [], [], negative[gene], gene,
                       tree, output, args.mafft, args.iqtree, grass, datatype)
        item["vertical_evidence"] = {k: v for k, v in rows[gene].items() if k != "alignment"}
        dataset.append(item)
    (output / "manifest.json").write_text(json.dumps({"cohort": args.cohort,
        "source_tips": selected_tips, "families": dataset}, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
