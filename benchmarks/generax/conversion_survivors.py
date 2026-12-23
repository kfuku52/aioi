"""Check ascertainment of ancestral conversion opportunities after copy loss."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from ancestral_conversion import BASES, simulate

SUITE = Path(__file__).with_name("conversion_survivors_20261223.json")
PLAN = json.loads(SUITE.read_text())
TIPS = "abcd"


def trial(exe, p, case, index, spec):
    (p/"s").write_text(PLAN["species"])
    (p/"g").write_text(spec["background"])
    (p/"r").write_text(json.dumps(PLAN["rates"]))
    (p/"m").write_text("gene\tspecies\n" + "".join(
        f"{g}\t{s}\n" for g, s in zip(TIPS, spec["mapping"])))
    base = [exe, "evaluate", "--reconciliation", "DTLX", "--datatype", "dna",
            "--model", "JC", "--species-tree", "s", "--gene-tree", "g",
            "--mapping", "m", "--alignment", "a", "--dtl-parameters", "r",
            "--parameter-mode", "fixed", "--x-rate", "fixed:0", "--support-draws", "0",
            "--root-support", "off", "--conversion-profile", "ancestral", "--threads", "1"]
    lo, hi = PLAN["tract"]
    for rep in range(PLAN["replicates"]):
        rng = np.random.default_rng([PLAN["seed"], index, rep])
        data = simulate(rng, spec["background"], TIPS, PLAN["columns"])
        graft = simulate(rng, spec["graft"], TIPS, PLAN["columns"])
        for copied in (0, 1):
            if copied:
                data[:, lo-1:hi] = graft[:, lo-1:hi]
            (p/"a").write_text("".join(
                f">{gene}\n{''.join(BASES[seq])}\n" for gene, seq in zip(TIPS, data)))
            for mode in ("lca", "expanded"):
                result = subprocess.run(base + ["--conversion-ancestry", mode], cwd=p,
                                        check=True, capture_output=True, timeout=60)
                x = json.loads(result.stdout)
                if mode == "lca":
                    scores = x["scores"]
                else:
                    assert x["scores"] == scores
                report = x["ancestral_conversion_profile"]
                pairs = spec["ordered_pairs"] if mode == "expanded" else 0
                if pairs:
                    assert report["status"] == "ok"
                    assert report["added_pairs"] == report["ordered_pairs"] == pairs
                else:
                    assert report["status"] == "no_ancestral_pair"
                lr = report.get("log_likelihood_ratio")
                c = report.get("candidate")
                direction = ["".join(sorted(c[key])) for key in ("donor", "recipient")] if c else []
                overlap = max(0, min(hi, c["end"]) - max(lo, c["start"]) + 1) if c and copied else 0
                yield dict(case=case, rep=rep, inserted=copied, mode=mode, pairs=pairs, ratio=lr,
                           positive=lr is not None and lr > 0, tenfold=lr is not None and lr > math.log(10),
                           matched=direction == spec["direction"],
                           overlap=overlap, seconds=x["runtime"]["seconds"], rss=x["runtime"]["peak_rss_bytes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    a = parser.parse_args()
    exe = a.aioi.resolve()
    a.directory.mkdir()
    (a.directory/"manifest.json").write_text(json.dumps({
        "exe": hashlib.sha256(exe.read_bytes()).hexdigest(),
        "suite": hashlib.sha256(SUITE.read_bytes()).hexdigest()}))
    with tempfile.TemporaryDirectory() as d:
        rows = [r for i, (case, spec) in enumerate(PLAN["cases"].items())
                for r in trial(exe, Path(d), case, i, spec)]
    with (a.directory/"results.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    print("case inserted n pairs positive tenfold positive_with_direction_and_half_overlap")
    for case in PLAN["cases"]:
        for inserted in (0, 1):
            sub = [r for r in rows if r["case"] == case and r["mode"] == "expanded"
                   and r["inserted"] == inserted]
            assert len(sub) == PLAN["replicates"]
            half = (PLAN["tract"][1] - PLAN["tract"][0] + 1) / 2
            print(case, inserted, len(sub), sub[0]["pairs"], sum(r["positive"] for r in sub),
                  sum(r["tenfold"] for r in sub),
                  sum(r["positive"] and r["matched"] and r["overlap"] >= half for r in sub))
