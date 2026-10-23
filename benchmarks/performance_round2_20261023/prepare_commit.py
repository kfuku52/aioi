#!/usr/bin/env python3
"""Prepare a private review index; never stage the shared working tree wholesale."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "benchmarks/results/performance-round2-20261023/commit-state"
selection = json.loads((HERE / "selection.json").read_text())
assert selection["status"] == "ready-for-local-commit", "Complete final gates first"
assert not subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=ROOT), "Preserve another task's staged work"
OUT.mkdir(exist_ok=False)
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
env = dict(os.environ, GIT_INDEX_FILE=str(OUT / "index"))


def git(*args, **kwargs):
    return subprocess.check_output(["git", *args], cwd=ROOT, env=env, **kwargs)


def blob(path, text):
    oid = git("hash-object", "-w", "--stdin", input=text, text=True).strip()
    git("update-index", "--add", "--cacheinfo", "100644," + oid + "," + path)


git("read-tree", head)
for relative in selection["commit_patches"]:
    git("apply", "--cached", str(HERE / relative))

cmake_path = "CMakeLists.txt"
cmake = git("show", head + ":" + cmake_path, text=True)
anchor = "    add_test(NAME sequence_branch_correctness COMMAND aioi_sequence_branch_tests)\n"
test_block = ("    add_executable(aioi_sequence_transaction_tests tests/unit/sequence_transaction_tests.cpp)\n"
    "    target_link_libraries(aioi_sequence_transaction_tests PRIVATE aioi_core)\n"
    "    add_test(NAME sequence_transaction_recovery COMMAND aioi_sequence_transaction_tests)\n")
assert cmake.count(anchor) == 1 and "sequence_transaction_tests.cpp" not in cmake
assert (ROOT / cmake_path).read_text().count(test_block) == 1
blob(cmake_path, cmake.replace(anchor, anchor + test_block, 1))

begin = "<!-- BEGIN PERFORMANCE ROUND2 20261023 -->"
end = "<!-- END PERFORMANCE ROUND2 20261023 -->"
for path in ("docs/implementation_status.md", "docs/five_method_comparison.md"):
    working = (ROOT / path).read_text()
    original = git("show", head + ":" + path, text=True)
    assert working.count(begin) == working.count(end) == 1
    assert begin not in original and end not in original
    section = working[working.index(begin):working.index(end) + len(end)]
    title, rest = original.split("\n", 1)
    blob(path, title + "\n\n" + section + "\n" + rest)

new = ["tests/unit/sequence_transaction_tests.cpp"]
for directory in (HERE, ROOT / "docs/performance_round2_20261023"):
    new += [str(p.relative_to(ROOT)) for p in directory.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
git("add", "--", *sorted(new))
allowed = {"CMakeLists.txt", "tests/unit/sequence_transaction_tests.cpp",
    "docs/implementation_status.md", "docs/five_method_comparison.md",
    "src/sequence/likelihood.cpp", "src/reconciliation/undated.cpp",
    "src/reconciliation/positive_recipients.cpp", "src/search/optimize.cpp",
    "src/numerics/dense_lu.cpp"}
paths = git("diff", "--cached", "--name-only", text=True).splitlines()
assert all(p in allowed or p.startswith("benchmarks/performance_round2_20261023/")
           or p.startswith("docs/performance_round2_20261023/") for p in paths)
# Unified patch fixtures require a one-space marker on empty context lines.
git("diff", "--cached", "--check", "--", ".", ":(glob,exclude)**/*.patch")

clean = ROOT / "benchmarks/results/performance-round2-20261023/final-clean-source"
for path in paths:
    if path.startswith("src/") or path == cmake_path or path == new[0]:
        assert git("show", ":" + path) == (clean / path).read_bytes(), "Commit differs from clean validated source: " + path
patch = git("diff", "--cached", "--binary")
(OUT / "selected.patch").write_bytes(patch)
(OUT / "stat.txt").write_bytes(git("diff", "--cached", "--stat"))
receipt = dict(head=head, proposed_tree=git("write-tree", text=True).strip(), paths=paths,
    patch_sha256=hashlib.sha256(patch).hexdigest(),
    real_index_unchanged=True, clean_validated_source_matches=True)
(OUT / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == head
assert not subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=ROOT)
print((OUT / "stat.txt").read_text())
print("Prepared private review index and selected.patch; the shared index is unchanged.")
