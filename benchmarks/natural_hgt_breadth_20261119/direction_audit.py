"""Audit direction changes using archived normal searches and hash-verified DTLX tracebacks."""

import argparse
import gzip
import hashlib
import io
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from Bio import Phylo

HERE = Path(__file__).resolve().parent
V = HERE.parents[1] / "docs/validation"
sys.path[:0] = [str(HERE.parent / name) for name in ("natural_hgt_20261111", "generax")]
from event_accuracy import native_events, tree_clades
from report_pilot import score
from run_pilot import execute, make_command


def digest(data):
    return hashlib.sha256(data).hexdigest()


def topology(newick):
    tree = Phylo.read(io.StringIO(newick), "newick")
    leaves = frozenset(t.name for t in tree.get_terminals())
    clades = {
        frozenset(t.name for t in node.get_terminals())
        for node in tree.get_nonterminals()
    }
    split = sorted(sorted(t.name for t in c.get_terminals()) for c in tree.root.clades)
    assert len(split) == 2 and len(leaves) == len(tree.get_terminals())
    edges = {
        frozenset((clade, leaves - clade))
        for clade in clades
        if 1 < len(clade) < len(leaves) - 1
    }
    return leaves, clades, split, edges


def rescore(case, arm, method):
    decoded = [json.loads(e) for e in arm["events"]]
    ev = [{"genes": r, "donor": d, "recipient": t} for _, r, d, t in decoded]
    assert arm["status"] == "success"
    assert (
        score(case, {"status": "success", "method": method, "transfers": ev})
        == arm["score"]
    )
    return decoded


def replay(job):
    case, arm, archive, binary = job
    with TemporaryDirectory() as temp, ZipFile(archive) as bundle:
        root = Path(temp)
        for name, checksum in case["inputs"].items():
            data = bundle.read(f"{case['family']}/{name}")
            assert digest(data) == checksum
            (root / name).write_bytes(data)
        out = root / "out"
        out.mkdir()
        cmd = make_command("aioi_DTLX", {"aioi": binary}, case, root, out, False)
        timing = execute(cmd, out, wall_limit=180)
        assert timing["exit_code"] == 0 and not timing["limit_reason"], timing
        doc = json.loads((out / "aioi.run.json").read_text())
        rec = doc["outputs"]["reconciliation_document"]
        history_hash = digest(json.dumps(rec, sort_keys=True).encode())
        assert doc["status"] == "success" and history_hash == arm["history_sha256"], (
            case["family"]
        )
        assert doc["outputs"]["gene_tree_newick"] == arm["tree"]
        events = native_events(rec)
        assert sorted(events["T2"]) == sorted(arm["events"])
        byid = {t["id"]: t for t in rec["trees"]}
        root_splits = {}
        for k in ("H", "G"):
            t = byid[k]
            clades = tree_clades(t)
            root_node = next(n for n in t["nodes"] if n["id"] == t["root"])
            root_splits[k] = sorted([list(clades[c]) for c in root_node["children"]])
        return case["family"], {
            "history_sha256": history_hash,
            "copy_tree_root": root_splits["H"],
            "sequence_tree_root": root_splits["G"],
            "x_blocks": [json.loads(x) for x in events["X"]],
            "map": case["gene_species"],
            "recipient_genes": case["recipient_genes"],
            "target_donor": case["donor_species"],
            "target_recipient": case["recipient_species"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    binary = args.aioi.resolve()
    new = V / "natural-hgt-breadth-20261119"
    old = V / "distant-hgt-20261119"
    pooled = json.loads((new / "pooled.json").read_text())
    rows, jobs = [], []
    for directory, archive, logs in [
        (old, "evaluation-set.zip", ["original", "new"]),
        (new, "inputs.zip", ["results"]),
    ]:
        for tag in logs:
            path = directory / (tag + ".jsonl.gz")
            assert (
                digest(path.read_bytes())
                == pooled["source_results_sha256"][str(path.relative_to(V))]
            )
            with gzip.open(path, "rt") as handle:
                for line in handle:
                    r = json.loads(line)
                    c = r["case"]
                    if not c["positive"] or c["cohort"] == "breadth-silver":
                        continue
                    dtl, x = (r["runs"][k] for k in ("aioi_DTL", "aioi_DTLX"))
                    et = rescore(c, dtl, "aioi_DTL")
                    ex = rescore(c, x, "aioi_DTLX")
                    a, b = (topology(m["tree"]) for m in (dtl, x))
                    assert a[0] == b[0] == set(c["gene_species"])
                    row = {
                        "family": c["family"],
                        "cohort": c["cohort"],
                        "DTL": dtl["score"],
                        "DTLX": x["score"],
                        "same_root_partition": a[2] == b[2],
                        "same_rooted_tree": a[1] == b[1],
                        "same_unrooted_tree": a[3] == b[3],
                        "DTL_root": a[2],
                        "DTLX_root": b[2],
                        "DTL_transfers": et,
                        "DTLX_transfers": ex,
                    }
                    rows.append(row)
                    if (row["DTL"] == "correct_direction") != (
                        row["DTLX"] == "correct_direction"
                    ):
                        jobs.append((c, x, directory / archive, binary))
    assert len(rows) == len({r["family"] for r in rows}) == 27
    expected = pooled["paired_vs_aioi_DTL"]["primary"]["aioi_DTLX"]
    for method, label, key in [
        ("DTL", "DTLX", "aioi_DTL_only"),
        ("DTLX", "DTL", "other_only"),
    ]:
        assert {
            r["family"]
            for r in rows
            if r[method] == "correct_direction" and r[label] != "correct_direction"
        } == set(expected[key])
    with ThreadPoolExecutor(max_workers=4) as pool:
        traces = dict(pool.map(replay, jobs))
    for r in rows:
        if r["family"] in traces:
            assert r["DTLX_root"] == traces[r["family"]]["sequence_tree_root"]
    result = {
        "replay_binary_sha256": digest(binary.read_bytes()),
        "archival_binary_sha256": json.loads((old / "execution.json").read_text())[
            "binary_sha256"
        ]["aioi"],
        "records_sha256": pooled["source_results_sha256"],
        "families": sorted(rows, key=lambda r: r["family"]),
        "traces": traces,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(Counter((r["DTL"], r["DTLX"]) for r in rows))


if __name__ == "__main__":
    main()
