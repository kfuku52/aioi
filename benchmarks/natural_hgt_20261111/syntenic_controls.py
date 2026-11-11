"""Find positional ortholog controls without using any inferred gene trees."""

import argparse
import gzip
import json
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from Bio.SeqIO.FastaIO import SimpleFastaParser


def gff_index(lines):
    genes, parents, proteins = {}, {}, {}
    for line in lines:
        if line.startswith("##FASTA"):
            break
        if line.startswith("#") or not line.strip():
            continue
        chromosome, _, kind, start, _, _, _, _, raw = line.rstrip().split("\t")
        attrs = dict(token.split("=", 1) for token in raw.split(";") if "=" in token)
        if kind in {"gene", "pseudogene"} and "ID" in attrs:
            genes[attrs["ID"]] = (chromosome, int(start))
        elif kind in {"mRNA", "transcript"} and "ID" in attrs and "Parent" in attrs:
            parents[attrs["ID"]] = attrs["Parent"]
        elif kind == "CDS" and "protein_id" in attrs and "Parent" in attrs:
            proteins[attrs["protein_id"]] = attrs["Parent"]
    return genes, {p: parents.get(t, t) for p, t in proteins.items()} | parents


def representatives(fasta, gff, prefix):
    genes, parent = gff_index(gff)
    fasta_by_gene = {}
    for title, sequence in SimpleFastaParser(fasta):
        protein = title.split()[0]
        gene = parent.get(protein)
        sequence = sequence.upper().rstrip("*")
        if gene in genes and sequence and set(sequence) <= set("ARNDCQEGHILKMFPSTWYVBZXJUO"):
            rank = (-len(sequence), protein)
            if gene not in fasta_by_gene or rank < fasta_by_gene[gene][0]:
                fasta_by_gene[gene] = (rank, sequence)
    # Rank all protein-coding loci on the chromosome, including loci with no
    # cross-species homolog. The local window is not a window over hits alone.
    positions = defaultdict(list)
    for gene in fasta_by_gene:
        chromosome, start = genes[gene]
        positions[chromosome].append((start, gene))
    rank = {}
    for chromosome, items in positions.items():
        for index, (_, gene) in enumerate(sorted(items)):
            rank[gene] = (chromosome, index)
    with prefix.with_suffix(".faa").open("w") as out:
        for gene, ((_, protein), sequence) in sorted(fasta_by_gene.items()):
            out.write(f">{protein}\n{sequence}\n")
    return {protein: rank[gene] for gene, ((_, protein), _) in fasta_by_gene.items()}


def load_species(name, source, output):
    if name == "Ccam":
        with (source / "Ccam.faa").open() as fasta, gzip.open(source / "Ccam-genes.gff.gz", "rt") as gff:
            return representatives(fasta, gff, output / name)
    import io
    with ZipFile(source / f"{name}.zip") as archive:
        fasta, gff = (next(member for member in archive.namelist() if member.endswith(suffix))
                      for suffix in ("/protein.faa", "/genomic.gff"))
        with io.TextIOWrapper(archive.open(fasta)) as proteins, io.TextIOWrapper(archive.open(gff)) as features:
            return representatives(proteins, features, output / name)


def diamond_top(diamond, output, query, subject):
    hit_file = output / f"{query}-{subject}.hits"
    subprocess.run([str(diamond), "blastp", "--quiet", "--threads", "1", "--query", str(output / f"{query}.faa"),
                    "--db", str(output / subject), "--out", str(hit_file), "--max-target-seqs", "5", "--evalue", "1e-10",
                    "--query-cover", "70", "--subject-cover", "70", "--outfmt", "6", "qseqid", "sseqid", "bitscore"], check=True)
    hits = {}
    with hit_file.open() as stream:
        for line in stream:
            source, target, score = line.rstrip().split("\t")
            score = float(score)
            if source not in hits or score > hits[source][0]:
                hits[source] = (score, target)
            elif score == hits[source][0]:
                hits[source] = (score, None)
    return {source: target for source, (_, target) in hits.items() if target is not None}


def local_synteny(first, second, links):
    by_position = {position: gene for gene, position in first.items()}
    result = {}
    for gene, homolog in links.items():
        chrom_a, index_a = first[gene]
        chrom_b, index_b = second[homolog]
        sides = defaultdict(list)
        for offset in range(-10, 11):
            if offset == 0:
                continue
            neighbor = by_position.get((chrom_a, index_a + offset))
            other = links.get(neighbor)
            if other is None:
                continue
            other_chrom, other_index = second[other]
            distance = other_index - index_b
            if other_chrom == chrom_b and 0 < abs(distance) <= 10:
                sides[(offset > 0, distance > 0)].append([neighbor, other, offset, distance])
        for forward in (True, False):
            left, right = sides[(False, not forward)], sides[(True, forward)]
            if left and right:
                result[gene] = [min(left, key=lambda row: abs(row[2])), min(right, key=lambda row: row[2])]
                break
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--diamond", required=True, type=Path)
    p.add_argument("--species", required=True, nargs="+")
    p.add_argument("--require-synteny", required=True, nargs="+")
    args = p.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    reference, *targets = args.species
    if not set(args.require_synteny) <= set(targets):
        raise ValueError("Synteny species must be among the reference's target species")
    positions = {species: load_species(species, source, output) for species in args.species}
    for species in args.species:
        if not positions[species]:
            raise ValueError(f"No proteins mapped to genomic gene coordinates for {species}")
        subprocess.run([str(args.diamond), "makedb", "--quiet", "--in", str(output / f"{species}.faa"),
                        "--db", str(output / species)], check=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {(a, b): pool.submit(diamond_top, args.diamond, output, a, b)
                 for target in targets for a, b in ((reference, target), (target, reference))}
    links = {}
    anchors = {}
    for target in targets:
        forward, reverse = (tasks[pair].result() for pair in ((reference, target), (target, reference)))
        links[target] = {gene: homolog for gene, homolog in forward.items() if reverse.get(homolog) == gene}
        anchors[target] = local_synteny(positions[reference], positions[target], links[target])
    eligible = set(positions[reference]).intersection(*(links[target] for target in targets),
                                                       *(anchors[target] for target in args.require_synteny))
    rows = {gene: {"members": {reference: gene, **{target: links[target][gene] for target in targets}},
                   "position": positions[reference][gene],
                   "anchors": {target: anchors[target][gene] for target in targets if gene in anchors[target]}}
            for gene in sorted(eligible)}
    (output / "syntenic.json").write_text(json.dumps(rows, sort_keys=True) + "\n")
    print(json.dumps({"representatives": {name: len(value) for name, value in positions.items()},
                      "syntenic_pairs": {name: len(value) for name, value in anchors.items()},
                      "controls_eligible": len(rows)}))


if __name__ == "__main__":
    main()
