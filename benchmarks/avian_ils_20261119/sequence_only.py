"""Post-hoc diagnostic: separately optimize all three quartet splits on host DNA only."""

import argparse
import csv
import json
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from bird_flanks import HERE, OUT, sha

sys.path.insert(0, str(HERE.parent / "empirical_ils_20261119"))
from ape_search import TAX, execute

SPLITS = ("HC", "HG", "CG")


def fit(job):
    row, binary = job
    rec = {"id": row["id"], "kind": row["kind"]}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        fasta = path / "in.fa"
        fasta.write_text("".join(f">{TAX[k]}\n{s}\n" for k, s in row["seq"].items()))
        for pair in SPLITS:
            other = sorted(set("HCGO") - set(pair))
            tree = f"(({TAX[pair[0]]}:0.02,{TAX[pair[1]]}:0.02):0.02,{TAX[other[0]]}:0.02,{TAX[other[1]]}:0.02);"
            dest = path / pair
            dest.mkdir()
            (dest / "fixed.nwk").write_text(tree + "\n")
            args = [
                binary,
                "-s",
                str(fasta),
                "-te",
                str(dest / "fixed.nwk"),
                "-m",
                "GTR+G4",
                "-nt",
                "1",
                "-seed",
                "1",
                "-pre",
                str(dest / "fit"),
            ]
            rc = execute(args, dest)
            rec["status_" + pair] = (
                "success"
                if rc["exit_code"] == 0 and not rc["limit_reason"]
                else "failed"
            )
            if rec["status_" + pair] == "success":
                text = (dest / "fit.iqtree").read_text()
                rec[pair] = float(
                    re.search(r"Log-likelihood of the tree:\s*([-+.\d]+)", text)[1]
                )
            else:
                rec["error_" + pair] = (dest / "stderr.log").read_text()[-500:]
    label = {k for k, v in row["aliases"].items() if row["presence"][v]}
    marker = next(s for s in SPLITS if set(s) == label)
    rec["marker"] = marker
    if all(k in rec for k in SPLITS):
        top = [s for s in SPLITS if max(rec[v] for v in SPLITS) - rec[s] <= 1e-3]
        rec["best"] = top[0] if len(top) == 1 else "tie"
        rec["outcome"] = (
            "tie"
            if len(top) > 1
            else "marker"
            if top[0] == marker
            else "species"
            if top[0] == "HC"
            else "alternate"
        )
        rec["best_minus_marker_logL"] = max(rec[v] for v in SPLITS) - rec[marker]
    return rec


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("iqtree", type=Path)
    exe = p.parse_args().iqtree.resolve()
    with ZipFile(OUT / "registry.zip") as z:
        cases = json.loads(z.read("quartets.json"))
    with ThreadPoolExecutor(4) as pool:
        recs = list(pool.map(fit, [(q, str(exe)) for q in cases]))
    with (OUT / "sequence-only.tsv").open("w") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=list(dict.fromkeys(k for r in recs for k in r)),
            delimiter="\t",
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(recs)
    print(
        sha(exe.read_bytes()),
        Counter((r["kind"], r.get("outcome", "failed")) for r in recs),
    )
