"""Count unchanged stalled-candidate inputs without contaminating CPU profiling."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

p = argparse.ArgumentParser()
p.add_argument("base", type=Path)
p.add_argument("work", type=Path)
args = p.parse_args()
base = args.base.resolve()
w = args.work.resolve()
root = Path(__file__).resolve().parents[2]
src = (root / "src/search/nni.cpp").read_text()
old = "            const double before=result.score.objective;parameters_active=true;"
assert src.count(old) == 1
src = src.replace(
    old,
    """            std::vector<std::string> snapshots;
            for(const auto& c:ranked) snapshots.push_back(canonical_newick(view(c)));
"""
    + old,
)
old = "for(auto& c:ranked) {if(!evaluate(view(c),c.score)) {commit();return result;}c.eta=model.eta;retain(c);}"
assert src.count(old) == 1
src = src.replace(
    old,
    r"""std::size_t index=0,identity=0,score_match=0;
            for(auto& c:ranked) {
                const Tree& t=view(c);
                if(snapshots[index++]==canonical_newick(t)) ++identity;
                const double prior=c.score.sequence;
                if(!evaluate(t,c.score)) {commit();return result;}
                if(c.score.sequence==prior) ++score_match;
                c.eta=model.eta;retain(c);
            }
            if(model.reconciliation) std::cerr<<"IDENTITY "<<index<<" "<<identity<<" "<<score_match<<'\n';""",
)
out = w / "stall-identity"
out.mkdir(exist_ok=True)
if not (out / "lib").exists():
    (out / "lib").symlink_to(base / "lib", target_is_directory=True)
(out / "nni.cpp").write_text("#include <iostream>\n" + src)
subprocess.run(
    [
        "c++",
        "-O3",
        "-DNDEBUG",
        "-std=c++20",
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
pairs = {}
for r in sorted(rows, key=lambda r: r["dataset"]):
    if r["method"] in ("aioi_DL", "aioi_DTL"):
        pairs.setdefault((r["family"], r["method"]), r)


def one(r):
    saved = Path(r["folder"])
    cmd = json.loads((saved / "command.json").read_text())
    cmd[0] = out / "aioi"
    with TemporaryDirectory(dir=out) as tmp:
        dst = Path(tmp)
        cmd[cmd.index("--prefix") + 1] = dst / "aioi"
        run = subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert (dst / "aioi.search.jsonl").read_bytes() == (
            saved / "aioi.search.jsonl"
        ).read_bytes()
        assert (
            hashlib.sha256((dst / "aioi.gene_tree.nwk").read_bytes()).hexdigest()
            == r["tree_sha256"]
        )
        counts = [
            list(map(int, line.split()[1:]))
            for line in run.stderr.splitlines()
            if line.startswith("IDENTITY ")
        ]
        return dict(
            method=r["method"],
            family=r["family"],
            dataset=r["dataset"],
            leaves=r["genes"],
            scans=len(counts),
            counts=list(map(sum, zip(*counts))),
        )


with ThreadPoolExecutor(4) as pool:
    result = list(pool.map(one, pairs.values()))
(out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
