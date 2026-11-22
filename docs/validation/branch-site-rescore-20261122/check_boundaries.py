"""Check branch-rescore equivalence across the site threshold and with mixed tip masks."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "benchmarks" / "cpu_budget_r4"))
from run import MODELS, digest, generate


def make_alignment(source, output, width, dt):
    # The first 500 leaves repeat local patterns across worker bands. The other
    # half retains distinct full-tree patterns. Repeat 17 complete columns to
    # exercise non-unit weights during the root reduction.
    lines = source.read_text().splitlines()
    with output.open("w") as out:
        for tip, (label, seq) in enumerate(zip(lines[::2], lines[1::2])):
            states = list(seq[:width])
            if tip < 500:
                states = [seq[i % 16] for i in range(width)]
            for i in range(tip % 11, width, 29):
                states[i] = ("NR-" if dt == "dna" else "XB-")[tip % 3]
            out.write(label + "\n" + "".join(states + states[:17]) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prototype", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--sanitizer", action="store_true", help="Short 129-pattern race check at four workers")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir(parents=True, exist_ok=False)
    rows = []
    for dt, (model, _, _) in MODELS.items():
        files = generate(root / dt, 250, 1000, dt)
        cases = [(129, False)] if args.sanitizer else [(127, False), (128, False), (129, False), (129, True)]
        for patterns, memory_limit in cases:
            alignment = root / f"{dt}-{patterns}.fa"
            make_alignment(files["alignment"], alignment, patterns, dt)
            widths = [4] if args.sanitizer else [1, 4]
            comparison = []
            for width in widths:
                path = root / f"{dt}-{patterns}-{int(memory_limit)}-{width}"
                path.mkdir()
                trace = path / "trace.bin"
                command = [str(args.prototype.resolve()), "infer", "--model", model, "--datatype", dt,
                           "--species-tree", str(files["species-tree"]), "--gene-tree", str(files["gene-tree"]),
                           "--mapping", str(files["mapping"]), "--alignment", str(alignment),
                           "--reconciliation", "none", "--parameter-mode", "fixed", "--free-rate-rates", "0,1,2,4",
                           "--free-rate-weights", "1,2,3,4", "--threads", str(width), "--root-search", "fixed",
                           "--root-support", "off", "--max-evaluations", "512", "--profile-timing",
                           str(path / "timing.json"), "--prefix", str(path / "fit")]
                if memory_limit:
                    command.extend(["--memory-limit", "4GiB"])
                env = dict(os.environ, AIOI_STUDY_BRANCH_TRACE=str(trace))
                if args.sanitizer:
                    env["TSAN_OPTIONS"] = "halt_on_error=1:exitcode=66"
                row = dict(model=model, patterns=patterns, memory_limit=memory_limit, workers=width, command=command)
                try:
                    p = subprocess.run(command, capture_output=True, text=True, env=env, timeout=180)
                    row.update(exit=p.returncode, stderr=p.stderr)
                    if p.returncode == 6:
                        fit = json.loads((path / "fit.run.json").read_text())
                        timing = json.loads((path / "timing.json").read_text())
                        row.update(score=fit["scores"], tree=digest(path / "fit.gene_tree.nwk"),
                                   trace=digest(trace), trace_bytes=trace.stat().st_size,
                                   observed_patterns=fit["runtime"]["patterns"],
                                   final_verifications=fit["search"]["final_verification_evaluations"],
                                   site_dispatches=timing["site_path_dispatches"])
                except subprocess.TimeoutExpired:
                    row.update(exit=124, stderr="timeout")
                active = width > 1 and patterns >= 128 and not memory_limit
                row["ok"] = (row["exit"] == 6 and row.get("score", {}).get("feasible")
                             and row["final_verifications"] == 1 and row["observed_patterns"] == patterns
                             and row["trace_bytes"] > 0 and (row["site_dispatches"] > 0) == active
                             and "ThreadSanitizer" not in row["stderr"])
                comparison.append(row)
                rows.append(row)
            if len(comparison) == 2:
                a, b = comparison
                b["matches_serial"] = all(a.get(k) == b.get(k) for k in ("score", "tree", "trace", "trace_bytes"))
                b["ok"] = b["ok"] and b["matches_serial"]
            print([(r["model"], r["patterns"], r["workers"], r["exit"], r["ok"]) for r in comparison], flush=True)
            (root / "report.json").write_text(json.dumps(rows, indent=2) + "\n")
    if not all(r["ok"] for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
