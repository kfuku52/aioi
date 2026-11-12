"""Audit release-95 IDs against the fish atlas without scoring a prediction."""

import argparse
import bz2
import gzip
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path


ASSEMBLIES = {
    "Danio.rerio": ("Danio_rerio", "GRCz11"),
    "Gasterosteus.aculeatus": ("Gasterosteus_aculeatus", "BROADS1"),
    "Oryzias.latipes": ("Oryzias_latipes", "ASM223467v1"),
    "Tetraodon.nigroviridis": ("Tetraodon_nigroviridis", "TETRAODON8"),
    "Lepisosteus.oculatus": ("Lepisosteus_oculatus", "LepOcu1"),
}
OUTGROUP = "Lepisosteus.oculatus"


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fasta_genes(path, assembly):
    gene_count = Counter()
    proteins = set()
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if not line.startswith(">"):
                continue
            fields = line[1:].split()
            protein = fields[0]
            gene = next((field[5:] for field in fields[1:] if field.startswith("gene:")), "")
            if protein in proteins or not gene or fields[2].split(":")[1] != assembly:
                raise ValueError(f"Unusable Ensembl FASTA header: {path} {protein}")
            proteins.add(protein)
            gene_count[gene.partition(".")[0]] += 1
    return gene_count


def atlas_genes(stream):
    genes = defaultdict(set)
    loci = bz2.decompress(stream.read()).decode("utf-8")
    for line in loci.splitlines():
        chrom, start, end, strand, names = line.split("\t")
        for gene in names.split():
            genes[gene].add((chrom, int(start), int(end), int(strand)))
    return genes


def gff_genes(path):
    genes = defaultdict(set)
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith("##FASTA"):
                break
            if line.startswith("#"):
                continue
            chrom, _, feature, start, end, _, strand, _, attrs = line.rstrip("\n").split("\t")
            if feature == "gene":
                match = re.search(r"(?:^|;)ID=gene:([^;]+)", attrs)
                if match:
                    genes[match[1]].add((chrom, int(start), int(end), strand))
    return genes


def audit(archive, release):
    coordinate_files = {f"data/atlas_74fish/genes/genes.{taxon}.list.bz2": taxon
                        for taxon in ASSEMBLIES if taxon != OUTGROUP}
    atlas = {}
    with tarfile.open(archive, "r|bz2") as source:
        for member in source:
            if member.name in coordinate_files:
                stream = source.extractfile(member)
                if stream is None:
                    raise ValueError(f"Missing atlas member: {member.name}")
                atlas[coordinate_files[member.name]] = atlas_genes(stream)
    if len(atlas) != len(coordinate_files):
        raise ValueError("Missing teleost locus inventories")
    gff = release / "Lepisosteus_oculatus.LepOcu1.95.gff3.gz"
    atlas[OUTGROUP] = gff_genes(gff)
    records = {}
    for taxon, (stem, assembly) in ASSEMBLIES.items():
        fasta = release / f"{stem}.{assembly}.pep.all.fa.gz"
        inventory = fasta_genes(fasta, assembly)
        unique = {g for g, loci in atlas[taxon].items() if len(loci) == 1}
        joined = unique & inventory.keys()
        records[taxon] = {
            "assembly": assembly, "protein_filename": fasta.name, "protein_sha256": sha(fasta),
            "protein_records": sum(inventory.values()), "protein_gene_ids": len(inventory),
            "protein_genes_multiple_isoforms": sum(n > 1 for n in inventory.values()),
            "coordinate_gene_ids": len(atlas[taxon]), "coordinate_genes_multiple_loci": len(atlas[taxon]) - len(unique),
            "unique_coordinate_and_protein": len(joined), "protein_without_unique_coordinate": len(inventory) - len(joined),
        }
    return {"atlas_sha256": sha(archive), "outgroup_gff_sha256": sha(gff), "species": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    text = json.dumps(audit(args.archive, args.release), indent=2) + "\n"
    args.output.write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
