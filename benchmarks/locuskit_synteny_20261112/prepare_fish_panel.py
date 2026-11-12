"""Prepare an external teleost copy-assignment panel from frozen inputs."""

import argparse
import gzip
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

from audit_fish_inputs import ASSEMBLIES, OUTGROUP, gff_genes, sha


STANDARD_AMINO_ACIDS = frozenset("ACDEFGHIKLMNPQRSTVWY")
FISH_ID = re.compile(rb"(?:ENSDARG|ENSGACG|ENSORLG|ENSTNIG|ENSLOCG)\d+")
MEMBERS = "output/comparative_atlas.tsv"
FOREST = "data/atlas_74fish/SCORPiOs_corrected_forest_5_complete_tags.nhx"
SPECIES_TREE = "data/atlas_74fish/species_tree.nwk"


def proteins(path):
    """Keep one canonical, unambiguous sequence for each stable gene ID."""
    selected = {}

    def retain(gene, protein, pieces):
        sequence = "".join(pieces).rstrip("*")
        if gene and len(sequence) >= 40 and set(sequence) <= STANDARD_AMINO_ACIDS:
            previous = selected.get(gene)
            if previous is None or (-len(sequence), protein) < (-len(previous[1]), previous[0]):
                selected[gene] = (protein, sequence)

    with gzip.open(path, "rt") as stream:
        gene, protein, pieces = "", "", []
        for line in stream:
            if line.startswith(">"):
                retain(gene, protein, pieces)
                fields = line[1:].split()
                protein = fields[0]
                gene = next(field[5:].partition(".")[0] for field in fields if field.startswith("gene:"))
                pieces = []
            else:
                pieces.append(line.strip())
        retain(gene, protein, pieces)
    return selected


def read_genomes(release, intake):
    loci, sequence, taxon_by_gene = {}, {}, {}
    inputs = {"proteins": {}, "coordinates": {}}
    for taxon, (stem, assembly) in ASSEMBLIES.items():
        fasta = release / f"{stem}.{assembly}.pep.all.fa.gz"
        gff = release / f"{stem}.{assembly}.95.gff3.gz"
        fasta_hash = sha(fasta)
        if fasta_hash != intake["species"][taxon]["protein_sha256"]:
            raise ValueError(f"Protein archive changed for {taxon}")
        inputs["proteins"][taxon], inputs["coordinates"][taxon] = fasta_hash, sha(gff)
        coords = gff_genes(gff)
        data = proteins(fasta)
        for gene, positions in coords.items():
            if len(positions) == 1:
                if gene in taxon_by_gene:
                    raise ValueError(f"Gene ID occurs in multiple assemblies: {gene}")
                (chrom, begin, end, strand), = positions
                loci[gene] = (taxon, assembly, chrom, begin, end, strand)
                taxon_by_gene[gene] = taxon
                if gene in data:
                    sequence[gene] = data[gene]
    return loci, sequence, taxon_by_gene, inputs


def potential_pairs(stream, mapping, sequences, excluded):
    families = defaultdict(dict)
    for raw in stream:
        name, members, chromosome = raw.decode().rstrip("\n").split("\t")
        prefix, copy = name.rsplit("_", 1)
        if copy not in {"A", "B"} or copy in families[prefix]:
            raise ValueError(f"Unexpected or duplicate atlas group {name}")
        genes = sorted(gene for gene in members.split() if gene in sequences
                       and mapping[gene] != OUTGROUP)
        families[prefix][copy] = (chromosome, genes)
    pairs = {}
    for family, copies in families.items():
        if copies.keys() != {"A", "B"}:
            excluded["one_atlas_copy"] += 1
            continue
        chromosome_a, copy_a = copies["A"]
        chromosome_b, copy_b = copies["B"]
        if chromosome_a[:-1] != chromosome_b[:-1] or {chromosome_a[-1], chromosome_b[-1]} != {"a", "b"}:
            excluded["noncomplementary_chromosome"] += 1
            continue
        taxa_a, taxa_b = {mapping[g] for g in copy_a}, {mapping[g] for g in copy_b}
        if min(len(taxa_a), len(taxa_b)) < 2 or len(taxa_a | taxa_b) < 3:
            excluded["insufficient_observed_species"] += 1
            continue
        if len(copy_a) != len(taxa_a) or len(copy_b) != len(taxa_b) or set(copy_a) & set(copy_b):
            excluded["ambiguous_copy_members"] += 1
            continue
        pairs[family] = (chromosome_a, copy_a, chromosome_b, copy_b)
    return pairs


