"""Compare fixed-GTR common scales against independent matrix exponentiation."""
import itertools
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import time

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, str(Path("benchmarks/generax").resolve()))
from trees import parse

work, before, after = map(Path, sys.argv[1:])
work.mkdir(parents=True, exist_ok=True)
cases = work / "inputs"
cases.mkdir(exist_ok=True)
(cases / "species.nwk").write_text("(((A:1,B:1):1,C:2):1,((D:1,E:1):1,F:2):1);\n")
(cases / "gene.nwk").write_text("(((g0:.02,g2:.31):.09,g4:.27):.22,((g1:.44,g3:.18):.03,g5:.45):.1);\n")
(cases / "mapping.tsv").write_text("gene\tspecies\n" + "".join(
    f"g{i}\t{taxon}\n" for i, taxon in enumerate("ABCDEF")))
rng = random.Random(1887211)
(cases / "alignment.fasta").write_text("".join(
    f">g{i}\n{''.join(rng.choices('ACGT', k=65))}\n" for i in range(6)))

examples = Path("examples")
development = tuple(examples / name for name in ("species.nwk", "initial_gene.nwk",
                                                  "family.dna.fasta", "gene_to_species.tsv"))
holdout = tuple(cases / name for name in ("species.nwk", "gene.nwk", "alignment.fasta", "mapping.tsv"))


def truth(gene, alignment, pi, rates):
    nodes, root = parse(gene.read_text())
    observations = {}
    allowed = {"A": "A", "C": "C", "G": "G", "T": "T", "N": "ACGT", "?": "ACGT", "-": "ACGT"}
    for item in alignment.read_text().split(">")[1:]:
        header, *seq = item.splitlines()
        observations[header.split()[0]] = np.array(
            [[base in allowed[c] for base in "ACGT"] for c in "".join(seq)], dtype=float)
    q = np.zeros((4, 4))
    q[np.triu_indices(4, 1)] = np.array(rates) / max(rates)
    q = (q + q.T) * np.array(pi)
    np.fill_diagonal(q, -q.sum(axis=1))
    q /= -np.dot(pi, q.diagonal())

    def partial(index):
        node = nodes[index]
        if not node["children"]:
            return observations[node["label"]]
        children = [partial(child) @ expm(q * nodes[child]["length"]).T
                    for child in node["children"]]
        return children[0] * children[1]

    return q.flatten(), float(np.log(partial(root) @ pi).sum())


def evaluate(binary, paths, pi, rates):
    args = [binary, "evaluate", "--species-tree", paths[0], "--gene-tree", paths[1],
            "--alignment", paths[2], "--mapping", paths[3], "--datatype", "dna",
            "--model", "GTR", "--reconciliation", "none", "--parameter-mode", "fixed",
            "--frequencies", ",".join(map(str, pi)), "--exchangeabilities", ",".join(map(str, rates))]
    start = time.monotonic()
    with (work / "stdout.json").open("w+b") as out, (work / "stderr.txt").open("w+b") as err:
        with subprocess.Popen(args, stdout=out, stderr=err) as proc:
            _, code, usage = os.wait4(proc.pid, 0)
            proc.returncode = os.waitstatus_to_exitcode(code)
            elapsed = time.monotonic() - start
        out.seek(0)
        raw = out.read()
        err.seek(0)
        error = err.read().decode().strip()
    doc = json.loads(raw) if raw else {}
    return {"exit": proc.returncode, "log_likelihood": doc.get("scores", {}).get("log_sequence"),
            "Q": doc.get("substitution_Q"), "reported": doc.get("model", {}).get("exchangeabilities"),
            "error": error, "wall": elapsed, "cpu": usage.ru_utime + usage.ru_stime, "peak_rss": usage.ru_maxrss}


maximum = sys.float_info.max
scales = [1., maximum / 4, maximum / 2, math.nextafter(maximum / 2, math.inf), maximum]
frequencies = [[.25] * 4, [2e-11, .1, .3, .60000000005],
               [.500000000075, .2, 5e-12, .3], [.125, .1875, .3125, .375]]
ratios = [[1.] * 6, [1., .5, .25, .75, .125, .5], [.125, 1., 1., 1., .25, .5],
          [.125, .5, 1., .25, .5, 1.], [1., 1e-120, .75, 1e-150, .5, .25]]
rows = []


def compare(cohort, paths, pi, relative, scale):
    rates = [rate * scale for rate in relative]
    q, likelihood = truth(paths[1], paths[2], pi, rates)
    order = [("before", before), ("after", after)]
    if len(rows) % 2:
        order.reverse()
    arms = {arm: evaluate(binary, paths, pi, rates) for arm, binary in order}
    for arm in arms.values():
        estimate = arm["log_likelihood"]
        arm["abs_log_error"] = None if estimate is None else abs(estimate - likelihood)
    rows.append({"cohort": cohort, "pi": pi, "scale": scale, "rates": rates,
                 "expected_log_likelihood": likelihood, "arms": arms})
    new = arms["after"]
    assert new["exit"] == 0 and new["abs_log_error"] <= 1e-7, rows[-1]
    assert np.allclose(new["Q"], q, rtol=2e-14, atol=2e-14), rows[-1]
    assert new["reported"] == rates, rows[-1]


for pi, ratio, scale in itertools.product(frequencies, ratios, scales):
    compare("independent", holdout, pi, ratio, scale)
compare("development", development, [1e-11, .2, .3, .50000000008], [1.] * 6, maximum)
for invalid_rate in (0, -1):
    for binary in (before, after):
        result = evaluate(binary, holdout, [.25] * 4, [invalid_rate] + [1.] * 5)
        assert result["exit"] == 2 and "Exchangeabilities must be finite and positive" in result["error"], result
print(json.dumps(rows, indent=2))
