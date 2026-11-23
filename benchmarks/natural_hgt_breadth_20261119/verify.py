"""Verify the sealed inference inputs against independent sequences and labels."""

import argparse
import csv
import hashlib
import json
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

from Bio import Phylo, SeqIO


def digest(data):
    return hashlib.sha256(data).hexdigest()


def strings(z, path):
    return StringIO(z.read(path).decode())


def fasta(z, path):
    return {
        k: str(v.seq)
        for k, v in SeqIO.to_dict(SeqIO.parse(strings(z, path), "fasta")).items()
    }


def verify(out, previous):
    summary = json.loads((out / "summary.json").read_bytes())
    assert all(
        digest((out / n).read_bytes()) == v
        for n, v in summary["archive_sha256"].items()
    )
    assert (
        digest(previous.read_bytes())
        == "bbef625a4e44263befa5533c3063c50508879af3d9cfb1bb33fa1a8a33b76f7c"
    )
    with (
        ZipFile(out / "inputs.zip") as z,
        ZipFile(out / "collection.zip") as e,
        ZipFile(previous) as old,
    ):
        assert z.testzip() is None and e.testzip() is None
        assert e.read("labels.tsv") == (out / "labels.tsv").read_bytes()
        assert (
            e.read("source-inventory.json")
            == Path(__file__).with_name("sources.json").read_bytes()
        )
        cases = json.loads(z.read("manifest.json"))
        frozen = json.loads(old.read("manifest.json"))
        assert len(frozen) == 189
        oldac = {
            c["source_gene_names"][g] for c in frozen for g in c["recipient_genes"]
        }
        seen = set()
        genes = 0
        targets = 0
        proteins = fasta(e, "nuclear-proteins.faa")
        prov = list(
            csv.DictReader(strings(e, "protein-provenance.tsv"), delimiter="\t")
        )
        assert all(
            digest(proteins[r["accession"]].encode()) == r["sha256"] for r in prov
        )
        labels = {
            r["family"]: r
            for r in csv.DictReader(strings(e, "labels.tsv"), delimiter="\t")
        }
        assert len(cases) == len(labels) == 6 and len(z.namelist()) == 1 + 5 * len(
            cases
        )
        for c in cases:
            name = c["family"]
            assert name not in seen and name not in {o["family"] for o in frozen}
            seen.add(name)
            assert c["positive"] and labels[name]["tier"] == c["label_tier"]
            base = name + "/"
            assert all(digest(z.read(base + n)) == v for n, v in c["inputs"].items())
            m = json.loads(z.read(base + "mapping.json"))
            assert m == {
                r["gene"]: r["species"]
                for r in csv.DictReader(
                    strings(z, base + "mapping.tsv"), delimiter="\t"
                )
            }
            a = fasta(z, base + "alignment.fasta")
            t = lambda n, base=base: {
                tip.name
                for tip in Phylo.read(strings(z, base + n), "newick").get_terminals()
            }
            assert set(a) == set(m) == t("initial.nwk") == set(
                c["source_gene_names"]
            ) and set(m.values()) == t("species.nwk") == set(c["taxa"])
            assert len(a) == c["leaves"] and all(
                len(seq) == c["sites"] for seq in a.values()
            )
            assert all(
                a[g].replace("-", "") == proteins[acc]
                for g, acc in c["source_gene_names"].items()
            )
            assert set(c["donor_species"]) == set(
                labels[name]["donor_proxy"].split(";")
            )
            assert (
                set(c["recipient_species"])
                == set(labels[name]["recipient_projection"].split(";"))
                == {m[g] for g in c["recipient_genes"]}
            )
            tg = {c["source_gene_names"][g] for g in c["recipient_genes"]}
            assert (
                tg == set(labels[name]["target_accessions"].split(";"))
                and not tg & oldac
            )
            genes += len(a)
            targets += len(tg)
        retained = list(
            csv.DictReader(
                StringIO((out / "yeast-retained.tsv").read_text()), delimiter="\t"
            )
        )
        assert {r["target"] for r in retained} == set(fasta(e, "yeast-recipients.faa"))
        assert {r["og"] for r in retained} == {
            r["og"]
            for r in csv.DictReader(strings(e, "yeast-screen.tsv"), delimiter="\t")
            if r["reason"] == "screen retained"
        }
        dna = fasta(e, "organelle-markers.fna")
        o = list(csv.DictReader(strings(e, "organelle-markers.tsv"), delimiter="\t"))
        assert set(dna) == {r["marker"] for r in o} and all(
            digest(dna[r["marker"]].encode()) == r["sha256"]
            and len(dna[r["marker"]]) == int(r["length"])
            for r in o
        )
        paired = fasta(e, "linked-archaea.faa")
        p = list(csv.DictReader(strings(e, "linked-archaea.tsv"), delimiter="\t"))
        assert (
            {r["accession"] for r in p} == set(paired)
            and len({r["group"] for r in p}) == 1
            and all(
                {r["marker"] for r in p if r["genome"] == genome} == {"pta", "ackA"}
                for genome in {r["genome"] for r in p}
            )
        )
        assert not set(paired) & set(proteins)
        return {
            "previous_families": len(frozen),
            "new_families": len(seen),
            "inference_file_hashes": len(z.namelist()) - 1,
            "aligned_proteins_verified": genes,
            "labelled_accessions": targets,
            "old_target_accession_overlap": 0,
            "yeast_recipients": len(retained),
            "organelle_features_verified": len(o),
            "linked_pairs": len(p) // 2,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("previous", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.output, args.previous), indent=2))
