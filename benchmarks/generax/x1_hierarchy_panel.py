"""Learn on separate simulated families and audit sensitivity on archived six-copy controls."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import conversion_tree as sim
from x1_fit_prior import train
from x1_posterior_check import EXAMPLES, enumerate_model

SUITE = Path(__file__).with_name("x1_hierarchy_20261223.json")
CFG = json.loads(SUITE.read_bytes())


def manifest(exe):
    files = (SUITE, EXAMPLES / "beta.json", EXAMPLES / "dtl.json")
    return {**sim.provenance(exe), **{f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def calls(report):
    assert report["sample"]["threshold"] == CFG["threshold"]
    return {tuple("".join(v) for v in c["feature"][1:]) for c in report["sample"]["calls"]}


def check(exe, directory, catalog, mapping, pool, data, curve):
    group = sim.CFG["mappings"].index(mapping)
    base = "beta" if group == 0 else "dtl"
    idx = {i: j for j, g in enumerate(sim.GROUPS) for i in g}
    cat = json.loads((catalog / (mapping + ".json")).read_text())
    forward = sim.distribution(cat)

    def distribution(eta):
        w = np.array([p * eta**len(x) * (1-eta)**m for _, _, x, m, p in forward])
        return np.cumsum(w/w.sum())

    def scores(path):
        def evaluate(j):
            v = sim.native(exe, mapping, sim.GROUPS[j][0], None, extra=[
                "--x-posterior", str(path), "--x-draws", str(CFG["draws"]),
                "--support-seed", str(CFG["seed"]+j)])
            return v["x1_posterior"]
        return list(pool.map(evaluate, range(105)))

    shared = {"background": "dtl", "components": [
        dict(weight=.5 if i == 0 else .05, within=i/10, mixed=i/10, slope=0)
        for i in range(11)]}
    shared_path = directory / (mapping + "-shared.json")
    shared_path.write_text(json.dumps(shared))
    baseline = scores(shared_path)
    initial = scores(EXAMPLES / (base + ".json"))
    rng = np.random.default_rng([CFG["seed"], group])
    training = CFG["training"]
    cdfs = [distribution(e) for e in training["eta_cycle"]]
    sample, common = [], []
    for i in range(training["per_mapping"]):
        _, g, _, _, _ = forward[np.searchsorted(cdfs[i % len(cdfs)], rng.random())]
        sample.append(initial[idx[g]])
        common.append(baseline[idx[g]])
    common_path = directory / (mapping + "-common-prior.json")
    common_path.write_text(json.dumps(train(common, training["em_strength"]), indent=2))
    common_fit = scores(common_path)
    prior = train(sample, training["em_strength"])
    path = directory / (mapping + "-prior.json")
    path.write_text(json.dumps(prior, indent=2))
    learned = scores(path)
    # Independent full-support enumeration removes sampling noise at the threshold.
    exact = {}
    for name, design in [("shared", shared), ("trained", prior)]:
        _, hist, hits = enumerate_model(cat, mapping, design)
        exact[name] = [{b: v/t for b, v in h.items() if v}
                       for t, h in zip(hist.sum(axis=1), hits)]
    if mapping in CFG["scope_check"]["mappings"]:
        scope_check(directory, mapping, cat, exact)
    rows = []
    for flag, eta in enumerate(sim.CFG["eta"]):
        cdf = distribution(eta)
        draws = [r for r in data if r["mapping"] == mapping and float(r["eta"]) == eta
                 and float(r["prior"]) == 0 and int(r["length"]) == 0]
        assert len(draws) == sim.CFG["replicates"]
        for r in draws:
            rep = int(r["rep"])
            rng = np.random.default_rng([sim.CFG["seed"], group, flag, rep])
            h, g, x, _, _ = forward[np.searchsorted(cdf, rng.random(), side="right")]
            assert (h, g, len(x)) == tuple(int(r[k]) for k in ["true_H", "true_G", "true_X"])
            j = idx[int(r["winner"])]
            for mode, v in (("original", None), ("shared", baseline[j]),
                            ("common_fit", common_fit[j]), ("example", initial[j]), ("trained", learned[j])):
                tp = int(r["correct_calls"]) if v is None else len(calls(v) & set(x))
                fp = int(r["false_calls"]) if v is None else len(calls(v) - set(x))
                mean = float(r["mean_X"]) if v is None else v["expected_X"]
                rows.append(dict(mapping=mapping, eta=eta, rep=rep, mode=mode, truth=len(x),
                                 mean=mean, mae=abs(mean-len(x)), tp=tp, fp=fp, fn=len(x)-tp))
            for mode, supports in exact.items():
                scores_at_j = supports[j]
                called = {b for b, s in scores_at_j.items() if s >= CFG["threshold"]}
                tp = len(called & set(x))
                fp = len(called - set(x))
                mean = sum(scores_at_j.values())
                native = (baseline if mode == "shared" else learned)[j]
                assert abs(native["expected_X"] - mean) < 1e-8
                rows.append(dict(mapping=mapping, eta=eta, rep=rep, mode=mode+"_exact",
                                 truth=len(x), mean=mean, mae=abs(mean-len(x)),
                                 tp=tp, fp=fp, fn=len(x)-tp))
                for b, s in scores_at_j.items():
                    curve[mode].append((round(float(s), 10), int(b in x)))
    return rows


def scope_check(directory, mapping, cat, models):
    """Average over every forward history under a known pair of rates on true unrooted G."""
    with (directory / (mapping+"-scope.csv")).open("x") as f:
        w = csv.writer(f)
        w.writerow(["within", "mixed", "mode", "truth", "mean", "tp", "fp", "max_support"])
        for within, mixed in CFG["scope_check"]["within_mixed"]:
            known = {"background": "dtl", "components": [
                dict(weight=1, within=within, mixed=mixed, slope=0)]}
            _, hist, hits = enumerate_model(cat, mapping, known)
            mass = hist.sum(axis=1)
            oracle = [{b: v/t for b, v in h.items()} for t, h in zip(mass, hits)]
            truth = (hist @ np.arange(3)).sum() / mass.sum()
            for mode, supports in {**models, "oracle": oracle}.items():
                avg = tp = fp = peak = 0.
                for j, scores in enumerate(supports):
                    p = mass[j] / mass.sum()
                    avg += p * sum(scores.values())
                    peak = max(peak, max(scores.values(), default=0.))
                    for b, v in scores.items():
                        if v >= CFG["threshold"]:
                            hit = oracle[j].get(b, 0.)
                            tp += p * hit
                            fp += p * (1 - hit)
                if mode == "oracle":
                    assert abs(avg - truth) < 1e-10
                w.writerow([within, mixed, mode, truth, avg, tp, fp, peak])


def ranking(rows, curve, directory):
    """Integrate precision over recall, including unreachable true events in the denominator."""
    from itertools import groupby
    reference = [r for r in rows if r["mode"] == "original"]
    n = sum(r["truth"] for r in reference)
    target = sum(r["tp"] for r in reference)
    for mode, trials in curve.items():
        ap = 0.
        tp = fp = 0
        matched = None
        with (directory / (mode+"-curve.csv")).open("x") as f:
            w = csv.writer(f)
            w.writerow(["support", "tp", "fp"])
            for s, group in groupby(sorted(trials, reverse=True), key=lambda x: x[0]):
                hits = [y for _, y in group]
                tp += sum(hits)
                fp += len(hits) - sum(hits)
                ap += sum(hits) / n * tp / (tp+fp)
                w.writerow([s, tp, fp])
                if matched is None and tp >= target:
                    matched = (s, tp, fp)
        print(mode, "AP", ap, "first threshold reaching", target, matched, flush=True)


def uncertainty(rows):
    # Resample matched OGs within mapping and generating rate. Training is held fixed.
    rng = np.random.default_rng(CFG["seed"])
    for mode in ("original", "shared"):
        totals = np.zeros((10000, 3))
        for mapping in sim.CFG["mappings"]:
            for eta in sim.CFG["eta"]:
                def arm(m):
                    return {r["rep"]: r for r in rows if r["mapping"] == mapping
                            and r["eta"] == eta and r["mode"] == m}
                a, b = arm(mode), arm("trained")
                assert a.keys() == b.keys()
                pairs = np.array([(a[i]["truth"], b[i]["tp"]-a[i]["tp"], b[i]["fp"]-a[i]["fp"])
                                  for i in a])
                totals += pairs[rng.integers(len(pairs), size=(len(totals), len(pairs)))].sum(axis=1)
        print(mode, "to trained, 95% paired differences (recall, FP)",
              np.quantile(totals[:, 1]/totals[:, 0], [.025, .975]),
              np.quantile(totals[:, 2], [.025, .975]))


def report(directory, rows):
    with (directory / "results.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    for key in dict.fromkeys((r["mapping"], r["eta"], r["mode"]) for r in rows):
        a = [r for r in rows if (r["mapping"], r["eta"], r["mode"]) == key]
        print(*key, len(a), *[round(np.mean([r[k] for r in a]), 4) for k in ["truth", "mean", "mae"]],
              *[sum(r[k] for r in a) for k in ["tp", "fp", "fn"]], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    args = p.parse_args()
    directory = args.directory.resolve()
    directory.mkdir()
    with (args.catalog / "draws.csv").open() as f:
        data = list(csv.DictReader(f))
    exe = args.aioi.resolve()
    source = json.loads((args.catalog / "manifest.json").read_text())
    info = manifest(exe)
    if source["suite"] != info["suite"]:
        raise ValueError("Input catalog was built for a different suite")
    info["source"] = source
    (directory / "manifest.json").write_text(json.dumps(info))
    curve = {"shared": [], "trained": []}
    with ThreadPoolExecutor(4) as pool:
        rows = [r for mapping in sim.CFG["mappings"]
                for r in check(exe, directory, args.catalog, mapping, pool, data, curve)]
    report(directory, rows)
    ranking(rows, curve, directory)
    uncertainty(rows)


if __name__ == "__main__":
    main()
