"""Check direct evidence that two fish loci retain the same gar neighborhood."""

import argparse
import csv
import json
import subprocess
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare_direct_hits import reciprocal_hits
from fish_root_factorial import module, pair_types, sha
from fish_transfer_refit import read_gzip


def match_windows(gar, teleost, scores):
    def best(query, target):
        hits = [(scores[query, gene], gene) for gene in target if (query, gene) in scores]
        if not hits:
            return None
        peak = max(score for score, _ in hits)
        names = [gene for score, gene in hits if score == peak]
        return names[0] if len(names) == 1 else None

    matches = {}
    for gene, locus in gar.items():
        target = best(gene, teleost)
        if target is not None and best(target, gar) == gene and locus == teleost[target] and locus[1] is not None:
            matches[gene] = target
    return matches


def adequate(profile):
    coverage = Counter(side for side, _ in profile.values())
    return min(coverage[-1], coverage[1]) >= 2


def observed_profiles(rows, mapping, selected):
    profiles = defaultdict(dict)
    windows = defaultdict(set)
    orientation = {row["focal_id"]: row["strand"] for row in rows
                   if row["record_type"] == "focal" and row["status"] == "observed"}
    for row in rows:
        if row["record_type"] != "neighbor":
            continue
        focal, neighbor = row["focal_id"], row["neighbor_id"]
        windows[focal].add(neighbor)
        if focal not in orientation or neighbor in mapping or neighbor not in selected:
            continue
        strand = row["strand"]
        relative = (strand == orientation[focal]) if strand in {"+", "-"} else None
        side = 1 if int(row["offset"]) > 0 else -1
        profiles[focal][neighbor] = side, relative
    return profiles, windows


def evaluate(job):
    args, refit, ordinary, reference, context_hashes, decoder = job
    family = refit["family"]
    state_path = args.ordinary / family / "aioi_DTLX/aioi.run.json"
    state = state_path.read_bytes()
    saved = next(row for row in ordinary["rows"] if row["method"] == "aioi_DTLX")
    if sha(state) != saved["history_sha256"]:
        raise ValueError(f"Ordinary result changed for {family}")
    context = args.panel / "families" / family / "context.tsv"
    if sha(context.read_bytes()) != context_hashes[family]["sha256"]:
        raise ValueError(f"Context changed for {family}")
    mapping_path = args.ordinary / family / "inputs/mapping.json"
    if sha(mapping_path.read_bytes()) != ordinary["input_hashes"]["mapping.json"]:
        raise ValueError(f"Mapping changed for {family}")
    mapping = json.loads(mapping_path.read_text())
    outgroup = reference["outgroup"]
    by_species = defaultdict(list)
    for gene, taxon in sorted(mapping.items()):
        if gene != outgroup:
            by_species[taxon].append(gene)
    eligible = [genes for genes in by_species.values() if len(genes) == 2]
    if not eligible:
        return {"family": family, "status": "success", "observation": "no_two_copy_species", "pairs": []}
    with context.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    neighbors = {row["neighbor_id"]: row["species_id"] for row in rows
                 if row["record_type"] == "neighbor"}
    with tempfile.TemporaryDirectory(prefix="fish-gar-hits-") as directory:
        try:
            _, selected, hits = reciprocal_hits(args.diamond, args.panel / "proteins.faa", neighbors,
                                                set(mapping), Path(directory))
        except subprocess.TimeoutExpired:
            return {"family": family, "status": "timeout", "pairs": []}
        except subprocess.CalledProcessError as error:
            return {"family": family, "status": "failed", "returncode": error.returncode, "pairs": []}
    profiles, windows = observed_profiles(rows, mapping, selected)
    scores = {}
    for q, s, _, bits, *_ in hits:
        scores[q, s] = max(bits, scores.get((q, s), 0))
    document = json.loads(state)["outputs"]["reconciliation_document"]
    old = pair_types(document, decoder.native_history(document, mapping), None)
    new = {(a, b): kind for a, b, kind in refit["cells"]["zero"]["all_pair_events"]}
    pairs = []
    for a, b in eligible:
        shared_window = ({a} | windows[a]) & ({b} | windows[b])
        comparable = not shared_window and all(adequate(profiles[g]) for g in (a, b, outgroup))
        common = {}
        if comparable:
            first = match_windows(profiles[outgroup], profiles[a], scores)
            second = match_windows(profiles[outgroup], profiles[b], scores)
            common = {g: [first[g], second[g]] for g in sorted(first.keys() & second.keys())}
        anchored = {profiles[outgroup][g][0] for g in common} == {-1, 1}
        pairs.append({"genes": [a, b], "comparable": comparable, "anchored": anchored,
                      "common_gar_markers": common, "ordinary_event": old.get((a, b)),
                      "zero_event": new.get((a, b)),
                      "supports_reassignment": anchored and old.get((a, b)) == "transfer"
                      and new.get((a, b)) == "duplication"})
    observation = ("anchored" if any(p["anchored"] for p in pairs)
                   else "comparable_without_anchor" if any(p["comparable"] for p in pairs)
                   else "missing_window_observations")
    return {"family": family, "status": "success", "observation": observation, "pairs": pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("ordinary", "ordinary_archive", "refit_archive", "panel", "contexts", "diamond", "decoder", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    ordinary = json.loads(read_gzip(args.ordinary_archive))
    if sha(args.decoder.read_bytes()) != ordinary["decoder_sha256"]:
        raise ValueError("Wrong history decoder")
    args.diamond = args.diamond.resolve()
    if sha(args.diamond.read_bytes()) != "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4":
        raise ValueError("Wrong DIAMOND executable")
    reference_path = args.panel / "reference.json"
    manifest = json.loads((args.panel / "audit.json").read_text())["outputs"]
    if sha(reference_path.read_bytes()) != manifest["reference.json"] or sha(
            (args.panel / "proteins.faa").read_bytes()) != manifest["proteins.faa"]:
        raise ValueError("Fish reference or protein input changed")
    references = json.loads(reference_path.read_text())
    fits = {row["family"]: row for row in ordinary["results"]}
    candidates = [r for r in json.loads(read_gzip(args.refit_archive))["results"] if r["ordinary_has_transfer"]]
    if len(candidates) != 36 or any(row["cells"]["zero"]["status"] != "success" for row in candidates):
        raise ValueError("Expected the 36 registered transfer families")
    contexts = json.loads(read_gzip(args.contexts))["results"]
    decoder = module(args.decoder)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(evaluate, ((args, row, fits[row["family"]], references[row["family"]], contexts,
                                         decoder) for row in candidates)))
    summary = {"families": len(rows), "statuses": dict(Counter(r["status"] for r in rows)),
               "observations": dict(Counter(r["observation"] for r in rows if r["status"] == "success")),
               "eligible_pairs": sum(len(r["pairs"]) for r in rows),
               "comparable_pairs": sum(p["comparable"] for r in rows for p in r["pairs"]),
               "anchored_pairs": sum(p["anchored"] for r in rows for p in r["pairs"]),
               "supports_reassignment_families": sum(any(p["supports_reassignment"] for p in r["pairs"])
                                                       for r in rows)}
    args.output.write_text(json.dumps({"summary": summary, "results": rows}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
