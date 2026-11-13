from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import sys
import random

root = Path.cwd()
sys.path.insert(0, str(root / "benchmarks/free_rate"))
import study

p = argparse.ArgumentParser()
p.add_argument("original", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--aioi", type=Path, required=True)
a = p.parse_args()
a.output.mkdir()
(a.output / "inputs").symlink_to(
    a.original.resolve() / "simulation/inputs", target_is_directory=True
)
manifest = study.read(a.original / "simulation/manifest.json")
selected = [
    c
    for c in manifest
    if int(c["family"].rsplit("-", 1)[1]) not in (8, 11, 12, 15, 68, 71, 72, 75)
]
assert len(selected) == 336
random.Random(915031301).shuffle(selected)


def family(c):
    folder = a.output / "inputs" / c["family"]
    assert all(study.sha(folder / n) == h for n, h in c["inputs"].items())
    order = ["R4", "R4+I"]
    if c["seed"] % 3 == 0:
        order.reverse()
    results = {m: study.fit(a.aioi.resolve(), c, a.output, m, False) for m in order}
    return {
        k: c[k] for k in ("family", "generator", "datatype", "sites", "transfer")
    } | {"search": results}


with (
    (a.output / "rows.jsonl").open("w", buffering=1) as ledger,
    ThreadPoolExecutor(max_workers=8) as pool,
):
    for i, row in enumerate(pool.map(family, selected), start=1):
        ledger.write(json.dumps(row, allow_nan=False) + "\n")
        if i % 12 == 0:
            print(f"{i}/{len(selected)}", flush=True)
study.save(
    a.output / "summary.json",
    {
        "families": len(selected),
        "binary_sha256": study.sha(a.aioi.resolve()),
        "rows_sha256": study.sha(a.output / "rows.jsonl"),
    },
)
