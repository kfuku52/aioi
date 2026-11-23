"""Seal anonymized distant-HGT inputs. Published gene topologies never seed inference."""

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
import rdata
from Bio import Phylo
from Bio.SeqIO.FastaIO import SimpleFastaParser

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from prepare_pilot import prepare

INSECT = "Bemisia_tabaci"
PARASITE = "Phelipanche_aegyptiaca"


class Backbone:
    def __init__(self, source):
        t = next(iter(rdata.read_rda(source).values()))
        self.index = {str(k): i + 1 for i, k in enumerate(t["tip.label"])}
        self.parent = {int(b): int(a) for a, b in t["edge"]}
        self.length = {
            int(b): float(x) for (_, b), x in zip(t["edge"], t["edge.length"])
        }
        self.cache = {}

    def path(self, name):
        if name not in self.cache:
            node = self.index[name]
            p = {}
            depth = 0.0
            while True:
                p[node] = depth
                if node not in self.parent:
                    break
                depth += self.length[node]
                node = self.parent[node]
            self.cache[name] = p
        return self.cache[name]

    def distance(self, a, b):
        left, right = self.path(a), self.path(b)
        return next(d + right[k] for k, d in left.items() if k in right)

    def topology(self, plants):
        seen = defaultdict(set)
        tips = {self.index[s]: s for s in plants}
        for name in plants:
            for node in self.path(name):
                if node in self.parent:
                    seen[self.parent[node]].add(node)

        def emit(i):
            if i in tips:
                return tips[i]
            children = [emit(c) for c in sorted(seen[i])]
            if len(children) == 1:
                return children[0]
            if len(children) != 2:
                raise ValueError("unresolved species backbone")
            return "(" + ",".join(children) + ")"

        return emit(list(self.path(plants[0]))[-1])

    def choose(self, names, required=(), limit=7):
        available = sorted(set(names) & self.index.keys())
        result = list(required)
        if not set(result) <= set(available):
            raise ValueError("missing required taxon")
        if not result and available:
            result.append(available[0])
        while len(result) < limit:
            candidates = sorted(
                set(available) - set(result),
                key=lambda x: (-min(self.distance(x, y) for y in result), x),
            )
            for x in candidates:
                try:
                    self.topology([*result, x])
                except ValueError:
                    continue
                result.append(x)
                break
            else:
                break
        return result


def read_xlsx(path):
    return list(
        openpyxl.load_workbook(path, read_only=True, data_only=True).active.values
    )


