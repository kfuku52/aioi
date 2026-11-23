"""Collect the first 32 eligible eukaryotic BUSCO orthogroups, before inference."""

import argparse
import gzip
import hashlib
import json
import tarfile
import time
from pathlib import Path

import requests
from Bio.Align import PairwiseAligner
from Bio.SeqIO.FastaIO import SimpleFastaParser

BANK = {
    "7038": "Bemisia_tabaci",
    "3702": "Arabidopsis_thaliana",
    "4081": "Solanum_lycopersicum",
    "4530": "Oryza_sativa",
    "3659": "Cucumis_sativus",
    "29760": "Vitis_vinifera",
    "3760": "Prunus_persica",
    "3641": "Theobroma_cacao",
    "3847": "Glycine_max",
    "4577": "Zea_mays",
    "3694": "Populus_trichocarpa",
}
# Use the same insect-and-vascular-plants sampling scope as the positive panel.


def retrieve(work):
    archive = work / "busco.tgz"
    assert (
        hashlib.md5(archive.read_bytes()).hexdigest()
        == "3df24ef73dfb0ce8487a889a163a4cff"
    )
    import io
    from collections import defaultdict

    sealed = (
        Path(__file__).resolve().parents[2]
        / "docs/validation/distant-hgt-20261119/sources.json"
    )
    checks = json.loads(sealed.read_text())["orthodb_files"] if sealed.exists() else {}
    by_group = defaultdict(lambda: defaultdict(dict))
    saved = work / "orthodb"
    saved.mkdir(exist_ok=True)
    with (
        tarfile.open(archive) as z,
        gzip.open(z.extractfile("eukaryota_odb12.2/refseq_db.faa.gz"), "rt") as fasta,
    ):
        for label, aa in SimpleFastaParser(fasta):
            og, gene = label.split("_", 1)
            tax = gene.split("_")[0]
            if tax in BANK:
                by_group[og][BANK[tax]][gene] = aa
    manifest = []
    for og, rows in sorted(by_group.items(), key=lambda x: int(x[0].split("at")[0])):
        single = {}
        candidates = {k: next(iter(v.items())) for k, v in rows.items() if len(v) == 1}
        if "Bemisia_tabaci" in candidates and len(candidates) >= 5:
            path = saved / (og + ".fa.gz")
            if not path.exists():
                for attempt in range(4):
                    try:
                        response = requests.get(
                            "https://data.orthodb.org/v12/fasta",
                            params={"id": og, "species": ",".join(BANK)},
                            timeout=35,
                        )
                        response.raise_for_status()
                        if not response.text.startswith(">"):
                            raise ValueError("empty versioned OrthoDB FASTA")
                        break
                    except (ValueError, requests.RequestException):
                        if attempt == 3:
                            raise
                        time.sleep(3 * (attempt + 1))
                path.write_bytes(gzip.compress(response.content))
                time.sleep(1)
            if path.name in checks:
                assert (
                    hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()
                    == checks[path.name]
                )
            copies = defaultdict(dict)
            for name, seq in SimpleFastaParser(
                io.StringIO(gzip.decompress(path.read_bytes()).decode())
            ):
                acc, meta = name.split(" ", 1)
                info = json.loads(meta)
                tax = info["organism_taxid"].split("_")[0]
                if tax not in BANK:
                    continue
                assert info["pub_og_id"] == og
                if info["organism_name"].replace(" ", "_") == BANK[tax]:
                    copies[BANK[tax]][acc] = seq
            single = {k: v for k, v in candidates.items() if copies[k] == dict([v])}
        eligible = "Bemisia_tabaci" in single and len(single) >= 5
        manifest.append(
            {
                "og": og,
                "eligible": eligible,
                "single": single if eligible else {},
                "count": {k: len(v) for k, v in rows.items()},
            }
        )
        if sum(r["eligible"] for r in manifest) == 32:
            break
    assert sum(r["eligible"] for r in manifest) == 32
    (work / "controls.json").write_text(json.dumps(manifest))


def check_overlap(work, manifest):
    candidates = {}
    for path in (work / "msa/MSA_and_Trees").glob("*.U90all.fasta.aln"):
        with path.open() as source:
            for name, seq in SimpleFastaParser(source):
                if name.startswith("MEAM1_Bta"):
                    candidates.setdefault(name, set()).add(seq.replace("-", "").upper())
    with next(work.glob("17278340-*.fa")).open() as source:
        for name, seq in SimpleFastaParser(source):
            candidates.setdefault("MEAM1_" + name, set()).add(
                seq.replace("-", "").upper()
            )
    controls = {
        r["og"]: r["single"]["Bemisia_tabaci"][1] for r in manifest if r["eligible"]
    }
    aligner = PairwiseAligner(
        mode="local",
        match_score=2,
        mismatch_score=-1,
        open_gap_score=-4,
        extend_gap_score=-1,
    )
    matches = []
    for group, seq in controls.items():
        for name, variants in candidates.items():
            for query in variants:
                aln = next(iter(aligner.align(seq, query)))
                spans = aln.coordinates[:, -1] - aln.coordinates[:, 0]
                coverage = min(spans[0] / len(seq), spans[1] / len(query))
                if coverage >= 0.65:
                    matches.append(
                        (
                            aln.counts().identities / aln.length,
                            float(coverage),
                            group,
                            name,
                        )
                    )
    return {
        "controls": len(controls),
        "published_recipient_ids": len(candidates),
        "rule": "local alignment, jointly >=65% coverage of both full proteins; flag >=80% identity",
        "comparisons_over_threshold": sum(m[0] >= 0.8 for m in matches),
        "max_identity_at_matching_coverage": max(matches, default=None),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    work = p.parse_args().work
    retrieve(work)
    overlap = check_overlap(work, json.loads((work / "controls.json").read_text()))
    (work / "control-overlap.json").write_text(json.dumps(overlap, indent=2) + "\n")
    assert not overlap["comparisons_over_threshold"]
