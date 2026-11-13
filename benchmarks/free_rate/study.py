"""Paired fixed-tree and ordinary-search benchmark for Gamma and FreeRate."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import platform
import random
import re
from statistics import median
import sys

import numpy as np
from scipy.linalg import expm
from scipy.special import gammainc, gammaincinv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "rare_transfer_gate_20261113"))
from run import (DESIGN as PLANT_DESIGN, INPUTS, counts, d_signature, event_score,
                 execute, make_command, native_events, plant_score, prepare_plant, read, save, sha)
from dcs_confirmation import SPECIES, forward, forward_x1, nj_start
from dtlx_generate import newick
from event_accuracy import truth_events
from trees import parse

DESIGN = HERE / "design.json"
MODIFIERS = ("G4", "R4", "G4+I", "R4+I")
RESOURCES = ("wall_seconds", "cpu_seconds", "peak_rss_bytes")


def wag_matrix():
    source = (ROOT / "include/aioi/detail/empirical_aa.hpp").read_text()
    def values(name):
        return np.array([float(x) for x in re.search(name + r"\{([^}]+)\}", source).group(1).split(",") if x.strip()])
    frequencies, exchangeabilities = values("wag_frequencies"), values("wag_exchangeabilities")
    q = np.zeros((20, 20))
    indices = np.triu_indices(20, 1)
    q[indices] = exchangeabilities
    q = (q + q.T) * frequencies
    np.fill_diagonal(q, -q.sum(axis=1))
    return frequencies, q / -np.dot(frequencies, q.diagonal())


def categories(generator):
    invariant = generator["invariant"]
    if "shape" in generator:
        a = generator["shape"]
        rates = 4 * np.diff(gammainc(a + 1, gammaincinv(a, np.linspace(0, 1, 5))))
        weights = np.repeat(.25, 4)
    else:
        rates, weights = (np.array(generator[k]) for k in ("rates", "weights"))
    rates = rates / np.dot(rates, weights) / (1 - invariant)
    if invariant:
        return np.r_[0, rates], np.r_[invariant, weights * (1 - invariant)]
    return rates, weights


def simulate_sequences(tree, n, rng, rates, weights, wag):
    alphabet = np.array(list("ARNDCQEGHILKMFPSTWYV" if wag else "ACGT"))
    if wag:
        frequencies, q = WAG
    else:
        frequencies = np.full(4, .25)
        q = (np.ones((4, 4)) - 4 * np.eye(4)) / 3
    site_categories = rng.choice(len(rates), size=n, p=weights)
    out = {}

    def visit(node, ancestral, root=False):
        states = ancestral.copy()
        if not root:
            for c, rate in enumerate(rates):
                mask = site_categories == c
                if rate == 0 or not mask.any():
                    continue
                probabilities = expm(q * (rate * node["length"]))
                cdf = np.cumsum(probabilities[ancestral[mask]], axis=1)
                states[mask] = np.minimum((rng.random(mask.sum())[:, None] > cdf).sum(axis=1), len(alphabet)-1)
        if not node["children"]:
            out[node["label"]] = "".join(alphabet[states])
        for child in node["children"]:
            visit(child, states)

    visit(tree, rng.choice(len(alphabet), size=n, p=frequencies), True)
    return out


def generate(generator, group, index, design, output):
    seed = design["first_seed"] + 10_000_000*group + index*10_000
    rng = np.random.default_rng(seed)
    transfer = .06 if index >= 60 else 0
    rates = {"duplication": .25, "transfer": transfer, "loss": .35}
    for _ in range(10000):
        history, events, mapping, _ = forward(SPECIES, rates, rng)
        if 6 <= len(mapping) <= 12 and 4 <= len(set(mapping.values())) < len(mapping):
            break
    else:
        raise ValueError("Family admission exhausted")
    blocks = []
    observed = forward_x1(history, .2, np.random.default_rng(seed+301), blocks) if index%2 else history
    wag = index%4 >= 2
    sites = 600 if (index//4)%2 else 240
    seq = simulate_sequences(observed, sites, np.random.default_rng(seed+571), *categories(generator), wag)
    family = f"{generator['name']}-{index:03d}"
    folder = output / "inputs" / family
    folder.mkdir(parents=True)
    (folder/"species.nwk").write_text(SPECIES+"\n")
    (folder/"mapping.tsv").write_text("gene\tspecies\n"+"".join(f"{g}\t{s}\n" for g,s in sorted(mapping.items())))
    save(folder/"mapping.json", mapping)
    (folder/"alignment.fasta").write_text("".join(f">{g}\n{s}\n" for g,s in sorted(seq.items())))
    (folder/"initial.nwk").write_text(nj_start(seq, seed+100))
    return {"family": family, "generator": generator["name"], "seed": seed, "transfer": transfer,
            "datatype": "aa" if wag else "dna", "base": "WAG" if wag else "JC",
            "sites": sites, "truth": truth_events(SPECIES, {"events": events}, blocks),
            "tree": newick(observed), "inputs": {name: sha(folder/name) for name in INPUTS}}


def fit(binary, case, work, modifier, fixed):
    inputs = work/"inputs"/case["family"]
    folder = work/"runs"/case["family"]/("fixed" if fixed else "search")/modifier
    folder.mkdir(parents=True)
    model = case["base"] + "+" + modifier
    argv = make_command("aioi_DTLX", {"aioi": binary}, case | {"model": model}, inputs, folder, fixed)
    diagnostic = "truth" not in case
    if diagnostic:
        argv[argv.index("--event-inference")+1] = "conditional"
        argv.extend(("--event-draws","1024"))
        if not fixed:
            argv[argv.index("--max-evaluations")+1] = "497923"
    measured = execute(argv, folder)
    status = next(iter(measured["limit_reason"]), None)
    if status is None:
        status = ("timeout" if measured["wall_seconds"] > 180 else
                  {0:"success",6:"partial"}.get(measured["exit_code"],"failed"))
    result = measured | {"status":status, "argv":argv}
    if status != "success":
        return result
    try:
        d = read(folder/"aioi.run.json")
        s, m = d["search"], d["model"]
        evaluations = s["evaluations"] + s["final_verification_evaluations"]
        evaluations += (d["parameter_diagnostics"] or {}).get("diagnostic_evaluations",0)
        evaluations += (d.get("event_inference") or {}).get("root_likelihood_evaluations",0)
        weights, rates = m["category_weights"], m["category_rates"]
        tree = folder/"aioi.gene_tree.nwk"
        nodes, _ = parse(tree.read_text())
        mapping = read(inputs/"mapping.json")
        if (d["status"] != "success" or m["substitution"] != model or evaluations > 500000
                or abs(sum(weights)-1)>1e-10 or abs(np.dot(weights,rates)-1)>1e-10
                or {n["label"] for n in nodes if not n["children"]} != set(mapping)):
            raise ValueError("Fit violates model, normalization, tree or budget contract")
        result.update(evaluations=evaluations, log_sequence=d["scores"]["log_sequence"],
                      objective=d["scores"]["objective_value"], tree_sha256=sha(tree),
                      rates=rates, weights=weights, invariant=m["invariant_fraction"],
                      free_rate_diagnostics=(d["parameter_diagnostics"] or {}).get("free_rate"))
        if diagnostic:
            post = d["event_inference"]
            result["transfer_split_supports"] = post["transfer_split_supports"]
            result["directed_supports"] = [x for x in post["supports"] if x["feature"][0]=="T2"]
            events = native_events(d["outputs"]["reconciliation_document"])
            result["plant_score"] = plant_score(case | {"gene_species":mapping},
                {"status":"success","method":"aioi_DTLX","transfers":[{"genes":g,"donor":a,"recipient":b}
                 for _,g,a,b in map(json.loads,events["T"])]})
        elif not fixed:
            events = native_events(d["outputs"]["reconciliation_document"])
            result.update(event_score(case,tree,events))
            result["D"] = counts(Counter(map(d_signature,case["truth"]["D"])),
                                 Counter(map(d_signature,events["D"])))
            result["X"] = counts(Counter(case["truth"]["X"]), Counter(events["X"]))
    except (AssertionError, ValueError, OSError, KeyError) as error:
        result.update(status="invalid_output", error=repr(error))
    return result


def run_family(binary, work, case):
    inputs = work/"inputs"/case["family"]
    if case["inputs"] != {name:sha(inputs/name) for name in INPUTS}:
        raise ValueError(f"Input hash differs for {case['family']}")
    jobs = [(m,fixed) for m in MODIFIERS for fixed in ((True,False) if "truth" in case else (False,))]
    random.Random(case.get("seed",case["family"])).shuffle(jobs)
    result = {k: case[k] for k in ("family","datatype","sites")}
    result.update(generator=case.get("generator","plant"), transfer=case.get("transfer"), fixed={}, search={})
    for m,fixed in jobs:
        result["fixed" if fixed else "search"][m] = fit(binary,case,work,m,fixed)
    return result


def summarize(rows):
    def ratio(a,b):
        return a/b if b else None

    def events(data, name):
        tp, fp, fn = map(int, np.asarray([r[name] for r in data]).sum(axis=0))
        return {"counts":[tp,fp,fn],"recall":ratio(tp,tp+fn),"f1":ratio(2*tp,2*tp+fp+fn)}

    def values(group, modifier):
        search = [r["search"][modifier] for r in group]
        fixed = [r["fixed"][modifier] for r in group]
        good = [r for r in search if r["status"]=="success"]
        result = {"fixed_status":dict(Counter(r["status"] for r in fixed)),
                  "search_status":dict(Counter(r["status"] for r in search))}
        if not good:
            return result
        negative = [r["search"][modifier] for r in group if r["transfer"]==0 and r["search"][modifier]["status"]=="success"]
        return result | {
            "rooted_rf":float(np.mean([r["RF"] for r in good])),
            "unrooted_rf":float(np.mean([r["RF_unrooted"] for r in good])),
            "root_accuracy":float(np.mean([r["root_correct"] for r in good])),
            "T2":events(good,"T"),"D":events(good,"D"),"X":events(good,"X"),
            "negative_family_fp":[sum(r["T"][1]>0 for r in negative),len(negative)],
            "median_resources":{k:median(r[k] for r in good) for k in RESOURCES},
        }

    def paired(group,g,r):
        matched = [row for row in group if all(row[phase][m]["status"]=="success"
                                             for phase in ("fixed","search") for m in (g,r))]
        report = {"complete":len(matched),"scheduled":len(group)}
        if not matched:
            return report
        draws = np.random.default_rng(915031303).integers(len(matched),size=(5000,len(matched)))
        for name,phase,key in (("fixed_ll","fixed","log_sequence"),("unrooted_rf","search","RF_unrooted"),
                               ("rooted_rf","search","RF"),("root_accuracy","search","root_correct")):
            delta=np.array([float(row[phase][r][key])-float(row[phase][g][key]) for row in matched])
            report[name]={"mean":float(delta.mean()),"median":float(np.median(delta)),
                          "ci95":np.quantile(delta[draws].mean(axis=1),[.025,.975]).tolist()}
        return report

    result={}
    for generator in ("gamma","free","free_invariant"):
        for datatype in ("all","dna","aa"):
            group=[row for row in rows if row["generator"]==generator and (datatype=="all" or row["datatype"]==datatype)]
            result[generator+"_"+datatype]={"methods":{m:values(group,m) for m in MODIFIERS},
                "paired":{r:paired(group,g,r) for g,r in (MODIFIERS[:2],MODIFIERS[2:])}}
    return result


WAG = wag_matrix()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("--aioi",required=True,type=Path)
    parser.add_argument("--plant",action="store_true")
    args=parser.parse_args()
    work,binary=args.work.resolve(),args.aioi.resolve()
    work.mkdir()
    design=read(DESIGN)
    if args.plant:
        # Extract only the existing registered positive block of interest.
        cases=[c for c in prepare_plant(work,read(PLANT_DESIGN)) if c["family"]=="dodder-CYP81Q"]
        assert len(cases)==1
        cases=[c|{"base":c["model"].split("+")[0]} for c in cases]
    else:
        cases=[generate(g,group,i,design,work) for group,g in enumerate(design["generators"])
               for i in range(design["families_per_generator"])]
    save(work/"manifest.json",cases)
    rows=[]
    with ThreadPoolExecutor(max_workers=8) as pool,(work/"rows.jsonl").open("w",buffering=1) as ledger:
        for row in pool.map(lambda c:run_family(binary,work,c),cases):
            rows.append(row)
            ledger.write(json.dumps(row,allow_nan=False)+"\n")
            if len(rows)%12==0 or len(rows)==len(cases):
                print(f"{len(rows)}/{len(cases)} families",flush=True)
    summary={"host":platform.platform(),"workers":8,"design_sha256":sha(DESIGN),"source_sha256":sha(Path(__file__)),
             "aioi_sha256":sha(binary),"manifest_sha256":sha(work/"manifest.json"),"rows_sha256":sha(work/"rows.jsonl"),
             "results":rows[0] if args.plant else summarize(rows)}
    save(work/"summary.json",summary)


if __name__=="__main__":
    main()
