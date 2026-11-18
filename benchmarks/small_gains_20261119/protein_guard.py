"""Repeat the archived AA8 regression case on the final ordinary ML binary."""

import argparse
import json
import sys
from pathlib import Path
from statistics import median
from measure import HERE, digest, matches, one

sys.path.insert(0, str(HERE.parent / "generax"))
from fair_compare import command


def main():
    p = argparse.ArgumentParser()
    for k in ("work", "baseline", "binary"):
        p.add_argument("--" + k, type=Path, required=True)
    args = p.parse_args()
    suite = json.loads(
        (HERE.parent / "recurrence_fastpaths_20261027/cli_suite.json").read_text()
    )
    case = next(x for x in suite["inputs"] if x["id"] == "existing-aa8-LG+G4+I")
    for role, sha in case["sha256"].items():
        path = (
            HERE.parent
            / "sequence_performance_20261026/cli/inputs/aa"
            / Path(case["paths"][role]).name
        )
        assert digest(path.read_bytes()) == sha
        case["paths"][role] = str(path)
    out = {}
    for i, method in enumerate(suite["methods"]):
        cmd = command(case, method, args.baseline, suite["config"], args.work)
        pairs = []
        for rep in range(6):
            arms = [("base", args.baseline), ("retained", args.binary)]
            if (i + rep) % 2:
                arms.reverse()
            runs = {k: one(binary, cmd, args.work) for k, binary in arms}
            assert (
                matches(runs["base"], runs["retained"])
                and runs["base"]["status"] == "success"
            )
            pairs.append(dict(rep=rep, runs=runs))
        ratios = {
            k: median(
                r["runs"]["retained"]["usage"][k] / r["runs"]["base"]["usage"][k]
                for r in pairs[1:]
            )
            for k in ("cpu_seconds", "wall_seconds", "peak_rss_bytes")
        }
        out[method] = dict(pairs=pairs, ratios=ratios)
    (args.work / "protein-guard.json").write_text(
        json.dumps(
            dict(family=case["id"], input_sha256=case["sha256"], methods=out), indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
