#!/usr/bin/env python3
"""Development-only old/new state equality and independent emitted-JSON replay."""
import argparse
from decimal import Decimal, localcontext
import hashlib
import json
import math
from pathlib import Path
import subprocess
import jsonschema
from referencing import Registry, Resource


def replay_json(record, mapping, detection):
    """Decimal analytic extinction plus event replay from persistent clade IDs."""
    r = record["outputs"]["representative_reconciliation"]
    assert r["selection"]["measurement"] == "partially_marginalized_ordered_derivation_v1"
    tables = {t["id"]: t for t in r["trees"]}
    species = {n["id"]: n for n in tables["S"]["nodes"]}
    gene = {n["id"]: n for n in tables["H"]["nodes"]}
    assert all(n["branch_length"] is None for n in gene.values())
    with localcontext() as context:
        context.prec = 80
        params = record["model"]["dtl_parameters"]
        assert params["transfer"] == 0
        d, loss = Decimal(str(params["duplication"])), Decimal(str(params["loss"]))
        ps, pd, pl = 1 / (1 + d + loss), d / (1 + d + loss), loss / (1 + d + loss)
        empty, counts = {}, {}

        def extinction(s):
            node = species[s]
            terminal = (1 - Decimal(str(detection[node["label"]]))) if not node["children"] else math.prod(extinction(c) for c in node["children"])
            c = pl + ps * terminal
            empty[s] = 2 * c / (1 + (1 - 4 * pd * c).sqrt())
            return empty[s]

        extinction(tables["S"]["root"])

        def copies(g):
            node = gene[g]
            result = {}
            if not node["children"]:
                result[mapping[node["label"]]] = 1
            else:
                for child in node["children"]:
                    for s, n in copies(child).items():
                        result[s] = result.get(s, 0) + n
            counts[g] = result
            return result

        copies(tables["H"]["root"])
        crown = record["model"]["origin"]["mode"] == "crown"
        q = {s: Decimal(int(s == tables["S"]["root"])) if crown else 1 / Decimal(len(species)) for s in species}
        log_weight = q[r["origin"]].ln()
        pending = [(tables["H"]["root"], r["origin"])]
        index = 0
        while pending:
            g, s = pending.pop()
            while True:
                event = r["events"][index]
                index += 1
                assert (event["lower_node"], event["upper_node"]) == (g, s)
                assert event["support"] is None and event["time"] is None
                gc, sc = event["ordered_gene_children"], event["ordered_species_children"]
                if event["observed_arity"] == 1:
                    assert event["type"] == "speciation" and gc == [g]
                    assert set(sc + [event["marginalized_species"]]) == set(species[s]["children"])
                    log_weight += ps.ln() + empty[event["marginalized_species"]].ln()
                    s = sc[0]
                    continue
                assert event["marginalized_species"] is None
                if event["type"] == "leaf":
                    assert not gc and not sc and not gene[g]["children"] and not species[s]["children"]
                    assert mapping[gene[g]["label"]] == species[s]["label"]
                    log_weight += ps.ln() + Decimal(str(detection[species[s]["label"]])).ln()
                else:
                    assert event["observed_arity"] == 2 and set(gc) == set(gene[g]["children"])
                    if event["type"] == "duplication":
                        assert sc == [s, s]
                        log_weight += pd.ln()
                    else:
                        assert event["type"] == "speciation" and set(sc) == set(species[s]["children"])
                        log_weight += ps.ln()
                    for name, left in counts[gc[0]].items():
                        right = counts[gc[1]].get(name, 0)
                        log_weight -= Decimal(math.comb(left + right, left)).ln()
                    pending.extend([(gc[1], sc[1]), (gc[0], sc[0])])
                break
        assert index == len(r["events"])
        z = sum(q[s] * (1 - empty[s]) for s in species)
        correction = -z.ln() if record["model"]["ascertainment"] == "at-least-one" else Decimal(0)
        return float(log_weight + correction)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas/dl_derivation.schema.json").read_text())
    common = json.loads((root / "schemas/reconciliation_document.schema.json").read_text())
    base_uri = (root / "schemas").as_uri() + "/"
    registry = Registry().with_resource(base_uri + "reconciliation_document.schema.json", Resource.from_contents(common))
    # Relative refs resolve from a local file URI; no network or product dependency.
    schema["$id"] = base_uri + "dl_derivation.schema.json"
    validator = jsonschema.Draft202012Validator(schema, registry=registry)
    jsonschema.Draft202012Validator.check_schema(schema)
    folder = args.directory.resolve()
    assert not folder.exists(), "Preserve existing pair evidence; choose a new directory"
    folder.mkdir(parents=True)
    baseline, product = args.baseline.resolve(), args.aioi.resolve()
    fixtures = {"species.nwk": "((A,B),C);\n", "gene.nwk": "((a:0.1,c:0.3):0.1,(b:0.2,d:0.4):0.2);\n",
                "alignment.fasta": ">a\nAAAACCCC\n>b\nAAAACCCT\n>c\nTTTTGGGG\n>d\nTTTTGGGA\n",
                "mapping.tsv": "gene\tspecies\na\tA\nb\tB\nc\tC\nd\tA\n",
                "quality.tsv": "species\tdetection_prob\nA\t0.73\nB\t0.87\nC\t0.44\n"}
    for name, text in fixtures.items():
        (folder / name).write_text(text)
    mapping = {"a": "A", "b": "B", "c": "C", "d": "A"}
    detection = {"A": 0.73, "B": 0.87, "C": 0.44}
    inputs = ["--species-tree", str(folder / "species.nwk"), "--gene-tree", str(folder / "gene.nwk"),
              "--alignment", str(folder / "alignment.fasta"), "--mapping", str(folder / "mapping.tsv"),
              "--species-quality", str(folder / "quality.tsv"), "--datatype", "dna", "--model", "JC+G4", "--root-support", "off"]
    pairs, traces, max_difference = [], [], 0
    for command in ["evaluate", "infer"]:
        for mode in ["fixed", "ml"]:
            for model in ["DL", "DTL", "DTLX"]:
                rates = folder / f"{model}-rates.json"
                rates.write_text(json.dumps({"duplication": .1, "transfer": 0 if model == "DL" else .03, "loss": .2}))
                for origin in ["uniform", "crown"]:
                    for ascertainment in ["none", "at-least-one"]:
                        options = [command, *inputs, "--reconciliation", model, "--parameter-mode", mode,
                                   "--dtl-parameters", str(rates), "--origin", origin, "--ascertainment", ascertainment]
                        if model == "DTLX":
                            options += ["--x-rate", "fixed:0.35"]
                        if command == "infer":
                            options += ["--max-evaluations", "5000", "--max-rounds", "3"]
                            if mode == "ml":
                                options += ["--sequence-seed", "off"]
                        tag = f"{command}-{mode}-{model}-{origin}-{ascertainment}"

                        def run(binary, suffix, extra=()):
                            cmd = [str(binary), *options, *extra]
                            result = subprocess.run(cmd, capture_output=True, text=True)
                            (folder / f"{tag}-{suffix}.stdout.json").write_text(result.stdout)
                            (folder / f"{tag}-{suffix}.stderr").write_text(result.stderr)
                            (folder / f"{tag}-{suffix}.command.json").write_text(json.dumps(cmd, indent=2))
                            assert result.returncode in [0, 6], (tag, result.returncode, result.stderr)
                            return result.returncode, json.loads(result.stdout)

                        old_code, old = run(baseline, "old")
                        new_code, new = run(product, "new")
                        fields = ["scores", "model", "search", "parameter_diagnostics", "seed_diagnostics", "dtlx_initialization", "solver"]
                        assert old_code == new_code and all(old[f] == new[f] for f in fields), tag
                        assert old["outputs"] == new["outputs"], tag
                        pairs.append({"id": tag, "exit_code": new_code, "exact_fields": fields + ["outputs"]})
                        if model == "DL":
                            trace_code, traced = run(product, "trace", ["--traceback-mode", "viterbi_derivation"])
                            assert trace_code == new_code and all(traced[f] == new[f] for f in fields), tag
                            assert traced["outputs"]["gene_tree_newick"] == new["outputs"]["gene_tree_newick"]
                            validator.validate(traced["outputs"]["representative_reconciliation"])
                            weight = replay_json(traced, mapping, detection)
                            difference = abs(weight - traced["outputs"]["representative_reconciliation"]["log_weight"])
                            assert difference <= 1e-10 * max(1, abs(weight)), (tag, difference)
                            max_difference = max(max_difference, difference)
                            traces.append({"id": tag, "Decimal80_JSON_replay_log_weight": weight, "absolute_difference": difference})
    result = {"status": "passed", "baseline_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest(),
              "aioi_sha256": hashlib.sha256(product.read_bytes()).hexdigest(), "pairs": pairs, "traces": traces,
              "paired_runs": len(pairs), "emitted_JSON_replays": len(traces), "max_absolute_JSON_replay_difference": max_difference,
              "limits": "One four-gene fixture; full model/scaling/biological validation is not claimed."}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ["pairs", "traces"]}, indent=2))


if __name__ == "__main__":
    main()