def whitefly(work, tree):
    table = read_xlsx(next(work.glob("17219042-*.xlsx")))
    reps = {}
    cluster = ""
    for row in table[1:]:
        if row[0] not in ("MEAM1", "MED1", "SSA1"):
            continue
        if row[1]:
            cluster = row[1]
        reps.setdefault(cluster, []).append(row)
    repseq = dict(SimpleFastaParser(next(work.glob("17278340-*.fa")).open()))
    assert len(repseq) == len(reps) == 24
    assert all(
        set(repseq) & {r[2] for r in rows if r[0] == "MEAM1"} for rows in reps.values()
    )
    flanks = {}
    for row in read_xlsx(next(work.glob("19785883-*.xlsx")))[1:]:
        if row[0] in ("Flank", "HGT") and row[1]:
            flanks[int(row[1].split("Bta")[1])] = row

    scaffold_by_gene = {
        int(r[2][3:]): r[3]
        for records in reps.values()
        for r in records
        if r[0] == "MEAM1"
    }
    cases = []
    inventory = {}
    for rep, records in sorted(reps.items()):
        ev = {
            "cluster": rep,
            "assemblies": sorted({r[0] for r in records}),
            "scaffolds": sorted({r[3] for r in records if r[0] == "MEAM1"}),
        }
        inventory[rep] = ev
        rid = int(rep[3:])
        anchors = []
        for delta in (-1, 1):
            j = rid + delta
            while (
                j in flanks
                and flanks[j][0] == "HGT"
                and scaffold_by_gene.get(j) == scaffold_by_gene[rid]
            ):
                j += delta
            if (
                j in flanks
                and flanks[j][0] == "Flank"
                and "k_Metazoa" in str(flanks[j][8])
            ):
                anchors.append(flanks[j][1])
        ev["animal_flanks"] = anchors
        if rep in ("Bta13103", "Bta14885"):
            ev["reason"] = "paper allows ancestral retention and loss"
            continue
        if len(ev["assemblies"]) < 2:
            ev["reason"] = "one recipient assembly"
            continue
        if (
            not anchors
            or rid not in flanks
            or "k_Viridiplantae" not in str(flanks[rid][8])
        ):
            ev["reason"] = (
                "representative lacks qualifying plant hit or external animal flank"
            )
            continue
        p = next((work / "msa/MSA_and_Trees").glob(rep + ".*treefile.annot"))
        # Only terminal labels, never branches or published bipartitions.
        names = [t.name for t in Phylo.read(p, "newick").get_terminals()]
        aln = Path(str(p).removesuffix(".treefile.annot"))
        sequences = dict(SimpleFastaParser(aln.open()))
        recipient = "MEAM1_" + rep
        if recipient not in sequences:
            ev["reason"] = "absent aligned representative"
            continue
        cols = defaultdict(list)
        for k, s in sequences.items():
            if k.startswith(("MEAM", "MED", "Ssa")):
                continue
            label = [x[len(k) + 1 :] for x in names if x.startswith(k + "_")]
            if len(label) == 1 and label[0] in tree.index:
                cols[label[0]].append((k, s))
        plants = tree.choose(cols)
        ev["exact_plant_species"] = len(cols)
        if len(plants) < 4:
            ev["reason"] = "fewer than four resolved donor-side species"
            continue
        tips = [(recipient, INSECT, sequences[recipient], True)]
        for sp in plants:
            label, seq = min(
                cols[sp], key=lambda z: (-len(z[1].replace("-", "")), z[0])
            )
            tips.append((label, sp, seq, False))
        cases.append((rep, plants, tips))
        ev["reason"] = "eligible"

    remaining = {r for r, _, _ in cases}
    winners = set()
    while remaining:
        component = {min(remaining)}
        while True:
            scaffolds = {x for r in component for x in inventory[r]["scaffolds"]}
            more = {r for r in remaining if scaffolds & set(inventory[r]["scaffolds"])}
            if more <= component:
                break
            component |= more
        remaining -= component
        winner = min(component)
        winners.add(winner)
        for rep in component:
            inventory[rep].update(component=sorted(component), retained=rep == winner)
    (work / "whitefly-inventory.json").write_text(json.dumps(inventory, indent=2))
    for rep, plants, tips in cases:
        if rep in winners:
            yield (
                "whitefly-" + rep,
                plants,
                [INSECT],
                tips,
                "Gilbert & Maumus supplementary tables 1/2 and data set 3",
                "(" + INSECT + "," + tree.topology(plants) + ");",
                "whitefly",
                True,
            )


def orobanchaceae(work, tree):
    # Sole Orobanchaceae terminal in this panel. Substitute only its family-level
    # placement; both the recipient sequence and emitted leaf retain their true name.
    for focal_species in (PARASITE, "Striga_hermonthica"):
        tree.index.setdefault(focal_species, tree.index["Orobanche_minor"])
    donors = {
        "4067": ("Frave", "9762.1"),
        "806": ("Theca", "4239.1"),
        "2270": ("Theca", "2868.1"),
    }
    species = {
        "Frave": "Fragaria_vesca",
        "Theca": "Theobroma_cacao",
        "Arath": "Arabidopsis_thaliana",
        "Mimgu": "Erythranthe_guttata",
        "Solly": "Solanum_lycopersicum",
        "Glyma": "Glycine_max",
        "Poptr": "Populus_trichocarpa",
        "Orysa": "Oryza_sativa",
        "Ambtr": "Amborella_trichopoda",
        "Carpa": "Carica_papaya",
        "Medtr": "Medicago_truncatula",
        "Nelnu": "Nelumbo_nucifera",
    }
    with ZipFile(work / "oro.zip") as z:
        for og, (donor, locus) in donors.items():
            parasite = "Striga_hermonthica" if og == "2270" else PARASITE
            prefix = "StHeBC3_" if og == "2270" else "PhAeBC5_"
            name = next(
                n for n in z.namelist() if "/" + og + "/" in n and n.endswith("faa.aln")
            )
            cols = defaultdict(list)
            targets = []
            for key, seq in SimpleFastaParser(StringIO(z.read(name).decode())):
                if prefix in key:
                    targets.append((key, parasite, seq, key.endswith(prefix + locus)))
                m = re.match(r"gnl_([A-Za-z]+)", key)
                if m and m[1] in species:
                    cols[species[m[1]]].append((key, seq))
            focal = species[donor]
            plants = tree.choose(
                [*cols, parasite], (parasite, focal, species["Mimgu"]), 9
            )
            assert sum(t[-1] for t in targets) == 1
            tips = targets[:]
            for sp in plants:
                if sp == parasite:
                    continue
                ordered = sorted(
                    cols[sp], key=lambda z: (-len(z[1].replace("-", "")), z[0])
                )
                if sp not in (focal, species["Mimgu"]):
                    ordered = ordered[:1]
                tips.extend((label, sp, seq, False) for label, seq in ordered)
            donor_copy = {
                "4067": "gene21135",
                "806": "Tc09_g018620",
                "2270": "Tc04_g020790",
            }[og]
            assert any(
                sp == focal and key.endswith(donor_copy) for key, sp, _, _ in tips
            )
            yield (
                "oro-" + og,
                [focal],
                [parasite],
                tips,
                "Yang et al. Table 1, Fig 3 and supplementary Fig S7; " + name,
                tree.topology(plants) + ";",
                "orobanchaceae",
                True,
            )


