"""Matched quartet searches and marker-conditioned diagnostic, with retained histories."""

import argparse
import gzip
import itertools
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
for d in ("natural_hgt_20261111", "generax"):
    sys.path.insert(0, str(HERE.parent / d))
from event_accuracy import native_events, tree_clades
from run_pilot import execute, make_command

OUT = HERE.parents[1] / "docs/validation/empirical-ils-20261119"
TAX = {"H": "g02", "C": "g04", "G": "g01", "O": "g03"}
INNER = {TAX[k] for k in "HCG"}
SPAIR = {TAX[k] for k in "HC"}
ALL = set(TAX.values())


def rooted(pair, other, out="g03"):
    return f"({out}:0.02,({other}:0.02,({pair[0]}:0.02,{pair[1]}:0.02):0.02):0.02);"


def start(ss):
    names = sorted(ss)

    def dist(a, b):
        return sum(s != t for s, t in zip(ss[a], ss[b], strict=True))

    def topology(b):
        p = [names[0], b]
        q = sorted(ALL - set(p))
        return dist(*p) + dist(*q), p, q

    _, p, q = min(topology(i) for i in names[1:])
    return f"(({p[0]}:0.02,{p[1]}:0.02):0.02,({q[0]}:0.02,{q[1]}:0.02):0.02);"


def family(job, models=("DTL", "DTLX")):
    row, binary = job
    kind = row["kind"]
    ss = {TAX[k]: v for k, v in row["seq"].items()}
    modeled = (
        {TAX[k] for k in ("HG" if row["marker_pattern"] == "HG_BCO" else "CG")}
        if kind == "positive"
        else set()
    )
    runs = {}
    target = sorted(modeled)
    jobs = list(
        itertools.product(
            ("normal", "fixed") if target else ("normal",), models
        )
    )
    random.Random(row["id"]).shuffle(jobs)
    with TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "species.nwk").write_text("(O,(G,(H,C)));\n")
        (p / "mapping.tsv").write_text(
            "gene\tspecies\n" + "".join(f"{g}\t{s}\n" for s, g in TAX.items())
        )
        (p / "alignment.fasta").write_text(
            "".join(f">{g}\n{ss[g]}\n" for g in sorted(ss))
        )
        for mode, m in jobs:
            key = mode + "_" + m
            dest = p / key
            dest.mkdir()
            nt = (
                start(ss)
                if mode == "normal"
                else rooted(target, next(iter(INNER - modeled)))
            )
            (p / "initial.nwk").write_text(nt + "\n")
            args = make_command(
                "aioi_" + m,
                {"aioi": binary},
                {"datatype": "dna", "model": "GTR+G4"},
                p,
                dest,
                mode == "fixed",
            )
            resource = execute(list(map(str, args)), dest)
            r = {"resource": resource}
            runs[key] = r
            docfile = dest / "aioi.run.json"
            if (
                resource["limit_reason"]
                or resource["exit_code"] not in (0, 6)
                or not docfile.exists()
            ):
                r.update(
                    status="timeout"
                    if "time" in str(resource["limit_reason"])
                    or "wall" in str(resource["limit_reason"])
                    else "failed",
                    err=(dest / "stderr.log").read_text()[-800:],
                )
                continue
            doc = json.loads(docfile.read_text())
            r["status"] = doc["status"]
            r["scores"] = doc["scores"]
            s = doc.get("search") or {}
            r["evaluations"] = sum(
                s.get(k, 0) for k in ("evaluations", "final_verification_evaluations")
            ) + (doc.get("parameter_diagnostics") or {}).get(
                "diagnostic_evaluations", 0
            )
            assert r["evaluations"] <= 500000
            if r["status"] != "success":
                continue
            rec = doc["outputs"]["reconciliation_document"]
            ev = native_events(rec)
            r["document"] = rec
            r["events"] = ev
            g = next(t for t in rec["trees"] if t["id"] == "G")
            clades = [set(v) for v in tree_clades(g).values()]
            r["any_T2"] = bool(ev["T2"])
            r["any_T"] = bool(ev["T"])
            r["any_X"] = bool(ev["X"])
            if target:
                r["rooted"] = INNER in clades and modeled in clades
                r["unrooted"] = modeled in clades or ALL - modeled in clades
                r["focal_T2"] = any(
                    len(d) == len(t) == 1 and {TAX[d[0]], TAX[t[0]]} == modeled
                    for _, _, d, t in map(json.loads, ev["T2"])
                )
                r["strict_X"] = any(
                    set(u) == INNER and set(v) == SPAIR and set(j) == modeled
                    for u, v, j, _ in map(json.loads, ev["X"])
                )
                if mode == "fixed":
                    assert r["rooted"]
                if r["strict_X"]:
                    assert r["rooted"]
            if m == "DTL":
                assert not r["any_X"]
    return {
        "id": row["id"],
        "kind": kind,
        "tier": row["tier"],
        "pattern": row["marker_pattern"],
        "runs": runs,
    }


def main(binary):
    with ZipFile(OUT / "registry.zip") as z:
        rows = json.loads(z.read("quartets.json"))
    with (
        ProcessPoolExecutor(4) as pool,
        gzip.open(OUT / "histories.jsonl.gz", "xt") as file,
    ):
        for i, r in enumerate(
            pool.map(family, [(x, str(binary.resolve())) for x in rows])
        ):
            file.write(json.dumps(r, separators=(",", ":")) + "\n")
            file.flush()
            if i % 20 == 0:
                print(
                    i,
                    r["id"],
                    {k: v["status"] for k, v in r["runs"].items()},
                    flush=True,
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("binary", type=Path)
    main(p.parse_args().binary)
