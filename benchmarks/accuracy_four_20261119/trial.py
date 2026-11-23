"""Run the preregistered paired accuracy trials in isolated family directories."""

import argparse
import gzip
import json
import random
import signal
import sys
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from common import HERE, ROOT, Ledger, generate, native, output, race, score_tree, sha

# isort: split
from cohort import generax_events
from rate import integrate
from run import DESIGN, counts, make_command, prepare_plant

sys.path.insert(0, str(HERE.parent / "transfer_history_diagnostics"))


def run_arm(fn):
    ledger = Ledger()

    def expired(*_):
        raise TimeoutError("180-second whole-arm deadline")

    signal.signal(signal.SIGALRM, expired)
    # Child processes are reaped by execute's own deadline. The outer alarm also
    # covers in-process posterior and bootstrap stages.
    signal.setitimer(signal.ITIMER_REAL, 181)
    try:
        row = fn(ledger)
        if ledger.stats()["wall"] > 180:
            raise TimeoutError("180-second whole-arm deadline")
    except (
        AssertionError,
        ArithmeticError,
        KeyError,
        IndexError,
        RuntimeError,
        OSError,
        ValueError,
    ) as exc:
        row = {
            "status": "timeout" if isinstance(exc, TimeoutError) else "failed",
            "error": traceback.format_exc(limit=5),
        }
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return row | {"resources": ledger.stats()}


def gene(cfg, case, inp, dest, ledger):
    eventsdir = dest / "generax/reconciliations"
    ledger.run(make_command("GeneRax_DTL", cfg, case, inp, dest, False), dest)
    events = generax_events(
        eventsdir / "family_reconciliated.xml", eventsdir / "family_eventCounts.txt"
    )
    tree = (dest / "generax/results/family/geneTree.newick").read_text()
    return dict(
        status="success",
        tree=tree,
        events={k: events[k] for k in ("D", "T2")},
        **{
            k: counts(Counter(case["truth"][k]), Counter(events[k]))
            for k in ("D", "T2")
        },
        **score_tree(tree, case),
    )


def family(job):
    opt, group, i, data = job
    with TemporaryDirectory(dir=opt["scratch"]) as tmp:
        root = Path(tmp)
        inp = root / "input"
        if data is None:
            inp.mkdir()
            case = generate(group, i, inp)
        else:
            case, path = data
            inp = Path(path)
        assert all(sha(inp / k) == v for k, v in case["inputs"].items())
        rows = {}
        mode = opt["mode"]
        if mode == "D":
            from coding import compare

            return compare(opt, case, inp, root, i, group, run_arm)

        def one(name, fn):
            dest = root / name
            dest.mkdir()
            rows[name] = run_arm(lambda led: fn(dest, led))

        if mode in ("A", "ABC", "yeast"):
            arms = ["ordinary", "double", "race"]
            random.Random(i + 881 * group).shuffle(arms)
        else:
            arms = ["ordinary"]
        for arm in arms:
            one(
                arm,
                lambda dest, led, arm=arm: (
                    output(native(opt, case, inp, dest / "dtl", led), case)
                    if arm == "ordinary"
                    else race(opt, case, inp, dest, led, arm == "double")
                ),
            )
        base = rows["ordinary"]
        if mode in ("ABC", "BC", "C", "plant", "B"):
            if mode not in ("B",):

                def marginal(dest, led):
                    led.inherit(base["resources"])
                    estimates = integrate(base, inp, audit=mode != "plant" and i == 0)
                    return {"status": "success", **estimates}

                if base["status"] == "success":
                    one("rates", marginal)
                else:
                    rows["rates"] = {
                        "status": "missing",
                        "reason": "ordinary fit incomplete",
                    }
            if mode in ("ABC", "BC", "B"):
                from pool import compare

                if base["status"] == "success":
                    one(
                        "pool",
                        lambda dest, led: compare(opt, case, inp, dest, base, led),
                    )
                else:
                    rows["pool"] = {
                        "status": "missing",
                        "reason": "ordinary fit incomplete",
                    }
        if mode in ("ABC", "A", "BC", "B", "C") and opt["comparator"]:
            one("GeneRax", lambda dest, led: gene(opt, case, inp, dest, led))
        if mode == "plant":
            case = case | {
                "gene_species": json.loads((inp / "mapping.json").read_text())
            }
        return {"case": case, "runs": rows}


def main():
    p = argparse.ArgumentParser()
    for key in ("aioi", "generax", "iq", "scratch", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument(
        "--mode",
        choices=["A", "B", "C", "BC", "ABC", "D", "yeast", "plant"],
        required=True,
    )
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--n", type=int, default=24)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--comparator", action="store_true")
    args = p.parse_args()
    opt = vars(args).copy()
    opt["GeneRax"] = args.generax
    tasks = []
    with TemporaryDirectory(dir=args.scratch) as directory:
        if args.mode == "plant":
            cases = prepare_plant(Path(directory), json.loads(DESIGN.read_text()))
            tasks = [
                (opt, 0, i, (case, Path(directory) / "inputs" / case["family"]))
                for i, case in enumerate(cases)
            ]
        elif args.mode == "yeast":
            with ZipFile(
                ROOT / "docs/validation/yeast-duplication-20261111/pilot-inputs.zip"
            ) as z:
                cases = json.loads(z.read("manifest.json"))["families"]
                for i, case in enumerate(cases):
                    for name in case["inputs"]:
                        z.extract(case["family"] + "/" + name, directory)
                    tasks.append((opt, 0, i, (case, Path(directory) / case["family"])))
        else:
            tasks = [
                (opt, g, i, None)
                for i in range(args.start, args.start + args.n)
                for g in range(2)
            ]
        with (
            ProcessPoolExecutor(args.workers) as pool,
            gzip.open(args.out, "xt") as out,
        ):
            for row in pool.map(family, tasks):
                out.write(json.dumps(row, allow_nan=False) + "\n")
                out.flush()
                print(
                    row["case"]["family"],
                    {k: v["status"] for k, v in row["runs"].items()},
                    flush=True,
                )


if __name__ == "__main__":
    main()
