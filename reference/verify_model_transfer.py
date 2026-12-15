"""Exercise the native handoff with IQ-TREE and translated GeneRax notation."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

examples = Path(__file__).resolve().parents[1] / "examples"
binary = Path(sys.argv[1]).resolve()
gtr = "GTR{2,4,6,8,10,2}+F{0.1,0.2,0.3,0.4}+R4{1,4,2,3,3,2,4,1}"
lg = "LG+R4{0.215247,0.096676,0.244184,0.452434,0.305594,1.03751,0.234975,2.34773}"


def run(*options, model="GTR+R4", command="infer", code=6, rec="DTLX"):
    dt = "aa" if model.startswith("LG") else "dna"
    args = [binary, command, "--species-tree", examples / "species.nwk",
            "--gene-tree", examples / "initial_gene.nwk", "--mapping", examples / "gene_to_species.tsv",
            "--datatype", dt, "--alignment", examples / f"family.{dt}.fasta",
            "--model", model, "--reconciliation", rec, *options]
    result = subprocess.run(args, cwd=work, capture_output=True, text=True)
    assert result.returncode == code, (args, result.returncode, result.stderr)
    if code in (0, 6):
        return json.loads(result.stdout)


with TemporaryDirectory() as work:
    folder = Path(work)
    data = folder / "input.model"
    data.write_bytes((gtr + "\r\n").encode())
    start = ["--initial-model-file", data]
    save = ["--prefix", "out", "--write-model", "out.model"]
    limit = ["--max-evaluations", "1"]
    direct = run(*start, *limit, *save)
    assert direct == json.loads((folder / "out.run.json").read_text())
    assert direct["inputs"]["initial_model"]["sha256"] == hashlib.sha256(data.read_bytes()).hexdigest()
    assert direct["initial_model"]["text"] == gtr
    assert direct["initial_model"]["selected"] == "external"
    assert direct["model"]["exchangeabilities"] == [1, 2, 3, 4, 5, 1]
    seq = "".join(s for s in (examples / "family.dna.fasta").read_text().splitlines() if not s.startswith(">"))
    assert direct["model"]["frequencies"] == [seq.count(c) / len(seq) for c in "ACGT"]
    assert direct["model"]["category_rates"] == [.5, 1, 1.5, 2]
    assert direct["model"]["category_weights"] == [.4, .3, .2, .1]
    assert direct["model_export"]["status"] == "written"
    replay = run("--initial-model-file", "out.model", *limit)
    assert math.isclose(replay["scores"]["log_sequence"], direct["scores"]["log_sequence"], abs_tol=1e-10, rel_tol=0)
    ordinary = run(*limit)
    assert "initial_model" not in ordinary and "model_export" not in ordinary
    for n in [1, 2, 4, 6]:
        j = run(*start, "--initial-model-mode", "screen", "--max-evaluations", str(n))
        screen = j["initial_model"]["screen"]
        assert screen["evaluations"] == n - 1 and screen["complete"] == (n == 6)
        assert j["search"]["evaluations"] == n
        assert j["scores"]["log_reconciliation"] == direct["scores"]["log_reconciliation"]
        assert j["scores"]["log_sequence"] >= direct["scores"]["log_sequence"] - 1e-10
        if n >= 2:
            assert j["scores"]["log_sequence"] >= ordinary["scores"]["log_sequence"] - 1e-10
            best = max(screen["external_log_sequence"], screen["ordinary_log_sequence"])
            assert math.isclose(j["scores"]["log_sequence"], best, abs_tol=1e-10, rel_tol=0)
    aa = run("--initial-model", lg, "--initial-model-mode", "screen", "--max-evaluations", "6", model="LG+R4")
    assert aa["initial_model"]["screen"]["complete"]
    for model, line in [("GTR+G4", "GTR{1,2,3,4,5}+F+G4{.41}"), ("LG+G5", "LG+G5{1.5}")]:
        j = run("--initial-model", line, "--initial-model-mode", "screen", "--write-model", "fit.model",
                "--force", model=model, command="evaluate", rec="none", code=0)
        assert j["initial_model"]["screen"]["complete"]
        assert j["scores"]["log_sequence"] >= j["initial_model"]["screen"]["external_log_sequence"] - 1e-9
        assert float((folder / "fit.model").read_text().split("{")[-1].strip("}\n")) == j["model"]["gamma_shape"]
    run(*start, "--write-model", data, "--force", code=2)
    run(*start, *save, code=2)
    run(*start, "--initial-model", gtr, code=2)
    run(*start, "--frequencies", ".25,.25,.25,.25", code=2)
    run(*start, "--parameter-mode", "fixed", code=3)
    run(*start, model="GTR+I+R4", code=3)
    run("--initial-model-mode", "screen", code=2)
    run("--initial-model", lg, code=2)
    data.write_text(gtr + "\n" + gtr + "\n")
    run(*start, code=2)
    zero = run("--free-rate-rates", "0,1,2,3", "--free-rate-weights", "1,1,1,1", *limit, *save, "--force")
    assert zero["model_export"]["status"] == "zero_category_rate"
    assert not (folder / "out.model").exists()
