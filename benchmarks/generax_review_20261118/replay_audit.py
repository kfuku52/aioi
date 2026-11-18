"""Validate and compact the independent repeat, keeping the primary timing intact."""

from collections import Counter
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generax"))
from trees import parse, summary


def rec_root(xml):
    root = ET.fromstring(xml)
    for e in root.iter():
        e.tag = e.tag.split("}")[-1]

    def descend(node):
        events = node.find("eventsRec")
        if events is not None and events.find("loss") is not None:
            return None
        children = [
            d for child in node.findall("clade") if (d := descend(child)) is not None
        ]
        if len(children) == 1:
            return children[0]
        if not children:
            return node.findtext("name")
        assert len(children) == 2
        return tuple(children)

    def leaves(n):
        return [n] if isinstance(n, str) else leaves(n[0]) + leaves(n[1])

    gene = descend(root.find("./recGeneTree/phylogeny/clade"))
    return sorted(map(sorted, (leaves(gene[0]), leaves(gene[1]))))


def split(tree):
    labels, _, _, side = summary(parse(tree))
    return sorted(map(sorted, (set(side), labels - set(side))))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    w = args.work
    assert (w / "cohort/identity.json").read_bytes() == (
        w / "cohort-replay/identity.json"
    ).read_bytes()
    statuses = Counter()
    roots = Counter()
    scientific = 0
    with (
        gzip.open(w / "cohort/rows.jsonl.gz", "rt") as base,
        gzip.open(w / "cohort-replay/rows.jsonl.gz", "rt") as replay,
        gzip.open(args.out / "predictions.jsonl.gz", "wt") as out,
    ):
        for a, b in zip(map(json.loads, base), map(json.loads, replay), strict=True):
            assert a["case"] == b["case"]
            true = a["case"]["truth"]
            data = {}
            for method, r in b["runs"].items():
                statuses[r["status"]] += 1
                old = a["runs"][method]
                for key in (
                    "status",
                    "exit_code",
                    "tree_sha256",
                    "joint",
                    "rates",
                    "eta",
                    "evaluations",
                    "root_correct",
                    "RF",
                    "RF_unrooted",
                    "negative_FP",
                ):
                    assert r.get(key) == old.get(key)
                pred = r["prediction"]
                assert (
                    hashlib.sha256(pred["returned_tree"].encode()).hexdigest()
                    == old["tree_sha256"]
                )
                for kind in ("D", "T2", "X"):
                    gold, called = Counter(true[kind]), Counter(pred["events"][kind])
                    hits = sum((gold & called).values())
                    assert [
                        hits,
                        sum(called.values()) - hits,
                        sum(gold.values()) - hits,
                    ] == old[kind + "_strict"]
                if method.startswith("GeneRax"):
                    rs = rec_root(pred["history"])
                    target = split(a["case"]["tree"])
                    returned = split(pred["returned_tree"])
                    assert r["root_correct"] == (target == returned)
                    roots[method + "_tree_vs_history_different"] += int(rs != returned)
                    roots[method + "_history_correct"] += int(rs == target)
                data[method] = pred
                scientific += 1
            out.write(
                json.dumps(dict(family=b["case"]["family"], predictions=data)) + "\n"
            )
    assert statuses == {"success": 2880} and scientific == 2880
    (args.out / "replay.json").write_text(
        json.dumps(
            dict(
                statuses=statuses,
                matched_scientific_records=scientific,
                independent_families=480,
                history_root=roots,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
