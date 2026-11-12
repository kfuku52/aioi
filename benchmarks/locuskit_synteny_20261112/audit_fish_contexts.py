"""Validate all fish contexts against the frozen focal mappings."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from locuskit.context import read_context
from locuskit.loci import read_focals


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(panel):
    manifest = json.loads((panel / "audit.json").read_text())
    cases = sorted((panel / "families").glob("*/mapping.tsv"))
    if len(cases) != manifest["cohort_size"] or len(cases) != 120:
        raise ValueError("Fish panel must have exactly 120 prepared families")
    results = {}
    focal_status = Counter()
    for path in cases:
        if sha(path) != manifest["outputs"][str(path.relative_to(panel))]:
            raise ValueError(f"Focal mapping changed: {path}")
        context = path.parent / "context.tsv"
        focals = read_focals(path)
        rows = read_context(context, focals)
        counts = Counter(row.status for row in rows if row.record_type == "focal")
        focal_status.update(counts)
        results[path.parent.name] = {"sha256": sha(context), "mapping_sha256": sha(path),
                                     "focal_status": dict(counts),
                                     "neighbors": sum(row.record_type == "neighbor" for row in rows),
                                     "grouped_neighbors": sum(bool(row.group_id) for row in rows)}
    return {"families": len(results), "focal_status": dict(focal_status), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.panel)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()
