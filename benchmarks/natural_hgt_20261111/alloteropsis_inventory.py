"""Join the Dryad PHYLIP files to the published Alloteropsis candidate lists."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook


DRYAD_SHA256 = "3241141bc7e489d1c682ab8c85aa3b080f52095d8b65fcf5f852abccabcb42e7"
DNA_ALPHABET = set("ACGTRYSWKMBDHVN-?")
ASSEMBLY_SPECIES = {"ASEM": "Alloteropsis_semialata", "AANG": "Alloteropsis_angusta"}


def locus_key(gene):
    return gene.replace("_GENE", "_")


def read_tables(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        final = list(book["Table_S6"].iter_rows(max_row=7, values_only=True))
        if [row[2] for row in final[1:7]] != [
            "LGT", "Candidate_type", "Reference_gene", "Donor", "Gene_order", "Genomic_block"
        ]:
            raise ValueError("Unexpected Table S6 columns")
        loci = {}
        for candidate, kind, genes, donor, _, block in zip(*(row[3:] for row in final[1:7])):
            if not candidate:
                continue
            if candidate in loci or kind not in {"P", "S"} or not donor or not isinstance(block, int):
                raise ValueError(f"Invalid final candidate {candidate}")
            references = tuple(gene.strip() for gene in genes.split(",")) if genes else ()
            loci[candidate] = (kind, references, donor, block)

        scan = {}
        for candidate, _, kind, gene, fragment, *_ in book["Table_S8"].iter_rows(
            min_row=5, values_only=True
        ):
            if candidate and gene and not gene.endswith("_unannotated"):
                if gene in scan:
                    raise ValueError(f"Duplicate Table S8 gene {gene}")
                scan[gene] = (candidate, kind, fragment)
        primary = {}
        for gene, scaffold, start, stop, *_, read_check, donor in book["Table_S4"].iter_rows(
            min_row=4, values_only=True
        ):
            if gene:
                key = locus_key(gene)
                if key in primary:
                    raise ValueError(f"Duplicate Table S4 gene {key}")
                primary[key] = (scaffold, start, stop, read_check, donor)
        return loci, scan, primary
    finally:
        book.close()


def alignment_stats(text, gene):
    first, *lines = (line for line in text.splitlines() if line.strip())
    rows, sites = map(int, first.split())
    records = [line.split() for line in lines]
    if rows != len(records) or any(len(record) != 2 for record in records):
        raise ValueError(f"Unexpected PHYLIP row count or structure for {gene}")
    names = {name for name, _ in records}
    if len(names) != rows or any(
        len(sequence) != sites or not set(sequence.upper()) <= DNA_ALPHABET
        or not set(sequence.upper()) - {"-", "?"}
        for _, sequence in records
    ):
        raise ValueError(f"Invalid PHYLIP names or sequences for {gene}")
    species, accession, number = locus_key(gene).split("_")
    species = ASSEMBLY_SPECIES[species]
    recipient_species = re.compile(species.replace("_", "[-_]+"), re.IGNORECASE)
    # Genome prefixes can contain separators in the file name but not the PHYLIP tip.
    accession = "[-_]*".join(map(re.escape, re.split(r"[-_]", accession)))
    recipient_locus = re.compile(
        rf"{recipient_species.pattern}[-_]+{accession}[-_]+(?:GENE)?{number}(?:[-_]?R[A-Z])?(?:[-_.]|$)",
        re.IGNORECASE,
    )
    return {
        "sequences": rows,
        "sites": sites,
        "recipient_species": species,
        "reference_locus_tips": sum(bool(recipient_locus.search(name)) for name in names),
        "source_lgt_tagged_tips": sum(name.startswith(("LGT_", "LGT-")) for name in names),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alignments", type=Path)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()

    archive_sha256 = hashlib.sha256(args.alignments.read_bytes()).hexdigest()
    if archive_sha256 != DRYAD_SHA256:
        raise ValueError(f"Unexpected Dryad archive SHA-256 {archive_sha256}")
    loci, scan, primary = read_tables(args.workbook)
    ref_to_candidate = {}
    for candidate, (_, references, _, _) in loci.items():
        for gene in references:
            if gene in ref_to_candidate:
                raise ValueError(f"Conflicting final reference gene {gene}")
            ref_to_candidate[gene] = candidate

    archives_by_candidate = defaultdict(list)
    rows = []
    with ZipFile(args.alignments) as archive:
        members = sorted(name for name in archive.namelist() if name.endswith(".phy"))
        if len(members) != len({Path(name).stem for name in members}):
            raise ValueError("Duplicate PHYLIP member stems")
        for name in members:
            gene = Path(name).stem
            candidate = ref_to_candidate.get(gene)
            scan_candidate, scan_type, scan_fragment = scan[gene]
            if candidate:
                archives_by_candidate[candidate].append(name)
                candidate_type, _, donor, block = loci[candidate]
            else:
                candidate_type = donor = block = ""
            scaffold, start, stop, read_check, _ = primary.get(locus_key(gene), ("",) * 5)
            rows.append({
                "archive_member": name, "gene": gene, "final_candidate": candidate or "",
                "final_type": candidate_type, "reported_donor": donor, "genomic_block": block,
                "scan_candidate": scan_candidate, "scan_type": scan_type,
                "scan_fragment": scan_fragment,
                "primary_scaffold": scaffold, "primary_start": start, "primary_stop": stop,
                "primary_short_read_check": read_check,
                **alignment_stats(archive.read(name).decode("ascii"), gene),
            })

    final_rows = [row for row in rows if row["final_candidate"]]
    counts_by_type = Counter(loci[candidate][0] for candidate in archives_by_candidate)
    summary = {
        "archive_sha256": archive_sha256,
        "workbook_sha256": hashlib.sha256(args.workbook.read_bytes()).hexdigest(),
        "archive_alignments": len(rows),
        "archive_sequences": sum(row["sequences"] for row in rows),
        "archive_scan_types": dict(Counter(row["scan_type"] for row in rows)),
        "final_candidates": len(loci),
        "final_blocks": len({item[-1] for item in loci.values()}),
        "final_candidate_alignments": len(final_rows),
        "final_candidates_with_alignment": len(archives_by_candidate),
        "final_candidates_with_alignment_by_type": dict(counts_by_type),
        "final_blocks_with_alignment": len({row["genomic_block"] for row in final_rows}),
        "final_candidates_missing_alignment": sorted(loci.keys() - archives_by_candidate.keys()),
        "final_candidates_with_multiple_alignments": {
            candidate: names for candidate, names in sorted(archives_by_candidate.items()) if len(names) > 1
        },
        "archive_scan_only_alignments": len(rows) - len(final_rows),
        "archive_candidates_split_after_scan": {
            row["gene"]: [row["scan_candidate"], row["final_candidate"]]
            for row in final_rows if row["scan_candidate"] != row["final_candidate"]
        },
        "final_alignments_with_one_reference_locus_tip": sum(
            row["reference_locus_tips"] == 1 for row in final_rows
        ),
        "final_alignments_with_primary_short_read_pass": sum(
            row["primary_short_read_check"] == "PASS" for row in final_rows
        ),
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "alloteropsis-alignment-inventory.tsv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), dialect="excel-tab", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.output_dir / "alloteropsis-inventory.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
