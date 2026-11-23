"""Rescore the registered 10,000-tip fitted states with aioi and IQ-TREE."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re

from run import digest, measured


PANEL = Path(__file__).resolve().parents[2] / "docs/validation/fixed-r4-iqtree-20261123/panel.json"


def formatted(values):
    return ",".join(format(x, ".17g") for x in values)


def iqtree_free_rate(rates, weights):
    if len(rates) != 4 or len(weights) != 4:
        raise ValueError("The fixed R4 model requires four rates and four weights")
    if any(not math.isfinite(r) or r < 0 for r in rates) or any(not math.isfinite(w) or w <= 0 for w in weights):
        raise ValueError("Fixed R4 rates must be nonnegative and weights must be positive and finite")
    if all(rate > 0 for rate in rates):
        return "+R4{" + formatted(x for pair in zip(weights, rates) for x in pair) + "}"

    # IQ-TREE's invariant class evaluates an exact identity transition at every edge.
    positive = [(w, r) for w, r in zip(weights, rates) if r > 0]
    if not positive:
        raise ValueError("The fixed R4 model requires at least one positive rate")
    invariant = math.fsum(w for w, r in zip(weights, rates) if r == 0) / math.fsum(weights)
    suffix = "+I{" + formatted([invariant]) + "}"
    if len(positive) == 1:
        # With +I alone IQ-TREE can refit the invariant mass on a protein tree.
        # Two identical variable classes keep the whole fixed mixture explicit.
        return suffix + "+R2{0.5,1,0.5,1}"
    # FreeRate weights and mean rate are conditional on the variable class.
    mass = math.fsum(w for w, _ in positive)
    mean = math.fsum((w / mass) * r for w, r in positive)
    conditional = ((w / mass, r / mean) for w, r in positive)
    return suffix + "+R" + str(len(positive)) + "{" + formatted(x for pair in conditional for x in pair) + "}"


def commands(args, datatype, model, data, tree):
    dna = datatype == "dna"
    substitution = "GTR" if dna else "LG"
    iq_model = substitution
    rate_flags = []
    frequencies = model["frequencies"]
    if not frequencies or len(frequencies) != (4 if dna else 20):
        raise ValueError("The fixed model must include its fitted state frequencies")
    if dna:
        exchange = model["exchangeabilities"]
        if exchange[-1] != 1:
            raise ValueError("This panel uses GT as the unit GTR exchangeability")
        iq_model += "{" + formatted(exchange[:5]) + "}"
        rate_flags += ["--exchangeabilities", formatted(exchange),
                       "--frequencies", formatted(frequencies)]
    iq_model += "+F{" + formatted(frequencies) + "}"
    rates = model["category_rates"]
    weights = model["category_weights"]
    iq_model += iqtree_free_rate(rates, weights)
    return {
        "aioi": [args.aioi, "evaluate", "--alignment", data / "alignment.fa", "--species-tree", data / "species.nwk",
                 "--mapping", data / "mapping.tsv", "--gene-tree", tree, "--datatype", datatype,
                 "--model", substitution + "+R4", "--reconciliation", "none", "--parameter-mode", "fixed",
                 "--root-support", "off", *rate_flags, "--free-rate-rates", formatted(rates),
                 "--free-rate-weights", formatted(weights)],
        "iqtree": [args.iqtree, "-s", data / "alignment.fa", "-st", datatype.upper(), "-m", iq_model,
                   "-te", tree, "-blfix", "-blmin", "1e-12", "--keep-ident", "-n", "0", "-T", "1", "-seed", "7"],
    }


def score(engine, output):
    if engine == "aioi":
        return json.loads((output / "fit.run.json").read_text())["scores"]["log_sequence"]
    report = (output / "fit.iqtree").read_text()
    match = re.search(r"^Log-likelihood of the tree:\s*([-+.0-9Ee]+)", report, re.MULTILINE)
    if not match:
        raise ValueError("Missing fixed-tree log likelihood in the IQ-TREE report")
    return float(match[1])


def scale_tree(tree, output, observation):
    factor = observation["branch_multiplier"]
    if not math.isfinite(factor) or factor <= 0:
        raise ValueError("Invalid registered branch multiplier")
    # These hash-verified Newicks use simple tip labels and numeric edge lengths.
    values = re.sub(r"(?<=:)[0-9.eE+\-]+", lambda match: format(float(match[0]) * factor, ".17g"),
                    tree.read_text())
    encoded = values.encode()
    if hashlib.sha256(encoded).hexdigest() != observation["scaled_tree_sha256"]:
        raise ValueError(f"Scaled branch lengths differ for {tree.name}")
    output.write_bytes(encoded)
    return output


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for flag in ["--aioi", "--iqtree", "--directory"]:
        cli.add_argument(flag, required=True, type=Path)
    cli.add_argument("--kew", type=Path, help="Prepared Kew 4471 input")
    cli.add_argument("--asymmetric", type=Path, help="Prepared asymmetric multicopy input")
    cli.add_argument("--kew-4691", type=Path, help="Prepared Kew TL17 input")
    cli.add_argument("--kew-4757", type=Path, help="Prepared independent Kew 4757 input")
    cli.add_argument("--scaled-branches", action="store_true",
                     help="Replay the registered fits with a common multiplier on all branch lengths")
    args = cli.parse_args()
    inputs = {"kew": args.kew, "asym": args.asymmetric, "kew-4691": args.kew_4691, "kew-4757": args.kew_4757}
    if not any(inputs.values()):
        cli.error("supply at least one prepared family directory")
    suite = json.loads(PANEL.read_text())
    observation_key = "scaled_observations" if args.scaled_branches else "observations"
    families = [f for f in suite["families"] if inputs[f["case"]] and f.get(observation_key)]
    if not families:
        cli.error("the selected families have no registered branch-scale fits")
    args.aioi = args.aioi.resolve(strict=True)
    args.iqtree = args.iqtree.resolve(strict=True)
    output = args.directory.resolve()
    output.mkdir(parents=True, exist_ok=False)
    results = []
    failures = 0
    hashes = {"aioi": digest(args.aioi), "iqtree": digest(args.iqtree)}
    for family in families:
        case, datatype = family["case"], family["datatype"]
        data = inputs[case].resolve() / datatype
        for key, name in [("alignment", "alignment.fa"), ("species_tree", "species.nwk"), ("mapping", "mapping.tsv")]:
            if digest(data / name) != family["inputs"][key]:
                raise ValueError(f"{case}/{datatype}/{name} differs from the registered input")
        trees = []
        for state in family["states"]:
            tree = output / state["tree"][:-3]
            with gzip.open(PANEL.parent / state["tree"], "rb") as stream:
                encoded = stream.read()
            if hashlib.sha256(encoded).hexdigest() != state["newick_sha256"]:
                raise ValueError(f"Wrong tree or branch lengths for {tree.name}")
            tree.write_bytes(encoded)
            trees.append(tree)
        for obs in family[observation_key]:
            ti, mi = obs["tree"], obs["model"]
            row = {"case": case, "datatype": datatype, "tree": ti, "model": mi, "engines": {}}
            tree = trees[ti]
            if args.scaled_branches:
                tree = scale_tree(tree, output / f"{case}-{datatype}-tree{ti}-model{mi}-scaled.nwk", obs)
                row["branch_multiplier"] = obs["branch_multiplier"]
            for eng, cmd in commands(args, datatype, family["states"][mi], data, tree).items():
                dest = output / f"{case}-{datatype}-tree{ti}-model{mi}-{eng}"
                dest.mkdir()
                call = [str(x) for x in [*cmd, "--prefix", dest / "fit"]]
                run = measured(call, dest, 900)
                run.update(command=call, executable_sha256=hashes[eng])
                if run["exit"] == 0 and not run["timed_out"]:
                    try:
                        ll = score(eng, dest)
                        if not math.isfinite(ll):
                            raise ValueError("Nonfinite log likelihood")
                        run["log_sequence"] = ll
                        tolerance = 1e-6 if eng == "aioi" else 1e-4
                        run["matches_recorded"] = abs(ll - obs["engines"][eng]["log_sequence"]) <= tolerance
                    except (OSError, ValueError, TypeError, KeyError) as error:
                        run["score_error"] = str(error)
                row["engines"][eng] = run
            native, iq = (row["engines"][name] for name in ["aioi", "iqtree"])
            if all(r.get("matches_recorded") for r in [native, iq]):
                row["iqtree_minus_aioi"] = iq["log_sequence"] - native["log_sequence"]
            row["passed"] = abs(row.get("iqtree_minus_aioi", math.inf)) <= 1e-4
            failures += not row["passed"]
            results.append(row)
            (output / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
            print(case, datatype, ti, mi, row["passed"], flush=True)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
