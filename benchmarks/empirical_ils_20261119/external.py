"""Post-hoc GeneRax DTL reference on the sealed loci; never used for selection."""

import argparse
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ape_search import INNER, OUT, TAX, execute, make_command, rooted, start
from event_accuracy import generax_events


def one(args, model="DTL"):
    q, binary = args
    s = {TAX[k]: v for k, v in q["seq"].items()}
    target = {TAX[k] for k in ("HG" if q["marker_pattern"] == "HG_BCO" else "CG")}
    out = {}
    with TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "mapping.json").write_text(json.dumps({g: t for t, g in TAX.items()}))
        (p / "species.nwk").write_text("(O,(G,(H,C)));\n")
        (p / "alignment.fasta").write_text(
            "".join(f">{g}\n{s[g]}\n" for g in sorted(s))
        )
        for mode in ("normal", "fixed") if q["kind"] == "positive" else ("normal",):
            (p / "initial.nwk").write_text(
                (
                    start(s)
                    if mode == "normal"
                    else rooted(sorted(target), next(iter(INNER - target)))
                )
                + "\n"
            )
            op = p / mode
            op.mkdir()
            args = make_command(
                "GeneRax_" + model,
                {"GeneRax": binary},
                {"model": "GTR+G4"},
                p,
                op,
                mode == "fixed",
            )
            rs = execute(list(map(str, args)), op)
            v = {"resources": rs}
            out[mode] = v
            if rs["exit_code"] != 0 or rs["limit_reason"]:
                v.update(status="failed", err=(op / "stderr.log").read_text()[-500:])
                continue
            rec = op / "generax/reconciliations"
            xml = rec / "family_reconciliated.xml"
            counts = rec / "family_eventCounts.txt"
            ev = generax_events(xml, counts)
            v.update(
                status="success",
                events=ev,
                xml=xml.read_text(),
                counts=counts.read_text(),
                tree=(op / "generax/results/family/geneTree.newick").read_text(),
            )
    return {"id": q["id"], "kind": q["kind"], "runs": out}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("binary", type=Path)
    a = p.parse_args()
    with ZipFile(OUT / "registry.zip") as z:
        data = json.loads(z.read("quartets.json"))
    with (
        ProcessPoolExecutor(4) as pool,
        gzip.open(OUT / "generax.jsonl.gz", "xt") as fp,
    ):
        for x in pool.map(one, [(q, str(a.binary.resolve())) for q in data]):
            fp.write(json.dumps(x, separators=(",", ":")) + "\n")
