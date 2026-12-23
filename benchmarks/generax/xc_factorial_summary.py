"""Verify a completed X × C panel, then write compact cell summaries and print paired effects."""

import argparse
import csv
import hashlib
import itertools
import json
import statistics
from collections import Counter
from pathlib import Path

import numpy as np
import xc_factorial as study

P = study.P
CELLS = list(itertools.product((0, 1), repeat=2))


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def verify_row(r, t, fasta):
    assert r["status"] == "ok" and r["stop"] == "no-improving-conversion-nni"
    assert r["infer_exit"] == r["evaluate_exit"] == 0
    assert r["alignment"] == sha(fasta) and r["start"] == sha(t["start"]+"\n")
    assert [r["eta"], r["mode"]] == P["arms"][r["arm"]]
    study.close(r["score"], r["log_sequence"]+r["log_reconciliation"]+r["correction"])
    assert (r["rf"], r["rooted_rf"]) == study.rf(t["G"], r["estimate"])
    assert r["rss"] > 0 and r["seconds"] > 0
    for prefix in ("x", "support", "c"):
        calls = json.loads(r[prefix+"_events"])
        if prefix == "c":
            best = study.locate(t["C"], calls)
            match = best >= P["iou"]
            assert r["iou"] == (best if t["C"] and r["mode"] == "recurrent" else None)
            if r["mode"] == "control":
                assert not calls and r["correction"] == 0 and r["c_mean"] is None
        else:
            match = t["X"] in calls
            if r["eta"] == 0:
                assert not calls and r["x_mean"] == 0
        tp = int(match)
        assert r[prefix+"_tp"] == tp and r[prefix+"_count"] == len(calls)
        assert r[prefix+"_fp"] == len(calls)-tp
        assert r[prefix+"_fn"] == r["c" if prefix == "c" else "x"]-tp


def load(d):
    m = json.loads((d/"manifest.json").read_bytes())
    assert m["plan"] == study.digest(study.PLAN) and m["exe"] == P["binary_sha256"]
    assert m["driver"] == study.digest(Path(study.__file__))
    for file in ("truth.jsonl", "runs.jsonl", "results.csv", study.PLAN.name):
        assert study.digest(d/file) == m["outputs"][file]
    n = m["replicates"]
    truth = [json.loads(line) for line in (d/"truth.jsonl").read_text().splitlines()]
    rows = [json.loads(line) for line in (d/"runs.jsonl").read_text().splitlines()]
    print("status and stops", Counter((r["status"], r["stop"]) for r in rows))
    with (d/"results.csv").open(newline="") as f:
        for row, raw in zip(csv.DictReader(f), rows, strict=True):
            assert row == {k: "" if v is None else str(v) for k, v in raw.items()}
    index = {(r["rep"], r["x"], r["c"], r["arm"]): r for r in rows}
    assert len(index) == len(rows) == 16*n and len(truth) == 4*n
    for rep in range(n):
        for i, ((x, c), (t, fasta)) in enumerate(study.generate(rep)):
            assert truth[rep*4+i] == dict(rep=rep, x=x, c=c, **t)
            for arm in P["arms"]:
                verify_row(index[rep, x, c, arm], t, fasta)
    return index, n


def ratio(num, den):
    return round(num/den, 6) if den else "NA"


def aggregate(group):
    def values(k):
        return [r[k] for r in group if r[k] is not None]

    def mean(k):
        v = values(k)
        if k == "p_no_c" and v:
            return format(statistics.mean(v), ".6g")
        return ratio(sum(v), len(v))

    result = dict(n=len(group), normal=len(group))
    for kind in ("x", "support", "c"):
        tp, fp, fn = (sum(values(kind+"_"+k)) for k in ("tp", "fp", "fn"))
        result.update({kind+"_"+k: v for k, v in dict(
            any=sum(v > 0 for v in values(kind+"_count")), tp=tp, fp=fp, fn=fn,
            precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn)).items()})
    for metric in ("x_mean", "c_mean", "p_no_c", "iou", "rf", "rooted_rf", "score", "common"):
        result["mean_"+metric.removesuffix("_mean")] = mean(metric)
    result.update(exact_c=values("iou").count(1) if values("iou") else "NA",
                  exact_u=values("rf").count(0), exact_r=values("rooted_rf").count(0),
                  median_s=round(statistics.median(values("seconds")), 7),
                  max_rss_bytes=max(values("rss")), median_rss_bytes=int(statistics.median(values("rss"))),
                  evaluations=sum(values("evaluations")), max_rounds=max(values("rounds")))
    return result


def tabulate(index, n):
    for x, c in CELLS:
        for arm in P["arms"]:
            rows = [index[i, x, c, arm] for i in range(n)]
            for scope in ("all", "terminal", "ancestral"):
                group = rows if scope == "all" else [r for r in rows if r["scope"] == scope]
                if group:
                    yield dict(x=x, c=c, arm=arm, scope=scope, **aggregate(group))


def contrasts(index, n):
    rng = np.random.default_rng(P["bootstrap_seed"])
    # Use one common index matrix for both C states, arms and all outcomes.
    samples = np.hstack([rng.choice(ids, size=(P["bootstrap"], len(ids)))
                         for ids in (np.arange(0, n, 2), np.arange(1, n, 2)) if len(ids)])
    print("C-on minus C-off fit, mean [2.5%,97.5%], negative/positive/tied backgrounds")
    for base in ("DTLX", "DTL"):
        metrics = ["rf", "rooted_rf", "common", "seconds"]
        if base == "DTLX":
            metrics += ["x_fp", "x_tp", "x_mean", "support_fp", "support_tp"]
        for x in (0, 1):
            for k in metrics:
                if x == 0 and k.endswith("_tp"):
                    continue
                delta = [np.array([index[i, x, c, base+"C"][k] - index[i, x, c, base][k]
                                   for i in range(n)]) for c in (0, 1)]
                for label, dif in zip(("C0", "C1", "C1-C0"), [*delta, delta[1]-delta[0]]):
                    if k == "common":
                        dif[abs(dif) <= 1e-7] = 0
                    low, high = np.percentile(dif[samples].mean(axis=1), [2.5, 97.5])
                    print(base, x, k, label, f"{dif.mean():.6f} [{low:.6f},{high:.6f}]",
                          *(int(v.sum()) for v in (dif < 0, dif > 0, dif == 0)))


def resources(index):
    for arm in P["arms"]:
        data = [r for r in index.values() if r["arm"] == arm]
        print(arm, "median s, median and peak RSS, evaluations, maximum rounds",
              statistics.median(r["seconds"] for r in data),
              statistics.median(r["rss"] for r in data), max(r["rss"] for r in data),
              sum(r["evaluations"] for r in data), max(r["rounds"] for r in data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("aggregate", type=Path)
    parser.add_argument("--repeat", type=Path, help="verify a separate rerun, excluding time and RSS")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    index, n = load(args.directory)
    resources(index)
    if args.repeat:
        repeat, count = load(args.repeat)
        assert n == count and index.keys() == repeat.keys()
        for k, row in index.items():
            changed = {f for f in row if row[f] != repeat[k][f]}
            assert changed <= {"rss", "seconds", "infer_seconds", "evaluate_seconds"}, (k, changed)
        print("matched non-resource rows", len(index))
        resources(repeat)
    rows = list(tabulate(index, n))
    with args.aggregate.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    contrasts(index, n)


if __name__ == "__main__":
    main()
