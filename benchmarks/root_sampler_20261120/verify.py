"""Verify the release inventories and estimate paired uncertainty for wall time."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
from statistics import quantiles

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / "docs/validation/native-event-support-20261120"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def intervals(rows):
    intervals = {}
    for mode in ("256", "1024", "search"):
        strata = defaultdict(list)
        for row in rows:
            if row["mode"] == mode:
                before, after = (sum(pair[arm]["wall"] for pair in row["samples"])
                                 for arm in ("before", "after"))
                strata[row["family"].rsplit("-", 1)[0]].append((before, after))
        assert len(strata) == 12 and all(len(group) == 4 for group in strata.values())
        rng = random.Random(20261120)
        gains = []
        for _ in range(4000):
            sample = [pair for group in strata.values() for pair in rng.choices(group, k=len(group))]
            before, after = map(sum, zip(*sample))
            gains.append(100 * (1 - after / before))
        q = quantiles(gains, n=1000, method="inclusive")
        intervals[mode] = [q[24], q[974]]
    return intervals


def main(run, out):
    release, safety = run / "release-final", run / "safety-final"
    binary = digest(release / "build/aioi")
    for phase, path in (("release", release), ("safety", safety)):
        data = read(path / "delivery.json")
        assert data["status"] == "pass" and all(c["exit_code"] == 0 for c in data["commands"])
        sources = read(path / "source-manifest.json")
        assert digest(path / "source-manifest.json") == data["source_manifest_sha256"]
        assert all(digest(ROOT / p) == value for p, value in sources.items())
        (out / (phase + ".json")).write_bytes((path / "delivery.json").read_bytes())
    (out / "source-manifest.json.gz").write_bytes(
        gzip.compress((release / "source-manifest.json").read_bytes(), mtime=0))
    assert read(out / "release.json")["binary_sha256"] == binary
    for which in ("timing", "audit"):
        receipt = read(out / (which + ".json"))
        assert receipt["binaries"]["after"] == binary
        assert digest(out / (which + "-rows.json.gz")) == receipt["paired_rows_sha256"]
        assert receipt["source_sha256"] == digest(Path(__file__).with_name("measure.py"))
    controls = read(out / "controls.json")
    assert set(controls) == {"high_draw", "fixed_mad", "mixed_mad", "sampled_history"}
    assert all(result["equal"] for result in controls.values())
    assert read(out / "audit.json")["matched_pairs"] == 600
    assert read(out / "timing.json")["matched_pairs"] == 336
    standing = release / "five-standing"
    for name in ("protocol", "summary", "results"):
        (out / ("standing-" + name + ".json.gz")).write_bytes(
            gzip.compress((standing / (name + ".json")).read_bytes(), mtime=0))
    old = json.loads(gzip.decompress((PREVIOUS / "standing-results.json.gz").read_bytes()))
    key = lambda r: (r["dataset"], r["method"], r["repetition"])
    prior = {key(r): r for r in old}
    results = read(standing / "results.json")
    assert len(prior) == len(results) == len(set(map(key, results))) == 560
    for r in results:
        ref = prior[key(r)]
        assert r["status"] == ref["status"] == "success" and not r["reused"]
        for field in ("tree_sha256", "metrics", "objective"):
            assert r[field] == ref[field], (key(r), field)
    assert read(out / "standing-verification.json")["checks"]["complete_cache_inventories"] == 560
    bundle = ROOT / "aioi_codex_spec_v0.3.0"
    spec = read(bundle / "manifest_sha256.json")["files"]
    assert all(digest(bundle / p) == h for p, h in spec.items())
    rows = json.loads(gzip.decompress((out / "timing-rows.json.gz").read_bytes()))
    report = dict(fresh_standing=560, identical_trees_and_metrics=560,
                  native_objectives_matched=336, simulation_replay_pairs=600,
                  timing_pairs=336, spec_files=len(spec), wall_reduction_ci_pct=intervals(rows),
                  sha256={p.name: digest(p) for p in sorted(out.iterdir()) if p.name != "checks.json"})
    (out / "checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.run, args.output)
