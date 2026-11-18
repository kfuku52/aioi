"""Instrument exact seed identity and exclusive CPU, or time the isolated seed change."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import execute


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clean(value):
    if isinstance(value, dict):
        return {
            k: clean(v)
            for k, v in value.items()
            if k
            not in {
                "sequence_seed_physical_evaluations",
                "cache",
                "accounting_limit_bytes",
            }
        }
    if isinstance(value, list):
        return list(map(clean, value))
    return value


def run(row, binary, temp, extra=()):
    cmd = json.loads((Path(row["folder"]) / "command.json").read_text())
    cmd[0] = binary
    with TemporaryDirectory(dir=temp) as dest:
        folder = Path(dest)
        cmd[cmd.index("--prefix") + 1] = str(folder / "aioi")
        for flag, value in extra:
            if flag in cmd:
                cmd[cmd.index(flag) + 1] = value
            else:
                cmd.extend([flag, value])
        used = execute(cmd, folder)
        stderr = (folder / "stderr.log").read_text()
        result = dict(
            measurement=used,
            stderr=stderr[-1000:] if used["exit_code"] not in (0, 6) else None,
        )
        record = folder / "aioi.run.json"
        if not record.exists():
            return result
        doc = json.loads(record.read_text())
        fields = (
            "model",
            "scores",
            "search",
            "outputs",
            "solver",
            "parameter_diagnostics",
            "seed_diagnostics",
            "dtlx_initialization",
            "status",
            "root_support",
            "reconciliation_state",
            "reconciliation_state_sha256",
            "substitution_Q",
        )
        science = clean({field: doc[field] for field in fields})
        result.update(
            science=digest(json.dumps(science, sort_keys=True).encode()),
            trace=digest((folder / "aioi.search.jsonl").read_bytes()),
            tree=digest((folder / "aioi.gene_tree.nwk").read_bytes()),
            logical=doc["search"]["evaluations"],
            physical=(doc["seed_diagnostics"] or {}).get(
                "sequence_seed_physical_evaluations"
            ),
        )
        seed = [
            line.split(" ", 5)[1:]
            for line in stderr.splitlines()
            if line.startswith("SEED ")
        ]
        result["seed"] = [
            dict(
                cap=s[0],
                evaluations=s[1],
                stop=s[2],
                score=s[3],
                tree=digest(s[4].encode()),
            )
            for s in seed
        ]
        stall = [
            line.split()[1:]
            for line in stderr.splitlines()
            if line.startswith("STALL ")
        ]
        result["stall"] = list(map(float, stall[-1])) if stall else None
        return result


def main():
    p = argparse.ArgumentParser()
    for name in ("base", "work"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=["probe", "timing", "guards", "parity"])
    args = p.parse_args()
    rows = json.loads((args.base.parent / "five-standing/results.json").read_text())
    dtlx = sorted(
        (r for r in rows if r["method"] == "aioi_DTLX"), key=lambda r: r["dataset"]
    )
    first = {}
    for r in dtlx:
        first.setdefault(r["family"], r["dataset"])
    assert len(first) == 20 and len(dtlx) == 112
    selected = [r for r in dtlx if r["dataset"] in first.values()]

    def measure(row, repeat):
        ids = ["release", "seed"] if repeat % 2 == 0 else ["seed", "release"]
        result = {}
        for engine in ids:
            binary = (args.base if engine == "release" else args.work / "seed") / "aioi"
            result[engine] = run(row, binary, args.work)
        return result

    with gzip.open(args.work / (args.mode + ".jsonl.gz"), "wt") as out:

        def emit(r, **data):
            out.write(
                json.dumps(
                    dict(
                        dataset=r["dataset"],
                        family=r["family"],
                        method=r["method"],
                        leaves=r["genes"],
                        **data,
                    )
                )
                + "\n"
            )
            out.flush()

        if args.mode == "probe":
            tasks = dtlx + [
                r
                for r in rows
                if r["method"] in ("aioi_DL", "aioi_DTL")
                and r["dataset"] in first.values()
            ]
            with ThreadPoolExecutor(4) as pool:
                for r, result in zip(
                    tasks,
                    pool.map(
                        lambda r: run(r, args.work / "probe/aioi", args.work), tasks
                    ),
                ):
                    emit(r, result=result)
        elif args.mode == "parity":

            def compare(row):
                extra = [("--traceback-mode", "viterbi_derivation")]
                return {
                    e: run(row, b, args.work, extra)
                    for e, b in (
                        ("release", args.base / "aioi"),
                        ("seed", args.work / "seed/aioi"),
                    )
                }

            with ThreadPoolExecutor(4) as pool:
                for row, pair in zip(dtlx, pool.map(compare, dtlx)):
                    emit(row, runs=pair)
        elif args.mode == "timing":
            for i, r in enumerate(selected):
                for rep in range(6):
                    emit(r, rep=rep, runs=measure(r, (i + rep) % 2))
        else:
            for i, (name, extra) in enumerate(
                [
                    ("default-trace", [("--traceback-mode", "viterbi_derivation")]),
                    ("different-seed-caps", [("--max-evaluations", "40000")]),
                    ("tight", [("--max-evaluations", "300")]),
                    ("progress", [("--progress-log", "PROGRESS")]),
                    ("memory", [("--memory-limit", "1GiB")]),
                    ("nonJC", [("--model", "HKY")]),
                ]
            ):
                with TemporaryDirectory() as tmp:
                    pair = {}
                    for e, exe in (
                        ("release", args.base / "aioi"),
                        ("seed", args.work / "seed/aioi"),
                    ):
                        options = [
                            (k, str(Path(tmp) / e) if v == "PROGRESS" else v)
                            for k, v in extra
                        ]
                        pair[e] = run(selected[0], exe, args.work, options)
                    emit(selected[0], control=name, runs=pair)


if __name__ == "__main__":
    main()
