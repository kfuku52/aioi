"""Follow the returned GeneRax topology when it beats the native candidate on re-fit."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "generax"))
from trees import summary, parse

p = argparse.ArgumentParser()
p.add_argument("base", type=Path)
p.add_argument("work", type=Path)
args = p.parse_args()
root = HERE.parents[1]
base = args.base.resolve()
out = args.work / "trace"
out.mkdir(exist_ok=True)
if not (out / "lib").exists():
    (out / "lib").symlink_to(base / "lib", target_is_directory=True)
src = (root / "src/search/nni.cpp").read_text()
needle = "        auto retain=[&](const Candidate& candidate) {"
tracer = r"""        auto study=[&](const char* stage,const Tree& t,const JointScore& s) {
            if(model.reconciliation) std::cerr<<"TRACK "<<stage<<" "<<round<<" "<<std::setprecision(17)
               <<s.objective<<" "<<result.score.objective<<" "<<canonical_newick(t,false)<<'\n';
        };
        study("current",current,result.score);
"""
src = "#include <iostream>\n" + src.replace(needle, tracer + needle)
for needle, emit in [
    (
        'if(!scan_nni()||(options.topology_moves=="spr"&&!scan_spr())) {commit();return result;}',
        'for(const auto& c:ranked) study("generated",view(c),c.score);',
    ),
    (
        "auto& candidate=ranked[i];\n                materialize(candidate);",
        'study("shortlisted",candidate.tree,candidate.score);',
    ),
    (
        "const bool complete=optimize(candidate.tree,candidate.score,changed,2);retain(candidate);",
        'study("local_refined",candidate.tree,candidate.score);',
    ),
    (
        "const bool complete=optimize(candidate.tree,candidate.score,postorder(candidate.tree),1);retain(candidate);",
        'study("rescue_refined",candidate.tree,candidate.score);',
    ),
    (
        "if(s.objective>candidate.score.objective+1e-8) {candidate.tree=t;candidate.score=s;candidate.eta=eta;}",
        'study("scanned_root",t,s);',
    ),
    (
        "const auto accepted_before_commit=result.accepted_moves;",
        'study("round_winner",best.tree,best.score);',
    ),
]:
    assert src.count(needle) == 1, needle
    src = src.replace(needle, needle + emit)
(out / "nni.cpp").write_text(src)
subprocess.run(
    [
        "c++",
        "-std=c++20",
        "-O3",
        "-DNDEBUG",
        "-I" + str(root / "include"),
        "-c",
        out / "nni.cpp",
        "-o",
        out / "nni.o",
    ],
    check=True,
)
subprocess.run(
    [
        "c++",
        base / "CMakeFiles/aioi.dir/src/cli/main.cpp.o",
        out / "nni.o",
        base / "libaioi_core.a",
        base / "lib/libhmsbeagle.1.dylib",
        "-Wl,-rpath," + str(base / "lib"),
        "-o",
        out / "aioi",
    ],
    check=True,
)
rows = json.loads((base.parent / "five-standing/results.json").read_text())
by = {(r["dataset"], r["method"]): r for r in rows}


def topology(tree):
    return frozenset(summary(parse(tree))[2])


records = []
for line in gzip.open(args.work / "roots/rows.jsonl.gz", "rt"):
    case = json.loads(line)
    best = max(case["candidates"], key=lambda c: c["fits"]["max"][0] + c["sequence"])
    if "GeneRax" not in best["origins"] or "aioi" in best["origins"]:
        continue
    gr = by[case["id"], "GeneRax_DTL"]
    a = by[case["id"], "aioi_DTL"]
    target = topology(Path(gr["tree_path"]).read_text())
    folder = Path(a["folder"])
    cmd = json.loads((folder / "command.json").read_text())
    cmd[0] = out / "aioi"
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        cmd[cmd.index("--prefix") + 1] = folder / "aioi"
        with (folder / "log").open("w") as log:
            subprocess.run(cmd, stderr=log, stdout=subprocess.DEVNULL, check=True)
        assert (folder / "aioi.gene_tree.nwk").read_bytes() == Path(
            a["tree_path"]
        ).read_bytes()
        assert (folder / "aioi.search.jsonl").read_bytes() == (
            Path(a["folder"]) / "aioi.search.jsonl"
        ).read_bytes()
        tally = defaultdict(list)
        for line in (folder / "log").read_text().splitlines():
            if not line.startswith("TRACK "):
                continue
            _, stage, rd, obj, inc, tree = line.split(" ", 5)
            if topology(tree) == target:
                tally[stage].append([int(rd), float(obj), float(inc)])
        stats = {
            stage: dict(
                times=len(values),
                best=max(values, key=lambda v: v[1]),
                max_advantage=max(v[1] - v[2] for v in values),
            )
            for stage, values in tally.items()
        }
        records.append(
            dict(dataset=case["id"], matches=stats, matched_trace_and_tree=True)
        )
(out / "summary.json").write_text(json.dumps(records, indent=2))
