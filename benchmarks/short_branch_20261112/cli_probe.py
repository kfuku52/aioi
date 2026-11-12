"""Compare fixed-tree JC mismatch likelihood against its closed form."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess


def observe(binary, inputs, t):
    tree = inputs / "tree.nwk"
    tree.write_text(f"(a:{t},b:{t});\n")
    args = [str(binary.resolve()), "evaluate", "--species-tree", str(inputs / "species.nwk"),
            "--gene-tree", str(tree), "--mapping", str(inputs / "mapping.tsv"),
            "--alignment", str(inputs / "alignment.fasta"), "--datatype", "dna", "--model", "JC",
            "--reconciliation", "none", "--parameter-mode", "fixed", "--root-support", "off"]
    run = subprocess.run(args, capture_output=True, text=True, timeout=10)
    if not run.stdout:
        raise RuntimeError(run.stderr)
    doc = json.loads(run.stdout)
    return {"exit": run.returncode, "score": doc["scores"]["log_sequence"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir()
    (output / "species.nwk").write_text("(A,B);\n")
    (output / "mapping.tsv").write_text("gene\tspecies\na\tA\nb\tB\n")
    (output / "alignment.fasta").write_text(">a\nA\n>b\nC\n")
    rows = []
    for t in (0., 1e-200, 1e-20, 1e-12, 1e-8, .01):
        expected = math.log(-math.expm1(-8*t/3)/16) if t else None
        a, b = (observe(binary, output, t) for binary in (args.baseline, args.candidate))
        if t == 0:
            assert a == b == {"exit": 4, "score": None}
        else:
            assert b["exit"] == 0 and abs(b["score"] - expected) <= 1e-11
        rows.append({"t": t, "expected": expected, "baseline": a, "candidate": b})
    assert rows[1]["baseline"]["exit"] == rows[2]["baseline"]["exit"] == 4
    data = {name + "_sha256": hashlib.sha256(getattr(args, name).read_bytes()).hexdigest()
            for name in ("baseline", "candidate")}
    (output / "rows.json").write_text(json.dumps(data | {"cases": rows}, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
