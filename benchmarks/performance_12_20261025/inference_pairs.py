#!/usr/bin/env python3
"""Exact completed-inference controls; distinct from affected-kernel timings."""
import collections
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from setup import OUT, ROOT, sha
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as fair

def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items() if k not in
                ("runtime", "arguments", "outputs", "local_msc_profile_seconds", "git_commit", "software_version")}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return value

def main():
    assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
    planned = fair.read(OUT / "publication-base.json")["sha"]
    current = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    if current != planned:
        fair.dump(OUT / "publication-superseded.json", dict(status="superseded", tested_base=planned,
                  current_main=current, preserved="Completed native/reference/safety and integrated kernels",
                  unstarted="Old-base complete-inference controls and five-method refresh"))
        raise SystemExit("Publication base superseded; preserve current results and switch to the coordinated source")
    base = OUT / "inference-pairs"
    base.mkdir(exist_ok=False)
    suite = fair.read(ROOT / "benchmarks/performance_12_20261025/fair_suite.json")
    data = {d["id"]: d for d in fair.datasets(suite)}
    # Fixed metadata selection, independent of observed accuracy or runtimes.
    selected = data["dl:dl-00-500"]
    cells = [dict(name=model, dataset=selected, method="aioi_"+model, substitution="JC") for model in ("DL", "DTL", "DTLX")]
    cells.append(dict(name="GTR-DTLX", dataset=selected, method="aioi_DTLX", substitution="GTR+G4+I"))
    aa = dict(paths=dict(species=str(ROOT / "examples/species.nwk"), initial=str(ROOT / "examples/initial_gene.nwk"),
                       alignment=str(ROOT / "examples/family.aa.fasta"), mapping=str(ROOT / "examples/gene_to_species.tsv")))
    cells.append(dict(name="LG-DL", dataset=aa, method="aioi_DL", substitution="LG+G4+I"))
    baseline = OUT / "integration/baseline-build/aioi"
    assert baseline.exists(), "Build the refreshed published-main control before combined inference"
    engines = {"baseline": fair.engine(baseline), "candidate": fair.engine(OUT / "final-release/aioi")}
    fair.dump(base / "protocol.json", dict(cells=cells, repetitions=7, warmup_pairs=1, wall_seconds=180,
               engines=engines, host=fair.host(), driver_sha256=sha(Path(__file__)),
               baseline_commit=fair.read(OUT / "publication-base.json")["sha"],
               purpose="Fixed compatibility/work controls against refreshed published main, not a new accuracy cohort"))
    rows, summaries = [], []
    for cell in cells:
        differences = []
        for rep in range(-1, 7):
            pair = {}
            for variant in (("baseline", "candidate") if rep%2 == 0 else ("candidate", "baseline")):
                folder = base / (cell["name"] + "-" + str(rep) + "-" + variant)
                command = fair.command(cell["dataset"], cell["method"], Path(engines[variant]["path"]), suite, folder)
                command[command.index("--model")+1] = cell["substitution"]
                if cell["substitution"].startswith("LG"):
                    command[command.index("--datatype")+1] = "aa"
                row = dict(cell=cell["name"], repetition=rep, variant=variant,
                           **fair.execute(command, folder, time.perf_counter()+180))
                rows.append(row);pair[variant] = row
                fair.dump(base / "rows.json", rows)
                print(cell["name"], rep, variant, row["status"], round(row.get("wall_seconds", 0), 3), flush=True)
            if all(r["status"] == "success" for r in pair.values()):
                a, b = [Path(pair[v]["folder"]) for v in ("baseline", "candidate")]
                if normalized(fair.read(a / "aioi.run.json")) != normalized(fair.read(b / "aioi.run.json")):
                    differences.append(dict(repetition=rep, field="scientific_record_or_work"))
                if (a / "aioi.gene_tree.nwk").read_bytes() != (b / "aioi.gene_tree.nwk").read_bytes():
                    differences.append(dict(repetition=rep, field="final_tree"))
                traces = [[normalized(json.loads(line)) for line in (p / "aioi.search.jsonl").read_text().splitlines()] for p in (a,b)]
                if traces[0] != traces[1]:
                    differences.append(dict(repetition=rep, field="search_trace"))
            else:
                differences.append(dict(repetition=rep, field="incomplete", statuses=[r["status"] for r in pair.values()]))
        current = [r for r in rows if r["cell"] == cell["name"] and r["repetition"] >= 0]
        ratios = []
        for rep in range(7):
            pair = {r["variant"]: r for r in current if r["repetition"] == rep}
            if all(r["status"] == "success" for r in pair.values()):
                ratios.append(pair["candidate"]["wall_seconds"]/pair["baseline"]["wall_seconds"])
        summaries.append(dict(cell=cell["name"], statuses=dict(collections.Counter(r["status"] for r in current)),
                              differences=differences, paired_wall_ratios=ratios,
                              median_wall_ratio=statistics.median(ratios) if ratios else None,
                              resources={v:{key:statistics.median(r[key] for r in current if r["variant"]==v and r.get(key) is not None)
                                             for key in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes")} for v in engines}))
        fair.dump(base / "summary.json", summaries)
    assert all(fair.engine(Path(engine["path"])) == engine for engine in engines.values())
    if any(s["differences"] for s in summaries):
        raise SystemExit("Inference mismatch/incomplete controls retained")

if __name__ == "__main__":
    main()
