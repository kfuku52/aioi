"""Seal a paired yeast ohnolog benchmark using archived flank evidence."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import sqlite3
import subprocess
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from Bio import Phylo
from Bio.SeqIO.FastaIO import SimpleFastaParser

# Columns in the official YGOB v7 README, zero-based.
POST = {"Scer": (11, 21), "Smik": (10, 22), "Skud": (9, 23), "Suva": (8, 24)}
PRE = {"Klac": 15, "Lwal": 20}
TREE = "((Klac,Lwal),(Suva,(Skud,(Smik,Scer))));"
AA = set("ACDEFGHIKLMNPQRSTVWY")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_db(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)


def source(db, name):
    sha, compressed = db.execute(
        "SELECT a.sha256,o.data_zlib FROM acquisitions a JOIN objects o USING(sha256) "
        "WHERE a.name=? AND a.status='verified' ORDER BY a.id DESC LIMIT 1", (name,)
    ).fetchone()
    raw = zlib.decompress(compressed)
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Corrupt source {name}")
    return raw.decode()


def phased_candidates(cache, counts):
    with read_db(cache / "sources.sqlite3") as db:
        pillars = [line.split("\t") for line in source(db, "YGOB-v7-Pillars.tab").splitlines()]
        curated = list(csv.DictReader(io.StringIO(source(db, "YGOB-current-ohnologs.csv"))))
    membership = defaultdict(list)
    for index, row in enumerate(pillars):
        if len(row) != 33:
            raise ValueError("Unexpected YGOB v7 pillar width")
        for gene in row:
            if gene != "---":
                membership[gene].append(index)
    edges = defaultdict(list)
    for version in (3, 4):
        with read_db(cache / f"independent-flank-labels-v{version}.sqlite3") as db:
            rows = db.execute(
                "SELECT p.pillar,p.gene_a,p.gene_b,p.label FROM pairs p JOIN families f USING(pillar) "
                "WHERE f.status='independent-supported' AND f.stratum='multi_copy' AND p.label IN (0,1)"
            )
            for old_pillar, a, b, label in rows:
                if len(membership[a]) == len(membership[b]) == 1 and membership[a] == membership[b]:
                    edges[membership[a][0]].append((a, b, 1 - label, version, old_pillar))
    for pair in curated:
        a, b = sorted((pair["Gene 1"], pair["Gene 2"]))
        if len(membership[a]) != 1 or membership[a] != membership[b]:
            counts["ambiguous_ohnolog_pair"] += 1
            continue
        index = membership[a][0]
        if index not in edges:
            counts["no_independent_flanks"] += 1
            continue
        row = pillars[index]
        species = {row[col]: sp for sp, cols in POST.items() for col in cols if row[col] != "---"}
        outgroups = {row[col]: sp for sp, col in PRE.items() if row[col] != "---"}
        graph = defaultdict(list)
        used = [(a, b, 1, "YGOB", pair["Ancestor"])]
        used += [e for e in edges[index] if e[0] in species and e[1] in species]
        for left, right, flip, _, _ in used:
            graph[left].append((right, flip))
            graph[right].append((left, flip))
        phase = {a: 0}
        stack = [a]
        conflict = False
        while stack:
            node = stack.pop()
            for neighbor, flip in graph[node]:
                track = phase[node] ^ flip
                if neighbor in phase:
                    conflict |= phase[neighbor] != track
                else:
                    phase[neighbor] = track
                    stack.append(neighbor)
        if conflict or len({(species[g], track) for g, track in phase.items()}) != len(phase):
            counts["contradictory_phase"] += 1
        elif len(outgroups) != 2 or any(len(membership[g]) != 1 for g in outgroups):
            counts["missing_or_ambiguous_outgroup"] += 1
        elif len({species[g] for g in phase}) < 3:
            counts["fewer_than_three_phased_species"] += 1
        else:
            yield index + 1, species, phase, outgroups, [e for e in used if e[0] in phase and e[1] in phase]


def mask(species, phase):
    copies = defaultdict(list)
    for gene, track in phase.items():
        copies[species[gene]].append(gene)
    candidates = []
    for genes in itertools.product(*(sorted(copies[sp]) for sp in sorted(copies))):
        minority = min(sum(phase[g] == track for g in genes) for track in (0, 1))
        if minority:
            candidates.append((-minority, genes))
    return min(candidates)[1] if candidates else ()


def prepare_case(job, output, proteins, mafft, iqtree):
    pillar, mode, genes, species, phase, outgroups, edges = job
    family = f"pillar{pillar:05d}-{mode}"
    folder = output / family
    folder.mkdir()
    # Original identifiers and phase are retained only in the scoring manifest.
    ordered = sorted(genes + tuple(outgroups))
    tips = {gene: f"g{j:03d}" for j, gene in enumerate(ordered, 1)}
    mapping = {tips[g]: outgroups[g] if g in outgroups else species[g] for g in ordered}
    fasta = "".join(f">{tips[g]}\n{proteins[g]}\n" for g in ordered)
    command = [str(mafft), "--quiet", "--auto", "--thread", "1", "-"]
    result = subprocess.run(command, input=fasta, text=True, capture_output=True, check=True)
    sequences = dict(SimpleFastaParser(io.StringIO(result.stdout)))
    if set(sequences) != set(mapping) or len(set(map(len, sequences.values()))) != 1:
        raise ValueError(f"Invalid alignment inventory for {family}")
    columns = [j for j, col in enumerate(zip(*sequences.values())) if sum(aa != "-" for aa in col) * 2 >= len(col)]
    if len(columns) < 40:
        raise ValueError(f"Fewer than 40 aligned sites for {family}")
    aln = folder / "alignment.fasta"
    aln.write_text("".join(f">{g}\n{''.join(sequences[g][j] for j in columns)}\n" for g in mapping))
    (folder / "mapping.json").write_text(json.dumps(mapping, sort_keys=True) + "\n")
    (folder / "mapping.tsv").write_text("gene\tspecies\n" + "".join(f"{g}\t{s}\n" for g, s in mapping.items()))
    species_tree = Phylo.read(io.StringIO(TREE), "newick")
    for tip in species_tree.get_terminals():
        if tip.name not in mapping.values():
            species_tree.prune(tip)
    Phylo.write(species_tree, folder / "species.nwk", "newick", plain=True)
    with (folder / "iqtree.log").open("w") as log:
        subprocess.run([str(iqtree), "-s", str(aln), "-m", "WAG", "-T", "1", "--seed", "1",
                        "-fast", "--prefix", str(folder / "seed")], stdout=log, stderr=subprocess.STDOUT, check=True)
    initial = Phylo.read(folder / "seed.treefile", "newick")
    if {tip.name for tip in initial.get_terminals()} != set(mapping):
        raise ValueError(f"IQ-TREE changed leaf inventory for {family}")
    initial.root_at_midpoint()
    for branch in initial.find_clades():
        if branch is not initial.root:
            branch.branch_length = max(branch.branch_length, 1e-8)
    Phylo.write(initial, folder / "initial.nwk", "newick", format_branch_length="%1.12f")
    files = ("alignment.fasta", "mapping.json", "mapping.tsv", "species.nwk", "initial.nwk")
    return {"family": family, "pillar": pillar, "mode": mode, "datatype": "aa", "model": "WAG",
            "leaves": len(mapping), "sites": len(columns),
            "tracks": {tips[g]: phase[g] for g in genes}, "genes": {v: g for g, v in tips.items()},
            "outgroups": sorted(tips[g] for g in outgroups), "label_evidence": edges,
            "inputs": {name: digest(folder / name) for name in files}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("protein_fasta", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mafft", type=Path, required=True)
    p.add_argument("--iqtree", type=Path, required=True)
    a = p.parse_args()
    counts = Counter()
    records = list(phased_candidates(a.cache.resolve(), counts))
    needed = {g for _, _, phase, pre, _ in records for g in (phase.keys() | pre.keys())}
    proteins = {}
    with a.protein_fasta.open() as stream:
        for title, sequence in SimpleFastaParser(stream):
            name = title.split()[0]
            if name in needed:
                sequence = sequence.upper().rstrip("*")
                if name in proteins:
                    raise ValueError(f"Duplicate YGOB protein ID {name}")
                proteins[name] = sequence
    jobs = []
    for pillar, species, phase, outgroups, edges in records:
        hidden = mask(species, phase)
        if not hidden:
            counts["no_balanced_single_copy_input"] += 1
        elif any(len(proteins.get(g, "")) < 40 or not set(proteins[g]) <= AA for g in phase.keys() | outgroups.keys()):
            counts["protein_qc_excluded"] += 1
        else:
            jobs.extend((pillar, mode, genes, species, phase, outgroups, edges)
                        for mode, genes in (("full", tuple(phase)), ("masked", hidden)))
    a.output.mkdir(parents=True, exist_ok=False)
    print("Candidates", len(records), "selected", len(jobs)//2, "exclusions", dict(counts), flush=True)
    if not jobs:
        raise ValueError("No admissible paired families")
    with ThreadPoolExecutor(max_workers=4) as pool:
        families = list(pool.map(lambda job: prepare_case(job, a.output.resolve(), proteins, a.mafft, a.iqtree), jobs))
    (a.output / "manifest.json").write_text(json.dumps(
        {"families": families, "protein_sha256": digest(a.protein_fasta), "exclusions": dict(counts),
         "source_sha256": {name: digest(a.cache / name) for name in
                           ("sources.sqlite3", "independent-flank-labels-v3.sqlite3", "independent-flank-labels-v4.sqlite3")}},
        sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
