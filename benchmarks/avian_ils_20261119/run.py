"""Run the same three quartet search arms as in the ape study on sealed bird loci."""

import argparse
import gzip
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from bird_flanks import HERE, OUT, sha

sys.path.insert(0, str(HERE.parent / "empirical_ils_20261119"))
from ape_search import family
from external import one


def fit(job):
    row, native, gen = job
    if random.Random(row["id"]).randrange(2):
        a, b = family((row, native)), one((row, gen))
    else:
        b, a = one((row, gen)), family((row, native))
    return {"id": row["id"], "aioi": a["runs"], "GeneRax": b["runs"]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("aioi", type=Path)
    p.add_argument("generax", type=Path)
    args = p.parse_args()
    with ZipFile(OUT / "registry.zip") as z:
        cases = json.loads(z.read("quartets.json"))
    binaries = [q.resolve() for q in (args.aioi, args.generax)]
    manifest = {
        "binaries": {q.name: sha(q.read_bytes()) for q in binaries},
        "registry_sha256": sha((OUT / "registry.zip").read_bytes()),
        "design_sha256": sha((HERE / "design.md").read_bytes()),
        "workers": 4,
        "threads": 1,
        "wall_limit_seconds": 180,
        "rss_limit_gib": 6,
    }
    (OUT / "execution.json").write_text(json.dumps(manifest, indent=2) + "\n")
    tmp = OUT / "pending.jsonl.gz"
    with ProcessPoolExecutor(4) as pool, gzip.open(tmp, "wt") as f:
        for row in pool.map(fit, [(c, *map(str, binaries)) for c in cases]):
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
    os.replace(tmp, OUT / "histories.jsonl.gz")


if __name__ == "__main__":
    main()
