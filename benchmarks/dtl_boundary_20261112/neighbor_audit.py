"""Inspect the actual NNI/SPR shortlist at the returned DTL state."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from zipfile import ZipFile

from development import HERE, checked_extract, execute, sha

FIELDS = ("reachable", "rooted_reachable", "reachable_finite", "ordinary_shortlist_matches",
          "boundary_shortlist_matches")


def prepare(archive, destination):
    assert sha(archive) == json.loads(archive.with_name("execution-audit.json").read_text())["sha256"]
    with ZipFile(archive) as zipped:
        results = {r["family"]: r["methods"] for r in map(json.loads, zipped.read("results.jsonl").splitlines())}
        cases = json.loads(zipped.read("manifest.json"))["cases"]
        for case in cases:
            name = case["family"]
            folder = destination / name
            folder.mkdir()
            files = [("inputs", path, case["inputs"][path], path)
                     for path in ("species.nwk", "mapping.tsv", "alignment.fasta")]
            for model in ("DL", "DTL"):
                measurement = results[name][f"aioi_{model}"]
                files.append((f"results/{name}/aioi_{model}", "aioi.gene_tree.nwk",
                              measurement["gene_tree_sha256"], f"{model}.nwk"))
                if model == "DTL":
                    files.append((f"results/{name}/aioi_{model}", "aioi.run.json",
                                  measurement["history_sha256"], "DTL.json"))
            for prefix, name_in, expected, name_out in files:
                location = f"{prefix}/{name_in}" if prefix != "inputs" else f"inputs/{name}/{name_in}"
                checked_extract(zipped, location, folder / name_out, expected)
    return [c["family"] for c in cases]


def inspect(helper, root, family):
    folder = root / family
    files = ("species.nwk", "mapping.tsv", "alignment.fasta", "DTL.nwk", "DL.nwk", "DTL.json")
    timing = execute([str(helper), *(str(folder / p) for p in files)], folder)
    status = next(iter(timing["limit_reason"]), "success" if timing["exit_code"] == 0 else "failed")
    row = {"family": family, "status": status, **timing}
    if status == "success":
        row.update(json.loads((folder / "stdout.log").read_text()))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("identity_summary", type=Path)
    parser.add_argument("helper", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir()
    misses = {row["family"] for row in json.loads(args.identity_summary.read_text())["verified_misses"]}
    families = prepare(args.archive, output)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda f: inspect(args.helper.resolve(), output, f), families))
    (output / "rows.jsonl").write_text("".join(json.dumps(r, allow_nan=False) + "\n" for r in rows))
    primary = [r for r in rows if r["family"] in misses]
    recovered = [r["family"] for r in primary if r["status"] == "success"
                 and not r["ordinary_shortlist_matches"] and r["boundary_shortlist_matches"]]
    summary = {
        "all_status": dict(Counter(r["status"] for r in rows)), "primary": primary,
        "primary_with": {key: sum(r.get(key, 0) > 0 for r in primary) for key in FIELDS},
        "novel_shortlist_matches": recovered, "advance": len(recovered) >= 2,
        "hashes": {"archive": sha(args.archive), "identity_summary": sha(args.identity_summary),
                   "helper": sha(args.helper), "source": sha(HERE / "neighbor_audit.cpp"),
                   "design": sha(HERE / "neighbor_design.json"), "script": sha(Path(__file__))},
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
