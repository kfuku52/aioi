"""Compare matched native runs against the pre-optimisation event-support release."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import platform
import random
import statistics
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/native_event_support_20261120"))
from inputs import OUT as PANEL, lines, read, sha
from validate import put_inputs
from latest_six_refresh import command
from resources import measure


def scientific(run):
    assert run["status"] == "success"
    outputs = run["outputs"]
    for field in ("representative_reconciliation", "reconciliation_document"):
        document = outputs.get(field)
        if document:
            document["provenance"].pop("software_version")
    return [run["model"], run["scores"], run["reconciliation_state"],
            run["reconciliation_state_sha256"], run["search"]["evaluations"], outputs]


def paired(case, record, config, binaries, mode, index, repetitions=1):
    with TemporaryDirectory(prefix="aioi-root-pair-") as tmp:
        directory = Path(tmp)
        inputs = put_inputs(directory, case)
        state = record["state"]
        (directory / "gene").write_text(state["gene_tree"])
        (directory / "species").write_text(state["species_tree"])
        rates = {k: state[k] for k in ("duplication", "transfer", "loss")}
        (directory / "rates").write_text(json.dumps(rates))
        samples = []
        for rep in range(repetitions):
            pair, payload = {}, {}
            arms = list(binaries)
            if (index + rep) % 2:
                arms.reverse()
            for arm in arms:
                dest = directory / arm
                dest.mkdir(exist_ok=True)
                if mode == "search":
                    # Use the original input tree and species tree for ordinary search.
                    Path(inputs["species"]).write_text(case["species"] + "\n")
                    args = command(dict(paths=inputs, model="JC"), "aioi_DTLX",
                                   {"path": str(binaries[arm])}, config, dest)
                    output = dest / "aioi.run.json"
                else:
                    args = [binaries[arm], "evaluate", "--species-tree", directory / "species",
                            "--gene-tree", directory / "gene", "--alignment", inputs["alignment"],
                            "--mapping", inputs["mapping"], "--dtl-parameters", directory / "rates",
                            "--datatype", "dna", "--model", "JC", "--parameter-mode", "fixed",
                            "--reconciliation", "DTLX", "--x-rate", "fixed:" + str(state["eta"]),
                            "--origin", state["origin"], "--ascertainment",
                            "at-least-one" if state["ascertainment"] else "none",
                            "--traceback-mode", "viterbi_derivation", "--support-draws",
                            "1024" if mode == "1024" else "256"]
                    if mode == "audit":
                        args += ["--event-support", "dtx"]
                    output = dest / "out"
                pair[arm] = measure(args, dest / "out", dest / "err")
                payload[arm] = scientific(read(output))
            assert payload["before"] == payload["after"], (case["family"], mode)
            if mode == "audit":
                calls = payload["after"][-1]["observable_event_support"]["calls"]
                votes = {json.dumps(c["feature"], separators=(",", ":")): c["votes"] for c in calls}
                assert votes == record["mixed_votes"]
            samples.append(pair)
        return dict(family=case["family"], mode=mode, samples=samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["audit", "timing"])
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    config = read(PANEL / "protocol.json")
    assert sha(PANEL / "inputs.jsonl.gz") == config["input_sha256"]
    summary = read(PANEL / "independent.json")
    assert sha(PANEL / "independent-families.jsonl.gz") == summary["rows_sha256"]
    assert sha(args.before) == summary["binary"]["executable_sha256"]
    assert platform.system() == "Darwin"  # wait4 reports RSS in bytes here
    binaries = {"before": args.before.resolve(), "after": args.after.resolve()}
    states = {r["family"]: r for r in lines(PANEL / "independent-families.jsonl.gz")}
    cases = sorted(lines(PANEL / "inputs.jsonl.gz"), key=lambda r: r["family"])
    def run(case, mode, i, repeats=1):
        return paired(case, states[case["family"]], config["cfg"], binaries, mode, i, repeats)
    if args.phase == "audit":
        with ThreadPoolExecutor(6) as pool:
            rows = list(pool.map(lambda pair: run(pair[1], "audit", pair[0]), enumerate(cases)))
        assert len(rows) == 600
    else:
        selected = [c for c in cases if int(c["family"].rsplit("-", 1)[1]) < 4]
        assert len(selected) == 48
        random.Random(20261120).shuffle(selected)
        rows = []
        for mode in ("256", "1024", "search"):
            run(selected[0], mode, 0)
            rows.extend(run(case, mode, i, 1 if mode == "search" else 3)
                        for i, case in enumerate(selected))
    args.output.mkdir(parents=True, exist_ok=True)
    archive = args.output / (args.phase + "-rows.json.gz")
    archive.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), mtime=0))
    result = dict(rows=len(rows), matched_pairs=sum(len(r["samples"]) for r in rows),
                  binaries={a: sha(p) for a, p in binaries.items()}, platform=platform.platform(),
                  paired_rows_sha256=sha(archive), source_sha256=sha(Path(__file__)))
    if args.phase == "timing":
        result["by_mode"] = {}
        for mode in ("256", "1024", "search"):
            group = [r for r in rows if r["mode"] == mode]
            result["by_mode"][mode] = {}
            for arm in binaries:
                samples = [s[arm] for r in group for s in r["samples"]]
                result["by_mode"][mode][arm] = dict(
                    wall_s=sum(s["wall"] for s in samples), cpu_s=sum(s["cpu"] for s in samples),
                    median_peak_mib=statistics.median(s["rss"] for s in samples)/2**20)
    (args.output / (args.phase + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
