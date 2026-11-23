"""Sense-codon positive and negative controls for linked position rates."""

import re
import sys
from itertools import product

import numpy as np
from common import HERE, parse, safe_unquote, score_tree, sha

# isort: split
from trees import nj_start

sys.path.insert(0, str(HERE.parent / "joint_candidate_diagnostics"))
from study import binary_root


def sequences(tree, rates, n, seed):
    codons = [
        "".join(c)
        for c in product("ACGT", repeat=3)
        if "".join(c) not in {"TAA", "TAG", "TGA"}
    ]
    q = np.zeros((61, 61))
    for i, a in enumerate(codons):
        for j, b in enumerate(codons):
            diff = [k for k in range(3) if a[k] != b[k]]
            if len(diff) == 1:
                q[i, j] = rates[diff[0]]
    q /= q.sum(axis=1).mean() / 3
    q -= np.diag(q.sum(axis=1))
    eig, vec = np.linalg.eigh(q)
    rng = np.random.default_rng(seed)
    nodes, root = parse(tree)
    seq = {}

    def visit(i, state):
        if not nodes[i]["children"]:
            seq[nodes[i]["label"]] = "".join(codons[x] for x in state)
        for c in nodes[i]["children"]:
            p = np.maximum((vec * np.exp(eig * nodes[c]["length"])) @ vec.T, 0)
            cdf = (p / p.sum(axis=1, keepdims=True)).cumsum(axis=1)
            visit(c, np.minimum(60, (rng.random(n)[:, None] > cdf[state]).sum(axis=1)))

    visit(root, rng.integers(61, size=n))
    return seq


def compare(cfg, case, inp, root, i, group, run_arm):
    # Reuse each genealogy across the two sequence regimes, alternating DL and DTL.
    from common import generate

    case = generate(i % 2, i, inp)
    n = (48, 96)[i % 2]
    seed = case["seed"] + 8191 + group * 44147
    seq = sequences(case["tree"], ([1, 1, 1], [0.3, 0.6, 2.1])[group], n, seed)
    (inp / "alignment.fasta").write_text(
        "".join(f">{k}\n{v}\n" for k, v in sorted(seq.items()))
    )
    start = inp / "initial.nwk"
    start.write_text(safe_unquote(nj_start(seq, seed + 91)))
    case = case | {
        "family": ("hetero" if group else "equal") + f"-{i:04d}",
        "regime": ("equal", "hetero")[group],
        "codons": n,
        "sequence_seed": seed,
        "inputs": {k: sha(inp / k) for k in case["inputs"]},
    }

    def command(path):
        return [
            cfg["iq"],
            "-s",
            inp / "alignment.fasta",
            "-nt",
            "1",
            "-seed",
            "7",
            "--keep-ident",
            "-pre",
            path / "iq",
        ]

    def shared(led):
        dest = root / "fit"
        dest.mkdir()
        led.run(command(dest) + ["-m", "GTR+R3", "-te", start, "-n", "0"], dest)
        text = (dest / "iq.iqtree").read_text()
        fixed = re.search(r'-m "(GTR\{[^}]+\}\+F\{[^}]+\})\+R3\{', text)[1]
        return {"status": "success", "fixed": fixed}

    prior = run_arm(shared)
    rows = {"shared": prior}
    for k in ("pooled", "partition") if i % 2 else ("partition", "pooled"):
        if prior["status"] != "success":
            rows[k] = {"status": "missing", "reason": "shared fit incomplete"}
            continue
        fixed = prior["fixed"]

        def ordinary(led, k=k, fixed=fixed):
            led.inherit(prior["resources"])
            dest = root / k
            dest.mkdir()
            cmd = command(dest) + ["-t", start]
            if k == "pooled":
                cmd += ["-m", fixed + "+R3"]
            else:
                parts = dest / "sets.nex"
                parts.write_text(
                    "#nexus\nbegin sets;\n"
                    + "".join(f" charset p{j} = {j}-{3 * n}\\3;\n" for j in range(1, 4))
                    + " charpartition scheme = "
                    + ", ".join(f"{fixed}:p{j}" for j in range(1, 4))
                    + ";\nend;\n"
                )
                cmd += ["-p", parts]
            led.run(cmd, dest)
            text = (dest / "iq.iqtree").read_text()
            tree = binary_root((dest / "iq.treefile").read_text())
            return {
                "status": "success",
                "rf": score_tree(tree, case)["rf"],
                "tree": tree,
                "loglik": float(
                    re.search(r"Log-likelihood of the tree:\s+(-?[\d.]+)", text)[1]
                ),
            }

        rows[k] = run_arm(ordinary)
    if cfg["comparator"]:
        from common import native, output

        # Import here to keep the worker entry point safe with multiprocessing spawn.
        from trial import gene

        controls = [
            ("aioi_R3", "GTR+R3"),
            ("aioi_G4", "GTR+G4"),
            ("GeneRax_G4", "GTR+G4"),
        ]
        np.random.default_rng(seed + 91).shuffle(controls)
        for name, model in controls:
            spec = case | {"model": model}

            def joint(led, name=name, spec=spec):
                dest = root / name
                dest.mkdir()
                if name == "GeneRax_G4":
                    return gene(cfg, spec, inp, dest, led)
                return output(native(cfg, spec, inp, dest / "fit", led), spec)

            rows[name] = run_arm(joint)
    return {"case": case, "runs": rows}
