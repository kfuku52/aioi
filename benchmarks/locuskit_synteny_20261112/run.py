"""Measure the existing fixed-G anchor decoder using LOCUSKIT neighborhood tables."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import importlib.util
import io
from itertools import combinations, product
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from Bio.SeqIO.FastaIO import SimpleFastaParser
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "yeast_duplication_20261111"))
from dcs_confirmation import INPUTS, RATES, SPECIES, forward, forward_x1, jc_sequences, nj_start
from dtlx_generate import newick
from event_accuracy import species_clades
from trees import metrics, parse
from compare import METHODS, execute, generax_splits, make_command, native_splits, read_history, sha
from prepare import read_db, source
from synteny_anchor_benchmark import HEADER, cross_pairs, prune, truth_splits

GENOMES = {
    "Scer": "Scerevisiae", "Smik": "Smikatae", "Skud": "Skudriavzevii",
    "Suva": "Suvarum", "Klac": "Klactis", "Lwal": "Lwaltii",
}
LOCUS_HEADER = "species_id\tassembly_id\tgene_id\tseqid\tstart\tend\tstrand\n"
GROUP_HEADER = "species_id\tgene_id\tgroup_id\n"
FOCAL_HEADER = "gene\tspecies\n"
TUPLE_FIELDS = ("donor", "recipient", "genes")


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def records(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def prepare_yeast(run, archives, dbpath, proteins):
    begin = time.monotonic()
    cache = run / "yeast"
    cache.mkdir()
    (cache / "loci.tsv").write_text(LOCUS_HEADER)
    input_names = set()
    raw_hashes = {}
    with read_db(dbpath) as db, (cache / "loci.tsv").open("a") as loci:
        for species, genome in GENOMES.items():
            key = f"YGOB-v7-{genome}_genome.tab"
            body = source(db, key)
            raw_hashes[key] = hashlib.sha256(body.encode()).hexdigest()
            for columns in csv.reader(io.StringIO(body), delimiter="\t"):
                gene, direction, start, end, on, chromosome = columns[:6]
                if on != "ON":
                    continue
                low, high = sorted((int(start), int(end)))
                if low < 1 or not chromosome:
                    continue
                strand = {"0": "-", "1": "+"}.get(direction, ".")
                if gene in input_names:
                    raise ValueError(f"Non-unique YGOB protein ID: {gene}")
                input_names.add(gene)
                loci.write(f"{species}\t{genome}-v7\t{gene}\t{chromosome}\t{low}\t{high}\t{strand}\n")
    used = set()
    with proteins.open() as source_fasta, (cache / "proteins.faa").open("w") as fasta:
        for title, sequence in SimpleFastaParser(source_fasta):
            gene = title.split()[0]
            if gene in input_names:
                if gene in used:
                    raise ValueError(f"Duplicate YGOB FASTA ID: {gene}")
                used.add(gene)
                fasta.write(f">{gene}\n{sequence.rstrip('*')}\n")
    archive = archives / "pilot-inputs.zip"
    with ZipFile(archive) as zipped:
        cases = json.loads(zipped.read("manifest.json"))["families"]
        for case in cases:
            folder = run / "inputs" / case["family"]
            folder.mkdir()
            for filename, expected in case["inputs"].items():
                path = folder / filename
                path.write_bytes(zipped.read(f"{case['family']}/{filename}"))
                if sha(path) != expected:
                    raise ValueError(f"Unsealed yeast input {path}")
            mapping = json.loads((folder / "mapping.json").read_text())
            (folder / "physical-focals.tsv").write_text(
                FOCAL_HEADER + "".join(f"{case['genes'][g]}\t{s}\n" for g, s in sorted(mapping.items()))
            )
            case["stratum"] = "yeast_" + case["mode"]
    return cases, {
        "locus_sha256": sha(cache / "loci.tsv"), "flank_fasta_sha256": sha(cache / "proteins.faa"),
        "input_fasta_sha256": sha(proteins), "source_tables": raw_hashes, "case_archive_sha256": sha(archive),
        "loci": len(input_names), "protein_records": len(used), "wall_seconds": time.monotonic() - begin,
    }


def simulate_context(events, root, mapping, rng, noisy, folder):
    next_group = 0
    profiles = {}
    reset_d = .45 if noisy else .75
    noise = .35 if noisy else .10

    def new_group():
        nonlocal next_group
        next_group += 1
        return f"h{next_group:05d}"

    def new_block():
        return [new_group() for _ in range(8)]

    def visit(index, block):
        event = events[index]
        if not event["observed_genes"]:
            return
        if not event["children"]:
            (gene,) = event["observed_genes"]
            profiles[gene] = [new_group() if rng.random() < noise else group for group in block]
            return
        for child_index, child in enumerate(event["children"]):
            reset = child_index == 1 and (
                event["event"] == "D" and rng.random() < reset_d
                or event["event"] == "T" and rng.random() < .85
            )
            visit(child, new_block() if reset else block)

    visit(root, new_block())
    if not mapping.keys() <= profiles.keys():
        raise ValueError("Missing simulated locus context")
    loci, groups = [], []
    for gene, species in sorted(mapping.items()):
        strand = "+" if rng.integers(2) else "-"
        slots = profiles[gene][:4] + [None] + profiles[gene][4:]
        if strand == "-":
            slots = slots[::-1]
        for rank, group in enumerate(slots):
            label = gene if group is None else f"{gene}_flank_{rank}"
            lo = 100 * rank + 1
            loci.append(f"{species}\t{species}-sim\t{label}\tregion_{gene}\t{lo}\t{lo + 48}\t{strand}\n")
            if group is not None:
                groups.append(f"{species}\t{label}\t{group}\n")
    (folder / "loci.tsv").write_text(LOCUS_HEADER + "".join(loci))
    (folder / "groups.tsv").write_text(GROUP_HEADER + "".join(groups))


def synthetic_case(run, i, design):
    config = design["synthetic"]
    seed = config["seed"] + i * 10000
    rng = np.random.default_rng(seed)
    noisy, masked, eta = i // 30 % 2 == 1, i >= 60, .2 if i % 2 else 0.
    for attempt in range(1, 10001):
        h, events, mapping, _ = forward(SPECIES, RATES, rng)
        if 6 <= len(mapping) <= 12 and 4 <= len(set(mapping.values())) < len(mapping):
            break
    else:
        raise ValueError("Admission exhausted")
    if masked:
        selector = np.random.default_rng(seed + 127)
        keep = {str(selector.choice(sorted(g for g, s in mapping.items() if s == taxon)))
                for taxon in sorted(set(mapping.values()))}
        mapping = {g: s for g, s in mapping.items() if g in keep}
        h = prune(h, keep)
    d = []
    if set(truth_splits(h, events, d)) != set(mapping):
        raise ValueError("Observed H leaves do not match mapping")
    species = species_clades(SPECIES)
    transfers = []
    for event in events:
        if event["event"] == "T":
            receiver = sorted(set(events[event["children"][1]]["observed_genes"]) & mapping.keys())
            if receiver:
                transfers.append(dict(donor=list(species[event["species_node"]]),
                                      recipient=list(species[event["recipient"]]), genes=receiver))
    blocks = []
    g = forward_x1(h, eta, np.random.default_rng(seed + 301), blocks)
    sequences = jc_sequences(g, config["sites"], np.random.default_rng(seed + 701))
    family = f"sim-{i:03}"
    folder = run / "inputs" / family
    folder.mkdir()
    (folder / "species.nwk").write_text(SPECIES + "\n")
    (folder / "mapping.tsv").write_text(FOCAL_HEADER + "".join(f"{g}\t{s}\n" for g, s in sorted(mapping.items())))
    dump(folder / "mapping.json", mapping)
    (folder / "alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g, s in sorted(sequences.items())))
    (folder / "initial.nwk").write_text(nj_start(sequences, seed + 100))
    simulate_context(events, 0, mapping, np.random.default_rng(seed + 909), noisy, folder)
    mode = "masked" if masked else "full"
    stratum = f"sim_{mode}_{'noisy' if noisy else 'conserved'}"
    return {
        "family": family, "mode": mode, "stratum": stratum, "seed": seed, "attempt": attempt,
        "eta": eta, "model": "JC", "datatype": "dna", "leaves": len(mapping), "sites": config["sites"],
        "truth_G": newick(g), "truth_H": newick(h), "truth_D": d, "truth_T": transfers,
        "truth_X": blocks, "inputs": {name: sha(folder / name) for name in INPUTS + ("loci.tsv", "groups.tsv")},
    }


def pick_anchor(path, rename, mapping, eligible, probability):
    profiles = {g: (set(), set()) for g in eligible}
    for row in records(path):
        focal = rename[row["focal_id"]]
        if row["record_type"] != "neighbor" or focal not in profiles or not row["group_id"]:
            continue
        if row["neighbor_id"] in rename:
            continue
        profiles[focal][int(int(row["offset"]) > 0)].add(row["group_id"])
    complete = sorted(g for g, sides in profiles.items() if min(map(len, sides)) >= 2)
    counts = {}
    partners = defaultdict(int)
    for a, b in combinations(complete, 2):
        if mapping[a] == mapping[b]:
            continue
        counts[a, b] = tuple(len(x & y) for x, y in zip(profiles[a], profiles[b], strict=True))
        if min(counts[a, b]):
            partners[a] += 1
            partners[b] += 1
    distinct = sorted((-partners[a] - partners[b], a, b) for (a, b), overlap in counts.items()
                      if max(overlap) == 0 and partners[a] and partners[b])
    same = sorted((-sum(overlap), a, b) for (a, b), overlap in counts.items() if min(overlap))
    if distinct or same:
        _, a, b = (distinct or same)[0]
        return [a, b, "D" if distinct else "other", probability], len(complete)
    return None, len(complete)


def context_for(run, case, inputs, work, tools, design):
    synthetic = "truth_D" in case
    mapping = json.loads((inputs / "mapping.json").read_text())
    rename = {g: g for g in mapping} if synthetic else {source: g for g, source in case["genes"].items()}
    eligible = sorted(set(mapping) - set(case.get("outgroups", ())))
    command = [str(tools["locuskit"]), "neighbors",
               "--loci_tsv", str(inputs / "loci.tsv" if synthetic else run / "yeast/loci.tsv"),
               "--focal_tsv", str(inputs / ("mapping.tsv" if synthetic else "physical-focals.tsv")),
               "--window", str(design["anchor"]["window"]),
               "--out_file", str(work / "context.tsv")]
    if synthetic:
        command += ["--groups_tsv", str(inputs / "groups.tsv")]
    else:
        command += ["--protein_fasta", str(run / "yeast/proteins.faa"),
                    "--threads", "1", "--evalue_cutoff", str(design["anchor"]["evalue_cutoff"])]
    res = execute(command, work)
    if res["exit_code"] != 0 or res["limit_reason"]:
        return res | {"status": "failed", "error": (work / "stderr.log").read_text()}
    path = work / "context.tsv"
    anchor, complete = pick_anchor(path, rename, mapping, eligible, design["anchor"]["probability"])
    (work / "anchor.tsv").write_text(HEADER + ("\t".join(map(str, anchor)) + "\n" if anchor else ""))
    return res | {"status": "success", "anchor": anchor, "adequate_tips": complete,
                  "context_sha256": sha(path), "anchor_sha256": sha(work / "anchor.tsv"), "argv": command}


def keys(splits):
    return {frozenset(frozenset(side) for side in pair) for pair in splits}


def score(case, splits, transfers, anchor):
    if "truth_D" in case:
        ds = case["truth_D"]
        genes = {node["label"] for node in parse(case["truth_G"])[0] if not node["children"]}
    else:
        phase = case["tracks"]
        ds = [[sorted(g for g, label in phase.items() if label == t) for t in (0, 1)]]
        genes = set(phase)
    truth = cross_pairs(ds)
    splits = [[sorted(side) for side in pair] for pair in splits]
    called = cross_pairs(splits)
    excluded = set(anchor[:2]) if anchor else set()

    def count(allowed):
        eligible = {pair for pair in combinations(sorted(allowed), 2)}
        positives = truth & eligible
        calls = called & eligible
        return [len(calls & positives), len(calls - positives), len(positives - calls),
                len(eligible - positives - calls)]

    result = {"heldout": count(genes - excluded), "all": count(genes),
              "d_splits": splits, "exact_D": [len(keys(ds) & keys(splits)), len(keys(splits)), len(keys(ds))],
              "anchor_correct": (tuple(anchor[:2]) in truth) == (anchor[2] == "D") if anchor else None}
    if "truth_T" in case:
        def counts(rows):
            return Counter(tuple(tuple(row[key]) for key in TUPLE_FIELDS) for row in rows)
        t, p = counts(case["truth_T"]), counts(transfers)
        tp = sum((t & p).values())
        result["directional_T"] = [tp, sum(p.values()) - tp, sum(t.values()) - tp]
    return result


def ordinary(method, tools, case, inputs, work, decoder, anchor):
    work.mkdir()
    command = make_command(method, tools, case, inputs, work, False)
    row = execute(command, work) | {"argv": command, "method": method}
    if row["limit_reason"]:
        return row | {"status": row["limit_reason"][0]}
    if row["exit_code"]:
        return row | {"status": "partial" if method.startswith("aioi_") and row["exit_code"] == 6 else "failed",
                      "error": (work / "stderr.log").read_text()[-4000:]}
    try:
        history = read_history(method, case, inputs, work, False, decoder)
        native = method.startswith("aioi_")
        if native:
            splits = native_splits(work / "aioi.run.json")
            tree = work / "aioi.gene_tree.nwk"
        else:
            splits = generax_splits(work / "generax/reconciliations/family_reconciliated.xml")
            tree = work / "generax/results/family/geneTree.newick"
        row.update(history)
        row["score"] = score(case, splits, history["transfers"], anchor)
        if "truth_G" in case:
            row["tree_accuracy"] = metrics(parse(case["truth_G"]), parse(tree.read_text()))
    except (ValueError, KeyError, RuntimeError, OSError, ET.ParseError) as error:
        return row | {"status": "invalid_output", "error": str(error)}
    return row | {"status": "success"}


def anchored(case, fit, tools, inputs, fitted, work, decoder, context):
    arms = ("DTLX_neutral", "DTLX_synteny")
    def missing(status, **kwargs):
        return [{"method": name, "status": status} | kwargs for name in arms]
    if fit["status"] != "success":
        return missing("baseline_" + fit["status"])
    if context["status"] != "success":
        return missing("context_" + context["status"])
    anchor = context["anchor"]
    tree, report = fitted / "aioi.gene_tree.nwk", fitted / "aioi.run.json"
    if sha(tree) != fit["gene_tree_sha256"] or sha(report) != fit["history_sha256"]:
        raise ValueError("Fitted inputs changed before probe")
    command = [str(tools["probe"]), str(inputs / "species.nwk"), str(inputs / "mapping.tsv"),
               str(tree), str(report), str(work / "anchor.tsv")]
    probe_dir = work / "probe"
    probe_dir.mkdir()
    res = execute(command, probe_dir)
    if res["limit_reason"] or res["exit_code"]:
        return missing(res["limit_reason"][0] if res["limit_reason"] else "probe_failed",
                       probe=res, error=(probe_dir / "stderr.log").read_text()[-4000:])
    row = json.loads((probe_dir / "stdout.log").read_text())
    if keys(row["baseline"]["duplications"]) != keys(fit["score"]["d_splits"]):
        raise ValueError("Probe baseline D differs from ordinary DTLX")
    mapping = json.loads((inputs / "mapping.json").read_text())
    document = row["reconciliation_document"]
    history = decoder.native_history(document, mapping)
    transfer = [dict(donor=sorted(t.donor), recipient=sorted(t.recipient), genes=sorted(t.genes))
                for t in history.transfers]
    if anchor is None:
        if row["anchored"] != row["neutral"] or row["anchored"] != row["baseline"]:
            raise ValueError("Missing evidence must equal ordinary DTLX")
    else:
        d = tuple(anchor[:2]) in cross_pairs(row["anchored"]["duplications"])
        expected = np.log(anchor[3] if d == (anchor[2] == "D") else 1 - anchor[3])
        if abs(expected - row["anchored"]["evidence_log_weight"]) > 1e-8:
            raise ValueError("Anchor evidence replay differs")
    common = {key: fit[key] + res[key] + context[key] for key in ("wall_seconds", "cpu_seconds")}
    common["peak_rss_bytes"] = max(fit["peak_rss_bytes"], res["peak_rss_bytes"], context["peak_rss_bytes"])
    if common["wall_seconds"] > 180:
        return missing("combined_timeout", probe=res)
    rows = []
    for name, state in zip(arms, ("neutral", "anchored"), strict=True):
        candidate = row[state]
        result = score(case, candidate["duplications"], transfer if state == "anchored" else [], anchor)
        if state == "neutral":
            # The archived probe emits a history document only for the anchor arm.
            result.pop("directional_T", None)
        rows.append({"method": name, "status": "success", "score": result,
                     "probe": res, "fixed_G": fit.get("tree_accuracy"),
                     "candidate": candidate, "profile": row["positive_anchor_profile"],
                     "selection_wall_is_shared_probe": True,
                     **(common if state == "anchored" else {})})
    return rows


def evaluate(run, tools, design, case, decoder):
    inputs = run / "inputs" / case["family"]
    if {name: sha(inputs / name) for name in case["inputs"]} != case["inputs"]:
        raise ValueError(f"Sealed inputs changed for {case['family']}")
    work = run / "results" / case["family"]
    work.mkdir()
    prep = work / "context"
    prep.mkdir()
    context = context_for(run, case, inputs, prep, tools, design)
    order = list(METHODS)
    random.Random(20261112 + (case.get("pillar") or case["seed"])).shuffle(order)
    rows = [ordinary(method, tools, case, inputs, work / method, decoder, context.get("anchor")) for method in order]
    fit = next(row for row in rows if row["method"] == "aioi_DTLX")
    try:
        rows.extend(anchored(case, fit, tools, inputs, work / "aioi_DTLX", prep, decoder, context))
    except (ValueError, KeyError, RuntimeError, OSError) as error:
        rows.extend({"method": method, "status": "invalid_output", "error": str(error)}
                    for method in ("DTLX_neutral", "DTLX_synteny"))
    print(case["family"], context.get("anchor"), " ".join(r["status"] for r in rows), flush=True)
    return {"family": case["family"], "stratum": case["stratum"], "context": context, "methods": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    for name in ("aioi", "generax", "probe", "locuskit", "decoder", "diamond", "yeast-db", "yeast-proteins"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    design = json.loads((HERE / "design.json").read_text())
    tools = {name: getattr(args, name).resolve() for name in ("aioi", "probe", "locuskit", "diamond")}
    tools["GeneRax"] = args.generax.resolve()
    os.environ["PATH"] = str(tools["diamond"].parent) + os.pathsep + os.environ["PATH"]
    run = args.run.resolve()
    run.mkdir(exist_ok=False, parents=True)
    (run / "inputs").mkdir()
    (run / "results").mkdir()
    spec = importlib.util.spec_from_file_location("locuskit_history_decoder", args.decoder)
    decoder = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = decoder
    spec.loader.exec_module(decoder)
    archive = HERE.parents[1] / "docs/validation/yeast-duplication-20261111"
    yeast, intake = prepare_yeast(run, archive, args.yeast_db.resolve(), args.yeast_proteins.resolve())
    cases = [synthetic_case(run, i, design) for i in range(design["synthetic"]["families"])] + yeast
    dump(run / "manifest.json", {"design": design, "design_sha256": sha(HERE / "design.json"),
                                 "runner_sha256": sha(Path(__file__)), "platform": platform.platform(),
                                 "versions": {"python": sys.version, "numpy": np.__version__},
                                 "binaries": {key: {"path": str(path), "sha256": sha(path)} for key, path in tools.items()},
                                 "decoder_sha256": sha(args.decoder), "yeast_intake": intake, "cases": cases})
    with (run / "results.jsonl").open("w") as stream, ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(lambda case: evaluate(run, tools, design, case, decoder), cases):
            stream.write(json.dumps(result, allow_nan=False) + "\n")
            stream.flush()


if __name__ == "__main__":
    main()
