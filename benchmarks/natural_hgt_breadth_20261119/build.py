"""Rebuild the breadth collection from checksum-locked public source files."""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from Bio import Phylo, SeqIO
from pair_locus import linked_loci
from yeast import collect

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from prepare_pilot import prepare


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tsv(rows):
    buf = StringIO()
    keys = dict.fromkeys(k for r in rows for k in r)
    w = csv.DictWriter(buf, fieldnames=list(keys), delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def dna_archive(raw):
    records = list(SeqIO.parse(raw / "amborella.gb", "genbank"))
    assert len(records) == 5 and len({r.id for r in records}) == 5
    meta = []
    seq = {}
    for r in records:
        assert (
            r.annotations["organism"] == "Amborella trichopoda"
            and "mitochondrion" in r.description
        )
        for i, f in enumerate(r.features):
            if f.type != "misc_feature":
                continue
            n = "; ".join(f.qualifiers.get("note", []))
            donors = [
                d
                for d in ("moss", "green algal")
                if "horizontal transfer of " + d + " origin" in n
            ]
            if not donors:
                continue
            assert len(donors) == 1
            k = f"{r.id}_feature{i}"
            s = str(f.extract(r.seq)).upper()
            seq[k] = s
            meta.append(
                {
                    "marker": k,
                    "source": r.id,
                    "donor": donors[0],
                    "recipient": "Amborella trichopoda mitochondrion",
                    "location_0based_halfopen": str(f.location),
                    "length": len(s),
                    "sha256": sha(s.encode()),
                    "note": n,
                }
            )
    return meta, seq


def archive(out, files):
    with ZipFile(out, "w") as z:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content, compress_type=ZIP_DEFLATED)


def fasta(d):
    return "".join(f">{k}\n{s}\n" for k, s in sorted(d.items()))


