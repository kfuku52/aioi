import collections, json, sys
from pathlib import Path
from statistics import median

old, new, out = map(Path, sys.argv[1:])


def load(root):
    return {
        (r["dataset"], r["method"], r["repetition"]): r
        for r in json.loads((root / "results.json").read_text())
    }


a, b = load(old), load(new)
assert len(a) == len(b) == 560 and a.keys() == b.keys()
ratios = collections.defaultdict(list)
changes = []
for k, y in b.items():
    x = a[k]
    fields = ["status", "tree_sha256", "metrics", "objective", "counted_evaluations"]
    record = {}
    for field in fields:
        if x.get(field) != y.get(field):
            record[field] = [x.get(field), y.get(field)]
    if y["method"].startswith("aioi"):
        pa, pb = (Path(r["folder"]) for r in (x, y))
        ra, rb = (json.loads((p / "aioi.run.json").read_text()) for p in (pa, pb))
        for field in ("scores", "model", "reconciliation_state_sha256", "search"):
            if ra.get(field) != rb.get(field):
                record[field] = [ra.get(field), rb.get(field)]
        if (pa / "aioi.search.jsonl").read_bytes() != (
            pb / "aioi.search.jsonl"
        ).read_bytes():
            record["trace_differs"] = True
        ratios[y["method"]].append(
            {
                m: y[m] / x[m]
                for m in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes")
                if x[m] > 0
            }
        )
    if record:
        changes.append({"key": k, "changes": record})
summary = {
    "cases": len(b),
    "scientific_differences": changes,
    "statuses": dict(collections.Counter(r["status"] for r in b.values())),
    "reused": sum(r["reused"] for r in b.values()),
    "paired_ratios": {
        method: {
            m: median(x[m] for x in v if m in x)
            for m in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes")
        }
        for method, v in ratios.items()
    },
}
out.write_text(json.dumps(summary, indent=2) + "\n")
print(summary["paired_ratios"])
print("scientific differences:", len(changes))
