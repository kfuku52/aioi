"""Conservative cross-sheet join for Brito et al.; no inference outputs."""

import ast
import re
from io import TextIOWrapper
from zipfile import ZipFile

import openpyxl
from Bio.SeqIO.FastaIO import SimpleFastaParser

# Choose at most one taxon per slot (fixed priority). The two Eurotiales slots
# are Aspergillus and Penicillium, the third is Sordariomycetes. With only one
# species in each other subphylum there is no assumed within-subphylum split.
SLOTS = [
    ("Aspergillus_nidulans", "Aspergillus_fijiensis", "Aspergillus_tubingensis"),
    ("Penicillium_oxalicum", "Penicillium_digitatum"),
    ("Neurospora_crassa", "Epichloe_festucae", "Trichoderma_guizhouense"),
    (
        "Saccharomyces_cerevisiae",
        "Kluyveromyces_dobzhanskii",
        "Yarrowia_lipolytica",
        "Brettanomyces_anomalus",
        "Blastobotrys_mokoenaii",
        "Cyberlindnera_fabianii",
        "Ogataea_polymorpha",
    ),
    ("Schizosaccharomyces_pombe",),
]


def workbook(path):
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def collect(raw):
    w = workbook(raw / "Table_S3-S5.xlsx")
    tables = [list(sheet.values)[2:] for sheet in w.worksheets]
    w.close()
    others = [{r[0]: r[14] for r in rows} for rows in tables[1:]]
    w = workbook(raw / "Table_S13.xlsx")
    loci = {r[7]: r for r in w.worksheets[1].values if type(r[7]) is int}
    w.close()
    focal = {r[8]: i for i, r in loci.items()}
    assert len(focal) == len(loci)
    with ZipFile(raw / "JCM_5958.zip") as z:
        pre = "JCM_5958/JCM_5958."
        proteins = {
            name.split()[0]: s
            for name, s in SimpleFastaParser(
                TextIOWrapper(z.open(pre + "all.maker.proteins.fasta"))
            )
        }
        aliases = {}
        for line in TextIOWrapper(z.open(pre + "annotation_sprot.gff")):
            f = line.rstrip().split("\t")
            if len(f) != 9 or f[2] != "mRNA":
                continue
            a = dict(v.split("=", 1) for v in f[8].split(";") if "=" in v)
            assert a["ID"] not in aliases
            aliases[a["ID"]] = a["Alias"]
    audit = []
    accepted = {}
    sequences = {}
    for line, r in enumerate(tables[0], 3):
        og, c, g = r[0], r[14], r[23]
        if not isinstance(c, str) or not c.startswith("HGT-"):
            continue
        d = {
            "og": og,
            "S3_row": line,
            "call": c,
            "target": str(g or ""),
            "copy_count": r[1],
        }
        audit.append(d)
        if (
            c not in ("HGT-Pezizomycotina", "HGT-Bacteria")
            or r[1] != 1
            or not isinstance(g, str)
            or g not in focal
        ):
            d["reason"] = "not an unqualified, mapped single-copy call"
            continue
        matches = [
            name
            for t, name in zip(others, ["W. domercqiae", "S. bombicola"])
            if t.get(og) == c
        ]
        d["additional_genomes"] = ";".join(matches)
        i = focal[g]
        m = loci[i]
        a = loci.get(i - 1)
        b = loci.get(i + 1)
        d.update(
            order=i,
            scaffold=m[12],
            midpoint=m[11],
            expression=m[10],
            left=a[8] if a else "",
            right=b[8] if b else "",
        )
        if not matches:
            d["reason"] = "no second unqualified same-class W/S call"
            continue
        if not (
            a
            and b
            and a[12] == b[12] == m[12]
            and a[9] == b[9] == "Native"
            and a[11] < m[11] < b[11]
        ):
            d["reason"] = "native flanks not verified on both sides"
            continue
        if (
            m[9].replace("_", "-") != c
            or not isinstance(m[10], (float, int))
            or m[10] <= 0
        ):
            d["reason"] = "origin/expression not verified"
            continue
        alias = aliases[g]
        seq = proteins[alias]
        assert re.fullmatch("[A-Z]+", seq.rstrip("*"))
        d.update(reason="screen retained", maker_alias=alias)
        accepted[og] = d
        sequences[g] = seq.rstrip("*")
    last = None
    for d in sorted(accepted.values(), key=lambda d: (d["scaffold"], d["midpoint"])):
        if (
            not last
            or last["scaffold"] != d["scaffold"]
            or d["midpoint"] - last["midpoint"] > 100000
        ):
            component = d["target"]
        d["proximity_component"] = component
        last = d
    w = workbook(raw / "Table_S2.xlsx")
    rows = iter(w.active.values)
    next(rows)
    h = next(rows)
    found = set()
    w1 = workbook(raw / "Table_S1.xlsx")
    tax = {
        str(r[0]).strip().replace(" ", "_"): r[6] for r in list(w1.active.values)[2:]
    }
    w1.close()
    matrix = {}
    for row in rows:
        og = row[0]
        if og not in accepted:
            continue
        found.add(og)
        d = accepted[og]
        cells = dict(zip(h, row))
        # S2 used a different assembly-name convention; the published crosswalk
        # is its one-copy OG in S3, not a fuzzy gene-name match.
        entries = ast.literal_eval(cells["Wickerhamiella_versatilis"])
        assert len(entries) == 1
        d["S2_focal_header"] = entries[0]
        if d["call"] != "HGT-Pezizomycotina":
            continue
        roster = []
        for j, slot in enumerate(SLOTS):
            for species in slot:
                val = cells.get(species)
                if not val or val == "[]":
                    continue
                ids = [v.split()[0] for v in ast.literal_eval(val)]
                assert tax[species] == (
                    "Pezizomycotina"
                    if j < 3
                    else "Saccharomycotina"
                    if j == 3
                    else "Taphrinomycotina"
                )
                roster.append((j, species, ids))
                break
        if sum(j < 3 for j, _, _ in roster) < 2 or not any(
            j >= 3 for j, _, _ in roster
        ):
            d["input_screen"] = "insufficient donor/comparator sampling"
            continue
        if any(
            not (
                re.fullmatch(r"[A-Z]+_?\d+\.\d+", i)
                or (
                    sp == "Saccharomyces_cerevisiae"
                    and re.fullmatch(r"Y[A-P][LR]\d{3}[CW]", i)
                )
            )
            for _, sp, ids in roster
            for i in ids
        ):
            d["input_screen"] = "unversioned or local comparator identifiers"
            continue
        d["input_screen"] = "accession-linked panel"
        matrix[og] = roster
    w.close()
    assert found == set(accepted)
    return audit, accepted, sequences, matrix
