import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

folder, baseline, candidate = map(Path, sys.argv[1:])
folder.mkdir(parents=True)
files = {
    "species.nwk": "((A:.25,'B,1':.25)AB:.75,C:1)ROOT;\n",
    "gene.nwk": "((a:.1,b:.2):.1,c:.25);\n",
    "alignment.fa": ">a\nACGTACGTACGT\n>b\nACGTACGTTCGT\n>c\nACGTTCGTACGT\n",
    "mapping.tsv": "gene\tspecies\na\tA\nb\tB,1\nc\tC\n",
    "rates.json": '{"duplication":0.25,"transfer":0.125,"loss":0.375}\n',
}
for name, body in files.items():
    (folder/name).write_text(body)
matches = {}
for arm, binary in [("before", baseline), ("after", candidate)]:
    prefix = folder/arm
    args = [binary, "evaluate", "--species-tree", folder/"species.nwk",
            "--gene-tree", folder/"gene.nwk", "--alignment", folder/"alignment.fa",
            "--mapping", folder/"mapping.tsv", "--species-units", "time", "--origin", "uniform",
            "--datatype", "dna", "--model", "JC", "--stem-length", "0.25",
            "--reconciliation", "DTLX", "--x-rate", "fixed:0.35", "--parameter-mode", "fixed",
            "--dtl-parameters", folder/"rates.json", "--prefix", prefix]
    start = monotonic()
    with prefix.with_suffix(".log").open("wb") as log:
        with subprocess.Popen(args, stdout=log, stderr=log) as proc:
            _, status, usage = os.wait4(proc.pid, 0)
            proc.returncode = os.waitstatus_to_exitcode(status)
    assert proc.returncode == 0, prefix.with_suffix(".log").read_text()
    data = json.loads(prefix.with_suffix(".run.json").read_text())
    matches[arm] = {"exit": proc.returncode, "wall": monotonic()-start,
                    "cpu": usage.ru_utime+usage.ru_stime, "rss": usage.ru_maxrss,
                    "science": {k: data.get(k) for k in ("time_metadata", "scores", "model", "outputs",
                                 "numerical_reconciliation", "event_inference", "inputs", "search")}}
assert matches["before"]["science"] == matches["after"]["science"]
(folder/"result.json").write_text(json.dumps(matches, indent=2)+"\n")
