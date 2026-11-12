"""Check one synteny-guided NNI proposal on the frozen teleost panel."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import random
import statistics
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

from Bio import Phylo, SeqIO

from compare_copy_links import copy_links, pair


def sha(data):
    return hashlib.sha256(data).hexdigest()


def graph(tree):
    clades = {clade: i for i, clade in enumerate(tree.find_clades())}
    edges = {i: set() for i in clades.values()}
    names = {}
    for clade, i in clades.items():
        if clade.is_terminal():
            names[i] = clade.name
        for child in clade.clades:
            edges[i].add(clades[child])
            edges[clades[child]].add(i)
    root = clades[tree.root]
    if len(edges[root]) == 2:
        left, right = edges.pop(root)
        edges[left].remove(root)
        edges[right].remove(root)
        edges[left].add(right)
        edges[right].add(left)
    if any(len(neighbors) != (1 if node in names else 3) for node, neighbors in edges.items()):
        raise ValueError("Expected a binary unrooted IQ-TREE topology")
    return edges, names


def split_key(edges, names):
    leaves = set(names.values())
    splits = []

    def walk(node, parent):
        if node in names:
            return {names[node]}
        side = set().union(*(walk(child, node) for child in edges[node] if child != parent))
        if parent is not None and min(len(side), len(leaves - side)) >= 2:
            splits.append(min(tuple(sorted(side)), tuple(sorted(leaves - side))))
        return side

    walk(next(i for i in edges if i not in names), None)
    return tuple(sorted(splits))


def alternatives(edges, names):
    for left in sorted(edges.keys() - names.keys()):
        for right in sorted(edges[left] - names.keys()):
            if left >= right:
                continue
            a = min(edges[left] - {right})
            for b in sorted(edges[right] - {left}):
                trial = {i: children.copy() for i, children in edges.items()}
                for node, old, new in ((left, a, b), (a, left, right),
                                       (right, b, a), (b, right, left)):
                    trial[node].remove(old)
                    trial[node].add(new)
                yield split_key(trial, names)


def quartet(left, right):
    return tuple(sorted((*left, *right))), min(tuple(sorted(left)), tuple(sorted(right)))


def supported_quartets(context, mapping, outgroup):
    copies = defaultdict(list)
    for gene, species in mapping.items():
        if gene != outgroup:
            copies[species].append(gene)
    links, _ = copy_links(context, mapping, {gene: gene for gene in mapping}, {outgroup})
    result = set()
    for left, right in combinations((v for v in copies.values() if len(v) == 2), 2):
        pairs = [pair(a, b) for a, b in product(left, right)]
        if all(p in links for p in pairs):
            same = [p for p in pairs if not links[p]]
            if len(same) != 2 or len(set(same[0] + same[1])) != 4:
                raise ValueError("Inconsistent matched copies")
            result.add(quartet(*same))
    return result


def count_supported(key, quartets):
    bipartitions = list(map(set, key))
    supported = 0
    for labels, target in quartets:
        desired, other = set(target), set(labels) - set(target)
        supported += any((desired <= side and not other & side)
                         or (other <= side and not desired & side) for side in bipartitions)
    return supported


def fit_initial(mafft, iqtree, source, output, mapping, full_alignment):
    if full_alignment is None:
        alignment = subprocess.run([mafft, "--quiet", "--auto", "--thread", "1", source / "unaligned.faa"],
                                   capture_output=True, text=True, timeout=180, check=True).stdout
    else:
        alignment = full_alignment
    records = {record.id: str(record.seq) for record in SeqIO.parse(io.StringIO(alignment), "fasta")}
    if set(records) != set(mapping) or len({len(seq) for seq in records.values()}) != 1:
        raise ValueError("MAFFT output changed the leaf inventory or lacks a complete alignment")
    retained = [i for i, column in enumerate(zip(*records.values(), strict=True))
                if sum(value != "-" for value in column) * 2 >= len(column)]
    if len(retained) < 40:
        raise ValueError("Fewer than 40 aligned sites remain")
    if full_alignment is not None:
        if len(retained) < 48:
            raise ValueError("Fewer than 48 aligned sites for the intervention")
        rng = random.Random(int(sha(source.name.encode()), 16))
        retained = sorted(rng.sample(retained, 48))
    aligned = output / "alignment.faa"
    aligned.write_text("".join(f">{name}\n{''.join(records[name][i] for i in retained)}\n" for name in sorted(records)))
    subprocess.run([iqtree, "-s", aligned, "-m", "WAG", "-T", "1", "--seed", "1", "-fast",
                    "--prefix", output / "initial"], capture_output=True, text=True,
                   timeout=180, check=True)
    return output / "initial.treefile", aligned, len(retained)


def choose_proposal(base, candidates, evidence):
    baseline_evidence = count_supported(base, evidence)
    scored = [(count_supported(key, evidence), key) for key in candidates]
    improving = [(count, key) for count, key in scored if count > baseline_evidence]
    return min(improving, key=lambda entry: (-entry[0], entry[1]))[1] if improving else base


def reverse_assignments(evidence, mapping):
    flipped = set()
    for genes, matching in evidence:
        first_species = min(mapping[g] for g in genes)
        left = sorted(g for g in genes if mapping[g] == first_species)
        right = sorted(set(genes) - set(left))
        possible = {quartet((left[0], right[i]), (left[1], right[1 - i])) for i in (0, 1)}
        reversed_match, = possible - {(genes, matching)}
        flipped.add(reversed_match)
    return flipped


def evaluate(job):
    family, reference, panel, output, panel_hashes, context_hashes, mafft, iqtree, full = job
    source = panel / "families" / family
    for filename in ("mapping.tsv", "unaligned.faa", "context.tsv"):
        path = source / filename
        expected = (context_hashes[family]["sha256"] if filename == "context.tsv"
                    else panel_hashes[str(path.relative_to(panel))])
        if sha(path.read_bytes()) != expected:
            raise ValueError(f"Prepared input differs: {path}")
    with (source / "mapping.tsv").open(newline="") as stream:
        mapping = {row["gene"]: row["species"] for row in csv.DictReader(stream, delimiter="\t")}
    target = output / family
    target.mkdir()
    try:
        full_alignment = None
        if full is not None:
            path, digest = full
            if sha(path.read_bytes()) != digest:
                raise ValueError("Full alignment differs from the frozen trial")
            full_alignment = path.read_text()
        initial_tree, aligned, sites = fit_initial(mafft, iqtree, source, target, mapping, full_alignment)
        tree = Phylo.read(initial_tree, "newick")
        edges, names = graph(tree)
        if set(names.values()) != mapping.keys():
            raise ValueError("IQ-TREE output changed the leaf inventory")
    except subprocess.TimeoutExpired:
        return {"family": family, "status": "timeout"}
    except subprocess.CalledProcessError as error:
        return {"family": family, "status": "failed", "error": str(error.stderr)[-1000:]}
    except ValueError as error:
        return {"family": family, "status": "invalid", "error": str(error)}
    # The proposal uses observed genes and the known outgroup, before accessing A/B labels.
    evidence = supported_quartets(source / "context.tsv", mapping, reference["outgroup"])
    base = split_key(edges, names)
    candidates = sorted(set(alternatives(edges, names))) if evidence else []
    best = choose_proposal(base, candidates, evidence)
    labels = {quartet(a, b) for a, b in product(combinations(reference["A"], 2),
                                              combinations(reference["B"], 2))}
    used = {tips for tips, _ in evidence}
    held_out = {q for q in labels if q[0] not in used}
    placebo = {}
    if full is not None:
        flipped = choose_proposal(base, candidates, reverse_assignments(evidence, mapping))
        placebo = {"opposite": flipped, "opposite_all": count_supported(flipped, labels),
                   "opposite_heldout": count_supported(flipped, held_out)}
    return {"family": family, "status": "success", "sites": sites, "leaf_count": len(mapping),
            "align_sha256": sha(aligned.read_bytes()), "start_sha256": sha(initial_tree.read_bytes()),
            "evidence": sorted(evidence), "candidate_count": len(candidates),
            "initial": base, "proposal": best, "all_quartets": len(labels),
            "initial_all": count_supported(base, labels), "proposal_all": count_supported(best, labels),
            "heldout_quartets": len(held_out), "initial_heldout": count_supported(base, held_out),
            "proposal_heldout": count_supported(best, held_out), **placebo}


def summarize(rows):
    valid = [row for row in rows if row["status"] == "success"]
    delta = [(r["proposal_heldout"] - r["initial_heldout"]) / r["heldout_quartets"]
             for r in valid if r["heldout_quartets"]]
    rng = random.Random(20261113)
    samples = sorted(statistics.mean(rng.choices(delta, k=len(delta))) for _ in range(10000)) if delta else []
    comparison = {}
    if valid and "opposite" in valid[0]:
        placebo_delta = [(r["opposite_heldout"] - r["initial_heldout"]) / r["heldout_quartets"]
                         for r in valid if r["heldout_quartets"]]
        comparison = {"opposite_changed_families": sum(r["initial"] != r["opposite"] for r in valid),
                      "opposite_mean_delta": statistics.mean(placebo_delta),
                      "opposite_all": sum(r["opposite_all"] for r in valid),
                      "opposite_heldout": sum(r["opposite_heldout"] for r in valid)}
    return {"statuses": dict(Counter(r["status"] for r in rows)),
            "evidence_families": sum(bool(r["evidence"]) for r in valid),
            "changed_families": sum(r["initial"] != r["proposal"] for r in valid),
            "heldout_families": len(delta), "mean_delta": statistics.mean(delta) if delta else None,
            "bootstrap_95": [samples[250], samples[9749]] if samples else None,
            "all_counts": {key: sum(r[key] for r in valid) for key in
                           ("all_quartets", "initial_all", "proposal_all", "heldout_quartets",
                            "initial_heldout", "proposal_heldout")}, **comparison}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("contexts", type=Path)
    parser.add_argument("mafft", type=Path)
    parser.add_argument("iqtree", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--full-run", type=Path)
    args = parser.parse_args()
    panel_hashes = json.loads((args.panel / "audit.json").read_text())["outputs"]
    references = args.panel / "reference.json"
    if sha(references.read_bytes()) != panel_hashes["reference.json"]:
        raise ValueError("Fish reference labels changed")
    data = json.loads(references.read_text())
    with gzip.open(args.contexts, "rt") as stream:
        context_hashes = json.load(stream)["results"]
    if len(data) != 120 or data.keys() != context_hashes.keys():
        raise ValueError("The complete 120-family panel is required")
    full = {}
    if args.full_run is not None:
        rows = json.loads((args.full_run / "summary.json").read_text())["rows"]
        full = {row["family"]: (args.full_run / row["family"] / "alignment.faa", row["align_sha256"])
                for row in rows if row["status"] == "success"}
        if full.keys() != data.keys():
            raise ValueError("The full run did not prepare every registered family")
    args.output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(evaluate, ((family, data[family], args.panel, args.output, panel_hashes,
                                        context_hashes, args.mafft, args.iqtree, full.get(family))
                                       for family in sorted(data))))
    summary = summarize(rows)
    (args.output / "summary.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
