#!/usr/bin/env python3
"""Build the isolated local-branch proposal against an existing frozen core."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline-ref", default="2814e623f442e142275b6ba9ccd88cc2b7c87614")
    args = parser.parse_args()
    build, out = args.build.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = subprocess.check_output(["git", "show", args.baseline_ref + ":src/search/nni.cpp"], cwd=ROOT, text=True)
    old = '''                std::vector<NodeId> changed;
                for(auto id:postorder(candidate.tree)) if(id!=candidate.tree.root&&(candidate.tree.nodes[id].parent!=current.nodes[id].parent||candidate.tree.nodes[id].children!=current.nodes[id].children||candidate.tree.nodes[id].length!=current.nodes[id].length)) changed.push_back(id);'''
    new = '''                std::vector<NodeId> changed;
                std::vector<bool> direct(candidate.tree.nodes.size(),false);
                const auto order=postorder(candidate.tree);
                for(auto id:order) direct[id]=candidate.tree.nodes[id].parent!=current.nodes[id].parent||candidate.tree.nodes[id].children!=current.nodes[id].children||candidate.tree.nodes[id].length!=current.nodes[id].length;
                for(auto id:order) if(id!=candidate.tree.root&&(direct[id]||direct[*candidate.tree.nodes[id].parent])) changed.push_back(id);'''
    assert source.count(old) == 1, "Reassess proposal against changed search source"
    path = out / "nni_local.cpp"
    path.write_text(source.replace(old, new))
    flags = next(line.split("=", 1)[1].strip() for line in
                 (build / "CMakeFiles/aioi_core.dir/flags.make").read_text().splitlines()
                 if line.startswith("CXX_FLAGS ="))
    commands = [["/usr/bin/c++", *shlex.split(flags), "-I" + str(ROOT / "include"),
                 "-c", str(path), "-o", str(out / "nni_local.o")]]
    engine = out / "engine"
    (engine / "bin").mkdir(parents=True)
    shutil.copytree(build / "lib", engine / "lib", symlinks=True)
    # The explicit object supplies all symbols from nni.cpp, so the unchanged
    # archive's nni member is not selected. Every other core member is identical.
    commands.append(["/usr/bin/c++", *shlex.split(flags),
        str(build / "CMakeFiles/aioi.dir/src/cli/main.cpp.o"), str(out / "nni_local.o"),
        str(build / "libaioi_core.a"), str(engine / "lib/libhmsbeagle.1.dylib"),
        "-Wl,-rpath,@executable_path/../lib", "-ldl", "-pthread", "-o", str(engine / "bin/aioi")])
    for index, command in enumerate(commands):
        result = subprocess.run(command, capture_output=True, text=True)
        (out / f"compile-{index}.log").write_text(result.stdout + result.stderr)
        assert result.returncode == 0, command
    record = dict(commands=commands, baseline_ref=args.baseline_ref,
                  source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                  experimental_source_sha256=sha(path), core_sha256=sha(build / "libaioi_core.a"),
                  main_object_sha256=sha(build / "CMakeFiles/aioi.dir/src/cli/main.cpp.o"),
                  binary_sha256=sha(engine / "bin/aioi"), driver_sha256=sha(Path(__file__)),
                  compiler=subprocess.check_output(["/usr/bin/c++", "--version"], text=True))
    (out / "build.json").write_text(json.dumps(record, indent=2) + "\n")
    print(engine / "bin/aioi")


if __name__ == "__main__":
    main()
