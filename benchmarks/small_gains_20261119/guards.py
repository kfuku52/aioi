"""Scientific and accounting parity at model, observation and budget boundaries."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from Bio import Phylo
from measure import inventory, matches, one


def main():
    p = argparse.ArgumentParser()
    for k in ("standing", "work", "baseline", "binary"):
        p.add_argument("--" + k, type=Path, required=True)
    args = p.parse_args()
    w = args.work
    row = next(iter(inventory(args.standing)["aioi_DTLX"].values()))
    cmd = json.loads((Path(row["folder"]) / "command.json").read_text())
    mapping = Path(cmd[cmd.index("--mapping") + 1]).read_text().splitlines()
    mapped = {line.split("\t")[1] for line in mapping[1:]}
    species_tree = Path(cmd[cmd.index("--species-tree") + 1])
    tips = {n.name for n in Phylo.read(species_tree, "newick").get_terminals()}
    assert tips - mapped
    species = sorted(tips - mapped) + sorted(mapped)
    controls = [
        ("matched", [], 0),
        ("different_caps", [("--max-evaluations", "40000")], "same"),
        ("tight", [("--max-evaluations", "300")], None),
        ("explicit_memory", [("--memory-limit", "1GiB")], "same"),
        ("progress", [("--progress-log", "LOG")], "same"),
        ("HKY", [("--model", "HKY")], "same"),
        ("JC+G4", [("--model", "JC+G4")], "same"),
        ("partial_detection", [("--species-quality", "PARTIAL")], 0),
        ("almost_complete_detection", [("--species-quality", "NEAR")], 0),
        (
            "conditional_events",
            [("--event-inference", "conditional"), ("--event-draws", "32")],
            0,
        ),
        (
            "marginal_events",
            [("--event-inference", "marginal"), ("--event-draws", "32")],
            0,
        ),
    ]
    result = []
    with TemporaryDirectory(dir=w) as tmp:
        tmp = Path(tmp)
        for marker, value in (("PARTIAL", ".6"), ("NEAR", ".9999999999999999")):
            (tmp / marker).write_text(
                "species\tdetection_prob\n"
                + "".join(
                    f"{s}\t{value if i == 0 else '1'}\n" for i, s in enumerate(species)
                )
            )
        for name, options, required in controls:
            if name in ("conditional_events", "marginal_events"):
                options = [("--traceback-mode", "viterbi_derivation"), *options]
            runs = {}
            for arm, binary in (("base", args.baseline), ("retained", args.binary)):
                flags = [
                    (
                        k,
                        str(tmp / (arm + ".log"))
                        if v == "LOG"
                        else str(tmp / v)
                        if v in ("NEAR", "PARTIAL")
                        else v,
                    )
                    for k, v in options
                ]
                runs[arm] = one(binary, cmd, w, flags, 180)
            before, after = runs.values()
            ok = matches(before, after)
            if required == "same":
                ok = ok and after.get("physical_seed", 0) > 0
            else:
                ok = ok and after.get("physical_seed") == required
            result.append(dict(control=name, match=ok, runs=runs))
            if not ok:
                (w / "guards.json").write_text(json.dumps(result, indent=2))
                raise ValueError((name, before, after))
    (w / "guards.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
