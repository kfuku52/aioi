"""Find full reference ORFs in the published S288C-relative tandem DUP catalog."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import tarfile

from audit_yeast_sv import PUBLISHED_MD5, digest


REFERENCE_PREFIX = "S288C_reference_genome_R64-3-1_20210421/"
REFERENCE_GENES = REFERENCE_PREFIX + "saccharomyces_cerevisiae_R64-3-1_20210421.gff.gz"
REFERENCE_FASTA = REFERENCE_PREFIX + "S288C_reference_sequence_R64-3-1_20210421.fsa.gz"
NUCLEAR_CHROMOSOMES = dict(zip(
    (f"chr{name}" for name in "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI".split()),
    (f"chromosome{number}" for number in range(1, 17)),
    strict=True,
))


def fasta_records(stream):
    name, lines = None, []
    for line in stream:
        if line.startswith(">"):
            if name is not None:
                yield name, "".join(lines).upper()
            name, lines = line[1:].strip(), []
        else:
            lines.append(line.strip())
    if name is not None:
        yield name, "".join(lines).upper()


def load_reference(path):
    genes = defaultdict(list)
    with tarfile.open(path, "r:gz") as archive:
        with gzip.open(archive.extractfile(REFERENCE_FASTA), "rt") as stream:
            sequences = {}
            for header, sequence in fasta_records(stream):
                if match := re.search(r"\[chromosome=([IVX]+)\]", header):
                    sequences[NUCLEAR_CHROMOSOMES[f"chr{match[1]}"]] = sequence
        with gzip.open(archive.extractfile(REFERENCE_GENES), "rt") as stream:
            for line in stream:
                if line.startswith("##FASTA"):
                    break
                if line.startswith("#"):
                    continue
                chrom, _, feature, start, end, _, _, _, tags = line.rstrip("\n").split("\t")
                if chrom not in NUCLEAR_CHROMOSOMES or feature != "gene":
                    continue
                attrs = dict(tag.split("=", 1) for tag in tags.split(";"))
                if attrs.get("orf_classification") in {"Verified", "Uncharacterized", "Dubious"}:
                    genes[NUCLEAR_CHROMOSOMES[chrom]].append(
                        (int(start), int(end), attrs["ID"], attrs["orf_classification"]))
    if sequences.keys() != set(NUCLEAR_CHROMOSOMES.values()) or genes.keys() != sequences.keys():
        raise ValueError("Unexpected nuclear chromosome inventory")
    return sequences, genes


def interval_orfs(orfs, start, end):
    overlapping = [orf for orf in orfs if start <= orf[1] and orf[0] <= end]
    complete = [orf for orf in overlapping if start < orf[0] and orf[1] < end]
    return overlapping, complete


def audit_calls(archive, sequences, genes):
    with gzip.open(archive.extractfile("SVcalls/SV.1087Samples.DuplicationSequences.fasta.gz"), "rt") as stream:
        published = {header.split()[0]: sequence for header, sequence in fasta_records(stream)}
    rows = []
    with gzip.open(archive.extractfile("SVcalls/SV.1087Samples.vcf.gz"), "rt") as stream:
        for line in stream:
            if line.startswith("#"):
                continue
            chrom, start, variant, ref, alt, _, _, tags, _ = line.split("\t", 9)[:9]
            info = dict(tag.split("=", 1) for tag in tags.split(";") if "=" in tag)
            if info["SVTYPE"] != "DUP":
                continue
            start, end = int(start), int(info["END"])
            if not 1 <= start <= end <= len(sequences[chrom]) or alt != "<DUP>":
                raise ValueError(f"Invalid DUP coordinates or ALT: {variant}")
            overlap, complete = interval_orfs(genes[chrom], start, end)
            reference = sequences[chrom][start - 1:end]
            rows.append({
                "variant": variant, "chromosome": chrom, "start": start, "end": end,
                "query_interval": [info["qCHR"], int(info["qSTART"]), int(info["qEND"])],
                "published_sequence_matches_reference": published.get(variant) == reference,
                "vcf_ref_matches_reference": ref.upper() == reference,
                "overlapping_orfs": [orf[2] for orf in overlap],
                "strict_full_orfs": {orf[2]: orf[3] for orf in complete},
            })
    if len(rows) != 1018 or {row["variant"] for row in rows} != published.keys():
        raise ValueError("Published DUP FASTA and VCF inventories differ")
    return rows


def summarize(rows, accepted):
    qualified = []
    loci = Counter()
    for row in rows:
        retained = [locus for locus, status in row["strict_full_orfs"].items() if status in accepted]
        if retained and row["published_sequence_matches_reference"]:
            loci.update(retained)
            qualified.append((row["chromosome"], row["start"], row["end"], len(retained)))

    components = []
    for chrom, start, end, count in sorted(qualified):
        if components and components[-1][0] == chrom and start <= components[-1][2]:
            prev_chrom, prev_start, prev_end, variants = components[-1]
            components[-1] = (prev_chrom, prev_start, max(end, prev_end), variants + 1)
        else:
            components.append((chrom, start, end, 1))
    last_end = defaultdict(int)
    maximum_nonoverlapping = 0
    for chrom, start, end, _ in sorted(qualified, key=lambda item: (item[0], item[2], item[1])):
        if start > last_end[chrom]:
            last_end[chrom] = end
            maximum_nonoverlapping += 1
    return {
        "full_orf_calls": len(qualified),
        "one_full_orf_calls": sum(count == 1 for _, _, _, count in qualified),
        "multiple_full_orf_calls": sum(count > 1 for _, _, _, count in qualified),
        "distinct_full_orfs": len(loci),
        "orfs_in_multiple_calls": sum(count > 1 for count in loci.values()),
        "disjoint_components": len(components),
        "components_with_multiple_calls": sum(count > 1 for _, _, _, count in components),
        "maximum_nonoverlapping_calls_posthoc": maximum_nonoverlapping,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("variants", "sgd", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if digest(args.variants, "md5") != PUBLISHED_MD5:
        raise ValueError("Unexpected SV archive")
    sequences, genes = load_reference(args.sgd)
    with tarfile.open(args.variants, "r:gz") as archive:
        rows = audit_calls(archive, sequences, genes)
    report = {
        "sv_archive_sha256": digest(args.variants, "sha256"),
        "sgd_archive_sha256": digest(args.sgd, "sha256"),
        "annotation_counts": dict(Counter(orf[3] for loci in genes.values() for orf in loci)),
        "summary": {
            "dup_calls": len(rows),
            "dup_fasta_matches_inclusive_reference": sum(row["published_sequence_matches_reference"] for row in rows),
            "vcf_ref_matches_inclusive_reference": sum(row["vcf_ref_matches_reference"] for row in rows),
            "no_overlap_with_any_orf": sum(not row["overlapping_orfs"] for row in rows),
            "overlaps_but_no_strict_full_orf": sum(bool(row["overlapping_orfs"]) and not row["strict_full_orfs"] for row in rows),
            "protein_coding": summarize(rows, {"Verified", "Uncharacterized"}),
            "including_dubious": summarize(rows, {"Verified", "Uncharacterized", "Dubious"}),
        },
        "rows": rows,
    }
    args.output.write_bytes(gzip.compress((json.dumps(report, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