def controls(work, tree):
    for case in json.loads((work / "controls.json").read_text()):
        if not case["eligible"]:
            continue
        rows = case["single"]
        plants = tree.choose(rows.keys() - {INSECT})
        assert len(plants) >= 4
        tips = [
            (rows[species][0], species, rows[species][1], False)
            for species in [INSECT, *plants]
        ]
        yield (
            "vertical-" + case["og"],
            [],
            [],
            tips,
            "BUSCO/OrthoDB " + case["og"],
            "(" + INSECT + "," + tree.topology(plants) + ");",
            "cross-kingdom-control",
            False,
        )


def main():
    p = argparse.ArgumentParser()
    for name in ("work", "out", "mafft", "iq"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    sources = json.loads((args.out / "sources.json").read_text())["sources"]
    for name, source in sources.items():
        with (args.work / name).open("rb") as content:
            actual = hashlib.file_digest(content, "sha256").hexdigest()
        if actual != source["sha256"]:
            raise ValueError("Source checksum mismatch: " + name)
    tree = Backbone(args.work / "botan.rda")
    inputs = args.work / "inputs"
    inputs.mkdir(exist_ok=True)
    aws = list(whitefly(args.work, tree))
    oro = list(orobanchaceae(args.work, tree))
    print("qualified", len(aws), len(oro), flush=True)
    cases = []
    for fam, d, r, tips, origin, nwk, group, aligned in [
        *aws,
        *oro,
        *controls(args.work, tree),
    ]:
        if "_" in nwk:
            # Plain Newick preserves underscores in the native parser.
            assert all(" " not in t[1] for t in tips)
        case = prepare(
            fam,
            d,
            r,
            tips,
            origin,
            Phylo.read(StringIO(nwk), "newick"),
            inputs,
            args.mafft,
            args.iq,
            aligned,
            "aa",
        )
        cases.append(case | {"cohort": group, "positive": bool(d)})
        print(fam, case["leaves"], case["sites"], flush=True)
    with ZipFile(args.out / "inputs.zip", "x", compression=ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(cases, indent=2))
        for case in cases:
            for name in case["inputs"]:
                path = inputs / case["family"] / name
                z.write(path, case["family"] + "/" + name)
        z.write(args.work / "whitefly-inventory.json", "whitefly-inventory.json")
        with ZipFile(args.work / "oro.zip") as upstream:
            orthogroups = sorted(
                {
                    p.split("/")[2]
                    for p in upstream.namelist()
                    if len(p.split("/")) > 3 and p.split("/")[2].isdigit()
                },
                key=int,
            )
        assert len(orthogroups) == 42
        z.writestr("oro-inventory.json", json.dumps(orthogroups))
        z.writestr(
            "control-screen.json",
            json.dumps(
                [
                    {k: v for k, v in x.items() if k != "single"}
                    for x in json.loads((args.work / "controls.json").read_text())
                ]
            ),
        )


if __name__ == "__main__":
    main()