def forest_matches(stream, pairs, mapping, sequences):
    owners = defaultdict(set)
    genes_by_family = {}
    for family, (_, a, _, b) in pairs.items():
        genes = set(a) | set(b)
        genes_by_family[family] = genes
        for gene in genes:
            owners[gene].add(family)
    matches = defaultdict(list)
    for line in stream:
        genes = {m.group().decode() for m in FISH_ID.finditer(line)}
        options = {family for g in genes for family in owners.get(g, ())}
        if not options:
            continue
        # Reject ambiguous associations even when some candidate outgroups lack a protein.
        outgroups = {g for g in genes if mapping.get(g) == OUTGROUP or g.startswith("ENSLOCG")}
        if len(outgroups) != 1:
            continue
        outgroup = next(iter(outgroups))
        if outgroup not in sequences:
            continue
        for family in options:
            if genes_by_family[family] <= genes:
                matches[family].append(outgroup)
    return matches


def select_panel(pairs, matches, excluded):
    result = []
    seen = set()
    order = sorted(pairs, key=lambda family: hashlib.sha256(
        f"fish-synteny-20261113:{family.rsplit('_', 1)[1]}".encode()).hexdigest())
    for family in order:
        if len(matches[family]) != 1:
            excluded["no_unique_outgroup"] += 1
            continue
        outgroup, = matches[family]
        c_a, a, c_b, b = pairs[family]
        genes = {*a, *b, outgroup}
        if genes & seen:
            excluded["overlapping_focal_gene"] += 1
            continue
        if len(result) >= 120:
            excluded["beyond_cohort_size"] += 1
            continue
        seen.update(genes)
        result.append((family, c_a, a, c_b, b, outgroup))
    return result


def prepare(archive, release, expected, output):
    intake = json.loads(expected.read_text())
    if sha(archive) != intake["atlas_sha256"]:
        raise ValueError("Fish atlas archive changed")
    loci, sequences, mapping, input_hashes = read_genomes(release, intake)
    exclusions = Counter()
    with tarfile.open(archive, "r|bz2") as source:
        for member in source:
            if member.name == MEMBERS:
                pairs = potential_pairs(source.extractfile(member), mapping, sequences, exclusions)
            elif member.name == FOREST:
                matches = forest_matches(source.extractfile(member), pairs, mapping, sequences)
            elif member.name == SPECIES_TREE:
                species_tree = source.extractfile(member).read()
    selected = select_panel(pairs, matches, exclusions)
    output.mkdir()
    (output / "species-full.nwk").write_bytes(species_tree)
    references = {}
    with (output / "loci.tsv").open("w") as locus_file, (output / "proteins.faa").open("w") as protein_file:
        locus_file.write("species_id\tassembly_id\tgene_id\tseqid\tstart\tend\tstrand\n")
        for gene, (taxon, assembly, chrom, start, end, strand) in sorted(loci.items()):
            locus_file.write(f"{taxon}\t{assembly}\t{gene}\t{chrom}\t{start}\t{end}\t{strand}\n")
            if gene in sequences:
                protein_file.write(f">{gene}\n{sequences[gene][1]}\n")
    for family, chromosome_a, copy_a, chromosome_b, copy_b, outgroup in selected:
        folder = output / "families" / family
        folder.mkdir(parents=True)
        genes = sorted([*copy_a, *copy_b, outgroup])
        (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(
            f"{gene}\t{mapping[gene]}\n" for gene in genes))
        (folder / "unaligned.faa").write_text("".join(
            f">{gene}\n{sequences[gene][1]}\n" for gene in genes))
        references[family] = {"A": copy_a, "B": copy_b, "outgroup": outgroup,
                              "chromosome_A": chromosome_a, "chromosome_B": chromosome_b}
    (output / "reference.json").write_text(json.dumps(references, indent=2) + "\n")
    output_files = [file for file in output.rglob("*") if file.is_file()]
    audit = {"cohort_size": len(selected), "potential_pairs": len(pairs),
             "unique_gene_family_inputs": len({g for _, _, a, _, b, o in selected for g in [*a, *b, o]}),
             "exclusions": dict(exclusions), "source_sha256": intake["atlas_sha256"],
             "inputs": input_hashes, "outputs": {str(p.relative_to(output)): sha(p) for p in sorted(output_files)}}
    (output / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps({key: value for key, value in audit.items() if key not in {"inputs", "outputs"}}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("intake", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.archive, args.release, args.intake, args.output)


if __name__ == "__main__":
    main()
