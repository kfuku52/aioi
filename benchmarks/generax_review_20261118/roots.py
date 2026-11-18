"""Re-score a fixed candidate pool under two root objectives and GeneRax."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.special import logsumexp
from profiles import server

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "joint_candidate_diagnostics"))
from study import (
    binary_root,
    root_on,
    unroot,
    safe_unquote,
    parse,
    summary,
    make_command,
    execute,
)
import fair_compare as fair
from event_counts import CountInside, shape
from trees import metrics


def checked(args, folder):
    t = execute(list(map(str, args)), folder)
    if t["exit_code"] or t["limit_reason"]:
        raise RuntimeError(
            str(args)
            + "\n"
            + (folder / "stderr.log").read_text()[-1000:]
            + (folder / "stdout.log").read_text()[-1000:]
        )


def rates(model):
    return tuple(model[k] for k in ("duplication", "transfer", "loss"))


def inputs(standing, archive):
    p = json.loads((standing / "protocol.json").read_text())
    rows = json.loads((standing / "results.json").read_text())
    by = {(r["dataset"], r["method"]): r for r in rows}
    tied = 0
    for d in sorted(p["datasets"], key=lambda x: x["id"]):
        pair = [by[d["id"], m] for m in ("aioi_DTL", "GeneRax_DTL")]
        if pair[0]["metrics"]["unrooted_rf"] == pair[1]["metrics"]["unrooted_rf"]:
            if tied == 3:
                continue
            tied += 1
        for r in pair:
            engine = "aioi" if r["method"].startswith("aioi") else "GeneRax"
            key = fair.identity(
                d, r["method"], p["engines"][engine], p["config"], p["host"], 0
            )
            assert (
                fair.cached(Path(r["folder"]), key)["key"] == r["key"]
                and fair.sha(r["tree_path"]) == r["tree_sha256"]
            )
        yield dict(id=d["id"], datatype="dna", model="JC", files=d["paths"], pair=pair)
    src = (
        HERE.parents[1]
        / "docs/validation/joint-candidate-diagnostics-20261113/development-rows.jsonl.gz"
    )
    for line in gzip.open(src, "rt"):
        c = json.loads(line)["case"]
        if c["family"] in {
            "free-" + str(i).zfill(3) for i in (2, 3, 6, 7, 10, 11, 14, 15)
        }:
            assert c["datatype"] == "aa"
            loc = archive / "inputs" / c["family"]
            for name, sha in c["inputs"].items():
                assert fair.sha(loc / name) == sha
            yield dict(
                id=c["family"],
                datatype="aa",
                model="LG",
                files={
                    k: str(loc / name)
                    for k, name in (
                        ("species", "species.nwk"),
                        ("initial", "initial.nwk"),
                        ("mapping", "mapping.tsv"),
                        ("alignment", "alignment.fasta"),
                    )
                },
                truth=c["tree"],
            )


def topo(s):
    return frozenset(summary(parse(binary_root(s)))[2])


def all_roots(tree):
    n, e = unroot(binary_root(tree))
    return [root_on(n, e, i, j) for i, edges in enumerate(e) for j in edges if i < j]


def tiny(args):
    with TemporaryDirectory(dir=args.work) as tmp:
        f = Path(tmp)
        sp = "((A:1,B:1):1,(C:1,D:1):1);"
        (f / "species.nwk").write_text(sp)
        mapping = {i: i for i in "ABCD"}
        (f / "mapping.tsv").write_text(
            "gene\tspecies\n" + "".join(f"{i}\t{i}\n" for i in mapping)
        )
        rr = (0.1, 0.12, 0.2)
        oracle = CountInside(
            sp, mapping, dict(zip(("duplication", "transfer", "loss"), rr))
        )
        found = set()
        totals = []
        errors = []
        for a, b, c, d in [
            ("A", "B", "C", "D"),
            ("A", "C", "B", "D"),
            ("A", "D", "B", "C"),
        ]:
            tree = f"(({a}:1,{b}:1):1,({c}:1,{d}:1):1);"
            roots = all_roots(tree)
            expected = sorted(
                oracle.evaluate(shape(r))["log_likelihood"] for r in roots
            )
            for r in roots:
                key = frozenset(summary(parse(r))[1])
                assert key not in found
                found.add(key)
            for r in [tree, f"(({d}:1,{c}:1):1,({b}:1,{a}:1):1);", *roots]:
                path = f / "gene.nwk"
                path.write_text(r)
                with server(args.server, f, path, "all") as s:
                    observed = sorted(s.values(rr, 0))
                assert len(observed) == 5
                errors.append(max(abs(x - y) for x, y in zip(observed, expected)))
            totals.append(float(logsumexp(expected)))
        assert len(found) == 15 and max(errors) < 1e-8
        return dict(
            unique_rooted=len(found),
            partitions=3,
            roots_each=5,
            max_error=max(errors),
            conditional_mass=np.exp(totals - logsumexp(totals)).tolist(),
        )


def run(c, args):
    with TemporaryDirectory(dir=args.work) as tmp:
        folder = Path(tmp)
        f = folder / "input"
        f.mkdir()
        for key, name in (
            ("species", "species.nwk"),
            ("initial", "initial.nwk"),
            ("mapping", "mapping.tsv"),
            ("alignment", "alignment.fasta"),
        ):
            shutil.copyfile(c["files"][key], f / name)
        lines = (f / "mapping.tsv").read_text().splitlines()
        mapping = dict(
            line.split()
            for line in lines
            if line.split() and line.split() != ["gene", "species"]
        )
        (f / "mapping.json").write_text(json.dumps(mapping))
        bins = {"aioi": args.aioi, "GeneRax": args.generax}
        ordinary = {}
        if "pair" in c:
            for r in c["pair"]:
                ordinary[r["method"]] = Path(r["folder"])
        else:
            for method in ("aioi_DTL", "GeneRax_DTL"):
                dst = folder / method
                dst.mkdir()
                checked(make_command(method, bins, c, f, dst, False), dst)
                ordinary[method] = dst
        native = json.loads((ordinary["aioi_DTL"] / "aioi.run.json").read_text())
        gr = ordinary["GeneRax_DTL"] / "generax/results/family"
        tr = {
            k: binary_root(safe_unquote(t))
            for k, t in (
                ("initial", (f / "initial.nwk").read_text()),
                ("aioi", (ordinary["aioi_DTL"] / "aioi.gene_tree.nwk").read_text()),
                ("GeneRax", (gr / "geneTree.newick").read_text()),
            )
        }
        init = rates(native["model"]["dtl_parameters"])
        gr_saved = gr.joinpath("stats.txt").read_text().splitlines()
        d, l, t = map(float, gr_saved[1].split("=")[1].split())
        gs = (d, t, l)
        truth = binary_root(
            c["truth"] if "truth" in c else Path(c["files"]["truth"]).read_text()
        )
        groups = {}
        for name, tree in tr.items():
            groups.setdefault(topo(tree), []).append(name)
        output = []
        for j, (key, names) in enumerate(groups.items()):
            dest = folder / f"cand{j}"
            dest.mkdir()
            seq = []
            # Retain both original optimized branches and the fixed-tree IQ-TREE refit.
            for k, name in enumerate(names):
                sub = dest / str(k)
                sub.mkdir()
                treepath = sub / "gene.nwk"
                treepath.write_text(safe_unquote(tr[name]))
                checked(
                    [
                        args.iq,
                        "-te",
                        treepath,
                        "-m",
                        c["model"],
                        "-s",
                        f / "alignment.fasta",
                        "-st",
                        c["datatype"].upper(),
                        "-nt",
                        "1",
                        "-n",
                        "0",
                        "--keep-ident",
                        "-pre",
                        sub / "iq",
                        "-seed",
                        "1",
                    ],
                    sub,
                )
                for tree in [tr[name], binary_root((sub / "iq.treefile").read_text())]:
                    assert topo(tree) == key
                    treepath.write_text(tree)
                    checked(
                        [
                            args.aioi,
                            "evaluate",
                            "--species-tree",
                            f / "species.nwk",
                            "--mapping",
                            f / "mapping.tsv",
                            "--gene-tree",
                            treepath,
                            "--alignment",
                            f / "alignment.fasta",
                            "--model",
                            c["model"],
                            "--datatype",
                            c["datatype"],
                            "--reconciliation",
                            "none",
                            "--parameter-mode",
                            "fixed",
                        ],
                        sub,
                    )
                    seq.append(
                        (
                            json.loads((sub / "stdout.log").read_text())["scores"][
                                "log_sequence"
                            ],
                            tree,
                        )
                    )
            sl, tree = max(seq, key=lambda x: x[0])
            treepath = dest / "sequence.nwk"
            treepath.write_text(tree)
            with server(args.server, f, treepath, "all") as s:
                shared = s.values((0.1, 0.1, 0.2), 0)
                fits = {
                    m: max(
                        (
                            s.refit(start, (0, 1, 2), 0, m)
                            for start in ((0.1, 0.1, 0.2), init, (0.01, 0.01, 0.1))
                        ),
                        key=lambda x: x[0],
                    )
                    for m in ("max", "sum")
                }
                same = s.values(fits["max"][1], 0)
                calls = s.calls
            gr_scores = []
            # Evaluate every rooted representative at identical GeneRax starts.
            for ri, root in enumerate(all_roots(tree)):
                for si, start in enumerate(dict.fromkeys(((0.1, 0.1, 0.1), gs))):
                    with TemporaryDirectory(dir=dest) as gtmp:
                        sub = Path(gtmp)
                        (f / "initial.nwk").write_text(safe_unquote(root))
                        cmd = make_command("GeneRax_DTL", bins, c, f, sub, True)
                        for flag, value in zip(
                            ("--dup-rate", "--transfer-rate", "--loss-rate"), start
                        ):
                            cmd[cmd.index(flag) + 1] = str(max(1e-7, value))
                        checked(cmd, sub)
                        g = sub / "generax/results/family"
                        assert topo((g / "geneTree.newick").read_text()) == key
                        a, b = map(
                            float, (g / "stats.txt").read_text().splitlines()[0].split()
                        )
                        gr_scores.append((a + b, a, b, ri, si))
            if "GeneRax" in names:
                a, b = map(float, gr_saved[0].split())
                gr_scores.append((a + b, a, b, -1, -1))
            rf = metrics(parse(truth), parse(tree))["unrooted_rf_normalized"]
            output.append(
                dict(
                    origins=names,
                    RF=rf,
                    sequence=sl,
                    shared_roots=shared,
                    same_phi_sum=float(logsumexp(same)),
                    fits=fits,
                    refit_calls=calls,
                    GeneRax=max(gr_scores),
                    GeneRax_trials=len(gr_scores),
                )
            )
        return dict(
            id=c["id"],
            datatype=c["datatype"],
            model=c["model"],
            ordinary_native_joint=native["scores"]["objective_value"],
            candidates=output,
        )


def main():
    p = argparse.ArgumentParser()
    for k in ("standing", "aioi", "generax", "iq", "server", "work", "archive"):
        p.add_argument("--" + k, type=Path, required=True)
    args = p.parse_args()
    args.work.mkdir(exist_ok=True)
    (args.work / "quartet.json").write_text(json.dumps(tiny(args)))
    cases = list(inputs(args.standing, args.archive))
    assert len(cases) == 20
    with (
        ThreadPoolExecutor(4) as pool,
        gzip.open(args.work / "rows.jsonl.gz", "wt") as out,
    ):
        for row in pool.map(lambda c: run(c, args), cases):
            print(row["id"], flush=True)
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