def build(raw, out, mafft, iqtree):
    out.mkdir(exist_ok=True, parents=True)
    locked = json.loads((HERE / "sources.json").read_text())
    for r in locked:
        assert sha((raw / r["name"]).read_bytes()) == r["sha256"], r["name"]
    registry = {}
    for row in locked:
        f = row["name"]
        if not f.endswith(".fa"):
            continue
        for rec in SeqIO.parse(raw / f, "fasta"):
            acc = rec.id.split("|")[1] if rec.id.count("|") == 2 else rec.id
            assert acc not in registry
            registry[acc] = (rec.description, str(rec.seq), f)
    for rec in SeqIO.parse(raw / "fern.gb", "genbank"):
        (cds,) = [f for f in rec.features if f.type == "CDS"]
        acc = cds.qualifiers["protein_id"][0]
        assert acc not in registry
        registry[acc] = (
            rec.description + " / " + rec.id,
            cds.qualifiers["translation"][0],
            "fern.gb",
        )
    audit, retained, seq, matrix = collect(raw)
    manifest = []
    rows = []
    ready = {}
    evidence = {}
    refs = {}
    labels = []
    work = TemporaryDirectory()
    tmp = Path(work.name)

    def make(name, tier, donor, recipient, targets, seqmap, nwk, source, backbone):
        d = donor.split()
        r = recipient.split()
        tg = targets.split()
        tips = []
        for sp, ids in seqmap.items():
            for acc in ids.split():
                hdr, s, src = registry[acc]
                assert sp.replace("_", " ") in hdr, (sp, hdr)
                assert re.fullmatch("[A-Z]+", s) and len(s) > 40
                refs[acc] = s
                tips.append((acc, sp, s, acc in tg))
                rows.append(
                    {
                        "family": name,
                        "species": sp,
                        "accession": acc,
                        "source_file": src,
                        "source_header": hdr,
                        "sha256": sha(s.encode()),
                    }
                )
        assert (
            set(tg) == {tip[0] for tip in tips if tip[3]}
            and {t[1] for t in tips if t[3]} == set(r)
            and not set(d) & set(r)
        )
        tree = Phylo.read(StringIO(nwk), "newick")
        assert {t.name for t in tree.get_terminals()} == set(
            seqmap
        ) and tree.is_bifurcating()
        c = prepare(name, d, r, tips, source, tree, tmp, mafft, iqtree, False, "aa")
        c.update(
            cohort="breadth-" + tier,
            positive=True,
            label_tier=tier,
            backbone_basis=backbone,
        )
        manifest.append(c)
        labels.append(
            {
                "family": name,
                "tier": tier,
                "donor_proxy": ";".join(d),
                "recipient_projection": ";".join(r),
                "target_accessions": ";".join(tg),
                "source": source,
                "backbone": backbone,
            }
        )
        for fn, h in c["inputs"].items():
            b = (tmp / name / fn).read_bytes()
            assert sha(b) == h
            ready[f"{name}/{fn}"] = b

    make(
        "fish-typeII-AFP",
        "case",
        "Clupea_harengus",
        "Osmerus_mordax",
        "AAY58898.1",
        {
            "Clupea_harengus": "AAB28093.1",
            "Osmerus_mordax": "AAY58898.1",
            "Hypomesus_nipponensis": "P84493",
            "Hemitripterus_americanus": "AAA49618.1",
            "Brachyopsis_segaliensis": "BAF37106.1",
        },
        "(Clupea_harengus,((Osmerus_mordax,Hypomesus_nipponensis),(Hemitripterus_americanus,Brachyopsis_segaliensis)));",
        "10.1186/1471-2148-12-190; 10.1016/j.tig.2021.02.006; 10.1093/cz/zoac032 Fig 1, Table S1",
        "Betancur-R et al. 2017; zoac032 Fig 1A (species panel only)",
    )
    make(
        "aphid-carotene-desaturase",
        "case",
        "Phycomyces_blakesleeanus Phaffia_rhodozyma Neurospora_crassa",
        "Acyrthosiphon_pisum",
        "A0A7R6QV93",
        {
            "Acyrthosiphon_pisum": "A0A7R6QV93",
            "Phycomyces_blakesleeanus": "P54982",
            "Phaffia_rhodozyma": "O13506",
            "Neurospora_crassa": "P21334",
            "Rhodobacter_capsulatus": "P17054",
        },
        "(Rhodobacter_capsulatus,(Acyrthosiphon_pisum,(Phycomyces_blakesleeanus,(Phaffia_rhodozyma,Neurospora_crassa))));",
        "10.1126/science.1187113; 10.1093/molbev/msr206",
        "fungal phylogenomics (Li et al., 2021); Rhodobacter is an external bacterial homolog",
    )
    make(
        "fern-neochrome",
        "case",
        "Phaeoceros_carolinianus Paraphymatoceros_hallii Nothoceros_aenigmaticus",
        "Adiantum_capillus-veneris Dryopteris_expansa",
        "BAA36192.2 AHZ63816.1",
        {
            "Adiantum_capillus-veneris": "BAA36192.2",
            "Dryopteris_expansa": "AHZ63816.1",
            "Phaeoceros_carolinianus": "AHZ63799.1",
            "Paraphymatoceros_hallii": "AHZ63800.1",
            "Nothoceros_aenigmaticus": "AHX73745.1",
        },
        "((Adiantum_capillus-veneris,Dryopteris_expansa),(Nothoceros_aenigmaticus,(Phaeoceros_carolinianus,Paraphymatoceros_hallii)));",
        "10.1073/pnas.1319929111; 10.5061/dryad.fn2rg",
        "two Polypodiales; two Notothyladaceae and a Dendrocerotaceae, Peñaloza-Bojacá et al. 2025 hornwort phylogeny",
    )
    make(
        "budding-yeast-URA1",
        "case",
        "Lactococcus_lactis Lactiplantibacillus_plantarum",
        "Saccharomyces_cerevisiae Kluyveromyces_lactis",
        "P28272 Q7Z895",
        {
            "Saccharomyces_cerevisiae": "P28272",
            "Kluyveromyces_lactis": "Q7Z895 Q6CTX8",
            "Schizosaccharomyces_pombe": "P32747",
            "Lactococcus_lactis": "Q9CFC9",
            "Lactiplantibacillus_plantarum": "P77887",
        },
        "((Lactococcus_lactis,Lactiplantibacillus_plantarum),(Schizosaccharomyces_pombe,(Saccharomyces_cerevisiae,Kluyveromyces_lactis)));",
        "10.1128/EC.4.6.1102-1115.2005; PMID 15014982",
        "bacterial vs fungal split and Shen et al. 2020 Ascomycota; native family-2 copies are not labelled targets",
    )
    xref = {"YGL159W": "P53110", "YOR386W": "P05066"}
    for og, roster in sorted(matrix.items()):
        src = retained[og]
        g = src["target"]
        registry[g] = (
            "Wickerhamiella versatilis " + src["maker_alias"],
            seq[g],
            "JCM_5958.zip",
        )
        taxa = {"Wickerhamiella_versatilis": g}
        slots = [None] * 5
        for j, sp, ids in roster:
            slots[j] = sp
            for i in ids:
                if i in xref:
                    with (raw / (i + ".tsv")).open() as srcfile:
                        (mapped,) = csv.DictReader(srcfile, delimiter="\t")
                    assert (
                        mapped["Entry"] == xref[i]
                        and i in mapped["Gene Names"].split()
                        and mapped["Sequence"] == registry[xref[i]][1]
                    )
            taxa[sp] = " ".join(xref.get(i, i) for i in ids)

        def join(a, b):
            return f"({a},{b})" if a and b else a or b

        pe = join(join(slots[0], slots[1]), slots[2])
        ws = join("Wickerhamiella_versatilis", slots[3])
        tree = join(slots[4], join(ws, pe)) + ";"
        make(
            "ws-" + og,
            "silver",
            " ".join(s for s in slots[:3] if s),
            "Wickerhamiella_versatilis",
            g,
            taxa,
            tree,
            "10.1038/s42003-026-10153-8 S2/S3–5/S13; " + og,
            "Brito Table S1 fungal taxonomy; Shen et al. 2020 Ascomycota",
        )
    for k, (h, s, f) in registry.items():
        if f == "tunicate.fa":
            refs[k] = s
            rows.append(
                {
                    "family": "tunicate-CesA-domain-hold",
                    "species": h.split("[")[-1].strip("]").replace(" ", "_"),
                    "accession": k,
                    "source_file": f,
                    "source_header": h,
                    "sha256": sha(s.encode()),
                }
            )
    paired, pair_peptides = linked_loci(raw, registry)
    evidence["linked-archaea.tsv"] = tsv(paired)
    evidence["linked-archaea.faa"] = fasta(pair_peptides)
    meta, markers = dna_archive(raw)
    evidence["organelle-markers.tsv"] = tsv(meta)
    evidence["organelle-markers.fna"] = fasta(markers)
    evidence["yeast-recipients.faa"] = fasta(seq)
    evidence["nuclear-proteins.faa"] = fasta(refs)
    evidence["protein-provenance.tsv"] = tsv(rows)
    evidence["yeast-screen.tsv"] = tsv(audit)
    evidence["labels.tsv"] = tsv(labels)
    evidence["source-inventory.json"] = (HERE / "sources.json").read_bytes()
    ready["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    archive(out / "inputs.zip", ready)
    archive(out / "collection.zip", evidence)
    (out / "labels.tsv").write_text(tsv(labels))
    (out / "yeast-retained.tsv").write_text(
        tsv([retained[k] for k in sorted(retained)])
    )
    summary = {
        "input_families": len(manifest),
        "tiers": dict(Counter(r["label_tier"] for r in manifest)),
        "yeast_screened": len(audit),
        "yeast_retained": dict(Counter(r["call"] for r in retained.values())),
        "yeast_100kb_components": len(
            {r["proximity_component"] for r in retained.values()}
        ),
        "organelle_features": dict(Counter(r["donor"] for r in meta)),
        "linked_archaea": {
            "genomes": len({r["genome"] for r in paired}),
            "proteins": len(pair_peptides),
            "hypotheses": 1,
            "primary_positive": 0,
        },
        "tunicate_sequence_hold": sum(
            r["family"] == "tunicate-CesA-domain-hold" for r in rows
        ),
        "tools": {
            str(k): sha(v.read_bytes())
            for k, v in [("mafft", mafft), ("iqtree", iqtree)]
        },
        "archive_sha256": {
            f: sha((out / f).read_bytes()) for f in ["inputs.zip", "collection.zip"]
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)
    work.cleanup()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("raw", "output", "mafft", "iqtree"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    build(a.raw, a.output, a.mafft, a.iqtree)
