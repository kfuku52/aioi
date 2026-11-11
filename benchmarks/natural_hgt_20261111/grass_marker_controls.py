"""Find collinear Angiosperms353 control loci in three grass assemblies."""

import argparse
import json
import shutil
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from Bio.SeqIO.FastaIO import SimpleFastaParser

TIPS = {
    "Asem": "REF___Alloteropsis_semialata__genome",
    "Sita": "REF___Setaria_italica__genome",
    "Sbic": "REF___Sorghum_bicolor__genome",
    "Osat": "REF___Oryza_sativa__genome",
    "Ttri": "GAP_80771__Themeda_triandra",
    "Imem": "GAP_80761__Iseilema_membranaceum",
}
ANCHOR_SPECIES = ("Asem", "Sita", "Sbic")


def marker_alignments(path):
    with ZipFile(path) as archive:
        for member in sorted(archive.namelist()):
            if not member.endswith(".fasta"):
                continue
            marker = Path(member).stem.removeprefix("alignment_").removesuffix("_dataset1_main")
            records = defaultdict(list)
            with TextIOWrapper(archive.open(member)) as stream:
                for name, seq in SimpleFastaParser(stream):
                    for species, tip in TIPS.items():
                        if name.startswith(tip + "__") or name.endswith("__" + tip):
                            records[species].append(seq.upper())
                            break
            if all(len(records[species]) == 1 for species in TIPS):
                yield marker, {species: seqs[0] for species, seqs in records.items()}


def positions(species, minimap, assemblies, output, markers):
    query = output / f"{species}.query.fasta"
    with query.open("w") as out:
        for marker, seqs in markers.items():
            out.write(f">{marker}\n{seqs[species].replace('-', '')}\n")
    genome = output / f"{species}.genome.fna"
    with ZipFile(assemblies / f"{species}-genome.zip") as archive:
        member = next(name for name in archive.namelist() if name.endswith("_genomic.fna"))
        with archive.open(member) as source, genome.open("wb") as target:
            shutil.copyfileobj(source, target)
    hits = defaultdict(list)
    paf = output / f"{species}.paf"
    with paf.open("w") as out, (output / f"{species}.log").open("w") as err:
        subprocess.run([str(minimap), "-x", "splice:hq", "-c", "-t", "1", "-N", "5",
                        str(genome), str(query)], stdout=out, stderr=err, check=True)
    with paf.open() as stream:
        for line in stream:
            gene, length, qstart, qstop, strand, chromosome, _, start, stop, matched, aligned, quality, *_ = line.split()
            # Spliced alignments report matched and aligned exon bases in PAF.
            if (int(qstop) - int(qstart)) >= 0.90 * int(length) and int(matched) >= 0.95 * int(aligned):
                hits[gene].append((chromosome, int(start), int(stop), strand, int(quality)))
    return {gene: records[0] for gene, records in hits.items() if len(records) == 1 and records[0][-1] >= 20}


def anchor_evidence(marker, reference, target):
    ref_chrom, ref_start, *_ = reference[marker]
    target_chrom, target_start, *_ = target[marker]
    sides = defaultdict(list)
    for neighbor in reference.keys() & target.keys() - {marker}:
        chrom_a, start_a, *_ = reference[neighbor]
        chrom_b, start_b, *_ = target[neighbor]
        a, b = start_a - ref_start, start_b - target_start
        if (chrom_a, chrom_b) == (ref_chrom, target_chrom) and 0 < abs(a) <= 8_000_000 and 0 < abs(b) <= 8_000_000:
            sides[(a > 0, b > 0)].append((neighbor, a, b))
    for same_direction in (True, False):
        left, right = sides[(False, not same_direction)], sides[(True, same_direction)]
        if left and right:
            return [max(left, key=lambda row: (row[1], row[0])), min(right, key=lambda row: (row[1], row[0]))]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alignments", type=Path)
    parser.add_argument("assemblies", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--minimap", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    markers = dict(marker_alignments(args.alignments))
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {species: pool.submit(positions, species, args.minimap, args.assemblies, args.output, markers)
                   for species in ANCHOR_SPECIES}
    loci = {species: f.result() for species, f in futures.items()}
    rows = {}
    for marker in sorted(set.intersection(*(set(value) for value in loci.values()))):
        evidence = {species: anchor_evidence(marker, loci["Asem"], loci[species]) for species in ("Sita", "Sbic")}
        if all(evidence.values()):
            rows[marker] = {"alignment": markers[marker], "anchors": evidence,
                            "positions": {species: loci[species][marker] for species in ANCHOR_SPECIES}}
    (args.output / "syntenic.json").write_text(json.dumps(rows, sort_keys=True) + "\n")
    print(json.dumps({"complete_marker_alignments": len(markers), "unique_positions": {k: len(v) for k, v in loci.items()},
                      "controls_eligible": len(rows)}))


if __name__ == "__main__":
    main()
